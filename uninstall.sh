#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname "$(readlink -f "$0")")/lib/common.sh"

PURGE=0
for a in "$@"; do case $a in
    --purge-deps) PURGE=1 ;;
    -h|--help) echo "./uninstall.sh [--purge-deps]  (удалить и пакеты, поставленные install.sh)"; exit 0 ;;
    *) die "неизвестная опция: $a" ;;
esac; done
[[ $EUID -ne 0 ]] || die "запускайте без sudo"
[[ -f $STATE/original/complete ]] || die "исходный бэкап не найден: тема не установлена?"

LAYOUT=0; [[ -f $STATE/layout-changed ]] && LAYOUT=1
(( LAYOUT )) && shell_stop

say "Возвращаю настройки"
cfg restore-managed "$STATE/original" "$LAYOUT"

# re-apply the previous themes so that the session updates on the fly
if in_plasma; then
    old=$(kreadconfig6 --file plasmarc --group Theme --key name --default default)
    plasma-apply-desktoptheme breeze-dark >/dev/null 2>&1 || true
    plasma-apply-desktoptheme "$old" >/dev/null 2>&1 || true
    cur=$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)
    plasma-apply-cursortheme "$cur" >/dev/null 2>&1 || true
fi

say "Удаляю файлы темы"
python3 "$REPO/tools/palettes.py" firefox remove || warn "проверьте userChrome.css в профиле Firefox"
rm -f "$DATA"/konsole/Frostline{Dark,Light}.colorscheme "$STATE/night.tdesktop-theme" \
      "$HOME/frostline.tdesktop-palette"
rm -rf "$DATA/plasma/desktoptheme/frostline" "$DATA"/plasma/look-and-feel/org.frostline.{dark,light} \
       "$DATA"/color-schemes/Frostline{Dark,Light}.colors "$STATE/darkly-gtk" \
       "$CACHE/frostline" "$REPO/build"
if [[ -f $STATE/installed-paths ]]; then
    while IFS= read -r p; do [[ $p == "$DATA"/icons/Bibata-* ]] && rm -rf "$p"; done <"$STATE/installed-paths"
    rm "$STATE/installed-paths"
fi
sync_effects
flush_cache
shell_stop; shell_start

if (( PURGE )) && [[ -s $STATE/installed-pkgs ]]; then
    mapfile -t pkgs <"$STATE/installed-pkgs"
    if sudo pacman -Rns "${pkgs[@]}"; then rm "$STATE/installed-pkgs"; fi
fi

# the next installation will capture a fresh "original"
mv "$STATE/original" "$STATE/backups/original-$(date +%Y%m%d-%H%M%S)"
rm -f "$STATE/layout-changed"
say "Удалено. Бэкапы оставлены в $STATE/backups. Перезайдите в сеанс."
