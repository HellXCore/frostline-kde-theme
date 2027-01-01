#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname "$(readlink -f "$0")")/lib/common.sh"

PURGE=0
for a in "$@"; do case $a in
    --purge-deps) PURGE=1 ;;
    -h|--help) echo "./uninstall.sh [--purge-deps] [--lang=ru|en]  ($(t "--purge-deps удаляет и пакеты, поставленные install.sh" "--purge-deps also removes packages installed by install.sh"))"; exit 0 ;;
    --lang=ru|--lang=en) ;;   # handled in lib/common.sh
    *) die "$(t "неизвестная опция: $a" "unknown option: $a")" ;;
esac; done
[[ $EUID -ne 0 ]] || die "$(t "запускайте без sudo" "run without sudo")"
[[ -f $STATE/original/complete ]] || die "$(t "исходный бэкап не найден: тема не установлена?" "original backup not found: is the theme installed?")"

LAYOUT=0; [[ -f $STATE/layout-changed ]] && LAYOUT=1
(( LAYOUT )) && shell_stop

say "$(t "Возвращаю настройки" "Restoring your settings")"
cfg restore-managed "$STATE/original" "$LAYOUT"

# re-apply the previous themes so that the session updates on the fly
if in_plasma; then
    old=$(kreadconfig6 --file plasmarc --group Theme --key name --default default)
    plasma-apply-desktoptheme breeze-dark >/dev/null 2>&1 || true
    plasma-apply-desktoptheme "$old" >/dev/null 2>&1 || true
    cur=$(kreadconfig6 --file kcminputrc --group Mouse --key cursorTheme --default breeze_cursors)
    plasma-apply-cursortheme "$cur" >/dev/null 2>&1 || true
fi

say "$(t "Удаляю файлы темы" "Removing theme files")"
python3 "$REPO/tools/palettes.py" firefox remove || warn "$(t "проверьте userChrome.css в профиле Firefox" "check userChrome.css in your Firefox profile")"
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
say "$(t "Удалено. Бэкапы оставлены в $STATE/backups. Перезайдите в сеанс." "Removed. Backups are kept in $STATE/backups. Log out and back in.")"
