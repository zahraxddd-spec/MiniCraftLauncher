import customtkinter as ctk
import minecraft_launcher_lib as mc
import subprocess
import threading
import uuid
import json
import logging
import re
import os
import sys
import ctypes
from pathlib import Path
from tkinter import messagebox

try:
    from PIL import Image, ImageEnhance, ImageDraw, ImageOps
except ImportError:
    Image = None

APP_NAME = "MiniCraft Launcher"
APP_VERSION = "2.2"
BASE_DIR = Path(__file__).resolve().parent
ASSET_DIR = BASE_DIR / "assets"
BACKGROUND_PATH = ASSET_DIR / "background.png"
ICON_PATH = ASSET_DIR / "minicraft.ico"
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

C = {
    "bg": "#070A13",
    "panel": "#0B1220",
    "panel2": "#111B2E",
    "panel3": "#1A2940",
    "green": "#8BFFB2",
    "green_hover": "#59E995",
    "purple": "#A78BFA",
    "purple_hover": "#8B6CF0",
    "orange": "#FF9A52",
    "cyan": "#55D6FF",
    "white": "#F7F8FF",
    "muted": "#B3BED1",
    "muted2": "#7786A2",
    "border": "#35415C",
    "red": "#FF6878",
}

DEFAULTS = {
    "username": "Fox_Player",
    "version": "",
    "server": "",
    "ram_gb": 3,
}


def total_ram_gb():
    try:
        if os.name == "nt":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return max(2, int(status.ullTotalPhys / (1024 ** 3)))
        if hasattr(os, "sysconf"):
            return max(2, int(
                os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / (1024 ** 3)
            ))
    except Exception:
        logging.exception("Could not detect system memory")
    return 8


TOTAL_RAM = total_ram_gb()
MAX_RAM = max(2, min(16, TOTAL_RAM - 2))


def load_config():
    try:
        if CONFIG_PATH.exists():
            with CONFIG_PATH.open("r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                return {**DEFAULTS, **saved}
    except (OSError, json.JSONDecodeError):
        logging.exception("Settings file could not be read")
    return DEFAULTS.copy()


def save_config(data):
    safe = {
        "username": str(data.get("username", DEFAULTS["username"]))[:16],
        "version": str(data.get("version", ""))[:40],
        "server": str(data.get("server", ""))[:255],
        "ram_gb": int(max(2, min(MAX_RAM, int(data.get("ram_gb", 3))))),
    }
    temporary = CONFIG_PATH.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as f:
        json.dump(safe, f, ensure_ascii=False, indent=2)
    temporary.replace(CONFIG_PATH)


def create_window_icon():
    if Image is None or not BACKGROUND_PATH.exists():
        return
    try:
        source = Image.open(BACKGROUND_PATH).convert("RGB")
        w, h = source.size
        # The artwork's fox and adventurer sit in the left half.
        crop = source.crop((int(w * .18), int(h * .35), int(w * .68), int(h * .95)))
        icon = ImageOps.fit(crop, (256, 256), method=Image.Resampling.LANCZOS)
        mask = Image.new("L", (256, 256), 0)
        ImageDraw.Draw(mask).rounded_rectangle((5, 5, 251, 251), radius=48, fill=255)
        icon.putalpha(mask)
        ASSET_DIR.mkdir(exist_ok=True)
        icon.save(ICON_PATH, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (32, 32)])
    except Exception:
        logging.exception("Could not create launcher icon")


config = load_config()
saved_ram = int(config.get("ram_gb", DEFAULTS["ram_gb"]))
saved_ram = max(2, min(MAX_RAM, saved_ram))

app = ctk.CTk()
app.title(f"{APP_NAME}  |  {APP_VERSION}")
app.geometry("1280x820")
app.minsize(1080, 760)
app.configure(fg_color=C["bg"])

try:
    create_window_icon()
    if ICON_PATH.exists():
        app.iconbitmap(str(ICON_PATH))
except Exception:
    logging.exception("Could not set window icon")

busy = False
version_values = []
background_photo = None
resize_job = None


def ui(callback):
    try:
        if app.winfo_exists():
            app.after(0, callback)
    except Exception:
        pass


def set_status(message, error=False):
    ui(lambda: status_label.configure(
        text=message, text_color=C["red"] if error else C["muted"]
    ))


def set_progress(value, maximum=1):
    try:
        maximum = float(maximum)
        value = float(value)
        fraction = value / maximum if maximum > 0 else 0.0
        fraction = max(0.0, min(1.0, fraction))
        ui(lambda: progress_bar.set(fraction))
    except (TypeError, ValueError):
        logging.exception("Invalid installation progress value")


def refresh_background(event=None):
    global background_photo, resize_job
    if Image is None or not BACKGROUND_PATH.exists():
        return
    if resize_job:
        try:
            app.after_cancel(resize_job)
        except Exception:
            pass

    def render():
        global background_photo
        try:
            width = max(980, app.winfo_width())
            height = max(680, app.winfo_height())
            image = Image.open(BACKGROUND_PATH).convert("RGB")
            image = ImageOps.fit(image, (width, height), method=Image.Resampling.LANCZOS)
            image = ImageEnhance.Brightness(image).enhance(0.53)
            # Deep navy fade on the left keeps text readable while the castle remains visible.
            overlay = Image.new("RGBA", image.size, (5, 12, 24, 0))
            pixels = overlay.load()
            for x in range(width):
                alpha = int(205 * max(0, 1 - x / (width * .82)) ** 1.45)
                for y in range(height):
                    pixels[x, y] = (5, 12, 24, alpha)
            image = Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")
            background_photo = ctk.CTkImage(
                light_image=image, dark_image=image, size=(width, height)
            )
            background_label.configure(image=background_photo)
        except Exception:
            logging.exception("Background rendering failed")

    resize_job = app.after(180, render)


def save_preferences(show_message=False):
    data = {
        "username": username_entry.get().strip(),
        "version": version_box.get().strip(),
        "server": server_entry.get().strip(),
        "ram_gb": int(round(ram_slider.get())),
    }
    try:
        save_config(data)
        if show_message:
            set_status("Settings saved on this computer.")
    except OSError as error:
        logging.exception("Could not save settings")
        set_status(f"Could not save settings: {error}", True)


def card(parent, title, subtitle=None):
    frame = ctk.CTkFrame(
        parent, fg_color=C["panel"], corner_radius=18,
        border_width=1, border_color=C["border"]
    )
    ctk.CTkLabel(
        frame, text=title, font=("Arial", 12, "bold"),
        text_color=C["green"]
    ).pack(anchor="w", padx=20, pady=(17, 3))
    if subtitle:
        ctk.CTkLabel(
            frame, text=subtitle, font=("Arial", 10),
            text_color=C["muted"]
        ).pack(anchor="w", padx=20, pady=(0, 12))
    return frame


# Full-screen artwork layer
background_label = ctk.CTkLabel(app, text="", fg_color=C["bg"])
background_label.place(x=0, y=0, relwidth=1, relheight=1)
app.bind("<Configure>", refresh_background)

# Main left-side control surface
main_panel = ctk.CTkFrame(
    app, width=450, fg_color=C["panel"], corner_radius=22,
    border_width=1, border_color=C["border"]
)
main_panel.place(x=28, y=28, relheight=0.93)
main_panel.pack_propagate(False)

# Brand
brand = ctk.CTkFrame(main_panel, fg_color="transparent")
brand.pack(fill="x", padx=25, pady=(24, 16))
ctk.CTkLabel(
    brand, text="🦊  MINI CRAFT",
    font=("Segoe UI", 30, "bold"), text_color=C["green"]
).pack(anchor="w")
ctk.CTkLabel(
    brand, text="JAVA EDITION  •  OFFLINE SURVIVAL",
    font=("Arial", 9, "bold"), text_color=C["muted"]
).pack(anchor="w", pady=(3, 0))
ctk.CTkFrame(main_panel, height=1, fg_color=C["border"]).pack(fill="x", padx=24, pady=(0, 14))

# Player
ctk.CTkLabel(
    main_panel, text="PLAYER NAME", font=("Arial", 10, "bold"),
    text_color=C["muted"]
).pack(anchor="w", padx=27, pady=(4, 6))
username_entry = ctk.CTkEntry(
    main_panel, height=43, corner_radius=10,
    placeholder_text="Enter your Minecraft name",
    fg_color=C["panel2"], border_color=C["border"],
    text_color=C["white"], font=("Arial", 12)
)
username_entry.pack(fill="x", padx=25)
username_entry.insert(0, config.get("username", "Fox_Player"))

# Version selector
ctk.CTkLabel(
    main_panel, text="GAME VERSION", font=("Arial", 10, "bold"),
    text_color=C["muted"]
).pack(anchor="w", padx=27, pady=(16, 6))
version_row = ctk.CTkFrame(main_panel, fg_color="transparent")
version_row.pack(fill="x", padx=25)
version_row.grid_columnconfigure(0, weight=1)
version_box = ctk.CTkComboBox(
    version_row, values=["Loading versions..."], height=42,
    corner_radius=10, state="readonly",
    fg_color=C["panel2"], border_color=C["border"],
    button_color="#247C50", button_hover_color=C["green_hover"],
    text_color=C["white"], font=("Arial", 12)
)
version_box.grid(row=0, column=0, sticky="ew", padx=(0, 8))
if config.get("version"):
    version_box.set(config["version"])
refresh_button = ctk.CTkButton(
    version_row, text="↻", width=45, height=42,
    corner_radius=10, fg_color=C["panel3"],
    hover_color=C["border"], text_color=C["green"],
    font=("Arial", 20, "bold"), command=lambda: load_versions()
)
refresh_button.grid(row=0, column=1)

# RAM selector
ram_header = ctk.CTkFrame(main_panel, fg_color="transparent")
ram_header.pack(fill="x", padx=27, pady=(18, 3))
ctk.CTkLabel(
    ram_header, text="ALLOCATED RAM",
    font=("Arial", 10, "bold"), text_color=C["muted"]
).pack(side="left")
ram_value_label = ctk.CTkLabel(
    ram_header, text=f"{saved_ram} GB",
    font=("Arial", 12, "bold"), text_color=C["green"]
)
ram_value_label.pack(side="right")
ram_slider = ctk.CTkSlider(
    main_panel, from_=2, to=MAX_RAM, number_of_steps=max(1, MAX_RAM - 2),
    height=18, progress_color=C["green"], button_color=C["green"],
    button_hover_color=C["green_hover"], fg_color=C["panel3"],
    command=lambda value: ram_value_label.configure(text=f"{int(round(value))} GB")
)
ram_slider.pack(fill="x", padx=27, pady=(4, 0))
ram_slider.set(saved_ram)

def set_ram_preset(value):
    value = max(2, min(MAX_RAM, int(value)))
    ram_slider.set(value)
    ram_value_label.configure(text=f"{value} GB")

ram_presets = ctk.CTkFrame(main_panel, fg_color="transparent")
ram_presets.pack(fill="x", padx=25, pady=(7, 0))
preset_values = sorted(set([2, min(4, MAX_RAM), min(6, MAX_RAM), MAX_RAM]))
for preset in preset_values:
    ctk.CTkButton(
        ram_presets, text=f"{preset} GB", height=27, corner_radius=8,
        font=("Segoe UI", 9, "bold"), fg_color=C["panel3"],
        hover_color=C["purple_hover"], text_color=C["white"],
        command=lambda value=preset: set_ram_preset(value)
    ).pack(side="left", expand=True, fill="x", padx=3)

ctk.CTkLabel(
    main_panel, text=f"System memory detected: {TOTAL_RAM} GB  •  Keep some RAM for Windows",
    font=("Arial", 9), text_color=C["muted2"]
).pack(anchor="w", padx=27, pady=(4, 0))

# Optional server
ctk.CTkLabel(
    main_panel, text="QUICK CONNECT SERVER  (OPTIONAL)",
    font=("Arial", 10, "bold"), text_color=C["muted"]
).pack(anchor="w", padx=27, pady=(17, 6))
server_entry = ctk.CTkEntry(
    main_panel, height=42, corner_radius=10,
    placeholder_text="server.example:25565",
    fg_color=C["panel2"], border_color=C["border"],
    text_color=C["white"], font=("Arial", 11)
)
server_entry.pack(fill="x", padx=25)
server_entry.insert(0, config.get("server", ""))

# Status and launch
ctk.CTkFrame(main_panel, height=1, fg_color=C["border"]).pack(fill="x", padx=24, pady=(18, 12))
status_label = ctk.CTkLabel(
    main_panel, text="Preparing your adventure...",
    font=("Arial", 10), text_color=C["muted"],
    wraplength=365, justify="left"
)
status_label.pack(anchor="w", padx=27, pady=(0, 7))
progress_bar = ctk.CTkProgressBar(
    main_panel, height=8, corner_radius=8,
    progress_color=C["green"], fg_color=C["panel3"]
)
progress_bar.pack(fill="x", padx=25, pady=(0, 13))
progress_bar.set(0)
play_button = ctk.CTkButton(
    main_panel, text="▶   PLAY MINECRAFT",
    height=55, corner_radius=12,
    font=("Arial", 17, "bold"),
    fg_color="#2DBB68", hover_color=C["green_hover"],
    text_color="#06150B", command=lambda: install_and_launch()
)
play_button.pack(fill="x", padx=25, pady=(0, 8))
action_row = ctk.CTkFrame(main_panel, fg_color="transparent")
action_row.pack(fill="x", padx=25)
action_row.grid_columnconfigure(0, weight=1)
action_row.grid_columnconfigure(1, weight=1)

save_button = ctk.CTkButton(
    action_row, text="SAVE SETTINGS",
    height=36, corner_radius=9,
    font=("Segoe UI", 10, "bold"),
    fg_color=C["panel3"], hover_color=C["border"],
    text_color=C["white"], command=lambda: save_preferences(True)
)
save_button.grid(row=0, column=0, sticky="ew", padx=(0, 5))

open_folder_button = ctk.CTkButton(
    action_row, text="OPEN GAME FOLDER",
    height=36, corner_radius=9,
    font=("Segoe UI", 10, "bold"),
    fg_color=C["panel3"], hover_color=C["purple_hover"],
    text_color=C["white"], command=lambda: open_game_folder()
)
open_folder_button.grid(row=0, column=1, sticky="ew", padx=(5, 0))

ctk.CTkLabel(
    main_panel, text="MINICRAFT 2.2  •  OFFLINE PROFILE",
    font=("Segoe UI", 8, "bold"), text_color=C["muted2"]
).pack(side="bottom", pady=(5, 2))
ctk.CTkLabel(
    main_panel, text="برادر کوچیکه ممد کرفت",
    font=("Segoe UI", 13, "bold"), text_color=C["orange"]
).pack(side="bottom", pady=(0, 12))

# Gaming HUD on the artwork side
hero = ctk.CTkFrame(
    app, fg_color=C["panel"], corner_radius=18,
    border_width=1, border_color=C["border"]
)
hero.place(relx=0.975, rely=0.055, anchor="ne")

hero_inner = ctk.CTkFrame(hero, fg_color="transparent")
hero_inner.pack(padx=20, pady=15)
ctk.CTkLabel(
    hero_inner, text="MINICRAFT  /  JAVA EDITION",
    font=("Segoe UI", 10, "bold"), text_color=C["green"]
).pack(anchor="e")
ctk.CTkLabel(
    hero_inner, text="YOUR WORLD. YOUR ADVENTURE.",
    font=("Segoe UI", 19, "bold"), text_color=C["white"]
).pack(anchor="e", pady=(5, 2))
ctk.CTkLabel(
    hero_inner, text="Explore the castle. Build your legend.",
    font=("Segoe UI", 11), text_color="#D5DFEA"
).pack(anchor="e")

hud = ctk.CTkFrame(app, fg_color=C["panel"], corner_radius=16,
                   border_width=1, border_color=C["border"])
hud.place(relx=0.975, rely=0.94, anchor="se")
hud_row = ctk.CTkFrame(hud, fg_color="transparent")
hud_row.pack(padx=14, pady=10)
for title, value, color in [
    ("PROFILE", "OFFLINE", C["orange"]),
    ("MEMORY", f"{TOTAL_RAM} GB", C["cyan"]),
    ("BUILD", APP_VERSION, C["purple"]),
]:
    cell = ctk.CTkFrame(hud_row, fg_color=C["panel2"], corner_radius=10)
    cell.pack(side="left", padx=4)
    ctk.CTkLabel(cell, text=title, font=("Segoe UI", 8, "bold"),
                 text_color=C["muted2"]).pack(padx=13, pady=(8, 1))
    ctk.CTkLabel(cell, text=value, font=("Segoe UI", 11, "bold"),
                 text_color=color).pack(padx=13, pady=(0, 8))


def open_game_folder():
    try:
        GAME_DIR.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(GAME_DIR))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(GAME_DIR)])
        else:
            subprocess.Popen(["xdg-open", str(GAME_DIR)])
        set_status("Minecraft game folder opened.")
    except Exception as error:
        logging.exception("Could not open Minecraft game folder")
        set_status(f"Could not open game folder: {error}", True)
        messagebox.showerror("Folder could not be opened", str(error))


def load_versions():
    refresh_button.configure(state="disabled")
    version_box.configure(state="disabled")
    set_status("Fetching Minecraft release versions...")

    def worker():
        try:
            all_versions = mc.utils.get_version_list()
            releases = [
                item.get("id") for item in all_versions
                if item.get("type") == "release" and item.get("id")
            ]
            if not releases:
                raise RuntimeError("No Minecraft release versions were returned.")
            latest = mc.utils.get_latest_version().get("release")

            def finish():
                global version_values
                version_values = releases
                version_box.configure(values=releases, state="readonly")
                wanted = config.get("version", "")
                version_box.set(wanted if wanted in releases else (
                    latest if latest in releases else releases[0]
                ))
                refresh_button.configure(state="normal")
                set_status(f"{len(releases)} Minecraft releases ready.")
            ui(finish)
        except Exception as error:
            logging.exception("Version list request failed")
            error_message = str(error)
            ui(lambda message=error_message: (
                version_box.configure(state="normal"),
                refresh_button.configure(state="normal"),
                set_status(f"Could not load versions: {message}", True)
            ))
    threading.Thread(target=worker, daemon=True).start()


def parse_server(value):
    value = value.strip()
    if not value:
        return None, None
    if "://" in value or any(ch.isspace() for ch in value):
        raise ValueError("Enter a server as hostname or hostname:port.")
    if value.count(":") > 1:
        # IPv6 literals are accepted without a port; bracketed IPv6 may include one.
        if value.startswith("[") and "]:" in value:
            host, port = value.rsplit(":", 1)
            return host.strip("[]"), port
        return value, None
    if ":" in value:
        host, port = value.rsplit(":", 1)
        if not port.isdigit() or not (1 <= int(port) <= 65535):
            raise ValueError("Server port must be between 1 and 65535.")
        return host, str(int(port))
    return value, None


def install_and_launch():
    global busy
    if busy:
        return

    username = username_entry.get().strip()
    version = version_box.get().strip()
    server = server_entry.get().strip()
    ram = int(round(ram_slider.get()))

    if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", username):
        messagebox.showwarning(
            "Invalid player name",
            "Use 3–16 English letters, numbers or underscores."
        )
        return
    if not version or version == "Loading versions...":
        messagebox.showwarning("Version required", "Choose a Minecraft version first.")
        return
    try:
        host, port = parse_server(server)
    except ValueError as error:
        messagebox.showwarning("Invalid server address", str(error))
        return

    save_preferences()
    busy = True
    play_button.configure(state="disabled", text="PREPARING MINECRAFT...")
    refresh_button.configure(state="disabled")
    save_button.configure(state="disabled")
    open_folder_button.configure(state="disabled")
    set_progress(0)
    set_status(f"Preparing Minecraft {version} with {ram} GB RAM...")

    def worker():
        try:
            logging.info(
                "Launch requested | version=%s | username=%s | ram=%s",
                version, username, ram
            )

            def on_status(value):
                set_status(str(value))

            progress_state = {"maximum": 0}

            def on_progress(value):
                set_progress(value, progress_state["maximum"])

            def on_maximum(value):
                try:
                    progress_state["maximum"] = int(value)
                    if progress_state["maximum"] > 0:
                        set_progress(0, progress_state["maximum"])
                except (TypeError, ValueError):
                    logging.exception("Invalid installation progress maximum")

            callback = {
                "setStatus": on_status,
                "setProgress": on_progress,
                "setMax": on_maximum,
            }

            set_status("Downloading or checking game files...")
            mc.install.install_minecraft_version(
                version, str(GAME_DIR), callback=callback
            )

            set_status("Building launch command...")
            options = mc.utils.generate_test_options()
            options["username"] = username
            options["uuid"] = str(uuid.uuid3(
                uuid.NAMESPACE_DNS, username.lower()
            ))
            options["token"] = ""
            options["jvmArguments"] = [
                f"-Xms{min(2, ram)}G",
                f"-Xmx{ram}G",
            ]
            options["launcherName"] = "MiniCraft"
            options["launcherVersion"] = APP_VERSION
            if host:
                options["server"] = host
            if port:
                options["port"] = port

            command = mc.command.get_minecraft_command(
                version, str(GAME_DIR), options
            )
            set_status("Starting Minecraft. One moment...")
            process = subprocess.Popen(command, cwd=str(GAME_DIR))
            logging.info("Minecraft process created with PID %s", process.pid)
            set_progress(1)
            set_status("Minecraft launched! Have a great adventure. 🦊")
        except Exception as error:
            logging.exception("Minecraft launch failed")
            set_status(f"Launch failed: {error}", True)
            ui(lambda: messagebox.showerror(
                "Minecraft could not start",
                f"{error}\n\nSee the log file for details:\n{LOG_DIR / 'launcher.log'}"
            ))
        finally:
            def finish():
                global busy
                busy = False
                play_button.configure(state="normal", text="▶   PLAY MINECRAFT")
                refresh_button.configure(state="normal")
                save_button.configure(state="normal")
                open_folder_button.configure(state="normal")
            ui(finish)

    threading.Thread(target=worker, daemon=True).start()


def on_close():
    try:
        save_preferences()
    finally:
        app.destroy()


app.protocol("WM_DELETE_WINDOW", on_close)
refresh_background()
load_versions()
app.mainloop()
