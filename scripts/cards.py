"""Profile cards for github.com/knowyouareloved, rebuilt every day by .github/workflows/cards.yml.

Writes animated SVGs into assets/ (stdlib only, no third-party services):
  typing.svg       rotating one-liners under the name
  wave-top.svg     thin animated wave, wave-bottom.svg the footer
  stats.svg        contributions / PRs / repos / kaze days
  streak.svg       current and longest contribution streak
  langs.svg        top languages across public repos (by bytes)
  activity.svg     contributions per day, last 60 days
  kaze.svg         live kaze card: day N/60, CI on main, Japan curtailment this fiscal year
  departures.svg   "lately" as a station departure board (発車案内)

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
def svg(w, h, body, title, extra_css=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{E(title)}">
<title>{E(title)}</title>
<style>
text{{font-family:{FONT}}} .mono{{font-family:{MONO}}}
.fade{{animation:fade .6s ease backwards}}
@keyframes fade{{from{{opacity:0}}}}
{extra_css}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important;opacity:1!important;stroke-dashoffset:0!important}}}}
</style>
{body}
</svg>
"""


def card(w, h, title, inner, title_jp=""):
    jp = f'<text x="{w-20}" y="32" text-anchor="end" fill="{DIM}" font-size="13">{E(title_jp)}</text>' if title_jp else ""
    return (f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="10" fill="{BG}" stroke="{LINE}"/>'
            f'<text x="20" y="32" fill="{BLUE}" font-size="16" font-weight="600">{E(title)}</text>{jp}' + inner)


def fmt(v, nd=0):
    if v is None:
        return "—"
    return f"{v:,.{nd}f}" if isinstance(v, float) else f"{v:,}"


# ------------------------------------------------------------------ cards
def typing():
    lines = ["pipelines that hold up when the data gets big",
             "machine learning on top, honest numbers first",
             "tokyo → madrid → next stop: big data × ml",
             "know you are loved. know it, own it."]
    W, H, per = 620, 44, 4.0
    T = per * len(lines)
    css = ""
    body = ""
    for i, ln in enumerate(lines):
        a, b = i * per / T * 100, (i + 1) * per / T * 100
        chars = len(ln)
        css += (f"#l{i}{{opacity:{1 if i == 0 else 0};animation:show{i} {T}s infinite}}"
                f"@keyframes show{i}{{0%,{a:.2f}%{{opacity:0}}{a+0.01:.2f}%,{b-0.5:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
                f"#c{i}{{transform:{'none' if i == 0 else 'scaleX(0)'};transform-origin:0 0;animation:type{i} {T}s infinite steps({chars})}}"
                f"@keyframes type{i}{{0%,{a:.2f}%{{transform:scaleX(0)}}{a + per/T*100*0.45:.2f}%,100%{{transform:scaleX(1)}}}}")
        body += (f'<clipPath id="k{i}"><rect id="c{i}" x="0" y="0" width="{W}" height="{H}"/></clipPath>'
                 f'<g id="l{i}"><text x="2" y="28" text-anchor="start" fill="{GOLD}" font-size="18" class="mono" clip-path="url(#k{i})">{E(ln)}</text></g>')
    # reduced motion: show the first line only
    css += "@media (prefers-reduced-motion: reduce){#l0{opacity:1!important} #c0{transform:none!important} [id^=l]:not(#l0){opacity:0!important}}"
    return svg(W, H, body, "typing: " + " / ".join(lines), css)


def wave(flip=False):
    W, H = 900, 46
    def path(phase, amp, y):
        pts = []
        for x in range(0, W + 41, 20):
            pts.append(f"{x},{y + amp * math.sin((x / W) * 4 * math.pi + phase):.1f}")
        return "M0," + str(H if not flip else 0) + " L" + " L".join(pts) + f" L{W+40},{H if not flip else 0} Z"
    g = "" if not flip else f' transform="translate(0,{H}) scale(1,-1)"'
    body = (f'<g{g}>'
            f'<path class="w1" d="{path(0, 6, 26)}" fill="{PURPLE}" opacity=".35"/>'
            f'<path class="w2" d="{path(1.6, 5, 30)}" fill="{BLUE}" opacity=".45"/>'
            f'<path class="w3" d="{path(3.1, 4, 34)}" fill="{GOLD}" opacity=".55"/></g>')
    css = (".w1{animation:sl 9s linear infinite}.w2{animation:sl 7s linear infinite reverse}.w3{animation:sl 11s linear infinite}"
           "@keyframes sl{from{transform:translateX(0)}to{transform:translateX(-40px)}}")
    return svg(W, H, body, "wave", css)


def stats(c, k):
    W, H = 440, 190
    rows = [("contributions, last 12 months", fmt(c and c["total"]), GOLD),
            ("commits, last 12 months", fmt(c and c["commits"]), CYAN),
            ("pull requests merged", fmt(c and c["prs"]), PURPLE),
            ("public repos", fmt(c and c["repos"]), GREEN),
            ("kaze build, days shipped", f'{fmt(k and k["day"])} / 60', RED)]
    inner = ""
    for i, (lab, val, col) in enumerate(rows):
        y = 64 + i * 25
        inner += (f'<g class="fade" style="animation-delay:{.15*i:.2f}s">'
                  f'<circle cx="26" cy="{y-5}" r="4" fill="{col}"/>'
                  f'<text x="40" y="{y}" fill="{FG}" font-size="14">{E(lab)}</text>'
                  f'<text x="{W-20}" y="{y}" text-anchor="end" fill="{FG}" font-size="14" font-weight="600">{E(val)}</text></g>')
    return svg(W, H, card(W, H, "github stats", inner, "統計"), "github stats")


def streaks(c):
    W, H = 440, 190
    cur = longest = 0
    first = last_active = None
    if c:
        days = [(d, n) for d, n in c["days"] if d <= TODAY.isoformat()]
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
    tot = c and c["total"]
    cols = [(fmt(tot), "contributions", "last 12 months", CYAN), (fmt(cur if c else None), "current streak", "days in a row", GOLD),
            (fmt(longest if c else None), "longest streak", "last 12 months", PURPLE)]
    inner = ""
    for i, (v, a, b, col) in enumerate(cols):
        x = 20 + i * 140 + 60
        ring = ""
        if i == 1:
            ring = (f'<circle cx="{x}" cy="98" r="34" fill="none" stroke="{LINE}" stroke-width="5"/>'
                    f'<circle class="ring" cx="{x}" cy="98" r="34" fill="none" stroke="{GOLD}" stroke-width="5" stroke-linecap="round" '
                    f'stroke-dasharray="214" stroke-dashoffset="0" transform="rotate(-90 {x} 98)"/>')
        inner += (f'<g class="fade" style="animation-delay:{.2*i:.2f}s">{ring}'
                  f'<text x="{x}" y="106" text-anchor="middle" fill="{col}" font-size="{26 if i==1 else 24}" font-weight="700">{E(v)}</text>'
                  f'<text x="{x}" y="152" text-anchor="middle" fill="{FG}" font-size="13">{E(a)}</text>'
                  f'<text x="{x}" y="170" text-anchor="middle" fill="{MUTED}" font-size="11">{E(b)}</text></g>')
    css = ".ring{animation:ring 1.4s .4s ease backwards}@keyframes ring{from{stroke-dashoffset:214}}"
    return svg(W, H, card(W, H, "streak", inner, "連続"), "contribution streak", css)


def langs(L):
    W, H = 440, 190
    colors = {"Python": BLUE, "JavaScript": GOLD, "HTML": RED, "CSS": PURPLE, "Jupyter Notebook": "#ff9e64",
              "R": CYAN, "Shell": GREEN, "TypeScript": "#2ac3de", "TeX": MUTED, "Jinja": "#db4b4b"}
    inner = ""
    if L:
        top = L[:6]
        s = sum(v for _, v in L)
        x = 20
        bar = ""
        for i, (k, v) in enumerate(top):
            w = max(2, (W - 40) * v / s)
            bar += f'<rect x="{x:.1f}" y="50" width="{w:.1f}" height="10" fill="{colors.get(k, DIM)}"/>'
            x += w
        inner += (f'<clipPath id="bc"><rect x="20" y="50" width="{W-40}" height="10" rx="5"/></clipPath>'
                  f'<rect x="20" y="50" width="{W-40}" height="10" rx="5" fill="{LINE}"/>'
                  f'<g clip-path="url(#bc)"><g class="grow">{bar}</g></g>')
        for i, (k, v) in enumerate(top):
            cx, cy = 20 + (i % 2) * 210, 92 + (i // 2) * 30
            inner += (f'<g class="fade" style="animation-delay:{.4 + .1*i:.2f}s"><circle cx="{cx+6}" cy="{cy-4}" r="5" fill="{colors.get(k, DIM)}"/>'
                      f'<text x="{cx+18}" y="{cy}" fill="{FG}" font-size="13">{E(k)}</text>'
                      f'<text x="{cx+190}" y="{cy}" text-anchor="end" fill="{MUTED}" font-size="13">{100*v/s:.1f}%</text></g>')
    else:
        inner += f'<text x="20" y="100" fill="{MUTED}" font-size="13">—</text>'
    css = ".grow{transform-origin:20px 0;animation:grow 1s ease backwards}@keyframes grow{from{transform:scaleX(0)}}"
    return svg(W, H, card(W, H, "top languages", inner, "言語"), "top languages", css)


def activity(c):
    W, H = 440, 190
    inner = ""
    if c:
        days = [(d, n) for d, n in c["days"] if d <= TODAY.isoformat()][-60:]
        mx = max([n for _, n in days] + [1])
        x0, x1, y0, y1 = 24, W - 20, 160, 56
        pts = [(x0 + (x1 - x0) * i / max(1, len(days) - 1), y0 - (y0 - y1) * n / mx) for i, (_, n) in enumerate(days)]
        line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        area = f"M{x0},{y0} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{x1},{y0} Z"
        L = sum(((pts[i][0]-pts[i-1][0])**2 + (pts[i][1]-pts[i-1][1])**2) ** .5 for i in range(1, len(pts)))
        inner += (f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{LINE}"/>'
                  f'<path class="fade" style="animation-delay:.9s" d="{area}" fill="{BLUE}" opacity=".12"/>'
                  f'<polyline class="draw" points="{line}" fill="none" stroke="{BLUE}" stroke-width="2" stroke-linejoin="round" '
                  f'stroke-dasharray="{L:.0f}" stroke-dashoffset="0"/>'
                  f'<text x="{x0}" y="{y0+18}" fill="{MUTED}" font-size="11">{E(days[0][0][5:])}</text>'
                  f'<text x="{x1}" y="{y0+18}" text-anchor="end" fill="{MUTED}" font-size="11">{E(days[-1][0][5:])}</text>'
                  f'<text x="{x1}" y="{y1-4}" text-anchor="end" fill="{MUTED}" font-size="11">max {mx}/day</text>')
        css = f".draw{{animation:draw 1.6s ease backwards}}@keyframes draw{{from{{stroke-dashoffset:{L:.0f}}}}}"
    else:
        inner += f'<text x="20" y="100" fill="{MUTED}" font-size="13">—</text>'
        css = ""
    return svg(W, H, card(W, H, "activity · last 60 days", inner, "活動"), "contributions per day, last 60 days", css)


def kaze_card(k):
    W, H = 900, 162
    ci_txt, ci_col = {"success": ("tests passing", GREEN), "failure": ("tests failing", RED)}.get((k or {}).get("ci"), ("tests —", MUTED))
    day = (k or {}).get("day")
    pct = (day or 0) / 60
    inner = ""
    if k:
        inner += (f'<text x="20" y="60" fill="{FG}" font-size="14"><tspan fill="{GOLD}" font-weight="700">day {day} / 60</tspan>'
                  f'<tspan fill="{MUTED}"> · {E(k["date"] or "")} · </tspan>{E((k["title"] or "")[:72])}</text>'
                  f'<rect x="20" y="74" width="{W-40}" height="8" rx="4" fill="{LINE}"/>'
                  f'<rect class="prog" x="20" y="74" width="{(W-40)*pct:.1f}" height="8" rx="4" fill="{GOLD}"/>'
                  f'<circle class="pulse" cx="{20 + (W-40)*pct:.1f}" cy="78" r="6" fill="{GOLD}" opacity=".5"/>')
        facts = [(ci_txt, ci_col),
                 (f'FY{k["fy"]} so far: {fmt(k["curtailed_gwh"], 1)} GWh of solar switched off across {k["areas"]} grid areas'
                  + (f' ({100*k["rate"]:.1f}%)' if k["rate"] is not None else ""), FG),
                 (f'kyushu: {fmt(k["kyushu_h"], 0)} curtailed hours this fiscal year · data to {k["last"]}', MUTED)]
        x = 20
        for i, (t, col) in enumerate(facts):
            inner += f'<text class="fade" style="animation-delay:{.3+.2*i:.2f}s" x="20" y="{108 + i*18}" fill="{col}" font-size="13">{E(t)}</text>'
    else:
        inner += f'<text x="20" y="80" fill="{MUTED}" font-size="13">kaze data unavailable right now</text>'
    css = (".prog{transform-origin:20px 0;animation:grow 1.4s ease backwards}@keyframes grow{from{transform:scaleX(0)}}"
           ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2s 1.4s ease-in-out infinite}@keyframes pulse{0%,100%{transform:scale(1);opacity:.5}50%{transform:scale(1.8);opacity:0}}")
    return svg(W, H, card(W, H, "kaze 風 · live", inner, f"updated {TODAY.isoformat()} JST"),
               "kaze live: daily build progress and Japan solar curtailment", css)


def departures(k):
    W = 900
    rows = [("daily", "kaze 風", "solar curtailment forecast · daily build", f"day {k['day']}/60" if k and k.get("day") else "daily", GOLD),
            ("monthly", "tokyo comps", "edinet annual reports → one dataset", "on time", GREEN),
            ("live", "spendscape", "bank csv → private spending dashboard", "on time", GREEN),
            ("local", "chatty analyzer", "chat export → honest report", "on time", GREEN)]
    H = 64 + 38 * len(rows) + 14
    inner = (f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="10" fill="#111219" stroke="{LINE}"/>'
             f'<text x="20" y="32" fill="{GOLD}" font-size="16" font-weight="700" class="mono">発車案内 · DEPARTURES</text>'
             f'<text x="{W-20}" y="32" text-anchor="end" fill="{DIM}" font-size="12" class="mono">TIME   LINE   DESTINATION   STATUS</text>'
             f'<line x1="20" y1="46" x2="{W-20}" y2="46" stroke="{LINE}"/>')
    for i, (t, name, dest, status, col) in enumerate(rows):
        y = 64 + i * 38
        d = .25 + .35 * i
        inner += (f'<g class="flap" style="animation-delay:{d:.2f}s;transform-origin:0 {y+10}px">'
                  f'<rect x="20" y="{y}" width="{W-40}" height="30" rx="4" fill="{BG2}"/>'
                  f'<line x1="20" y1="{y+15}" x2="{W-20}" y2="{y+15}" stroke="#111219" stroke-width="1"/>'
                  f'<text x="32" y="{y+20}" fill="{GOLD}" font-size="14" class="mono">{E(t)}</text>'
                  f'<text x="120" y="{y+20}" fill="{FG}" font-size="15" font-weight="700" class="mono">{E(name)}</text>'
                  f'<text x="300" y="{y+20}" fill="{MUTED}" font-size="13" class="mono">{E(dest)}</text>'
                  f'<text class="mono{" blink" if i == 0 else ""}" x="{W-32}" y="{y+20}" text-anchor="end" fill="{col}" font-size="13">{E(status)}</text></g>')
    css = (".flap{animation:flap .45s cubic-bezier(.3,1.4,.5,1) backwards}"
           "@keyframes flap{0%{transform:scaleY(0)}60%{transform:scaleY(1.08)}100%{transform:scaleY(1)}}"
           ".blink{animation:blink 1.6s 2s steps(2) infinite}@keyframes blink{50%{opacity:.35}}")
    return svg(W, H, inner, "departures board of current projects", css)


def main():
    os.makedirs(OUT, exist_ok=True)
    c = safe(contributions) if TOKEN else None
    L = safe(languages)
    k = safe(kaze)
    files = {"typing.svg": typing(), "wave-top.svg": wave(False), "wave-bottom.svg": wave(True),
             "stats.svg": stats(c, k), "streak.svg": streaks(c), "langs.svg": langs(L), "activity.svg": activity(c),
             "kaze.svg": kaze_card(k), "departures.svg": departures(k)}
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
