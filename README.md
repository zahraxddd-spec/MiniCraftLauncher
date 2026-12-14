# 🦊 MiniCraft Launcher

A lightweight Minecraft Java launcher built with Python and CustomTkinter.

## Features

- Modern dark interface with a responsive two-column layout.
- Loads available Minecraft release versions from the launcher library.
- Installs missing game files and launches the selected version.
- Offline/test username profile (not Microsoft authentication).
- Optional server address passed to the game launch command.
- Remembers username, selected version and server locally in `launcher_config.json`.
- Background installation/launch worker so the UI remains responsive.
- Progress/status feedback and diagnostic log at `logs/launcher.log`.
- Validates offline usernames before launch.

## Requirements

- Python 3.10 or newer (use a Python version supported by the installed dependencies).
- Internet connection for fetching version metadata and downloading game files.
- Java runtime compatible with the selected Minecraft version.

## Install

```bash
git clone https://github.com/zahraxddd-spec/MiniCraftLauncher.git
cd MiniCraftLauncher
python -m pip install -r requirements.txt
python main.py
```

## Important authentication note

This build uses the library's offline/test launch options. It does **not** implement Microsoft or Xbox authentication, does not collect passwords, and does not store access or refresh tokens. Offline mode is not a substitute for a licensed Microsoft account and may be rejected by online-mode servers.

A future Microsoft sign-in feature must use the official Microsoft identity flow and securely handle tokens; never paste account passwords, client secrets, or tokens into source code.

## Local files

- `launcher_config.json` — local preferences (username, version, server only).
- `logs/launcher.log` — diagnostic log.
- Minecraft game files are stored in the directory selected by `minecraft-launcher-lib`.

These local runtime files are excluded from Git by `.gitignore`.

## Current status

This is an evolving project. Test on a clean Windows installation and verify the installed Java runtime before distributing builds.
