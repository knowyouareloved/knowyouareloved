"""Profile cards for github.com/knowyouareloved, rebuilt every day by .github/workflows/cards.yml.

Writes animated SVGs into assets/ (stdlib only, no third-party services):
  banner.svg       dusk over a tokyo skyline with birds drifting across (fixed seed: identical every day)
  typing.svg       "know you are loved." typed in once (typing-light.svg: same, for github's light theme)
  wave-bottom.svg  thin animated wave lines for the footer
  stats.svg        contributions / commits / PRs / repos
  streak.svg       active days, current and longest contribution streak
  langs.svg        top languages across public repos (by bytes)
  activity.svg     contributions per day, last 60 days
  kaze.svg         live kaze card: day N/60, CI on main, Japan curtailment this fiscal year

Every number comes from the GitHub API or kaze's own committed data. If a source
fails, the card shows "—" instead of inventing a value.
"""
import datetime as dt
import html
import math
import json
import os
import re
import sys
import urllib.request

USER = "knowyouareloved"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
TOKEN = os.environ.get("GH_TOKEN", "")
KAZE_DIR = os.environ.get("KAZE_DIR", "")          # local checkout for testing; else fetched from GitHub
JST = dt.timezone(dt.timedelta(hours=9))
TODAY = dt.datetime.now(JST).date()

# Tokyo Night palette, with the website's gold as the accent
BG, BG2, LINE = "#1a1b26", "#24283b", "#2f3549"
FG, MUTED, DIM = "#c0caf5", "#7f88b3", "#565f89"
BLUE, PURPLE, CYAN, GOLD, RED, GREEN = "#7aa2f7", "#bb9af7", "#7dcfff", "#e0af68", "#f7768e", "#9ece6a"
GOLD_DAY = "#8f5e15"   # tokyo night day's gold, for text on github's light theme
GAP = 12               # space between the two columns of the dashboard, in card units
FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"
E = html.escape


# ------------------------------------------------------------------ fetching
def api(path, data=None):
    url = path if path.startswith("http") else "https://api.github.com/" + path.lstrip("/")
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "knowyouareloved-cards"})
    if TOKEN:
        req.add_header("Authorization", "Bearer " + TOKEN)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode())


def raw(repo, path):
    if KAZE_DIR and repo == "kaze":
        with open(os.path.join(KAZE_DIR, path), encoding="utf-8") as f:
            return f.read()
    url = f"https://raw.githubusercontent.com/{USER}/{repo}/main/{path}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "knowyouareloved-cards"}), timeout=40) as r:
        return r.read().decode("utf-8")


def safe(fn, default=None):
    try:
        return fn()
    except Exception as e:  # a failing source must never break the other cards
        print("warn:", fn.__name__ if hasattr(fn, "__name__") else fn, e, file=sys.stderr)
        return default


def contributions():
    q = """query($u:String!){user(login:$u){
      contributionsCollection{totalCommitContributions totalPullRequestContributions
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
      repositories(ownerAffiliations:OWNER, privacy:PUBLIC, first:1){totalCount}
      pullRequests(states:MERGED){totalCount}}}"""
    d = api("graphql", {"query": q, "variables": {"u": USER}})["data"]["user"]
    days = [(x["date"], x["contributionCount"]) for w in d["contributionsCollection"]["contributionCalendar"]["weeks"]
            for x in w["contributionDays"]]
    return {"days": days,
            "total": d["contributionsCollection"]["contributionCalendar"]["totalContributions"],
            "commits": d["contributionsCollection"]["totalCommitContributions"],
            "prs": d["pullRequests"]["totalCount"],
            "repos": d["repositories"]["totalCount"]}


def languages():
    tot = {}
    for r in api(f"users/{USER}/repos?per_page=100&type=owner"):
        if r.get("fork") or r.get("archived") or r["name"] == USER:
            continue
        for k, v in api(r["languages_url"]).items():
            tot[k] = tot.get(k, 0) + v
    return sorted(tot.items(), key=lambda kv: -kv[1])


def kaze():
    log = raw("kaze", "LOG.md")
    days = re.findall(r"^\*\*day (\d+) · (\d{4}-\d{2}-\d{2})\*\* · (.+)$", log, re.M)
    n, date, title = max(days, key=lambda t: int(t[0])) if days else (None, None, None)
    led = json.loads(raw("kaze", "data/grid/curtailment.json"))
    fy = TODAY.year if TODAY.month >= 4 else TODAY.year - 1
    first = f"{fy}-04"
    tot_c = tot_s = 0.0
    kyushu_h = None
    last = ""
    areas = 0
    for code, a in led["areas"].items():
        months = [m for m in a.get("by_month", []) if m["month"] >= first]
        if not months:
            continue
        areas += 1
        last = max(last, a.get("last", "")[:10])
        tot_c += sum(m.get("solar_curtailed_mwh", 0) for m in months)
        tot_s += sum(m.get("solar_mwh", 0) + m.get("solar_curtailed_mwh", 0) for m in months)
        if a.get("name") == "Kyushu":
            kyushu_h = sum(m.get("curtailed_hours", 0) for m in months)
    ci = safe(lambda: api(f"repos/{USER}/kaze/actions/runs?branch=main&per_page=10")["workflow_runs"], [])
    ci = next((r for r in ci if r.get("name") == "CI" and r.get("status") == "completed"), None)
    return {"day": int(n) if n else None, "date": date, "title": title, "fy": fy,
            "curtailed_gwh": tot_c / 1000, "rate": (tot_c / tot_s) if tot_s else None,
            "kyushu_h": kyushu_h, "last": last, "areas": areas,
            "ci": (ci or {}).get("conclusion")}


# ------------------------------------------------------------------ drawing helpers
def svg(w, h, body, title, extra_css="", side=""):
    # side="L"/"R": a half-width dashboard card. The card keeps its own size and the svg gets GAP extra units
    # on its inner side, so two cards at width="50%" sit exactly GAP apart and line up with the full-width
    # cards below (900 = 2 x (444 + 6)). The base state is always fully visible; css only adds motion.
    if side:
        x = GAP // 2 if side == "R" else 0
        body = f'<g transform="translate({x},0)">{body}</g>' if x else body
        w += GAP // 2
        h += GAP // 2
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{E(title)}">
<title>{E(title)}</title>
<style>
text{{font-family:{FONT}}} .mono{{font-family:{MONO}}}
.fade{{animation:fade .6s ease backwards}}
@keyframes fade{{from{{opacity:0}}}}
{extra_css}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}
</style>
{body}
</svg>
"""


def card(w, h, title, inner, title_jp=""):
    jp = f'<text x="{w-20}" y="32" text-anchor="end" fill="{DIM}" font-size="13">{E(title_jp)}</text>' if title_jp else ""
    return (f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" stroke="{LINE}"/>'
            f'<text x="20" y="32" fill="{BLUE}" font-size="16" font-weight="600">{E(title)}</text>{jp}' + inner)


def clip(t, n):
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def fmt(v, nd=0):
    if v is None:
        return "—"
    return f"{v:,.{nd}f}" if isinstance(v, float) else f"{v:,}"


# ------------------------------------------------------------------ cards
def typing(color=GOLD):
    # one line, typed in once (with a caret that follows it), then it simply stays. No rotation.
    line = "know you are loved. know it, own it."
    W, H, n = 620, 44, len(line)
    tl = round(n * 10.8, 1)             # fixed text length so the caret lands exactly at the end
    css = (f"#clip{{transform-origin:2px 0;animation:type 2.2s .4s steps({n}) backwards}}"
           f"@keyframes type{{from{{transform:scaleX(0)}}}}"
           f".caret{{opacity:0;animation:move 2.2s .4s steps({n}) backwards,blink 1.1s 2.6s step-end 4}}"
           f"@keyframes move{{from{{transform:translateX(-{tl}px);opacity:1}}to{{opacity:1}}}}"
           f"@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}")
    body = (f'<clipPath id="k"><rect id="clip" x="2" y="0" width="{tl + 4}" height="{H}"/></clipPath>'
            f'<text x="2" y="28" fill="{color}" font-size="18" class="mono" textLength="{tl}" lengthAdjust="spacing" '
            f'clip-path="url(#k)">{E(line)}</text>'
            f'<rect class="caret" x="{2 + tl + 3}" y="13" width="9" height="19" fill="{color}"/>')
    return svg(W, H, body, line, css)


def banner():
    # a quiet dusk over a tokyo-ish skyline: sky, sun, two mountain ranges, two rows of buildings with a few
    # lit windows, one tower, and a handful of birds drifting across. Fixed seed, so it is the same every day.
    import random
    rnd = random.Random(7)
    W, H = 900, 200
    defs = ('<defs>'
            '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{BG}"/><stop offset=".3" stop-color="#2b2a4c"/>'
            '<stop offset=".5" stop-color="#5b4568"/><stop offset=".64" stop-color="#b07c6c"/>'
            f'<stop offset=".74" stop-color="{GOLD}"/></linearGradient>'
            '<radialGradient id="glow" cx=".5" cy=".5" r=".5">'
            f'<stop offset="0" stop-color="{GOLD}" stop-opacity=".45"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="haze" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#bb9af7" stop-opacity="0"/><stop offset="1" stop-color="#bb9af7" stop-opacity=".18"/></linearGradient>'
            f'<clipPath id="frame"><rect x="0" y="0" width="{W}" height="{H}" rx="10"/></clipPath></defs>')
    b = f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#sky)"/>'
    # stars, only in the dark top of the sky; three of them breathe slowly
    for i in range(22):
        x, y, r = rnd.uniform(10, W - 10), rnd.uniform(8, 62), rnd.choice((.7, .9, 1.1))
        cls = ' class="tw"' if i % 7 == 0 else ""
        b += f'<circle{cls} cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{FG}" fill-opacity="{rnd.uniform(.25, .6):.2f}" style="animation-delay:{i*.37:.1f}s"/>'
    # sun low on the horizon, with a soft glow
    def ridge_y(x, base, amps, phase):
        return base - sum(a * math.sin(2 * math.pi * x / p + ph) for a, p, ph in zip(amps, (520, 230, 97), phase))

    def ridge(base, amps, phase, color, op):
        pts = [f"{x},{ridge_y(x, base, amps, phase):.1f}" for x in range(0, W + 1, 10)]
        return f'<path d="M0,{H} L{" L".join(pts)} L{W},{H} Z" fill="{color}" fill-opacity="{op}"/>'
    far = (128, (16, 9, 3), (0.6, 2.1, 0.3))
    sx = 655
    sy = ridge_y(sx, *far) - 6
    b += (f'<ellipse cx="{sx}" cy="{sy + 8:.0f}" rx="190" ry="78" fill="url(#glow)"/>'
          f'<circle cx="{sx}" cy="{sy:.0f}" r="24" fill="{GOLD}"/>')
    b += ridge(*far, "#3d3b66", "1")
    b += ridge(146, (10, 6, 2), (2.4, 0.9, 1.7), "#2c2b4a", "1")
    b += f'<rect x="0" y="110" width="{W}" height="60" fill="url(#haze)"/>'

    # two rows of buildings: a lighter row behind, a dark row in front with a few lit windows
    def row(color, hmin, hmax, wmin, wmax, lit):
        out, x = "", -4
        while x < W:
            w = rnd.randint(wmin, wmax)
            h = rnd.randint(hmin, hmax)
            y = H - h
            out += f'<rect x="{x}" y="{y}" width="{w}" height="{h + 1}" fill="{color}"/>'
            if lit:
                for wy in range(y + 6, H - 6, 7):
                    for wx in range(x + 4, x + w - 4, 6):
                        if rnd.random() < lit:
                            out += f'<rect x="{wx}" y="{wy}" width="2.5" height="3" fill="{GOLD}" fill-opacity="{rnd.uniform(.45, .85):.2f}"/>'
            x += w + rnd.choice((0, 0, 1, 2))
        return out
    b += row("#24253b", 34, 78, 16, 34, 0)
    # a slim tower, tokyo-tower-like, behind the front row
    tx = 214
    b += (f'<path d="M{tx-15},{H} L{tx-3},118 L{tx-2},96 L{tx-1},70 L{tx+1},70 L{tx+2},96 L{tx+3},118 L{tx+15},{H} Z" fill="#1d1e30"/>'
          f'<rect x="{tx-6}" y="116" width="12" height="4" fill="#1d1e30"/><rect x="{tx-4}" y="94" width="8" height="3" fill="#1d1e30"/>'
          f'<circle class="beacon" cx="{tx}" cy="69" r="1.8" fill="{RED}"/>')
    b += row("#15161f", 16, 52, 14, 30, .07)

    # birds: simple v shapes, flapping gently and drifting left to right on a long loop
    birds = [(300, 62, 1.25, 70), (328, 74, 1.0, 70), (560, 50, 1.1, 86), (590, 60, .9, 86), (780, 88, .95, 98)]
    for i, (x, y, s, dur) in enumerate(birds):
        delay = -dur * (x + 40) / (W + 80)     # start each bird where it is drawn, so motion never jumps on load
        b += (f'<g transform="translate({x},{y}) scale({s})"><g class="drift" style="animation-duration:{dur}s;animation-delay:{delay:.1f}s;'
              f'--from:{-x/s - 40:.0f}px;--to:{(W - x)/s + 40:.0f}px">'
              f'<path class="flap" style="animation-duration:{1.1 + .17*i:.2f}s" d="M-7,0 Q-3.5,-4 0,0.5 Q3.5,-4 7,0" '
              f'fill="none" stroke="#16161e" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></g></g>')
    css = (".drift{animation:drift linear infinite}"
           "@keyframes drift{from{transform:translate(var(--from),0)}50%{transform:translate(calc((var(--from) + var(--to))/2),-6px)}to{transform:translate(var(--to),0)}}"
           ".flap{transform-box:fill-box;transform-origin:center;animation:flap ease-in-out infinite alternate}"
           "@keyframes flap{to{transform:scaleY(.35)}}"
           ".tw{animation:tw 5s ease-in-out infinite}@keyframes tw{50%{opacity:.2}}"
           ".beacon{animation:tw 3s ease-in-out infinite}")
    return svg(W, H, defs + f'<g clip-path="url(#frame)">{b}</g>', "dusk over a tokyo skyline, with birds drifting across", css)


def wave(flip=False):
    # three thin lines drifting at different speeds: quiet on both github themes. Each path runs one full
    # period (P) past the right edge and slides left by exactly P, so the loop has no jump.
    W, H, P = 900, 28, 450

    def path(phase, amp, y):
        pts = [f"{x},{y + amp * math.sin(2 * math.pi * x / P + phase):.1f}" for x in range(0, W + P + 1, 15)]
        return "M" + " L".join(pts)
    g = "" if not flip else f' transform="translate(0,{H}) scale(1,-1)"'
    body = (f'<g{g} fill="none" stroke-linecap="round">'
            f'<path class="w1" d="{path(0, 5, 12)}" stroke="{PURPLE}" stroke-width="1.5" stroke-opacity=".55"/>'
            f'<path class="w2" d="{path(1.6, 4, 15)}" stroke="{BLUE}" stroke-width="1.5" stroke-opacity=".7"/>'
            f'<path class="w3" d="{path(3.1, 3, 18)}" stroke="{GOLD}" stroke-width="2" stroke-opacity=".9"/></g>')
    css = (f".w1{{animation:sl 26s linear infinite}}.w2{{animation:sl 34s linear infinite}}.w3{{animation:sl 20s linear infinite}}"
           f"@keyframes sl{{from{{transform:translateX(0)}}to{{transform:translateX(-{P}px)}}}}")
    return svg(W, H, body, "wave", css)


def stats(c):
    W, H = 444, 190
    rows = [("contributions, last 12 months", fmt(c and c["total"]), GOLD),
            ("commits, last 12 months", fmt(c and c["commits"]), CYAN),
            ("pull requests merged", fmt(c and c["prs"]), PURPLE),
            ("public repos", fmt(c and c["repos"]), GREEN)]
    inner = ""
    for i, (lab, val, col) in enumerate(rows):
        y = 72 + i * 30
        inner += (f'<g class="fade" style="animation-delay:{.15*i:.2f}s">'
                  f'<circle cx="26" cy="{y-5}" r="4" fill="{col}"/>'
                  f'<text x="40" y="{y}" fill="{FG}" font-size="15">{E(lab)}</text>'
                  f'<text x="{W-20}" y="{y}" text-anchor="end" fill="{FG}" font-size="16" font-weight="600">{E(val)}</text></g>')
    return svg(W, H, card(W, H, "github stats", inner, "統計"), "github stats", side="L")


def streaks(c):
    W, H = 444, 190
    cur = longest = active = 0
    if c:
        days = [(d, n) for d, n in c["days"] if d <= TODAY.isoformat()]
        active = sum(1 for _, n in days if n > 0)
        run = 0
        for d, n in days:
            run = run + 1 if n > 0 else 0
            longest = max(longest, run)
        # current streak: today may still be empty, so allow it
        i = len(days) - 1
        if i >= 0 and days[i][1] == 0:
            i -= 1
        while i >= 0 and days[i][1] > 0:
            cur += 1
            i -= 1
    cols = [(fmt(active if c else None), "active days", "last 12 months", CYAN),
            (fmt(cur if c else None), "current streak", "days in a row", GOLD),
            (fmt(longest if c else None), "longest streak", "last 12 months", PURPLE)]
    inner = ""
    for i, (v, a, b, col) in enumerate(cols):
        x = W / 2 + (i - 1) * 142
        ring = ""
        if i == 1:
            ring = (f'<circle cx="{x}" cy="98" r="34" fill="none" stroke="{LINE}" stroke-width="5"/>'
                    f'<circle class="ring" cx="{x}" cy="98" r="34" fill="none" stroke="{GOLD}" stroke-width="5" stroke-linecap="round" '
                    f'stroke-dasharray="214" stroke-dashoffset="0" transform="rotate(-90 {x} 98)"/>')
        inner += (f'<g class="fade" style="animation-delay:{.2*i:.2f}s">{ring}'
                  f'<text x="{x}" y="107" text-anchor="middle" fill="{col}" font-size="{28 if i==1 else 26}" font-weight="700">{E(v)}</text>'
                  f'<text x="{x}" y="153" text-anchor="middle" fill="{FG}" font-size="14">{E(a)}</text>'
                  f'<text x="{x}" y="171" text-anchor="middle" fill="{MUTED}" font-size="12">{E(b)}</text></g>')
    css = ".ring{animation:ring 1.4s .4s ease backwards}@keyframes ring{from{stroke-dashoffset:214}}"
    return svg(W, H, card(W, H, "streak", inner, "連続"), "contribution streak", css, side="R")


def langs(L):
    W, H = 444, 190
    colors = {"Python": BLUE, "JavaScript": GOLD, "HTML": RED, "CSS": PURPLE, "Jupyter Notebook": "#ff9e64",
              "R": CYAN, "Shell": GREEN, "TypeScript": "#2ac3de", "TeX": MUTED, "Jinja": "#ff9e64"}
    inner = ""
    if L:
        top = L[:6]
        s = sum(v for _, v in L)
        x = 20
        bar = ""
        for i, (k, v) in enumerate(top):
            w = max(2, (W - 40) * v / s)
            bar += f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="10" fill="{colors.get(k, DIM)}"/>'
            x += w
        inner += (f'<clipPath id="bc"><rect x="20" y="52" width="{W-40}" height="10" rx="5"/></clipPath>'
                  f'<rect x="20" y="52" width="{W-40}" height="10" rx="5" fill="{LINE}"/>'
                  f'<g clip-path="url(#bc)"><g class="grow">{bar}</g></g>')
        for i, (k, v) in enumerate(top):
            cx, cy = 20 + (i % 2) * 214, 98 + (i // 2) * 30
            inner += (f'<g class="fade" style="animation-delay:{.4 + .1*i:.2f}s"><circle cx="{cx+6}" cy="{cy-5}" r="5" fill="{colors.get(k, DIM)}"/>'
                      f'<text x="{cx+18}" y="{cy}" fill="{FG}" font-size="15">{E(k)}</text>'
                      f'<text x="{cx+190}" y="{cy}" text-anchor="end" fill="{MUTED}" font-size="14">{100*v/s:.1f}%</text></g>')
    else:
        inner += f'<text x="20" y="100" fill="{MUTED}" font-size="14">—</text>'
    css = ".grow{transform-origin:20px 0;animation:grow 1s ease backwards}@keyframes grow{from{transform:scaleX(0)}}"
    return svg(W, H, card(W, H, "top languages", inner, "言語"), "top languages", css, side="L")


def activity(c):
    W, H = 444, 190
    inner = ""
    if c:
        days = [(d, n) for d, n in c["days"] if d <= TODAY.isoformat()][-60:]
        mx = max([n for _, n in days] + [1])
        x0, x1, y0, y1 = 20, W - 20, 150, 56
        pts = [(x0 + (x1 - x0) * i / max(1, len(days) - 1), y0 - (y0 - y1) * n / mx) for i, (_, n) in enumerate(days)]
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        area = f"M{x0},{y0} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{x1},{y0} Z"
        L = sum(((pts[i][0]-pts[i-1][0])**2 + (pts[i][1]-pts[i-1][1])**2) ** .5 for i in range(1, len(pts)))
        inner += (f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{LINE}"/>'
                  f'<path class="fade" style="animation-delay:.9s" d="{area}" fill="{BLUE}" fill-opacity=".12"/>'
                  f'<polyline class="draw" points="{line}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round" '
                  f'stroke-dasharray="{L:.0f}" stroke-dashoffset="0"/>'
                  f'<text x="{x0}" y="{y0+22}" fill="{MUTED}" font-size="12">{E(days[0][0][5:])}</text>'
                  f'<text x="{W/2}" y="{y0+22}" text-anchor="middle" fill="{MUTED}" font-size="12">peak {mx}/day</text>'
                  f'<text x="{x1}" y="{y0+22}" text-anchor="end" fill="{MUTED}" font-size="12">{E(days[-1][0][5:])}</text>')
        css = f".draw{{animation:draw 1.6s ease backwards}}@keyframes draw{{from{{stroke-dashoffset:{L:.0f}}}}}"
    else:
        inner += f'<text x="20" y="100" fill="{MUTED}" font-size="14">—</text>'
        css = ""
    return svg(W, H, card(W, H, "activity · last 60 days", inner, "活動"), "contributions per day, last 60 days", css, side="R")


def kaze_card(k):
    W, H = 900, 170
    ci_txt, ci_col = {"success": ("tests passing", GREEN), "failure": ("tests failing", RED)}.get((k or {}).get("ci"), ("tests —", MUTED))
    day = (k or {}).get("day")
    pct = (day or 0) / 60
    inner = ""
    if k:
        inner += (f'<text x="20" y="62" fill="{FG}" font-size="15"><tspan fill="{GOLD}" font-weight="700">day {day} / 60</tspan>'
                  f'<tspan fill="{MUTED}"> · {E(k["date"] or "")} · </tspan>{E(clip(k["title"] or "", 64))}</text>'
                  f'<rect x="20" y="76" width="{W-40}" height="8" rx="4" fill="{LINE}"/>'
                  f'<rect class="prog" x="20" y="76" width="{(W-40)*pct:.1f}" height="8" rx="4" fill="{GOLD}"/>'
                  f'<circle class="pulse" cx="{20 + (W-40)*pct:.1f}" cy="80" r="6" fill="{GOLD}" fill-opacity=".5"/>')
        facts = [(f'FY{k["fy"]} so far: {fmt(k["curtailed_gwh"], 1)} GWh of solar switched off across {k["areas"]} grid areas'
                  + (f' ({100*k["rate"]:.1f}%)' if k["rate"] is not None else ""), FG),
                 (f'kyushu: {fmt(k["kyushu_h"], 0)} curtailed hours this fiscal year · data to {k["last"]}', MUTED)]
        inner += (f'<g class="fade" style="animation-delay:.3s"><circle cx="{W-26}" cy="57" r="4" fill="{ci_col}"/>'
                  f'<text x="{W-38}" y="62" text-anchor="end" fill="{ci_col}" font-size="14">{E(ci_txt)}</text></g>')
        for i, (t, col) in enumerate(facts):
            inner += f'<text class="fade" style="animation-delay:{.5+.2*i:.2f}s" x="20" y="{118 + i*24}" fill="{col}" font-size="15">{E(t)}</text>'
    else:
        inner += f'<text x="20" y="80" fill="{MUTED}" font-size="14">kaze data unavailable right now</text>'
    css = (".prog{transform-origin:20px 0;animation:grow 1.4s ease backwards}@keyframes grow{from{transform:scaleX(0)}}"
           ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s 1.4s ease-in-out infinite}@keyframes pulse{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(1.8);opacity:0}}")
    return svg(W, H, card(W, H, "kaze 風 · live", inner, f"updated {TODAY.isoformat()} JST"),
               "kaze live: daily build progress and Japan solar curtailment", css)


def main():
    os.makedirs(OUT, exist_ok=True)
    c = safe(contributions) if TOKEN else None
    L = safe(languages)
    k = safe(kaze)
    files = {"typing.svg": typing(), "typing-light.svg": typing(GOLD_DAY), "banner.svg": banner(), "wave-bottom.svg": wave(True),
             "stats.svg": stats(c), "streak.svg": streaks(c), "langs.svg": langs(L), "activity.svg": activity(c),
             "kaze.svg": kaze_card(k)}
    for name, s in files.items():
        p = os.path.join(OUT, name)
        old = open(p, encoding="utf-8").read() if os.path.exists(p) else None
        # keep yesterday's card rather than replacing real numbers with "—" when a source fails
        if old and "—" in s and "—" not in old and name in ("stats.svg", "streak.svg", "langs.svg", "activity.svg", "kaze.svg"):
            print("kept previous", name)
            continue
        with open(p, "w", encoding="utf-8") as f:
            f.write(s)
    print("cards written:", ", ".join(files))


if __name__ == "__main__":
    main()
