#!/usr/bin/env python3
"""Themes for third-party applications that use the same palette as Plasma (tools/generate.py).

  palettes.py konsole  <dir>                    Konsole color schemes
  palettes.py firefox  dark|light|remove        userChrome.css in all profiles
  palettes.py telegram <night.tdesktop-theme>   <output .tdesktop-palette>
"""
import colorsys, os, re, sys, zipfile
from pathlib import Path

import generate as g

RADIUS_ELEMENT, RADIUS_SURFACE = 8, 16
MARK = "/* frostline */"
JS_MARK = "// frostline"


def rgb(s):
    return tuple(int(v) for v in s.split(",")[:3])


def hexc(s):
    return "#%02x%02x%02x" % rgb(s)


def t(ru, en):
    """Message in the language chosen by lib/common.sh (or by the locale when run directly)."""
    lang = os.environ.get("FROSTLINE_LANG") or os.environ.get("LANG", "")
    return ru if lang.startswith("ru") else en


def konsole(out):
    for s in g.SCHEMES.values():
        light = s["id"].endswith("Light")
        ansi = (["35,38,45", "190,40,60", "20,125,70", "160,90,0", "30,100,175", "135,70,150", "0,120,135", "110,115,125"]
                if light else
                ["60,65,76", "240,108,118", "92,200,140", "240,190,100", g.ACCENT, "190,150,230", "80,200,205", "200,206,218"])
        sec = [("Background", s["view"]), ("Foreground", s["text"])] + [(f"Color{i}", c) for i, c in enumerate(ansi)]
        text = "".join(f"[{n}{suffix}]\nColor={c}\n\n" for n, c in sec for suffix in ("", "Intense", "Faint"))
        text += f"[General]\nDescription={s['name']}\nOpacity=1\n"
        g.write(Path(out) / f"{s['id']}.colorscheme", text)


def firefox_css(variant):
    s = g.SCHEMES[variant]
    v = {
        ("--toolbox-background-color", "--lwt-accent-color", "--toolbox-bgcolor"): hexc(s["title"]),
        ("--toolbar-background-color", "--toolbar-bgcolor", "--tab-background-color-selected",
         "--tab-selected-bgcolor"): hexc(s["window"]),
        ("--toolbar-field-background-color", "--toolbar-field-focus-background-color"): hexc(s["view"]),
        ("--panel-background-color", "--arrowpanel-background"): hexc(s["tooltip"]),
        ("--toolbar-text-color", "--toolbar-color", "--lwt-text-color", "--toolbar-field-color"): hexc(s["text"]),
        ("--color-accent-primary", "--focus-outline-color"): "#%02x%02x%02x" % rgb(g.ACCENT),
        ("--tab-border-radius", "--toolbarbutton-border-radius", "--border-radius-medium",
         "--panel-menuitem-border-radius"): f"{RADIUS_ELEMENT}px",
        ("--arrowpanel-border-radius", "--popup-border-radius"): f"{RADIUS_SURFACE}px",
    }
    body = "".join(f"  {name}: {val} !important;\n" for names, val in v.items() for name in names)
    return (":root {\n" + body + "}\n"
            "#navigator-toolbox, #nav-bar, #TabsToolbar { background-image: none !important; }\n")


def profiles():
    home = Path.home()
    seen = set()
    for root in (home / ".mozilla/firefox", home / ".config/mozilla/firefox"):
        ini = root / "profiles.ini"
        if not ini.is_file():
            continue
        for m in re.finditer(r"^Path=(.+)$", ini.read_text(errors="replace"), re.M):
            p = Path(m[1].strip())
            p = p if p.is_absolute() else root / p
            if p.is_dir() and p not in seen:
                seen.add(p)
                yield p


def edit(path, mark, line, first):
    """Adds or removes (line=None) our string, without affecting the rest."""
    old = path.read_text(encoding="utf-8", errors="surrogateescape") if path.exists() else ""
    lines = [l for l in old.splitlines() if mark not in l]
    if line:
        lines = [line] + lines if first else lines + [line]
    if lines:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", errors="surrogateescape")
    elif path.exists():
        path.unlink()


def firefox(variant):
    n = 0
    for p in profiles():
        chrome = p / "chrome"
        if variant == "remove":
            if not (chrome / "frostline.css").exists():
                continue
            (chrome / "frostline.css").unlink()
            edit(chrome / "userChrome.css", MARK, None, True)
            edit(p / "user.js", JS_MARK, None, False)
        else:
            chrome.mkdir(exist_ok=True)
            (chrome / "frostline.css").write_text(firefox_css(variant))
            # @import only works at the beginning of a file
            edit(chrome / "userChrome.css", MARK, f'@import url("frostline.css"); {MARK}', True)
            edit(p / "user.js", JS_MARK,
                 f'user_pref("toolkit.legacyUserProfileCustomizations.stylesheets", true); {JS_MARK}', False)
        n += 1
    print(t(f"Firefox: профилей обработано: {n}", f"Firefox: profiles processed: {n}"))


def telegram(source, out):
    """We take Telegram’s native night theme and recolor the blue tones to match our own palette."""
    with zipfile.ZipFile(source) as z:
        text = z.read("colors.tdesktop-theme").decode()
    s = g.SCHEMES["dark"]
    ramp = [(0.09, rgb(s["view"])), (0.13, rgb(s["window"])), (0.18, rgb(s["alt"])),
            (0.24, rgb(s["button"])), (0.55, rgb(s["dim"]))]
    ah, _, asat = colorsys.rgb_to_hls(*(c / 255 for c in rgb(g.ACCENT)))

    def recolor(m):
        raw = m[1]
        r, gr, b = (int(raw[i:i + 2], 16) / 255 for i in (0, 2, 4))
        h, l, sat = colorsys.rgb_to_hls(r, gr, b)
        if not 0.52 <= h <= 0.66 or sat < 0.05 or l > 0.8:
            return m[0]  # we keep white, red, green, etc.
        if l <= 0.55 and (l < 0.27 or sat < 0.3):  # neutral backgrounds and subdued text
            hi = next((i for i, (x, _) in enumerate(ramp) if x >= l), len(ramp) - 1)
            lo = max(hi - 1, 0)
            (x0, c0), (x1, c1) = ramp[lo], ramp[hi]
            t = 0 if x1 == x0 else min(max((l - x0) / (x1 - x0), 0), 1)
            new = [(a + (b_ - a) * t) / 255 for a, b_ in zip(c0, c1)]
        else:  # акцентные
            new = colorsys.hls_to_rgb(ah, l, min(sat, asat))
        return "#" + "".join("%02x" % round(c * 255) for c in new) + raw[6:]

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(re.sub(r"#([0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?)(?=;)", recolor, text))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    {"konsole": konsole, "firefox": firefox, "telegram": telegram}[cmd](*a)