"""Profile cards for github.com/knowyouareloved, rebuilt every day by .github/workflows/cards.yml.

Writes SVGs into assets/ in the look of hiroyukisen.com (the data hall): near-black or pale grey panels,
hairlines, IBM Plex, one amber. Stdlib only, no third-party services.
  kaze*.svg        live kaze card: day N/60, CI on main, Japan curtailment this fiscal year
  activity*.svg    top languages across public repos (by bytes), active days and streaks
Each card comes four ways: dark and light (-light), wide and phone (-s).

banner.svg and banner-light.svg are not made here: they are the home page's own hall, recorded once.

Every number comes from the GitHub API or kaze's own committed data. If a source
fails, the card shows "—" instead of inventing a value.
"""
import base64
import datetime as dt
import html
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

# The website's two palettes (assets/dc.css there): lights off, lights on
THEMES = {
    "": dict(bg="#0a0c0f", line="#1f242c", line2="#323a45", ink="#e8ebef", ink2="#98a1ad", ink3="#69727e", led="#ffb43a"),
    "-light": dict(bg="#eef0f2", line="#d5dade", line2="#aeb6be", ink="#14181d", ink2="#4d5762", ink3="#6b747d", led="#a35300"),
}
SIZES = {"": 838, "-s": 380}      # card widths: the README column on a laptop, and on a phone
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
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
def face(family, weight, name):
    # an svg shown as an image can't load fonts, so the letters travel inside it
    with open(os.path.join(FONTS, name), "rb") as f:
        b = base64.b64encode(f.read()).decode()
    return f"@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/woff2;base64,{b}) format('woff2')}}"


def svg(w, h, t, body, title):
    fonts = face("P", 400, "plex-sans-regular.woff2") + face("P", 500, "plex-sans-medium.woff2") + face("M", 400, "plex-mono-regular.woff2")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{E(title)}">
<title>{E(title)}</title>
<style>{fonts}
text{{font:400 15px P,'Helvetica Neue',Arial,'Hiragino Sans','Noto Sans JP',sans-serif;fill:{t["ink2"]}}}
.m{{font:400 13px M,ui-monospace,Menlo,monospace}} .i{{fill:{t["ink"]}}} .n{{font-weight:500;fill:{t["ink"]}}} .q{{fill:{t["ink3"]}}} .a{{fill:{t["led"]}}}
.b{{animation:b 2.4s steps(1) infinite}} @keyframes b{{50%{{opacity:.25}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="2.5" fill="{t["bg"]}" stroke="{t["line"]}"/>
{body}
</svg>
"""


def text(x, y, s, cls="", end=False):
    return f'<text x="{x}" y="{y}"{f' class="{cls}"' if cls else ""}{' text-anchor="end"' if end else ""}>{E(s)}</text>'


def clip(t, n):
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def fmt(v, nd=0):
    if v is None:
        return "—"
    return f"{v:,.{nd}f}" if isinstance(v, float) else f"{v:,}"


# ------------------------------------------------------------------ cards
def kaze_card(k, W, t):
    phone, pad = W < 600, 18 if W < 600 else 24
    k = k or {}
    day, right = k.get("day"), W - pad
    tests = {"success": "tests passing", "failure": "tests failing"}.get(k.get("ci"), "tests —")
    b = text(pad, 34, "C1", "m q") + text(pad + 30, 34, "kaze 風", "n") + text(right, 34, f"day {fmt(day)} of 60", "m i", True)
    # sixty drive bays, one per day of the build; the latest one is lit
    per = 30 if phone else 60
    step = (W - 2 * pad + 3) / per
    for i in range(60):
        x, y = pad + (i % per) * step, 52 + (i // per) * 24
        done, last = day is not None and i + 1 < day, i + 1 == day
        fill = t["led"] if last else t["ink3"] if done else "none"
        blink = ' class="b"' if last else ""
        b += (f'<rect{blink} x="{x + .5:.1f}" y="{y + .5}" width="{step - 4:.1f}" height="19" rx="1" '
              f'fill="{fill}" stroke="{t["line2"] if fill == "none" else fill}"/>')
    y = 104 + (24 if phone else 0)
    rate = f" ({100 * k['rate']:.1f}%)" if k.get("rate") is not None else ""
    lines = []
    if k.get("title"):
        lines.append((clip(k["title"], 46 if phone else 88), "i"))
    amount = f"{fmt(k.get('curtailed_gwh'), 1)} GWh"
    if phone:
        lines += [(f"{amount} of solar switched off{rate}", ""), (f"{fmt(k.get('areas'))} grid areas, since april {k.get('fy', '—')}", "")]
    else:
        lines += [(f"{amount} of solar switched off across {fmt(k.get('areas'))} grid areas since april {k.get('fy', '—')}{rate}", "")]
    for i, (s, cls) in enumerate(lines):
        b += text(pad, y + i * 24, s, cls)
    y += len(lines) * 24 + 8
    b += text(pad, y, tests, "m a" if k.get("ci") == "failure" else "m q") + text(right, y, f"data to {k.get('last') or '—'}", "m q", True)
    return svg(W, y + 20, t, b, f"kaze, day {fmt(day)} of 60: {amount} of solar power switched off in Japan since april {k.get('fy', '—')}")


def streaks(c):
    if not c:
        return None, None, None
    days = [(d, n) for d, n in c["days"] if d <= TODAY.isoformat()]
    run = cur = longest = 0
    for _, n in days:
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    i = len(days) - 1
    if i >= 0 and days[i][1] == 0:        # today may still be empty: the streak isn't over yet
        i -= 1
    while i >= 0 and days[i][1] > 0:
        cur, i = cur + 1, i - 1
    return sum(1 for _, n in days if n > 0), cur, longest


def activity_card(c, L, W, t):
    phone, pad = W < 600, 18 if W < 600 else 24
    top, total = (L or [])[:4], sum(v for _, v in L or [])
    b, x, inner = "", pad, W - 2 * pad
    shades = [t["ink"], t["ink2"], t["ink3"], t["line2"]]
    b += f'<rect x="{pad}" y="24" width="{inner}" height="8" fill="{t["line"]}"/>'
    for i, (_, v) in enumerate(top):
        w = inner * v / total
        b += f'<rect x="{x:.1f}" y="24" width="{max(1, w - 2):.1f}" height="8" fill="{shades[i]}"/>'
        x += w
    cols = 2 if phone else 4
    for i in range(4):
        cx, cy = pad + (i % cols) * inner / cols, 58 + (i // cols) * 24
        name, v = top[i] if i < len(top) else ("—", None)
        share = f"{100 * v / total:.0f}%" if v is not None else ""
        b += f'<rect x="{cx:.1f}" y="{cy - 9}" width="8" height="8" fill="{shades[i]}"/>' + text(round(cx + 16, 1), cy, name, "i")
        b += text(round(cx + inner / cols - (24 if phone else 40), 1), cy, share, "m q", True)
    y = 82 + (24 if phone else 0)
    b += f'<path d="M{pad} {y - .5}H{W - pad}" stroke="{t["line"]}"/>'
    active, cur, longest = streaks(c)
    facts = [(active, "active days in 12 months"), (cur, "days in a row"), (longest, "longest streak")]
    if phone:
        for i, (v, s) in enumerate(facts):
            b += text(pad, y + 27 + i * 24, s) + text(W - pad, y + 27 + i * 24, fmt(v), "m i", True)
        h = y + 27 + 2 * 24 + 19
    else:
        for i, (v, s) in enumerate(facts):
            b += f'<text x="{pad + i * inner / 3:.1f}" y="{y + 29}"><tspan class="i">{E(fmt(v))}</tspan> {E(s)}</text>'
        h = y + 48
    langs = ", ".join(f"{n} {100 * v / total:.0f}%" for n, v in top) or "—"
    return svg(W, h, t, b, f"languages: {langs}. {fmt(active)} active days in the last 12 months, {fmt(cur)} in a row, longest streak {fmt(longest)}")


def main():
    os.makedirs(OUT, exist_ok=True)
    c, L, k = safe(contributions) if TOKEN else None, safe(languages), safe(kaze)
    for mode, t in THEMES.items():
        for size, W in SIZES.items():
            for name, s in {"kaze": kaze_card(k, W, t), "activity": activity_card(c, L, W, t)}.items():
                p = os.path.join(OUT, f"{name}{mode}{size}.svg")
                old = open(p, encoding="utf-8").read() if os.path.exists(p) else None
                # keep yesterday's card rather than replacing real numbers with "—" when a source fails
                if old and "—" in re.sub(r"<style>.*?</style>", "", s, flags=re.S) and "—" not in re.sub(r"<style>.*?</style>", "", old, flags=re.S):
                    print("kept previous", os.path.basename(p))
                    continue
                with open(p, "w", encoding="utf-8") as f:
                    f.write(s)
    print("cards written")


if __name__ == "__main__":
    main()
