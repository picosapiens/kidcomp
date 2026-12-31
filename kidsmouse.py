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

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE_DIR, "sounds_mouse")
SETTINGS_FILE = os.path.join(BASE_DIR, "mouse_settings.json")
os.makedirs(SOUND_DIR, exist_ok=True)

RUSTLE_SOUND = os.path.join(SOUND_DIR, "rustle.wav")
SPRAY_SOUND = os.path.join(SOUND_DIR, "spray.wav")
EXTINGUISH_SOUND = os.path.join(SOUND_DIR, "extinguish.wav")
POP_SOUND = os.path.join(SOUND_DIR, "balloon_pop.wav")
CHOMP_SOUND = os.path.join(SOUND_DIR, "chomp.wav")
CHIME_SOUND = os.path.join(SOUND_DIR, "chime.wav")
PICKUP_SOUND = os.path.join(SOUND_DIR, "pickup.wav")
SLIDE_SOUND = os.path.join(SOUND_DIR, "slide_back.wav")

# --- Built-In Playful Sound Effects Generator ---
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

def generate_mouse_sounds():
    rate = 44100

    # 1. Soft leafy rustle for Garden Peek-a-Boo
    if not os.path.exists(RUSTLE_SOUND):
        rng = random.Random(11)
        n = int(rate * 0.24)
        samples = []
        prev = 0.0
        for i in range(n):
            t = i / rate
            w = rng.uniform(-1.0, 1.0)
            hp = w - 0.85 * prev
            prev = w
            env = math.sin(min(1.0, t / 0.24) * math.pi) * (0.6 + 0.4 * math.sin(2 * math.pi * 24 * t))
            samples.append(hp * 0.45 * env)
        _write_wav(RUSTLE_SOUND, samples, rate)

    # 1b. Pressurized water hose spray for Fire Rescue
    if not os.path.exists(SPRAY_SOUND):
        rng = random.Random(15)
        n = int(rate * 0.18)
        samples = []
        prev = 0.0
        for i in range(n):
            t = i / rate
            w = rng.uniform(-1.0, 1.0)
            bp = (w - 0.65 * prev) * 0.7
            prev = w
            env = math.sin(min(1.0, t / 0.18) * math.pi)
            samples.append(bp * 0.42 * env)
        _write_wav(SPRAY_SOUND, samples, rate)

    # 1c. Steam hiss + happy pop when a window fire goes out
    if not os.path.exists(EXTINGUISH_SOUND):
        rng = random.Random(19)
        n = int(rate * 0.26)
        samples = []
        for i in range(n):
            t = i / rate
            hiss = rng.uniform(-1.0, 1.0) * 0.45 * math.exp(-t * 14)
            ping = math.sin(2 * math.pi * (520 + 900 * t) * t) * 0.45 * math.exp(-t * 18)
            samples.append(hiss + ping)
        _write_wav(EXTINGUISH_SOUND, samples, rate)


    # 2. Crisp Balloon Pop
    if not os.path.exists(POP_SOUND):
        rng = random.Random(22)
        n = int(rate * 0.12)
        samples = []
        for i in range(n):
            t = i / rate
            burst = rng.uniform(-1.0, 1.0) * 0.9 * math.exp(-t * 140)
            thump = math.sin(2 * math.pi * (280 - 1600 * t) * t) * 0.7 * math.exp(-t * 95)
            samples.append(burst + thump)
        _write_wav(POP_SOUND, samples, rate)

    # 3. Happy Chomping Sound ("nom-nom!")
    if not os.path.exists(CHOMP_SOUND):
        rng = random.Random(33)
        n = int(rate * 0.36)
        samples = [0.0] * n
        for bite_start in (0.0, 0.12, 0.24):
            s_idx = int(rate * bite_start)
            for i in range(s_idx, min(n, s_idx + int(rate * 0.10))):
                dt = (i - s_idx) / rate
                crunch = rng.uniform(-1.0, 1.0) * 0.55 * math.exp(-dt * 45)
                jaw = math.sin(2 * math.pi * (220 - 700 * dt) * dt) * 0.65 * math.exp(-dt * 38)
                samples[i] += crunch + jaw
        _write_wav(CHOMP_SOUND, samples, rate)

    # 4. Bright Reward Chime
    if not os.path.exists(CHIME_SOUND):
        n = int(rate * 0.48)
        samples = [0.0] * n
        for st, freq in ((0.0, 587.33), (0.09, 739.99), (0.18, 880.00)):
            s_idx = int(rate * st)
            for i in range(s_idx, n):
                dt = (i - s_idx) / rate
                samples[i] += math.sin(2 * math.pi * freq * dt) * 0.36 * math.exp(-dt * 8.0)
        _write_wav(CHIME_SOUND, samples, rate)

    # 5. Gentle Blip when picking up a draggable treat
    if not os.path.exists(PICKUP_SOUND):
        n = int(rate * 0.06)
        samples = []
        for i in range(n):
            t = i / rate
            freq = 360 + 2600 * t
            samples.append(math.sin(2 * math.pi * freq * t) * 0.45 * math.exp(-t * 55))
        _write_wav(PICKUP_SOUND, samples, rate)

    # 6. Soft slide-back whistle if dropped before reaching the animal
    if not os.path.exists(SLIDE_SOUND):
        n = int(rate * 0.14)
        samples = []
        for i in range(n):
            t = i / rate
            freq = 520 - 1800 * t
            samples.append(math.sin(2 * math.pi * freq * t) * 0.35 * math.exp(-t * 24))
        _write_wav(SLIDE_SOUND, samples, rate)

def play_sound(sound_file):
    if not os.path.exists(sound_file):
        return
    system = platform.system()
    if system == "Linux":
        subprocess.Popen(["aplay", "-q", sound_file], stderr=subprocess.DEVNULL)
    elif system == "Windows":
        import winsound
        winsound.PlaySound(sound_file, winsound.SND_FILENAME | winsound.SND_ASYNC)
    elif system == "Darwin":
        subprocess.Popen(["afplay", sound_file], stderr=subprocess.DEVNULL)

# --- 32-Bit Compatible Offline Text-to-Speech ---
tts_process = None

def find_tts_engine():
    for cmd in ("espeak-ng", "espeak", "spd-say"):
        if shutil.which(cmd):
            return cmd
    return None

TTS_CMD = find_tts_engine()

def speak_text(phrase):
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
                    [TTS_CMD, "-s", "145", "-p", "60", phrase],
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
                "$s.Rate = 1; "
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
    "stage": 1,               # 1 = Hover Stage, 2 = Balloon Pop (Click), 3 = Feed Animal (Drag)
    "stage1_mode": "fire",    # "peekaboo" or "fire"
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

# --- Shared Vector Animal Drawing Helper ---
def draw_eyes(canvas, cx, cy, r, happy=False):
    outline = "#2b2b2b"
    if happy:
        # Cheerful squinted "^ ^" eyes while chewing/enjoying a snack
        for side in (-1, 1):
            ex = cx + side * r * 0.28
            ey = cy - r * 0.16
            canvas.create_arc(
                ex - r * 0.12, ey - r * 0.08, ex + r * 0.12, ey + r * 0.14,
                start=0, extent=180, style=tk.ARC, outline=outline, width=3
            )
    else:
        canvas.create_oval(cx - r * 0.35, cy - r * 0.24, cx - r * 0.19, cy - r * 0.08, fill=outline)
        canvas.create_oval(cx + r * 0.19, cy - r * 0.24, cx + r * 0.35, cy - r * 0.08, fill=outline)

def draw_cute_animal(canvas, kind, cx, cy, radius, mouth_mode="smile", happy_eyes=False):
    """
    mouth_mode: "smile", "open" (hungry/dragging near), or "chew" (closed/munching)
    """
    r = radius
    outline = "#2b2b2b"

    if kind == "Bunny":
        canvas.create_oval(cx - r * 0.55, cy - r * 1.45, cx - r * 0.18, cy - r * 0.35, fill="#f5f5f5", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.18, cy - r * 1.45, cx + r * 0.55, cy - r * 0.35, fill="#f5f5f5", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.45, cy - r * 1.32, cx - r * 0.28, cy - r * 0.5, fill="#f48fb1", outline="")
        canvas.create_oval(cx + r * 0.28, cy - r * 1.32, cx + r * 0.45, cy - r * 0.5, fill="#f48fb1", outline="")
        canvas.create_oval(cx - r * 0.78, cy - r * 0.65, cx + r * 0.78, cy + r * 0.78, fill="#ffffff", outline=outline, width=3)
        draw_eyes(canvas, cx, cy, r, happy=happy_eyes)
        canvas.create_polygon(cx - r * 0.12, cy + r * 0.05, cx + r * 0.12, cy + r * 0.05, cx, cy + r * 0.2, fill="#ec407a", outline=outline, width=2)

    elif kind == "Frog":
        canvas.create_oval(cx - r * 0.65, cy - r * 0.92, cx - r * 0.18, cy - r * 0.42, fill="#66bb6a", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.18, cy - r * 0.92, cx + r * 0.65, cy - r * 0.42, fill="#66bb6a", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.52, cy - r * 0.8, cx - r * 0.3, cy - r * 0.56, fill="#ffffff", outline="")
        canvas.create_oval(cx + r * 0.3, cy - r * 0.8, cx + r * 0.52, cy - r * 0.56, fill="#ffffff", outline="")
        canvas.create_oval(cx - r * 0.46, cy - r * 0.74, cx - r * 0.35, cy - r * 0.62, fill=outline)
        canvas.create_oval(cx + r * 0.35, cy - r * 0.74, cx + r * 0.46, cy - r * 0.62, fill=outline)
        canvas.create_oval(cx - r * 0.88, cy - r * 0.6, cx + r * 0.88, cy + r * 0.75, fill="#43a047", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.68, cy + r * 0.02, cx - r * 0.42, cy + r * 0.22, fill="#f48fb1", outline="")
        canvas.create_oval(cx + r * 0.42, cy + r * 0.02, cx + r * 0.68, cy + r * 0.22, fill="#f48fb1", outline="")

    elif kind == "Bear":
        canvas.create_oval(cx - r * 0.85, cy - r * 0.92, cx - r * 0.35, cy - r * 0.42, fill="#8d6e63", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.35, cy - r * 0.92, cx + r * 0.85, cy - r * 0.42, fill="#8d6e63", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.8, cy - r * 0.72, cx + r * 0.8, cy + r * 0.8, fill="#8d6e63", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.4, cy - r * 0.05, cx + r * 0.4, cy + r * 0.52, fill="#d7ccc8", outline=outline, width=2)
        draw_eyes(canvas, cx, cy, r, happy=happy_eyes)
        canvas.create_oval(cx - r * 0.14, cy + r * 0.02, cx + r * 0.14, cy + r * 0.2, fill=outline)

    elif kind == "Puppy":
        canvas.create_oval(cx - r * 0.98, cy - r * 0.45, cx - r * 0.52, cy + r * 0.45, fill="#5d4037", outline=outline, width=3)
        canvas.create_oval(cx + r * 0.52, cy - r * 0.45, cx + r * 0.98, cy + r * 0.45, fill="#5d4037", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.76, cy - r * 0.68, cx + r * 0.76, cy + r * 0.76, fill="#d7a86e", outline=outline, width=3)
        draw_eyes(canvas, cx, cy, r, happy=happy_eyes)
        canvas.create_oval(cx - r * 0.16, cy + r * 0.05, cx + r * 0.16, cy + r * 0.26, fill=outline)

    elif kind == "Kitty":
        canvas.create_polygon(cx - r * 0.75, cy - r * 0.15, cx - r * 0.65, cy - r * 0.92, cx - r * 0.15, cy - r * 0.52, fill="#ffb74d", outline=outline, width=3)
        canvas.create_polygon(cx + r * 0.75, cy - r * 0.15, cx + r * 0.65, cy - r * 0.92, cx + r * 0.15, cy - r * 0.52, fill="#ffb74d", outline=outline, width=3)
        canvas.create_oval(cx - r * 0.78, cy - r * 0.64, cx + r * 0.78, cy + r * 0.76, fill="#ffb74d", outline=outline, width=3)
        draw_eyes(canvas, cx, cy, r, happy=happy_eyes)
        canvas.create_polygon(cx - r * 0.12, cy + r * 0.08, cx + r * 0.12, cy + r * 0.08, cx, cy + r * 0.22, fill="#f48fb1", outline=outline, width=2)

    elif kind == "Chick":
        canvas.create_oval(cx - r * 0.72, cy - r * 0.68, cx + r * 0.72, cy + r * 0.75, fill="#fdd835", outline=outline, width=3)
        draw_eyes(canvas, cx, cy, r, happy=happy_eyes)
        canvas.create_polygon(cx - r * 0.18, cy + r * 0.05, cx + r * 0.18, cy + r * 0.05, cx, cy + r * 0.28, fill="#ff8f00", outline=outline, width=2)

    # Rosy happy cheeks during eating celebration
    if happy_eyes and kind != "Frog":
        canvas.create_oval(cx - r * 0.62, cy + r * 0.04, cx - r * 0.36, cy + r * 0.24, fill="#f48fb1", outline="")
        canvas.create_oval(cx + r * 0.36, cy + r * 0.04, cx + r * 0.62, cy + r * 0.24, fill="#f48fb1", outline="")

    # Mouth expression
    if mouth_mode == "open":
        canvas.create_oval(
            cx - r * 0.36, cy + r * 0.18, cx + r * 0.36, cy + r * 0.66,
            fill="#b71c1c", outline=outline, width=3
        )
        canvas.create_arc(
            cx - r * 0.24, cy + r * 0.38, cx + r * 0.24, cy + r * 0.64,
            start=0, extent=180, fill="#f48fb1", outline=""
        )
    elif mouth_mode == "chew":
        # Puffed munching cheeks / chomp line
        canvas.create_line(
            cx - r * 0.32, cy + r * 0.38, cx - r * 0.12, cy + r * 0.30,
            cx, cy + r * 0.42, cx + r * 0.12, cy + r * 0.30, cx + r * 0.32, cy + r * 0.38,
            smooth=True, fill=outline, width=4
        )
    else:
        canvas.create_arc(
            cx - r * 0.28, cy + r * 0.15, cx + r * 0.28, cy + r * 0.52,
            start=200, extent=140, style=tk.ARC, outline=outline, width=3
        )

# --- Stage State & Data ---
bushes = []
fire_windows = []
water_drops = []
steam_puffs = []
hose_target = [512, 300]
spray_sound_cooldown = 0
fire_round_resetting = False
anim_tick_count = 0
balloons = []
confetti_bursts = []
treats = []
yum_particles = []   # Floating crumbs & hearts when Stage 3 animal eats
feeder_animal = {
    "kind": "Bear",
    "cx": 760,
    "cy": 290,
    "r": 95,
    "mouth_open": False,
    "eat_timer": 0,   # > 0 while chewing and bouncing happily
}
dragging_treat = None
drag_offset = (0, 0)
last_hovered_bush = None
hovered_balloon_id = None
sparkle_trail = []

def get_stage_banner():
    s = state["stage"]
    if s == 1:
        mode = state.get("stage1_mode")
        if mode == "fire":
            return "Move the mouse to aim the fire hose at the burning windows!"
        elif mode == "kitchen":
            return "Move the mouse to put out the kitchen fires!"
        return "Move the mouse over the bushes to find hiding animals!"
    elif s == 2:
        return "Point at a balloon and click the left button to pop it!"
    else:
        return "Click a snack to pick it up, then click the animal's mouth!"

# --- Stage Initializers ---
def init_stage_1_peekaboo():
    global bushes, last_hovered_bush
    last_hovered_bush = None
    w = max(800, canvas.winfo_width())
    h = max(460, canvas.winfo_height())

    animals = ["Bunny", "Frog", "Puppy", "Kitty", "Bear", "Chick"]
    random.shuffle(animals)
    bush_colors = ["#43a047", "#2e7d32", "#66bb6a", "#388e3c", "#558b2f", "#00897b"]

    positions = [
        (w * 0.22, h * 0.38),
        (w * 0.50, h * 0.35),
        (w * 0.78, h * 0.38),
        (w * 0.22, h * 0.76),
        (w * 0.50, h * 0.78),
        (w * 0.78, h * 0.76),
    ]
    bushes = []
    for idx, (bx, by) in enumerate(positions):
        bushes.append({
            "id": idx,
            "cx": bx,
            "cy": by,
            "rx": 92,
            "ry": 52,
            "color": bush_colors[idx % len(bush_colors)],
            "animal": animals[idx],
            "revealed": False,
            "pop_progress": 0.0,  # 0.0 = hidden, 1.0 = full face popped up
            "wiggle": 0,
        })

def get_canvas_pointer_xy(w, h):
    """Returns the current mouse cursor position inside canvas coordinates."""
    try:
        px = canvas.winfo_pointerx() - canvas.winfo_rootx()
        py = canvas.winfo_pointery() - canvas.winfo_rooty()
        if 0 <= px <= w and 0 <= py <= h:
            return [float(px), float(py)]
    except Exception:
        pass
    # Safe neutral fallback off to the left away from fires if pointer is outside canvas
    return [w * 0.22, h * 0.45]


def init_stage_1_fire():
    global fire_windows, water_drops, steam_puffs, fire_round_resetting, hose_target
    fire_round_resetting = False
    water_drops = []
    steam_puffs = []
    root.update_idletasks()
    w = max(800, canvas.winfo_width())
    h = max(460, canvas.winfo_height())
    hose_target = get_canvas_pointer_xy(w, h)

    b_left = w * 0.36
    b_right = w * 0.90
    b_top = h * 0.16
    b_bottom = h * 0.88

    cols = [b_left + (b_right - b_left) * f for f in (0.22, 0.50, 0.78)]
    rows = [b_top + (b_bottom - b_top) * f for f in (0.28, 0.64)]

    fire_windows = []
    idx = 0
    for r_i, r_y in enumerate(rows):
        for c_i, c_x in enumerate(cols):
            fire_windows.append({
                "id": idx,
                "row": r_i,
                "col": c_i,
                "cx": c_x,
                "cy": r_y,
                "w": 84,
                "h": 92,
                "fire_hp": 1.0,
                "phase": random.uniform(0, 6.28),
            })
            idx += 1


def init_stage_1_kitchen():
    global fire_windows, water_drops, steam_puffs, fire_round_resetting, hose_target
    fire_round_resetting = False
    water_drops = []
    steam_puffs = []
    root.update_idletasks()
    w = max(800, canvas.winfo_width())
    h = max(460, canvas.winfo_height())
    hose_target = get_canvas_pointer_xy(w, h)

    counter_y = h * 0.62
    floor_y = h * 0.88

    spots = [
        ("cabinet",       w * 0.615, h * 0.30,       88, 66),
        ("cabinet",       w * 0.765, h * 0.30,       88, 66),
        ("lower_cabinet", w * 0.615, h * 0.82,       88, 68),
        ("lower_cabinet", w * 0.765, h * 0.82,       88, 68),
        ("pot",           w * 0.44,  counter_y - 54, 72, 56),
        ("pan",           w * 0.60,  counter_y - 24, 80, 56),
        ("toaster",       w * 0.74,  counter_y - 44, 72, 56),
        ("trash",         w * 0.90,  floor_y - 126,  68, 60),
    ]

    num_fires = random.randint(5, 6)
    burning_indices = set(random.sample(range(len(spots)), num_fires))

    fire_windows = []
    for idx, (kind, cx, cy, fw, fh) in enumerate(spots):
        is_burning = idx in burning_indices
        fire_windows.append({
            "id": idx,
            "kind": kind,
            "cx": cx,
            "cy": cy,
            "w": fw,
            "h": fh,
            "fire_hp": 1.0 if is_burning else 0.0,
            "started_on_fire": is_burning,
            "phase": random.uniform(0, 6.28),
        })


def init_stage_1():
    mode = state.get("stage1_mode")
    if mode == "fire":
        init_stage_1_fire()
    elif mode == "kitchen":
        init_stage_1_kitchen()
    else:
        init_stage_1_peekaboo()


def init_stage_2():
    global balloons, hovered_balloon_id
    hovered_balloon_id = None
    w = max(800, canvas.winfo_width())
    h = max(460, canvas.winfo_height())

    palette = [
        ("#e53935", "#ffcdd2"),
        ("#1e88e5", "#bbdefb"),
        ("#ff8f00", "#ffe0b2"),
        ("#8e24aa", "#e1bee7"),
        ("#43a047", "#c8e6c9"),
        ("#ec407a", "#f8bbd0"),
    ]
    random.shuffle(palette)

    spots = [
        (w * 0.20, h * 0.34),
        (w * 0.50, h * 0.30),
        (w * 0.80, h * 0.34),
        (w * 0.33, h * 0.68),
        (w * 0.67, h * 0.68),
    ]
    balloons = []
    for idx, (bx, by) in enumerate(spots):
        fill_c, hi_c = palette[idx % len(palette)]
        balloons.append({
            "id": idx,
            "cx": bx,
            "cy": by,
            "base_y": by,
            "phase": idx * 1.1,
            "r": 62,
            "fill": fill_c,
            "hi": hi_c,
        })

def init_stage_3():
    global treats, dragging_treat, yum_particles
    dragging_treat = None
    yum_particles = []
    w = max(800, canvas.winfo_width())
    h = max(460, canvas.winfo_height())

    animal_choices = ["Bear", "Frog", "Bunny", "Puppy"]
    next_animal = random.choice([a for a in animal_choices if a != feeder_animal["kind"]])
    feeder_animal["kind"] = next_animal
    feeder_animal["cx"] = w * 0.74
    feeder_animal["cy"] = h * 0.52
    feeder_animal["r"] = 96
    feeder_animal["mouth_open"] = False
    feeder_animal["eat_timer"] = 0

    treat_types = [
        ("Apple", "#e53935"),
        ("Berry", "#8e24aa"),
        ("Carrot", "#fb8c00"),
        ("Cookie", "#a1887f"),
    ]
    y_positions = [h * 0.24, h * 0.43, h * 0.62, h * 0.81]
    treats = []
    for idx, (t_name, t_col) in enumerate(treat_types):
        home_x = w * 0.20
        home_y = y_positions[idx]
        treats.append({
            "id": idx,
            "name": t_name,
            "color": t_col,
            "x": home_x,
            "y": home_y,
            "home_x": home_x,
            "home_y": home_y,
            "r": 36,
            "eaten": False,
        })

# --- Canvas Rendering ---
def draw_treat_item(t):
    x, y, r = t["x"], t["y"], t["r"]
    outline = "#2b2b2b"
    kind = t["name"]

    # Glowing halo ring while this snack is picked up and following the cursor
    if t is dragging_treat:
        pulse = math.sin(anim_tick_count * 0.35) * 4.0
        halo_r = r + 14 + pulse
        canvas.create_oval(
            x - halo_r, y - halo_r, x + halo_r, y + halo_r,
            fill="#fff59d",
            outline="#ffb300",
            width=4,
            dash=(8, 4),
        )

    if kind == "Apple":
        canvas.create_oval(x - r, y - r * 0.85, x + r, y + r * 0.95, fill="#e53935", outline=outline, width=3)
        canvas.create_line(x, y - r * 0.85, x + 4, y - r * 1.2, fill="#5d4037", width=4)
        canvas.create_oval(x + 2, y - r * 1.18, x + r * 0.55, y - r * 0.85, fill="#43a047", outline=outline, width=2)
    elif kind == "Berry":
        for ox, oy in ((-10, -8), (10, -8), (-12, 8), (12, 8), (0, 0), (0, 16)):
            canvas.create_oval(x + ox - 13, y + oy - 13, x + ox + 13, y + oy + 13, fill="#8e24aa", outline=outline, width=2)
    elif kind == "Carrot":
        canvas.create_polygon(x - r * 0.9, y - r * 0.45, x + r * 1.05, y, x - r * 0.9, y + r * 0.45, fill="#fb8c00", outline=outline, width=3)
        canvas.create_line(x - r * 0.9, y, x - r * 1.35, y - 10, fill="#43a047", width=4)
        canvas.create_line(x - r * 0.9, y, x - r * 1.35, y + 10, fill="#43a047", width=4)
    elif kind == "Cookie":
        canvas.create_oval(x - r, y - r, x + r, y + r, fill="#d7a86e", outline=outline, width=3)
        for cx_off, cy_off in ((-12, -10), (10, -12), (-8, 12), (12, 8), (0, 0)):
            canvas.create_oval(x + cx_off - 4, y + cy_off - 4, x + cx_off + 4, y + cy_off + 4, fill="#4e342e", outline="")

def draw_fire_rescue_scene(w, h):
    canvas.create_rectangle(0, 0, w, h * 0.86, fill="#d7ecfb", outline="")
    canvas.create_rectangle(0, h * 0.86, w, h, fill="#546e7a", outline="")
    canvas.create_line(0, h * 0.93, w, h * 0.93, fill="#ffd54f", width=4, dash=(18, 14))

    b_left, b_right = w * 0.36, w * 0.90
    b_top, b_bottom = h * 0.16, h * 0.88

    canvas.create_rectangle(b_left - 14, b_top - 18, b_right + 14, b_top + 4, fill="#8d6e63", outline="#3e2723", width=3)
    canvas.create_rectangle(b_left, b_top, b_right, b_bottom, fill="#d87a56", outline="#3e2723", width=3)
    for by in range(int(b_top + 24), int(b_bottom - 10), 28):
        canvas.create_line(b_left + 8, by, b_right - 8, by, fill="#c46643", width=2)

    for win in fire_windows:
        cx, cy = win["cx"], win["cy"]
        hw, hh = win["w"] * 0.5, win["h"] * 0.5
        hp = win["fire_hp"]

        glass_color = "#fff59d" if hp <= 0 else "#263238"
        canvas.create_rectangle(cx - hw - 5, cy - hh - 5, cx + hw + 5, cy + hh + 5, fill="#efebe9", outline="#3e2723", width=3)
        canvas.create_rectangle(cx - hw, cy - hh, cx + hw, cy + hh, fill=glass_color, outline="#3e2723", width=2)
        canvas.create_line(cx, cy - hh, cx, cy + hh, fill="#5d4037", width=3)
        canvas.create_line(cx - hw, cy, cx + hw, cy, fill="#5d4037", width=3)
        canvas.create_rectangle(cx - hw - 9, cy + hh + 3, cx + hw + 9, cy + hh + 12, fill="#bcaaa4", outline="#3e2723", width=2)

        if hp > 0.0:
            flicker = math.sin(anim_tick_count * 0.45 + win["phase"]) * 6.0
            scale = 0.35 + 0.65 * hp
            fw = hw * 0.95 * scale
            fh = hh * 1.15 * scale
            canvas.create_polygon(
                cx - fw, cy + hh - 2,
                cx - fw * 0.65, cy + hh - fh * 1.15 + flicker,
                cx - fw * 0.15, cy + hh - fh * 0.75,
                cx + flicker * 0.6, cy + hh - fh * 1.45 - flicker,
                cx + fw * 0.3, cy + hh - fh * 0.80,
                cx + fw * 0.72, cy + hh - fh * 1.10 - flicker,
                cx + fw, cy + hh - 2,
                smooth=True, fill="#ff5722", outline="#bf360c", width=2
            )
            canvas.create_polygon(
                cx - fw * 0.55, cy + hh - 2,
                cx - fw * 0.25, cy + hh - fh * 0.85 - flicker * 0.5,
                cx + flicker * 0.4, cy + hh - fh * 1.05 + flicker * 0.5,
                cx + fw * 0.45, cy + hh - fh * 0.75,
                cx + fw * 0.55, cy + hh - 2,
                smooth=True, fill="#ffeb3b", outline=""
            )
        else:
            canvas.create_oval(cx - 18, cy - 18, cx + 18, cy + 18, fill="#43a047", outline="#ffffff", width=2)
            canvas.create_text(cx, cy, text="✓", font=("DejaVu Sans", 16, "bold"), fill="#ffffff")

    tx, ty = w * 0.13, h * 0.77
    canvas.create_rectangle(tx - 85, ty - 42, tx + 35, ty + 28, fill="#e53935", outline="#2b2b2b", width=3)
    canvas.create_rectangle(tx + 35, ty - 58, tx + 92, ty + 28, fill="#d32f2f", outline="#2b2b2b", width=3)
    canvas.create_rectangle(tx + 46, ty - 46, tx + 82, ty - 14, fill="#b3e5fc", outline="#2b2b2b", width=2)
    beacon_col = "#ffeb3b" if (anim_tick_count // 5) % 2 == 0 else "#ff5252"
    canvas.create_oval(tx + 54, ty - 72, tx + 74, ty - 56, fill=beacon_col, outline="#2b2b2b", width=2)
    canvas.create_line(tx - 75, ty - 24, tx + 25, ty - 24, fill="#eceff1", width=4)
    canvas.create_line(tx - 75, ty - 10, tx + 25, ty - 10, fill="#eceff1", width=4)
    for rx in range(int(tx - 65), int(tx + 25), 18):
        canvas.create_line(rx, ty - 24, rx, ty - 10, fill="#eceff1", width=3)
    for wx in (tx - 52, tx + 58):
        canvas.create_oval(wx - 22, ty + 10, wx + 22, ty + 54, fill="#263238", outline="#000000", width=3)
        canvas.create_oval(wx - 9, ty + 23, wx + 9, ty + 41, fill="#cfd8dc", outline="")

    pivot_x, pivot_y = tx + 15, ty - 48
    ang = math.atan2(hose_target[1] - pivot_y, hose_target[0] - pivot_x)
    tip_x = pivot_x + math.cos(ang) * 46
    tip_y = pivot_y + math.sin(ang) * 46

    canvas.create_arc(tx - 35, ty - 62, pivot_x + 10, ty - 20, start=0, extent=180, style=tk.ARC, outline="#37474f", width=8)
    canvas.create_line(pivot_x, pivot_y, tip_x, tip_y, fill="#ffb300", width=12, capstyle=tk.ROUND)
    canvas.create_line(pivot_x, pivot_y, tip_x, tip_y, fill="#ffe082", width=4, capstyle=tk.ROUND)
    canvas.create_line(tip_x, tip_y, hose_target[0], hose_target[1], fill="#4fc3f7", width=8, dash=(14, 8), capstyle=tk.ROUND)

    for drop in water_drops:
        r = drop["r"]
        canvas.create_oval(drop["x"] - r, drop["y"] - r, drop["x"] + r, drop["y"] + r, fill=drop["color"], outline="")
    for sp in steam_puffs:
        r = sp["r"]
        canvas.create_oval(sp["x"] - r, sp["y"] - r, sp["x"] + r, sp["y"] + r, fill="#ffffff", outline="#cfd8dc", width=1)


def draw_kitchen_fire_scene(w, h):
    counter_y = h * 0.62
    floor_y = h * 0.88

    # Shared left/right alignment for cabinets, backsplash, stove, and counter
    kit_left = w * 0.34
    kit_right = w * 0.84
    stove_right = w * 0.54
    cab_top = h * 0.14
    cab_bottom = h * 0.36
    short_cab_bottom = h * 0.25

    # Wall & tiled floor
    canvas.create_rectangle(0, 0, w, floor_y, fill="#fff8e1", outline="")
    canvas.create_rectangle(0, floor_y, w, h, fill="#d7ccc8", outline="#8d6e63", width=2)

    # Backsplash flush with cabinets and counter edges, extending up behind the range hood
    canvas.create_rectangle(kit_left, short_cab_bottom, stove_right, counter_y, fill="#e0f2f1", outline="#b2dfdb", width=2)
    canvas.create_rectangle(stove_right, cab_bottom, kit_right, counter_y, fill="#e0f2f1", outline="#b2dfdb", width=2)

    # Short cabinet over the stove + range hood underneath it
    short_xm = (kit_left + stove_right) * 0.5
    canvas.create_rectangle(kit_left, cab_top, stove_right, short_cab_bottom, fill="#a1887f", outline="#4e342e", width=3)
    canvas.create_line(short_xm, cab_top, short_xm, short_cab_bottom, fill="#4e342e", width=2)
    canvas.create_line(short_xm - 7, short_cab_bottom - 18, short_xm - 7, short_cab_bottom - 7, fill="#3e2723", width=3)
    canvas.create_line(short_xm + 7, short_cab_bottom - 18, short_xm + 7, short_cab_bottom - 7, fill="#3e2723", width=3)

    # Range hood directly below the short cabinet
    canvas.create_polygon(
        kit_left + 10, cab_bottom, stove_right - 10, cab_bottom,
        stove_right - 24, short_cab_bottom, kit_left + 24, short_cab_bottom,
        fill="#cfd8dc", outline="#455a64", width=3
    )

    # Two full-height overhead cabinets spanning stove_right to kit_right
    full_cab_w = (kit_right - stove_right) / 2.0
    for i in range(2):
        x0 = stove_right + i * full_cab_w
        x1 = x0 + full_cab_w
        canvas.create_rectangle(x0, cab_top, x1, cab_bottom, fill="#a1887f", outline="#4e342e", width=3)
        hx = (x1 - 12) if i == 0 else (x0 + 12)
        canvas.create_line(hx, cab_bottom - 26, hx, cab_bottom - 12, fill="#3e2723", width=3)

    # Stove & Countertops (aligned to kit_left..kit_right)
    canvas.create_rectangle(kit_left, counter_y, stove_right, floor_y, fill="#eceff1", outline="#37474f", width=3)
    canvas.create_rectangle(kit_left + 16, counter_y + 28, stove_right - 16, floor_y - 16, fill="#37474f", outline="#263238", width=2)
    canvas.create_line(kit_left + 20, counter_y + 18, stove_right - 20, counter_y + 18, fill="#90a4ae", width=5)

    # Large quilted red oven mitt hanging from the oven handle
    mx, my = stove_right - 34, counter_y + 20
    canvas.create_oval(mx - 4, my - 6, mx + 4, my + 4, outline="#37474f", width=2)
    canvas.create_rectangle(mx - 15, my + 2, mx + 15, my + 16, fill="#ffcdd2", outline="#2b2b2b", width=2)
    canvas.create_oval(mx - 16, my + 10, mx + 16, my + 64, fill="#e53935", outline="#2b2b2b", width=3)
    canvas.create_oval(mx - 26, my + 26, mx - 8, my + 46, fill="#e53935", outline="#2b2b2b", width=3)
    canvas.create_line(mx - 10, my + 24, mx + 10, my + 44, fill="#b71c1c", width=2)
    canvas.create_line(mx + 10, my + 24, mx - 10, my + 44, fill="#b71c1c", width=2)

    # Wooden base cabinets (2 units with top drawers & lower doors)
    canvas.create_rectangle(stove_right, counter_y, kit_right, floor_y, fill="#8d6e63", outline="#4e342e", width=3)
    drawer_bottom = counter_y + 30
    canvas.create_line(stove_right, drawer_bottom, kit_right, drawer_bottom, fill="#4e342e", width=2)

    base_cab_w = (kit_right - stove_right) / 2.0
    for i in range(2):
        bx0 = stove_right + i * base_cab_w
        bx1 = bx0 + base_cab_w
        bxm = (bx0 + bx1) * 0.5
        if i > 0:
            canvas.create_line(bx0, counter_y, bx0, floor_y, fill="#4e342e", width=3)
        canvas.create_line(bxm - 12, (counter_y + 6 + drawer_bottom) * 0.5, bxm + 12, (counter_y + 6 + drawer_bottom) * 0.5, fill="#3e2723", width=3)
        canvas.create_line(bxm, drawer_bottom, bxm, floor_y, fill="#4e342e", width=2)
        canvas.create_line(bxm - 7, drawer_bottom + 14, bxm - 7, drawer_bottom + 28, fill="#3e2723", width=3)
        canvas.create_line(bxm + 7, drawer_bottom + 14, bxm + 7, drawer_bottom + 28, fill="#3e2723", width=3)

    # Countertop slab
    canvas.create_rectangle(kit_left - 4, counter_y - 6, kit_right + 4, counter_y + 6, fill="#607d8b", outline="#263238", width=2)

    # Draw each appliance/hotspot & its fire
    for win in fire_windows:
        cx, cy = win["cx"], win["cy"]
        hw, hh = win["w"] * 0.5, win["h"] * 0.5
        hp = win["fire_hp"]
        kind = win.get("kind", "pot")

        if kind == "cabinet" and hp > 0.0:
            x0 = cx - full_cab_w * 0.5
            x1 = cx + full_cab_w * 0.5

            canvas.create_rectangle(x0 + 4, cab_top + 4, x1 - 4, cab_bottom - 4, fill="#261612", outline="#3e2723", width=2)
            canvas.create_line(x0 + 4, (cab_top + cab_bottom) * 0.5, x1 - 4, (cab_top + cab_bottom) * 0.5, fill="#5d4037", width=3)

            door_w = full_cab_w * 0.36
            if cx < (stove_right + kit_right) * 0.5:
                canvas.create_polygon(
                    x0, cab_top, x0 - door_w, cab_top - 6,
                    x0 - door_w, cab_bottom + 6, x0, cab_bottom,
                    fill="#8d6e63", outline="#3e2723", width=2
                )
            else:
                canvas.create_polygon(
                    x1, cab_top, x1 + door_w, cab_top - 6,
                    x1 + door_w, cab_bottom + 6, x1, cab_bottom,
                    fill="#8d6e63", outline="#3e2723", width=2
                )
        elif kind == "lower_cabinet" and hp > 0.0:
            x0 = cx - base_cab_w * 0.5
            x1 = cx + base_cab_w * 0.5
            ly0 = drawer_bottom + 2
            ly1 = floor_y - 4

            canvas.create_rectangle(x0 + 4, ly0, x1 - 4, ly1, fill="#261612", outline="#3e2723", width=2)
            canvas.create_line(x0 + 4, (ly0 + ly1) * 0.5, x1 - 4, (ly0 + ly1) * 0.5, fill="#5d4037", width=3)

            door_w = base_cab_w * 0.36
            if cx < (stove_right + kit_right) * 0.5:
                canvas.create_polygon(
                    x0, ly0, x0 - door_w, ly0 - 5,
                    x0 - door_w, ly1 + 5, x0, ly1,
                    fill="#8d6e63", outline="#3e2723", width=2
                )
            else:
                canvas.create_polygon(
                    x1, ly0, x1 + door_w, ly0 - 5,
                    x1 + door_w, ly1 + 5, x1, ly1,
                    fill="#8d6e63", outline="#3e2723", width=2
                )
        elif kind == "pot":
            pot_top = counter_y - 38
            canvas.create_rectangle(cx - 28, pot_top, cx + 28, counter_y - 6, fill="#78909c", outline="#263238", width=3)
            canvas.create_line(cx - 38, pot_top + 10, cx - 28, pot_top + 10, fill="#263238", width=4)
            canvas.create_line(cx + 28, pot_top + 10, cx + 38, pot_top + 10, fill="#263238", width=4)
        elif kind == "pan":
            canvas.create_rectangle(cx - 24, cy + 6, cx + 24, counter_y - 6, fill="#455a64", outline="#263238", width=3)
            canvas.create_line(cx + 24, cy + 9, cx + 48, cy + 3, fill="#263238", width=5)
        elif kind == "toaster":
            toaster_top = counter_y - 32
            canvas.create_rectangle(cx - 16, toaster_top - 10, cx - 3, toaster_top + 8, fill="#d7a86e", outline="#5d4037", width=2)
            canvas.create_rectangle(cx + 3, toaster_top - 10, cx + 16, toaster_top + 8, fill="#d7a86e", outline="#5d4037", width=2)
            canvas.create_rectangle(cx - 22, toaster_top, cx + 22, counter_y - 6, fill="#b0bec5", outline="#263238", width=3)
            canvas.create_line(cx + 22, toaster_top + 10, cx + 28, toaster_top + 10, fill="#263238", width=4)
        elif kind == "trash":
            trash_top = floor_y - 104
            canvas.create_polygon(
                cx - 28, trash_top, cx + 28, trash_top,
                cx + 21, floor_y, cx - 21, floor_y,
                fill="#90a4ae", outline="#37474f", width=3
            )
            canvas.create_line(cx - 11, trash_top + 10, cx - 8, floor_y - 8, fill="#546e7a", width=2)
            canvas.create_line(cx + 11, trash_top + 10, cx + 8, floor_y - 8, fill="#546e7a", width=2)


        if hp > 0.0:
            flicker = math.sin(anim_tick_count * 0.45 + win["phase"]) * 6.0
            scale = 0.35 + 0.65 * hp
            fw = hw * 0.88 * scale
            fh = hh * 1.15 * scale
            if kind == "cabinet":
                base_y = cab_bottom - 6
            elif kind == "lower_cabinet":
                base_y = floor_y - 6
            elif kind == "pot":
                base_y = counter_y - 36
                fw *= 0.82
            elif kind == "toaster":
                base_y = counter_y - 30
                fw *= 0.72
            elif kind == "trash":
                base_y = floor_y - 102
                fw *= 0.80
            else:
                base_y = cy + hh * 0.35

            canvas.create_polygon(
                cx - fw, base_y,
                cx - fw * 0.65, base_y - fh * 1.15 + flicker,
                cx - fw * 0.15, base_y - fh * 0.75,
                cx + flicker * 0.6, base_y - fh * 1.45 - flicker,
                cx + fw * 0.3, base_y - fh * 0.80,
                cx + fw * 0.72, base_y - fh * 1.10 - flicker,
                cx + fw, base_y,
                smooth=True, fill="#ff5722", outline="#bf360c", width=2
            )
            canvas.create_polygon(
                cx - fw * 0.55, base_y,
                cx - fw * 0.25, base_y - fh * 0.85 - flicker * 0.5,
                cx + flicker * 0.4, base_y - fh * 1.05 + flicker * 0.5,
                cx + fw * 0.45, base_y - fh * 0.75,
                cx + fw * 0.55, base_y,
                smooth=True, fill="#ffeb3b", outline=""
            )
        elif win.get("started_on_fire", True):
            canvas.create_oval(cx - 16, cy - 16, cx + 16, cy + 16, fill="#43a047", outline="#ffffff", width=2)
            canvas.create_text(cx, cy, text="\u2713", font=("DejaVu Sans", 15, "bold"), fill="#ffffff")

    # Fire Extinguisher & Hose Nozzle on the left
    tx, ty = w * 0.13, h * 0.77
    canvas.create_rectangle(tx - 16, ty - 42, tx + 24, ty + 46, fill="#e53935", outline="#2b2b2b", width=3)
    canvas.create_oval(tx - 16, ty - 54, tx + 24, ty - 30, fill="#e53935", outline="#2b2b2b", width=3)
    canvas.create_rectangle(tx - 6, ty - 20, tx + 14, ty + 14, fill="#fff9c4", outline="#2b2b2b", width=2)

    pivot_x, pivot_y = tx + 15, ty - 48
    ang = math.atan2(hose_target[1] - pivot_y, hose_target[0] - pivot_x)
    tip_x = pivot_x + math.cos(ang) * 46
    tip_y = pivot_y + math.sin(ang) * 46

    canvas.create_line(pivot_x, pivot_y, tip_x, tip_y, fill="#263238", width=10, capstyle=tk.ROUND)
    canvas.create_line(tip_x, tip_y, hose_target[0], hose_target[1], fill="#4fc3f7", width=8, dash=(14, 8), capstyle=tk.ROUND)

    for drop in water_drops:
        r = drop["r"]
        canvas.create_oval(drop["x"] - r, drop["y"] - r, drop["x"] + r, drop["y"] + r, fill=drop["color"], outline="")
    for sp in steam_puffs:
        r = sp["r"]
        canvas.create_oval(sp["x"] - r, sp["y"] - r, sp["x"] + r, sp["y"] + r, fill="#ffffff", outline="#cfd8dc", width=1)



def render_scene():
    canvas.delete("all")
    w = canvas.winfo_width()
    h = canvas.winfo_height()
    if w < 50 or h < 50:
        return

    stage = state["stage"]

    if stage == 1:
        mode = state.get("stage1_mode")
        if mode == "fire":
            draw_fire_rescue_scene(w, h)
        elif mode == "kitchen":
            draw_kitchen_fire_scene(w, h)
        else:
            canvas.create_rectangle(0, 0, w, h, fill="#e8f5e9", outline="")
            canvas.create_oval(-80, h * 0.65, w + 80, h * 1.35, fill="#c8e6c9", outline="")
    elif stage == 2:
        canvas.create_rectangle(0, 0, w, h, fill="#e3f2fd", outline="")
        for cx, cy in ((w * 0.18, 95), (w * 0.82, 110)):
            canvas.create_oval(cx - 55, cy - 22, cx + 55, cy + 22, fill="#ffffff", outline="")
            canvas.create_oval(cx - 30, cy - 35, cx + 30, cy + 15, fill="#ffffff", outline="")
    else:
        canvas.create_rectangle(0, 0, w, h, fill="#fdf6e3", outline="")
        canvas.create_rectangle(
            24, 62, w * 0.36, h - 20,
            fill="#f4ebd0", outline="#c5b89a", width=2, dash=(5, 4)
        )
        canvas.create_text(
            w * 0.19, 80,
            text="Click a Snack →",
            font=(ui_font_family, 13, "bold"),
            fill="#7a6a4f",
        )

    banner_text = get_stage_banner()
    canvas.create_text(
        w // 2, 26,
        text=banner_text,
        font=(ui_font_family, 15, "bold"),
        fill="#3b3222",
    )

    # --- Stage 1 Rendering (Full face pops high above the bush!) ---
    if stage == 1 and state.get("stage1_mode") == "peekaboo":
        for b in bushes:
            wiggle_x = math.sin(b["wiggle"] * 1.6) * 8 if b["wiggle"] > 0 else 0
            cx = b["cx"] + wiggle_x
            cy = b["cy"]
            rx, ry = b["rx"], b["ry"]

            if b["pop_progress"] > 0.0:
                # Rise from behind the bush (cy - 10) up to full head & smile clearance (cy - 70)
                animal_y = cy - 10 - (60 * b["pop_progress"])
                draw_cute_animal(canvas, b["animal"], cx, animal_y, 46, mouth_mode="smile", happy_eyes=False)

            # Leafy bush foreground
            canvas.create_oval(cx - rx, cy - ry * 0.65, cx - rx * 0.15, cy + ry * 0.78, fill=b["color"], outline="#1b5e20", width=3)
            canvas.create_oval(cx + rx * 0.15, cy - ry * 0.65, cx + rx, cy + ry * 0.78, fill=b["color"], outline="#1b5e20", width=3)
            canvas.create_oval(cx - rx * 0.65, cy - ry * 0.9, cx + rx * 0.65, cy + ry * 0.82, fill=b["color"], outline="#1b5e20", width=3)

            if b["revealed"]:
                canvas.create_text(
                    cx, cy + ry * 0.22,
                    text=b["animal"],
                    font=(ui_font_family, 14, "bold"),
                    fill="#ffffff",
                )

    # --- Stage 2 Rendering ---
    elif stage == 2:
        for bal in balloons:
            bx, by, r = bal["cx"], bal["cy"], bal["r"]
            canvas.create_line(
                bx, by + r, bx - 6, by + r + 35, bx + 6, by + r + 70,
                smooth=True, fill="#6d5d46", width=3
            )
            if bal["id"] == hovered_balloon_id:
                canvas.create_oval(
                    bx - r - 10, by - r * 1.12 - 10, bx + r + 10, by + r * 1.12 + 10,
                    outline="#ffb300", width=5, dash=(6, 4)
                )
            canvas.create_oval(
                bx - r, by - r * 1.12, bx + r, by + r * 1.12,
                fill=bal["fill"], outline="#2b2b2b", width=3
            )
            canvas.create_oval(
                bx - r * 0.55, by - r * 0.65, bx - r * 0.22, by - r * 0.22,
                fill=bal["hi"], outline=""
            )
            canvas.create_polygon(
                bx - 8, by + r * 1.12, bx + 8, by + r * 1.12, bx, by + r * 1.24,
                fill=bal["fill"], outline="#2b2b2b", width=2
            )

        for cf in confetti_bursts:
            canvas.create_text(
                cf["x"], cf["y"],
                text="★",
                font=("DejaVu Sans", 22, "bold"),
                fill=cf["color"],
            )

    # --- Stage 3 Rendering (Happy bounce + chewing animation when fed!) ---
    elif stage == 3:
        ax = feeder_animal["cx"]
        base_ay = feeder_animal["cy"]
        ar = feeder_animal["r"]
        eat_t = feeder_animal["eat_timer"]

        # Shadow mat stays grounded while the animal bounces happily
        canvas.create_oval(
            ax - ar * 1.35, base_ay + ar * 0.55, ax + ar * 1.35, base_ay + ar * 1.15,
            fill="#e8dcc0", outline="#c5b89a", width=2
        )

        bounce_y = 0.0
        wobble_x = 0.0
        mouth_mode = "open" if feeder_animal["mouth_open"] else "smile"
        happy_eyes = False

        if eat_t > 0:
            # 3 cheerful hops + alternating open/chew jaw motion
            bounce_y = -abs(math.sin(eat_t * 0.45)) * 26.0
            wobble_x = math.sin(eat_t * 0.9) * 5.0
            mouth_mode = "chew" if (eat_t // 3) % 2 == 0 else "open"
            happy_eyes = True

        draw_cute_animal(
            canvas,
            feeder_animal["kind"],
            ax + wobble_x,
            base_ay + bounce_y,
            ar,
            mouth_mode=mouth_mode,
            happy_eyes=happy_eyes,
        )

        # Floating "Yum!" hearts & crumbs around the animal while eating
        for yp in yum_particles:
            canvas.create_text(
                yp["x"], yp["y"],
                text=yp["char"],
                font=("DejaVu Sans", 20, "bold"),
                fill=yp["color"],
            )

        label_text = f"Yum! Happy {feeder_animal['kind']}!" if eat_t > 0 else f"Hungry {feeder_animal['kind']}"
        canvas.create_text(
            ax, base_ay + ar * 1.32,
            text=label_text,
            font=(ui_font_family, 18, "bold"),
            fill="#2e7d32" if eat_t > 0 else "#4a4031",
        )

        for t in treats:
            if not t["eaten"] and t is not dragging_treat:
                draw_treat_item(t)
        if dragging_treat is not None and not dragging_treat["eaten"]:
            draw_treat_item(dragging_treat)

    # --- Cursor Sparkle Trail (All Stages) ---
    for sx, sy, scol, life in sparkle_trail:
        rad = max(2, int(life * 0.7))
        canvas.create_oval(sx - rad, sy - rad, sx + rad, sy + rad, fill=scol, outline="")

# --- Animation Loop ---
def animation_tick():
    global anim_tick_count, spray_sound_cooldown, fire_round_resetting
    anim_tick_count += 1
    for i in range(len(sparkle_trail) - 1, -1, -1):
        sx, sy, scol, life = sparkle_trail[i]
        if life <= 1:
            sparkle_trail.pop(i)
        else:
            sparkle_trail[i] = (sx, sy, scol, life - 1)

    if state["stage"] == 1:
        if state.get("stage1_mode") in ("fire", "kitchen"):
            w = max(800, canvas.winfo_width())
            h = max(460, canvas.winfo_height())
            pivot_x, pivot_y = w * 0.13 + 15, h * 0.77 - 48
            ang = math.atan2(hose_target[1] - pivot_y, hose_target[0] - pivot_x)
            tip_x = pivot_x + math.cos(ang) * 46
            tip_y = pivot_y + math.sin(ang) * 46

            for _ in range(2):
                spread = random.uniform(-0.08, 0.08)
                spd = random.uniform(16, 24)
                water_drops.append({
                    "x": tip_x, "y": tip_y,
                    "vx": math.cos(ang + spread) * spd,
                    "vy": math.sin(ang + spread) * spd,
                    "r": random.uniform(4, 7),
                    "color": random.choice(["#29b6f6", "#81d4fa", "#e1f5fe"]),
                    "life": 28,
                })

            for i in range(len(water_drops) - 1, -1, -1):
                d = water_drops[i]
                d["x"] += d["vx"]
                d["y"] += d["vy"]
                d["vy"] += 0.35
                d["life"] -= 1
                if d["life"] <= 0 or math.hypot(d["x"] - hose_target[0], d["y"] - hose_target[1]) < 22:
                    water_drops.pop(i)

            if spray_sound_cooldown > 0:
                spray_sound_cooldown -= 1

            spraying_fire = False
            for win in fire_windows:
                if win["fire_hp"] > 0.0:
                    if abs(hose_target[0] - win["cx"]) <= win["w"] * 0.65 and abs(hose_target[1] - win["cy"]) <= win["h"] * 0.65:
                        spraying_fire = True
                        win["fire_hp"] = max(0.0, win["fire_hp"] - 0.055)
                        steam_puffs.append({
                            "x": win["cx"] + random.uniform(-24, 24),
                            "y": win["cy"] + random.uniform(-15, 15),
                            "vx": random.uniform(-0.8, 0.8),
                            "vy": random.uniform(-2.6, -1.2),
                            "r": random.uniform(7, 13),
                            "life": 16,
                        })
                        if win["fire_hp"] == 0.0:
                            play_sound(EXTINGUISH_SOUND)
                            if sum(1 for item in fire_windows if item["fire_hp"] > 0.0) > 0:
                                speak_text("Fire out!")

            if spraying_fire and spray_sound_cooldown == 0:
                play_sound(SPRAY_SOUND)
                spray_sound_cooldown = 6

            for i in range(len(steam_puffs) - 1, -1, -1):
                sp = steam_puffs[i]
                sp["x"] += sp["vx"]
                sp["y"] += sp["vy"]
                sp["r"] += 0.35
                sp["life"] -= 1
                if sp["life"] <= 0:
                    steam_puffs.pop(i)

            if not fire_round_resetting and all(item["fire_hp"] <= 0.0 for item in fire_windows):
                fire_round_resetting = True
                play_sound(CHIME_SOUND)
                speak_text("Great job firefighter! You put the fires out!")
                root.after(600, wait_for_fire_voice_and_reset)

        else:
            for b in bushes:
                if b["wiggle"] > 0:
                    b["wiggle"] -= 1
                if b["revealed"] and b["pop_progress"] < 1.0:
                    b["pop_progress"] = min(1.0, b["pop_progress"] + 0.18)

    elif state["stage"] == 2:
        for bal in balloons:
            bal["phase"] += 0.08
            bal["cy"] = bal["base_y"] + math.sin(bal["phase"]) * 8.0

        for i in range(len(confetti_bursts) - 1, -1, -1):
            cf = confetti_bursts[i]
            cf["x"] += cf["vx"]
            cf["y"] += cf["vy"]
            cf["vy"] += 0.6
            cf["life"] -= 1
            if cf["life"] <= 0:
                confetti_bursts.pop(i)

    elif state["stage"] == 3:
        if feeder_animal["eat_timer"] > 0:
            feeder_animal["eat_timer"] -= 1

        for i in range(len(yum_particles) - 1, -1, -1):
            yp = yum_particles[i]
            yp["x"] += yp["vx"]
            yp["y"] += yp["vy"]
            yp["vy"] += 0.25
            yp["life"] -= 1
            if yp["life"] <= 0:
                yum_particles.pop(i)

    render_scene()
    root.after(40, animation_tick)

# --- Mouse Event Handlers ---
TRAIL_COLORS = ["#ff8f00", "#1e88e5", "#43a047", "#e53935", "#8e24aa"]

def on_mouse_move(event):
    x, y = event.x, event.y
    hose_target[0] = x
    hose_target[1] = y
    global last_hovered_bush, hovered_balloon_id
    x, y = event.x, event.y

    if not sparkle_trail or math.hypot(x - sparkle_trail[-1][0], y - sparkle_trail[-1][1]) > 10:
        sparkle_trail.append((x, y, random.choice(TRAIL_COLORS), 10))
        if len(sparkle_trail) > 18:
            sparkle_trail.pop(0)

    stage = state["stage"]

    if stage == 1 and state.get("stage1_mode") == "peekaboo":
        hit_bush = None
        for b in bushes:
            if abs(x - b["cx"]) <= b["rx"] * 1.05 and abs(y - b["cy"]) <= b["ry"] * 1.15:
                hit_bush = b
                break

        if hit_bush is not None and hit_bush["id"] != last_hovered_bush:
            last_hovered_bush = hit_bush["id"]
            hit_bush["wiggle"] = 10
            was_hidden = not hit_bush["revealed"]
            hit_bush["revealed"] = True
            play_sound(RUSTLE_SOUND)
            if was_hidden:
                speak_text(f"Peek-a-boo! {hit_bush['animal']}!")
            else:
                speak_text(hit_bush["animal"])

            if all(item["revealed"] for item in bushes):
                root.after(1800, reset_peekaboo_round)
        elif hit_bush is None:
            last_hovered_bush = None

    elif stage == 2:
        hovered_balloon_id = None
        for bal in balloons:
            if math.hypot(x - bal["cx"], y - bal["cy"]) <= bal["r"] * 1.25:
                hovered_balloon_id = bal["id"]
                break
    elif stage == 3 and dragging_treat is not None:
        dragging_treat["x"] = x + drag_offset[0]
        dragging_treat["y"] = y + drag_offset[1]
        dist = math.hypot(dragging_treat["x"] - feeder_animal["cx"], dragging_treat["y"] - feeder_animal["cy"])
        feeder_animal["mouth_open"] = dist <= feeder_animal["r"] * 1.45


def reset_peekaboo_round():
    if state["stage"] == 1:
        play_sound(CHIME_SOUND)
        speak_text("You found everyone! Let's play again!")
        init_stage_1()

def wait_for_fire_voice_and_reset():
    mode = state.get("stage1_mode")
    if state["stage"] != 1 or mode not in ("fire", "kitchen"):
        return
    if tts_process is not None and tts_process.poll() is None:
        root.after(200, wait_for_fire_voice_and_reset)
    else:
        root.after(800, init_stage_1)

def release_carried_treat():
    global dragging_treat
    if dragging_treat is None:
        return

    t = dragging_treat
    dragging_treat = None
    feeder_animal["mouth_open"] = False

    dist = math.hypot(t["x"] - feeder_animal["cx"], t["y"] - feeder_animal["cy"])
    if dist <= feeder_animal["r"] * 1.35:
        t["eaten"] = True
        feeder_animal["eat_timer"] = 24
        play_sound(CHOMP_SOUND)

        ax, ay = feeder_animal["cx"], feeder_animal["cy"]
        for idx in range(7):
            ang = random.uniform(-math.pi * 0.85, -math.pi * 0.15)
            spd = random.uniform(2.5, 6.5)
            yum_particles.append({
                "x": ax + random.uniform(-25, 25),
                "y": ay + 15,
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd - 2.0,
                "char": "♥" if idx % 2 == 0 else "●",
                "color": "#e91e63" if idx % 2 == 0 else t["color"],
                "life": 22,
            })

        if all(item["eaten"] for item in treats):
            play_sound(CHIME_SOUND)
            speak_text(f"Yum! The {feeder_animal['kind']} is full!")
            root.after(1650, init_stage_3)
        else:
            speak_text("Yum!")
    else:
        t["x"] = t["home_x"]
        t["y"] = t["home_y"]
        play_sound(SLIDE_SOUND)

def on_mouse_down(event):
    global dragging_treat, drag_offset
    x, y = event.x, event.y
    stage = state["stage"]

    if stage == 2:
        for i in range(len(balloons) - 1, -1, -1):
            bal = balloons[i]
            if math.hypot(x - bal["cx"], y - bal["cy"]) <= bal["r"] * 1.3:
                popped = balloons.pop(i)
                play_sound(POP_SOUND)
                for _ in range(10):
                    ang = random.uniform(0, 2 * math.pi)
                    spd = random.uniform(3, 9)
                    confetti_bursts.append({
                        "x": popped["cx"],
                        "y": popped["cy"],
                        "vx": math.cos(ang) * spd,
                        "vy": math.sin(ang) * spd - 3,
                        "color": random.choice(TRAIL_COLORS),
                        "life": 16,
                    })
                if not balloons:
                    play_sound(CHIME_SOUND)
                    speak_text("Pop! All gone! More balloons!")
                    root.after(900, init_stage_2)
                else:
                    speak_text("Pop!")
                break

    elif stage == 3:
        if dragging_treat is not None:
            # If they clicked a different uneaten snack in the tray, swap to it
            clicked_other = None
            for t in reversed(treats):
                if not t["eaten"] and t is not dragging_treat and math.hypot(x - t["x"], y - t["y"]) <= t["r"] * 1.45:
                    clicked_other = t
                    break
            if clicked_other is not None:
                dragging_treat["x"] = dragging_treat["home_x"]
                dragging_treat["y"] = dragging_treat["home_y"]
                dragging_treat = clicked_other
                drag_offset = (clicked_other["x"] - x, clicked_other["y"] - y)
                feeder_animal["mouth_open"] = False
                play_sound(PICKUP_SOUND)
            else:
                release_carried_treat()
            return

        for t in reversed(treats):
            if not t["eaten"] and math.hypot(x - t["x"], y - t["y"]) <= t["r"] * 1.45:
                dragging_treat = t
                drag_offset = (t["x"] - x, t["y"] - y)
                play_sound(PICKUP_SOUND)
                break


def on_mouse_drag(event):
    if state["stage"] != 3 or dragging_treat is None:
        return
    x, y = event.x, event.y
    dragging_treat["x"] = x + drag_offset[0]
    dragging_treat["y"] = y + drag_offset[1]

    dist = math.hypot(dragging_treat["x"] - feeder_animal["cx"], dragging_treat["y"] - feeder_animal["cy"])
    feeder_animal["mouth_open"] = dist <= feeder_animal["r"] * 1.45

def on_mouse_up(event):
    global dragging_treat
    if state["stage"] != 3 or dragging_treat is None:
        return

    t = dragging_treat
    dragging_treat = None
    feeder_animal["mouth_open"] = False

    dist = math.hypot(t["x"] - feeder_animal["cx"], t["y"] - feeder_animal["cy"])
    if dist <= feeder_animal["r"] * 1.35:
        t["eaten"] = True
        feeder_animal["eat_timer"] = 24  # Triggers chewing + happy bounce animation
        play_sound(CHOMP_SOUND)

        # Spawn happy hearts & treat crumbs around the animal's mouth
        ax, ay = feeder_animal["cx"], feeder_animal["cy"]
        for idx in range(7):
            ang = random.uniform(-math.pi * 0.85, -math.pi * 0.15)
            spd = random.uniform(2.5, 6.5)
            yum_particles.append({
                "x": ax + random.uniform(-25, 25),
                "y": ay + 15,
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd - 2.0,
                "char": "♥" if idx % 2 == 0 else "●",
                "color": "#e91e63" if idx % 2 == 0 else t["color"],
                "life": 22,
            })

        if all(item["eaten"] for item in treats):
            play_sound(CHIME_SOUND)
            speak_text(f"Yum! The {feeder_animal['kind']} is full!")
            root.after(1650, init_stage_3)
        else:
            speak_text("Yum!")
    else:
        t["x"] = t["home_x"]
        t["y"] = t["home_y"]
        play_sound(SLIDE_SOUND)

# --- Top Bar Controls ---
def select_stage(stage_num):
    state["stage"] = stage_num
    save_settings()
    apply_stage_ui()

    if stage_num == 1:
        init_stage_1()
        mode = state.get("stage1_mode")
        if mode == "fire":
            speak_text("Fire Rescue! Move the mouse to aim the water hose!")
        elif mode == "kitchen":
            speak_text("Kitchen Fire! Put out the fires on the stove and counter!")
        else:
            speak_text("Garden Peek-a-Boo! Move the mouse over the bushes!")
    elif stage_num == 2:
        init_stage_2()
        speak_text("Balloon Pop! Click the balloons!")
    elif stage_num == 3:
        init_stage_3()
        speak_text(f"Feed the {feeder_animal['kind']}! Click a snack, then click its mouth!")

def toggle_stage1_mode():
    current = state.get("stage1_mode", "fire")
    if current == "fire":
        state["stage1_mode"] = "kitchen"
    elif current == "kitchen":
        state["stage1_mode"] = "peekaboo"
    else:
        state["stage1_mode"] = "fire"

    state["stage"] = 1
    save_settings()
    apply_stage_ui()
    init_stage_1()

    mode = state["stage1_mode"]
    if mode == "fire":
        speak_text("Fire Rescue! Aim the water hose at the fires!")
    elif mode == "kitchen":
        speak_text("Kitchen Fire! Put out the fires in the kitchen!")
    else:
        speak_text("Garden Peek-a-Boo! Move the mouse over the bushes!")

def apply_stage_ui():
    s = state["stage"]
    mode = state.get("stage1_mode", "fire")

    if mode == "fire":
        s1_text, s1_col = "1. Fire Rescue", "#d84315"
        next_text, next_col = "Next: Kitchen Fire", "#ef6c00"
    elif mode == "kitchen":
        s1_text, s1_col = "1. Kitchen Fire", "#ef6c00"
        next_text, next_col = "Next: Peek-a-Boo", "#2e7d32"
    else:
        s1_text, s1_col = "1. Peek-a-Boo", "#2e7d32"
        next_text, next_col = "Next: Fire Rescue", "#d84315"

    s1_btn.config(text=s1_text, bg=s1_col if s == 1 else "#8d826c")
    mode_btn.config(text=next_text, bg=next_col)
    s2_btn.config(bg="#1565c0" if s == 2 else "#8d826c")
    s3_btn.config(bg="#ef6c00" if s == 3 else "#8d826c")

def toggle_voice():
    state["voice_on"] = not state["voice_on"]
    save_settings()
    apply_voice_ui()
    play_sound(PICKUP_SOUND)
    if state["voice_on"]:
        speak_text("Voice on")

def apply_voice_ui():
    if state["voice_on"]:
        voice_btn.config(text="Voice: ON", bg="#00897b")
    else:
        voice_btn.config(text="Voice: OFF", bg="#8d826c")

def quit_app():
    save_settings()
    root.destroy()

# --- Generate Audio on First Run ---
generate_mouse_sounds()

# --- Main Window Setup (1024x600 Fullscreen) ---
root = tk.Tk()
root.title("Kid Mouse Trainer")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg="#e8dec5")

ui_font_family = "DejaVu Sans" if "DejaVu Sans" in tkfont.families() else "Helvetica"

# Top Control Bar
top_bar = tk.Frame(root, bg="#dfd3b8", pady=7)
top_bar.pack(fill=tk.X)

btn_style = {"font": (ui_font_family, 11, "bold"), "fg": "white", "padx": 11, "pady": 4, "bd": 0}

s1_btn = tk.Button(top_bar, text="1. Peek-a-Boo", command=lambda: select_stage(1), **btn_style)
s1_btn.pack(side=tk.LEFT, padx=(10, 4))
mode_btn = tk.Button(top_bar, text="Switch: Peek-a-Boo", command=toggle_stage1_mode, **btn_style)
mode_btn.pack(side=tk.LEFT, padx=(0, 8))

s2_btn = tk.Button(top_bar, text="2. Balloon Pop", command=lambda: select_stage(2), **btn_style)
s2_btn.pack(side=tk.LEFT, padx=4)

s3_btn = tk.Button(top_bar, text="3. Feed Animal", command=lambda: select_stage(3), **btn_style)
s3_btn.pack(side=tk.LEFT, padx=4)

voice_btn = tk.Button(top_bar, text="Voice: ON", command=toggle_voice, **btn_style)
voice_btn.pack(side=tk.LEFT, padx=14)

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", **btn_style).pack(side=tk.RIGHT, padx=10)

# Play Canvas
play_frame = tk.Frame(root, bg="#c5b89a", padx=2, pady=2)
play_frame.pack(expand=True, fill=tk.BOTH, padx=12, pady=10)

canvas = tk.Canvas(play_frame, bg="#fdf6e3", highlightthickness=0, cursor="hand2")
canvas.pack(expand=True, fill=tk.BOTH)

canvas.bind("<Motion>", on_mouse_move)
canvas.bind("<ButtonPress-1>", on_mouse_down)

def on_startup():
    apply_voice_ui()
    apply_stage_ui()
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
