"""Profile cards for github.com/knowyouareloved, rebuilt every day by .github/workflows/cards.yml.

Writes animated SVGs into assets/ (stdlib only, no third-party services):
  banner.svg       dusk over a tokyo skyline with birds drifting across (fixed seed: identical every day)
  typing.svg       "know you are loved." typed in once (typing-light.svg: same, for github's light theme)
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


def banner(light=False):
    # A deep-space scene on a transparent background (it melts into GitHub's page):
    # the Milky Way as a diagonal band of dust and stars, "ie" as the blue star that lights everything,
    # Saturn with tilted rings, a blue ocean world with a thin atmosphere, a small red planet, a moon,
    # and one original starship (long spine, spinning habitat ring, solar wings) drifting slowly across.
    # Everything lit from the "ie" star. Fixed seed, identical every day. light=True: variant for the light theme.
    import random
    rnd = random.Random(23)
    W, H = 900, 250
    IE = "#1f5fff" if not light else "#1747c9"
    STAR = "#e6ecff" if not light else "#3b4261"
    sx, sy = 655, 112                              # the "ie" star: the light source
    def lit(cx, cy):                               # gradient focus toward the star
        dx, dy = sx - cx, sy - cy
        n = (dx * dx + dy * dy) ** .5 or 1
        return .5 + .32 * dx / n, .5 + .32 * dy / n
    d = '<defs>'
    d += ('<radialGradient id="halo" cx=".5" cy=".5" r=".5">'
          f'<stop offset="0" stop-color="#ffffff" stop-opacity="{.55 if not light else .35}"/>'
          f'<stop offset=".12" stop-color="{IE}" stop-opacity=".55"/><stop offset=".45" stop-color="{IE}" stop-opacity=".14"/>'
          f'<stop offset="1" stop-color="{IE}" stop-opacity="0"/></radialGradient>')
    op = 1 if not light else .65
    d += ('<linearGradient id="mw" x1="0" y1="0" x2="1" y2="0">'
          '<stop offset="0" stop-color="#bb9af7" stop-opacity="0"/>'
          f'<stop offset=".3" stop-color="#bb9af7" stop-opacity="{.10*op}"/>'
          f'<stop offset=".55" stop-color="#e0c3a0" stop-opacity="{.13*op}"/>'
          f'<stop offset=".8" stop-color="#7aa2f7" stop-opacity="{.10*op}"/>'
          '<stop offset="1" stop-color="#7aa2f7" stop-opacity="0"/></linearGradient>'
          '<filter id="soft" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>'
          '<filter id="soft2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2"/></filter>')
    def planet(pid, cx, cy, c0, c1, c2):
        fx, fy = lit(cx, cy)
        return (f'<radialGradient id="{pid}" cx="{fx:.2f}" cy="{fy:.2f}" r=".75" fx="{fx:.2f}" fy="{fy:.2f}">'
                f'<stop offset="0" stop-color="{c0}"/><stop offset=".55" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></radialGradient>')
    # Saturn, ocean world, red planet, moon
    SAT = (205, 128, 34); OCE = (430, 186, 21); RED_ = (858, 70, 9); MOON = (465, 166, 5)
    d += planet("gSat", SAT[0], SAT[1], "#f3dcae", "#c89f6a", "#3a2a1e")
    d += planet("gOce", OCE[0], OCE[1], "#9be7ff", "#2f74c9", "#0b1a3a")
    d += planet("gRed", RED_[0], RED_[1], "#ffb38a", "#c4563a", "#3a120c")
    d += planet("gMoon", MOON[0], MOON[1], "#f2f4ff", "#9aa3c7", "#2a2f4a")
    d += ('<linearGradient id="ring" x1="0" y1="0" x2="1" y2="0">'
          '<stop offset="0" stop-color="#e8d2a6" stop-opacity=".15"/><stop offset=".25" stop-color="#e8d2a6" stop-opacity=".85"/>'
          '<stop offset=".5" stop-color="#b99568" stop-opacity=".5"/><stop offset=".75" stop-color="#f1dfba" stop-opacity=".9"/>'
          '<stop offset="1" stop-color="#e8d2a6" stop-opacity=".2"/></linearGradient>'
          '<linearGradient id="flame" x1="1" y1="0" x2="0" y2="0">'
          '<stop offset="0" stop-color="#bfe8ff"/><stop offset=".25" stop-color="#7dcfff" stop-opacity=".8"/>'
          '<stop offset="1" stop-color="#7dcfff" stop-opacity="0"/></linearGradient>'
          '<linearGradient id="hull" x1="0" y1="0" x2="0" y2="1">'
          + ('<stop offset="0" stop-color="#e3e8ff"/><stop offset="1" stop-color="#6b739c"/>' if not light else
             '<stop offset="0" stop-color="#8a93b8"/><stop offset="1" stop-color="#3b4261"/>') +
          '</linearGradient>'
          f'<clipPath id="satBack"><rect x="{SAT[0]-90}" y="{SAT[1]-60}" width="180" height="60"/></clipPath>'
          f'<clipPath id="satFront"><rect x="{SAT[0]-90}" y="{SAT[1]}" width="180" height="60"/></clipPath>')
    d += '</defs>'
    b = ""
    # Milky Way: a soft dusty band, then a dense river of tiny stars along it
    b += (f'<g transform="rotate(-14 450 125)"><ellipse cx="450" cy="125" rx="470" ry="46" fill="url(#mw)" filter="url(#soft)"/>'
          f'<ellipse cx="470" cy="128" rx="300" ry="16" fill="#0d1117" fill-opacity="{.35 if not light else 0}" filter="url(#soft)"/></g>')
    import math as _m
    ang = _m.radians(-14)
    for i in range(520):
        t = rnd.uniform(-460, 460)
        off = rnd.gauss(0, 20 if i % 3 else 40)
        x = 450 + t * _m.cos(ang) - off * _m.sin(ang)
        y = 125 + t * _m.sin(ang) + off * _m.cos(ang)
        if not (2 < x < W - 2 and 2 < y < H - 2):
            continue
        fade = max(0, 1 - abs(t) / 470) * max(0, 1 - abs(off) / 90)
        b += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice((.35,.45,.55,.7))}" fill="{STAR}" fill-opacity="{.15 + .55*fade:.2f}"/>'
    # scattered field stars, a few twinkling, fading toward top/bottom edges
    for i in range(140):
        x, y = rnd.uniform(4, W - 4), rnd.uniform(4, H - 4)
        edge = min(y, H - y) / (H / 2)
        r = 1.5 if i % 29 == 0 else rnd.choice((.5, .7, .9, 1.1))
        cls = ' class="tw"' if i % 8 == 0 else ""
        col = STAR if i % 17 else ("#7dcfff" if i % 2 else "#e0af68")
        b += (f'<circle{cls} cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{col}" fill-opacity="{rnd.uniform(.25,.85)*(.4+.6*edge):.2f}" '
              f'style="animation-delay:{(i*.61) % 6:.1f}s"/>')
    # the ie star: wide halo, slow pulse, plain lowercase lettering
    b += (f'<ellipse class="pulse" cx="{sx}" cy="{sy}" rx="170" ry="120" fill="url(#halo)"/>'
          f'<g filter="url(#soft2)" opacity=".7"><text x="{sx}" y="{sy+19}" text-anchor="middle" fill="{IE}" font-size="56" font-weight="700" '
          f'font-family="\'Avenir Next\', \'Helvetica Neue\', Helvetica, Arial, sans-serif" letter-spacing="-1">ie</text></g>'
          f'<text x="{sx}" y="{sy+19}" text-anchor="middle" fill="{IE}" font-size="56" font-weight="700" '
          f'font-family="\'Avenir Next\', \'Helvetica Neue\', Helvetica, Arial, sans-serif" letter-spacing="-1">ie</text>')
    # Saturn: back half of the rings, the planet with faint bands, then the front half of the rings
    cx, cy, r = SAT
    rings = (f'<ellipse cx="{cx}" cy="{cy}" rx="{r*2.35:.0f}" ry="{r*.62:.0f}" fill="none" stroke="url(#ring)" stroke-width="7"/>'
             f'<ellipse cx="{cx}" cy="{cy}" rx="{r*1.85:.0f}" ry="{r*.48:.0f}" fill="none" stroke="url(#ring)" stroke-width="4" stroke-opacity=".7"/>')
    b += f'<g transform="rotate(-16 {cx} {cy})"><g clip-path="url(#satBack)">{rings}</g></g>'
    b += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#gSat)"/>'
    for k, (dy, w, o) in enumerate([(-14, 3, .18), (-5, 2, .14), (6, 4, .16), (16, 2, .12)]):
        half = (r * r - dy * dy) ** .5
        b += f'<path d="M{cx-half:.1f},{cy+dy} Q{cx},{cy+dy+4} {cx+half:.1f},{cy+dy}" stroke="#7a5a3a" stroke-width="{w}" stroke-opacity="{o}" fill="none" transform="rotate(-16 {cx} {cy})"/>'
    b += f'<g transform="rotate(-16 {cx} {cy})"><g clip-path="url(#satFront)">{rings}</g></g>'
    # ocean world with a thin glowing atmosphere on the lit side, and its moon
    cx, cy, r = OCE
    fx, fy = lit(cx, cy)
    b += (f'<circle cx="{cx}" cy="{cy}" r="{r+2.5}" fill="none" stroke="#7dcfff" stroke-opacity=".35" stroke-width="2.5" filter="url(#soft2)"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#gOce)"/>'
          f'<path d="M{cx-12},{cy-6} q6,-5 12,-1 q5,3 10,-2" stroke="#e6f7ff" stroke-opacity=".35" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
          f'<path d="M{cx-8},{cy+8} q7,-3 14,1" stroke="#e6f7ff" stroke-opacity=".25" stroke-width="1.3" fill="none" stroke-linecap="round"/>')
    b += f'<g class="orbit" style="transform-origin:{cx}px {cy}px"><circle cx="{MOON[0]}" cy="{MOON[1]}" r="{MOON[2]}" fill="url(#gMoon)"/></g>'
    # small red planet far right
    b += f'<circle cx="{RED_[0]}" cy="{RED_[1]}" r="{RED_[2]}" fill="url(#gRed)"/>'
    # one original starship: long spine, command module, spinning habitat ring, solar wings, engine glow
    hullc = "url(#hull)"
    ship = (f'<path class="burn" d="M-52,-3 L-110,0 L-52,3 Z" fill="url(#flame)"/>'
            f'<path class="burn" d="M-52,-7 L-86,-6 L-52,-5 Z M-52,5 L-86,6 L-52,7 Z" fill="url(#flame)" opacity=".7"/>'
            f'<rect x="-52" y="-8" width="10" height="16" rx="2" fill="{hullc}"/>'                 # engine block
            f'<rect x="-42" y="-2" width="70" height="4" fill="{hullc}"/>'                         # spine
            f'<rect x="-30" y="-15" width="26" height="6" fill="#33406a" stroke="{hullc}" stroke-width=".6"/>'   # solar wing up
            f'<rect x="-30" y="9" width="26" height="6" fill="#33406a" stroke="{hullc}" stroke-width=".6"/>'     # solar wing down
            f'<line x1="-17" y1="-9" x2="-17" y2="9" stroke="{hullc}" stroke-width="1"/>'
            f'<g transform="translate(4,0)"><ellipse cx="0" cy="0" rx="4.5" ry="13" fill="none" stroke="{hullc}" stroke-width="2.4"/>'
            f'<g class="spin"><line x1="0" y1="-13" x2="0" y2="13" stroke="{hullc}" stroke-width=".8" stroke-dasharray="3 4"/></g></g>'
            f'<path d="M28,-6 L46,-3 Q54,0 46,3 L28,6 Z" fill="{hullc}"/>'                          # command module
            f'<rect x="38" y="-1.6" width="7" height="3.2" rx="1.2" fill="#7dcfff"/>'
            f'<circle class="tw" cx="-46" cy="-8" r="1.1" fill="#f7768e" style="animation-duration:1.4s"/>')
    x0, y0, s_, dur = 300, 52, .78, 70
    delay = -dur * (x0 + 120) / (W + 240)
    b += (f'<g transform="translate({x0},{y0}) scale({s_}) rotate(-5)"><g class="fly" style="animation-duration:{dur}s;animation-delay:{delay:.1f}s;'
          f'--from:{-x0/s_ - 140:.0f}px;--to:{(W - x0)/s_ + 140:.0f}px"><g class="bob">{ship}</g></g></g>')
    # a shooting star now and then
    b += f'<line class="shoot" x1="0" y1="0" x2="70" y2="0" stroke="{STAR}" stroke-width="1.2" stroke-linecap="round" stroke-opacity=".85"/>'
    css = (".tw{animation:tw 4.5s ease-in-out infinite}@keyframes tw{50%{opacity:.15}}"
           ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 6s ease-in-out infinite}"
           "@keyframes pulse{50%{transform:scale(1.07);opacity:.8}}"
           ".fly{animation:fly linear infinite}@keyframes fly{from{transform:translate(var(--from),0)}to{transform:translate(var(--to),0)}}"
           ".bob{animation:bob 4s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-3px)}}"
           ".burn{transform-box:fill-box;transform-origin:right center;animation:burn .3s ease-in-out infinite alternate}"
           "@keyframes burn{to{transform:scaleX(.7);opacity:.65}}"
           ".spin{transform-box:fill-box;transform-origin:center;animation:spin 2.4s linear infinite}@keyframes spin{to{transform:scaleX(-1)}}"
           ".orbit{animation:orbit 22s linear infinite}@keyframes orbit{to{transform:rotate(-360deg)}}"
           ".shoot{opacity:0;animation:shoot 11s 3s ease-out infinite}"
           "@keyframes shoot{0%{opacity:0;transform:translate(560px,20px) rotate(24deg)}2%{opacity:1}"
           "8%{opacity:0;transform:translate(820px,140px) rotate(24deg)}100%{opacity:0;transform:translate(820px,140px) rotate(24deg)}}")
    return svg(W, H, d + b, "deep space: the milky way, ie as a blue star, saturn, an ocean world with its moon, a red planet, and a starship", css)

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
    files = {"typing.svg": typing(), "typing-light.svg": typing(GOLD_DAY), "banner.svg": banner(), "banner-light.svg": banner(True), 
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
