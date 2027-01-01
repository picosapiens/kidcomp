#!/usr/bin/env python3
# Copyright (C) 2026 Picosapiens
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://gnu.org>.

import colorsys
import json
import math
import os
import platform
import random
import shutil
import struct
import subprocess
import tkinter as tk
import tkinter.font as tkfont
import wave
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk

# --- Paths & Directories ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "story_assets")
PROPS_DIR = os.path.join(ASSETS_DIR, "props")
SOUND_DIR = os.path.join(BASE_DIR, "sounds_print")

_PROP_RENDERERS = {}
try:
    import build_story_assets as _story_assets
    for _info in _story_assets.get_manifest().get("themes", {}).values():
        for _entry in _info.get("props", []):
            _PROP_RENDERERS[_entry[0]] = (_story_assets.render_prop, _story_assets.PROP_SIZE)
except Exception:
    pass

try:
    import build_expansion_pack as _exp_assets
    if hasattr(_exp_assets, "render_prop"):
        for _info in _exp_assets.get_manifest().get("themes", {}).values():
            for _entry in _info.get("props", []):
                _PROP_RENDERERS[_entry[0]] = (_exp_assets.render_prop, getattr(_exp_assets, "PROP_SIZE", 96))
except Exception:
    pass

PROJECTS_DIR = os.path.join(BASE_DIR, "print_projects")
EXPORT_DIR = os.path.join(BASE_DIR, "print_exports")
SESSION_FILE = os.path.join(PROJECTS_DIR, "session.json")
PAINT_DIRS = [os.path.join(BASE_DIR, "drawings")]

for _d in (SOUND_DIR, PROJECTS_DIR, EXPORT_DIR):
    os.makedirs(_d, exist_ok=True)

# Format Specifications: locked once chosen from the Start Screen
FORMATS = {
    "CARD": {
        "title": "Folded Card",
        "subtitle": "Quarter-fold greeting card (prints on 1 sheet!)",
        "w": 510,
        "h": 660,
        "two_sided": True,
        "front_label": "Front Cover",
        "back_label": "Inside Message",
        "flip_to_back": "↻ Open Inside",
        "flip_to_front": "↺ Front Cover",
        "color": "#8E6C68",
        "default_front": "HAPPY BIRTHDAY!",
        "default_back": "Have a super fun day!",
    },
    "POSTCARD": {
        "title": "Postcard",
        "subtitle": "Half-sheet postcard (front & back)",
        "w": 765,
        "h": 495,
        "two_sided": True,
        "front_label": "Picture Front",
        "back_label": "Stamp & Note Back",
        "flip_to_back": "↻ Flip to Back",
        "flip_to_front": "↺ Flip to Front",
        "color": "#5A7D82",
        "default_front": "HELLO FROM ME!",
        "default_back": "Wish you were here!",
    },
    "SIGN": {
        "title": "Door Sign",
        "subtitle": "Tall poster sign for your bedroom door",
        "w": 540,
        "h": 700,
        "two_sided": False,
        "front_label": "Door Sign",
        "back_label": "",
        "flip_to_back": "",
        "flip_to_front": "",
        "color": "#5E8371",
        "default_front": "WELCOME TO MY ROOM!",
        "default_back": "",
    },
    "AWARD": {
        "title": "Award",
        "subtitle": "Wide ribbon certificate for a great job",
        "w": 740,
        "h": 520,
        "two_sided": False,
        "front_label": "Award Certificate",
        "back_label": "",
        "flip_to_back": "",
        "flip_to_front": "",
        "color": "#8F8258",
        "default_front": "SUPER HELPER AWARD",
        "default_subtext": "Presented to a Super Star!",
        "default_back": "",
    },
}

FORMAT_ORDER = ["CARD", "POSTCARD", "SIGN", "AWARD"]

PAPER_COLORS = [
    ("Cream",   "#FFFDF7"),
    ("Sky",     "#EBF5FB"),
    ("Mint",    "#E8F8F5"),
    ("Peach",   "#FEF5E7"),
    ("Lilac",   "#F5EEF8"),
    ("Sunny",   "#FEF9E7"),
]

BORDER_STYLES = [
    ("NONE",     "No Border"),
    ("STARS",    "★ Stars"),
    ("HEARTS",   "♥ Hearts"),
    ("DOTS",     "● Rainbow Dots"),
    ("STRIPES",  "▰ Candy Stripes"),
    ("DOUBLE",   "回 Classic Frame"),
]

TEXT_COLORS = [
    ("#2C3E50", "Ink"),
    ("#C0392B", "Red"),
    ("#1F618D", "Blue"),
    ("#1E8449", "Green"),
    ("#7D3C98", "Purple"),
    ("#D35400", "Orange"),
]

# Built-in fallback vector shapes if story_assets/props is absent or supplemented
BUILTIN_SHAPES = [
    ("shape_star",    "Star"),
    ("shape_heart",   "Heart"),
    ("shape_balloon", "Balloon"),
    ("shape_cake",    "Cake"),
    ("shape_crown",   "Crown"),
    ("shape_rocket",  "Rocket"),
    ("shape_dino",    "Dino"),
    ("shape_rainbow", "Rainbow"),
    ("shape_sun",     "Sun"),
    ("shape_flower",  "Flower"),
    ("shape_trophy",  "Trophy"),
    ("shape_car",     "Race Car"),
]

PEOPLE_IDS = {"princess", "king", "adv_wizard"}
SKIN_BASE_RGB = (250, 215, 160)
SKIN_TONES = [
    (253, 235, 208),
    (250, 215, 160),
    (224, 172, 105),
    (165, 105, 79),
    (110, 63, 42),
]

PAINT_SWATCHES = [
    (231, 76, 60),    # Red
    (52, 152, 219),   # Blue
    (46, 204, 113),   # Green
    (155, 89, 182),   # Purple
    (243, 156, 18),   # Gold
]

PROTECTED_RGBS = {
    (28, 40, 51), (44, 62, 80), (0, 0, 0), (255, 255, 255),
    (255, 253, 247), (236, 240, 241), (189, 195, 199), (149, 165, 166),
    (133, 193, 233), (174, 214, 241), (214, 234, 248), (93, 173, 226),
}


def is_person_prop(prop_id):
    return prop_id.startswith("ppl_") or prop_id in PEOPLE_IDS


def recolor_sticker_image(rgba_img, prop_id, color_idx, sample_img=None):
    if prop_id.startswith("paint::"):
        return rgba_img
    color_idx = int(color_idx) % 5
    if is_person_prop(prop_id):
        target_skin = SKIN_TONES[color_idx]
        if target_skin == SKIN_BASE_RGB:
            return rgba_img
        out = rgba_img.copy()
        px = out.load()
        w, h = out.size
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if (
                    a > 0
                    and abs(r - SKIN_BASE_RGB[0]) <= 6
                    and abs(g - SKIN_BASE_RGB[1]) <= 6
                    and abs(b - SKIN_BASE_RGB[2]) <= 6
                ):
                    px[x, y] = (target_skin[0], target_skin[1], target_skin[2], a)
        return out

    if color_idx == 0:
        return rgba_img

    # Scan small 96x96 reference image for dominant color when provided
    scan_src = sample_img if sample_img is not None else rgba_img
    counts = {}
    for r, g, b, a in scan_src.getdata():
        if a > 200 and (r, g, b) not in PROTECTED_RGBS:
            counts[(r, g, b)] = counts.get((r, g, b), 0) + 1
    if not counts:
        return rgba_img

    primary_src = max(counts.items(), key=lambda kv: kv[1])[0]
    src_h, src_s, src_v = colorsys.rgb_to_hsv(
        primary_src[0] / 255.0, primary_src[1] / 255.0, primary_src[2] / 255.0
    )
    new_pri = PAINT_SWATCHES[(color_idx - 1) % len(PAINT_SWATCHES)]
    dst_h, dst_s, _ = colorsys.rgb_to_hsv(
        new_pri[0] / 255.0, new_pri[1] / 255.0, new_pri[2] / 255.0
    )

    out = rgba_img.copy()
    px = out.load()
    w, h = out.size
    rgb_map = {}
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0 or (r, g, b) in PROTECTED_RGBS:
                continue
            key = (r, g, b)
            mapped = rgb_map.get(key)
            if mapped is None:
                ph, ps, pv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                hue_diff = min(abs(ph - src_h), 1.0 - abs(ph - src_h))
                if ps > 0.18 and hue_diff <= 0.09:
                    ratio = pv / max(0.01, src_v)
                    new_v = max(0.15, min(1.0, 0.88 * ratio))
                    nr, ng, nb = colorsys.hsv_to_rgb(dst_h, dst_s, new_v)
                    mapped = (int(nr * 255), int(ng * 255), int(nb * 255))
                else:
                    mapped = key
                rgb_map[key] = mapped
            if mapped != key:
                px[x, y] = (mapped[0], mapped[1], mapped[2], a)
    return out


# --- Sound Effects & Offline Speech ---
VOICE_ENABLED = True
_tts_proc = None


def _write_wav(path, samples, rate=44100):
    frames = bytearray()
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        frames.extend(struct.pack("<h", int(clamped * 32767)))
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(frames))


def ensure_sounds():
    rate = 44100
    click_p = os.path.join(SOUND_DIR, "click.wav")
    if not os.path.exists(click_p):
        n = int(rate * 0.04)
        _write_wav(click_p, [math.sin(2 * math.pi * 680 * (i / rate)) * 0.25 * math.exp(-(i / rate) * 70) for i in range(n)], rate)

    pop_p = os.path.join(SOUND_DIR, "pop.wav")
    if not os.path.exists(pop_p):
        n = int(rate * 0.08)
        _write_wav(pop_p, [math.sin(2 * math.pi * (380 + 420 * (i / n)) * (i / rate)) * 0.30 * math.exp(-(i / rate) * 35) for i in range(n)], rate)

    uhoh_p = os.path.join(SOUND_DIR, "uhoh.wav")
    if not os.path.exists(uhoh_p):
        n = int(rate * 0.38)
        samples = [0.0] * n
        for st, dur, f0, f1 in ((0.0, 0.13, 390.0, 355.0), (0.16, 0.20, 325.0, 235.0)):
            s0, s1 = int(rate * st), min(n, int(rate * (st + dur)))
            span = max(1, s1 - s0)
            for i in range(s0, s1):
                t = (i - s0) / rate
                freq = f0 + (f1 - f0) * ((i - s0) / span)
                env = min(1.0, t / 0.015) * math.exp(-t * 7.0)
                samples[i] += math.sin(2 * math.pi * freq * t) * 0.38 * env
        _write_wav(uhoh_p, samples, rate)

    chime_p = os.path.join(SOUND_DIR, "chime.wav")
    if not os.path.exists(chime_p):
        n = int(rate * 0.45)
        samples = [0.0] * n
        for st, freq in ((0.0, 523.25), (0.10, 659.25), (0.20, 783.99)):
            s0 = int(rate * st)
            for i in range(s0, min(n, s0 + int(rate * 0.22))):
                dt = (i - s0) / rate
                samples[i] += math.sin(2 * math.pi * freq * dt) * 0.30 * math.exp(-dt * 9)
        _write_wav(chime_p, samples, rate)


def play_sound(name):
    path = os.path.join(SOUND_DIR, f"{name}.wav")
    if not os.path.exists(path):
        return
    sysname = platform.system()
    try:
        if sysname == "Linux" and shutil.which("aplay"):
            subprocess.Popen(["aplay", "-q", path], stderr=subprocess.DEVNULL)
        elif sysname == "Darwin":
            subprocess.Popen(["afplay", path], stderr=subprocess.DEVNULL)
        elif sysname == "Windows":
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass


def stop_speech():
    global _tts_proc
    if _tts_proc is not None and _tts_proc.poll() is None:
        try:
            _tts_proc.terminate()
        except Exception:
            pass
    _tts_proc = None


def speak_text(phrase):
    global _tts_proc
    if not VOICE_ENABLED or not phrase:
        return
    stop_speech()
    sysname = platform.system()
    try:
        if sysname == "Linux":
            for cmd in ("espeak-ng", "espeak", "spd-say"):
                if shutil.which(cmd):
                    args = [cmd, "-s", "155", "-p", "60", phrase] if "espeak" in cmd else [cmd, phrase]
                    _tts_proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    break
        elif sysname == "Darwin":
            _tts_proc = subprocess.Popen(["say", "-r", "165", phrase], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif sysname == "Windows":
            safe_phrase = phrase.replace("'", "''")
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.Rate = 0; "
                f"$s.Speak('{safe_phrase}')"
            )
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            _tts_proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
            )
    except Exception:
        pass


def draw_builtin_shape(shape_id, size=96):
    """Renders crisp cartoon vector stickers for built-in Print Shop shapes."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink = "#2C3E50"
    cx, cy = size // 2, size // 2

    if shape_id == "shape_star":
        pts = []
        for k in range(10):
            ang = math.radians(-90 + k * 36)
            r = 40 if k % 2 == 0 else 18
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        d.polygon(pts, fill="#F1C40F", outline=ink)
    elif shape_id == "shape_heart":
        d.ellipse([14, 18, 50, 54], fill="#E74C3C", outline=ink, width=3)
        d.ellipse([46, 18, 82, 54], fill="#E74C3C", outline=ink, width=3)
        d.polygon([(16, 42), (80, 42), (48, 82)], fill="#E74C3C", outline=ink)
        d.ellipse([18, 22, 48, 50], fill="#E74C3C")
        d.ellipse([48, 22, 78, 50], fill="#E74C3C")
    elif shape_id == "shape_balloon":
        d.line([(48, 66), (44, 80), (52, 92)], fill=ink, width=3)
        d.ellipse([22, 10, 74, 68], fill="#3498DB", outline=ink, width=3)
        d.ellipse([32, 18, 44, 34], fill="#AED6F1")
    elif shape_id == "shape_cake":
        d.rounded_rectangle([18, 44, 78, 82], radius=6, fill="#E67E22", outline=ink, width=3)
        d.rectangle([18, 56, 78, 64], fill="#FDEBD0")
        d.rectangle([45, 24, 51, 44], fill="#3498DB", outline=ink, width=2)
        d.ellipse([43, 12, 53, 25], fill="#F1C40F", outline="#E74C3C", width=2)
    elif shape_id == "shape_crown":
        d.polygon([(14, 72), (14, 30), (32, 50), (48, 22), (64, 50), (82, 30), (82, 72)], fill="#F1C40F", outline=ink)
        for jx, col in ((28, "#E74C3C"), (48, "#3498DB"), (68, "#2ECC71")):
            d.ellipse([jx - 5, 56, jx + 5, 66], fill=col, outline=ink, width=1)
    elif shape_id == "shape_rocket":
        d.polygon([(24, 64), (12, 82), (32, 74)], fill="#E74C3C", outline=ink)
        d.polygon([(72, 64), (84, 82), (64, 74)], fill="#E74C3C", outline=ink)
        d.ellipse([32, 12, 64, 78], fill="#3498DB", outline=ink, width=3)
        d.ellipse([40, 34, 56, 50], fill="#D6EAF8", outline=ink, width=2)
    elif shape_id == "shape_dino":
        d.rounded_rectangle([24, 38, 68, 72], radius=12, fill="#27AE60", outline=ink, width=3)
        d.rounded_rectangle([54, 18, 82, 42], radius=8, fill="#27AE60", outline=ink, width=3)
        d.polygon([(26, 52), (10, 66), (28, 68)], fill="#27AE60", outline=ink)
        d.rectangle([32, 70, 42, 86], fill="#27AE60", outline=ink, width=2)
        d.rectangle([52, 70, 62, 86], fill="#27AE60", outline=ink, width=2)
        d.ellipse([68, 24, 74, 30], fill=ink)
    elif shape_id == "shape_rainbow":
        for idx, col in enumerate(("#E74C3C", "#F39C12", "#F1C40F", "#2ECC71", "#3498DB")):
            pad = 10 + idx * 7
            d.arc([pad, 22 + idx * 6, 96 - pad, 108], start=180, end=360, fill=col, width=7)
    elif shape_id == "shape_sun":
        for k in range(12):
            ang = math.radians(k * 30)
            d.line([(cx + 26 * math.cos(ang), cy + 26 * math.sin(ang)), (cx + 42 * math.cos(ang), cy + 42 * math.sin(ang))], fill="#F39C12", width=4)
        d.ellipse([24, 24, 72, 72], fill="#F1C40F", outline=ink, width=3)
    elif shape_id == "shape_flower":
        d.line([(48, 52), (48, 88)], fill="#27AE60", width=5)
        for k in range(6):
            ang = math.radians(k * 60)
            px, py = cx + 18 * math.cos(ang), 38 + 18 * math.sin(ang)
            d.ellipse([px - 11, py - 11, px + 11, py + 11], fill="#E84393", outline=ink, width=2)
        d.ellipse([36, 26, 60, 50], fill="#F1C40F", outline=ink, width=2)
    elif shape_id == "shape_trophy":
        d.rounded_rectangle([28, 16, 68, 54], radius=8, fill="#F1C40F", outline=ink, width=3)
        d.rectangle([43, 54, 53, 72], fill="#F1C40F", outline=ink, width=2)
        d.rectangle([30, 72, 66, 84], fill="#8E44AD", outline=ink, width=2)
    else:  # shape_car
        d.rounded_rectangle([12, 44, 84, 68], radius=8, fill="#E74C3C", outline=ink, width=3)
        d.polygon([(26, 44), (36, 26), (62, 26), (72, 44)], fill="#E74C3C", outline=ink)
        d.ellipse([20, 58, 38, 76], fill="#2C3E50", outline=ink, width=2)
        d.ellipse([58, 58, 76, 76], fill="#2C3E50", outline=ink, width=2)
    return img


def load_pil_font(size, bold=True):
    sysname = platform.system()
    if sysname == "Windows":
        win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        candidates = [
            os.path.join(win_fonts, "segoeuib.ttf" if bold else "segoeui.ttf"),
            os.path.join(win_fonts, "arialbd.ttf" if bold else "arial.ttf"),
        ]
    elif sysname == "Darwin":
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial Bold.ttf" if bold else "/Library/Fonts/Arial.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


class KidsPrintShopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("KidComp Print Shop")
        self.root.geometry("1024x600")
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg="#252A30")

        self.ui_font = "DejaVu Sans" if "DejaVu Sans" in tkfont.families() else "Helvetica"
        self.project_dir = None
        self.project = None
        self.side = "front"
        self.selected_idx = None
        self.moving_sticker = False
        self.adding_new_sticker = False
        self.undo_stack = []
        self.img_cache = {}
        self.sticker_catalog = self._discover_stickers()
        self.active_cat = next(iter(self.sticker_catalog.keys()), "Shapes")
        self.sticker_page = 0

        self.root.bind_all("<Control-z>", lambda e: self.undo())
        self.root.bind_all("<Control-Z>", lambda e: self.undo())
        self.root.bind("<Escape>", self._handle_escape)

        self._restore_last_session()

    def _clear_root(self):
        for child in self.root.winfo_children():
            child.destroy()

    def _clean_cat_title(self, raw_name):
        return raw_name.strip().replace("_", " ").title()

    def _get_category_icon_tk(self, cat_id):
        """Builds a crisp 26x26 icon from the category's first sticker so every tab has a real picture."""
        key = ("cat_icon", cat_id)
        if key in self.img_cache:
            return self.img_cache[key]
        items = self.sticker_catalog.get(cat_id, [])
        pid = items[0][0] if items else "shape_star"
        img = self._get_base_sticker_pil(pid)
        img = img.resize((26, 26), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        self.img_cache[key] = photo
        return photo

    def _fallback_category(self, pid):
        low = pid.lower()
        tokens = set(low.replace("-", "_").split("_"))

        # 0. Exact built-in Print Shop vector shapes first
        if low in ("shape_star", "shape_heart", "shape_rainbow", "shape_sun"):
            return "Shapes"
        if low == "shape_dino":
            return "Animals"
        if low in ("shape_rocket", "shape_car"):
            return "Vehicles"
        if low == "shape_flower":
            return "Nature"
        if low in ("shape_cake",):
            return "Nature"
        if low in ("shape_balloon", "shape_crown", "shape_trophy"):
            return "Toys & Gear"

        # 1. Vehicles & Space (checked BEFORE People so "Pirate Ship" & "Police Cruiser" land here!)
        if (
            low.startswith(("veh_", "car_", "space_", "boat_", "plane_", "train_", "trans_"))
            or tokens & {
                "car", "cars", "truck", "trucks", "bus", "train", "trains", "plane", "airplane", "jet",
                "helicopter", "boat", "ship", "cruiser", "submarine", "rocket", "ufo", "spaceship",
                "rover", "planet", "moon", "meteor", "comet", "satellite", "telescope", "bike", "bicycle",
                "tractor", "ambulance", "firetruck", "wagon", "sled", "scooter", "motorcycle"
            }
        ):
            return "Vehicles"

        # 2. Animals & Creatures
        if (
            low.startswith(("ani_", "pet_", "dino_", "bug_", "sea_", "bird_", "farm_", "zoo_", "wild_", "creature_"))
            or tokens & {
                "dog", "puppy", "cat", "kitten", "bear", "lion", "tiger", "bird", "fish", "shark", "whale",
                "dolphin", "frog", "duck", "bunny", "rabbit", "horse", "pony", "cow", "pig", "sheep",
                "dino", "dinosaur", "trex", "dragon", "unicorn", "butterfly", "bee", "owl", "fox", "wolf",
                "monkey", "elephant", "giraffe", "penguin", "turtle", "snake", "spider", "bug", "crab",
                "octopus", "squirrel", "deer", "mouse", "bat", "worm", "snail", "paw"
            }
        ):
            return "Animals"

        # 3. People & Characters
        if (
            is_person_prop(low)
            or low.startswith(("char_", "kid_", "hero_", "prof_", "job_", "role_"))
            or tokens & {
                "boy", "girl", "kid", "child", "baby", "man", "woman", "person", "pirate", "astronaut",
                "doctor", "nurse", "firefighter", "police", "chef", "knight", "ninja", "alien", "monster",
                "ghost", "mermaid", "fairy", "wizard", "witch", "princess", "prince", "king", "queen",
                "elf", "giant", "clown", "hero", "superhero"
            }
        ):
            return "People"

        # 4. Shapes & Symbols
        if (
            low.startswith(("sym_", "ui_"))
            or tokens & {"shape", "star", "heart", "diamond", "circle", "square", "triangle", "arrow", "sparkle"}
        ):
            return "Shapes"

        # 5. Nature & Food
        if (
            low.startswith(("nat_", "tree_", "plant_", "weather_", "env_", "food_", "fruit_", "veg_", "sweet_", "drink_"))
            or tokens & {
                "tree", "flower", "plant", "leaf", "bush", "grass", "mountain", "hill", "cloud", "rain", "snow",
                "sun", "rainbow", "camp", "campfire", "rock", "stone", "shell", "river", "ocean", "island",
                "mushroom", "cactus", "acorn", "log", "water", "wave", "fire", "garden",
                "cake", "cupcake", "cookie", "ice", "cream", "pizza", "burger", "apple", "banana", "berry",
                "strawberry", "watermelon", "carrot", "corn", "bread", "donut", "candy", "pie", "milk", "juice",
                "egg", "cheese", "sandwich", "taco", "popcorn", "picnic"
            }
        ):
            return "Nature"

        # 6. Places & Home
        if (
            low.startswith(("home_", "town_", "city_", "room_", "furn_", "school_", "bldg_", "house_"))
            or tokens & {
                "house", "home", "castle", "tower", "bridge", "barn", "farm", "school", "store", "shop", "tent",
                "hut", "cabin", "lighthouse", "bed", "chair", "table", "couch", "sofa", "desk", "lamp", "clock",
                "door", "window", "fence", "gate", "bench", "mailbox", "sign", "ladder", "well", "fountain", "rug"
            }
        ):
            return "Places"

        # 7. Toys, Playsets & Adventure Gear (LEGO, robots, crowns, treasure, sports, instruments)
        if (
            low.startswith(("adv_", "mag_", "fan_", "cast_", "roy_", "quest_", "toy_", "lego_", "play_"))
            or tokens & {
                "lego", "leggo", "block", "blocks", "brick", "robot", "doll", "teddy", "ball", "balloon",
                "crown", "wand", "sword", "shield", "armor", "helmet", "treasure", "chest", "coin", "gold",
                "gem", "jewel", "crystal", "potion", "spell", "scroll", "map", "compass", "key", "throne",
                "cauldron", "lantern", "torch", "flag", "banner", "trophy", "medal", "guitar", "drum", "kite"
            }
        ):
            return "Toys & Gear"

        # 8. Everyday Things & Tools
        return "Things"


    def _load_story_writer_manifest(self):
        """Recursively inspects JSON files in story_assets/ (and sibling folders) to extract category -> prop mappings."""
        prop_meta = {}
        ordered_cats = []
        SKIP_KEYS = {
            "meta", "metadata", "config", "settings", "scenes", "backgrounds",
            "page", "pages", "layout", "layouts", "slots", "ui", "theme_info",
            "version", "default", "defaults", "templates", "template",
        }

        def record(cat_name, pid, lbl=None):
            if not cat_name or not pid:
                return
            clean_cat = str(cat_name).strip().replace("_", " ").title()
            clean_pid = os.path.splitext(os.path.basename(str(pid)))[0]
            if clean_cat not in ordered_cats:
                ordered_cats.append(clean_cat)
            prop_meta[clean_pid] = (clean_cat, lbl)

        def walk_json(node, current_cat=None):
            if isinstance(node, dict):
                # Check if this dict itself represents a pack/category object
                pack_title = node.get("category") or node.get("pack") or node.get("theme") or node.get("group")
                if not pack_title and any(k in node for k in ("props", "stickers", "items", "assets")):
                    pack_title = node.get("name") or node.get("title") or node.get("label") or node.get("id")

                # Check if this dict represents a single prop entry
                prop_id = node.get("id") or node.get("prop_id") or node.get("file") or node.get("filename") or node.get("image")
                if prop_id and (pack_title or current_cat) and not any(k in node for k in ("props", "stickers", "items")):
                    lbl = node.get("label") or node.get("name") or node.get("title")
                    record(pack_title or current_cat, prop_id, lbl)

                for k, v in node.items():
                    if k in ("packs", "categories", "sticker_packs", "themes", "groups"):
                        walk_json(v, current_cat)
                    elif k in ("props", "stickers", "items", "assets") and isinstance(v, list):
                        for entry in v:
                            if isinstance(entry, str):
                                record(pack_title or current_cat, entry, None)
                            else:
                                walk_json(entry, pack_title or current_cat)
                    elif k in ("props", "stickers", "items", "assets") and isinstance(v, dict):
                        for sub_k, sub_v in v.items():
                            if isinstance(sub_v, dict):
                                sub_cat = sub_v.get("category") or sub_v.get("pack") or sub_v.get("theme") or pack_title or current_cat
                                sub_lbl = sub_v.get("label") or sub_v.get("name") or sub_v.get("title")
                                record(sub_cat, sub_k, sub_lbl)
                            elif isinstance(sub_v, list):
                                for entry in sub_v:
                                    if isinstance(entry, str):
                                        record(sub_k, entry, None)
                                    else:
                                        walk_json(entry, sub_k)
                    elif isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                        # Mapping like {"Animals": ["ani_cat", "ani_dog"]}
                        for entry in v:
                            record(k, entry, None)
                    elif isinstance(v, (dict, list)):
                        clean_k = str(k).strip().lower()
                        next_cat = pack_title or (k if clean_k not in SKIP_KEYS else current_cat)
                        walk_json(v, next_cat)

            elif isinstance(node, list):
                for item in node:
                    walk_json(item, current_cat)

        search_dirs = [ASSETS_DIR, PROPS_DIR]
        for sdir in search_dirs:
            if not os.path.isdir(sdir):
                continue
            for fname in sorted(os.listdir(sdir)):
                if fname.lower().endswith(".json"):
                    jpath = os.path.join(sdir, fname)
                    try:
                        with open(jpath, "r", encoding="utf-8") as f:
                            walk_json(json.load(f))
                    except Exception:
                        continue

        return prop_meta, ordered_cats

    def refresh_stickers(self):
        play_sound("pop")
        self.img_cache.clear()
        self.sticker_catalog = self._discover_stickers()
        if self.active_cat not in self.sticker_catalog:
            self.active_cat = next(iter(self.sticker_catalog.keys()), "Shapes")
        self._build_editor_ui()
        speak_text("Updated stickers!")

    def _find_kidpaint_files(self):
        """Returns sorted list of (pid, label, full_path) for saved KidPaint JSON drawings."""
        found = []
        drawings_dir = os.path.join(BASE_DIR, "drawings")
        if not os.path.isdir(drawings_dir):
            return found

        files = sorted(
            (f for f in os.listdir(drawings_dir) if f.lower().endswith(".json") and not f.startswith("_")),
            key=lambda fn: os.path.getmtime(os.path.join(drawings_dir, fn)),
            reverse=True,
        )
        for idx, fname in enumerate(files):
            fpath = os.path.join(drawings_dir, fname)
            if not os.path.isfile(fpath):
                continue
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not data.get("strokes"):
                    continue  # Skip empty blank sheets
            except Exception:
                continue

            pid = f"paint::{fpath}"
            label = f"Art #{len(files) - idx}"
            found.append((pid, label, fpath))
        return found

    def _prepare_kidpaint_sticker(self, fpath, target_max=190):
        """Renders a KidPaint JSON vector drawing onto a transparent RGBA PIL image and trims empty margins."""
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)

        paper_idx = int(data.get("paper_idx", 0)) % 3
        paper_hexes = ["#fffdf7", "#263238", "#e3f2fd"]
        strokes = data.get("strokes", [])

        # KidPaint canvas on 1024x600 screen is ~820x530; compute exact bounding box of all strokes
        cw, ch = 840, 540
        for st in strokes:
            if st.get("type") == "brush":
                for seg in st.get("segments", []):
                    cw = max(cw, int(max(seg.get("x1", 0), seg.get("x2", 0)) + 60))
                    ch = max(ch, int(max(seg.get("y1", 0), seg.get("y2", 0)) + 60))
            elif st.get("type") in ("stamp", "text"):
                cw = max(cw, int(st.get("x", 0) + 120))
                ch = max(ch, int(st.get("y", 0) + 120))

        img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        def resolve_col(c):
            if c == "paper":
                # Eraser strokes become transparent so stickers layer cleanly on colored card paper
                return (0, 0, 0, 0)
            return c or "#212121"

        def draw_pil_stamp(kind, x, y, size, col):
            if col == (0, 0, 0, 0):
                return
            r = max(18, size * 1.45)
            outline = "#212121" if col.lower() != "#212121" else "#ffffff"
            if kind == "Star":
                pts = []
                for i in range(10):
                    ang = -math.pi / 2 + i * math.pi / 5
                    rad = r if i % 2 == 0 else r * 0.45
                    pts.append((x + math.cos(ang) * rad, y + math.sin(ang) * rad))
                d.polygon(pts, fill=col, outline=outline)
            elif kind == "Heart":
                pts = []
                for i in range(40):
                    t = (i / 40.0) * 2 * math.pi
                    hx = 16 * (math.sin(t) ** 3)
                    hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
                    pts.append((x + (hx / 16.0) * r, y + (hy / 16.0) * r))
                d.polygon(pts, fill=col, outline=outline)
            elif kind == "Smile":
                d.ellipse([x - r * 0.85, y - r * 0.85, x + r * 0.85, y + r * 0.85], fill=col, outline=outline, width=2)
                eye_r = max(1.5, r * 0.12)
                d.ellipse([x - r * 0.35, y - r * 0.32, x - r * 0.35 + eye_r * 2, y - r * 0.32 + eye_r * 2], fill=outline)
                d.ellipse([x + r * 0.35 - eye_r * 2, y - r * 0.32, x + r * 0.35, y - r * 0.32 + eye_r * 2], fill=outline)
                d.arc([x - r * 0.45, y - r * 0.15, x + r * 0.45, y + r * 0.48], start=15, end=165, fill=outline, width=2)
            elif kind == "Sun":
                for i in range(8):
                    ang = i * math.pi / 4
                    d.line(
                        [(x + math.cos(ang) * r * 0.72, y + math.sin(ang) * r * 0.72),
                         (x + math.cos(ang) * r * 1.15, y + math.sin(ang) * r * 1.15)],
                        fill=outline,
                        width=max(2, int(r * 0.22)),
                    )
                d.ellipse([x - r * 0.65, y - r * 0.65, x + r * 0.65, y + r * 0.65], fill=col, outline=outline, width=2)
            elif kind == "Flower":
                for i in range(6):
                    ang = i * math.pi / 3
                    px = x + math.cos(ang) * r * 0.56
                    py = y + math.sin(ang) * r * 0.56
                    d.ellipse([px - r * 0.36, py - r * 0.36, px + r * 0.36, py + r * 0.36], fill=col, outline=outline, width=1)
                d.ellipse([x - r * 0.32, y - r * 0.32, x + r * 0.32, y + r * 0.32], fill="#fdd835", outline=outline, width=1)
            elif kind == "Paw":
                d.ellipse([x - r * 0.55, y - r * 0.05, x + r * 0.55, y + r * 0.82], fill=col, outline=outline, width=2)
                for ox, oy in ((-0.58, -0.45), (-0.20, -0.78), (0.20, -0.78), (0.58, -0.45)):
                    d.ellipse(
                        [x + ox * r - r * 0.24, y + oy * r - r * 0.24, x + ox * r + r * 0.24, y + oy * r + r * 0.24],
                        fill=col,
                        outline=outline,
                        width=1,
                    )

        for st in strokes:
            stype = st.get("type")
            if stype == "brush":
                w = max(1, int(st.get("width", 10)))
                rad = w / 2.0
                for seg in st.get("segments", []):
                    x1, y1, x2, y2 = seg["x1"], seg["y1"], seg["x2"], seg["y2"]
                    col = resolve_col(seg.get("color"))
                    if x1 == x2 and y1 == y2:
                        d.ellipse([x1 - rad, y1 - rad, x1 + rad, y1 + rad], fill=col)
                    else:
                        d.line([(x1, y1), (x2, y2)], fill=col, width=w)
                        d.ellipse([x1 - rad, y1 - rad, x1 + rad, y1 + rad], fill=col)
                        d.ellipse([x2 - rad, y2 - rad, x2 + rad, y2 + rad], fill=col)
            elif stype == "stamp":
                draw_pil_stamp(
                    st.get("kind", "Star"),
                    st.get("x", 0),
                    st.get("y", 0),
                    st.get("width", 18),
                    resolve_col(st.get("color")),
                )
            elif stype == "text":
                bw = st.get("width", 18)
                px_size = 18 if bw <= 10 else (28 if bw <= 22 else (42 if bw <= 40 else 64))
                col = resolve_col(st.get("color"))
                if col != (0, 0, 0, 0):
                    fnt = load_pil_font(px_size, bold=True)
                    d.text((st.get("x", 0), st.get("y", 0)), st.get("text", ""), font=fnt, fill=col, anchor="lm")

        bbox = img.getbbox()
        if bbox:
            pad = 8
            img = img.crop((
                max(0, bbox[0] - pad),
                max(0, bbox[1] - pad),
                min(cw, bbox[2] + pad),
                min(ch, bbox[3] + pad),
            ))
        else:
            return draw_builtin_shape("shape_star", 96)

        sw, sh = img.size
        if max(sw, sh) > 0:
            ratio = target_max / float(max(sw, sh))
            img = img.resize((max(24, int(sw * ratio)), max(24, int(sh * ratio))), Image.Resampling.LANCZOS)
        return img

        prop_meta, ordered_cats = self._load_story_writer_manifest()
        buckets = {}

        def add_item(cat_name, pid, label, replace_existing=False):
            buckets.setdefault(cat_name, [])
            norm_lbl = label.strip().lower()
            for idx, (existing_pid, existing_lbl) in enumerate(buckets[cat_name]):
                if existing_pid == pid or existing_lbl.strip().lower() == norm_lbl:
                    if replace_existing:
                        buckets[cat_name][idx] = (pid, label)
                    return
            buckets[cat_name].append((pid, label))

        # 1. Load built-in vector shapes first as fallbacks
        for pid, label in BUILTIN_SHAPES:
            add_item(self._fallback_category(pid), pid, label)

        disk_pngs = set()
        if os.path.isdir(PROPS_DIR):
            for fname in sorted(os.listdir(PROPS_DIR)):
                if fname.lower().endswith(".png"):
                    disk_pngs.add(os.path.splitext(fname)[0])

        paint_items = self._find_kidpaint_files()
        for pid, label, _ in paint_items:
            add_item("My Art", pid, label)

        # 2. Story Writer PNGs replace any built-in fallback sharing the same label (e.g., Star, Heart)
        for pid, (cat_name, custom_lbl) in prop_meta.items():
            if pid in disk_pngs:
                label = custom_lbl or pid.split("_", 1)[-1].replace("_", " ").title()
                add_item(cat_name, pid, label, replace_existing=True)

        for pid in sorted(disk_pngs):
            if pid not in prop_meta:
                cat_name = self._fallback_category(pid)
                label = pid.split("_", 1)[-1].replace("_", " ").title()
                add_item(cat_name, pid, label, replace_existing=True)

        preferred_order = [
            "My Art",
            "Shapes",
            "Animals",
            "People",
            "Vehicles",
            "Nature",
            "Places",
            "Toys & Gear",
            "Things",
        ]
        final_catalog = {}
        for cat_name in preferred_order + ordered_cats + list(buckets.keys()):
            if cat_name in buckets and buckets[cat_name] and cat_name not in final_catalog:
                final_catalog[cat_name] = buckets[cat_name]

        return final_catalog
    def _discover_stickers(self):
        prop_meta, ordered_cats = self._load_story_writer_manifest()
        buckets = {}

        def add_item(cat_name, pid, label, replace_existing=False):
            buckets.setdefault(cat_name, [])
            norm_lbl = label.strip().lower()
            for idx, (existing_pid, existing_lbl) in enumerate(buckets[cat_name]):
                if existing_pid == pid or existing_lbl.strip().lower() == norm_lbl:
                    if replace_existing:
                        buckets[cat_name][idx] = (pid, label)
                    return
            buckets[cat_name].append((pid, label))

        # 1. Load built-in vector shapes first as fallbacks
        for pid, label in BUILTIN_SHAPES:
            add_item(self._fallback_category(pid), pid, label)

        disk_pngs = set()
        if os.path.isdir(PROPS_DIR):
            for fname in sorted(os.listdir(PROPS_DIR)):
                if fname.lower().endswith(".png"):
                    disk_pngs.add(os.path.splitext(fname)[0])

        paint_items = self._find_kidpaint_files()
        for pid, label, _ in paint_items:
            add_item("My Art", pid, label)

        # 2. Story Writer PNGs replace any built-in fallback sharing the same label (e.g., Star, Heart)
        for pid, (cat_name, custom_lbl) in prop_meta.items():
            if pid in disk_pngs:
                label = custom_lbl or pid.split("_", 1)[-1].replace("_", " ").title()
                add_item(cat_name, pid, label, replace_existing=True)

        for pid in sorted(disk_pngs):
            if pid not in prop_meta:
                cat_name = self._fallback_category(pid)
                label = pid.split("_", 1)[-1].replace("_", " ").title()
                add_item(cat_name, pid, label, replace_existing=True)

        preferred_order = [
            "My Art",
            "Shapes",
            "Animals",
            "People",
            "Vehicles",
            "Nature",
            "Places",
            "Toys & Gear",
            "Things",
        ]
        final_catalog = {}
        for cat_name in preferred_order + ordered_cats + list(buckets.keys()):
            if cat_name in buckets and buckets[cat_name] and cat_name not in final_catalog:
                final_catalog[cat_name] = buckets[cat_name]

        return final_catalog

    # =========================================================================
    # SCREEN 1: START SCREEN WITH FORMAT PICTOGRAMS & SAVED PROJECTS
    # =========================================================================
    def show_format_menu(self):
        if self.project is not None:
            self._autosave()
        self.project = None
        self.project_dir = None
        self._save_session_state(None)
        self._clear_root()

        hdr = tk.Frame(self.root, bg="#1E2328", pady=10)
        hdr.pack(fill="x")

        tk.Label(
            hdr,
            text="Print Shop — Pick What You Want to Make!",
            font=(self.ui_font, 18, "bold"),
            bg="#1E2328",
            fg="#F4F6F7",
        ).pack(side="left", padx=20)

        tk.Button(
            hdr,
            text="Quit",
            command=self.root.destroy,
            font=(self.ui_font, 12, "bold"),
            bg="#C0392B",
            fg="white",
            padx=14,
            pady=5,
            bd=0,
            takefocus=0,
            cursor="hand2",
        ).pack(side="right", padx=16)

        tk.Button(
            hdr,
            text="★ My Projects",
            command=self.open_projects_gallery,
            font=(self.ui_font, 12, "bold"),
            bg="#2980B9",
            fg="white",
            padx=14,
            pady=5,
            bd=0,
            takefocus=0,
            cursor="hand2",
        ).pack(side="right", padx=6)

        self.voice_btn = tk.Button(
            hdr,
            text="♪ Voice" if VOICE_ENABLED else "✕ Muted",
            command=self.toggle_voice,
            font=(self.ui_font, 12, "bold"),
            bg="#16A085" if VOICE_ENABLED else "#7F8C8D",
            fg="white",
            padx=12,
            pady=5,
            bd=0,
            takefocus=0,
            cursor="hand2",
        )
        self.voice_btn.pack(side="right", padx=6)

        grid = tk.Frame(self.root, bg="#252A30", padx=28, pady=20)
        grid.pack(fill="both", expand=True)

        for r in range(2):
            grid.grid_rowconfigure(r, weight=1, uniform="mrow")
        for c in range(2):
            grid.grid_columnconfigure(c, weight=1, uniform="mcol")

        for idx, fmt_key in enumerate(FORMAT_ORDER):
            spec = FORMATS[fmt_key]
            r, c = divmod(idx, 2)
            card = tk.Frame(
                grid,
                bg=spec["color"],
                highlightbackground="#3B424A",
                highlightthickness=3,
                cursor="hand2",
            )
            card.grid(row=r, column=c, sticky="nsew", padx=14, pady=14)

            pic = tk.Canvas(card, bg=spec["color"], width=190, height=160, highlightthickness=0, cursor="hand2")
            pic.pack(side="left", padx=(18, 8), pady=14)
            self._draw_format_pictogram(pic, fmt_key)

            info = tk.Frame(card, bg=spec["color"], cursor="hand2")
            info.pack(side="left", fill="both", expand=True, padx=(4, 16), pady=18)

            lbl_t = tk.Label(
                info,
                text=spec["title"],
                font=(self.ui_font, 20, "bold"),
                bg=spec["color"],
                fg="#FFFFFF",
                anchor="w",
            )
            lbl_t.pack(fill="x", pady=(16, 6))

            lbl_s = tk.Label(
                info,
                text=spec["subtitle"],
                font=(self.ui_font, 12),
                bg=spec["color"],
                fg="#F4F6F7",
                wraplength=230,
                justify="left",
                anchor="w",
            )
            lbl_s.pack(fill="x")

            for widget in (card, pic, info, lbl_t, lbl_s):
                widget.bind("<Button-1>", lambda e, fk=fmt_key: self.start_new_project(fk))

        speak_text("Pick what you want to make!")

    def _draw_format_pictogram(self, cv, fmt_key):
        """Draws an unmistakable visual icon for each physical print format."""
        ink = "#2C3E50"
        if fmt_key == "CARD":
            # Left-hinged folded greeting card: spine at x=48 from y=30 to y=146
            # Back leaf rises slightly above and peeks out to the right
            cv.create_polygon(48, 30, 142, 18, 142, 134, 124, 146, 48, 146, fill="#D5D8DC", outline=ink, width=3)
            # Front cover aligned flush along the left spine (48, 30)-(48, 146)
            cv.create_rectangle(48, 30, 124, 146, fill="#FFFDF7", outline=ink, width=3)
            # Heart emblem centered on front cover (x=86)
            cv.create_oval(70, 58, 86, 74, fill="#E74C3C", outline="")
            cv.create_oval(86, 58, 102, 74, fill="#E74C3C", outline="")
            cv.create_polygon(71, 69, 101, 69, 86, 89, fill="#E74C3C", outline="")
            cv.create_line(64, 106, 108, 106, fill="#7F8C8D", width=4)
        elif fmt_key == "POSTCARD":
            # Postcard with divided back stamp/address lines & front picture peeking
            cv.create_rectangle(20, 32, 152, 118, fill="#D5D8DC", outline=ink, width=2)
            cv.create_rectangle(32, 42, 168, 130, fill="#FFFDF7", outline=ink, width=3)
            cv.create_line(102, 50, 102, 122, fill="#95A5A6", width=2)
            cv.create_rectangle(140, 50, 160, 72, fill="#E74C3C", outline=ink, width=2)
            for ly in (84, 98, 112):
                cv.create_line(112, ly, 160, ly, fill="#7F8C8D", width=3)
            # Mini landscape on left half
            cv.create_rectangle(42, 52, 92, 116, fill="#AED6F1", outline=ink, width=2)
            cv.create_oval(50, 58, 64, 72, fill="#F1C40F", outline="")
            cv.create_polygon(42, 116, 62, 82, 82, 116, fill="#27AE60", outline="")
        elif fmt_key == "SIGN":
            # Hanging bedroom door sign with cord & star
            cv.create_line(56, 30, 95, 10, 134, 30, fill="#F4F6F7", width=3)
            cv.create_oval(90, 6, 100, 16, fill="#F1C40F", outline=ink, width=2)
            cv.create_rectangle(48, 30, 142, 146, fill="#FFFDF7", outline=ink, width=3)
            cv.create_rectangle(56, 38, 134, 138, fill="", outline="#3498DB", width=3)
            cv.create_line(66, 56, 124, 56, fill="#E74C3C", width=5)
            cv.create_line(72, 72, 118, 72, fill="#2C3E50", width=4)
            # Big star in center
            pts = []
            for k in range(10):
                ang = math.radians(-90 + k * 36)
                r = 22 if k % 2 == 0 else 10
                pts.extend([95 + r * math.cos(ang), 108 + r * math.sin(ang)])
            cv.create_polygon(pts, fill="#F1C40F", outline=ink, width=2)
        else:  # AWARD
            # Wide certificate with gold rosette ribbon
            cv.create_rectangle(22, 30, 168, 132, fill="#FFFDF7", outline=ink, width=3)
            cv.create_rectangle(30, 38, 160, 124, fill="", outline="#F1C40F", width=3)
            cv.create_line(46, 56, 144, 56, fill="#2C3E50", width=5)
            cv.create_line(58, 74, 132, 74, fill="#7F8C8D", width=4)
            # Ribbon tails + gold seal
            cv.create_polygon(82, 104, 74, 144, 88, 136, fill="#C0392B", outline=ink, width=2)
            cv.create_polygon(108, 104, 102, 136, 116, 144, fill="#C0392B", outline=ink, width=2)
            cv.create_oval(76, 84, 114, 122, fill="#F1C40F", outline=ink, width=3)
    # =========================================================================
    # SCREEN 2: FORMAT-LOCKED PRINT EDITOR
    # =========================================================================
    def _new_project_dict(self, fmt_key):
        spec = FORMATS[fmt_key]
        return {
            "format": fmt_key,
            "updated": datetime.now().isoformat(timespec="seconds"),
            "front": {
                "bg": "#FFFDF7",
                "border": "STARS",
                "text": spec["default_front"],
                "subtext": spec.get("default_subtext", ""),
                "text_color": "#2C3E50",
                "stickers": [],
            },
            "back": {
                "bg": "#FFFDF7",
                "border": "HEARTS" if fmt_key == "CARD" else "NONE",
                "text": spec["default_back"],
                "text_color": "#2C3E50",
                "stickers": [],
            },
        }

    def start_new_project(self, fmt_key):
        play_sound("pop")
        self.project_dir = None
        self.project = self._new_project_dict(fmt_key)
        self.side = "front"
        self.selected_idx = None
        self.moving_sticker = False
        self.undo_stack.clear()
        self._build_editor_ui()
        self._autosave()
        speak_text(FORMATS[fmt_key]["title"])

    def _build_editor_ui(self):
        self._clear_root()
        fmt_key = self.project["format"]
        spec = FORMATS[fmt_key]

        # --- Top Bar ---
        top = tk.Frame(self.root, bg="#1E2328", pady=6)
        top.pack(fill="x")

        btn_s = {"font": (self.ui_font, 11, "bold"), "fg": "white", "padx": 11, "pady": 4, "bd": 0, "takefocus": 0, "cursor": "hand2"}

        tk.Button(top, text="◀ Formats", command=self.show_format_menu, bg="#566573", **btn_s).pack(side="left", padx=(10, 6))

        tk.Label(
            top,
            text=f"{spec['title']} Studio",
            font=(self.ui_font, 14, "bold"),
            bg="#1E2328",
            fg="#F1C40F",
        ).pack(side="left", padx=8)

        if spec["two_sided"]:
            self.flip_side_btn = tk.Button(
                top,
                text=spec["flip_to_back"],
                command=self.toggle_card_side,
                bg="#8E44AD",
                **btn_s,
            )
            self.flip_side_btn.pack(side="left", padx=12)

        tk.Button(top, text="Quit", command=self.quit_app, bg="#C0392B", **btn_s).pack(side="right", padx=(6, 10))

        self.voice_btn = tk.Button(
            top,
            text="♪ Voice" if VOICE_ENABLED else "✕ Muted",
            command=self.toggle_voice,
            bg="#16A085" if VOICE_ENABLED else "#7F8C8D",
            **btn_s,
        )
        self.voice_btn.pack(side="right", padx=4)

        tk.Button(top, text="🖨 Print", command=self.open_print_preview, bg="#27AE60", **btn_s).pack(side="right", padx=6)

        self.coloring_var = tk.BooleanVar(value=False)

        # --- Main Workspace: Pack Right Panel FIRST so it always keeps its 440px width ---
        body = tk.Frame(self.root, bg="#252A30")
        body.pack(fill="both", expand=True, padx=10, pady=8)

        # 1. Right Panel (packed first = guaranteed 380px width)
        right = tk.Frame(body, bg="#2E353D", width=380, padx=8, pady=8)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        cat_grid = tk.Frame(right, bg="#2E353D")
        cat_grid.pack(fill="x", pady=(0, 6))
        for c_col in range(2):
            cat_grid.columnconfigure(c_col, weight=1, uniform="ccol")

        self.cat_btns = {}
        self._cat_icon_refs = []
        for idx, cid in enumerate(self.sticker_catalog.keys()):
            r_c, c_c = divmod(idx, 2)
            is_act = (cid == self.active_cat)
            clbl = self._clean_cat_title(cid)
            cicon = self._get_category_icon_tk(cid)
            self._cat_icon_refs.append(cicon)
            cb = tk.Button(
                cat_grid,
                text=f" {clbl}",
                image=cicon,
                compound="left",
                anchor="w",
                padx=6,
                pady=4,
                command=lambda k=cid, lbl=clbl: self.select_sticker_category(k, lbl),
                font=(self.ui_font, 11, "bold"),
                bg="#16A085" if is_act else "#465362",
                fg="white",
                activebackground="#1ABC9C",
                activeforeground="white",
                bd=0,
                takefocus=0,
                cursor="hand2",
            )
            cb.grid(row=r_c, column=c_c, sticky="nsew", padx=2, pady=2)
            self.cat_btns[cid] = cb

        st_hdr = tk.Frame(right, bg="#2E353D")
        st_hdr.pack(fill="x")
        self.page_lbl = tk.Label(st_hdr, text="Page 1 / 1", font=(self.ui_font, 10, "bold"), bg="#2E353D", fg="#BDC3C7")
        self.page_lbl.pack(side="left")

        tk.Button(
            st_hdr, text="Next ▶", command=lambda: self._turn_sticker_page(1),
            font=(self.ui_font, 9, "bold"), bg="#566573", fg="white", padx=8, pady=2, bd=0, takefocus=0, cursor="hand2"
        ).pack(side="right", padx=2)
        tk.Button(
            st_hdr, text="◀ Prev", command=lambda: self._turn_sticker_page(-1),
            font=(self.ui_font, 9, "bold"), bg="#566573", fg="white", padx=8, pady=2, bd=0, takefocus=0, cursor="hand2"
        ).pack(side="right", padx=2)

        tk.Button(
            st_hdr, text="↻", command=self.refresh_stickers,
            font=(self.ui_font, 9, "bold"), bg="#16A085", fg="white", padx=6, pady=2, bd=0, takefocus=0, cursor="hand2"
        ).pack(side="right", padx=2)

        self.tray_frame = tk.Frame(right, bg="#252A30", padx=4, pady=4)
        self.tray_frame.pack(fill="both", expand=True, pady=(4, 0))
        self._populate_sticker_tray()

        # 2. Left Column: Stage + Sticker Bar + Compact Words/Paper Controls
        stage_wrap = tk.Frame(body, bg="#252A30")
        stage_wrap.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.side_banner = tk.Label(
            stage_wrap,
            text=spec["front_label"],
            font=(self.ui_font, 12, "bold"),
            bg="#2E353D",
            fg="#F4F6F7",
            pady=3,
        )
        self.side_banner.pack(fill="x", pady=(0, 4))

        self.stage_canvas = tk.Canvas(stage_wrap, bg="#252A30", highlightthickness=0, cursor="hand2")
        self.stage_canvas.pack(fill="both", expand=True)
        self.stage_canvas.bind("<Configure>", lambda e: self.render_canvas())
        self.stage_canvas.bind("<Button-1>", self.on_stage_left_click)
        self.stage_canvas.bind("<Motion>", self.on_stage_motion)
        self.stage_canvas.bind("<Button-3>", self.on_stage_right_click)
        if platform.system() == "Darwin":
            self.stage_canvas.bind("<Button-2>", self.on_stage_right_click)

        # Row A below canvas: Selected Sticker Action Strip
        act_bar = tk.Frame(stage_wrap, bg="#1E2328", pady=4)
        act_bar.pack(fill="x", pady=(4, 0))

        self.status_lbl = tk.Label(
            act_bar,
            text="Pick a sticker on the right!",
            font=(self.ui_font, 9, "bold"),
            bg="#1E2328",
            fg="#BDC3C7",
            anchor="w",
        )
        self.status_lbl.pack(side="left", padx=6, fill="x", expand=True)

        pbtn = {"font": (self.ui_font, 9, "bold"), "fg": "white", "padx": 5, "pady": 2, "bd": 0, "takefocus": 0, "cursor": "hand2"}
        self.sticker_btns = []
        for lbl, cmd, col in (
            ("➕ Big",   lambda: self.modify_sticker(scale_d=0.18), "#2980B9"),
            ("➖ Small", lambda: self.modify_sticker(scale_d=-0.18), "#2980B9"),
            ("◐ Color", lambda: self.modify_sticker(cycle_col=True), "#D35400"),
            ("⇄ Flip",  lambda: self.modify_sticker(flip=True), "#16A085"),
            ("✖ Del",   self.delete_selected_sticker, "#C0392B"),
        ):
            b = tk.Button(act_bar, text=lbl, command=cmd, bg=col, state="disabled", **pbtn)
            b.pack(side="right", padx=1)
            self.sticker_btns.append(b)

        self.undo_btn = tk.Button(
            act_bar,
            text="↶ Undo",
            command=self.undo,
            bg="#566573",
            disabledforeground="#BDC3C7",
            state="disabled",
            **pbtn,
        )
        self.undo_btn.pack(side="right", padx=(2, 4))

        # Row B below canvas: Words (or Title + Body for Award) + Text Color Swatches
        words_bar = tk.Frame(stage_wrap, bg="#2E353D", padx=8, pady=4)
        words_bar.pack(fill="x", pady=(4, 0))

        self.text_var = tk.StringVar(value=self.project[self.side]["text"])
        self.subtext_var = tk.StringVar(value=self.project[self.side].get("subtext", ""))

        if fmt_key == "AWARD":
            tk.Label(words_bar, text="Title:", font=(self.ui_font, 10, "bold"), bg="#2E353D", fg="#F4F6F7").pack(side="left", padx=(0, 4))
            self.text_entry = tk.Entry(
                words_bar,
                textvariable=self.text_var,
                font=(self.ui_font, 11, "bold"),
                bg="#FFFDF7",
                fg="#2C3E50",
                justify="center",
                width=14,
            )
            self.text_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

            tk.Label(words_bar, text="Body:", font=(self.ui_font, 10, "bold"), bg="#2E353D", fg="#F4F6F7").pack(side="left", padx=(0, 4))
            self.subtext_entry = tk.Entry(
                words_bar,
                textvariable=self.subtext_var,
                font=(self.ui_font, 11, "bold"),
                bg="#FFFDF7",
                fg="#2C3E50",
                justify="center",
                width=16,
            )
            self.subtext_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        else:
            tk.Label(words_bar, text="Words:", font=(self.ui_font, 10, "bold"), bg="#2E353D", fg="#F4F6F7").pack(side="left", padx=(0, 4))
            self.text_entry = tk.Entry(
                words_bar,
                textvariable=self.text_var,
                font=(self.ui_font, 12, "bold"),
                bg="#FFFDF7",
                fg="#2C3E50",
                justify="center",
                width=14,
            )
            self.text_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.text_var.trace_add("write", self._on_text_changed)
        self.subtext_var.trace_add("write", self._on_subtext_changed)

        for hex_c, cname in TEXT_COLORS:
            tk.Button(
                words_bar,
                text="A",
                command=lambda c=hex_c: self.set_text_color(c),
                font=(self.ui_font, 9, "bold"),
                bg="#FFFDF7",
                fg=hex_c,
                width=2,
                bd=1,
                takefocus=0,
                cursor="hand2",
            ).pack(side="left", padx=1)

        # Row C below canvas: Paper Swatches + Border Button
        paper_bar = tk.Frame(stage_wrap, bg="#2E353D", padx=8, pady=4)
        paper_bar.pack(fill="x", pady=(3, 0))

        tk.Label(paper_bar, text="Paper:", font=(self.ui_font, 10, "bold"), bg="#2E353D", fg="#F4F6F7").pack(side="left", padx=(0, 4))
        for pname, phex in PAPER_COLORS:
            tk.Button(
                paper_bar,
                text="",
                command=lambda c=phex: self.set_paper_color(c),
                bg=phex,
                activebackground=phex,
                width=3,
                height=1,
                bd=2,
                relief="raised",
                takefocus=0,
                cursor="hand2",
            ).pack(side="left", padx=2)

        self.border_btn = tk.Button(
            paper_bar,
            text=f"Border: {self._border_label(self.project[self.side]['border'])}",
            command=self.cycle_border,
            font=(self.ui_font, 10, "bold"),
            bg="#5D738A",
            fg="white",
            padx=10,
            pady=2,
            bd=0,
            takefocus=0,
            cursor="hand2",
        )
        self.border_btn.pack(side="right")

        self.render_canvas()

    # --- Sticker Tray & Image Helpers ---
    def _border_label(self, b_id):
        for bid, blbl in BORDER_STYLES:
            if bid == b_id:
                return blbl
        return "No Border"

    def select_sticker_category(self, cat_id, cat_label):
        if cat_id == self.active_cat:
            return
        play_sound("click")
        self.active_cat = cat_id
        self.sticker_page = 0
        for cid, btn in self.cat_btns.items():
            btn.config(bg="#16A085" if cid == cat_id else "#465362")
        self._populate_sticker_tray()
        speak_text(cat_label)

    def _turn_sticker_page(self, delta):
        items = self.sticker_catalog.get(self.active_cat, [])
        total_pages = max(1, (len(items) + 11) // 12)
        if total_pages <= 1:
            return
        play_sound("click")
        self.sticker_page = (self.sticker_page + delta) % total_pages
        self._populate_sticker_tray()

    def _populate_sticker_tray(self):
        for w in self.tray_frame.winfo_children():
            w.destroy()
        for r in range(4):
            self.tray_frame.grid_rowconfigure(r, weight=1, uniform="trow")
        for c in range(3):
            self.tray_frame.grid_columnconfigure(c, weight=1, uniform="tcol")

        items = self.sticker_catalog.get(self.active_cat, [])
        total_pages = max(1, (len(items) + 11) // 12)
        self.sticker_page = max(0, min(total_pages - 1, self.sticker_page))
        if hasattr(self, "page_lbl"):
            self.page_lbl.config(text=f"Page {self.sticker_page + 1} / {total_pages}")

        start = self.sticker_page * 12
        chunk = items[start:start + 12]
        self._tray_refs = []
        for idx, (pid, label) in enumerate(chunk):
            r, c = divmod(idx, 3)
            photo = self._get_sticker_tk(pid, scale=0.52)
            self._tray_refs.append(photo)
            b = tk.Button(
                self.tray_frame,
                text=label,
                image=photo,
                compound="top",
                font=(self.ui_font, 8, "bold"),
                bg="#34495E",
                fg="white",
                activebackground="#16A085",
                bd=0,
                takefocus=0,
                cursor="hand2",
                command=lambda p=pid, lbl=label: self.add_sticker(p, lbl),
            )
            b.grid(row=r, column=c, sticky="nsew", padx=3, pady=3)

    def _get_base_sticker_pil(self, pid):
        if pid.startswith("paint::"):
            fpath = pid.split("::", 1)[1]
            if os.path.isfile(fpath):
                try:
                    return self._prepare_kidpaint_sticker(fpath, target_max=180)
                except Exception:
                    pass
            return draw_builtin_shape("shape_star", 96)
        if pid.startswith("shape_"):
            return draw_builtin_shape(pid, 96)
        p = os.path.join(PROPS_DIR, f"{pid}.png")
        if os.path.exists(p):
            return Image.open(p).convert("RGBA")
        return draw_builtin_shape("shape_star", 96)

    def _get_sticker_tk(self, pid, scale=1.0, flip=False, color_idx=0):
        scale = round(max(0.4, min(4.5, scale)), 2)
        color_idx = int(color_idx) % 5
        key = (pid, scale, bool(flip), color_idx)
        if key in self.img_cache:
            return self.img_cache[key]
        img = self._get_base_sticker_pil(pid)
        img = recolor_sticker_image(img, pid, color_idx)
        if flip:
            img = ImageOps.mirror(img)
        nw = max(20, int(img.width * scale))
        nh = max(20, int(img.height * scale))
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        self.img_cache[key] = photo
        return photo

    # --- Side Flipping & Pseudo-3D Geometry ---
    def toggle_card_side(self):
        fmt_key = self.project["format"]
        spec = FORMATS[fmt_key]
        if not spec["two_sided"]:
            return
        play_sound("pop")
        self.selected_idx = None
        self.moving_sticker = False
        self.side = "back" if self.side == "front" else "front"
        self.flip_side_btn.config(text=spec["flip_to_front"] if self.side == "back" else spec["flip_to_back"])
        self.side_banner.config(text=spec["back_label"] if self.side == "back" else spec["front_label"])
        self.text_var.set(self.project[self.side]["text"])
        self.border_btn.config(text=f"Border: {self._border_label(self.project[self.side]['border'])}")
        self.render_canvas()
        speak_text(spec["back_label"] if self.side == "back" else spec["front_label"])

    def _compute_stage_rect(self):
        """Returns (x0, y0, x1, y1, scale) for the active paper face inside stage_canvas."""
        cw = max(200, self.stage_canvas.winfo_width())
        ch = max(200, self.stage_canvas.winfo_height())
        spec = FORMATS[self.project["format"]]
        lw, lh = spec["w"], spec["h"]
        margin = 44
        sc = min((cw - margin * 2) / float(lw), (ch - margin * 2) / float(lh))
        pw, ph = lw * sc, lh * sc
        x0 = (cw - pw) / 2.0
        y0 = (ch - ph) / 2.0 + 6
        return x0, y0, x0 + pw, y0 + ph, sc

    def render_canvas(self):
        if not hasattr(self, "stage_canvas"):
            return
        cv = self.stage_canvas
        cv.delete("all")
        x0, y0, x1, y1, sc = self._compute_stage_rect()
        fmt_key = self.project["format"]
        page = self.project[self.side]
        self._protruding_poly = None

        # --- Pseudo-3D Representation of Folded Card (Hinged at Left Spine) ---
        if fmt_key == "CARD":
            if self.side == "front":
                # Hinged at left spine (x0, y0)-(x0, y1); back leaf rises above & right
                poly = [
                    x0, y0,
                    x1 + 26, y0 - 18,
                    x1 + 26, y1 - 18,
                    x1, y1,
                    x0, y1,
                ]
                self._protruding_poly = (x0, y0 - 22, x1 + 30, y1 - 14)
                cv.create_polygon(poly, fill="#DCE1E5", outline="#1B2631", width=2)
            else:
                # Hinged at left spine (x0, y0)-(x0, y1); front cover swings open to the left
                poly = [
                    x0 - 28, y0 - 14,
                    x0, y0,
                    x0, y1,
                    x0 - 28, y1 + 14,
                ]
                self._protruding_poly = (x0 - 32, y0 - 16, x0, y1 + 16)
                cv.create_polygon(poly, fill="#DCE1E5", outline="#1B2631", width=2)
                cv.create_line(x0 - 14, y0 - 7, x0 - 14, y1 + 7, fill="#AEB6BF", width=2)
        elif fmt_key == "POSTCARD":
            off = 14 if self.side == "front" else -14
            cv.create_rectangle(x0 + off, y0 - 12, x1 + off, y1 - 12, fill="#DCE1E5", outline="#1B2631", width=2)
            self._protruding_poly = (x0 + off - 4, y0 - 14, x1 + off + 4, y1 - 10)
        else:
            # Drop shadow for single-sheet Sign / Award
            cv.create_rectangle(x0 + 7, y0 + 7, x1 + 7, y1 + 7, fill="#171A1E", outline="")

        # Main Active Paper Sheet
        paper_bg = "#FFFFFF" if self.coloring_var.get() else page["bg"]
        cv.create_rectangle(x0, y0, x1, y1, fill=paper_bg, outline="#1B2631", width=3)

        # Border Decoration
        self._draw_tk_border(cv, x0, y0, x1, y1, page["border"], self.coloring_var.get())

        # Postcard Back Stamp & Address Lines
        if fmt_key == "POSTCARD" and self.side == "back":
            mid_x = (x0 + x1) / 2.0
            cv.create_line(mid_x, y0 + 24 * sc, mid_x, y1 - 24 * sc, fill="#95A5A6", width=2)
            st_sz = 54 * sc
            cv.create_rectangle(x1 - 26 * sc - st_sz, y0 + 26 * sc, x1 - 26 * sc, y0 + 26 * sc + st_sz, fill="#FADBD8" if not self.coloring_var.get() else "#FFFFFF", outline="#2C3E50", width=2)
            cv.create_text(x1 - 26 * sc - st_sz / 2, y0 + 26 * sc + st_sz / 2, text="STAMP", font=(self.ui_font, max(7, int(9 * sc)), "bold"), fill="#C0392B")
            for k in range(3):
                ly = y0 + (155 + k * 52) * sc
                cv.create_line(mid_x + 20 * sc, ly, x1 - 26 * sc, ly, fill="#7F8C8D", width=2)

        # Award Rosette Ribbon
        if fmt_key == "AWARD":
            rx, ry = (x0 + x1) / 2.0, y1 - 76 * sc
            r_rad = 34 * sc
            cv.create_polygon(rx - 16 * sc, ry + 14 * sc, rx - 26 * sc, y1 - 16 * sc, rx - 6 * sc, y1 - 26 * sc, fill="#C0392B" if not self.coloring_var.get() else "#FFFFFF", outline="#2C3E50", width=2)
            cv.create_polygon(rx + 16 * sc, ry + 14 * sc, rx + 6 * sc, y1 - 26 * sc, rx + 26 * sc, y1 - 16 * sc, fill="#C0392B" if not self.coloring_var.get() else "#FFFFFF", outline="#2C3E50", width=2)
            cv.create_oval(rx - r_rad, ry - r_rad, rx + r_rad, ry + r_rad, fill="#F1C40F" if not self.coloring_var.get() else "#FFFFFF", outline="#2C3E50", width=2)
            cv.create_text(rx, ry, text="★", font=(self.ui_font, max(12, int(22 * sc)), "bold"), fill="#2C3E50")

        # Placed Stickers
        for idx, st in enumerate(page["stickers"]):
            photo = self._get_sticker_tk(st["id"], st.get("scale", 1.0) * sc, st.get("flip", False), st.get("color_idx", 0))
            sx = x0 + st["x"] * sc
            sy = y0 + st["y"] * sc
            if idx == self.selected_idx:
                hw = photo.width() // 2 + 4
                hh = photo.height() // 2 + 4
                if self.moving_sticker:
                    # Grabbed state: warm translucent highlight fill behind sticker + bright gold dashed border
                    cv.create_rectangle(
                        sx - hw, sy - hh, sx + hw, sy + hh,
                        fill="#F1C40F",
                        stipple="gray25",
                        outline="#F39C12",
                        width=3,
                        dash=(5, 3),
                    )
                    cv.create_image(sx, sy, image=photo, anchor="center")
                else:
                    # Selected (resting) state: dashed outline only
                    cv.create_image(sx, sy, image=photo, anchor="center")
                    cv.create_rectangle(
                        sx - hw, sy - hh, sx + hw, sy + hh,
                        outline="#F39C12",
                        width=3,
                        dash=(5, 3),
                    )
            else:
                cv.create_image(sx, sy, image=photo, anchor="center")

        # Page Title / Message Text
        txt = page.get("text", "").strip()
        subtxt = page.get("subtext", "").strip() if fmt_key == "AWARD" else ""
        tcol = "#2C3E50" if self.coloring_var.get() else page.get("text_color", "#2C3E50")

        if txt:
            if fmt_key == "POSTCARD" and self.side == "back":
                tx = x0 + (x1 - x0) * 0.27
                ty = (y0 + y1) * 0.50
                wrap_w = (x1 - x0) * 0.42
            else:
                tx = (x0 + x1) / 2.0
                ty = y0 + 54 * sc if self.side == "front" else (y0 + y1) * 0.35
                wrap_w = (x1 - x0) - 48 * sc
            cv.create_text(
                tx, ty,
                text=txt,
                font=(self.ui_font, max(11, int(22 * sc)), "bold"),
                fill=tcol,
                width=max(80, wrap_w),
                justify="center",
            )

        if subtxt:
            cv.create_text(
                (x0 + x1) / 2.0,
                y0 + 114 * sc,
                text=subtxt,
                font=(self.ui_font, max(10, int(16 * sc)), "bold"),
                fill=tcol,
                width=max(80, (x1 - x0) - 64 * sc),
                justify="center",
            )

        self._update_sticker_action_bar()

    def _draw_tk_border(self, cv, x0, y0, x1, y1, b_id, bw_mode):
        if b_id == "NONE":
            return
        pad = 12
        if b_id == "DOUBLE":
            col = "#2C3E50" if bw_mode else "#2980B9"
            cv.create_rectangle(x0 + pad, y0 + pad, x1 - pad, y1 - pad, outline=col, width=4)
            cv.create_rectangle(x0 + pad + 6, y0 + pad + 6, x1 - pad - 6, y1 - pad - 6, outline=col, width=2)
            return

        glyph = "★" if b_id == "STARS" else ("♥" if b_id == "HEARTS" else ("●" if b_id == "DOTS" else "▰"))
        palette = ["#2C3E50"] if bw_mode else ["#E74C3C", "#F39C12", "#27AE60", "#2980B9", "#8E44AD"]
        step = 28
        i = 0
        x = x0 + 16
        while x <= x1 - 16:
            cv.create_text(x, y0 + 14, text=glyph, font=(self.ui_font, 11, "bold"), fill=palette[i % len(palette)])
            cv.create_text(x, y1 - 14, text=glyph, font=(self.ui_font, 11, "bold"), fill=palette[(i + 2) % len(palette)])
            x += step
            i += 1
        y = y0 + 36
        while y <= y1 - 36:
            cv.create_text(x0 + 14, y, text=glyph, font=(self.ui_font, 11, "bold"), fill=palette[i % len(palette)])
            cv.create_text(x1 - 14, y, text=glyph, font=(self.ui_font, 11, "bold"), fill=palette[(i + 1) % len(palette)])
            y += step
            i += 1

    # --- Sticker Placement, Left-Click Grab / Right-Click Select & Undo ---
    def _push_undo(self):
        snap = json.loads(json.dumps(self.project))
        self.undo_stack.append(snap)
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)
        self._update_undo_btn()

    def _update_undo_btn(self):
        if hasattr(self, "undo_btn"):
            has_u = bool(self.undo_stack)
            self.undo_btn.config(state="normal" if has_u else "disabled", bg="#8E44AD" if has_u else "#566573")

    def undo(self):
        if not self.project or not self.undo_stack:
            return
        self.project = self.undo_stack.pop()
        self.selected_idx = None
        self.moving_sticker = False
        self._update_undo_btn()
        self.text_var.set(self.project[self.side]["text"])
        if hasattr(self, "subtext_var"):
            self.subtext_var.set(self.project[self.side].get("subtext", ""))
        self.border_btn.config(text=f"Border: {self._border_label(self.project[self.side]['border'])}")
        self.render_canvas()
        self._autosave()
        play_sound("uhoh")
        self.status_lbl.config(text="Uh-oh! Undid last change.")

    def add_sticker(self, pid, label):
        # If another sticker is still floating unplaced, discard it before picking up the new one
        if self.moving_sticker and self.undo_stack:
            self.project = self.undo_stack.pop()
            self.selected_idx = None
            self.moving_sticker = False
            self.adding_new_sticker = False

        self._push_undo()
        play_sound("pop")
        stickers = self.project[self.side]["stickers"]
        start_col = random.randint(0, 4) if is_person_prop(pid) else 0

        x0, y0, x1, y1, sc = self._compute_stage_rect()
        cw = max(200, self.stage_canvas.winfo_width())
        py = self.stage_canvas.winfo_pointery() - self.stage_canvas.winfo_rooty()
        # Spawn flush against the right edge of stage_canvas (right next to the sticker bar)
        lx = (cw - 32 - x0) / sc
        ly = (py - y0) / sc

        stickers.append({
            "id": pid,
            "x": lx,
            "y": ly,
            "scale": 1.0,
            "flip": False,
            "color_idx": start_col,
        })
        self.selected_idx = len(stickers) - 1
        self.moving_sticker = True
        self.adding_new_sticker = True
        self.render_canvas()
        speak_text(label)

    def _hit_test_sticker(self, cx, cy):
        x0, y0, x1, y1, sc = self._compute_stage_rect()
        stickers = self.project[self.side]["stickers"]
        for idx in range(len(stickers) - 1, -1, -1):
            st = stickers[idx]
            photo = self._get_sticker_tk(st["id"], st.get("scale", 1.0) * sc, st.get("flip", False), st.get("color_idx", 0))
            sx = x0 + st["x"] * sc
            sy = y0 + st["y"] * sc
            if abs(cx - sx) <= photo.width() / 2.0 and abs(cy - sy) <= photo.height() / 2.0:
                return idx
        return None

    def on_stage_left_click(self, event):
        x0, y0, x1, y1, sc = self._compute_stage_rect()
        stickers = self.project[self.side]["stickers"]

        if self.moving_sticker and self.selected_idx is not None and 0 <= self.selected_idx < len(stickers):
            lx = max(24, min(FORMATS[self.project["format"]]["w"] - 24, (event.x - x0) / sc))
            ly = max(24, min(FORMATS[self.project["format"]]["h"] - 24, (event.y - y0) / sc))
            stickers[self.selected_idx]["x"] = lx
            stickers[self.selected_idx]["y"] = ly
            self.moving_sticker = False
            self.adding_new_sticker = False
            play_sound("click")
            self.render_canvas()
            self._autosave()
            return

        if FORMATS[self.project["format"]]["two_sided"] and not (x0 <= event.x <= x1 and y0 <= event.y <= y1):
            if self._protruding_poly:
                px0, py0, px1, py1 = self._protruding_poly
                if px0 <= event.x <= px1 and py0 <= event.y <= py1:
                    self.toggle_card_side()
                    return

        hit = self._hit_test_sticker(event.x, event.y)
        if hit is not None:
            self._push_undo()
            self.selected_idx = hit
            self.moving_sticker = True
            self.adding_new_sticker = False
            self.render_canvas()
        elif self.selected_idx is not None:
            self.selected_idx = None
            self.moving_sticker = False
            self.adding_new_sticker = False
            self.render_canvas()

    def _cancel_active_placement(self):
        if self.undo_stack:
            self.project = self.undo_stack.pop()
            self._update_undo_btn()
        self.selected_idx = None
        self.moving_sticker = False
        self.adding_new_sticker = False
        play_sound("uhoh")
        self.render_canvas()
        self.status_lbl.config(text="Cancelled sticker placement.")

    def on_stage_right_click(self, event):
        if self.moving_sticker:
            self._cancel_active_placement()
            return
        hit = self._hit_test_sticker(event.x, event.y)
        if hit is not None:
            self.selected_idx = hit
            self.moving_sticker = False
            self.adding_new_sticker = False
            play_sound("click")
            self.render_canvas()
        elif self.selected_idx is not None:
            self.selected_idx = None
            self.render_canvas()

    def _handle_escape(self, event=None):
        if self.project and self.moving_sticker:
            self._cancel_active_placement()
        return "break"

    def on_stage_motion(self, event):
        if not self.moving_sticker or self.selected_idx is None:
            return
        x0, y0, x1, y1, sc = self._compute_stage_rect()
        stickers = self.project[self.side]["stickers"]
        if 0 <= self.selected_idx < len(stickers):
            lx = max(24, min(FORMATS[self.project["format"]]["w"] - 24, (event.x - x0) / sc))
            ly = max(24, min(FORMATS[self.project["format"]]["h"] - 24, (event.y - y0) / sc))
            stickers[self.selected_idx]["x"] = lx
            stickers[self.selected_idx]["y"] = ly
            self.render_canvas()

    def _update_sticker_action_bar(self):
        stickers = self.project[self.side]["stickers"]
        has_sel = self.selected_idx is not None and 0 <= self.selected_idx < len(stickers)
        for b in self.sticker_btns:
            b.config(state="normal" if has_sel else "disabled")
        if has_sel:
            if self.moving_sticker:
                self.status_lbl.config(text="Moving sticker — left-click to place!")
            else:
                self.status_lbl.config(text="Selected — left-click to move, or use buttons ->")
        else:
            hint = "Click protruding card edge or 'Open Inside' to flip!" if FORMATS[self.project["format"]]["two_sided"] else "Click a sticker to add (right-click to select without moving)"
            self.status_lbl.config(text=hint)

    def modify_sticker(self, scale_d=0.0, cycle_col=False, flip=False):
        stickers = self.project[self.side]["stickers"]
        if self.selected_idx is None or not (0 <= self.selected_idx < len(stickers)):
            return
        self._push_undo()
        self.moving_sticker = False
        st = stickers[self.selected_idx]
        if scale_d:
            st["scale"] = round(max(0.4, min(4.5, st.get("scale", 1.0) + scale_d)), 2)
        if cycle_col:
            st["color_idx"] = (int(st.get("color_idx", 0)) + 1) % 5
        if flip:
            st["flip"] = not st.get("flip", False)
        play_sound("click")
        self.render_canvas()
        self._autosave()

    def delete_selected_sticker(self):
        stickers = self.project[self.side]["stickers"]
        if self.selected_idx is None or not (0 <= self.selected_idx < len(stickers)):
            return
        self._push_undo()
        stickers.pop(self.selected_idx)
        self.selected_idx = None
        self.moving_sticker = False
        play_sound("uhoh")
        self.render_canvas()
        self._autosave()

    # --- Text, Paper & Border Mutators ---
    def _on_text_changed(self, *args):
        if self.project is None:
            return
        self.project[self.side]["text"] = self.text_var.get()
        self.render_canvas()
        self._autosave()

    def _on_subtext_changed(self, *args):
        if self.project is None:
            return
        self.project[self.side]["subtext"] = self.subtext_var.get()
        self.render_canvas()
        self._autosave()

    def set_text_color(self, hex_c):
        self._push_undo()
        self.project[self.side]["text_color"] = hex_c
        play_sound("click")
        self.render_canvas()
        self._autosave()

    def set_paper_color(self, hex_c):
        self._push_undo()
        self.project[self.side]["bg"] = hex_c
        play_sound("click")
        self.render_canvas()
        self._autosave()

    def cycle_border(self):
        self._push_undo()
        cur = self.project[self.side]["border"]
        ids = [b[0] for b in BORDER_STYLES]
        nxt = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else "STARS"
        self.project[self.side]["border"] = nxt
        self.border_btn.config(text=f"Border: {self._border_label(nxt)}")
        play_sound("click")
        self.render_canvas()
        self._autosave()

    def _get_print_sticker_pil(self, pid, target_scale):
        """Renders a high-res sticker via build_story_assets or build_expansion_pack when available."""
        if target_scale > 1.0 and pid in _PROP_RENDERERS and not pid.startswith(("paint::", "shape_")):
            render_fn, base_sz = _PROP_RENDERERS[pid]
            try:
                return render_fn(pid, scale=target_scale), base_sz, base_sz
            except Exception:
                pass
        img = self._get_base_sticker_pil(pid)
        return img, img.width, img.height

    # --- High-Res PIL Rendering & Print-Ready PDF Export ---
    def _render_side_pil(self, side_key, coloring_mode=False, out_size=None):
        fmt_key = self.project["format"]
        spec = FORMATS[fmt_key]
        lw, lh = spec["w"], spec["h"]
        page = self.project[side_key]

        if out_size is not None:
            tw, th = int(out_size[0]), int(out_size[1])
            sx, sy = tw / float(lw), th / float(lh)
            use_hires = True
        else:
            tw, th = lw, lh
            sx, sy = 1.0, 1.0
            use_hires = False
        sc_avg = (sx + sy) / 2.0

        def px(x):
            return x * sx

        def py(y):
            return y * sy

        def pw(w):
            return max(1, round(w * sc_avg))

        bg_col = "#FFFFFF" if coloring_mode else page["bg"]
        img = Image.new("RGBA", (tw, th), bg_col)
        d = ImageDraw.Draw(img)

        d.rectangle([0, 0, tw - 1, th - 1], outline="#2C3E50", width=pw(4))

        b_id = page.get("border", "NONE")
        if b_id == "DOUBLE":
            col = "#2C3E50" if coloring_mode else "#2980B9"
            d.rectangle([px(14), py(14), tw - 1 - px(14), th - 1 - py(14)], outline=col, width=pw(5))
            d.rectangle([px(24), py(24), tw - 1 - px(24), th - 1 - py(24)], outline=col, width=pw(2))
        elif b_id != "NONE":
            palette = ["#2C3E50"] if coloring_mode else ["#E74C3C", "#F39C12", "#27AE60", "#2980B9", "#8E44AD"]
            idx = 0
            for x in range(22, lw - 20, 34):
                for y in (18, lh - 18):
                    c = palette[idx % len(palette)]
                    if b_id == "HEARTS":
                        d.ellipse([px(x - 7), py(y - 6), px(x), py(y + 1)], fill=c)
                        d.ellipse([px(x), py(y - 6), px(x + 7), py(y + 1)], fill=c)
                        d.polygon([(px(x - 7), py(y - 1)), (px(x + 7), py(y - 1)), (px(x), py(y + 8))], fill=c)
                    elif b_id == "STRIPES":
                        d.rectangle([px(x - 8), py(y - 5), px(x + 8), py(y + 5)], fill=c)
                    else:
                        d.ellipse([px(x - 6), py(y - 6), px(x + 6), py(y + 6)], fill=c)
                    idx += 1
            for y in range(48, lh - 40, 34):
                for x in (18, lw - 18):
                    c = palette[idx % len(palette)]
                    d.ellipse([px(x - 6), py(y - 6), px(x + 6), py(y + 6)], fill=c)
                    idx += 1

        if fmt_key == "POSTCARD" and side_key == "back":
            mid_x = lw // 2
            d.line([(px(mid_x), py(28)), (px(mid_x), py(lh - 28))], fill="#95A5A6", width=pw(3))
            d.rectangle(
                [px(lw - 90), py(30), px(lw - 30), py(90)],
                fill="#FFFFFF" if coloring_mode else "#FADBD8",
                outline="#2C3E50",
                width=pw(2),
            )
            for k in range(3):
                ly = 165 + k * 56
                d.line([(px(mid_x + 24), py(ly)), (px(lw - 30), py(ly))], fill="#7F8C8D", width=pw(3))

        if fmt_key == "AWARD":
            rx, ry = lw // 2, lh - 78
            d.polygon(
                [(px(rx - 18), py(ry + 14)), (px(rx - 28), py(lh - 16)), (px(rx - 6), py(lh - 26))],
                fill="#FFFFFF" if coloring_mode else "#C0392B",
                outline="#2C3E50",
                width=pw(1),
            )
            d.polygon(
                [(px(rx + 18), py(ry + 14)), (px(rx + 6), py(lh - 26)), (px(rx + 28), py(lh - 16))],
                fill="#FFFFFF" if coloring_mode else "#C0392B",
                outline="#2C3E50",
                width=pw(1),
            )
            d.ellipse(
                [px(rx - 36), py(ry - 36), px(rx + 36), py(ry + 36)],
                fill="#FFFFFF" if coloring_mode else "#F1C40F",
                outline="#2C3E50",
                width=pw(3),
            )

        for st in page.get("stickers", []):
            sc = float(st.get("scale", 1.0))
            base_sample = self._get_base_sticker_pil(st["id"])
            if use_hires:
                render_scale = sc * max(sx, sy)
                pimg, base_w, base_h = self._get_print_sticker_pil(st["id"], render_scale)
            else:
                pimg = base_sample
                base_w, base_h = pimg.width, pimg.height
            pimg = recolor_sticker_image(
                pimg,
                st["id"],
                st.get("color_idx", 0),
                sample_img=base_sample,
            )
            if st.get("flip"):
                pimg = ImageOps.mirror(pimg)
            nw = max(20, round(base_w * sc * sx))
            nh = max(20, round(base_h * sc * sy))
            if pimg.size != (nw, nh):
                pimg = pimg.resize((nw, nh), Image.Resampling.LANCZOS)
            img.alpha_composite(pimg, (int(round(px(st["x"])) - nw // 2), int(round(py(st["y"])) - nh // 2)))

        txt = page.get("text", "").strip()
        subtxt = page.get("subtext", "").strip() if fmt_key == "AWARD" else ""
        tcol = "#2C3E50" if coloring_mode else page.get("text_color", "#2C3E50")

        if txt:
            fnt = load_pil_font(max(12, round(28 * sy)), bold=True)
            tx = int(lw * 0.27) if (fmt_key == "POSTCARD" and side_key == "back") else lw // 2
            ty = (lh // 2) if (fmt_key == "POSTCARD" and side_key == "back") else (54 if side_key == "front" else int(lh * 0.35))
            d.text((round(px(tx)), round(py(ty))), txt, font=fnt, fill=tcol, anchor="mm")

        if subtxt:
            sub_fnt = load_pil_font(max(10, round(20 * sy)), bold=True)
            d.text((round(px(lw // 2)), round(py(114))), subtxt, font=sub_fnt, fill=tcol, anchor="mm")

        rgb = img.convert("RGB")
        if coloring_mode:
            gray = rgb.convert("L")
            rgb = gray.point(lambda p: 0 if p < 135 else 255).convert("RGB")
        return rgb

    def _build_print_pages(self, coloring=False):
        """Builds the final 150 DPI PIL page image(s) for printing."""
        fmt_key = self.project["format"]
        pages = []

        if fmt_key == "CARD":
            # US Letter portrait at 150 DPI (8.5" x 11" = 1275 x 1650 px)
            # Top-Left (0, 0): Inside Message rotated 180 deg (lands on inside right when folded!)
            # Bottom-Right (qw, qh): Front Cover upright
            sheet_w, sheet_h = 1275, 1650
            qw, qh = sheet_w // 2, sheet_h // 2
            sheet = Image.new("RGB", (sheet_w, sheet_h), "#FFFFFF")

            front_q = self._render_side_pil("front", coloring_mode=coloring, out_size=(qw, qh))
            inside_q = self._render_side_pil("back", coloring_mode=coloring, out_size=(qw, qh)).rotate(180)

            sheet.paste(inside_q, (0, 0))
            sheet.paste(front_q, (qw, qh))

            sd = ImageDraw.Draw(sheet)
            for x in range(12, sheet_w - 12, 24):
                sd.line([(x, qh), (min(sheet_w - 12, x + 12), qh)], fill="#BDC3C7", width=2)
            for y in range(12, sheet_h - 12, 24):
                sd.line([(qw, y), (qw, min(sheet_h - 12, y + 12))], fill="#BDC3C7", width=2)

            pages.append(sheet)

        elif fmt_key == "POSTCARD":
            # US Letter portrait at 150 DPI (8.5" x 11" = 1275 x 1650 px)
            # Divided into 2 equal half-sheets (1275 x 825 px each) for single-sheet half-fold printing:
            # - Top Half (0, 0): Stamp & Note Back rotated 180 deg (flips upright when folded in half!)
            # - Bottom Half (0, hh): Picture Front upright
            sheet_w, sheet_h = 1275, 1650
            hh = sheet_h // 2
            sheet = Image.new("RGB", (sheet_w, sheet_h), "#FFFFFF")

            front_h = self._render_side_pil("front", coloring_mode=coloring, out_size=(sheet_w, hh))
            back_h = self._render_side_pil("back", coloring_mode=coloring, out_size=(sheet_w, hh)).rotate(180)

            sheet.paste(back_h, (0, 0))
            sheet.paste(front_h, (0, hh))

            # Light dashed horizontal fold line across the center crease
            sd = ImageDraw.Draw(sheet)
            for x in range(12, sheet_w - 12, 24):
                sd.line([(x, hh), (min(sheet_w - 12, x + 12), hh)], fill="#BDC3C7", width=2)

            pages.append(sheet)

        else:
            if fmt_key == "SIGN":
                pages.append(self._render_side_pil("front", coloring_mode=coloring, out_size=(1275, 1650)))
            else:  # AWARD (landscape)
                pages.append(self._render_side_pil("front", coloring_mode=coloring, out_size=(1650, 1275)))

        return pages

    def _send_to_printer(self, pdf_path):
        """Sends a generated PDF directly to the default system printer."""
        sysname = platform.system()
        try:
            if sysname == "Linux":
                if shutil.which("lp"):
                    res = subprocess.run(["lp", pdf_path], capture_output=True, text=True)
                    if res.returncode == 0:
                        return True, res.stdout.strip() or "Sent to printer!"
                    return False, res.stderr.strip() or "Printer error (lp)"
                if shutil.which("lpr"):
                    res = subprocess.run(["lpr", pdf_path], capture_output=True, text=True)
                    if res.returncode == 0:
                        return True, "Sent to printer!"
                    return False, res.stderr.strip() or "Printer error (lpr)"
                return False, "No printer command (lp/lpr) found."
            elif sysname == "Darwin":
                res = subprocess.run(["lp", pdf_path], capture_output=True, text=True)
                return (res.returncode == 0), (res.stdout.strip() or res.stderr.strip() or "Sent to printer!")
            elif sysname == "Windows":
                os.startfile(pdf_path, "print")
                return True, "Sent to Windows printer!"
        except Exception as e:
            return False, str(e)
        return False, "Unsupported OS for direct print."

    def open_print_preview(self):
        play_sound("pop")
        self._autosave()
        fmt_key = self.project["format"]

        win = tk.Toplevel(self.root)
        win.title("Print Preview")
        win.configure(bg="#252A30")
        win.attributes("-fullscreen", True)
        win.grab_set()

        # Header
        hdr = tk.Frame(win, bg="#1E2328", pady=8)
        hdr.pack(fill="x")
        tk.Label(
            hdr,
            text=f"Print Preview — {FORMATS[fmt_key]['title']}",
            font=(self.ui_font, 15, "bold"),
            bg="#1E2328",
            fg="#F1C40F",
        ).pack(side="left", padx=16)

        tk.Button(
            hdr,
            text="✕ Back",
            command=win.destroy,
            font=(self.ui_font, 12, "bold"),
            bg="#C0392B",
            fg="white",
            padx=14,
            pady=4,
            bd=0,
            takefocus=0,
            cursor="hand2",
        ).pack(side="right", padx=16)

        body = tk.Frame(win, bg="#252A30", padx=14, pady=10)
        body.pack(fill="both", expand=True)

        # Right: Parent Gate & Print Action Panel (packed first so width is locked)
        gate_panel = tk.Frame(body, bg="#2E353D", width=340, padx=14, pady=12)
        gate_panel.pack(side="right", fill="y", padx=(10, 0))
        gate_panel.pack_propagate(False)

        # Left: Sheet Preview Area
        prev_panel = tk.Frame(body, bg="#1E2328", padx=10, pady=10)
        prev_panel.pack(side="left", fill="both", expand=True)

        page_idx_var = tk.IntVar(value=0)
        pages_holder = {"pages": self._build_print_pages(coloring=self.coloring_var.get()), "tk_img": None}

        top_prev_bar = tk.Frame(prev_panel, bg="#1E2328")
        top_prev_bar.pack(fill="x", pady=(0, 6))

        sheet_info_lbl = tk.Label(
            top_prev_bar,
            text="",
            font=(self.ui_font, 11, "bold"),
            bg="#1E2328",
            fg="#F4F6F7",
        )
        sheet_info_lbl.pack(side="left")

        def switch_preview_page(delta):
            total = len(pages_holder["pages"])
            if total <= 1:
                return
            play_sound("click")
            page_idx_var.set((page_idx_var.get() + delta) % total)
            refresh_preview_image()

        flip_prev_btn = tk.Button(
            top_prev_bar,
            text="↻ Show Other Side",
            command=lambda: switch_preview_page(1),
            font=(self.ui_font, 10, "bold"),
            bg="#8E44AD",
            fg="white",
            padx=10,
            pady=3,
            bd=0,
            takefocus=0,
            cursor="hand2",
        )
        if len(pages_holder["pages"]) > 1:
            flip_prev_btn.pack(side="right")

        preview_canvas = tk.Canvas(prev_panel, bg="#171A1E", highlightthickness=0)
        preview_canvas.pack(fill="both", expand=True)

        def refresh_preview_image(event=None):
            preview_canvas.delete("all")
            pages = pages_holder["pages"]
            idx = page_idx_var.get() % len(pages)
            pg = pages[idx]
            cw = max(240, preview_canvas.winfo_width())
            ch = max(240, preview_canvas.winfo_height())
            sc = min((cw - 30) / float(pg.width), (ch - 30) / float(pg.height))
            nw = max(40, int(pg.width * sc))
            nh = max(40, int(pg.height * sc))
            disp = pg.resize((nw, nh), Image.Resampling.LANCZOS)
            tk_img = ImageTk.PhotoImage(disp)
            pages_holder["tk_img"] = tk_img
            preview_canvas.create_rectangle(
                (cw - nw) // 2 + 5, (ch - nh) // 2 + 5,
                (cw + nw) // 2 + 5, (ch + nh) // 2 + 5,
                fill="#0D0F12", outline=""
            )
            preview_canvas.create_image(cw // 2, ch // 2, image=tk_img, anchor="center")

            if fmt_key == "CARD":
                sheet_info_lbl.config(text="1 Sheet (Quarter-Fold: Inside Top-Left, Cover Bottom-Right)")
            elif fmt_key == "POSTCARD":
                sheet_info_lbl.config(text="1 Sheet (Half-Fold: Back Top, Picture Front Bottom)")
            else:
                sheet_info_lbl.config(text="1 Full Sheet (Ready to Print)")

        preview_canvas.bind("<Configure>", refresh_preview_image)

        def on_toggle_preview_coloring():
            play_sound("click")
            pages_holder["pages"] = self._build_print_pages(coloring=self.coloring_var.get())
            refresh_preview_image()

        # --- Parent Check Math Gate inside gate_panel ---
        tk.Label(
            gate_panel,
            text="Grown-Up Check",
            font=(self.ui_font, 15, "bold"),
            bg="#2E353D",
            fg="#F1C40F",
        ).pack(pady=(2, 4))

        tk.Label(
            gate_panel,
            text="Ask a grown-up to solve this\nto send to the printer:",
            font=(self.ui_font, 10),
            bg="#2E353D",
            fg="#DCE1E5",
            justify="center",
        ).pack(pady=(0, 8))

        a_num = random.randint(4, 12)
        b_num = random.randint(3, 12)
        answer_val = a_num + b_num
        ans_var = tk.StringVar()

        tk.Label(
            gate_panel,
            text=f"{a_num}  +  {b_num}  =  ?",
            font=(self.ui_font, 20, "bold"),
            bg="#1E2328",
            fg="#FFFFFF",
            pady=8,
        ).pack(fill="x", pady=(0, 8))

        ans_entry = tk.Entry(
            gate_panel,
            textvariable=ans_var,
            font=(self.ui_font, 18, "bold"),
            bg="#FFFDF7",
            fg="#2C3E50",
            justify="center",
        )
        ans_entry.pack(fill="x", pady=(0, 10), ipady=4)

        print_status_lbl = tk.Label(
            gate_panel,
            text="",
            font=(self.ui_font, 9, "bold"),
            bg="#2E353D",
            fg="#F39C12",
            wraplength=300,
        )

        def do_direct_print():
            if ans_var.get().strip() != str(answer_val):
                return
            play_sound("chime")
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            suffix = "_coloring" if self.coloring_var.get() else ""
            out_path = os.path.join(EXPORT_DIR, f"printjob_{fmt_key.lower()}_{stamp}{suffix}.pdf")
            pages = pages_holder["pages"]
            try:
                if len(pages) == 1:
                    pages[0].save(out_path, "PDF", resolution=150.0)
                else:
                    pages[0].save(out_path, "PDF", resolution=150.0, save_all=True, append_images=pages[1:])
            except Exception as e:
                play_sound("uhoh")
                print_status_lbl.config(text=f"Could not prepare print job: {e}", fg="#E74C3C")
                return

            ok, msg = self._send_to_printer(out_path)
            if ok:
                self.status_lbl.config(text=f"Printing! {msg}")
                speak_text("Printing your picture!")
                win.destroy()
            else:
                play_sound("uhoh")
                print_status_lbl.config(text=f"Printer message: {msg}", fg="#E74C3C")

        print_now_btn = tk.Button(
            gate_panel,
            text="🖨 Print Now",
            command=do_direct_print,
            font=(self.ui_font, 14, "bold"),
            bg="#566573",
            fg="white",
            disabledforeground="#BDC3C7",
            state="disabled",
            pady=8,
            bd=0,
            takefocus=0,
            cursor="hand2",
        )

        def on_gate_type(*args):
            if ans_var.get().strip() == str(answer_val):
                ans_entry.config(bg="#D5F5E3", fg="#1E8449")
                print_now_btn.config(state="normal", bg="#27AE60")
                print_status_lbl.config(text="Unlocked! Press Enter or Print Now.", fg="#2ECC71")
            else:
                ans_entry.config(bg="#FFFDF7", fg="#2C3E50")
                print_now_btn.config(state="disabled", bg="#566573")
                print_status_lbl.config(text="")

        ans_var.trace_add("write", on_gate_type)
        ans_entry.bind("<Return>", lambda e: do_direct_print())
        ans_entry.bind("<KP_Enter>", lambda e: do_direct_print())
        win.after(80, ans_entry.focus_set)

        tk.Checkbutton(
            gate_panel,
            text="Coloring Page (Black & White)",
            variable=self.coloring_var,
            command=on_toggle_preview_coloring,
            font=(self.ui_font, 10, "bold"),
            bg="#2E353D",
            fg="#F4F6F7",
            selectcolor="#1E2328",
            activebackground="#2E353D",
            activeforeground="white",
            takefocus=0,
            cursor="hand2",
        ).pack(pady=(0, 10))

        print_now_btn.pack(fill="x", pady=(0, 6))
        print_status_lbl.pack(fill="x")

        speak_text("Print preview! Ask a grown up to print.")

    # --- Autosave & Saved Projects Gallery ---
    def _autosave(self):
        if self.project is None:
            return
        if not getattr(self, "project_dir", None):
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.project_dir = os.path.join(PROJECTS_DIR, f"project_{stamp}")
        os.makedirs(self.project_dir, exist_ok=True)
        self.project["updated"] = datetime.now().isoformat(timespec="seconds")
        with open(os.path.join(self.project_dir, "project.json"), "w", encoding="utf-8") as f:
            json.dump(self.project, f, indent=2)
            self._save_session_state(self.project_dir)
        try:
            thumb = self._render_side_pil("front", coloring_mode=False)
            thumb.thumbnail((220, 160), Image.Resampling.LANCZOS)
            thumb.save(os.path.join(self.project_dir, "thumb.png"))
        except Exception:
            pass

    def _save_session_state(self, active_project_dir):
        try:
            with open(SESSION_FILE, "w", encoding="utf-8") as f:
                json.dump({"last_project_dir": active_project_dir}, f, indent=2)
        except Exception:
            pass

    def _restore_last_session(self):
        """Reopens the last active project if one was open when the app closed; otherwise shows Format Menu."""
        if os.path.isfile(SESSION_FILE):
            try:
                with open(SESSION_FILE, "r", encoding="utf-8") as f:
                    state = json.load(f)
                last_dir = state.get("last_project_dir")
                if last_dir and os.path.isdir(last_dir):
                    jpath = os.path.join(last_dir, "project.json")
                    if os.path.isfile(jpath):
                        with open(jpath, "r", encoding="utf-8") as pf:
                            data = json.load(pf)
                        if data.get("format") not in FORMATS:
                            data["format"] = "SIGN"
                        self.project_dir = last_dir
                        self.project = data
                        self.side = "front"
                        self.selected_idx = None
                        self.moving_sticker = False
                        self.undo_stack.clear()
                        self._build_editor_ui()
                        speak_text(FORMATS[data["format"]]["title"])
                        return
            except Exception:
                pass
        self.show_format_menu()

    def open_projects_gallery(self):
        play_sound("click")
        gal = tk.Toplevel(self.root)
        gal.title("My Projects")
        gal.configure(bg="#252A30")
        gal.attributes("-fullscreen", True)
        gal.grab_set()

        hdr = tk.Frame(gal, bg="#1E2328", pady=8)
        hdr.pack(fill="x")
        tk.Label(
            hdr,
            text="My Projects — Click a Picture to Open!",
            font=(self.ui_font, 15, "bold"),
            bg="#1E2328",
            fg="white",
        ).pack(side="left", padx=16)
        tk.Button(
            hdr,
            text="✕ Back",
            command=gal.destroy,
            font=(self.ui_font, 12, "bold"),
            bg="#566573",
            fg="white",
            padx=14,
            pady=4,
            bd=0,
            takefocus=0,
            cursor="hand2",
        ).pack(side="right", padx=16)

        body_wrap = tk.Frame(gal, bg="#252A30")
        body_wrap.pack(fill="both", expand=True)

        def load_proj(pdir, jpath):
            play_sound("click")
            try:
                with open(jpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("format") not in FORMATS:
                    data["format"] = "SIGN"
                self.project_dir = pdir
                self.project = data
                self.side = "front"
                self.selected_idx = None
                self.moving_sticker = False
                self.undo_stack.clear()
                gal.destroy()
                self._build_editor_ui()
                self._save_session_state(self.project_dir)
                speak_text(FORMATS[data["format"]]["title"])
            except Exception:
                play_sound("uhoh")
                gal.destroy()

        def confirm_delete_project(pdir):
            play_sound("click")
            dlg = tk.Toplevel(gal)
            dlg.title("Grown-Up Check")
            dlg.configure(bg="#2E353D")
            dlg.attributes("-fullscreen", True)
            dlg.grab_set()

            box = tk.Frame(dlg, bg="#1E2328", padx=28, pady=24, highlightbackground="#566573", highlightthickness=2)
            box.place(relx=0.5, rely=0.5, anchor="center")

            tk.Label(
                box,
                text="Grown-Up Check to Delete Project",
                font=(self.ui_font, 15, "bold"),
                bg="#1E2328",
                fg="#F1C40F",
            ).pack(pady=(0, 6))

            tk.Label(
                box,
                text="Type the answer on the keyboard and press Enter:",
                font=(self.ui_font, 10),
                bg="#1E2328",
                fg="#DCE1E5",
            ).pack(pady=(0, 10))

            a_num = random.randint(4, 12)
            b_num = random.randint(3, 12)
            answer_val = a_num + b_num
            ans_var = tk.StringVar()

            tk.Label(
                box,
                text=f"{a_num}  +  {b_num}  =  ?",
                font=(self.ui_font, 20, "bold"),
                bg="#252A30",
                fg="white",
                padx=24,
                pady=8,
            ).pack(fill="x", pady=(0, 8))

            ans_entry = tk.Entry(
                box,
                textvariable=ans_var,
                font=(self.ui_font, 18, "bold"),
                bg="#FFFDF7",
                fg="#2C3E50",
                justify="center",
            )
            ans_entry.pack(fill="x", pady=(0, 12), ipady=4)

            def do_delete():
                if ans_var.get().strip() != str(answer_val):
                    return
                play_sound("uhoh")
                try:
                    shutil.rmtree(pdir, ignore_errors=True)
                except Exception:
                    pass
                if self.project_dir == pdir:
                    self.project_dir = None
                    self._save_session_state(None)
                dlg.destroy()
                render_gallery_grid()

            del_confirm_btn = tk.Button(
                box,
                text="🗑 Delete Forever",
                command=do_delete,
                font=(self.ui_font, 12, "bold"),
                bg="#566573",
                fg="white",
                disabledforeground="#BDC3C7",
                state="disabled",
                pady=6,
                bd=0,
                takefocus=0,
                cursor="hand2",
            )

            def on_del_type(*args):
                if ans_var.get().strip() == str(answer_val):
                    ans_entry.config(bg="#FADBD8", fg="#C0392B")
                    del_confirm_btn.config(state="normal", bg="#C0392B")
                else:
                    ans_entry.config(bg="#FFFDF7", fg="#2C3E50")
                    del_confirm_btn.config(state="disabled", bg="#566573")

            ans_var.trace_add("write", on_del_type)
            ans_entry.bind("<Return>", lambda e: do_delete())
            ans_entry.bind("<KP_Enter>", lambda e: do_delete())
            dlg.after(80, ans_entry.focus_set)

            btn_row = tk.Frame(box, bg="#1E2328")
            btn_row.pack(fill="x", pady=(2, 0))
            tk.Button(
                btn_row,
                text="Cancel",
                command=dlg.destroy,
                font=(self.ui_font, 12, "bold"),
                bg="#566573",
                fg="white",
                padx=14,
                pady=6,
                bd=0,
                takefocus=0,
                cursor="hand2",
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))
            del_confirm_btn.pack(side="right", expand=True, fill="x", padx=(4, 0))

        def render_gallery_grid():
            for w in body_wrap.winfo_children():
                w.destroy()

            entries = []
            if os.path.isdir(PROJECTS_DIR):
                for name in sorted(os.listdir(PROJECTS_DIR), reverse=True):
                    pdir = os.path.join(PROJECTS_DIR, name)
                    jpath = os.path.join(pdir, "project.json")
                    if os.path.isfile(jpath):
                        entries.append((pdir, jpath))

            if not entries:
                tk.Label(
                    body_wrap,
                    text="No saved projects yet!",
                    font=(self.ui_font, 16, "bold"),
                    bg="#252A30",
                    fg="#BDC3C7",
                ).pack(expand=True)
                return

            grid = tk.Frame(body_wrap, bg="#252A30", padx=16, pady=12)
            grid.pack(fill="both", expand=True)
            for c in range(4):
                grid.columnconfigure(c, weight=1, uniform="pcol")
            for r in range(3):
                grid.rowconfigure(r, weight=1, uniform="prow")

            gal_thumbs = []
            for idx, (pdir, jpath) in enumerate(entries[:12]):
                r_pos, c_pos = divmod(idx, 4)
                card = tk.Frame(
                    grid,
                    bg="#34495E",
                    highlightbackground="#566573",
                    highlightthickness=2,
                    padx=6,
                    pady=6,
                    cursor="hand2",
                )
                card.grid(row=r_pos, column=c_pos, sticky="nsew", padx=6, pady=6)
                card.bind("<Button-1>", lambda e, d=pdir, j=jpath: load_proj(d, j))

                tpath = os.path.join(pdir, "thumb.png")
                if os.path.isfile(tpath):
                    try:
                        timg = Image.open(tpath)
                        tphoto = ImageTk.PhotoImage(timg)
                        gal_thumbs.append(tphoto)
                        lbl = tk.Label(card, image=tphoto, bg="#252A30", cursor="hand2")
                        lbl.pack(fill="both", expand=True)
                        lbl.bind("<Button-1>", lambda e, d=pdir, j=jpath: load_proj(d, j))
                    except Exception:
                        pass

                tk.Button(
                    card,
                    text="✖ Delete",
                    command=lambda d=pdir: confirm_delete_project(d),
                    font=(self.ui_font, 9, "bold"),
                    bg="#922B21",
                    fg="white",
                    pady=3,
                    bd=0,
                    takefocus=0,
                    cursor="hand2",
                ).pack(fill="x", pady=(4, 0))

            gal._thumbs = gal_thumbs

        render_gallery_grid()

    def toggle_voice(self):
        global VOICE_ENABLED
        VOICE_ENABLED = not VOICE_ENABLED
        if hasattr(self, "voice_btn"):
            self.voice_btn.config(
                text="♪ Voice" if VOICE_ENABLED else "✕ Muted",
                bg="#16A085" if VOICE_ENABLED else "#7F8C8D",
            )
        if VOICE_ENABLED:
            play_sound("click")
            speak_text("Voice on")
        else:
            stop_speech()

    def quit_app(self):
        self._autosave()
        self.root.destroy()


def main():
    ensure_sounds()
    root = tk.Tk()
    KidsPrintShopApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

