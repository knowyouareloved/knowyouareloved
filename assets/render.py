"""Render a colour-ASCII Mount Fuji at dusk as an animated SVG.

Everything is procedural: each character cell gets a colour and a glyph
picked by brightness. The sun pulses, the sea shimmers and a train
crosses the bottom of the frame. Run: python render.py > fuji.svg
"""
import math
import random

W, H = 96, 40          # character grid
CW, CH = 7.2, 13.0     # cell size in px
RAMP = " .,:;-=+*#%@"
random.seed(7)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hexc(c):
    return "#%02x%02x%02x" % c


def scene(x, y):
    """Return (rgb, brightness 0..1, layer) for a cell."""
    u, v = x / W, y / H
    # sky gradient: indigo at top to warm orange at horizon
    sky = lerp((48, 40, 110), (250, 140, 90), min(1, v / 0.64) ** 1.8)
    horizon = 0.66
    # sun
    sx, sy, sr = 0.70, 0.40, 95.0          # sun radius in px
    d = math.hypot((u - sx) * W * CW, (v - sy) * H * CH)
    # mountain silhouette
    peak_x, peak_y = 0.42, 0.20
    slope = abs(u - peak_x) * 1.25
    ridge = peak_y + slope + 0.015 * math.sin(u * 40)
    if v >= horizon:
        # sea
        t = (v - horizon) / (1 - horizon)
        c = lerp((70, 60, 120), (18, 20, 48), t)
        wave = 0.5 + 0.5 * math.sin(u * 30 + v * 9)
        if abs(u - sx) < 0.07 * (1 - t * 0.6) and random.random() < 0.55:
            return (250, 150, 90), 0.75, "glint"
        return c, 0.25 + 0.35 * wave, "sea"
    if v >= ridge:
        snow_line = peak_y + 0.11 + 0.02 * math.sin(u * 55)
        if v < snow_line:
            return (236, 236, 250), 0.9, "snow"
        t = (v - ridge) / max(0.01, horizon - ridge)
        return lerp((92, 70, 140), (40, 30, 80), t), 0.55 + 0.1 * random.random(), "mount"
    if d < sr:
        return (232, 62, 48), 1.0, "sun"
    if d < sr * 1.6:
        return lerp((240, 110, 70), sky, (d - sr) / (sr * 0.6)), 0.35, "halo"
    star = v < 0.3 and random.random() < 0.025
    if star:
        return (255, 240, 210), 0.6, "star"
    return sky, 0.10 + 0.10 * random.random(), "sky"


def main():
    rows = []
    for y in range(H):
        for x in range(W):
            rgb, b, layer = scene(x, y)
            ch = RAMP[min(len(RAMP) - 1, int(b * (len(RAMP) - 1) + 0.5))]
            if layer == "star":
                ch = "*"
            if ch == " ":
                ch = "."
            if layer in ("sea", "glint"):
                ch = "~" if b > 0.45 else "-"
            rows.append((x, y, ch, hexc(rgb), layer))

    pw, ph = W * CW + 40, H * CH + 70
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {pw:.0f} {ph:.0f}" '
        f'width="{pw:.0f}" height="{ph:.0f}" role="img" '
        'aria-label="Mount Fuji at dusk with a red sun, drawn in colour ASCII">',
        "<style>",
        "text{font:600 12px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre}",
        ".sun{animation:p 4s ease-in-out infinite}",
        "@keyframes p{50%{opacity:.6}}",
        ".sea{animation:s 3s ease-in-out infinite}",
        ".sea2{animation:s 3s ease-in-out -1.5s infinite}",
        "@keyframes s{50%{opacity:.45}}",
        ".star{animation:t 2.2s steps(2) infinite}",
        "@keyframes t{50%{opacity:.2}}",
        ".train{animation:r 9s linear infinite}",
        "@keyframes r{from{transform:translateX(-260px)}to{transform:translateX(" + f"{pw:.0f}" + "px)}}",
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}",
        "</style>",
        f'<rect width="100%" height="100%" rx="14" fill="#0d0e24"/>',
    ]
    groups = {}
    for x, y, ch, col, layer in rows:
        cls = layer
        if layer == "sea":
            cls = "sea" if (x + y) % 2 else "sea2"
        groups.setdefault(cls, []).append((x, y, ch, col))
    for cls, cells in groups.items():
        out.append(f'<g class="{cls}">')
        for x, y, ch, col in cells:
            ch = {"<": "&lt;", "&": "&amp;"}.get(ch, ch)
            out.append(f'<text x="{20 + x * CW:.1f}" y="{30 + y * CH:.1f}" fill="{col}">{ch}</text>')
        out.append("</g>")
    # a little train on the shoreline
    ty = 30 + (H - 3) * CH
    out.append(f'<g class="train"><rect x="-4" y="{ty-11:.0f}" width="190" height="15" fill="#0d0e24" opacity=".85"/><text x="0" y="{ty:.0f}" fill="#f4f1e8">[■■]=[■■]=[■■]=[■■]&gt;</text></g>')
    out.append(
        f'<text x="20" y="{ph - 14:.0f}" fill="#8f8ab8">hiro@tokyo ~ $ ./sunset --from madrid</text>'
    )
    out.append("</svg>")
    print("\n".join(out))


if __name__ == "__main__":
    main()
