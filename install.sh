#!/usr/bin/env bash
set -Eeuo pipefail
source "$(dirname "$(readlink -f "$0")")/lib/common.sh"

usage() {
    if [[ $FROSTLINE_LANG == ru ]]; then cat <<'H'
Использование: ./install.sh [опции]
  --light              светлый вариант (по умолчанию тёмный)
  --glass=off|subtle|strong   преломление (subtle)
  --layout=islands|bar ЗАМЕНИТЬ панели на раскладку темы (без флага панели не трогаются)
  --floating | --no-floating  открепление titlebar принудительно вкл/выкл
  --no-deps            не ставить пакеты (быстрая переустановка при разработке)
  --rebuild            пересобрать Better Blur DX и Darkly (после обновления KWin)
  --no-gtk             не трогать GTK
  --no-sidebars        не делать боковые панели прозрачными и не заменять Darkly
  --firefox            оформить Firefox (userChrome.css во всех профилях)
  --telegram           собрать тёмную палитру для Telegram Desktop
  --lang=ru|en         язык сообщений (по умолчанию по локали)
  --yes                не спрашивать подтверждение «оставить изменения?»
H
    else cat <<'H'
Usage: ./install.sh [options]
  --light              light variant (default: dark)
  --glass=off|subtle|strong   refraction (subtle)
  --layout=islands|bar REPLACE your panels with the theme layout (without this flag panels stay as they are)
  --floating | --no-floating  force the detached titlebar on/off
  --no-deps            do not install packages (quick reinstall during development)
  --rebuild            rebuild Better Blur DX and Darkly (after a KWin update)
  --no-gtk             leave GTK alone
  --no-sidebars        no translucent sidebars, do not replace Darkly
  --firefox            style Firefox (userChrome.css in every profile)
  --telegram           build a dark palette for Telegram Desktop
  --lang=ru|en         message language (default: from the system locale)
  --yes                do not ask "keep these changes?"
H
    fi
}

FIREFOX=0 TELEGRAM=0 SIDEBARS=1
VARIANT=dark GLASS=subtle LAYOUT="" FLOATING=auto DEPS=1 REBUILD=0 GTK=1 YES=0
for a in "$@"; do case $a in
    --light) VARIANT=light ;;
    --glass=off|--glass=subtle|--glass=strong) GLASS=${a#*=} ;;
    --layout=islands|--layout=bar) LAYOUT=${a#*=} ;;
    --floating) FLOATING=1 ;;
    --no-floating) FLOATING=0 ;;
    --no-deps) DEPS=0 ;;
    --rebuild) REBUILD=1 ;;
    --no-gtk) GTK=0 ;;
    --no-sidebars) SIDEBARS=0 ;;
    --firefox) FIREFOX=1 ;;
    --telegram) TELEGRAM=1 ;;
    --yes) YES=1 ;;
    --lang=ru|--lang=en) ;;   # handled in lib/common.sh
    -h|--help) usage; exit 0 ;;
    *) usage; die "$(t "неизвестная опция: $a" "unknown option: $a")" ;;
esac; done

[[ $EUID -ne 0 ]] || die "$(t "запускайте без sudo: тема ставится пользователю" "run without sudo: the theme is installed per user")"
have python3 || die "$(t "нужен python" "python is required")"
have plasma-apply-lookandfeel || die "$(t "это не KDE Plasma 6" "this is not KDE Plasma 6")"
in_plasma || die "$(t "запустите из сеанса Plasma (восстановление из TTY — через restore.sh)" "run from a Plasma session (to recover from a TTY use restore.sh)")"
mkdir -p "$STATE"

# ─── dependencies ────────────────────────────────────────────────────────────
pkg_ver() { pacman -Q "$1" 2>/dev/null | awk '{print $2}'; }
darkly_pkg() { grep -m1 -xE 'darkly(-frostline|-bin|-git)?' < <(pacman -Qq 2>/dev/null) || true; }
darkly_new_enough() {
    local p; p=$(darkly_pkg)
    [[ -n $p ]] && (( $(vercmp "$(pkg_ver "$p")" 0.6.4) >= 0 ))
}
# Darkly with our side panel patch: darkly-frostline 0.6.4-2 or newer
darkly_patched() {
    [[ $(darkly_pkg) == darkly-frostline ]] && (( $(vercmp "$(pkg_ver darkly-frostline)" 0.6.4-2) >= 0 ))
}
record() { grep -qxF "$1" "$STATE/installed-pkgs" 2>/dev/null || echo "$1" >>"$STATE/installed-pkgs"; }

build_darkly() {
    local had; had=$(darkly_pkg)
    say "$(t "Собираю Darkly 0.6.4 (закреплённый коммит)" "Building Darkly 0.6.4 (pinned commit)")"
    local dir="$CACHE/frostline/darkly"
    mkdir -p "$dir"; cp "$REPO"/pkg/darkly-frostline/{PKGBUILD,frostline-sidebars.patch} "$dir/"
    (cd "$dir" && makepkg -Csfi)   # -C: clean source files; otherwise, the patch won't apply a second time
    [[ -n $had ]] || record darkly-frostline
}

install_deps() {
    have pacman || die "$(t "автоустановка рассчитана на Arch/CachyOS; используйте --no-deps" "dependency installation supports Arch/CachyOS only; use --no-deps")"
    sudo pacman -S --needed base-devel git sassc curl
    local plugins; plugins=$(qtpaths6 --plugin-dir 2>/dev/null || echo /usr/lib/qt6/plugins)
    if [[ -z $(darkly_pkg) && -f $plugins/styles/darkly6.so ]]; then
        warn "$(t "Darkly собран вручную (не пакет): не трогаю. Чтобы управлял pacman, удалите его" "Darkly was built by hand (not a package): leaving it alone. To let pacman manage it, remove it")"
        warn "$(t "командой './install.sh remove' из репозитория Darkly и запустите установку снова." "with './install.sh remove' from the Darkly repository and run this installer again.")"
    elif ! darkly_new_enough || (( REBUILD )) || { (( SIDEBARS )) && ! darkly_patched; }; then
        build_darkly
    fi
    local blur_pkg=0
    { pacman -Q kwin-effects-better-blur-dx || pacman -Q kwin-effects-better-blur-dx-git; } >/dev/null 2>&1 && blur_pkg=1
    if (( ! blur_pkg )) && [[ -f $plugins/kwin/effects/plugins/better_blur_dx.so ]]; then
        warn "$(t "Better Blur DX собран вручную: не трогаю (после обновления KWin пересоберите его сами)." "Better Blur DX was built by hand: leaving it alone (rebuild it yourself after a KWin update).")"
    elif (( ! blur_pkg || REBUILD )); then
        have paru || die "$(t "нужен paru для Better Blur DX" "paru is required for Better Blur DX")"
        local had=0; pacman -Qq kwin-effects-better-blur-dx >/dev/null 2>&1 && had=1
        paru -S --rebuild kwin-effects-better-blur-dx
        (( had )) || record kwin-effects-better-blur-dx
    fi
    local theme dst="$DATA/icons"
    for theme in Bibata-Modern-Ice Bibata-Modern-Classic; do
        [[ -d /usr/share/icons/$theme || -d $dst/$theme || -d $HOME/.icons/$theme ]] && continue
        say "$(t "Скачиваю курсор $theme" "Downloading cursor $theme")"
        mkdir -p "$dst"
        curl -fsSL "https://github.com/ful1e5/Bibata_Cursor/releases/download/v2.0.7/$theme.tar.xz" |
            tar -xJ -C "$dst"
        echo "$dst/$theme" >>"$STATE/installed-paths"
    done
}
(( DEPS )) && install_deps

plugin_dir=$(qtpaths6 --plugin-dir 2>/dev/null || echo /usr/lib/qt6/plugins)
[[ -f $plugin_dir/styles/darkly6.so ]] || die "$(t "Darkly не найден" "Darkly not found")"
[[ -f $plugin_dir/kwin/effects/plugins/better_blur_dx.so ]] || die "$(t "Better Blur DX не найден" "Better Blur DX not found")"
if [[ $FLOATING == auto ]]; then
    FLOATING=0
    if darkly_new_enough && [[ -f $plugin_dir/kwin/effects/plugins/floatingTitlebar.so ]]; then
        FLOATING=1
    else
        warn "$(t "Открепление titlebar выключено: нужен пакет Darkly ≥ 0.6.4 (в старых есть падения KWin)." "Detached titlebar disabled: it needs the Darkly package >= 0.6.4 (older ones can crash KWin).")"
        warn "$(t "Запустите без --no-deps или включите вручную флагом --floating." "Run without --no-deps or force it with --floating.")"
    fi
fi

if (( SIDEBARS )) && ! darkly_patched; then
    SIDEBARS=0
    warn "$(t "Боковые панели останутся непрозрачными: нужен пакет darkly-frostline (запуск без --no-deps)." "Sidebars stay opaque: the darkly-frostline package is required (run without --no-deps).")"
fi

# ─── backup ──────────────────────────────────────────────────────────────────
BACKUP="$STATE/backups/$(date +%Y%m%d-%H%M%S-%N)"
say "$(t "Бэкап: $BACKUP" "Backup: $BACKUP")"
cfg backup "$BACKUP"
cp "$REPO/tools/config.py" "$BACKUP/"
# restore.sh must work on its own from a TTY, so the chosen language is written into it
printf '#!/usr/bin/env bash\nexport FROSTLINE_LANG="${FROSTLINE_LANG:-%s}"\n' "$FROSTLINE_LANG" >"$BACKUP/restore.sh"
cat >>"$BACKUP/restore.sh" <<'R'
# Full rollback to the state at the time of this backup. Works from a TTY (Ctrl+Alt+F3).
d="$(cd "$(dirname "$0")" && pwd)"
msg="Restored. Log out and back in."
[[ $FROSTLINE_LANG == ru ]] && msg="Восстановлено. Перезайдите в сеанс."
systemctl --user stop plasma-plasmashell.service 2>/dev/null
python3 "$d/config.py" restore-full "$d" 1 && echo "$msg"
qdbus6 org.kde.KWin /KWin reconfigure 2>/dev/null
systemctl --user start plasma-plasmashell.service 2>/dev/null
R
chmod +x "$BACKUP/restore.sh"
# «original» — the state prior to the very first installation; the uninstall process operates based on it
[[ -f $STATE/original/complete ]] || { rm -rf "$STATE/original"; cp -a "$BACKUP" "$STATE/original"; }

rollback() {
    trap - ERR INT TERM
    warn "$(t "Откатываю изменения…" "Rolling back…")"
    shell_stop
    cfg restore-full "$BACKUP" 1
    sync_effects; flush_cache; shell_start
    warn "$(t "Восстановлено из $BACKUP. Перезапустите открытые приложения." "Restored from $BACKUP. Restart your open applications.")"
    exit 1
}
trap rollback ERR INT TERM

# ─── install ─────────────────────────────────────────────────────────────────
say "$(t "Генерирую и устанавливаю тему" "Generating and installing the theme")"
rm -rf "$REPO/build"
python3 "$REPO/tools/generate.py" "$REPO/build"
python3 "$REPO/tools/palettes.py" konsole "$REPO/build/konsole"
rm -rf "$DATA/plasma/desktoptheme/frostline" "$DATA"/plasma/look-and-feel/org.frostline.{dark,light}
mkdir -p "$DATA"
cp -a "$REPO/build/." "$DATA/"
flush_cache

SCHEME=FrostlineDark CURSOR=Bibata-Modern-Ice
[[ $VARIANT == light ]] && SCHEME=FrostlineLight CURSOR=Bibata-Modern-Classic
# darklyrc We write this before applying the style, so that applications can read it immediately.
cfg apply "$VARIANT" "$GLASS" "$FLOATING" "$SIDEBARS"
plasma-apply-lookandfeel -a "org.frostline.$VARIANT"
# apply-* Nothing happens if the name hasn't changed, so we switch it first.
plasma-apply-colorscheme BreezeClassic >/dev/null 2>&1 || true
plasma-apply-colorscheme "$SCHEME"
plasma-apply-desktoptheme default >/dev/null 2>&1 || true
plasma-apply-desktoptheme frostline
plasma-apply-cursortheme "$CURSOR" || warn "$(t "курсор $CURSOR не найден" "cursor $CURSOR not found")"
cfg apply "$VARIANT" "$GLASS" "$FLOATING" "$SIDEBARS"
sync_effects
dbus org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect better_blur_dx || true

if (( GTK )); then
    src="$STATE/darkly-gtk"
    [[ -d $src ]] || git clone -q --depth 1 https://github.com/wrymt/darkly-gtk "$src"
    if have sassc; then
        "$src/install.sh" -l >/dev/null
        dbus org.kde.kded6 /modules/gtkconfig org.kde.GtkConfig.setGtkTheme Darkly ||
            warn "$(t "выберите GTK-тему Darkly в Параметрах → Стиль приложений" "select the Darkly GTK theme in System Settings → Application Style")"
        sleep 1
        cfg gtk-fix "$VARIANT"
    else
        warn "$(t "нет sassc — GTK-тема пропущена" "sassc is missing — GTK theme skipped")"
    fi
fi

if [[ -n $LAYOUT ]]; then
    say "$(t "Меняю панели: $LAYOUT" "Replacing panels: $LAYOUT")"
    : >"$STATE/layout-changed"
    script=$(<"$REPO/lib/layout.js")
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript \
        "var MODE='$LAYOUT';$script"
fi

shell_stop; shell_start

# ─── confirmation ──────────────────────────────────────────────────────────
if (( ! YES )) && [[ -t 0 ]]; then
    ok=""
    read -r -t 60 -p "$(t "Оставить изменения? [y/N] (через 60 с — откат) " "Keep these changes? [y/N] (reverting in 60 s) ")" ok || echo
    [[ $ok =~ ^([yY]|д|Д) ]] || rollback
fi
trap - ERR INT TERM

# Third-party programs — only after confirmation: there’s nothing to roll back here.
# A failure here should not prevent the theme itself from being installed.
if (( FIREFOX )); then
    python3 "$REPO/tools/palettes.py" firefox "$VARIANT" && say "$(t "Перезапустите Firefox" "Restart Firefox")" ||
        warn "$(t "Firefox оформить не удалось" "could not style Firefox")"
fi
if (( TELEGRAM )); then
    night="$STATE/night.tdesktop-theme"
    palette="$HOME/frostline.tdesktop-palette"
    url=https://raw.githubusercontent.com/telegramdesktop/tdesktop/14326b8001b151a25c039e74d2c7459047642f12/Telegram/Resources/night.tdesktop-theme
    if { [[ -s $night ]] || curl -fsSL "$url" -o "$night"; } &&
        python3 "$REPO/tools/palettes.py" telegram "$night" "$palette"; then
        say "$(t "Telegram: отправьте $palette в «Избранное», откройте файл и примените" "Telegram: send $palette to 'Saved Messages', open the file and apply it")"
    else
        warn "$(t "палитру Telegram собрать не удалось" "could not build the Telegram palette")"
    fi
fi
say "$(t "Готово. Выйдите из сеанса и войдите снова, чтобы стиль подхватили все приложения." "Done. Log out and back in so that every application picks up the style.")"
say "$(t "Откат этого запуска: $BACKUP/restore.sh" "To undo this run: $BACKUP/restore.sh")"
