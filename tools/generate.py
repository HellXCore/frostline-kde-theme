#!/usr/bin/env python3
"""Frostline theme generator: color schemes, Plasma style, look-and-feel packages.

Everything worth configuring is located in the "TOKENS" block. After making changes:
    ./install.sh --no-deps
"""
import json, sys
from pathlib import Path

# ─── ТОКЕНЫ ──────────────────────────────────────────────────────────────────
ACCENT = "92,170,214"                               # "glacial" blue
WINDOW_ALPHA = {"active": 219, "inactive": 240}     # window title bars/toolbars, 0..255
# Two radii. A large one for surfaces (equal to the radius of the Darkly window: CornerRadius 8 × 2),
# and a small one for everything contained within them, as well as for tooltips.
SURFACE, ELEMENT = 16, 8
RADIUS = {"surface": SURFACE, "element": ELEMENT,
          "panel": SURFACE, "dialog": SURFACE, "widget": SURFACE, "tooltip": ELEMENT}
# density of the frosted glass in the shell: the lower it is, the more pronounced the refraction becomes
FILL = {"panel": .68, "dialog": .74, "tooltip": .82, "widget": .78, "solid": .97}
RIM = {"top": .24, "side": .11, "bottom": .07}    # световая кромка 1px

SCHEMES = {
    "dark": dict(id="FrostlineDark", name="Frostline Dark", lnf="org.frostline.dark",
                 window="30,32,38", view="24,26,31", alt="34,37,44", button="44,48,56",
                 tooltip="36,39,47", text="236,239,244", dim="160,167,180",
                 title="28,30,36", title_off="34,36,42", icons="breeze-dark",
                 cursor="Bibata-Modern-Ice", sel_text="12,18,24"),
    "light": dict(id="FrostlineLight", name="Frostline Light", lnf="org.frostline.light",
                  window="240,242,246", view="252,253,254", alt="243,245,248",
                  button="250,251,253", tooltip="248,249,251", text="28,31,38",
                  dim="92,99,112", title="236,239,244", title_off="244,245,248",
                  icons="breeze", cursor="Bibata-Modern-Classic", sel_text="8,14,20"),
}


def color_scheme(s):
    def group(name, bg, alt, fg=s["text"], dim=s["dim"]):
        light = s["id"].endswith("Light")
        return f"""[Colors:{name}]
BackgroundAlternate={alt}
BackgroundNormal={bg}
DecorationFocus={ACCENT}
DecorationHover={ACCENT}
ForegroundActive={ACCENT}
ForegroundInactive={dim}
ForegroundLink={"20,104,160" if light else "120,190,232"}
ForegroundNegative={"190,40,60" if light else "240,108,118"}
ForegroundNeutral={"160,90,0" if light else "240,166,80"}
ForegroundNormal={fg}
ForegroundPositive={"20,125,70" if light else "92,200,140"}
ForegroundVisited={"105,80,150" if light else "172,150,214"}
"""
    groups = [
        group("Button", s["button"], s["alt"]),
        group("Complementary", s["window"], s["alt"]),
        group("Selection", ACCENT, ACCENT, s["sel_text"], s["sel_text"]),
        group("Tooltip", s["tooltip"], s["alt"]),
        group("View", s["view"], s["alt"]),
        group("Window", s["window"], s["alt"]),
    ]
    # [Colors:Header] Intentionally not: in that case, both KWin and Darkly take the transparency setting from [WM].
    return f"""[ColorEffects:Disabled]
Color=56,56,56
ColorAmount=0
ColorEffect=0
ContrastAmount=0.65
ContrastEffect=1
IntensityAmount=0.1
IntensityEffect=2

[ColorEffects:Inactive]
ChangeSelectionColor=true
Color=112,111,110
ColorAmount=0.025
ColorEffect=2
ContrastAmount=0.1
ContrastEffect=2
Enable=false
IntensityAmount=0
IntensityEffect=0

{chr(10).join(groups)}
[General]
ColorScheme={s["id"]}
Name={s["name"]}
shadeSortColumn=true

[KDE]
contrast=4

[WM]
activeBackground={s["title"]},{WINDOW_ALPHA["active"]}
activeBlend={s["text"]}
activeForeground={s["text"]}
inactiveBackground={s["title_off"]},{WINDOW_ALPHA["inactive"]}
inactiveBlend={s["dim"]}
inactiveForeground={s["dim"]}
"""


# ─── SVG (9-slice FrameSvg) ──────────────────────────────────────────────────
STYLE = """<style type="text/css" id="current-color-scheme">
.ColorScheme-Text{color:#eceff4}.ColorScheme-Background{color:#1e2026}
.ColorScheme-Highlight{color:#5caad6}
</style>"""


def bg(d, op):
    return f'<path class="ColorScheme-Background" fill="currentColor" fill-opacity="{op}" d="{d}"/>'


def rim(d, op):
    # The border is implemented as a fill, not a stroke: Qt adds the stroke width to the element's dimensions,
    # resulting in 14.5px instead of 14px for KSvg, which causes parts of the border to overlap.
    return f'<path class="ColorScheme-Text" fill="currentColor" fill-opacity="{op}" d="{d}"/>'


def rect(x, y, w, h):
    return f"M{x},{y}h{w}v{h}h{-w}z"


def frame(prefix, oy, R, op, mask=False, edge=True, C=32):
    """Nine elements of a matte panel. op — fill density."""
    o, out = 0, []
    L = R + C
    paint = (lambda d: f'<path fill="#000" d="{d}"/>') if mask else (lambda d: bg(d, op))
    line = (lambda d, a: "") if (mask or not edge) else rim

    def el(name, *parts):
        out.append(f'<g id="{prefix}{name}">{"".join(parts)}</g>')

    def pt(cx, cy, deg, r):
        import math
        a = math.radians(deg)
        return f"{cx + r * math.cos(a):.3f},{cy + r * math.sin(a):.3f}"

    def corner(name, x, y, cx, cy, start, levels):
        a, b = pt(cx, cy, start, R), pt(cx, cy, start + 90, R)
        d = f"M{cx},{cy}L{a}A{R},{R} 0 0 1 {b}z"
        def ring(a0, a1):
            return (f"M{pt(cx, cy, a0, R)}A{R},{R} 0 0 1 {pt(cx, cy, a1, R)}"
                    f"L{pt(cx, cy, a1, R-1)}A{R-1},{R-1} 0 0 0 {pt(cx, cy, a0, R-1)}z")
        arcs = [line(ring(start + 30*i, start + 30*(i+1)), lv) for i, lv in enumerate(levels)]
        el(name, paint(d), *arcs)

    mid = (RIM["top"] + RIM["side"]) / 2
    low = (RIM["bottom"] + RIM["side"]) / 2
    X, Y = o, oy
    corner("topleft", X, Y, X+R, Y+R, 180, [RIM["side"], mid, RIM["top"]])
    corner("topright", X+L, Y, X+L, Y+R, 270, [RIM["top"], mid, RIM["side"]])
    corner("bottomright", X+L, Y+L, X+L, Y+L, 0, [RIM["side"], low, RIM["bottom"]])
    corner("bottomleft", X, Y+L, X+R, Y+L, 90, [RIM["bottom"], low, RIM["side"]])
    el("top", paint(rect(X+R, Y, C, R)), line(rect(X+R, Y, C, 1), RIM["top"]))
    el("bottom", paint(rect(X+R, Y+L, C, R)), line(rect(X+R, Y+L+R-1, C, 1), RIM["bottom"]))
    el("left", paint(rect(X, Y+R, R, C)), line(rect(X, Y+R, 1, C), RIM["side"]))
    el("right", paint(rect(X+L, Y+R, R, C)), line(rect(X+L+R-1, Y+R, 1, C), RIM["side"]))
    el("center", paint(rect(X+R, Y+R, C, C)))
    return "".join(out)


def shadow(oy, R, S, strength, C=32):
    """Soft shadow around the frame (shadow- prefix)."""
    X, Y, T = 400, oy, R + S
    defs, out = [], []
    stops = (f'<stop offset="0" stop-opacity="{strength}"/>'
             f'<stop offset=".45" stop-opacity="{strength*.32:.3f}"/>'
             f'<stop offset="1" stop-opacity="0"/>')

    def lin(i, x1, y1, x2, y2):
        defs.append(f'<linearGradient id="g{oy}{i}" gradientUnits="userSpaceOnUse" '
                    f'x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{stops}</linearGradient>')

    def radial(i, cx, cy):
        k = R / T
        st = (f'<stop offset="{k:.3f}" stop-opacity="{strength}"/>'
              f'<stop offset="{k+(1-k)*.45:.3f}" stop-opacity="{strength*.32:.3f}"/>'
              f'<stop offset="1" stop-opacity="0"/>')
        defs.append(f'<radialGradient id="g{oy}{i}" gradientUnits="userSpaceOnUse" '
                    f'cx="{cx}" cy="{cy}" fx="{cx}" fy="{cy}" r="{T}">{st}</radialGradient>')

    def el(name, d, i):
        out.append(f'<path id="shadow-{name}" fill="url(#g{oy}{i})" d="{d}"/>')

    far = T + C
    radial(0, X+T, Y+T); radial(1, X+far, Y+T); radial(2, X+far, Y+far); radial(3, X+T, Y+far)
    lin(4, 0, Y+S, 0, Y); lin(5, 0, Y+far+R, 0, Y+far+T)
    lin(6, X+S, 0, X, 0); lin(7, X+far+R, 0, X+far+T, 0)
    # corners: square minus an inner rounded quarter
    el("topleft", f"M{X},{Y}h{T}v{S}a{R},{R} 0 0 0 {-R},{R}h{-S}z", 0)
    el("topright", f"M{X+far+T},{Y}v{T}h{-S}a{R},{R} 0 0 0 {-R},{-R}v{-S}z", 1)
    el("bottomright", f"M{X+far+T},{Y+far+T}h{-T}v{-S}a{R},{R} 0 0 0 {R},{-R}h{S}z", 2)
    el("bottomleft", f"M{X},{Y+far+T}v{-T}h{S}a{R},{R} 0 0 0 {R},{R}v{S}z", 3)
    el("top", rect(X+T, Y, C, S), 4)
    el("bottom", rect(X+T, Y+far+R, C, S), 5)
    el("left", rect(X, Y+T, S, C), 6)
    el("right", rect(X+far+R, Y+T, S, C), 7)
    for side in ("top", "bottom"):
        out.append(f'<rect id="shadow-hint-{side}-margin" x="600" y="{oy}" width="4" height="{S}" opacity="0"/>')
    for side in ("left", "right"):
        out.append(f'<rect id="shadow-hint-{side}-margin" x="620" y="{oy}" width="{S}" height="4" opacity="0"/>')
    return "".join(defs), "".join(out)


def margins(m):
    out = []
    for i, side in enumerate(("top", "bottom", "left", "right")):
        w, h = (4, m) if side in ("top", "bottom") else (m, 4)
        out.append(f'<rect id="hint-{side}-margin" x="{700+i*30}" y="0" width="{w}" height="{h}" opacity="0"/>')
    return "".join(out)


def svg(R, op, margin, sh_size=0, sh_alpha=0.0):
    defs, sh = shadow(300, R, sh_size, sh_alpha) if sh_size else ("", "")
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="860" height="520">'
            f'{STYLE}<defs>{defs}</defs>{frame("", 0, R, op)}{frame("mask-", 150, R, 1, mask=True)}'
            f'{sh}{margins(margin)}'
            '<rect id="hint-stretch-borders" x="840" y="0" width="4" height="4" opacity="0"/></svg>')


def viewitem():
    """Выделение и наведение в меню и списках: малый радиус, та же 1px кромка, один акцент."""
    R, C, M = ELEMENT, 32, 6   # M — use the same indentation as in Darkly, so the layout doesn't break
    looks = {  # prefix: (color, fill, edge)
        "normal": ("Text", 0, 0),
        "hover": ("Text", .08, .08),
        "selected": ("Highlight", .24, .55),
        "selected+hover": ("Highlight", .32, .65),
    }
    out = []
    for row, (prefix, (color, fill, edge)) in enumerate(looks.items()):
        y = row * 100

        def paint(d, op):
            return f'<path class="ColorScheme-{color}" fill="currentColor" fill-opacity="{op}" d="{d}"/>'

        def el(name, d, rim_d):
            out.append(f'<g id="{prefix}-{name}">{paint(d, fill)}{paint(rim_d, edge)}</g>')

        L, a = R + C, R - 1
        el("topleft", f"M{R},{y+R}H0A{R},{R} 0 0 1 {R},{y}z",
           f"M0,{y+R}A{R},{R} 0 0 1 {R},{y}V{y+1}A{a},{a} 0 0 0 1,{y+R}z")
        el("topright", f"M{L},{y+R}V{y}A{R},{R} 0 0 1 {L+R},{y+R}z",
           f"M{L},{y}A{R},{R} 0 0 1 {L+R},{y+R}H{L+R-1}A{a},{a} 0 0 0 {L},{y+1}z")
        el("bottomright", f"M{L},{y+L}H{L+R}A{R},{R} 0 0 1 {L},{y+L+R}z",
           f"M{L+R},{y+L}A{R},{R} 0 0 1 {L},{y+L+R}V{y+L+R-1}A{a},{a} 0 0 0 {L+R-1},{y+L}z")
        el("bottomleft", f"M{R},{y+L}V{y+L+R}A{R},{R} 0 0 1 0,{y+L}z",
           f"M{R},{y+L+R}A{R},{R} 0 0 1 0,{y+L}H1A{a},{a} 0 0 0 {R},{y+L+R-1}z")
        el("top", rect(R, y, C, R), rect(R, y, C, 1))
        el("bottom", rect(R, y+L, C, R), rect(R, y+L+R-1, C, 1))
        el("left", rect(0, y+R, R, C), rect(0, y+R, 1, C))
        el("right", rect(L, y+R, R, C), rect(L+R-1, y+R, 1, C))
        out.append(f'<path id="{prefix}-center" class="ColorScheme-{color}" fill="currentColor" '
                   f'fill-opacity="{fill}" d="{rect(R, y+R, C, C)}"/>')
        for i, side in enumerate(("top", "bottom", "left", "right")):
            w, h = (4, M) if side in ("top", "bottom") else (M, 4)
            out.append(f'<rect id="{prefix}-hint-{side}-margin" x="{100+i*20}" y="{y}" '
                       f'width="{w}" height="{h}" opacity="0"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="420">{STYLE}{"".join(out)}'
            '<rect id="hint-stretch-borders" x="190" y="0" width="4" height="4" opacity="0"/></svg>')


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def plasma_style(root):
    d = root / "plasma/desktoptheme/frostline"
    parts = {
        # file: (radius, density, offset, shadow size, shadow strength)
        "widgets/panel-background": ("panel", "panel", 4, 18, .30),
        "dialogs/background": ("dialog", "dialog", 8, 28, .38),
        "widgets/tooltip": ("tooltip", "tooltip", 8, 14, .30),
        "widgets/background": ("widget", "widget", 8, 14, .24),
    }
    for name, (r, f, m, ss, sa) in parts.items():
        write(d / f"{name}.svg", svg(RADIUS[r], FILL[f], m, ss, sa))
        write(d / f"solid/{name}.svg", svg(RADIUS[r], FILL["solid"], m, ss, sa))
    write(d / "widgets/viewitem.svg", viewitem())
    write(d / "metadata.json", json.dumps({"KPlugin": {
        "Id": "frostline", "Name": "Frostline", "Version": "0.2.0", "License": "GPL-2.0-or-later",
        "Description": "Frosted glass with an illuminated edge on top of Darkly",
        "Description[ru]": "Матовое стекло со световой кромкой поверх Darkly"},
        "X-Plasma-API-Minimum-Version": "6.0"}, ensure_ascii=False, indent=2))
    write(d / "plasmarc", """[Settings]
FallbackTheme=darkly

[BlurBehindEffect]
enabled=true

[ContrastEffect]
enabled=false

[AdaptiveTransparency]
enabled=false
""")


def look_and_feel(root, s):
    d = root / "plasma/look-and-feel" / s["lnf"]
    write(d / "metadata.json", json.dumps({
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {"Id": s["lnf"], "Name": s["name"], "Version": "0.1",
                    "License": "GPL-2.0-or-later",
                    "Description": "Acrylic glass: Darkly + Better Blur DX + Bibata",
                    "Description[ru]": "Acrylic-стекло: Darkly + Better Blur DX + Bibata"},
        "X-Plasma-APIVersion": "2"}, ensure_ascii=False, indent=2))
    # The `contents/layouts` file is intentionally absent: a theme cannot physically affect the panels.
    write(d / "contents/defaults", f"""[kdeglobals][KDE]
widgetStyle=Darkly

[kdeglobals][General]
ColorScheme={s["id"]}

[kdeglobals][Icons]
Theme={s["icons"]}

[plasmarc][Theme]
name=frostline

[kcminputrc][Mouse]
cursorTheme={s["cursor"]}

[kwinrc][org.kde.kdecoration2]
library=org.kde.darkly
theme=Darkly
""")


def main(out):
    root = Path(out)
    for s in SCHEMES.values():
        write(root / f'color-schemes/{s["id"]}.colors', color_scheme(s))
        look_and_feel(root, s)
    plasma_style(root)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build")
