#!/usr/bin/env python3
"""Backup, targeted editing, and restoration of KDE/GTK configs. Also works from a TTY."""
import os, shutil, sys
from pathlib import Path

HOME = Path.home()
CONF = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")

TRACKED = {  # everything that ends up in the backup
    **{f"config/{n}": CONF / n for n in (
        "kdeglobals", "kwinrc", "plasmarc", "plasmashellrc", "kcminputrc", "darklyrc",
        "ksplashrc", "gtkrc", "gtkrc-2.0", "plasma-org.kde.plasma.desktop-appletsrc",
        "gtk-3.0/gtk.css", "gtk-3.0/settings.ini", "gtk-3.0/colors.css",
        "gtk-4.0/gtk.css", "gtk-4.0/settings.ini", "gtk-4.0/colors.css",
        "gtk-4.0/gtk-darkly.css", "gtk-4.0/darkly-gtk-assets",
        "gtk-4.0/gtk.css.created_by_darkly_installer.bak",
        "xsettingsd/xsettingsd.conf", "kdedefaults")},
    "home/.gtkrc-2.0": HOME / ".gtkrc-2.0",
    "data/themes/Darkly": DATA / "themes/Darkly",
    "home/.icons/default/index.theme": HOME / ".icons/default/index.theme",
}
LAYOUT = {"config/plasma-org.kde.plasma.desktop-appletsrc", "config/plasmashellrc"}

B = "Effect-better-blur-dx"
GLASS = {  # refraction: strength, edge width (×10px), profile, radius, dispersion
    "off": (0, 2, 6, 13, 0),
    "subtle": (8, 2, 6, 13, 4),
    "strong": (18, 3, 6, 13, 9),
}


# Sidebar classes (Qt Widgets). Dolphin handles Darkly itself.
# If you don't like the transparency in editors, remove QDockWidget.
SIDEBARS = "QDockWidget,Gwenview::SideBar,KateMDI::ToolView,Sidebar"   # Sidebar — Okular


def settings(variant, glass, floating, sidebars=True):
    light = variant == "light"
    s, e, p, r, f = GLASS[glass]
    yn = lambda v: "true" if v else "false"
    return {
        "kdeglobals": {"KDE": {"widgetStyle": "Darkly",
                               "LookAndFeelPackage": f"org.frostline.{variant}"},
                       "General": {"ColorScheme": "FrostlineLight" if light else "FrostlineDark"},
                       "Icons": {"Theme": "breeze" if light else "breeze-dark"}},
        "plasmarc": {"Theme": {"name": "frostline"}},
        "kcminputrc": {"Mouse": {"cursorTheme": "Bibata-Modern-Classic" if light else "Bibata-Modern-Ice",
                                 "cursorSize": "24"}},
        "kwinrc": {
            "org.kde.kdecoration2": {"library": "org.kde.darkly", "theme": "Darkly",
                                     "BorderSize": "None", "BorderSizeAuto": "false"},
            "Plugins": {"blurEnabled": "false", "contrastEnabled": "false",
                        "better_blur_dxEnabled": "true", "forceblurEnabled": "false",
                        "glassEnabled": "false", "floatingTitlebarEnabled": yn(floating)},
            B: {"BlurStrength": "11", "NoiseStrength": "6", "Brightness": "100",
                "Saturation": "135", "Contrast": "100", "ForceContrastParams": "true",
                "WindowClasses": "", "BlurMatching": "true", "BlurNonMatching": "false",
                # Darkly and Plasma request the appropriate blur shape themselves;
                # forcing it results in rectangular halos around menus and title bars.
                "BlurDecorations": "false", "BlurMenus": "false", "BlurDocks": "false",
                "RefractionStrength": str(s), "RefractionEdgeSize": str(e),
                "RefractionNormalPow": str(p), "RefractionCornerRadius": str(r),
                "RefractionRGBFringing": str(f), "RefractionMode": "0"},
        },
        "darklyrc": {
            # separate group: darkly-gtk reads only Common/Style/Windeco
            "Frostline": {"SidebarClasses": SIDEBARS if sidebars else ""},
            "Common": {"CornerRadius": "8", "ShadowSize": "ShadowLarge", "ShadowStrength": "150",
                       "FloatingTitlebar": yn(floating), "OutlineCloseButton": "false"},
            "Style": {"MenuOpacity": "80", "MenuBarOpacity": "86", "ToolBarOpacity": "86",
                      "TabBarOpacity": "86", "DolphinSidebarOpacity": "72",
                      "DolphinViewOpacity": "100", "OpaqueInactiveWindows": "false",
                      "AnimationsDuration": "160"},
            "Windeco": {"TitleAlignment": "AlignCenterFullWidth", "ButtonSize": "ButtonDefault",
                        "DrawTitleBarSeparator": "false", "DrawBackgroundGradient": "false",
                        "BlurTransparentTitleBar": "false"},
        },
    }


# ─── ini in KConfig format: editing only the necessary lines ──────────────────────
def read_ini(path):
    groups, cur = {"": []}, ""
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="surrogateescape").splitlines():
            if line.startswith("["):
                cur = line.strip()
                groups.setdefault(cur, [])
            elif line.strip():
                groups[cur].append(line)
    return groups


def write_ini(path, groups):
    out = []
    for name, lines in groups.items():
        if not lines:
            continue
        out += ([name] if name else []) + lines + [""]
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".frostline-tmp")
    tmp.write_text("\n".join(out), encoding="utf-8", errors="surrogateescape")
    tmp.replace(path)


def key_of(line):
    return line.split("=", 1)[0].strip()


def set_line(groups, group, key, line):
    lines = [l for l in groups.get(group, []) if key_of(l) != key]
    if line is not None:
        lines.append(line)
    groups[group] = lines


def apply(variant, glass, floating, sidebars="0"):
    for name, groups in settings(variant, glass, floating == "1", sidebars == "1").items():
        ini = read_ini(CONF / name)
        for g, kv in groups.items():
            for k, v in kv.items():
                # do not include empty values: they cause the darkly-gtk build to fail
                set_line(ini, f"[{g}]", k, f"{k}={v}" if v else None)
        if name == "kwinrc":
            set_line(ini, f"[{B}]", "WindowClasses", "WindowClasses=")
        write_ini(CONF / name, ini)


def gtk_fix(variant):
    """GTK applications do not request blurring: their title bars are intended to remain opaque."""
    bg, fg = ("#eceff4", "#1c1f26") if variant == "light" else ("#1c1e24", "#eceff4")
    mark = "/* frostline */"
    block = mark + "".join(
        f"\n@define-color {n} {c};" for n, c in (
            ("theme_titlebar_background_breeze", bg),
            ("theme_titlebar_background_backdrop_breeze", bg),
            ("theme_titlebar_foreground_breeze", fg),
            ("headerbar_bg_color", bg), ("headerbar_backdrop_color", bg))) + "\n"
    for ver in ("gtk-3.0", "gtk-4.0"):
        css = CONF / ver / "gtk.css"
        old = css.read_text() if css.exists() else ""
        css.parent.mkdir(parents=True, exist_ok=True)
        css.write_text(old.split(mark)[0].rstrip("\n") + "\n" + block)


# ─── backup and recovery ──────────────────────────────────────────────────────
def t(ru, en):
    """Message in the language chosen by lib/common.sh (or by the locale when run directly)."""
    lang = os.environ.get("FROSTLINE_LANG") or os.environ.get("LANG", "")
    return ru if lang.startswith("ru") else en


def remove(p):
    if p.is_symlink() or p.is_file():
        p.unlink()
    elif p.is_dir():
        shutil.rmtree(p)


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    remove(dst)
    if src.is_symlink():
        os.symlink(os.readlink(src), dst)
    elif src.is_dir():
        shutil.copytree(src, dst, symlinks=True)
    else:
        shutil.copy2(src, dst)


def exists(p):
    return p.exists() or p.is_symlink()


def backup(dest):
    dest = Path(dest)
    for rel, path in TRACKED.items():
        if exists(path):
            copy(path, dest / "files" / rel)
    (dest / "complete").touch()


def restore_full(src, with_layout):
    src = Path(src)
    if not (src / "complete").exists():
        sys.exit(t(f"Бэкап неполный или не найден: {src}", f"Backup is incomplete or missing: {src}"))
    for rel, path in TRACKED.items():
        if rel in LAYOUT and not with_layout:
            continue
        saved = src / "files" / rel
        if exists(saved):
            copy(saved, path)
        else:
            remove(path)  # this file did not exist before the installation


def restore_managed(src, with_layout):
    """Для uninstall: We return only our own keys; we do not touch changes made by others."""
    src = Path(src)
    if not (src / "complete").exists():
        sys.exit(t(f"Исходный бэкап не найден: {src}", f"Original backup not found: {src}"))
    saved = src / "files"
    managed = settings("dark", "subtle", True)
    for name, groups in managed.items():
        old, new = read_ini(saved / "config" / name), read_ini(CONF / name)
        for g, kv in groups.items():
            for k in kv:
                line = next((l for l in old.get(f"[{g}]", []) if key_of(l) == k), None)
                set_line(new, f"[{g}]", k, line)
        if name == "kdeglobals":  # colors saved by plasma-apply-colorscheme
            for g in set(old) | set(new):
                if g.startswith(("[Colors:", "[ColorEffects:", "[WM]")):
                    new[g] = old.get(g, [])
        if not (saved / "config" / name).exists() and not any(new.values()):
            remove(CONF / name)
        else:
            write_ini(CONF / name, new)
    whole = [r for r in TRACKED if r.split("/")[1].startswith(("gtk", ".gtk", ".icons", "xsettingsd", "themes", "kdedefaults"))]
    for rel in whole + (sorted(LAYOUT) if with_layout else []):
        item = saved / rel
        if exists(item):
            copy(item, TRACKED[rel])
        else:
            remove(TRACKED[rel])


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    if cmd == "backup":
        backup(a[0])
    elif cmd == "apply":
        apply(*a)
    elif cmd == "gtk-fix":
        gtk_fix(a[0])
    elif cmd in ("restore-full", "restore-managed"):
        fn = restore_full if cmd == "restore-full" else restore_managed
        fn(a[0], len(a) > 1 and a[1] == "1")
    else:
        sys.exit(t("команды", "commands") + ": backup | apply | gtk-fix | restore-full | restore-managed")
