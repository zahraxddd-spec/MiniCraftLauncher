import customtkinter as ctk
import minecraft_launcher_lib as mc
import subprocess
import threading
import uuid
import os
from PIL import Image, ImageFilter, ImageDraw

# -------------------- CONFIG --------------------

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = mc.utils.get_minecraft_directory()
IMAGE_PATH = os.path.join(BASE_DIR, "assets", "background.png")

WIDTH, HEIGHT = 1000, 700

if not os.path.isfile(IMAGE_PATH):
    raise FileNotFoundError(
        f"Background image not found: {IMAGE_PATH}\n"
        "Make sure assets/background.png exists."
    )

app = ctk.CTk()
app.title("MiniCraft Launcher")
app.geometry(f"{WIDTH}x{HEIGHT}")
app.resizable(False, False)

# Keep image objects alive for the lifetime of the window.
image_refs = []

# -------------------- BACKGROUND --------------------

original_image = Image.open(IMAGE_PATH).convert("RGBA")
original_image = original_image.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)

background_image = ctk.CTkImage(
    light_image=original_image,
    dark_image=original_image,
    size=(WIDTH, HEIGHT)
)
image_refs.append(background_image)

background = ctk.CTkLabel(app, text="", image=background_image)
background.place(x=0, y=0, relwidth=1, relheight=1)
background.lower()

# -------------------- GLASS PANEL ENGINE --------------------

def create_glass_image(x, y, width, height):
    glass = original_image.crop((x, y, x + width, y + height))
    glass = glass.filter(ImageFilter.GaussianBlur(13))

    tint = Image.new("RGBA", (width, height), (14, 21, 34, 158))
    glass = Image.alpha_composite(glass, tint)

    # Rounded transparent corners and a subtle glass highlight.
    mask = Image.new("L", (width, height), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        (0, 0, width - 1, height - 1),
        radius=20,
        fill=255
    )
    glass.putalpha(mask)

    draw = ImageDraw.Draw(glass)
    draw.rounded_rectangle(
        (1, 1, width - 2, height - 2),
        radius=20,
        outline=(235, 246, 255, 105),
        width=2
    )
    return ctk.CTkImage(
        light_image=glass,
        dark_image=glass,
        size=(width, height)
    )

glass_panels = []

def add_glass_panel(x, y, width, height):
    img = create_glass_image(x, y, width, height)
    glass_panels.append(img)

    panel = ctk.CTkLabel(
        app,
        text="",
        image=img,
        width=width,
        height=height,
        fg_color="transparent"
    )
    # IMPORTANT: width/height belong in the widget constructor,
    # not in place(). This avoids the CustomTkinter ValueError.
    panel.place(x=x, y=y)

add_glass_panel(30, 35, 940, 100)
add_glass_panel(30, 155, 940, 135)
add_glass_panel(30, 310, 940, 180)

# -------------------- HEADER --------------------

ctk.CTkLabel(
    app,
    text="MINICRAFT",
    font=("Arial", 36, "bold"),
    text_color="#64ee80",
    fg_color="transparent"
).place(x=65, y=55)

ctk.CTkLabel(
    app,
    text="JAVA EDITION",
    font=("Arial", 14, "bold"),
    text_color="#eeeeee",
    fg_color="transparent"
).place(x=805, y=75)

# -------------------- PLAYER PROFILE --------------------

ctk.CTkLabel(
    app,
    text="PLAYER PROFILE",
    font=("Arial", 19, "bold"),
    text_color="white",
    fg_color="transparent"
).place(x=65, y=175)

username_entry = ctk.CTkEntry(
    app,
    placeholder_text="Enter your Minecraft username",
    width=420,
    height=43,
    corner_radius=12,
    fg_color="#202938",
    border_color="#aab8c8",
    border_width=1
)
username_entry.place(x=65, y=220)

# -------------------- GAME SETTINGS --------------------

ctk.CTkLabel(
    app,
    text="GAME SETTINGS",
    font=("Arial", 19, "bold"),
    text_color="white",
    fg_color="transparent"
).place(x=65, y=330)

version_box = ctk.CTkComboBox(
    app,
    values=["Loading versions..."],
    width=420,
    height=43,
    corner_radius=12,
    fg_color="#202938",
    border_color="#aab8c8",
    button_color="#269b48"
)
version_box.place(x=65, y=375)

server_entry = ctk.CTkEntry(
    app,
    placeholder_text="Server IP (Optional)",
    width=420,
    height=43,
    corner_radius=12,
    fg_color="#202938",
    border_color="#aab8c8"
)
server_entry.place(x=65, y=430)

# -------------------- STATUS --------------------

status = ctk.CTkLabel(
    app,
    text="Initializing Launcher...",
    font=("Arial", 13, "bold"),
    text_color="#ffffff",
    fg_color="#17202b",
    corner_radius=10,
    padx=15,
    pady=7
)
status.place(relx=0.5, y=610, anchor="center")

def update_status(message):
    app.after(0, lambda: status.configure(text=message))

# -------------------- VERSION LIST --------------------

def load_versions():
    def task():
        try:
            update_status("Loading Minecraft versions...")
            versions = mc.utils.get_version_list()
            releases = [
                item["id"] for item in versions
                if item.get("type") == "release"
            ]

            def finish():
                version_box.configure(values=releases)
                if releases:
                    version_box.set(mc.utils.get_latest_version()["release"])
                    status.configure(text="Launcher Ready")
                else:
                    status.configure(text="No release versions found")

            app.after(0, finish)

        except Exception as error:
            update_status(f"Version Error: {error}")

    threading.Thread(target=task, daemon=True).start()

# -------------------- INSTALL AND LAUNCH --------------------

def install_and_launch():
    username = username_entry.get().strip()
    version = version_box.get().strip()
    server = server_entry.get().strip()

    if not username:
        status.configure(text="Please enter a username")
        return
    if not version or version == "Loading versions...":
        status.configure(text="Please select a Minecraft version")
        return

    play_button.configure(state="disabled")

    def task():
        try:
            update_status("Installing Minecraft...")
            mc.install.install_minecraft_version(version, GAME_DIR)

            update_status("Preparing game...")
            options = mc.utils.generate_test_options()
            options["username"] = username
            options["uuid"] = str(uuid.uuid3(
                uuid.NAMESPACE_DNS, username.lower()
            ))
            options["token"] = ""

            if server:
                options["server"] = server

            command = mc.command.get_minecraft_command(
                version, GAME_DIR, options
            )

            update_status("Starting Minecraft...")
            subprocess.Popen(command, cwd=GAME_DIR)
            update_status("Minecraft process started")

        except Exception as error:
            update_status(f"Launch Error: {error}")

        finally:
            app.after(0, lambda: play_button.configure(state="normal"))

    threading.Thread(target=task, daemon=True).start()

# -------------------- PLAY BUTTON --------------------

play_button = ctk.CTkButton(
    app,
    text="▶  PLAY MINECRAFT",
    width=400,
    height=65,
    corner_radius=16,
    font=("Arial", 23, "bold"),
    fg_color="#20a34a",
    hover_color="#36cf67",
    text_color="white",
    border_width=1,
    border_color="#a4ffc0",
    command=install_and_launch
)
play_button.place(relx=0.5, y=535, anchor="center")

# -------------------- FOOTER --------------------

ctk.CTkLabel(
    app,
    text="MINICRAFT LAUNCHER  |  VERSION 2.2",
    font=("Arial", 11),
    text_color="#eeeeee",
    fg_color="#17202b",
    corner_radius=8,
    padx=10,
    pady=5
).place(relx=0.5, y=675, anchor="center")

# -------------------- START --------------------

load_versions()
app.mainloop()
