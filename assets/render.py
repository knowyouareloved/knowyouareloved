"""Render a rotating 3D Mount Fuji as colour ASCII, packed into one animated SVG.

How it works
  1. Fuji is a procedural heightfield: a concave stratovolcano profile, a
     crater on the summit, radial gullies, the Hoei crater on one flank (so
     the spin is visible), snow with ragged streaks, and forest at the base.
  2. For every frame the mountain is turned about its vertical axis and every
     character cell casts a ray from a slightly raised perspective camera.
     Rays are marched against the heightfield (numpy, all cells at once).
  3. Hits are Lambert-shaded by a warm low sun, then turned into a glyph from
     a brightness ramp and a colour from a small quantised palette.
  4. The sky, sun, stars and sea are drawn once. Each frame only holds the
     cells the mountain covers (plus sky cells it uncovers), with same-colour
     runs collapsed into one <tspan>. Frames are shown one at a time with a
     stepped CSS animation, so it plays inside a GitHub README <img>.

Run:   python render.py > fuji.svg
Debug: python render.py --frame 12 > frame12.svg   (one static frame)
"""
import math
import sys

import numpy as np

COLS, ROWS = 100, 44          # character grid
CW, CH = 7.2, 13.0            # cell size in px (12px monospace)
FRAMES = 60                   # 6 degrees per frame
PERIOD = 12.0                 # seconds per revolution
PAD_X, PAD_Y = 20, 26
RAMP = ".,:;-=+*#%@"
HORIZON = 0.70                # fraction of rows where the sea starts

# ---------------------------------------------------------------- the volcano
R_BASE = 1.0                  # base radius (world units)
H_PEAK = 0.74                 # summit height
R_CRATER = 0.075              # crater rim radius
HOEI_THETA = 2.2              # angle of the Hoei crater on the south-east flank


def height(x, z, spin):
    """Height of Fuji at world (x, z) after spinning the mountain by `spin`."""
    r = np.sqrt(x * x + z * z)
    th = np.arctan2(z, x) - spin
    t = np.clip(r / R_BASE, 0, 1.2)
    # concave profile: steep near the top, flaring at the base
    h = H_PEAK * np.clip(1 - t, 0, 1) ** 1.85
    # flattened summit with a shallow crater dip inside the rim
    rim = H_PEAK * (1 - R_CRATER / R_BASE) ** 1.85
    h = np.where(r < R_CRATER, rim - 0.035 * (1 - r / R_CRATER) ** 2, h)
    # radial gullies (strongest mid-slope)
    band = np.clip(t, 0, 1) * np.clip(1 - t, 0, 1) * 4
    h = h + 0.012 * band * np.sin(13 * th + 3 * np.sin(5 * th))
    # Hoei crater: a scooped bowl on one flank
    hx, hz = 0.36 * np.cos(HOEI_THETA), 0.36 * np.sin(HOEI_THETA)
    sx = r * np.cos(th) - hx
    sz = r * np.sin(th) - hz
    d = np.sqrt(sx * sx + sz * sz)
    h = h - 0.07 * np.exp(-(d / 0.11) ** 2) + 0.03 * np.exp(-((d - 0.14) / 0.04) ** 2)
    return np.where(r < R_BASE * 1.02, np.maximum(h, 0), 0.0)


def snowline(x, z, spin):
    r = np.sqrt(x * x + z * z)
    th = np.arctan2(z, x) - spin
    base = 0.30
    g = np.sin(17 * th + 2 * np.sin(3 * th)) + 0.6 * np.sin(31 * th + 1.3)
    streak = np.clip(g, 0, None) ** 2 * 0.09
    return base - streak + 0.04 * np.sin(2 * th)


# ------------------------------------------------------------------- palette
PALETTE = {
    # sky / scenery (static layer)
    "sky0": "#2a2560", "sky1": "#3d2f72", "sky2": "#5a3a7a", "sky3": "#8a4a78",
    "sky4": "#c25e6e", "sky5": "#ec8a62", "star": "#fff1d6",
    "sun": "#e8402e", "halo": "#f0745a",
    "sea0": "#4a3f86", "sea1": "#2c2a62", "sea2": "#1a1b44", "glint": "#ffa36a",
    # mountain
    "snow0": "#7f86b8", "snow1": "#b4bbe0", "snow2": "#e4e7fa", "snow3": "#fff6ee",
    "rock0": "#3b2d6c", "rock1": "#553a86", "rock2": "#6a4386", "rock3": "#b0587a",
    "rock4": "#ee8a5c", "forest0": "#123a3a", "forest1": "#1f5a4e",
    "dim": "#8f8ab8", "train": "#f4f1e8",
}
NAMES = list(PALETTE)
CLS = {n: f"c{i}" for i, n in enumerate(NAMES)}


# -------------------------------------------------------------------- camera
CAM = np.array([0.0, 0.22, 2.7])
TARGET = np.array([0.0, 0.47, 0.0])
FOV = 0.315                    # half-width of the view plane


def camera_rays():
    fwd = TARGET - CAM
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    aspect = (ROWS * CH) / (COLS * CW)
    xs = (np.arange(COLS) + 0.5) / COLS * 2 - 1
    ys = 1 - (np.arange(ROWS) + 0.5) / ROWS * 2
    X, Y = np.meshgrid(xs * FOV, ys * FOV * aspect)
    d = fwd[None, None, :] + X[..., None] * right + Y[..., None] * up
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


DIRS = camera_rays()
LIGHT = np.array([0.85, 0.5, 0.3])      # warm low sun, front-right
LIGHT /= np.linalg.norm(LIGHT)


def render_mountain(spin):
    """Return dict (row, col) -> (glyph, colour name) for cells hitting Fuji."""
    d = DIRS.reshape(-1, 3)
    n = d.shape[0]
    t = np.full(n, 0.8)
    hit = np.zeros(n, bool)
    alive = np.ones(n, bool)
    for _ in range(260):
        p = CAM + d * t[:, None]
        h = height(p[:, 0], p[:, 2], spin)
        below = (p[:, 1] <= h) & alive & (h > 0.004)
        hit |= below
        alive &= ~below
        alive &= (t < 5.5) & (p[:, 1] > -0.002)
        hit &= ~((p[:, 1] < -0.002) & ~below & ~hit)
        if not alive.any():
            break
        step = np.clip((p[:, 1] - h) * 0.45, 0.004, 0.05)
        t = np.where(alive, t + step, t)
    # refine hits by a few bisection steps
    lo = t - 0.05
    hi = t.copy()
    for _ in range(8):
        mid = (lo + hi) / 2
        p = CAM + d * mid[:, None]
        inside = p[:, 1] <= height(p[:, 0], p[:, 2], spin)
        hi = np.where(inside, mid, hi)
        lo = np.where(inside, lo, mid)
    p = CAM + d * hi[:, None]
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    e = 0.006
    hx = (height(x + e, z, spin) - height(x - e, z, spin)) / (2 * e)
    hz = (height(x, z + e, spin) - height(x, z - e, spin)) / (2 * e)
    nrm = np.stack([-hx, np.ones_like(hx), -hz], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    lam = np.clip(nrm @ LIGHT, 0, 1)
    sky = np.clip(nrm[:, 1], 0, 1)
    snow = y > snowline(x, z, spin) * H_PEAK / 0.62 + 0.06
    r = np.sqrt(x * x + z * z)
    forest = (y < 0.035) & (r > 0.7)

    out = {}
    for i in np.nonzero(hit)[0]:
        row, col = divmod(int(i), COLS)
        L = float(lam[i])
        if snow[i]:
            v = 0.3 + 0.7 * L
            name = "snow0" if v < 0.42 else "snow1" if v < 0.62 else "snow2" if v < 0.85 else "snow3"
            v = 0.62 + 0.38 * v
        elif forest[i]:
            v = 0.25 + 0.4 * L
            name = "forest0" if L < 0.5 else "forest1"
        else:
            v = 0.1 + 0.9 * L
            name = ("rock0" if v < 0.3 else "rock1" if v < 0.48 else
                    "rock2" if v < 0.66 else "rock3" if v < 0.82 else "rock4")
            v = 0.1 + 0.62 * v
        k = min(len(RAMP) - 1, int(v * (len(RAMP) - 1) + 0.5))
        out[(row, col)] = (RAMP[max(3, k)], name)
    return out


# ---------------------------------------------------------- static background
def background():
    """Sky gradient, stars, sun, and a sea that is the real y=0 plane."""
    rng = np.random.default_rng(11)
    cells = {}
    sun_c, sun_r = (79, 7.5), 3.9            # col, row, radius in rows
    for row in range(ROWS):
        for col in range(COLS):
            d = DIRS[row, col]
            if d[1] < -1e-4:                  # ray hits the sea plane
                t = -CAM[1] / d[1]
                x, z = CAM[0] + d[0] * t, CAM[2] + d[2] * t
                near = min(1.0, t / 12)
                name = "sea2" if near < 0.18 else "sea1" if near < 0.45 else "sea0"
                wave = math.sin(z * 9 + math.sin(x * 3) * 2) + 0.6 * math.sin(x * 5 - z * 2)
                ch = "~" if wave > 0.4 else "-" if wave > -0.6 else "."
                if abs(col - sun_c[0]) < 1.2 + 4.5 * near and rng.random() < 0.5 + 0.4 * near:
                    name, ch = "glint", "~"
                cells[(row, col)] = (ch, name)
                continue
            dx = (col - sun_c[0]) * CW / CH
            dy = row - sun_c[1]
            dd = math.hypot(dx, dy)
            if dd < sun_r:
                cells[(row, col)] = ("@" if dd < sun_r - 0.8 else "#", "sun")
                continue
            if dd < sun_r * 1.5:
                cells[(row, col)] = (";", "halo")
                continue
            elev = d[1]                        # 0 at horizon, ~0.2 at top
            v = 1 - min(1, max(0, elev / 0.22))
            name = ("sky0" if v < 0.3 else "sky1" if v < 0.5 else "sky2" if v < 0.66 else
                    "sky3" if v < 0.8 else "sky4" if v < 0.92 else "sky5")
            if v < 0.6 and rng.random() < 0.03:
                cells[(row, col)] = ("*", "star")
            else:
                cells[(row, col)] = (":" if v > 0.85 else "." if (col + row) % 3 else ",", name)
    return cells


# ----------------------------------------------------------------- SVG output
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def rows_to_svg(cells):
    """cells: (row, col) -> (ch, colour). Collapse same-colour runs per row."""
    out = []
    by_row = {}
    for (r, c), v in cells.items():
        by_row.setdefault(r, []).append((c, v))
    for r in sorted(by_row):
        items = sorted(by_row[r])
        spans = []
        run = None
        for c, (ch, name) in items:
            if run and run[2] == name and run[0] + len(run[1]) == c:
                run[1] += ch
            else:
                if run:
                    spans.append(run)
                run = [c, ch, name]
        spans.append(run)
        y = PAD_Y + r * CH
        # only pin x where a run doesn't continue straight on from the last one;
        # contiguous runs flow on at the monospace advance (12px * 0.6 = 7.2px)
        parts, prev_end = [], None
        for c, s, n in spans:
            xa = "" if c == prev_end else f' x="{PAD_X + c * CW:.1f}"'
            parts.append(f'<tspan{xa} class="{CLS[n]}">{esc(s)}</tspan>')
            prev_end = c + len(s)
        parts = "".join(parts)
        out.append(f'<text y="{y:.0f}">{parts}</text>')
    return "".join(out)


def build(single=None):
    bg = background()
    spins = [2 * math.pi * k / FRAMES for k in range(FRAMES)]
    if single is not None:
        spins = [spins[single % FRAMES]]
    frames = [render_mountain(s) for s in spins]
    union = set().union(*[set(f) for f in frames])
    static = {k: v for k, v in bg.items() if k not in union}

    pw, ph = COLS * CW + 2 * PAD_X, ROWS * CH + PAD_Y + 38
    css = ["text{font:600 12px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}"]
    css += [f".{CLS[n]}{{fill:{c}}}" for n, c in PALETTE.items()]
    if single is None:
        step = 100 / FRAMES
        css += [
            f"g.f{{visibility:hidden;animation:k {PERIOD}s step-end infinite}}",
            f"@keyframes k{{0%{{visibility:visible}}{step:.4f}%,100%{{visibility:hidden}}}}",
            "g.f0{visibility:visible}",
            ".train{animation:tr 11s linear infinite}",
            f"@keyframes tr{{from{{transform:translateX(-230px)}}to{{transform:translateX({pw:.0f}px)}}}}",
            "@media (prefers-reduced-motion:reduce){g.f,.train{animation:none}g.f0{visibility:visible}}",
        ]
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {pw:.0f} {ph:.0f}" width="{pw:.0f}" height="{ph:.0f}" '
        'role="img" aria-label="Mount Fuji turning slowly in 3D at dusk, drawn in colour ASCII">',
        "<style>" + "".join(css) + "</style>",
        f'<rect width="100%" height="100%" rx="14" fill="#0d0e24"/>',
        rows_to_svg(static),
    ]
    dt = PERIOD / FRAMES
    for k, f in enumerate(frames):
        cells = dict(f)
        for key in union - set(f):          # sky the mountain uncovers this frame
            cells[key] = bg[key]
        cls = "f f0" if k == 0 else "f"
        delay = "" if single is not None else f' style="animation-delay:{k * dt - PERIOD:.3f}s"'
        if single is not None:
            cls = "s"
        out.append(f'<g class="{cls}"{delay}>{rows_to_svg(cells)}</g>')
    ty = PAD_Y + (ROWS - 2) * CH
    if single is None:
        out.append(
            f'<g class="train"><rect x="-4" y="{ty - 11:.0f}" width="186" height="15" fill="#0d0e24" opacity=".85"/>'
            f'<text x="0" y="{ty:.0f}" class="{CLS["train"]}">[■■]=[■■]=[■■]=[■■]&gt;</text></g>'
        )
    out.append(f'<text x="{PAD_X}" y="{ph - 14:.0f}" class="{CLS["dim"]}">hiro@tokyo ~ $ ./sunset --from madrid</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    single = None
    if "--frame" in sys.argv:
        single = int(sys.argv[sys.argv.index("--frame") + 1])
    sys.stdout.write(build(single))
