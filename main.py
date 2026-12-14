import customtkinter as ctk
import minecraft_launcher_lib as mc
import subprocess
import threading
import uuid
import os
import json
import logging
import re
from pathlib import Path
from tkinter import messagebox

# MiniCraft Launcher - offline edition
# Preferences are stored locally. No passwords or access tokens are collected.

APP_NAME = "MiniCraft Launcher"
BASE_DIR = Path(__file__).resolve().parent
GAME_DIR = Path(mc.utils.get_minecraft_directory())
CONFIG_PATH = BASE_DIR / "launcher_config.json"
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    filename=LOG_DIR / "launcher.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8"
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

COLORS = {
    "bg": "#0B1020",
    "panel": "#121B2E",
    "panel_2": "#18243A",
    "accent": "#55E68A",
    "accent_hover": "#35C96D",
    "text": "#F4F7FB",
    "muted": "#9BAAC0",
    "border": "#2B3A53",
    "danger": "#FF6B75",
}

DEFAULTS = {
    "username": "Fox_Player",
    "version": "",
    "server": "",
    "window_width": 1040,
    "window_height": 720,
}


def load_config():
    try:
        if CONFIG_PATH.exists():
            with CONFIG_PATH.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, dict):
                return {**DEFAULTS, **data}
    except (OSError, json.JSONDecodeError) as error:
        logging.warning("Could not read settings: %s", error)
    return DEFAULTS.copy()


def save_config(data):
    safe_data = {
        "username": str(data.get("username", DEFAULTS["username"]))[:16],
        "version": str(data.get("version", ""))[:40],
        "server": str(data.get("server", ""))[:255],
        "window_width": 1040,
        "window_height": 720,
    }
    temporary = CONFIG_PATH.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as file:
        json.dump(safe_data, file, ensure_ascii=False, indent=2)
    temporary.replace(CONFIG_PATH)


config = load_config()
app = ctk.CTk()
app.title(APP_NAME)
app.geometry("1040x720")
app.minsize(900, 650)
app.configure(fg_color=COLORS["bg"])

busy = False
versions_loaded = False
version_values = []


def ui(callback):
    """Schedule a UI update safely from a worker thread."""
    try:
        if app.winfo_exists():
            app.after(0, callback)
    except Exception:
        pass


def set_status(message, error=False):
    ui(lambda: status_label.configure(
        text=message,
        text_color=COLORS["danger"] if error else COLORS["muted"]
    ))


def set_progress(value):
    value = max(0.0, min(1.0, float(value)))
    ui(lambda: progress_bar.set(value))


def save_preferences():
    data = {
        "username": username_entry.get().strip(),
        "version": version_box.get().strip(),
        "server": server_entry.get().strip(),
    }
    try:
        save_config(data)
    except OSError as error:
        logging.exception("Saving preferences failed")
        set_status(f"Could not save settings: {error}", True)


def make_card(parent, title, subtitle=None):
    card = ctk.CTkFrame(
        parent, fg_color=COLORS["panel"], corner_radius=18,
        border_width=1, border_color=COLORS["border"]
    )
    ctk.CTkLabel(
        card, text=title, font=("Arial", 17, "bold"),
        text_color=COLORS["text"]
    ).pack(anchor="w", padx=22, pady=(18, 3))
    if subtitle:
        ctk.CTkLabel(
            card, text=subtitle, font=("Arial", 11),
            text_color=COLORS["muted"]
        ).pack(anchor="w", padx=22, pady=(0, 12))
    return card


# -------------------- HEADER --------------------

header = ctk.CTkFrame(app, fg_color=COLORS["panel"], corner_radius=18,
                      border_width=1, border_color=COLORS["border"])
header.pack(fill="x", padx=24, pady=(22, 16))

brand = ctk.CTkFrame(header, fg_color="transparent")
brand.pack(side="left", padx=24, pady=17)

ctk.CTkLabel(
    brand, text="🦊  MINICRAFT",
    font=("Arial", 29, "bold"), text_color=COLORS["accent"]
).pack(anchor="w")
ctk.CTkLabel(
    brand, text="JAVA EDITION  •  OFFLINE PROFILE",
    font=("Arial", 10, "bold"), text_color=COLORS["muted"]
).pack(anchor="w", pady=(3, 0))

header_right = ctk.CTkFrame(header, fg_color="transparent")
header_right.pack(side="right", padx=22, pady=20)
ctk.CTkLabel(
    header_right, text="MINECRAFT LAUNCHER",
    font=("Arial", 11, "bold"), text_color=COLORS["muted"]
).pack(anchor="e")
ctk.CTkLabel(
    header_right, text="A cleaner way to play.",
    font=("Arial", 12), text_color=COLORS["text"]
).pack(anchor="e", pady=(4, 0))


# -------------------- MAIN CONTENT --------------------

content = ctk.CTkFrame(app, fg_color="transparent")
content.pack(fill="both", expand=True, padx=24, pady=2)
content.grid_columnconfigure(0, weight=3)
content.grid_columnconfigure(1, weight=2)
content.grid_rowconfigure(0, weight=1)

left = ctk.CTkFrame(content, fg_color="transparent")
left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
right = ctk.CTkFrame(content, fg_color="transparent")
right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

profile_card = make_card(
    left, "PLAYER PROFILE",
    "Your local offline player identity"
)
profile_card.pack(fill="x", pady=(0, 14))

username_entry = ctk.CTkEntry(
    profile_card, height=44, corner_radius=11,
    placeholder_text="Minecraft username",
    fg_color=COLORS["panel_2"], border_color=COLORS["border"],
    text_color=COLORS["text"], font=("Arial", 13)
)
username_entry.pack(fill="x", padx=22, pady=(0, 18))
username_entry.insert(0, config.get("username", DEFAULTS["username"]))

game_card = make_card(
    left, "GAME SETTINGS",
    "Choose a release version and an optional server"
)
game_card.pack(fill="x", pady=(0, 14))

ctk.CTkLabel(
    game_card, text="MINECRAFT VERSION",
    font=("Arial", 10, "bold"), text_color=COLORS["muted"]
).pack(anchor="w", padx=22, pady=(0, 6))

version_row = ctk.CTkFrame(game_card, fg_color="transparent")
version_row.pack(fill="x", padx=22, pady=(0, 14))
version_row.grid_columnconfigure(0, weight=1)

version_box = ctk.CTkComboBox(
    version_row, values=["Loading versions..."], height=43,
    corner_radius=11, fg_color=COLORS["panel_2"],
    border_color=COLORS["border"], button_color="#238B50",
    button_hover_color=COLORS["accent_hover"],
    text_color=COLORS["text"], font=("Arial", 12),
    state="readonly"
)
version_box.grid(row=0, column=0, sticky="ew", padx=(0, 8))
if config.get("version"):
    version_box.set(config["version"])

refresh_button = ctk.CTkButton(
    version_row, text="↻", width=48, height=43,
    corner_radius=11, font=("Arial", 20, "bold"),
    fg_color=COLORS["panel_2"], hover_color=COLORS["border"],
    command=lambda: load_versions()
)
refresh_button.grid(row=0, column=1)

ctk.CTkLabel(
    game_card, text="SERVER ADDRESS  (OPTIONAL)",
    font=("Arial", 10, "bold"), text_color=COLORS["muted"]
).pack(anchor="w", padx=22, pady=(0, 6))

server_entry = ctk.CTkEntry(
    game_card, height=43, corner_radius=11,
    placeholder_text="example.server.net:25565",
    fg_color=COLORS["panel_2"], border_color=COLORS["border"],
    text_color=COLORS["text"], font=("Arial", 12)
)
server_entry.pack(fill="x", padx=22, pady=(0, 18))
server_entry.insert(0, config.get("server", ""))

info_card = make_card(right, "QUICK INFO", "A few things before you press play")
info_card.pack(fill="x", pady=(0, 14))

info_items = [
    ("PROFILE", "Offline username"),
    ("GAME FILES", str(GAME_DIR)),
    ("AUTHENTICATION", "Offline / test mode"),
]
for label, value in info_items:
    item = ctk.CTkFrame(info_card, fg_color=COLORS["panel_2"], corner_radius=10)
    item.pack(fill="x", padx=18, pady=(0, 8))
    ctk.CTkLabel(
        item, text=label, font=("Arial", 9, "bold"),
        text_color=COLORS["muted"]
    ).pack(anchor="w", padx=12, pady=(8, 1))
    ctk.CTkLabel(
        item, text=value, font=("Arial", 11),
        text_color=COLORS["text"], wraplength=300, justify="left"
    ).pack(anchor="w", padx=12, pady=(0, 8))

note_card = make_card(right, "ABOUT THIS BUILD")
note_card.pack(fill="both", expand=True)
ctk.CTkLabel(
    note_card,
    text=(
        "• Downloads official Minecraft version files through "
        "minecraft-launcher-lib.\n\n"
        "• Keeps your username, version and server preference locally.\n\n"
        "• Does not ask for or store Microsoft passwords or tokens.\n\n"
        "• Offline mode is not Microsoft authentication and may not "
        "work on servers that require premium accounts."
    ),
    font=("Arial", 11), text_color=COLORS["muted"],
    justify="left", wraplength=310
).pack(anchor="w", padx=22, pady=(4, 20))


# -------------------- LAUNCH AREA --------------------

launch_panel = ctk.CTkFrame(
    app, fg_color=COLORS["panel"], corner_radius=18,
    border_width=1, border_color=COLORS["border"]
)
launch_panel.pack(fill="x", padx=24, pady=(14, 12))

status_label = ctk.CTkLabel(
    launch_panel, text="Preparing launcher...",
    font=("Arial", 11), text_color=COLORS["muted"]
)
status_label.pack(anchor="w", padx=20, pady=(14, 5))

progress_bar = ctk.CTkProgressBar(
    launch_panel, height=8, corner_radius=8,
    progress_color=COLORS["accent"], fg_color=COLORS["panel_2"]
)
progress_bar.pack(fill="x", padx=20, pady=(0, 12))
progress_bar.set(0)

play_button = ctk.CTkButton(
    launch_panel, text="▶   PLAY MINECRAFT",
    height=56, corner_radius=13,
    font=("Arial", 19, "bold"),
    fg_color="#229B55", hover_color=COLORS["accent_hover"],
    text_color="#06130B",
    command=lambda: install_and_launch()
)
play_button.pack(fill="x", padx=20, pady=(0, 18))

footer = ctk.CTkLabel(
    app, text="MINICRAFT LAUNCHER  •  OFFLINE BUILD",
    font=("Arial", 9, "bold"), text_color=COLORS["muted"]
)
footer.pack(pady=(0, 12))


# -------------------- VERSION MANAGEMENT --------------------

def load_versions():
    global versions_loaded
    refresh_button.configure(state="disabled")
    version_box.configure(state="disabled")
    set_status("Checking available Minecraft versions...")

    def worker():
        global versions_loaded, version_values
        try:
            all_versions = mc.utils.get_version_list()
            releases = [
                item.get("id") for item in all_versions
                if item.get("type") == "release" and item.get("id")
            ]
            if not releases:
                raise RuntimeError("No release versions were returned.")

            version_values = releases

            def finish():
                global versions_loaded
                version_box.configure(values=version_values, state="readonly")
                current = config.get("version", "")
                if current in version_values:
                    version_box.set(current)
                else:
                    try:
                        latest = mc.utils.get_latest_version().get("release")
                    except Exception:
                        latest = None
                    version_box.set(latest if latest in version_values else version_values[0])
                versions_loaded = True
                refresh_button.configure(state="normal")
                set_status(f"{len(version_values)} release versions ready.")

            ui(finish)
        except Exception as error:
            logging.exception("Loading versions failed")
            ui(lambda: (
                refresh_button.configure(state="normal"),
                version_box.configure(state="normal"),
                set_status(f"Could not load versions: {error}", True)
            ))

    threading.Thread(target=worker, daemon=True).start()


# -------------------- INSTALL AND LAUNCH --------------------

def install_and_launch():
    global busy
    if busy:
        return

    username = username_entry.get().strip()
    version = version_box.get().strip()
    server = server_entry.get().strip()

    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", username):
        messagebox.showwarning(
            "Invalid username",
            "Use 3 to 16 characters: English letters, numbers or underscore."
        )
        return

    if not version or version in ("Loading versions...", "Select a version"):
        messagebox.showwarning("Version required", "Choose a Minecraft version first.")
        return

    save_preferences()
    busy = True
    play_button.configure(state="disabled", text="PLEASE WAIT...")
    refresh_button.configure(state="disabled")
    set_progress(0)
    set_status(f"Preparing Minecraft {version}...")

    def worker():
        global busy
        try:
            logging.info("Starting launch: username=%s version=%s", username, version)

            def install_status(value):
                set_status(str(value))

            def install_progress(value):
                try:
                    set_progress(float(value) / 100.0)
                except (TypeError, ValueError):
                    pass

            def install_max(value):
                try:
                    maximum = float(value)
                    if maximum > 0:
                        set_progress(0)
                except (TypeError, ValueError):
                    pass

            callback = {
                "setStatus": install_status,
                "setProgress": install_progress,
                "setMax": install_max,
            }

            set_status("Installing or checking game files...")
            mc.install.install_minecraft_version(
                version, str(GAME_DIR), callback=callback
            )

            set_status("Building offline launch profile...")
            options = mc.utils.generate_test_options()
            options["username"] = username
            options["uuid"] = str(uuid.uuid3(
                uuid.NAMESPACE_DNS, username.lower()
            ))
            options["token"] = ""
            if server:
                options["server"] = server

            command = mc.command.get_minecraft_command(
                version, str(GAME_DIR), options
            )

            set_status("Starting Minecraft...")
            subprocess.Popen(command, cwd=str(GAME_DIR))
            logging.info("Minecraft process started successfully.")
            set_progress(1)
            set_status("Minecraft started. Have fun! 🦊")
        except Exception as error:
            logging.exception("Launch failed")
            set_status(f"Launch failed: {error}", True)
            ui(lambda: messagebox.showerror(
                "Launch error",
                f"Minecraft could not be started.\n\n{error}\n\n"
                f"More details are saved in:\n{LOG_DIR / 'launcher.log'}"
            ))
        finally:
            def finish():
                global busy
                busy = False
                play_button.configure(state="normal", text="▶   PLAY MINECRAFT")
                refresh_button.configure(state="normal")
            ui(finish)

    threading.Thread(target=worker, daemon=True).start()


def on_close():
    save_preferences()
    app.destroy()


app.protocol("WM_DELETE_WINDOW", on_close)
load_versions()
app.mainloop()
