# 🦊 MiniCraft Launcher

A Minecraft Java launcher built with Python, CustomTkinter and minecraft-launcher-lib.

## Version 2.2 — Button & Progress Audit

- Castle-and-fox artwork background from `assets/background.png`.
- Creates a Windows application icon from the included artwork on first run.
- Refreshed neon gaming visual theme with a rounded control panel, purple/green/cyan accents and a right-side gaming HUD.
- Quick RAM preset buttons alongside the detailed RAM slider.
- Dedicated Open Game Folder action.
- Persian brand footer: «برادر کوچیکه ممد کرفت».
- Correct install progress calculation using the library's setProgress/setMax callbacks.
- More conservative RAM limit that reserves about 2 GB for Windows.
- Detects installed system RAM and provides a working RAM allocation slider.
- Saves player name, selected Minecraft release, optional quick-connect server and RAM amount locally.
- Loads official Minecraft release metadata and installs missing game files.
- Runs installation and launch work in a background thread to keep the interface responsive.
- Shows download/launch status and progress.
- Validates player names and optional server addresses.
- Writes diagnostic information to `logs/launcher.log`.

## Requirements

- Python 3.10+
- Java runtime compatible with the selected Minecraft version (newer versions may use the runtime managed by minecraft-launcher-lib).
- Internet connection for version metadata and game downloads.

## Install

```bash
git clone https://github.com/zahraxddd-spec/MiniCraftLauncher.git
cd MiniCraftLauncher
python -m pip install -r requirements.txt
python main.py
```

## RAM settings

The launcher detects system memory and limits the slider so some memory remains available to Windows. The selected value is applied through the JVM `-Xms` and `-Xmx` arguments.

## Authentication status

This build intentionally remains an **offline/test profile**. It does not implement Microsoft or Xbox sign-in, does not collect passwords, and does not store access or refresh tokens. Offline mode is not a replacement for a licensed Microsoft account and online-mode servers may reject it.

A future Microsoft sign-in feature must use the official Microsoft identity flow and securely handle tokens. Never put passwords, client secrets, or tokens in source code or commit them to GitHub.

## Local files

- `launcher_config.json` — local preferences only.
- `logs/launcher.log` — diagnostic log.
- `assets/minicraft.ico` — generated local window icon.
- Minecraft game files are stored in the directory selected by `minecraft-launcher-lib`.

## Testing note

This repository update has not yet been executed on the user's Windows computer. Please test the launcher before distributing an EXE build.

The 2.2 update audits the visible controls: Refresh reloads release metadata; RAM presets change the slider; Save writes local settings; Open Game Folder opens the Minecraft directory; Play validates inputs, installs/checks files, and launches the selected profile. The installation progress bar now uses the library's actual maximum value.

The repository still needs a real Windows GUI/launch test before an EXE can be called verified.
