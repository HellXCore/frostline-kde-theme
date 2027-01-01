# shellcheck shell=bash
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/frostline"

say()  { printf '\033[1;36m::\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!!\033[0m %s\n' "$*" >&2; }
die()  { printf '\033[1;31mОшибка:\033[0m %s\n' "$*" >&2; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
cfg()  { python3 "$REPO/tools/config.py" "$@"; }
dbus() { have qdbus6 && qdbus6 "$@" >/dev/null 2>&1; }
in_plasma() { dbus org.kde.KWin /KWin; }

shell_stop() {
    systemctl --user stop plasma-plasmashell.service 2>/dev/null || true
    pgrep -x plasmashell >/dev/null && { kquitapp6 plasmashell 2>/dev/null || true; sleep 1; }
    return 0
}
shell_start() {
    systemctl --user start plasma-plasmashell.service 2>/dev/null ||
        { have kstart && { kstart plasmashell >/dev/null 2>&1 & }; }
    return 0
}

flush_cache() {   # Clearing the theme cache. Without this, Plasma displays old SVGs.
    rm -f "$CACHE"/plasma_theme_frostline*.kcache "$CACHE"/plasma-svgelements* 2>/dev/null || true
    have kbuildsycoca6 && kbuildsycoca6 >/dev/null 2>&1 || true
}

# Unload and load effects according to what is currently recorded in kwinrc
sync_effects() {
    in_plasma || return 0
    local e on
    for e in blur contrast forceblur glass better_blur_dx floatingTitlebar; do
        on=$(kreadconfig6 --file kwinrc --group Plugins --key "${e}Enabled" --default unset)
        dbus org.kde.KWin /Effects org.kde.kwin.Effects.unloadEffect "$e" || true
        # unset = default setting: blur, contrast, and floatingTitlebar are enabled
        if [[ $on == true || ( $on == unset && $e =~ ^(blur|contrast|floatingTitlebar)$ ) ]]; then
            dbus org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect "$e" || true
        fi
    done
    dbus org.kde.KWin /KWin org.kde.KWin.reconfigure || true
}
