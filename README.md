# Frostline

**English** | [Русский](#русский)

Frosted glass for Plasma 6.7/6.8: Darkly + Better Blur DX + Bibata.

## Idea

## Installation
```bash
./install.sh --lang=en          # message language (default: system locale)
./install.sh                    # dark theme, panels are NOT changed
./install.sh --light
./install.sh --layout=islands   # centered dock + tray island on the right
./install.sh --layout=bar       # single floating panel
./install.sh --glass=off        # no refraction (weak GPU)
./install.sh --no-deps          # fast reinstall for development
./install.sh --rebuild          # after a KWin update
```

After installation, you have 60 seconds to confirm, otherwise changes will roll back automatically.

Selecting a theme in System Settings changes colors and style, but does not touch blur settings or `darklyrc`: those are written exclusively by `install.sh`.

## Uninstall & Rollback
```bash
./uninstall.sh                  # reverts our settings to the state before the first install
./uninstall.sh --purge-deps     # also removes packages installed by install.sh
```

If your session breaks: press `Ctrl+Alt+F3`, log in, and run:
```bash
~/.local/state/frostline/backups/<date>/restore.sh
```
This performs a full file rollback to the state right before that run.

## Customization
- Colors, density, radii, light edge: `ТОКЕНЫ` (tokens) block in `tools/generate.py`.
- Blur, refraction, Darkly opacity: `settings()` function in `tools/config.py`.

## Limitations
- Better Blur DX applies refraction to all blurred surfaces; enabling it for "overlays only" is not possible. It is simply more noticeable on more transparent surfaces.
- Detached titlebars in Darkly are brand new and have previously crashed KWin. One crash was fixed in 0.6.4, but there is a recent report on 0.6.3 (issue #444) whose fix I haven't confirmed. If you experience crashes, run: `./install.sh --no-deps --no-floating`
- The `darkly-frostline` package is built without Qt5. If you need Qt5 apps styled with Darkly, install `darkly >= 0.6.4` manually before running `install.sh`.
- GTK app titlebars are intentionally opaque: they do not request blur.
- Electron apps and browsers do not become transparent.

---

# Русский

[English](#frostline) | **Русский**

Матовое стекло для Plasma 6.7/6.8: Darkly + Better Blur DX + Bibata.

## Идея

## Установка
```bash
./install.sh --lang=ru          # язык сообщений (по умолчанию по локали)
./install.sh                    # тёмная тема, панели НЕ меняются
./install.sh --light
./install.sh --layout=islands   # док по центру + остров трея справа
./install.sh --layout=bar       # одна плавающая панель
./install.sh --glass=off        # без преломления (слабая GPU)
./install.sh --no-deps          # быстрая переустановка при разработке
./install.sh --rebuild          # после обновления KWin
```

После установки есть 60 секунд на подтверждение, иначе изменения откатятся.

Выбор темы в «Параметрах системы» меняет цвета и стиль, но не настройки размытия и `darklyrc`: их прописывает только `install.sh`.

## Удаление и откат
```bash
./uninstall.sh                  # возвращает наши настройки к состоянию до первой установки
./uninstall.sh --purge-deps     # плюс пакеты, которые поставил install.sh
```

Если сеанс сломался: `Ctrl+Alt+F3`, войти и запустить:
```bash
~/.local/state/frostline/backups/<дата>/restore.sh
```
Это полный откат файлов к моменту того запуска.

## Что крутить
- Цвета, плотность, радиусы, световая кромка: блок «ТОКЕНЫ» в `tools/generate.py`.
- Размытие, преломление, opacity Darkly: функция `settings()` в `tools/config.py`.

## Ограничения
- Better Blur DX применяет преломление ко всем размытым поверхностям, отдельно «только overlays» включить нельзя. Оно заметнее там, где поверхность прозрачнее.
- Открепление titlebar в Darkly совсем новое и уже роняло KWin. В 0.6.4 одно падение исправлено, но есть свежий отчёт по 0.6.3 (issue #444), исправление которого я не подтвердил. При вылетах: `./install.sh --no-deps --no-floating`
- Пакет `darkly-frostline` собирается без Qt5. Если нужны Qt5-приложения в стиле Darkly, поставьте `darkly >= 0.6.4` сами до запуска `install.sh`.
- Заголовки GTK-приложений намеренно непрозрачны: они не запрашивают размытие.
- Electron-приложения и браузеры прозрачными не становятся.
