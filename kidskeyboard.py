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

import tkinter as tk
import tkinter.font as tkfont
import os
import json
import subprocess
import random
import platform
import wave
import math
import struct
import shutil
import zlib

# --- Paths & Setup ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE_DIR, "sounds_type")
SETTINGS_FILE = os.path.join(BASE_DIR, "typegame_settings.json")
ICON_FILE = os.path.join(BASE_DIR, "kidstypegame_96.png")

os.makedirs(SOUND_DIR, exist_ok=True)

KEY_POP_SOUND = os.path.join(SOUND_DIR, "key_pop.wav")
HOP_SOUND = os.path.join(SOUND_DIR, "hop.wav")
GENTLE_NUDGE_SOUND = os.path.join(SOUND_DIR, "nudge.wav")
CHIME_SOUND = os.path.join(SOUND_DIR, "chime.wav")
ROCKET_SOUND = os.path.join(SOUND_DIR, "rocket.wav")

# --- Pure-Python PNG Writer (for 96x96 Launcher Icon) ---
def _png_chunk(chunk_type, data):
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

def write_png_rgba(filename, width, height, pixels):
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        row_start = y * width * 4
        raw.extend(pixels[row_start:row_start + width * 4])
    compressed = zlib.compress(bytes(raw), level=6)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", compressed)
        + _png_chunk(b"IEND", b"")
    )
    with open(filename, "wb") as f:
        f.write(png)

def generate_type_icon():
    if os.path.exists(ICON_FILE):
        return
    w = h = 96
    buf = bytearray(w * h * 4)

    def set_px(x, y, r, g, b, a=255):
        if 0 <= x < w and 0 <= y < h:
            i = (y * w + x) * 4
            buf[i:i + 4] = bytes((r, g, b, a))

    for y in range(h):
        for x in range(w):
            if x < 4 or x >= w - 4 or y < 4 or y >= h - 4:
                set_px(x, y, 197, 184, 154)
            else:
                set_px(x, y, 227, 242, 253)

    # Big keycap graphic in center
    for y in range(18, 78):
        for x in range(18, 78):
            if x < 22 or x >= 74 or y < 22 or y >= 74:
                set_px(x, y, 43, 43, 43)
            elif y >= 68:
                set_px(x, y, 255, 179, 0)
            else:
                set_px(x, y, 255, 253, 247)

    # Bold letter "A" on keycap
    for y in range(32, 64):
        t = (y - 32) / 31.0
        lx = int(48 - t * 13)
        rx = int(48 + t * 13)
        for dx in range(-2, 3):
            set_px(lx + dx, y, 30, 136, 229)
            set_px(rx + dx, y, 30, 136, 229)
        if 48 <= y <= 52:
            for x in range(lx, rx + 1):
                set_px(x, y, 30, 136, 229)

    write_png_rgba(ICON_FILE, w, h, buf)

# --- Built-In Sound Effects Generator ---
def _write_wav(filename, samples, rate=44100):
    frames = bytearray()
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        frames.extend(struct.pack("<h", int(clamped * 32767)))
    with wave.open(filename, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(frames))

def generate_type_sounds():
    rate = 44100

    # 1. Crisp cheerful key pop
    if not os.path.exists(KEY_POP_SOUND):
        n = int(rate * 0.08)
        samples = [
            math.sin(2 * math.pi * (440 + 380 * (i / rate)) * (i / rate))
            * 0.35
            * math.exp(-(i / rate) * 42)
            for i in range(n)
        ]
        _write_wav(KEY_POP_SOUND, samples, rate)

    # 2. Springy stepping-stone hop
    if not os.path.exists(HOP_SOUND):
        n = int(rate * 0.14)
        samples = [
            math.sin(2 * math.pi * (320 + 620 * (i / rate)) * (i / rate))
            * 0.38
            * math.sin(min(1.0, (i / rate) / 0.14) * math.pi)
            for i in range(n)
        ]
        _write_wav(HOP_SOUND, samples, rate)

    # 3. Soft low marimba tap for wrong key (non-punishing)
    if not os.path.exists(GENTLE_NUDGE_SOUND):
        n = int(rate * 0.11)
        samples = [
            math.sin(2 * math.pi * 210 * (i / rate))
            * 0.25
            * math.exp(-(i / rate) * 35)
            for i in range(n)
        ]
        _write_wav(GENTLE_NUDGE_SOUND, samples, rate)

    # 4. Bright reward arpeggio chime
    if not os.path.exists(CHIME_SOUND):
        n = int(rate * 0.45)
        samples = [0.0] * n
        for st, freq in ((0.0, 523.25), (0.09, 659.25), (0.18, 783.99), (0.27, 1046.50)):
            s_idx = int(rate * st)
            for i in range(s_idx, n):
                dt = (i - s_idx) / rate
                samples[i] += math.sin(2 * math.pi * freq * dt) * 0.28 * math.exp(-dt * 8.5)
        _write_wav(CHIME_SOUND, samples, rate)

    # 5. Playful rocket whoosh + sparkle
    if not os.path.exists(ROCKET_SOUND):
        rng = random.Random(42)
        n = int(rate * 0.65)
        samples = []
        prev = 0.0
        for i in range(n):
            t = i / rate
            w = rng.uniform(-1.0, 1.0)
            bp = (w - 0.75 * prev) * 0.6
            prev = w
            env = math.sin(min(1.0, t / 0.65) * math.pi)
            tone = math.sin(2 * math.pi * (260 + 520 * t) * t) * 0.25
            samples.append((bp * 0.45 + tone) * env)
        _write_wav(ROCKET_SOUND, samples, rate)

def play_sound(sound_file):
    if not os.path.exists(sound_file):
        return
    system = platform.system()
    try:
        if system == "Linux" and shutil.which("aplay"):
            subprocess.Popen(["aplay", "-q", sound_file], stderr=subprocess.DEVNULL)
        elif system == "Windows":
            import winsound
            winsound.PlaySound(sound_file, winsound.SND_FILENAME | winsound.SND_ASYNC)
        elif system == "Darwin":
            subprocess.Popen(["afplay", sound_file], stderr=subprocess.DEVNULL)
    except Exception:
        pass

# --- Offline Text-to-Speech ---
tts_process = None

def find_tts_engine():
    for cmd in ("espeak-ng", "espeak", "spd-say"):
        if shutil.which(cmd):
            return cmd
    return None

TTS_CMD = find_tts_engine()

def speak_text(phrase, speed="150", pitch="62"):
    global tts_process
    if not state.get("voice_on", True) or not phrase:
        return
    if tts_process is not None and tts_process.poll() is None:
        try:
            tts_process.terminate()
        except Exception:
            pass

    system = platform.system()
    try:
        if system == "Linux" and TTS_CMD:
            if TTS_CMD in ("espeak-ng", "espeak"):
                tts_process = subprocess.Popen(
                    [TTS_CMD, "-v", "en-us+f3", "-s", str(speed), "-p", str(pitch), phrase],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                tts_process = subprocess.Popen(
                    [TTS_CMD, phrase],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        elif system == "Darwin":
            tts_process = subprocess.Popen(
                ["say", "-r", "165", phrase],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Windows":
            safe_phrase = phrase.replace("'", "''")
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.Rate = 0; "
                f"$s.Speak('{safe_phrase}')"
            )
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            tts_process = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
            )
    except Exception:
        pass

# --- Settings Persistence ---
DEFAULT_STATE = {
    "stage": 1,               # 1 = Explorer, 2 = Bridge Hop, 3 = Rocket Words
    "home_row_only": False,   # True limits Stage 2 to A S D F J K L
    "voice_on": True,
}

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = DEFAULT_STATE.copy()
            merged.update(data)
            return merged
        except Exception:
            pass
    return DEFAULT_STATE.copy()

def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
    except Exception:
        pass

state = load_settings()

# --- Alphabet, Phonics & Word Data ---
ALPHABET_WORDS = {
    "A": ("Apple", "#e53935"),
    "B": ("Bear", "#8d6e63"),
    "C": ("Cat", "#fb8c00"),
    "D": ("Dog", "#6d4c41"),
    "E": ("Egg", "#fdd835"),
    "F": ("Frog", "#43a047"),
    "G": ("Grapes", "#8e24aa"),
    "H": ("Heart", "#ec407a"),
    "I": ("Igloo", "#29b6f6"),
    "J": ("Jet", "#1e88e5"),
    "K": ("Kite", "#ff7043"),
    "L": ("Leaf", "#66bb6a"),
    "M": ("Moon", "#fbc02d"),
    "N": ("Nest", "#795548"),
    "O": ("Orange", "#ff9800"),
    "P": ("Pig", "#f48fb1"),
    "Q": ("Queen", "#ab47bc"),
    "R": ("Rocket", "#e53935"),
    "S": ("Sun", "#ffb300"),
    "T": ("Tree", "#2e7d32"),
    "U": ("Umbrella", "#5c6bc0"),
    "V": ("Van", "#26a69a"),
    "W": ("Whale", "#039be5"),
    "X": ("X-Ray", "#546e7a"),
    "Y": ("Yo-Yo", "#d81b60"),
    "Z": ("Zebra", "#37474f"),
}

HOME_ROW_KEYS = ["A", "S", "D", "F", "J", "K", "L"]
ALL_LETTER_KEYS = list(ALPHABET_WORDS.keys())

WORD_LIST = [
    {"word": "CAT", "spoken": "Cat", "kind": "Cat", "bg": "#fff3e0"},
    {"word": "DOG", "spoken": "Dog", "kind": "Dog", "bg": "#efebe9"},
    {"word": "SUN", "spoken": "Sun", "kind": "Sun", "bg": "#fffde7"},
    {"word": "PIG", "spoken": "Pig", "kind": "Pig", "bg": "#fce4ec"},
    {"word": "BUG", "spoken": "Bug", "kind": "Bug", "bg": "#e8f5e9"},
    {"word": "BUS", "spoken": "Bus", "kind": "Bus", "bg": "#fff8e1"},
    {"word": "CAR", "spoken": "Car", "kind": "Car", "bg": "#e3f2fd"},
    {"word": "HAT", "spoken": "Hat", "kind": "Hat", "bg": "#f3e5f5"},
]

WORD_BGS = ["#fff3e0", "#efebe9", "#fffde7", "#fce4ec", "#e8f5e9", "#fff8e1", "#e3f2fd", "#f3e5f5"]

ALL_WORD_ITEMS = []
for idx, (letter, (word_label, _col)) in enumerate(ALPHABET_WORDS.items()):
    clean_word = "".join(ch for ch in word_label.upper() if ch.isalpha())
    if len(clean_word) >= 3:
        ALL_WORD_ITEMS.append({
            "word": clean_word,
            "spoken": word_label,
            "kind": word_label,
            "bg": WORD_BGS[idx % len(WORD_BGS)],
        })

KEYBOARD_ROWS = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
    ["Z", "X", "C", "V", "B", "N", "M"],
]

# --- Game State ---
anim_tick = 0
confetti = []

# Stage 1: Explorer
explorer_card = {
    "char": "A",
    "word": "Apple",
    "color": "#e53935",
    "pop_scale": 1.0,
}

# Stage 2: Bridge Hop
bridge_stones = []
bridge_index = 0
bunny_pos = {"x": 120.0, "y": 300.0, "hop_t": 0}
bridge_celebrating = False

# Stage 3: Rocket Words
current_word_item = WORD_LIST[0]
word_progress = 0
rocket_launch_y = 0.0
rocket_launching = False
last_word_index = -1

# Keyboard Hint Highlight & Input Protection
highlighted_key = None
wrong_key_flash = None
wrong_key_timer = 0
held_keys = set()
wrong_streak = 0

# --- Vector Picture Helpers ---
def draw_picture_badge(kind, cx, cy, r):
    outline = "#2b2b2b"

    if kind in ("Apple", "A"):
        canvas.create_oval(cx - r * 0.65, cy - r * 0.55, cx + r * 0.65, cy + r * 0.68, fill="#e53935", outline=outline, width=3)
        canvas.create_line(cx, cy - r * 0.55, cx + 4, cy - r * 0.85, fill="#5d4037", width=4)
        canvas.create_oval(cx + 2, cy - r * 0.82, cx + r * 0.42, cy - r * 0.55, fill="#43a047", outline=outline, width=2)

    elif kind in ("Bear", "B"):
        canvas.create_oval(cx - r * 0.78, cy - r * 0.82, cx - r * 0.30, cy - r * 0.34, fill="#8d6e63", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.30, cy - r * 0.82, cx + r * 0.78, cy - r * 0.34, fill="#8d6e63", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.72, cy - r * 0.62, cx + r * 0.72, cy + r * 0.72, fill="#8d6e63", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.36, cy - r * 0.04, cx + r * 0.36, cy + r * 0.46, fill="#d7ccc8", outline=outline, width=2)
        canvas.create_oval(cx - r * 0.32, cy - r * 0.22, cx - r * 0.16, cy - r * 0.06, fill=outline)
        canvas.create_oval(cx + r * 0.16, cy - r * 0.22, cx + r * 0.32, cy - r * 0.06, fill=outline)
        canvas.create_oval(cx - r * 0.13, cy + r * 0.02, cx + r * 0.13, cy + r * 0.18, fill=outline)
        canvas.create_arc(cx - r * 0.22, cy + r * 0.14, cx + r * 0.22, cy + r * 0.40, start=200, extent=140, style=tk.ARC, outline=outline, width=3)

    elif kind in ("Cat", "C"):
        canvas.create_polygon(cx - r * 0.7, cy - r * 0.1, cx - r * 0.6, cy - r * 0.85, cx - r * 0.15, cy - r * 0.45, fill="#ffb74d", outline=outline, width=3)
        canvas.create_polygon(cx + r * 0.7, cy - r * 0.1, cx + r * 0.6, cy - r * 0.85, cx + r * 0.15, cy - r * 0.45, fill="#ffb74d", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.72, cy - r * 0.6, cx + r * 0.72, cy + r * 0.72, fill="#ffb74d", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.32, cy - r * 0.2, cx - r * 0.16, cy - r * 0.04, fill=outline)
        canvas.create_oval(cx + r * 0.16, cy - r * 0.2, cx + r * 0.32, cy - r * 0.04, fill=outline)
        canvas.create_polygon(cx - r * 0.1, cy + r * 0.08, cx + r * 0.1, cy + r * 0.08, cx, cy + r * 0.22, fill="#f48fb1", outline=outline, width=2)
        canvas.create_arc(cx - r * 0.25, cy + r * 0.15, cx + r * 0.25, cy + r * 0.45, start=200, extent=140, style=tk.ARC, outline=outline, width=3)

    elif kind in ("Dog", "D"):
        canvas.create_oval(cx - r * 0.95, cy - r * 0.4, cx - r * 0.5, cy + r * 0.45, fill="#5d4037", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.5, cy - r * 0.4, cx + r * 0.95, cy + r * 0.45, fill="#5d4037", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.72, cy - r * 0.62, cx + r * 0.72, cy + r * 0.72, fill="#d7a86e", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.32, cy - r * 0.2, cx - r * 0.16, cy - r * 0.04, fill=outline)
        canvas.create_oval(cx + r * 0.16, cy - r * 0.2, cx + r * 0.32, cy - r * 0.04, fill=outline)
        canvas.create_oval(cx - r * 0.15, cy + r * 0.05, cx + r * 0.15, cy + r * 0.25, fill=outline)
        canvas.create_arc(cx - r * 0.25, cy + r * 0.18, cx + r * 0.25, cy + r * 0.48, start=200, extent=140, style=tk.ARC, outline=outline, width=3)

    elif kind in ("Egg", "E"):
        canvas.create_oval(cx - r * 0.54, cy - r * 0.78, cx + r * 0.54, cy + r * 0.75, fill="#fff8e1", outline=outline, width=3)
        canvas.create_polygon(
            cx - r * 0.48, cy - r * 0.05,
            cx - r * 0.22, cy - r * 0.18,
            cx, cy + r * 0.02,
            cx + r * 0.24, cy - r * 0.16,
            cx + r * 0.48, cy - r * 0.02,
            fill="", outline="#ffb300", width=3
        )

    elif kind in ("Frog", "F"):
        canvas.create_oval(cx - r * 0.58, cy - r * 0.85, cx - r * 0.15, cy - r * 0.38, fill="#66bb6a", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.15, cy - r * 0.85, cx + r * 0.58, cy - r * 0.38, fill="#66bb6a", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.46, cy - r * 0.74, cx - r * 0.26, cy - r * 0.52, fill="#ffffff", outline="")
        canvas.create_oval(cx + r * 0.26, cy - r * 0.74, cx + r * 0.46, cy - r * 0.52, fill="#ffffff", outline="")
        canvas.create_oval(cx - r * 0.40, cy - r * 0.68, cx - r * 0.30, cy - r * 0.58, fill=outline)
        canvas.create_oval(cx + r * 0.30, cy - r * 0.68, cx + r * 0.40, cy - r * 0.58, fill=outline)
        canvas.create_oval(cx - r * 0.78, cy - r * 0.55, cx + r * 0.78, cy + r * 0.68, fill="#43a047", outline=outline, width=3)
        canvas.create_arc(cx - r * 0.42, cy - r * 0.05, cx + r * 0.42, cy + r * 0.45, start=195, extent=150, style=tk.ARC, outline=outline, width=3)

    elif kind in ("Grapes", "G"):
        canvas.create_line(cx, cy - r * 0.55, cx + r * 0.15, cy - r * 0.88, fill="#5d4037", width=4)
        canvas.create_oval(cx + r * 0.05, cy - r * 0.85, cx + r * 0.45, cy - r * 0.60, fill="#43a047", outline=outline, width=2)
        gr = r * 0.24
        for gx, gy in (
            (-0.34, -0.35), (0.0, -0.35), (0.34, -0.35),
            (-0.22, -0.02), (0.22, -0.02),
            (-0.14, 0.30), (0.14, 0.30),
            (0.0, 0.58),
        ):
            canvas.create_oval(cx + gx * r - gr, cy + gy * r - gr, cx + gx * r + gr, cy + gy * r + gr, fill="#8e24aa", outline=outline, width=2)

    elif kind in ("Heart", "H"):
        pts = []
        for i in range(40):
            t = (i / 40.0) * 2 * math.pi
            hx = 16 * (math.sin(t) ** 3)
            hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.extend([cx + (hx / 16.0) * r * 0.85, cy + (hy / 16.0) * r * 0.85])
        canvas.create_polygon(pts, fill="#ec407a", outline=outline, width=3, smooth=True)

    elif kind in ("Igloo", "I"):
        canvas.create_arc(cx - r * 0.85, cy - r * 0.65, cx + r * 0.85, cy + r * 0.95, start=0, extent=180, fill="#e1f5fe", outline=outline, width=3)
        canvas.create_line(cx - r * 0.85, cy + r * 0.15, cx + r * 0.85, cy + r * 0.15, fill=outline, width=3)
        canvas.create_line(cx - r * 0.72, cy - r * 0.15, cx + r * 0.72, cy - r * 0.15, fill="#4fc3f7", width=2)
        canvas.create_arc(cx - r * 0.32, cy - r * 0.25, cx + r * 0.32, cy + r * 0.55, start=0, extent=180, fill="#0277bd", outline=outline, width=3)

    elif kind in ("Jet", "J"):
        canvas.create_polygon(cx - r * 0.9, cy + r * 0.05, cx + r * 0.1, cy - r * 0.65, cx + r * 0.25, cy + r * 0.05, fill="#64b5f6", outline=outline, width=2)
        canvas.create_polygon(cx - r * 0.9, cy + r * 0.15, cx + r * 0.1, cy + r * 0.75, cx + r * 0.25, cy + r * 0.15, fill="#64b5f6", outline=outline, width=2)
        canvas.create_oval(cx - r * 0.85, cy - r * 0.22, cx + r * 0.92, cy + r * 0.28, fill="#1e88e5", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.25, cy - r * 0.16, cx + r * 0.62, cy + r * 0.04, fill="#fff59d", outline=outline, width=2)

    elif kind in ("Kite", "K"):
        canvas.create_polygon(cx, cy - r * 0.88, cx + r * 0.62, cy - r * 0.12, cx, cy + r * 0.65, cx - r * 0.62, cy - r * 0.12, fill="#ff7043", outline=outline, width=3)
        canvas.create_line(cx, cy - r * 0.88, cx, cy + r * 0.65, fill=outline, width=2)
        canvas.create_line(cx - r * 0.62, cy - r * 0.12, cx + r * 0.62, cy - r * 0.12, fill=outline, width=2)
        canvas.create_line(cx, cy + r * 0.65, cx - r * 0.25, cy + r * 0.82, cx + r * 0.2, cy + r * 0.96, smooth=True, fill="#fdd835", width=3)

    elif kind in ("Leaf", "L"):
        canvas.create_polygon(
            cx - r * 0.78, cy + r * 0.25,
            cx - r * 0.25, cy - r * 0.65,
            cx + r * 0.78, cy - r * 0.55,
            cx + r * 0.45, cy + r * 0.55,
            smooth=True, fill="#66bb6a", outline=outline, width=3
        )
        canvas.create_line(cx - r * 0.85, cy + r * 0.35, cx + r * 0.55, cy - r * 0.42, fill="#2e7d32", width=3)

    elif kind in ("Moon", "M"):
        canvas.create_oval(cx - r * 0.68, cy - r * 0.68, cx + r * 0.68, cy + r * 0.68, fill="#fdd835", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.22, cy - r * 0.62, cx + r * 0.82, cy + r * 0.48, fill="#ffffff", outline="")
        canvas.create_arc(cx - r * 0.68, cy - r * 0.68, cx + r * 0.68, cy + r * 0.68, start=75, extent=210, style=tk.ARC, outline=outline, width=3)

    elif kind in ("Nest", "N"):
        canvas.create_oval(cx - r * 0.42, cy - r * 0.52, cx - r * 0.02, cy - r * 0.02, fill="#81d4fa", outline=outline, width=2)
        canvas.create_oval(cx + r * 0.02, cy - r * 0.52, cx + r * 0.42, cy - r * 0.02, fill="#81d4fa", outline=outline, width=2)
        canvas.create_arc(cx - r * 0.82, cy - r * 0.65, cx + r * 0.82, cy + r * 0.65, start=180, extent=180, fill="#8d6e63", outline=outline, width=3)
        canvas.create_line(cx - r * 0.72, cy + r * 0.15, cx + r * 0.72, cy + r * 0.15, fill="#5d4037", width=3)
        canvas.create_line(cx - r * 0.56, cy + r * 0.36, cx + r * 0.56, cy + r * 0.36, fill="#5d4037", width=3)

    elif kind in ("Orange", "O"):
        canvas.create_oval(cx - r * 0.68, cy - r * 0.62, cx + r * 0.68, cy + r * 0.68, fill="#ff9800", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.10, cy - r * 0.76, cx + r * 0.36, cy - r * 0.54, fill="#43a047", outline=outline, width=2)
        for dx, dy in ((-0.25, 0.1), (0.28, -0.15), (0.15, 0.28)):
            canvas.create_oval(cx + dx * r - 2, cy + dy * r - 2, cx + dx * r + 2, cy + dy * r + 2, fill="#e65100", outline="")

    elif kind in ("Pig", "P"):
        canvas.create_polygon(cx - r * 0.65, cy - r * 0.2, cx - r * 0.55, cy - r * 0.8, cx - r * 0.15, cy - r * 0.5, fill="#f48fb1", outline=outline, width=3)
        canvas.create_polygon(cx + r * 0.65, cy - r * 0.2, cx + r * 0.55, cy - r * 0.8, cx + r * 0.15, cy - r * 0.5, fill="#f48fb1", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.75, cy - r * 0.65, cx + r * 0.75, cy + r * 0.72, fill="#f8bbd0", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.3, cy - r * 0.22, cx - r * 0.15, cy - r * 0.07, fill=outline)
        canvas.create_oval(cx + r * 0.15, cy - r * 0.22, cx + r * 0.3, cy - r * 0.07, fill=outline)
        canvas.create_oval(cx - r * 0.28, cy + r * 0.02, cx + r * 0.28, cy + r * 0.38, fill="#f06292", outline=outline, width=2)
        canvas.create_oval(cx - r * 0.14, cy + r * 0.14, cx - r * 0.06, cy + r * 0.24, fill=outline)
        canvas.create_oval(cx + r * 0.06, cy + r * 0.14, cx + r * 0.14, cy + r * 0.24, fill=outline)

    elif kind in ("Queen", "Q"):
        canvas.create_polygon(
            cx - r * 0.72, cy + r * 0.45,
            cx - r * 0.78, cy - r * 0.42,
            cx - r * 0.35, cy + r * 0.02,
            cx, cy - r * 0.58,
            cx + r * 0.35, cy + r * 0.02,
            cx + r * 0.78, cy - r * 0.42,
            cx + r * 0.72, cy + r * 0.45,
            fill="#fdd835", outline=outline, width=3
        )
        for jx, col in ((-0.36, "#e53935"), (0.0, "#1e88e5"), (0.36, "#43a047")):
            canvas.create_oval(cx + jx * r - 6, cy + r * 0.16, cx + jx * r + 6, cy + r * 0.34, fill=col, outline=outline, width=1)

    elif kind in ("Rocket", "R"):
        canvas.create_polygon(cx - r * 0.34, cy + r * 0.2, cx - r * 0.62, cy + r * 0.68, cx - r * 0.24, cy + r * 0.58, fill="#e53935", outline=outline, width=3)
        canvas.create_polygon(cx + r * 0.34, cy + r * 0.2, cx + r * 0.62, cy + r * 0.68, cx + r * 0.24, cy + r * 0.58, fill="#e53935", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.36, cy - r * 0.75, cx + r * 0.36, cy + r * 0.68, fill="#eceff1", outline=outline, width=3)
        canvas.create_polygon(cx - r * 0.30, cy - r * 0.42, cx, cy - r * 0.92, cx + r * 0.30, cy - r * 0.42, fill="#e53935", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.18, cy - r * 0.22, cx + r * 0.18, cy + r * 0.14, fill="#4fc3f7", outline=outline, width=2)

    elif kind in ("Sun", "S"):
        for i in range(8):
            ang = i * math.pi / 4
            canvas.create_line(
                cx + math.cos(ang) * r * 0.65, cy + math.sin(ang) * r * 0.65,
                cx + math.cos(ang) * r * 1.05, cy + math.sin(ang) * r * 1.05,
                fill="#ff8f00", width=6, capstyle=tk.ROUND
            )
        canvas.create_oval(cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62, fill="#fdd835", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.25, cy - r * 0.18, cx - r * 0.12, cy - r * 0.05, fill=outline)
        canvas.create_oval(cx + r * 0.12, cy - r * 0.18, cx + r * 0.25, cy - r * 0.05, fill=outline)
        canvas.create_arc(cx - r * 0.25, cy - r * 0.02, cx + r * 0.25, cy + r * 0.32, start=200, extent=140, style=tk.ARC, outline=outline, width=3)

    elif kind in ("Tree", "T"):
        canvas.create_rectangle(cx - r * 0.18, cy + r * 0.10, cx + r * 0.18, cy + r * 0.78, fill="#6d4c41", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.68, cy - r * 0.42, cx - r * 0.05, cy + r * 0.25, fill="#43a047", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.05, cy - r * 0.42, cx + r * 0.68, cy + r * 0.25, fill="#43a047", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.52, cy - r * 0.82, cx + r * 0.52, cy + r * 0.08, fill="#66bb6a", outline=outline, width=3)

    elif kind in ("Umbrella", "U"):
        canvas.create_arc(cx - r * 0.82, cy - r * 0.72, cx + r * 0.82, cy + r * 0.62, start=0, extent=180, fill="#5c6bc0", outline=outline, width=3)
        canvas.create_line(cx, cy - r * 0.05, cx, cy + r * 0.65, fill="#5d4037", width=4)
        canvas.create_arc(cx - r * 0.28, cy + r * 0.42, cx, cy + r * 0.82, start=180, extent=180, style=tk.ARC, outline="#5d4037", width=4)

    elif kind in ("Van", "V"):
        canvas.create_rectangle(cx - r * 0.85, cy - r * 0.45, cx + r * 0.55, cy + r * 0.42, fill="#26a69a", outline=outline, width=3)
        canvas.create_polygon(cx + r * 0.55, cy - r * 0.45, cx + r * 0.88, cy - r * 0.05, cx + r * 0.88, cy + r * 0.42, cx + r * 0.55, cy + r * 0.42, fill="#26a69a", outline=outline, width=3)
        canvas.create_rectangle(cx - r * 0.68, cy - r * 0.30, cx - r * 0.25, cy + r * 0.02, fill="#e0f2f1", outline=outline, width=2)
        canvas.create_rectangle(cx - r * 0.12, cy - r * 0.30, cx + r * 0.35, cy + r * 0.02, fill="#e0f2f1", outline=outline, width=2)
        for wx in (-0.48, 0.48):
            canvas.create_oval(cx + wx * r - 13, cy + r * 0.25, cx + wx * r + 13, cy + r * 0.58, fill="#263238", outline=outline, width=2)

    elif kind in ("Whale", "W"):
        canvas.create_line(cx - r * 0.15, cy - r * 0.45, cx - r * 0.32, cy - r * 0.78, fill="#4fc3f7", width=3)
        canvas.create_line(cx - r * 0.15, cy - r * 0.45, cx + r * 0.02, cy - r * 0.78, fill="#4fc3f7", width=3)
        canvas.create_oval(cx - r * 0.82, cy - r * 0.45, cx + r * 0.52, cy + r * 0.55, fill="#039be5", outline=outline, width=3)
        canvas.create_polygon(cx + r * 0.42, cy + r * 0.05, cx + r * 0.92, cy - r * 0.32, cx + r * 0.82, cy + r * 0.05, cx + r * 0.92, cy + r * 0.42, fill="#039be5", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.48, cy - r * 0.12, cx - r * 0.34, cy + r * 0.02, fill=outline)

    elif kind in ("X-Ray", "X"):
        canvas.create_rectangle(cx - r * 0.65, cy - r * 0.75, cx + r * 0.65, cy + r * 0.75, fill="#263238", outline="#90a4ae", width=3)
        canvas.create_line(cx, cy - r * 0.48, cx, cy + r * 0.48, fill="#e0f7fa", width=5)
        for ry in (-0.32, -0.10, 0.12, 0.34):
            canvas.create_arc(cx - r * 0.42, cy + ry * r - 8, cx + r * 0.42, cy + ry * r + 12, start=0, extent=180, style=tk.ARC, outline="#b2ebf2", width=3)

    elif kind in ("Yo-Yo", "Y"):
        canvas.create_line(cx + r * 0.25, cy - r * 0.25, cx + r * 0.72, cy - r * 0.85, fill="#5d4037", width=3)
        canvas.create_oval(cx - r * 0.58, cy - r * 0.42, cx + r * 0.48, cy + r * 0.64, fill="#d81b60", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.32, cy - r * 0.16, cx + r * 0.22, cy + r * 0.38, fill="#f8bbd0", outline=outline, width=2)

    elif kind in ("Zebra", "Z"):
        # Spiky black-and-white mane along neck
        for i in range(5):
            mx = cx - r * 0.42 + i * r * 0.08
            my = cy - r * 0.68 + i * r * 0.11
            m_col = "#212121" if i % 2 == 0 else "#ffffff"
            canvas.create_polygon(
                mx, my,
                mx + r * 0.18, my - r * 0.14,
                mx + r * 0.12, my + r * 0.10,
                fill=m_col, outline=outline, width=2
            )

        # Tail
        canvas.create_line(cx + r * 0.62, cy + r * 0.05, cx + r * 0.88, cy + r * 0.38, fill=outline, width=4, capstyle=tk.ROUND)
        canvas.create_oval(cx + r * 0.80, cy + r * 0.30, cx + r * 0.96, cy + r * 0.48, fill="#212121", outline="")

        # Four legs + hooves
        for lx in (-0.42, -0.22, 0.28, 0.48):
            canvas.create_rectangle(
                cx + lx * r - r * 0.07, cy + r * 0.25,
                cx + lx * r + r * 0.07, cy + r * 0.78,
                fill="#ffffff", outline=outline, width=2
            )
            # Leg stripes + dark hoof
            canvas.create_line(cx + lx * r - r * 0.06, cy + r * 0.45, cx + lx * r + r * 0.06, cy + r * 0.45, fill="#212121", width=3)
            canvas.create_rectangle(
                cx + lx * r - r * 0.07, cy + r * 0.66,
                cx + lx * r + r * 0.07, cy + r * 0.78,
                fill="#212121", outline=outline, width=2
            )

        # Body
        canvas.create_oval(cx - r * 0.56, cy - r * 0.12, cx + r * 0.66, cy + r * 0.42, fill="#ffffff", outline=outline, width=3)

        # Bold vertical stripes on body
        for sx in (-0.25, -0.05, 0.15, 0.35):
            canvas.create_line(
                cx + sx * r, cy - r * 0.08,
                cx + (sx - 0.04) * r, cy + r * 0.36,
                fill="#212121", width=5, capstyle=tk.ROUND
            )

        # Neck + Head + Snout
        canvas.create_polygon(
            cx - r * 0.52, cy + r * 0.12,
            cx - r * 0.44, cy - r * 0.68,
            cx - r * 0.16, cy - r * 0.62,
            cx - r * 0.16, cy + r * 0.05,
            fill="#ffffff", outline=outline, width=3
        )
        # Neck stripes
        canvas.create_line(cx - r * 0.46, cy - r * 0.38, cx - r * 0.20, cy - r * 0.34, fill="#212121", width=4)
        canvas.create_line(cx - r * 0.48, cy - r * 0.18, cx - r * 0.18, cy - r * 0.14, fill="#212121", width=4)

        # Ear
        canvas.create_polygon(cx - r * 0.34, cy - r * 0.62, cx - r * 0.28, cy - r * 0.88, cx - r * 0.20, cy - r * 0.62, fill="#ffffff", outline=outline, width=2)

        # Head oval + dark muzzle
        canvas.create_oval(cx - r * 0.84, cy - r * 0.68, cx - r * 0.20, cy - r * 0.34, fill="#ffffff", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.85, cy - r * 0.62, cx - r * 0.64, cy - r * 0.38, fill="#455a64", outline=outline, width=2)

        # Eye + happy smile
        canvas.create_oval(cx - r * 0.46, cy - r * 0.58, cx - r * 0.35, cy - r * 0.47, fill="#212121")
        canvas.create_arc(cx - r * 0.78, cy - r * 0.54, cx - r * 0.58, cy - r * 0.40, start=200, extent=130, style=tk.ARC, outline="#ffffff", width=2)

    elif kind in ("Bug",):
        canvas.create_line(cx - r * 0.2, cy - r * 0.55, cx - r * 0.4, cy - r * 0.9, fill=outline, width=3)
        canvas.create_line(cx + r * 0.2, cy - r * 0.55, cx + r * 0.4, cy - r * 0.9, fill=outline, width=3)
        canvas.create_oval(cx - r * 0.68, cy - r * 0.55, cx + r * 0.68, cy + r * 0.75, fill="#e53935", outline=outline, width=3)
        canvas.create_line(cx, cy - r * 0.55, cx, cy + r * 0.75, fill=outline, width=3)
        for ox, oy in ((-0.3, -0.1), (0.3, -0.1), (-0.28, 0.32), (0.28, 0.32)):
            canvas.create_oval(cx + ox * r - 6, cy + oy * r - 6, cx + ox * r + 6, cy + oy * r + 6, fill=outline)

    elif kind in ("Bus",):
        canvas.create_rectangle(cx - r * 0.9, cy - r * 0.5, cx + r * 0.9, cy + r * 0.45, fill="#fdd835", outline=outline, width=3)
        for wx in (-0.55, -0.15, 0.25, 0.62):
            canvas.create_rectangle(cx + wx * r - 10, cy - r * 0.34, cx + wx * r + 10, cy - r * 0.02, fill="#b3e5fc", outline=outline, width=2)
        for wheel_x in (-0.52, 0.52):
            canvas.create_oval(cx + wheel_x * r - 14, cy + r * 0.28, cx + wheel_x * r + 14, cy + r * 0.62, fill="#263238", outline=outline, width=2)

    elif kind in ("Car",):
        canvas.create_polygon(cx - r * 0.55, cy - r * 0.05, cx - r * 0.32, cy - r * 0.5, cx + r * 0.32, cy - r * 0.5, cx + r * 0.55, cy - r * 0.05, fill="#90caf9", outline=outline, width=3)
        canvas.create_rectangle(cx - r * 0.88, cy - r * 0.08, cx + r * 0.88, cy + r * 0.42, fill="#1e88e5", outline=outline, width=3)
        for wheel_x in (-0.5, 0.5):
            canvas.create_oval(cx + wheel_x * r - 14, cy + r * 0.25, cx + wheel_x * r + 14, cy + r * 0.58, fill="#263238", outline=outline, width=2)

    elif kind in ("Hat",):
        canvas.create_oval(cx - r * 0.95, cy + r * 0.15, cx + r * 0.95, cy + r * 0.55, fill="#8e24aa", outline=outline, width=3)
        canvas.create_rectangle(cx - r * 0.52, cy - r * 0.55, cx + r * 0.52, cy + r * 0.32, fill="#9c27b0", outline=outline, width=3)
        canvas.create_rectangle(cx - r * 0.52, cy + r * 0.05, cx + r * 0.52, cy + r * 0.25, fill="#fdd835", outline=outline, width=2)

    else:
        # Number star badge for digits 0-9 ("Zero".."Nine")
        num_map = {
            "Zero": 0, "One": 1, "Two": 2, "Three": 3, "Four": 4,
            "Five": 5, "Six": 6, "Seven": 7, "Eight": 8, "Nine": 9,
        }
        count = num_map.get(kind, int(kind) if str(kind).isdigit() else 1)

        def draw_star(sx, sy, sr, fill_col="#fdd835", out_col=outline, dash_pat=None, bw=2):
            pts = []
            for i in range(10):
                ang = -math.pi / 2 + i * math.pi / 5
                rad = sr if i % 2 == 0 else sr * 0.42
                pts.extend([sx + math.cos(ang) * rad, sy + math.sin(ang) * rad])
            kw = {"fill": fill_col, "outline": out_col, "width": bw}
            if dash_pat:
                kw["dash"] = dash_pat
            canvas.create_polygon(pts, **kw)

        if count == 0:
            # Empty dashed star outline so toddlers see "zero = none / empty spot"
            draw_star(cx, cy, r * 0.78, fill_col="", out_col="#90a4ae", dash_pat=(6, 4), bw=3)
        else:
            # Arrange 1..9 stars in clean, countable rows (2x2 for 4, up to 3 per row otherwise)
            cols = 2 if count == 4 else min(3, count)
            rows = (count + cols - 1) // cols
            star_r = r * (0.78 if count == 1 else (0.44 if count <= 4 else 0.31))
            dx = star_r * 2.35
            dy = star_r * 2.25

            idx = 0
            for row_i in range(rows):
                in_row = min(cols, count - idx)
                start_x = cx - ((in_row - 1) * dx) / 2.0
                sy = cy - ((rows - 1) * dy) / 2.0 + row_i * dy
                for col_i in range(in_row):
                    draw_star(start_x + col_i * dx, sy, star_r)
                    idx += 1



def draw_bunny(cx, cy, hop_offset=0.0):
    outline = "#2b2b2b"
    y = cy - hop_offset
    r = 34
    canvas.create_oval(cx - 18, y - 56, cx - 5, y - 16, fill="#ffffff", outline=outline, width=2)
    canvas.create_oval(cx + 5, y - 56, cx + 18, y - 16, fill="#ffffff", outline=outline, width=2)
    canvas.create_oval(cx - 14, y - 50, cx - 9, y - 22, fill="#f48fb1", outline="")
    canvas.create_oval(cx + 9, y - 50, cx + 14, y - 22, fill="#f48fb1", outline="")
    canvas.create_oval(cx - r * 0.78, y - r * 0.65, cx + r * 0.78, y + r * 0.68, fill="#ffffff", outline=outline, width=3)
    canvas.create_oval(cx - 11, y - 7, cx - 5, y - 1, fill=outline)
    canvas.create_oval(cx + 5, y - 7, cx + 11, y - 1, fill=outline)
    canvas.create_polygon(cx - 4, y + 3, cx + 4, y + 3, cx, y + 9, fill="#ec407a", outline="")

def draw_rocket(cx, cy, flame_on=False):
    outline = "#2b2b2b"
    if flame_on:
        flicker = random.uniform(18, 36)
        canvas.create_polygon(
            cx - 18, cy + 52,
            cx, cy + 52 + flicker,
            cx + 18, cy + 52,
            fill="#ff5722", outline="#bf360c", width=2
        )
        canvas.create_polygon(
            cx - 10, cy + 52,
            cx, cy + 52 + flicker * 0.6,
            cx + 10, cy + 52,
            fill="#ffeb3b", outline=""
        )

    # Fins
    canvas.create_polygon(cx - 24, cy + 16, cx - 44, cy + 52, cx - 18, cy + 46, fill="#e53935", outline=outline, width=3)
    canvas.create_polygon(cx + 24, cy + 16, cx + 44, cy + 52, cx + 18, cy + 46, fill="#e53935", outline=outline, width=3)
    # Body
    canvas.create_oval(cx - 26, cy - 58, cx + 26, cy + 56, fill="#eceff1", outline=outline, width=3)
    # Nose cone
    canvas.create_polygon(cx - 22, cy - 32, cx, cy - 72, cx + 22, cy - 32, fill="#e53935", outline=outline, width=3)
    # Porthole window
    canvas.create_oval(cx - 13, cy - 16, cx + 13, cy + 10, fill="#4fc3f7", outline=outline, width=3)

# --- Stage Initializers ---
# --- Stage Initializers ---
def init_stage_1():
    global highlighted_key, wrong_streak
    wrong_streak = 0
    highlighted_key = explorer_card["char"]

def init_stage_2():
    global bridge_stones, bridge_index, bunny_pos, bridge_celebrating, highlighted_key, wrong_streak
    wrong_streak = 0
    bridge_celebrating = False
    bridge_index = 0
    w = max(800, canvas.winfo_width())
    h = max(460, canvas.winfo_height())

    pool = HOME_ROW_KEYS if state.get("home_row_only") else ALL_LETTER_KEYS
    chosen = [random.choice(pool) for _ in range(5)]

    start_x = w * 0.24
    end_x = w * 0.78
    step_x = (end_x - start_x) / 4.0
    stone_y = h * 0.44

    bridge_stones = []
    for i, ch in enumerate(chosen):
        bridge_stones.append({
            "char": ch,
            "x": start_x + i * step_x,
            "y": stone_y + (12 if i % 2 == 1 else -10),
            "cleared": False,
        })

    bunny_pos = {
        "x": w * 0.11,
        "y": stone_y - 18,
        "hop_t": 0,
    }
    highlighted_key = bridge_stones[0]["char"]

def init_stage_3():
    global current_word_item, word_progress, rocket_launch_y, rocket_launching, last_word_index, highlighted_key, wrong_streak
    wrong_streak = 0
    word_progress = 0
    rocket_launch_y = 0.0
    rocket_launching = False

    pool = ALL_WORD_ITEMS if state["stage"] == 4 else WORD_LIST
    candidates = [i for i in range(len(pool)) if i != last_word_index]
    idx = random.choice(candidates) if candidates else 0
    last_word_index = idx
    current_word_item = pool[idx]
    highlighted_key = current_word_item["word"][0]

# --- Mini Keyboard Hint Renderer ---
def draw_keyboard_hint(w, h):
    kb_top = h - 148
    kb_bottom = h - 12
    canvas.create_rectangle(
        w * 0.14, kb_top - 6, w * 0.86, kb_bottom,
        fill="#dfd3b8", outline="#b5a788", width=2
    )

    key_w = 54
    key_h = 36
    gap = 7

    for r_idx, row in enumerate(KEYBOARD_ROWS):
        row_total_w = len(row) * key_w + (len(row) - 1) * gap
        start_x = (w - row_total_w) / 2.0
        ky = kb_top + 6 + r_idx * (key_h + 6)

        for c_idx, ch in enumerate(row):
            kx = start_x + c_idx * (key_w + gap)
            is_target = (ch == highlighted_key)
            is_wrong = (ch == wrong_key_flash and wrong_key_timer > 0)
            is_home = (ch in HOME_ROW_KEYS)

            pad = 0
            if is_target:
                fill_c = "#fdd835"
                text_c = "#212121"
                border_c = "#ef6c00" if wrong_streak >= 3 else "#2b2b2b"
                border_w = 4 if wrong_streak >= 3 else 3
                if wrong_streak >= 3:
                    pad = int(3 + math.sin(anim_tick * 0.35) * 3)
            elif is_wrong:
                fill_c = "#ffcdd2"
                text_c = "#b71c1c"
                border_c = "#2b2b2b"
                border_w = 2
            elif is_home:
                fill_c = "#e8f5e9"
                text_c = "#2e7d32"
                border_c = "#2b2b2b"
                border_w = 1
            else:
                fill_c = "#fffdf7"
                text_c = "#4a4031"
                border_c = "#2b2b2b"
                border_w = 1

            canvas.create_rectangle(
                kx - pad, ky - pad, kx + key_w + pad, ky + key_h + pad,
                fill=fill_c, outline=border_c, width=border_w
            )
            canvas.create_text(
                kx + key_w / 2.0, ky + key_h / 2.0,
                text=ch,
                font=(ui_font, 15 if pad > 0 else 14, "bold"),
                fill=text_c,
            )

# --- Main Canvas Renderer ---
def render_scene():
    canvas.delete("all")
    w = canvas.winfo_width()
    h = canvas.winfo_height()
    if w < 50 or h < 50:
        return

    stage = state["stage"]

    # --- Stage 1: Letter Explorer ---
    if stage == 1:
        canvas.create_rectangle(0, 0, w, h, fill="#fdf6e3", outline="")
        canvas.create_text(
            w // 2, 26,
            text="Press ANY key on the keyboard to see and hear it!",
            font=(ui_font, 15, "bold"),
            fill="#3b3222",
        )

        scale = explorer_card["pop_scale"]
        card_w = 480 * scale
        card_h = 245 * scale
        cx = w * 0.5
        cy = (h - 150) * 0.52

        canvas.create_rectangle(
            cx - card_w / 2, cy - card_h / 2,
            cx + card_w / 2, cy + card_h / 2,
            fill="#ffffff", outline=explorer_card["color"], width=6
        )

        # Giant Letter on left side of card
        canvas.create_text(
            cx - card_w * 0.24, cy - 10,
            text=explorer_card["char"],
            font=(ui_font, max(24, int(92 * scale)), "bold"),
            fill=explorer_card["color"],
        )

        # Matching Picture + Word on right side of card
        draw_picture_badge(explorer_card["word"], cx + card_w * 0.20, cy - 18, 54 * scale)
        canvas.create_text(
            cx + card_w * 0.20, cy + card_h * 0.34,
            text=explorer_card["word"],
            font=(ui_font, max(14, int(24 * scale)), "bold"),
            fill="#3b3222",
        )

    # --- Stage 2: Bridge Hop ---
    elif stage == 2:
        canvas.create_rectangle(0, 0, w, h, fill="#e3f2fd", outline="")
        # Pond water + grassy banks
        water_y = h * 0.44
        canvas.create_rectangle(0, water_y - 26, w, water_y + 52, fill="#4fc3f7", outline="")
        canvas.create_rectangle(0, water_y - 44, w * 0.17, water_y + 62, fill="#66bb6a", outline="#2e7d32", width=3)
        canvas.create_rectangle(w * 0.83, water_y - 44, w, water_y + 62, fill="#66bb6a", outline="#2e7d32", width=3)

        mode_label = "Home Row Keys" if state.get("home_row_only") else "All Letters"
        canvas.create_text(
            w // 2, 26,
            text=f"Type the highlighted letter to help Bunny hop across! ({mode_label})",
            font=(ui_font, 15, "bold"),
            fill="#1a237e",
        )

        # Goal Carrot on right bank
        gx, gy = w * 0.90, water_y - 10
        canvas.create_polygon(gx - 22, gy - 12, gx + 28, gy, gx - 22, gy + 12, fill="#fb8c00", outline="#2b2b2b", width=3)
        canvas.create_line(gx - 22, gy, gx - 34, gy - 8, fill="#2e7d32", width=4)
        canvas.create_line(gx - 22, gy, gx - 34, gy + 8, fill="#2e7d32", width=4)

        # Stepping stones
        for idx, st in enumerate(bridge_stones):
            sx, sy = st["x"], st["y"]
            is_next = (idx == bridge_index and not bridge_celebrating)
            stone_fill = "#a5d6a7" if st["cleared"] else ("#fdd835" if is_next else "#eceff1")
            border_c = "#ef6c00" if is_next else "#37474f"
            border_w = 5 if is_next else 3

            canvas.create_oval(sx - 44, sy - 32, sx + 44, sy + 32, fill=stone_fill, outline=border_c, width=border_w)
            canvas.create_text(
                sx, sy,
                text=st["char"],
                font=(ui_font, 28, "bold"),
                fill="#212121",
            )

        hop_arc = math.sin((bunny_pos["hop_t"] / 8.0) * math.pi) * 34.0 if bunny_pos["hop_t"] > 0 else 0.0
        draw_bunny(bunny_pos["x"], bunny_pos["y"], hop_arc)

    # --- Stage 3 & Stage 4: Rocket Words ---
    else:
        canvas.create_rectangle(0, 0, w, h, fill=current_word_item["bg"], outline="")
        header_txt = (
            "Spell the big word to launch the rocket!"
            if stage == 4
            else "Spell the word to launch the rocket!"
        )
        canvas.create_text(
            w // 2, 26,
            text=header_txt,
            font=(ui_font, 15, "bold"),
            fill="#3b3222",
        )

        # Picture card on the left
        pic_x = w * 0.20
        pic_y = (h - 150) * 0.48
        canvas.create_oval(pic_x - 82, pic_y - 82, pic_x + 82, pic_y + 82, fill="#ffffff", outline="#2b2b2b", width=4)
        draw_picture_badge(current_word_item["kind"], pic_x, pic_y - 6, 52)
        canvas.create_text(
            pic_x, pic_y + 102,
            text=current_word_item["spoken"].upper(),
            font=(ui_font, 20, "bold"),
            fill="#3b3222",
        )

        # Dynamic letter tiles in the center (scales down smoothly for 3-8 letter words)
        word = current_word_item["word"]
        n_chars = len(word)
        avail_w = w * 0.44
        slot_gap = 14 if n_chars <= 4 else (10 if n_chars <= 6 else 6)
        slot_w = min(88, int((avail_w - slot_gap * (n_chars - 1)) / max(1, n_chars)))
        tile_h = min(104, int(slot_w * 1.25))
        font_sz = min(42, max(22, int(slot_w * 0.52)))

        total_w = n_chars * slot_w + (n_chars - 1) * slot_gap
        start_x = w * 0.53 - total_w / 2.0
        slot_y = (h - 150) * 0.48

        for idx, ch in enumerate(word):
            sx = start_x + idx * (slot_w + slot_gap)
            done = idx < word_progress
            is_cur = (idx == word_progress and not rocket_launching)

            fill_c = "#66bb6a" if done else ("#fdd835" if is_cur else "#ffffff")
            outline_c = "#2e7d32" if done else ("#ef6c00" if is_cur else "#7a6a4f")
            bw = 5 if is_cur else 3

            canvas.create_rectangle(
                sx, slot_y - tile_h / 2.0, sx + slot_w, slot_y + tile_h / 2.0,
                fill=fill_c, outline=outline_c, width=bw
            )
            canvas.create_text(
                sx + slot_w / 2.0, slot_y,
                text=ch,
                font=(ui_font, font_sz, "bold"),
                fill="#ffffff" if done else "#212121",
            )

        # Rocket on the right
        rx = w * 0.85
        ry = (h - 150) * 0.54 - rocket_launch_y
        draw_rocket(rx, ry, flame_on=rocket_launching or word_progress > 0)

    # Draw On-Screen Keyboard Hint at bottom on all stages
    draw_keyboard_hint(w, h)

    # Celebratory confetti stars
    for cf in confetti:
        canvas.create_text(
            cf["x"], cf["y"],
            text="★",
            font=("DejaVu Sans", 22, "bold"),
            fill=cf["color"],
        )

# --- Animation Loop ---
def animation_tick():
    global anim_tick, wrong_key_timer, rocket_launch_y
    anim_tick += 1

    if wrong_key_timer > 0:
        wrong_key_timer -= 1

    if explorer_card["pop_scale"] > 1.0:
        explorer_card["pop_scale"] = max(1.0, explorer_card["pop_scale"] - 0.04)

    if bunny_pos["hop_t"] > 0:
        bunny_pos["hop_t"] -= 1

    if rocket_launching:
        rocket_launch_y += 22.0

    for i in range(len(confetti) - 1, -1, -1):
        cf = confetti[i]
        cf["x"] += cf["vx"]
        cf["y"] += cf["vy"]
        cf["vy"] += 0.55
        cf["life"] -= 1
        if cf["life"] <= 0:
            confetti.pop(i)

    render_scene()
    root.after(40, animation_tick)

def spawn_confetti(cx, cy, count=14):
    colors = ["#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa"]
    for _ in range(count):
        ang = random.uniform(0, 2 * math.pi)
        spd = random.uniform(3.5, 9.5)
        confetti.append({
            "x": cx,
            "y": cy,
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd - 3.0,
            "color": random.choice(colors),
            "life": 20,
        })

# --- Key Press Handler ---
def _extract_key_char(event):
    ch = event.char.upper() if event.char else ""
    if (not ch or not ch.isalnum()) and len(event.keysym) == 1 and event.keysym.isalnum():
        ch = event.keysym.upper()
    return ch if (ch and ch.isalnum()) else ""

def on_key_release(event):
    ch = _extract_key_char(event)
    if ch:
        held_keys.discard(ch)

def _handle_wrong_key(ch, target_ch):
    global wrong_key_flash, wrong_key_timer, wrong_streak
    wrong_key_flash = ch
    wrong_key_timer = 8
    wrong_streak += 1
    play_sound(GENTLE_NUDGE_SOUND)
    if wrong_streak == 3 or (wrong_streak > 3 and wrong_streak % 3 == 0):
        speak_text(f"Find the yellow {target_ch}!", speed="145")

def on_key_press(event):
    global bridge_index, bridge_celebrating, word_progress, rocket_launching
    global highlighted_key, wrong_streak

    if event.keysym == "Escape":
        return

    ch = _extract_key_char(event)
    if not ch:
        return

    # Repeat protection: ignore held-down auto-repeat events until key is released
    if ch in held_keys:
        return
    held_keys.add(ch)

    stage = state["stage"]

    # Stage 1: Explorer (any letter or digit)
    if stage == 1:
        wrong_streak = 0
        highlighted_key = ch
        if ch in ALPHABET_WORDS:
            word, col = ALPHABET_WORDS[ch]
            explorer_card["char"] = ch
            explorer_card["word"] = word
            explorer_card["color"] = col
            explorer_card["pop_scale"] = 1.18
            play_sound(KEY_POP_SOUND)
            speak_text(f"{ch}! {word}!")
        elif ch.isdigit():
            num_names = {
                "0": "Zero", "1": "One", "2": "Two", "3": "Three", "4": "Four",
                "5": "Five", "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine",
            }
            w_name = num_names.get(ch, ch)
            explorer_card["char"] = ch
            explorer_card["word"] = w_name
            explorer_card["color"] = "#1e88e5"
            explorer_card["pop_scale"] = 1.18
            play_sound(KEY_POP_SOUND)
            speak_text(f"{w_name}!")
        return

    # Stage 2: Bridge Hop
    if stage == 2:
        if bridge_celebrating or bridge_index >= len(bridge_stones):
            return
        target = bridge_stones[bridge_index]["char"]
        if ch == target:
            wrong_streak = 0
            st = bridge_stones[bridge_index]
            st["cleared"] = True
            bunny_pos["x"] = st["x"]
            bunny_pos["y"] = st["y"] - 22
            bunny_pos["hop_t"] = 8
            bridge_index += 1
            play_sound(HOP_SOUND)

            if bridge_index >= len(bridge_stones):
                bridge_celebrating = True
                highlighted_key = None
                w = max(800, canvas.winfo_width())
                bunny_pos["x"] = w * 0.86
                play_sound(CHIME_SOUND)
                spawn_confetti(w * 0.86, st["y"] - 30, count=18)
                speak_text("Yay! Bunny made it across!")
                root.after(1800, init_stage_2)
            else:
                highlighted_key = bridge_stones[bridge_index]["char"]
                speak_text(ch, speed="175")
        else:
            _handle_wrong_key(ch, target)
        return

    # Stage 3 & Stage 4: Rocket Words
    if stage in (3, 4):
        if rocket_launching:
            return
        word = current_word_item["word"]
        target = word[word_progress]
        if ch == target:
            wrong_streak = 0
            word_progress += 1
            play_sound(KEY_POP_SOUND)
            if word_progress >= len(word):
                rocket_launching = True
                highlighted_key = None
                w = max(800, canvas.winfo_width())
                h = max(460, canvas.winfo_height())
                play_sound(ROCKET_SOUND)
                spawn_confetti(w * 0.85, (h - 150) * 0.5, count=20)
                speak_text(f"{ch}! {current_word_item['spoken']}! Blast off!")
                root.after(1800, init_stage_3)
            else:
                highlighted_key = word[word_progress]
                speak_text(ch, speed="175")
        else:
            _handle_wrong_key(ch, target)

# --- Top Bar Controls ---
def select_stage(stage_num):
    state["stage"] = stage_num
    save_settings()
    apply_ui()

    if stage_num == 1:
        init_stage_1()
        speak_text("Letter Explorer! Press any key!")
    elif stage_num == 2:
        init_stage_2()
        speak_text("Bridge Hop! Type the letters to cross!")
    elif stage_num in (3, 4):
        init_stage_3()
        label = "Big Words" if stage_num == 4 else "Rocket Words"
        speak_text(f"{label}! Spell {current_word_item['spoken']}!")

def toggle_key_scope():
    state["home_row_only"] = not state.get("home_row_only", False)
    save_settings()
    apply_ui()
    play_sound(KEY_POP_SOUND)
    if state["stage"] == 2:
        init_stage_2()
    speak_text("Home row keys" if state["home_row_only"] else "All alphabet keys")

def toggle_voice():
    state["voice_on"] = not state.get("voice_on", True)
    save_settings()
    apply_ui()
    play_sound(KEY_POP_SOUND)
    if state["voice_on"]:
        speak_text("Voice on")

def apply_ui():
    s = state["stage"]
    s1_btn.config(bg="#2e7d32" if s == 1 else "#8d826c")
    s2_btn.config(bg="#1565c0" if s == 2 else "#8d826c")
    s3_btn.config(bg="#ef6c00" if s == 3 else "#8d826c")
    s4_btn.config(bg="#d81b60" if s == 4 else "#8d826c")

    hr = state.get("home_row_only", False)
    scope_btn.config(
        text="Keys: Home Row" if hr else "Keys: All A-Z",
        bg="#7b1fa2" if hr else "#546e7a",
    )

    if state.get("voice_on", True):
        voice_btn.config(text="Voice: ON", bg="#00897b")
    else:
        voice_btn.config(text="Voice: OFF", bg="#8d826c")

def quit_app():
    save_settings()
    root.destroy()

# --- Startup Assets ---
generate_type_icon()
generate_type_sounds()

# --- Main Window (1024x600 Fullscreen) ---
root = tk.Tk()
root.title("Kid Type")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg="#e8dec5")

ui_font = "DejaVu Sans" if "DejaVu Sans" in tkfont.families() else "Helvetica"

# Top Control Bar
top_bar = tk.Frame(root, bg="#dfd3b8", pady=7)
top_bar.pack(fill=tk.X)

btn_style = {"font": (ui_font, 11, "bold"), "fg": "white", "padx": 11, "pady": 4, "bd": 0, "takefocus": 0}

s1_btn = tk.Button(top_bar, text="1. Explorer", command=lambda: select_stage(1), **btn_style)
s1_btn.pack(side=tk.LEFT, padx=(10, 4))

s2_btn = tk.Button(top_bar, text="2. Bridge Hop", command=lambda: select_stage(2), **btn_style)
s2_btn.pack(side=tk.LEFT, padx=4)

s3_btn = tk.Button(top_bar, text="3. Rocket Words", command=lambda: select_stage(3), **btn_style)
s3_btn.pack(side=tk.LEFT, padx=4)

s4_btn = tk.Button(top_bar, text="4. Big Words", command=lambda: select_stage(4), **btn_style)
s4_btn.pack(side=tk.LEFT, padx=4)

scope_btn = tk.Button(top_bar, text="Keys: All A-Z", command=toggle_key_scope, **btn_style)
scope_btn.pack(side=tk.LEFT, padx=12)

voice_btn = tk.Button(top_bar, text="Voice: ON", command=toggle_voice, **btn_style)
voice_btn.pack(side=tk.LEFT, padx=4)

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", **btn_style).pack(side=tk.RIGHT, padx=10)

# Play Canvas
play_frame = tk.Frame(root, bg="#c5b89a", padx=2, pady=2)
play_frame.pack(expand=True, fill=tk.BOTH, padx=12, pady=10)

canvas = tk.Canvas(play_frame, bg="#fdf6e3", highlightthickness=0)
canvas.pack(expand=True, fill=tk.BOTH)

root.bind_all("<KeyPress>", on_key_press)
root.bind_all("<KeyRelease>", on_key_release)
root.bind("<FocusOut>", lambda _e: held_keys.clear())


def on_startup():
    root.focus_force()
    apply_ui()
    s = state["stage"]
    if s == 1:
        init_stage_1()
    elif s == 2:
        init_stage_2()
    else:
        init_stage_3()
    animation_tick()

root.after(120, on_startup)
root.mainloop()

