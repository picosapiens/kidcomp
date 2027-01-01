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
import tkinter.filedialog as filedialog
from PIL import Image, ImageDraw, ImageFont, ImageTk

# --- Paths & Configuration ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE_DIR, "sounds_xylo")
SETTINGS_FILE = os.path.join(BASE_DIR, "xylo_settings.json")
EXPORT_DIR = os.path.join(BASE_DIR, "xylo_cards")
os.makedirs(EXPORT_DIR, exist_ok=True)

os.makedirs(SOUND_DIR, exist_ok=True)

# C-Major Diatonic Scale (8 notes matching Magic Touch Piano: C4 D4 E4 F4 G4 A4 B4 C5)
NOTES = [
    {"id": 0, "name": "C",  "icon": "\u2605", "freq": 261.63, "color": "#e53935", "hi": "#ff8a80", "key": "1", "alt": "a"},
    {"id": 1, "name": "D",  "icon": "\u25b2", "freq": 293.66, "color": "#fb8c00", "hi": "#ffcc80", "key": "2", "alt": "s"},
    {"id": 2, "name": "E",  "icon": "\u25cf", "freq": 329.63, "color": "#fdd835", "hi": "#fff59d", "key": "3", "alt": "d"},
    {"id": 3, "name": "F",  "icon": "\u25c6", "freq": 349.23, "color": "#43a047", "hi": "#a5d6a7", "key": "4", "alt": "f"},
    {"id": 4, "name": "G",  "icon": "\u2665", "freq": 392.00, "color": "#29b6f6", "hi": "#81d4fa", "key": "5", "alt": "g"},
    {"id": 5, "name": "A",  "icon": "\u2600", "freq": 440.00, "color": "#1e40af", "hi": "#93c5fd", "key": "6", "alt": "h"},
    {"id": 6, "name": "B",  "icon": "\u273f", "freq": 493.88, "color": "#7e57c2", "hi": "#b39ddb", "key": "7", "alt": "j"},
    {"id": 7, "name": "C'", "icon": "\u266a", "freq": 523.25, "color": "#e53935", "hi": "#ff8a80", "key": "8", "alt": "k"},
]

# Bars locked when Scale is in Simple (Pentatonic) mode: 3 = F, 6 = B
LOCKED_IN_SIMPLE = {3, 6}

# Display order for the 8-beat loop grid: High C' at top -> Low C at bottom, Tap at row 8
GRID_ROW_ORDER = [7, 6, 5, 4, 3, 2, 1, 0]

INSTRUMENTS = ("WOOD", "BELL", "FLUTE")
INSTRUMENT_LABELS = {
    "WOOD":  "Wood",
    "BELL":  "Bell",
    "FLUTE": "Flute",
}

TEMPOS = [
    ("Slow",   560),
    ("Medium", 380),
    ("Fast",   260),
]

NUM_BEATS = 8

# Starter 8-beat recognizable children's tunes (0=C, 1=D, 2=E, 3=F, 4=G, 5=A, 6=B, 7=C', 8=Tap)
# Starter 8-beat recognizable children's tunes (0=C, 1=D, 2=E, 3=F, 4=G, 5=A, 6=B, 7=C')
PRESET_LOOPS = [
    {
        "name": "Twinkle Twinkle",
        "cells": [
            (0, 0), (0, 1), (4, 2), (4, 3), (5, 4), (5, 5), (4, 6),
        ],
    },
    {
        "name": "Mary's Lamb",
        "cells": [
            (2, 0), (1, 1), (0, 2), (1, 3), (2, 4), (2, 5), (2, 6),
        ],
    },
    {
        "name": "Old MacDonald",
        "cells": [
            (7, 0), (7, 1), (7, 2), (4, 3), (5, 4), (5, 5), (4, 6),
        ],
    },
    {
        "name": "Rain Rain Go Away",
        "cells": [
            (4, 0), (2, 1), (4, 2), (4, 3), (2, 4), (4, 5), (5, 6), (4, 7),
        ],
    },
    {
        "name": "London Bridge",
        "cells": [
            (4, 0), (5, 1), (4, 2), (3, 3), (2, 4), (3, 5), (4, 6),
        ],
    },
]

# Progressive Ear-Training Melodies for Echo Game Mode
ECHO_LEVELS = [
    {"name": "Level 1: Stepping Up",     "seq": [0, 1, 2]},
    {"name": "Level 2: Stepping Down",   "seq": [2, 1, 0]},
    {"name": "Level 3: Skip & Hop",      "seq": [0, 2, 4]},
    {"name": "Level 4: High & Low",      "seq": [0, 7, 0]},
    {"name": "Level 5: Four-Note Song",  "seq": [0, 1, 2, 4]},
    {"name": "Level 6: Rainbow Climb",   "seq": [0, 2, 4, 7]},
    {"name": "Level 7: Major Scale Up",  "seq": [0, 1, 2, 3, 4, 5]},
    {"name": "Level 8: Full Octave",     "seq": [0, 2, 4, 5, 6, 7]},
]

# --- Pure-Python Sound Synthesis (.wav) ---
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

def generate_xylo_sounds():
    rate = 44100

    click_path = os.path.join(SOUND_DIR, "ui_click.wav")
    if not os.path.exists(click_path):
        n = int(rate * 0.04)
        samples = [math.sin(2 * math.pi * 660 * (i / rate)) * 0.25 * math.exp(-(i / rate) * 70) for i in range(n)]
        _write_wav(click_path, samples, rate)

    uhoh_path = os.path.join(SOUND_DIR, "uh_oh.wav")
    if not os.path.exists(uhoh_path):
        # Playful two-syllable descending "uh-oh" boing (G4 -> D4)
        n = int(rate * 0.36)
        samples = [0.0] * n
        syllables = [(0.00, 0.13, 392.0, 360.0), (0.16, 0.20, 311.13, 261.63)]
        for st, dur, f_start, f_end in syllables:
            s0 = int(rate * st)
            s1 = min(n, int(rate * (st + dur)))
            span = max(1, s1 - s0)
            for i in range(s0, s1):
                frac = (i - s0) / span
                t = (i - s0) / rate
                freq = f_start + (f_end - f_start) * frac
                env = min(1.0, t / 0.015) * math.exp(-t * 8.5)
                samples[i] += (
                    math.sin(2 * math.pi * freq * t) * 0.42
                    + math.sin(2 * math.pi * freq * 2.0 * t) * 0.14
                ) * env
        _write_wav(uhoh_path, samples, rate)

    beat_path = os.path.join(SOUND_DIR, "beat_tap.wav")
    if not os.path.exists(beat_path):
        n = int(rate * 0.09)
        samples = []
        for i in range(n):
            t = i / rate
            body = math.sin(2 * math.pi * (420 - 160 * (i / n)) * t) * 0.45 * math.exp(-t * 42)
            overtone = math.sin(2 * math.pi * 1180 * t) * 0.18 * math.exp(-t * 75)
            samples.append(body + overtone)
        _write_wav(beat_path, samples, rate)

    win_path = os.path.join(SOUND_DIR, "echo_win.wav")
    if not os.path.exists(win_path):
        n = int(rate * 0.50)
        samples = [0.0] * n
        for st, freq in ((0.0, 523.25), (0.10, 659.25), (0.20, 783.99), (0.30, 1046.5)):
            s_idx = int(rate * st)
            for i in range(s_idx, min(n, s_idx + int(rate * 0.20))):
                dt = (i - s_idx) / rate
                samples[i] += math.sin(2 * math.pi * freq * dt) * 0.32 * math.exp(-dt * 9)
        _write_wav(win_path, samples, rate)

    for note in NOTES:
        idx = note["id"]
        f0 = note["freq"]

        # 1. WOOD (Warm wooden xylophone / marimba bar)
        wood_path = os.path.join(SOUND_DIR, f"wood_{idx}.wav")
        if not os.path.exists(wood_path):
            n = int(rate * 0.48)
            samples = []
            for i in range(n):
                t = i / rate
                attack = min(1.0, t / 0.006)
                fund = math.sin(2 * math.pi * f0 * t) * 0.62 * math.exp(-t * 6.5)
                h4 = math.sin(2 * math.pi * (f0 * 3.98) * t) * 0.24 * math.exp(-t * 28.0)
                knock = math.sin(2 * math.pi * (f0 * 2.0) * t) * 0.14 * math.exp(-t * 16.0)
                samples.append((fund + h4 + knock) * attack)
            _write_wav(wood_path, samples, rate)

        # 2. BELL (Bright glockenspiel chime)
        bell_path = os.path.join(SOUND_DIR, f"bell_{idx}.wav")
        if not os.path.exists(bell_path):
            n = int(rate * 0.72)
            samples = []
            for i in range(n):
                t = i / rate
                attack = min(1.0, t / 0.004)
                p1 = math.sin(2 * math.pi * f0 * t) * 0.52 * math.exp(-t * 4.2)
                p2 = math.sin(2 * math.pi * (f0 * 2.0) * t) * 0.26 * math.exp(-t * 6.0)
                p3 = math.sin(2 * math.pi * (f0 * 2.76) * t) * 0.16 * math.exp(-t * 11.0)
                samples.append((p1 + p2 + p3) * attack)
            _write_wav(bell_path, samples, rate)

        # 3. FLUTE (Soft sustained woodwind tone)
        flute_path = os.path.join(SOUND_DIR, f"flute_{idx}.wav")
        if not os.path.exists(flute_path):
            n = int(rate * 0.55)
            samples = []
            for i in range(n):
                t = i / rate
                env = min(1.0, t / 0.045) * min(1.0, max(0.0, (0.55 - t) / 0.12))
                vibrato = 1.0 + 0.006 * math.sin(2 * math.pi * 5.2 * t)
                p1 = math.sin(2 * math.pi * f0 * vibrato * t) * 0.56
                p2 = math.sin(2 * math.pi * (f0 * 2.0) * t) * 0.16
                samples.append((p1 + p2) * env)
            _write_wav(flute_path, samples, rate)

def play_wav_file(path):
    if not os.path.exists(path):
        return
    system = platform.system()
    try:
        if system == "Linux" and shutil.which("aplay"):
            subprocess.Popen(["aplay", "-q", path], stderr=subprocess.DEVNULL)
        elif system == "Darwin":
            subprocess.Popen(["afplay", path], stderr=subprocess.DEVNULL)
        elif system == "Windows":
            import winsound
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    except Exception:
        pass

def play_ui_click():
    play_wav_file(os.path.join(SOUND_DIR, "ui_click.wav"))

def play_uh_oh():
    play_wav_file(os.path.join(SOUND_DIR, "uh_oh.wav"))

def play_beat_tap():
    play_wav_file(os.path.join(SOUND_DIR, "beat_tap.wav"))

def play_note_sound(note_idx):
    inst = state.get("instrument", "WOOD").lower()
    play_wav_file(os.path.join(SOUND_DIR, f"{inst}_{note_idx}.wav"))

# --- Cross-Platform Offline Speech ---
tts_process = None

def find_tts_engine():
    for cmd in ("espeak-ng", "espeak", "spd-say"):
        if shutil.which(cmd):
            return cmd
    return None

TTS_CMD = find_tts_engine()

def stop_speech():
    global tts_process
    if tts_process is not None and tts_process.poll() is None:
        try:
            tts_process.terminate()
        except Exception:
            pass
    tts_process = None

def speak_text(phrase, speed="155", pitch="62"):
    global tts_process
    if not state.get("voice_on", True) or not phrase:
        return
    stop_speech()
    system = platform.system()
    try:
        if system == "Linux" and TTS_CMD:
            if TTS_CMD in ("espeak-ng", "espeak"):
                tts_process = subprocess.Popen(
                    [TTS_CMD, "-s", str(speed), "-p", str(pitch), phrase],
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
    "voice_on": True,
    "simple_mode": True,
    "instrument": "WOOD",
    "tempo_idx": 1,
    "echo_level_idx": 0,
    "stars_earned": 0,
    "saved_tunes": [],
    "active_loop": [],
    "saved_long_songs": [],
    "active_long_idx": 0,
    "next_song_num": 2,
    "mode": "FREE",
    "comp_page": 0,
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

def is_simple_mode():
    return bool(state.get("simple_mode", True))

def is_note_locked(note_idx):
    return is_simple_mode() and (note_idx in LOCKED_IN_SIMPLE)

# --- Runtime State ---
mode = "FREE"               # "FREE", "COMPOSE", or "ECHO"
loop_playing = False
current_beat = -1
loop_timer_id = None

# Indexed by logical note_id (0..7 = notes C..E') x 8 columns (beats 0..7)
loop_grid = [[False for _ in range(NUM_BEATS)] for _ in range(8)]

COMP_BEATS = 32
COMP_PAGE_SIZE = 8
comp_grid = [[False for _ in range(COMP_BEATS)] for _ in range(8)]
comp_page = 0               # 0..3 (Pages 1..4)
comp_playing = False
comp_beat = -1
comp_timer_id = None
comp_drag_state = None
comp_last_cell = None
comp_undo_stack = []        # List of cell-list snapshots for current song

FULL_SONG_PRESETS = [
    {
        "name": "Twinkle Twinkle (Full)",
        "badge": 0,
        "cells": [
            # Page 1: C C G G A A G (rest)
            (0, 0), (0, 1), (4, 2), (4, 3), (5, 4), (5, 5), (4, 6),
            # Page 2: F F E E D D C (rest)
            (3, 8), (3, 9), (2, 10), (2, 11), (1, 12), (1, 13), (0, 14),
            # Page 3: G G F F E E D (rest)
            (4, 16), (4, 17), (3, 18), (3, 19), (2, 20), (2, 21), (1, 22),
            # Page 4: G G F F E E D (rest) -> ends on C (beat 30)
            (4, 24), (4, 25), (3, 26), (3, 27), (2, 28), (2, 29), (0, 30),
        ],
    },
    {
        "name": "Mary's Lamb (Full)",
        "badge": 2,
        "cells": [
            (2, 0), (1, 1), (0, 2), (1, 3), (2, 4), (2, 5), (2, 6),
            (1, 8), (1, 9), (1, 10), (2, 12), (4, 13), (4, 14),
            (2, 16), (1, 17), (0, 18), (1, 19), (2, 20), (2, 21), (2, 22),
            (2, 24), (1, 25), (1, 26), (2, 27), (1, 28), (0, 29),
        ],
    },
]

# Xylophone mouse & visual animation state
hovered_bar = -1
last_drag_bar = -1
bar_press = [0.0] * 8
bar_wobble = [0.0] * 8
mallet_state = {"bar": -1, "alpha": 0.0}
floating_notes = []
confetti_items = []
pitch_hint = None

# Echo Ear-Training Game state
echo_demo_playing = False
echo_round_won = False
echo_progress = []
echo_misses = 0
echo_timer_id = None

def _cancel_echo_timer():
    global echo_timer_id, echo_demo_playing, echo_round_won
    if echo_timer_id is not None:
        try:
            root.after_cancel(echo_timer_id)
        except Exception:
            pass
        echo_timer_id = None
    echo_demo_playing = False
    echo_round_won = False

# --- Xylophone Bar Strike & Visual Effects ---
def strike_bar(note_idx, from_loop=False, from_echo_demo=False):
    if not (0 <= note_idx < 8):
        return
    if not from_loop and not from_echo_demo and is_note_locked(note_idx):
        bar_wobble[note_idx] = 5.0
        _ensure_anim_running()
        return

    play_note_sound(note_idx)
    bar_press[note_idx] = 1.0
    mallet_state["bar"] = note_idx
    mallet_state["alpha"] = 1.0

    w = max(400, xylo_canvas.winfo_width())
    h = max(180, xylo_canvas.winfo_height())
    bar_x = _get_bar_center_x(note_idx, w)
    note_info = NOTES[note_idx]
    floating_notes.append({
        "x": bar_x + random.uniform(-14, 14),
        "y": h * 0.36,
        "vy": random.uniform(2.6, 4.0),
        "color": note_info["color"],
        "glyph": random.choice(["\u266a", "\u266b"]),
        "life": 18,
    })
    _ensure_anim_running()

    if mode == "ECHO" and not from_echo_demo and not from_loop:
        _handle_echo_player_tap(note_idx)

anim_running = False

def _ensure_anim_running():
    global anim_running
    if not anim_running:
        anim_running = True
        _tick_animations()

def _tick_animations():
    global anim_running, pitch_hint
    active = False

    for i in range(8):
        if bar_press[i] > 0.01:
            bar_press[i] *= 0.72
            active = True
        else:
            bar_press[i] = 0.0

        if abs(bar_wobble[i]) > 0.2:
            bar_wobble[i] = -bar_wobble[i] * 0.70
            active = True
        else:
            bar_wobble[i] = 0.0

    if mallet_state["alpha"] > 0.02:
        mallet_state["alpha"] *= 0.76
        active = True
    else:
        mallet_state["alpha"] = 0.0
        mallet_state["bar"] = -1

    for fn in floating_notes:
        fn["y"] -= fn["vy"]
        fn["life"] -= 1
    floating_notes[:] = [fn for fn in floating_notes if fn["life"] > 0]
    if floating_notes:
        active = True

    if pitch_hint is not None:
        pitch_hint["life"] -= 1
        if pitch_hint["life"] <= 0:
            pitch_hint = None
        else:
            active = True

    if confetti_items:
        h = xylo_canvas.winfo_height()
        for c in confetti_items:
            c["y"] += c["vy"]
            c["spin"] += c["vspin"]
        confetti_items[:] = [c for c in confetti_items if c["y"] < h + 20]
        if confetti_items:
            active = True

    draw_xylophone()
    if active:
        root.after(40, _tick_animations)
    else:
        anim_running = False

# --- Xylophone Canvas Geometry & Renderer ---
def _get_bar_center_x(idx, w):
    pad_x = 26
    usable_w = w - pad_x * 2
    slot_w = usable_w / 8.0
    return pad_x + (idx + 0.5) * slot_w

def _bar_index_at_x(x, w):
    pad_x = 26
    slot_w = (w - pad_x * 2) / 8.0
    idx = int((x - pad_x) // slot_w)
    return idx if 0 <= idx < 8 else -1

def draw_xylophone(event=None):
    xylo_canvas.delete("all")
    w = xylo_canvas.winfo_width()
    h = xylo_canvas.winfo_height()
    if w < 120 or h < 100:
        return

    pad_x = 26
    usable_w = w - pad_x * 2
    slot_w = usable_w / 8.0
    inst = state.get("instrument", "WOOD")

    rail_top_y = h * 0.35
    rail_bot_y = h * 0.77
    xylo_canvas.create_rectangle(
        pad_x + 12, rail_top_y - 7, w - pad_x - 12, rail_top_y + 7,
        fill="#8d6e63", outline="#4e342e", width=2
    )
    xylo_canvas.create_rectangle(
        pad_x + 12, rail_bot_y - 7, w - pad_x - 12, rail_bot_y + 7,
        fill="#8d6e63", outline="#4e342e", width=2
    )

    for idx, note in enumerate(NOTES):
        locked = is_note_locked(idx)
        cx = _get_bar_center_x(idx, w) + bar_wobble[idx]
        press_dy = 0.0 if locked else bar_press[idx] * 7.0
        is_hovered = (idx == hovered_bar and not echo_demo_playing and not locked)

        frac = idx / 7.0
        bar_h = h * (0.80 - 0.26 * frac)
        bar_w = slot_w * 0.78

        y0 = (h - bar_h) / 2.0 + 12 + press_dy
        y1 = y0 + bar_h
        x0 = cx - bar_w / 2.0
        x1 = cx + bar_w / 2.0

        xylo_canvas.create_rectangle(
            x0 + 3, y0 + 5 - press_dy * 0.4, x1 + 3, y1 + 5 - press_dy * 0.4,
            fill="#d6ccb5" if locked else "#c5b89a", outline=""
        )

        if is_hovered:
            xylo_canvas.create_rectangle(
                x0 - 4, y0 - 4, x1 + 4, y1 + 4,
                fill="#fffde7", outline="#ffb300", width=2
            )

        if locked:
            fill_col = "#b0bec5"
            border_col = "#78909c"
        else:
            fill_col = note["hi"] if (bar_press[idx] > 0.35 or is_hovered) else note["color"]
            border_col = "#ffd54f" if is_hovered else "#2b2b2b"

        xylo_canvas.create_rectangle(
            x0, y0, x1, y1,
            fill=fill_col, outline=border_col, width=3
        )

        if locked:
            xylo_canvas.create_rectangle(
                x0 + 2, y0 + 2, x1 - 2, y1 - 2,
                fill="#eceff1", stipple="gray50", outline=""
            )
        elif inst == "WOOD":
            for gx in (cx - bar_w * 0.22, cx + bar_w * 0.20):
                xylo_canvas.create_line(gx, y0 + 16, gx, y1 - 16, fill=note["hi"], width=1, dash=(6, 4))
        elif inst == "BELL":
            xylo_canvas.create_rectangle(
                x0 + 5, y0 + 5, x1 - 5, y0 + 16,
                fill="#ffffff", outline=""
            )
        else:
            xylo_canvas.create_oval(
                cx - 7, y0 + 10, cx + 7, y0 + 22,
                fill="#263238", outline="#eceff1", width=2
            )

        pin_r = 4
        pin_fill = "#cfd8dc" if locked else "#eceff1"
        pin_out = "#78909c" if locked else "#37474f"
        if inst != "FLUTE":
            xylo_canvas.create_oval(cx - pin_r, y0 + 18 - pin_r, cx + pin_r, y0 + 18 + pin_r, fill=pin_fill, outline=pin_out, width=2)
        xylo_canvas.create_oval(cx - pin_r, y1 - 18 - pin_r, cx + pin_r, y1 - 18 + pin_r, fill=pin_fill, outline=pin_out, width=2)

        mid_y = (y0 + y1) / 2.0
        if locked:
            xylo_canvas.create_text(
                cx, mid_y - 24,
                text="🔒",
                font=(ui_font, 16, "bold"),
                fill="#455a64",
            )
            xylo_canvas.create_text(
                cx, mid_y + 4,
                text=note["name"],
                font=(ui_font, 17, "bold"),
                fill="#455a64",
            )
            xylo_canvas.create_text(
                cx, mid_y + 25,
                text="LOCKED",
                font=(ui_font, 8, "bold"),
                fill="#546e7a",
            )
        else:
            xylo_canvas.create_text(
                cx, mid_y - 26,
                text=note["icon"],
                font=(ui_font, 22, "bold"),
                fill="#fffde7",
            )
            xylo_canvas.create_text(
                cx, mid_y + 4,
                text=note["name"],
                font=(ui_font, 18, "bold"),
                fill="white",
            )
            xylo_canvas.create_text(
                cx, mid_y + 26,
                text=f"[{note['key']}]",
                font=(ui_font, 10, "bold"),
                fill="#fffde7",
            )

    if mode == "ECHO":
        banner_txt = "\u266b LISTEN..." if echo_demo_playing else "\u25b6 YOUR TURN!"
        banner_bg = "#7b1fa2" if echo_demo_playing else "#2e7d32"
        xylo_canvas.create_rectangle(
            w / 2.0 - 92, 8, w / 2.0 + 92, 38,
            fill=banner_bg, outline="#fffde7", width=2
        )
        xylo_canvas.create_text(
            w / 2.0, 23,
            text=banner_txt,
            font=(ui_font, 12, "bold"),
            fill="white",
        )

    m_bar = mallet_state["bar"]
    if 0 <= m_bar < 8 and mallet_state["alpha"] > 0.05:
        mx = _get_bar_center_x(m_bar, w)
        my = h * 0.46 - (1.0 - mallet_state["alpha"]) * 24
        xylo_canvas.create_line(
            mx + 42, my + 48, mx + 6, my + 6,
            fill="#6d4c41", width=6, capstyle=tk.ROUND
        )
        xylo_canvas.create_oval(
            mx - 12, my - 12, mx + 12, my + 12,
            fill="#ffca28", outline="#3e2723", width=3
        )

    for fn in floating_notes:
        xylo_canvas.create_text(
            fn["x"], fn["y"],
            text=fn["glyph"],
            font=(ui_font, 22, "bold"),
            fill=fn["color"],
        )

    if pitch_hint is not None:
        px, py = pitch_hint["x"], pitch_hint["y"]
        xylo_canvas.create_rectangle(
            px - 62, py - 18, px + 62, py + 18,
            fill="#263238", outline="#ffca28", width=2
        )
        xylo_canvas.create_text(
            px, py,
            text=pitch_hint["text"],
            font=(ui_font, 12, "bold"),
            fill="#ffca28",
        )

    for c in confetti_items:
        spin = c.get("spin", 0.0)
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + spin + k * math.pi / 5
            sr = 15 if k % 2 == 0 else 6.5
            pts.extend([c["x"] + math.cos(ang) * sr, c["y"] + math.sin(ang) * sr])
        xylo_canvas.create_polygon(pts, fill=c["color"], outline="#4e342e", width=1)

# --- Mouse Events on Xylophone Canvas (Hover + Click + Drag Glissando) ---
def on_xylo_motion(event):
    global hovered_bar
    w = max(120, xylo_canvas.winfo_width())
    idx = _bar_index_at_x(event.x, w)
    if idx != hovered_bar:
        hovered_bar = idx
        draw_xylophone()

def on_xylo_leave(event):
    global hovered_bar, last_drag_bar
    hovered_bar = -1
    last_drag_bar = -1
    draw_xylophone()

def on_xylo_press(event):
    global last_drag_bar
    if echo_demo_playing:
        return
    w = max(120, xylo_canvas.winfo_width())
    idx = _bar_index_at_x(event.x, w)
    if 0 <= idx < 8:
        last_drag_bar = idx
        strike_bar(idx)

def on_xylo_drag(event):
    global last_drag_bar, hovered_bar
    if echo_demo_playing:
        return
    w = max(120, xylo_canvas.winfo_width())
    idx = _bar_index_at_x(event.x, w)
    hovered_bar = idx
    if 0 <= idx < 8 and idx != last_drag_bar:
        last_drag_bar = idx
        strike_bar(idx)

def on_xylo_release(event):
    global last_drag_bar
    last_drag_bar = -1

# --- 8-Beat Loop Sequencer ---
loop_repeat = False

def stop_playback():
    global loop_playing, loop_repeat, current_beat, loop_timer_id
    loop_playing = False
    loop_repeat = False
    current_beat = -1
    if loop_timer_id is not None:
        try:
            root.after_cancel(loop_timer_id)
        except Exception:
            pass
        loop_timer_id = None
    play_once_btn.config(text="▶ PLAY", bg="#2e7d32")
    loop_play_btn.config(text="↻ Loop", bg="#1565c0")
    refresh_loop_grid_ui()

def play_once():
    global loop_playing, loop_repeat, current_beat
    if echo_demo_playing:
        return
    if loop_playing:
        stop_playback()
        return
    loop_repeat = False
    loop_playing = True
    current_beat = 0
    play_once_btn.config(text="⏹ STOP", bg="#e53935")
    loop_play_btn.config(text="↻ Loop", bg="#1565c0")
    _step_loop_beat()

def toggle_loop_playback():
    global loop_playing, loop_repeat, current_beat
    if echo_demo_playing:
        return
    if loop_playing and loop_repeat:
        stop_playback()
        return
    if loop_playing:
        stop_playback()
    loop_repeat = True
    loop_playing = True
    current_beat = 0
    play_once_btn.config(text="▶ PLAY", bg="#2e7d32")
    loop_play_btn.config(text="⏹ Stop Loop", bg="#e53935")
    _step_loop_beat()

seq_drag_state = None
seq_last_cell = None

def _seq_cell_at(x, y):
    w = max(120, seq_canvas.winfo_width())
    h = max(120, seq_canvas.winfo_height())
    label_w = 78
    head_h = 24
    if x < label_w or y < head_h:
        return None
    col = int((x - label_w) // ((w - label_w) / NUM_BEATS))
    disp_row = int((y - head_h) // ((h - head_h) / len(GRID_ROW_ORDER)))
    if 0 <= col < NUM_BEATS and 0 <= disp_row < len(GRID_ROW_ORDER):
        note_id = GRID_ROW_ORDER[disp_row]
        if note_id < 8 and is_note_locked(note_id):
            return None
        return (note_id, col)
    return None

def on_seq_press(event):
    global seq_drag_state, seq_last_cell
    cell = _seq_cell_at(event.x, event.y)
    if cell is None:
        return
    _push_loop_undo()
    r, c = cell
    new_val = not loop_grid[r][c]
    seq_drag_state = new_val
    seq_last_cell = cell
    loop_grid[r][c] = new_val
    if new_val:
        if r < 8:
            strike_bar(r, from_loop=True)
    else:
        play_ui_click()
    refresh_loop_grid_ui()
    _autosave_loop()

def on_seq_drag(event):
    global seq_last_cell
    if seq_drag_state is None:
        return
    cell = _seq_cell_at(event.x, event.y)
    if cell is None or cell == seq_last_cell:
        return
    seq_last_cell = cell
    r, c = cell
    if loop_grid[r][c] != seq_drag_state:
        loop_grid[r][c] = seq_drag_state
        if seq_drag_state:
            if r < 8:
                strike_bar(r, from_loop=True)
        refresh_loop_grid_ui()
    _autosave_loop()

def on_seq_release(event):
    global seq_drag_state, seq_last_cell
    seq_drag_state = None
    seq_last_cell = None

def refresh_loop_grid_ui(event=None):
    if "seq_canvas" not in globals():
        return
    seq_canvas.delete("all")
    w = seq_canvas.winfo_width()
    h = seq_canvas.winfo_height()
    if w < 120 or h < 80:
        return

    label_w = 78
    head_h = 24
    col_w = (w - label_w) / NUM_BEATS
    row_h = (h - head_h) / len(GRID_ROW_ORDER)

    seq_canvas.create_rectangle(0, 0, label_w, head_h, fill="#dfd3b8", outline="#c5b89a", width=1)
    seq_canvas.create_text(label_w / 2.0, head_h / 2.0, text="Beat", font=(ui_font, 9, "bold"), fill="#4e342e")

    for c in range(NUM_BEATS):
        x0 = label_w + c * col_w
        x1 = x0 + col_w
        is_ph = (loop_playing and c == current_beat)
        seq_canvas.create_rectangle(
            x0, 0, x1, head_h,
            fill="#fdd835" if is_ph else "#dfd3b8",
            outline="#c5b89a", width=1
        )
        seq_canvas.create_text(
            (x0 + x1) / 2.0, head_h / 2.0,
            text=str(c + 1),
            font=(ui_font, 10, "bold"),
            fill="#212121" if is_ph else "#4e342e",
        )

    for disp_row, note_id in enumerate(GRID_ROW_ORDER):
        y0 = head_h + disp_row * row_h
        y1 = y0 + row_h
        cy = (y0 + y1) / 2.0
        locked = (note_id < 8 and is_note_locked(note_id))
        base_col = "#90a4ae" if locked else (NOTES[note_id]["color"] if note_id < 8 else "#6d4c41")

        seq_canvas.create_rectangle(0, y0, label_w, y1, fill=base_col, outline="#c5b89a", width=1)
        if note_id < 8:
            seq_canvas.create_text(
                24, cy,
                text="🔒" if locked else NOTES[note_id]["icon"],
                font=(ui_font, 12 if locked else 14, "bold"),
                fill="#eceff1" if locked else "#fffde7",
            )
            seq_canvas.create_text(
                56, cy,
                text=NOTES[note_id]["name"],
                font=(ui_font, 10, "bold"),
                fill="#eceff1" if locked else "white",
            )

        for c in range(NUM_BEATS):
            x0 = label_w + c * col_w
            x1 = x0 + col_w
            cx = (x0 + x1) / 2.0
            active = loop_grid[note_id][c]
            is_ph = (loop_playing and c == current_beat)

            if locked:
                cell_bg = "#cfd8dc"
            elif is_ph:
                cell_bg = "#fff59d"
            else:
                cell_bg = "#fdf6e3" if c % 2 == 0 else "#f3e8ce"

            seq_canvas.create_rectangle(x0, y0, x1, y1, fill=cell_bg, outline="#d7cbb0", width=1)

            if active:
                pill_col = "#90a4ae" if locked else ("#fdd835" if is_ph else base_col)
                out_col = "#546e7a" if locked else ("#212121" if is_ph else "#fffde7")
                rx = min(col_w * 0.36, row_h * 0.40)
                ry = row_h * 0.36
                seq_canvas.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=pill_col, outline=out_col, width=2)
            elif not locked:
                seq_canvas.create_oval(cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5, fill="#b8a88a", outline="")

def _step_loop_beat():
    global current_beat, loop_timer_id
    if not loop_playing:
        return

    if current_beat >= NUM_BEATS:
        if loop_repeat:
            current_beat = 0
        else:
            stop_playback()
            return

    refresh_loop_grid_ui()

    for r in range(8):
        if loop_grid[r][current_beat]:
            strike_bar(r, from_loop=True)

    current_beat += 1
    delay_ms = TEMPOS[state.get("tempo_idx", 1)][1]
    loop_timer_id = root.after(delay_ms, _step_loop_beat)

def clear_loop_grid():
    any_lit = any(loop_grid[r][c] for r in range(8) for c in range(NUM_BEATS))
    if not any_lit:
        play_ui_click()
        speak_text("Loop is already clear!")
        return
    _push_loop_undo()
    for r in range(8):
        for c in range(NUM_BEATS):
            loop_grid[r][c] = False
    play_uh_oh()
    status_lbl.config(text="Loop cleared! Tap Undo if you want it back.")
    refresh_loop_grid_ui()
    _autosave_loop()

def load_preset_loop():
    _push_loop_undo()
    idx = getattr(load_preset_loop, "idx", 0) % len(PRESET_LOOPS)
    load_preset_loop.idx = idx + 1
    preset = PRESET_LOOPS[idx]
    for r in range(8):
        for c in range(NUM_BEATS):
            loop_grid[r][c] = False
    for r, c in preset["cells"]:
        if 0 <= r < 8 and 0 <= c < NUM_BEATS:
            loop_grid[r][c] = True
    play_ui_click()
    refresh_loop_grid_ui()
    status_lbl.config(text=f"Starter Pattern: {preset['name']} — Click any dot to remix it!")
    speak_text(preset["name"])
    _autosave_loop()

# --- 32-Beat Multi-Page Song Maker, Undo & Visual Gallery ---
def _comp_snapshot():
    return [[r, c] for r in range(8) for c in range(COMP_BEATS) if comp_grid[r][c]]

def _comp_cell_at(x, y):
    w = max(120, comp_canvas.winfo_width())
    h = max(120, comp_canvas.winfo_height())
    label_w = 78
    head_h = 24
    if x < label_w or y < head_h:
        return None
    col_in_page = int((x - label_w) // ((w - label_w) / COMP_PAGE_SIZE))
    disp_row = int((y - head_h) // ((h - head_h) / len(GRID_ROW_ORDER)))
    if 0 <= col_in_page < COMP_PAGE_SIZE and 0 <= disp_row < len(GRID_ROW_ORDER):
        note_id = GRID_ROW_ORDER[disp_row]
        if note_id < 8 and is_note_locked(note_id):
            return None
        return (note_id, comp_page * COMP_PAGE_SIZE + col_in_page)
    return None

def on_comp_press(event):
    global comp_drag_state, comp_last_cell
    cell = _comp_cell_at(event.x, event.y)
    if cell is None:
        return
    _push_comp_undo()
    r, c = cell
    new_val = not comp_grid[r][c]
    comp_drag_state = new_val
    comp_last_cell = cell
    comp_grid[r][c] = new_val
    if new_val:
        strike_bar(r, from_loop=True) if r < 8 else play_beat_tap()
    refresh_comp_grid_ui()
    _autosave_long_song()

def on_comp_drag(event):
    global comp_last_cell
    if comp_drag_state is None:
        return
    cell = _comp_cell_at(event.x, event.y)
    if cell is None or cell == comp_last_cell:
        return
    comp_last_cell = cell
    r, c = cell
    if comp_grid[r][c] != comp_drag_state:
        comp_grid[r][c] = comp_drag_state
        if comp_drag_state:
            strike_bar(r, from_loop=True)
        refresh_comp_grid_ui()
        _autosave_long_song()

def on_comp_release(event):
    global comp_drag_state, comp_last_cell
    comp_drag_state = None
    comp_last_cell = None

def set_comp_page(p_idx):
    global comp_page
    comp_page = max(0, min(3, p_idx))
    state["comp_page"] = comp_page
    save_settings()
    for i, btn in enumerate(comp_page_btns):
        btn.config(
            relief=tk.SUNKEN if i == comp_page else tk.FLAT,
            bd=3 if i == comp_page else 0,
            bg="#00897b" if i == comp_page else "#6d4c41",
        )
    refresh_comp_grid_ui()

def on_overview_click(event):
    if "overview_canvas" not in globals():
        return
    w = max(120, overview_canvas.winfo_width())
    p_idx = int(event.x // (w / 4.0))
    if 0 <= p_idx < 4:
        play_ui_click()
        set_comp_page(p_idx)

def draw_comp_overview(event=None):
    if "overview_canvas" not in globals():
        return
    overview_canvas.delete("all")
    w = overview_canvas.winfo_width()
    h = overview_canvas.winfo_height()
    if w < 120 or h < 40:
        return

    card_w = w / 4.0
    for p in range(4):
        x0 = p * card_w + 4
        x1 = (p + 1) * card_w - 4
        y0, y1 = 4, h - 4
        is_sel = (p == comp_page)
        has_playhead = (comp_playing and (comp_beat // COMP_PAGE_SIZE) == p)

        bg = "#fff8e1" if is_sel else "#efe5cb"
        outline_col = "#fdd835" if has_playhead else ("#00897b" if is_sel else "#9e8e72")
        bw = 4 if (is_sel or has_playhead) else 2

        overview_canvas.create_rectangle(x0, y0, x1, y1, fill=bg, outline=outline_col, width=bw)

        hdr_h = 20
        hdr_bg = "#00897b" if is_sel else "#8d7b60"
        overview_canvas.create_rectangle(x0, y0, x1, y0 + hdr_h, fill=hdr_bg, outline="")
        b_start = p * 8 + 1
        b_end = (p + 1) * 8
        overview_canvas.create_text(
            (x0 + x1) / 2.0, y0 + hdr_h / 2.0,
            text=f"PAGE {p + 1}  (Beats {b_start}–{b_end})",
            font=(ui_font, 9, "bold"),
            fill="white",
        )

        mini_x0 = x0 + 8
        mini_w = (x1 - x0) - 16
        mini_y0 = y0 + hdr_h + 4
        mini_h = (y1 - mini_y0) - 4
        cw = mini_w / 8.0
        rh = mini_h / 8.0

        for disp_r, note_id in enumerate(GRID_ROW_ORDER):
            col_dot = NOTES[note_id]["color"] if note_id < 8 else "#6d4c41"
            for c_loc in range(8):
                abs_c = p * 8 + c_loc
                cx = mini_x0 + (c_loc + 0.5) * cw
                cy = mini_y0 + (disp_r + 0.5) * rh
                if comp_grid[note_id][abs_c]:
                    overview_canvas.create_oval(cx - 3.5, cy - 2.5, cx + 3.5, cy + 2.5, fill=col_dot, outline="")
                else:
                    overview_canvas.create_oval(cx - 1, cy - 1, cx + 1, cy + 1, fill="#cbbba0", outline="")
        if has_playhead:
            ph_x = mini_x0 + ((comp_beat % 8) + 0.5) * cw
            overview_canvas.create_line(
                ph_x, mini_y0, ph_x, mini_y0 + mini_h,
                fill="#ff6f00", width=3
            )

def refresh_comp_grid_ui(event=None):
    if "comp_canvas" not in globals():
        return
    comp_canvas.delete("all")
    w = comp_canvas.winfo_width()
    h = comp_canvas.winfo_height()
    if w < 120 or h < 80:
        return

    label_w = 78
    head_h = 24
    col_w = (w - label_w) / COMP_PAGE_SIZE
    row_h = (h - head_h) / len(GRID_ROW_ORDER)
    base_beat = comp_page * COMP_PAGE_SIZE

    comp_canvas.create_rectangle(0, 0, label_w, head_h, fill="#dfd3b8", outline="#c5b89a", width=1)
    comp_canvas.create_text(label_w / 2.0, head_h / 2.0, text=f"Pg {comp_page + 1}/4", font=(ui_font, 9, "bold"), fill="#4e342e")

    for c_local in range(COMP_PAGE_SIZE):
        abs_c = base_beat + c_local
        x0 = label_w + c_local * col_w
        x1 = x0 + col_w
        is_ph = (comp_playing and abs_c == comp_beat)
        comp_canvas.create_rectangle(x0, 0, x1, head_h, fill="#fdd835" if is_ph else "#dfd3b8", outline="#c5b89a", width=1)
        comp_canvas.create_text((x0 + x1) / 2.0, head_h / 2.0, text=str(abs_c + 1), font=(ui_font, 10, "bold"), fill="#212121" if is_ph else "#4e342e")

    for disp_row, note_id in enumerate(GRID_ROW_ORDER):
        y0 = head_h + disp_row * row_h
        y1 = y0 + row_h
        cy = (y0 + y1) / 2.0
        locked = (note_id < 8 and is_note_locked(note_id))
        base_col = "#90a4ae" if locked else (NOTES[note_id]["color"] if note_id < 8 else "#6d4c41")

        comp_canvas.create_rectangle(0, y0, label_w, y1, fill=base_col, outline="#c5b89a", width=1)
        if note_id < 8:
            frac = note_id / 7.0
            bar_w = label_w * (0.94 - 0.34 * frac)
            comp_canvas.create_rectangle(
                3, y0 + 3, 3 + bar_w, y1 - 3,
                fill="#cfd8dc" if locked else NOTES[note_id]["hi"], stipple="gray25", outline=""
            )
            comp_canvas.create_text(
                22, cy,
                text="🔒" if locked else NOTES[note_id]["icon"],
                font=(ui_font, 13 if locked else 16, "bold"),
                fill="#eceff1" if locked else "#fffde7",
            )
            comp_canvas.create_text(
                55, cy,
                text=NOTES[note_id]["name"],
                font=(ui_font, 11, "bold"),
                fill="#eceff1" if locked else "white",
            )
        else:
            comp_canvas.create_text(label_w / 2.0, cy, text="\u25ce Tap", font=(ui_font, 11, "bold"), fill="white")

        for c_local in range(COMP_PAGE_SIZE):
            abs_c = base_beat + c_local
            x0 = label_w + c_local * col_w
            x1 = x0 + col_w
            cx = (x0 + x1) / 2.0
            active = comp_grid[note_id][abs_c]
            is_ph = (comp_playing and abs_c == comp_beat)

            if locked:
                cell_bg = "#cfd8dc"
            elif is_ph:
                cell_bg = "#fff59d"
            else:
                cell_bg = "#fdf6e3" if c_local % 2 == 0 else "#f3e8ce"

            comp_canvas.create_rectangle(x0, y0, x1, y1, fill=cell_bg, outline="#d7cbb0", width=1)

            if active:
                pill_col = "#90a4ae" if locked else ("#fdd835" if is_ph else base_col)
                out_col = "#546e7a" if locked else ("#212121" if is_ph else "#fffde7")
                rx = min(col_w * 0.36, row_h * 0.40)
                ry = row_h * 0.36
                comp_canvas.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, fill=pill_col, outline=out_col, width=2)
            elif not locked:
                comp_canvas.create_oval(cx - 2.5, cy - 2.5, cx + 2.5, cy + 2.5, fill="#b8a88a", outline="")
    draw_comp_overview()

def stop_comp_playback():
    global comp_playing, comp_beat, comp_timer_id
    comp_playing = False
    comp_beat = -1
    if comp_timer_id is not None:
        try:
            root.after_cancel(comp_timer_id)
        except Exception:
            pass
        comp_timer_id = None
    comp_play_btn.config(text="▶ PLAY SONG", bg="#2e7d32")
    refresh_comp_grid_ui()

def toggle_comp_playback(page_only=False):
    global comp_playing, comp_beat
    if comp_playing:
        stop_comp_playback()
        return
    if page_only:
        start_b = comp_page * COMP_PAGE_SIZE
        last_used = start_b + COMP_PAGE_SIZE - 1
        if not any(comp_grid[r][c] for r in range(8) for c in range(start_b, last_used + 1)):
            play_ui_click()
            speak_text("Add notes to this page first!")
            return
    else:
        start_b = 0
        last_used = -1
        for c in range(COMP_BEATS):
            if any(comp_grid[r][c] for r in range(8)):
                last_used = c
        if last_used < 0:
            play_ui_click()
            speak_text("Add notes to your song first!")
            return
    comp_playing = True
    comp_beat = start_b
    comp_play_btn.config(text="⏹ STOP", bg="#e53935")
    _step_comp_beat(last_used)

def _step_comp_beat(last_used):
    global comp_beat, comp_timer_id
    if not comp_playing:
        return
    if comp_beat > last_used:
        stop_comp_playback()
        return
    target_page = comp_beat // COMP_PAGE_SIZE
    if target_page != comp_page:
        set_comp_page(target_page)
    else:
        refresh_comp_grid_ui()

    for r in range(8):
        if comp_grid[r][comp_beat]:
            strike_bar(r, from_loop=True)

    comp_beat += 1
    delay_ms = TEMPOS[state.get("tempo_idx", 1)][1]
    comp_timer_id = root.after(delay_ms, lambda: _step_comp_beat(last_used))

def load_full_song_preset():
    stop_comp_playback()
    songs, idx = _ensure_long_songs()
    p_idx = getattr(load_full_song_preset, "idx", 0) % len(FULL_SONG_PRESETS)
    load_full_song_preset.idx = p_idx + 1
    preset = FULL_SONG_PRESETS[p_idx]

    has_notes = any(comp_grid[r][c] for r in range(8) for c in range(COMP_BEATS))
    if has_notes:
        if len(songs) >= 12:
            play_uh_oh()
            status_lbl.config(text="Song book is full (12/12)! Tap Songs to delete an old song first.")
            speak_text("Song book is full! Delete an old song first.")
            return
        badge = SONG_BADGES[len(songs) % len(SONG_BADGES)]
        songs.append({"name": preset["name"], "badge": badge, "cells": [list(rc) for rc in preset["cells"]]})
        state["active_long_idx"] = len(songs) - 1
    else:
        songs[idx]["name"] = preset["name"]
        songs[idx]["cells"] = [list(rc) for rc in preset["cells"]]

    save_settings()
    _load_active_long_song()
    play_ui_click()
    status_lbl.config(text=f"Opened {preset['name']} as a new song (your other songs are safe in Songs!).")
    speak_text(preset["name"])

def clear_comp_grid():
    stop_comp_playback()
    if not any(comp_grid[r][c] for r in range(8) for c in range(COMP_BEATS)):
        play_ui_click()
        speak_text("Song is already empty!")
        return
    _push_comp_undo()
    for r in range(8):
        for c in range(COMP_BEATS):
            comp_grid[r][c] = False
    _autosave_long_song()
    set_comp_page(0)
    play_uh_oh()
    status_lbl.config(text="Song cleared! Tap Undo to bring it back.")

def _autosave_loop():
    state["active_loop"] = [[r, c] for r in range(8) for c in range(NUM_BEATS) if loop_grid[r][c]]
    save_settings()

def _restore_autosaved_loop():
    for r, c in state.get("active_loop", []):
        if 0 <= r < 9 and 0 <= c < NUM_BEATS:
            loop_grid[r][c] = True

SONG_BADGES = ["\u2605", "\u25b2", "\u25cf", "\u25c6", "\u2665", "\u2600", "\u273f", "\u266a"]
loop_undo_stack = []
comp_undo_stack = []

def _update_undo_btn_state():
    if "loop_undo_btn" in globals():
        has_l = bool(loop_undo_stack)
        loop_undo_btn.config(
            state=tk.NORMAL if has_l else tk.DISABLED,
            bg="#5e35b1" if has_l else "#607d8b",
        )
    if "comp_undo_btn" in globals():
        has_c = bool(comp_undo_stack)
        comp_undo_btn.config(
            state=tk.NORMAL if has_c else tk.DISABLED,
            bg="#5e35b1" if has_c else "#607d8b",
        )

def _push_loop_undo():
    snap = [row[:] for row in loop_grid]
    loop_undo_stack.append(snap)
    if len(loop_undo_stack) > 25:
        loop_undo_stack.pop(0)
    _update_undo_btn_state()

def undo_loop():
    if not loop_undo_stack:
        return
    prev = loop_undo_stack.pop()
    for r in range(8):
        for c in range(NUM_BEATS):
            loop_grid[r][c] = prev[r][c]
    _update_undo_btn_state()
    refresh_loop_grid_ui()
    _autosave_loop()
    play_uh_oh()
    status_lbl.config(text="Uh-oh! Undid last loop change.")

def _push_comp_undo():
    snap = [row[:] for row in comp_grid]
    comp_undo_stack.append(snap)
    if len(comp_undo_stack) > 25:
        comp_undo_stack.pop(0)
    _update_undo_btn_state()

def undo_comp():
    if not comp_undo_stack:
        return
    prev = comp_undo_stack.pop()
    for r in range(8):
        for c in range(COMP_BEATS):
            comp_grid[r][c] = prev[r][c]
    _update_undo_btn_state()
    refresh_comp_grid_ui()
    _autosave_long_song()
    play_uh_oh()
    status_lbl.config(text="Uh-oh! Undid last song change.")

def _ensure_long_songs():
    songs = state.setdefault("saved_long_songs", [])
    if not songs:
        songs.append({"name": "My Song 1", "badge": SONG_BADGES[0], "cells": []})
        state["active_long_idx"] = 0
    for i, s in enumerate(songs):
        if "badge" not in s:
            s["badge"] = SONG_BADGES[i % len(SONG_BADGES)]
    idx = max(0, min(len(songs) - 1, state.get("active_long_idx", 0)))
    state["active_long_idx"] = idx
    return songs, idx

def _load_active_long_song():
    songs, idx = _ensure_long_songs()
    comp_undo_stack.clear()
    _update_undo_btn_state()
    for r in range(8):
        for c in range(COMP_BEATS):
            comp_grid[r][c] = False
    for r, c in songs[idx].get("cells", []):
        if 0 <= r < 9 and 0 <= c < COMP_BEATS:
            comp_grid[r][c] = True
    _update_song_counter_label()
    set_comp_page(0)

def _autosave_long_song():
    songs, idx = _ensure_long_songs()
    songs[idx]["cells"] = [[r, c] for r in range(8) for c in range(COMP_BEATS) if comp_grid[r][c]]
    save_settings()
    _update_song_counter_label()

def _update_song_counter_label():
    if "my_songs_btn" not in globals():
        return
    songs, idx = _ensure_long_songs()
    badge = songs[idx].get("badge", "\u266a")
    my_songs_btn.config(text=f"{badge} Songs ({idx + 1}/{len(songs)})")

def new_blank_long_song():
    stop_comp_playback()
    songs, idx = _ensure_long_songs()
    if not any(comp_grid[r][c] for r in range(8) for c in range(COMP_BEATS)):
        play_ui_click()
        set_comp_page(0)
        status_lbl.config(text=f"Ready to compose {songs[idx]['badge']} {songs[idx]['name']}!")
        return
    if len(songs) >= 12:
        play_uh_oh()
        status_lbl.config(text="Song book is full (12/12)! Tap Songs to delete an old song first.")
        speak_text("Song book is full! Delete an old song first.")
        return
    new_num = len(songs) + 1
    badge = SONG_BADGES[(new_num - 1) % len(SONG_BADGES)]
    songs.append({"name": f"My Song {new_num}", "badge": badge, "cells": []})
    state["active_long_idx"] = len(songs) - 1
    save_settings()
    _load_active_long_song()
    play_ui_click()
    status_lbl.config(text=f"Started {badge} My Song {new_num} (previous song auto-saved!).")
    speak_text("New song!")

def rename_active_long_song():
    if is_simple_mode():
        play_uh_oh()
        status_lbl.config(text="Unlock Scale: Major 8 first to rename songs!")
        return

    stop_comp_playback()
    play_ui_click()
    songs, idx = _ensure_long_songs()
    curr_song = songs[idx]

    dlg = tk.Toplevel(root)
    dlg.title("Rename Song")
    dlg.configure(bg="#fdf6e3")
    dlg.geometry("440x210+292+190")
    dlg.transient(root)
    dlg.grab_set()

    tk.Label(
        dlg,
        text="Change Song Title",
        font=(ui_font, 14, "bold"),
        bg="#fdf6e3",
        fg="#3e2723",
    ).pack(pady=(14, 4))

    tk.Label(
        dlg,
        text="Type a new name for this song:",
        font=(ui_font, 11),
        bg="#fdf6e3",
        fg="#5c4d36",
    ).pack(pady=(0, 8))

    ent = tk.Entry(dlg, font=(ui_font, 15, "bold"), justify="center", width=24)
    ent.insert(0, curr_song.get("name", f"My Song {idx + 1}"))
    ent.select_range(0, tk.END)
    ent.pack(pady=4)
    ent.focus_set()

    def save_name(event=None):
        new_title = ent.get().strip()
        if not new_title:
            play_uh_oh()
            return
        curr_song["name"] = new_title
        save_settings()
        _update_song_counter_label()
        play_ui_click()
        status_lbl.config(
            text=f"Song Maker: {curr_song.get('badge', '♪')} {new_title} — Auto-saves as you edit!"
        )
        speak_text(new_title)
        dlg.destroy()

    ent.bind("<Return>", save_name)

    btn_row = tk.Frame(dlg, bg="#fdf6e3")
    btn_row.pack(pady=12)
    tk.Button(
        btn_row, text="Save Title", command=save_name,
        font=(ui_font, 11, "bold"), bg="#2e7d32", fg="white", padx=14, pady=5, bd=0, cursor="hand2"
    ).pack(side=tk.LEFT, padx=8)
    tk.Button(
        btn_row, text="Cancel", command=dlg.destroy,
        font=(ui_font, 11, "bold"), bg="#6d4c41", fg="white", padx=14, pady=5, bd=0, cursor="hand2"
    ).pack(side=tk.LEFT, padx=8)

# --- Visual Song Gallery Browser & Parent-Checked Deletion ---
def open_song_gallery():
    stop_comp_playback()
    play_ui_click()
    songs, active_idx = _ensure_long_songs()

    gal = tk.Toplevel(root)
    gal.title("My Songs")
    gal.configure(bg="#dfd3b8")
    gal.attributes("-fullscreen", True)
    gal.grab_set()

    hdr = tk.Frame(gal, bg="#cbbba0", pady=8)
    hdr.pack(fill=tk.X)
    tk.Label(
        hdr,
        text="My Songs — Tap a Song Card to Open It!",
        font=(ui_font, 15, "bold"),
        bg="#cbbba0",
        fg="#3e2723",
    ).pack(side=tk.LEFT, padx=16)

    tk.Button(
        hdr,
        text="✕ Back",
        command=gal.destroy,
        font=(ui_font, 12, "bold"),
        bg="#e53935",
        fg="white",
        padx=14,
        pady=5,
        bd=0,
        takefocus=0,
        cursor="hand2",
    ).pack(side=tk.RIGHT, padx=16)

    grid_frame = tk.Frame(gal, bg="#dfd3b8", padx=14, pady=10)
    grid_frame.pack(fill=tk.BOTH, expand=True)

    cols = 4
    for c in range(cols):
        grid_frame.columnconfigure(c, weight=1, uniform="galcol")
    for r in range(3):
        grid_frame.rowconfigure(r, weight=1, uniform="galrow")

    def select_song(s_idx):
        play_ui_click()
        state["active_long_idx"] = s_idx
        save_settings()
        _load_active_long_song()
        chosen = songs[s_idx]
        status_lbl.config(text=f"Opened {chosen.get('badge', '♪')} {chosen['name']} — Auto-saves as you edit!")
        speak_text(chosen["name"])
        gal.destroy()

    def ask_parent_delete(s_idx):
        play_ui_click()
        a = random.randint(4, 9)
        b = random.randint(3, 8)
        ans = a + b
        target_song = songs[s_idx]

        dlg = tk.Toplevel(gal)
        dlg.title("Parent Check")
        dlg.configure(bg="#fdf6e3")
        dlg.geometry("420x240+302+180")
        dlg.transient(gal)
        dlg.grab_set()

        tk.Label(
            dlg,
            text="Parent Check to Delete Song",
            font=(ui_font, 13, "bold"),
            bg="#fdf6e3",
            fg="#3e2723",
        ).pack(pady=(14, 4))

        tk.Label(
            dlg,
            text=f"Delete \"{target_song.get('badge', '♪')} {target_song['name']}\"?\nWhat is {a} + {b}?",
            font=(ui_font, 12),
            bg="#fdf6e3",
            fg="#5c4d36",
        ).pack(pady=(2, 8))

        ent = tk.Entry(dlg, font=(ui_font, 16, "bold"), justify="center", width=8)
        ent.pack(pady=4)
        ent.focus_set()

        err_lbl = tk.Label(dlg, text="", font=(ui_font, 10, "bold"), bg="#fdf6e3", fg="#e53935")
        err_lbl.pack()

        def confirm_del(event=None):
            if ent.get().strip() == str(ans):
                songs.pop(s_idx)
                if not songs:
                    songs.append({"name": "My Song 1", "badge": SONG_BADGES[0], "cells": []})
                state["active_long_idx"] = min(state.get("active_long_idx", 0), len(songs) - 1)
                save_settings()
                _load_active_long_song()
                play_uh_oh()
                dlg.destroy()
                gal.destroy()
                open_song_gallery()
            else:
                play_uh_oh()
                err_lbl.config(text="Try again!")
                ent.delete(0, tk.END)

        ent.bind("<Return>", confirm_del)

        btn_row = tk.Frame(dlg, bg="#fdf6e3")
        btn_row.pack(pady=10)
        tk.Button(
            btn_row, text="Delete", command=confirm_del,
            font=(ui_font, 11, "bold"), bg="#e53935", fg="white", padx=14, pady=5, bd=0, cursor="hand2"
        ).pack(side=tk.LEFT, padx=8)
        tk.Button(
            btn_row, text="Cancel", command=dlg.destroy,
            font=(ui_font, 11, "bold"), bg="#6d4c41", fg="white", padx=14, pady=5, bd=0, cursor="hand2"
        ).pack(side=tk.LEFT, padx=8)

    for idx, s in enumerate(songs[:12]):
        r_pos, c_pos = divmod(idx, cols)
        is_curr = (idx == active_idx)
        card = tk.Frame(
            grid_frame,
            bg="#fff8e1" if is_curr else "#f3e8ce",
            highlightbackground="#00897b" if is_curr else "#9e8e72",
            highlightthickness=4 if is_curr else 2,
            padx=6,
            pady=6,
        )
        card.grid(row=r_pos, column=c_pos, sticky="nsew", padx=6, pady=6)

        badge = s.get("badge", "\u266a")
        top_row = tk.Frame(card, bg=card["bg"])
        top_row.pack(fill=tk.X)

        tk.Label(
            top_row,
            text=f"{badge} {s['name']}",
            font=(ui_font, 11, "bold"),
            bg=card["bg"],
            fg="#2b2b2b",
            anchor="w",
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Button(
            top_row,
            text="🗑",
            command=lambda i=idx: ask_parent_delete(i),
            font=(ui_font, 10, "bold"),
            bg="#ef5350",
            fg="white",
            padx=6,
            pady=1,
            bd=0,
            takefocus=0,
            cursor="hand2",
        ).pack(side=tk.RIGHT)

        # Mini 32-beat song preview thumbnail
        thumb = tk.Canvas(card, bg="#fdf6e3", height=74, highlightthickness=1, highlightbackground="#cbbba0", cursor="hand2")
        thumb.pack(fill=tk.BOTH, expand=True, pady=(4, 4))

        def _paint_thumb(cv=thumb, cells=s.get("cells", [])):
            cv.delete("all")
            tw = max(140, cv.winfo_width() if cv.winfo_width() > 20 else 200)
            th = max(60, cv.winfo_height() if cv.winfo_height() > 20 else 74)
            # Page divider lines (4 pages)
            for p_div in (1, 2, 3):
                dx = tw * (p_div / 4.0)
                cv.create_line(dx, 2, dx, th - 2, fill="#d7cbb0", dash=(3, 3))
            cw = tw / float(COMP_BEATS)
            rh = th / 8.0
            for r_id, c_id in cells:
                if 0 <= r_id < 8 and 0 <= c_id < COMP_BEATS:
                    disp_r = GRID_ROW_ORDER.index(r_id)
                    col_dot = NOTES[r_id]["color"] if r_id < 8 else "#6d4c41"
                    cx = (c_id + 0.5) * cw
                    cy = (disp_r + 0.5) * rh
                    cv.create_oval(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6, fill=col_dot, outline="")

        thumb.bind("<Configure>", lambda e, fn=_paint_thumb: fn())
        thumb.bind("<Button-1>", lambda e, i=idx: select_song(i))
        card.bind("<Button-1>", lambda e, i=idx: select_song(i))

        tk.Button(
            card,
            text="✓ Current Song" if is_curr else "▶ Open Song",
            command=lambda i=idx: select_song(i),
            font=(ui_font, 10, "bold"),
            bg="#00897b" if is_curr else "#1565c0",
            fg="white",
            pady=4,
            bd=0,
            takefocus=0,
            cursor="hand2",
        ).pack(fill=tk.X)

# --- Mode Switching & Echo Ear-Training Game ---
def set_mode(new_mode, speak=True):
    global mode
    if new_mode not in ("FREE", "COMPOSE", "ECHO"):
        new_mode = "FREE"
    if new_mode == mode:
        return
    if loop_playing:
        stop_playback()
    if comp_playing:
        stop_comp_playback()
    _cancel_echo_timer()
    mode = new_mode
    state["mode"] = mode
    save_settings()
    if speak:
        play_ui_click()

    free_btn.config(relief=tk.FLAT, bd=0, bg="#546e7a")
    comp_btn.config(relief=tk.FLAT, bd=0, bg="#546e7a")
    echo_btn.config(relief=tk.FLAT, bd=0, bg="#546e7a")

    xylo_wrap.pack_forget()
    sequencer_panel.pack_forget()
    compose_panel.pack_forget()
    echo_panel.pack_forget()

    if mode == "FREE":
        free_btn.config(relief=tk.SUNKEN, bd=3, bg="#00897b")
        xylo_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(6, 4))
        sequencer_panel.pack(fill=tk.BOTH, expand=True, padx=14, pady=(2, 10))
        status_lbl.config(text=_default_free_status())
        draw_xylophone()
        if speak:
            speak_text("Free play!")
    elif mode == "COMPOSE":
        comp_btn.config(relief=tk.SUNKEN, bd=3, bg="#1565c0")
        compose_panel.pack(fill=tk.BOTH, expand=True, padx=14, pady=(6, 10))
        refresh_comp_grid_ui()
        songs, idx = _ensure_long_songs()
        status_lbl.config(text=f"Song Maker: {songs[idx].get('badge', '♪')} {songs[idx]['name']} — Click Pages 1–4 or tap Undo anytime.")
        if speak:
            speak_text("Song maker!")
    else:
        echo_btn.config(relief=tk.SUNKEN, bd=3, bg="#7b1fa2")
        xylo_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(6, 4))
        echo_panel.pack(fill=tk.BOTH, expand=True, padx=14, pady=(2, 10))
        start_echo_level(state.get("echo_level_idx", 0), auto_play=True)

def _active_echo_levels():
    if is_simple_mode():
        return [lvl for lvl in ECHO_LEVELS if not any(n in LOCKED_IN_SIMPLE for n in lvl["seq"])]
    return ECHO_LEVELS

def start_echo_level(lvl_idx, auto_play=True):
    global echo_progress, echo_misses
    _cancel_echo_timer()
    levels = _active_echo_levels()
    lvl_idx = lvl_idx % len(levels)
    state["echo_level_idx"] = lvl_idx
    save_settings()
    echo_progress = []
    echo_misses = 0
    lvl = levels[lvl_idx]
    echo_title_lbl.config(text=f"{lvl['name']}   ★ {state['stars_earned']}")
    _refresh_echo_dots()
    draw_xylophone()
    status_lbl.config(text="Listen carefully to the melody, then play the matching bars!")
    if auto_play:
        root.after(300, play_echo_demo)

def _refresh_echo_dots():
    levels = _active_echo_levels()
    lvl = levels[state.get("echo_level_idx", 0) % len(levels)]
    seq = lvl["seq"]
    for idx, lbl in enumerate(echo_slot_lbls):
        if idx < len(seq):
            note_id = seq[idx]
            if idx < len(echo_progress):
                n_info = NOTES[note_id]
                lbl.config(text=f"{n_info['icon']} ★\n{n_info['name']}", bg=n_info["color"], fg="white")
            else:
                lbl.config(text=f"{idx + 1}\n?", bg="#ede4ce", fg="#6d5d44")
        else:
            lbl.config(text="", bg="#dfd3b8", fg="#dfd3b8")

def play_echo_demo():
    global echo_demo_playing, echo_progress, echo_misses, echo_timer_id
    if mode != "ECHO":
        return
    _cancel_echo_timer()
    echo_progress = []
    echo_misses = 0
    _refresh_echo_dots()
    echo_demo_playing = True
    draw_xylophone()
    levels = _active_echo_levels()
    seq = levels[state.get("echo_level_idx", 0) % len(levels)]["seq"]
    status_lbl.config(text="Listen & watch the bars light up...")

    def play_step(i=0):
        global echo_demo_playing, echo_timer_id
        if mode != "ECHO":
            echo_demo_playing = False
            return
        if i >= len(seq):
            echo_demo_playing = False
            echo_timer_id = None
            draw_xylophone()
            status_lbl.config(text="Your turn! Click the bars (or press 1–8) to repeat the tune.")
            return
        strike_bar(seq[i], from_echo_demo=True)
        echo_timer_id = root.after(560, lambda: play_step(i + 1))

    play_step(0)

def _handle_echo_player_tap(note_idx):
    global echo_progress, echo_misses, pitch_hint, echo_round_won, echo_timer_id
    if echo_round_won:
        return
    levels = _active_echo_levels()
    lvl = levels[state.get("echo_level_idx", 0) % len(levels)]
    seq = lvl["seq"]
    step = len(echo_progress)
    if step >= len(seq):
        return

    expected = seq[step]
    if note_idx == expected:
        echo_progress.append(note_idx)
        echo_misses = 0
        _refresh_echo_dots()
        if len(echo_progress) == len(seq):
            echo_round_won = True
            state["stars_earned"] += 1
            save_settings()
            echo_title_lbl.config(text=f"{lvl['name']}   ★ {state['stars_earned']}")
            status_lbl.config(text="Wonderful! You played the whole tune!")

            def _celebrate_echo_win():
                global echo_timer_id
                if mode != "ECHO" or not echo_round_won:
                    return
                play_wav_file(os.path.join(SOUND_DIR, "echo_win.wav"))
                _spawn_star_celebration()
                speak_text("Awesome! You copied the tune!")
                echo_timer_id = root.after(
                    4000,
                    lambda: start_echo_level(state["echo_level_idx"] + 1, auto_play=True),
                )

            echo_timer_id = root.after(650, _celebrate_echo_win)
    else:
        echo_misses += 1
        bar_wobble[note_idx] = 8.0
        w = max(400, xylo_canvas.winfo_width())
        h = max(180, xylo_canvas.winfo_height())
        direction_txt = "Higher ▶" if expected > note_idx else "◀ Lower"
        pitch_hint = {
            "text": direction_txt,
            "x": _get_bar_center_x(note_idx, w),
            "y": h * 0.22,
            "life": 28,
        }
        _ensure_anim_running()
        if echo_misses >= 2:
            status_lbl.config(text="Let's listen to the tune again!")
            speak_text("Let's listen again!")
            echo_timer_id = root.after(700, play_echo_demo)
        else:
            status_lbl.config(text=f"Close! Try a {'higher' if expected > note_idx else 'lower'} bar ({direction_txt}).")

def _spawn_star_celebration():
    confetti_items.clear()
    w = max(400, xylo_canvas.winfo_width())
    colors = ["#fdd835", "#ff8a80", "#80cbc4", "#90caf9", "#ce93d8"]
    for _ in range(32):
        confetti_items.append({
            "x": random.uniform(40, w - 40),
            "y": random.uniform(-60, 20),
            "vy": random.uniform(3.2, 6.2),
            "spin": random.uniform(0, math.pi * 2),
            "vspin": random.choice([-0.14, 0.14]),
            "color": random.choice(colors),
        })
    _ensure_anim_running()

# --- Top Bar Controls & Keyboard Bindings ---
def _default_free_status():
    if is_simple_mode():
        return "Simple Mode (Pentatonic): F & B are locked so every note sounds harmonious! Tap Scale: Simple to unlock all 8."
    return "Major Scale Mode: All 8 notes (C D E F G A B C') unlocked! Click or drag bars (or press 1–8)."

def _apply_scale_mode(simple):
    global hovered_bar
    hovered_bar = -1
    state["simple_mode"] = bool(simple)
    save_settings()
    play_ui_click()
    scale_btn.config(
        text="Scale: Simple" if simple else "Scale: Major 8",
        bg="#6d4c41" if simple else "#00897b",
    )
    draw_xylophone()
    refresh_loop_grid_ui()
    refresh_comp_grid_ui()
    _update_rename_btn_visibility()
    if mode == "FREE":
        status_lbl.config(text=_default_free_status())
    elif mode == "ECHO":
        start_echo_level(state.get("echo_level_idx", 0), auto_play=False)
    speak_text("Simple mode! F and B locked." if simple else "Major scale! All eight notes unlocked.")

def toggle_scale_mode():
    # Switching back to Simple (locked F & B) needs no gate; unlocking Major 8 requires a parent check
    if not is_simple_mode():
        _apply_scale_mode(True)
        return

    play_ui_click()
    a = random.randint(4, 9)
    b = random.randint(3, 8)
    ans = a + b

    dlg = tk.Toplevel(root)
    dlg.title("Parent Check")
    dlg.configure(bg="#fdf6e3")
    dlg.geometry("420x230+302+185")
    dlg.transient(root)
    dlg.grab_set()

    tk.Label(
        dlg,
        text="Parent Check to Unlock Major Scale",
        font=(ui_font, 13, "bold"),
        bg="#fdf6e3",
        fg="#3e2723",
    ).pack(pady=(14, 4))

    tk.Label(
        dlg,
        text=f"Unlock F & B (all 8 notes)?\nWhat is {a} + {b}?",
        font=(ui_font, 12),
        bg="#fdf6e3",
        fg="#5c4d36",
    ).pack(pady=(2, 8))

    ent = tk.Entry(dlg, font=(ui_font, 16, "bold"), justify="center", width=8)
    ent.pack(pady=4)
    ent.focus_set()

    err_lbl = tk.Label(dlg, text="", font=(ui_font, 10, "bold"), bg="#fdf6e3", fg="#e53935")
    err_lbl.pack()

    def confirm_unlock(event=None):
        if ent.get().strip() == str(ans):
            dlg.destroy()
            _apply_scale_mode(False)
        else:
            play_uh_oh()
            err_lbl.config(text="Try again!")
            ent.delete(0, tk.END)

    ent.bind("<Return>", confirm_unlock)

    btn_row = tk.Frame(dlg, bg="#fdf6e3")
    btn_row.pack(pady=10)
    tk.Button(
        btn_row, text="Unlock", command=confirm_unlock,
        font=(ui_font, 11, "bold"), bg="#00897b", fg="white", padx=14, pady=5, bd=0, cursor="hand2"
    ).pack(side=tk.LEFT, padx=8)
    tk.Button(
        btn_row, text="Cancel", command=dlg.destroy,
        font=(ui_font, 11, "bold"), bg="#6d4c41", fg="white", padx=14, pady=5, bd=0, cursor="hand2"
    ).pack(side=tk.LEFT, padx=8)

def cycle_instrument():
    cur = state.get("instrument", "WOOD")
    nxt = INSTRUMENTS[(INSTRUMENTS.index(cur) + 1) % len(INSTRUMENTS)]
    state["instrument"] = nxt
    save_settings()
    inst_btn.config(text=f"Sound: {INSTRUMENT_LABELS[nxt]}")
    strike_bar(5, from_loop=True)
    speak_text(INSTRUMENT_LABELS[nxt], speed="175")

def cycle_tempo():
    nxt = (state.get("tempo_idx", 1) + 1) % len(TEMPOS)
    state["tempo_idx"] = nxt
    save_settings()
    t_name = TEMPOS[nxt][0]
    tempo_btn.config(text=f"Speed: {t_name}")
    play_ui_click()
    speak_text(t_name, speed="175")

def toggle_voice():
    state["voice_on"] = not state.get("voice_on", True)
    save_settings()
    voice_btn.config(
        text="\u266a Voice" if state["voice_on"] else "\u2715 Muted",
        bg="#00897b" if state["voice_on"] else "#8d826c",
    )
    if state["voice_on"]:
        speak_text("Voice on")
    else:
        stop_speech()

def quit_app():
    save_settings()
    stop_speech()
    root.destroy()

def on_key_press(event):
    if isinstance(event.widget, tk.Entry):
        return
    ch = event.char.lower()
    for note in NOTES:
        if ch in (note["key"], note["alt"]):
            if not echo_demo_playing:
                strike_bar(note["id"])
            return "break"
    if (event.state & 0x4) and ch == "z":
        if mode == "FREE":
            undo_loop()
        elif mode == "COMPOSE":
            undo_comp()
        return "break"
    if event.keysym in ("space", "Return", "KP_Enter"):
        if mode == "FREE":
            play_once()
        elif mode == "COMPOSE":
            toggle_comp_playback()
        else:
            play_echo_demo()
        return "break"
    if event.keysym == "Escape":
        if loop_playing:
            stop_playback()
        if comp_playing:
            stop_comp_playback()
        return "break"

    # --- Magic Touch Sheet Music Card Renderer & Half-Sheet Print Studio ---
MAGIC_STAFF_STEPS = (-2, -1, 0, 1, 2, 3, 4, 5)  # C4..C5 on treble staff

def _load_pil_font(size, bold=True):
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

def _eval_cubic(p0, p1, p2, p3, steps=26):
    pts = []
    for i in range(steps + 1):
        t = i / float(steps)
        mt = 1.0 - t
        x = (mt ** 3) * p0[0] + 3 * (mt ** 2) * t * p1[0] + 3 * mt * (t ** 2) * p2[0] + (t ** 3) * p3[0]
        y = (mt ** 3) * p0[1] + 3 * (mt ** 2) * t * p1[1] + 3 * mt * (t ** 2) * p2[1] + (t ** 3) * p3[1]
        pts.append((x, y))
    return pts

def _draw_treble_clef(d, cx, top_line_y, line_gap):
    ink = "#1F2937"
    lw = max(4, int(round(line_gap * 0.24)))
    r = lw / 2.0

    def pt(nx, ny):
        return (cx + nx * line_gap, top_line_y + ny * line_gap)

    beziers = [
        (pt(0.05, 3.00), pt(0.55, 2.55), pt(0.88, 3.15), pt(0.52, 3.72)),
        (pt(0.52, 3.72), pt(0.05, 4.25), pt(-1.05, 3.90), pt(-0.98, 2.85)),
        (pt(-0.98, 2.85), pt(-0.90, 1.85), pt(0.62, 0.90), pt(0.58, -0.45)),
        (pt(0.58, -0.45), pt(0.55, -1.35), pt(-0.12, -1.45), pt(-0.16, -0.55)),
        (pt(-0.16, -0.55), pt(-0.20, 0.85), pt(0.08, 3.55), pt(0.02, 4.95)),
        (pt(0.02, 4.95), pt(-0.04, 5.55), pt(-0.62, 5.58), pt(-0.68, 5.05)),
    ]

    full_path = []
    for seg_idx, (p0, p1, p2, p3) in enumerate(beziers):
        seg_pts = _eval_cubic(p0, p1, p2, p3, steps=26)
        if seg_idx > 0:
            seg_pts = seg_pts[1:]
        full_path.extend(seg_pts)

    d.line(full_path, fill=ink, width=lw, joint="curve")
    sx, sy = full_path[0]
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=ink)
    ex, ey = full_path[-1]
    finial_r = lw * 0.95
    d.ellipse([ex - finial_r, ey - finial_r, ex + finial_r, ey + finial_r], fill=ink)

def _draw_quarter_rest(d, cx, mid_y, line_gap):
    ink = "#6B7280"
    lw = max(3, int(line_gap * 0.20))
    g = line_gap * 0.55
    pts = [
        (cx - g * 0.35, mid_y - g * 1.3),
        (cx + g * 0.45, mid_y - g * 0.45),
        (cx - g * 0.35, mid_y + g * 0.25),
        (cx + g * 0.40, mid_y + g * 1.05),
    ]
    d.line(pts, fill=ink, width=lw, joint="curve")
    d.arc(
        [cx - g * 0.45, mid_y + g * 0.85, cx + g * 0.35, mid_y + g * 1.65],
        start=60, end=250, fill=ink, width=lw,
    )

def render_music_card(song, custom_title=None, show_letters=True, width=1700, height=1100):
    """Renders a half-sheet (8.5x5.5 in @ 200 DPI) color-coded Magic Touch music card."""
    img = Image.new("RGB", (width, height), "#FFFDF7")
    d = ImageDraw.Draw(img)

    margin = 24
    d.rounded_rectangle(
        [margin, margin, width - margin, height - margin],
        radius=32, fill="#FFFDF7", outline="#2E7D32", width=7,
    )
    d.rounded_rectangle(
        [margin + 13, margin + 13, width - margin - 13, height - margin - 13],
        radius=22, outline="#AED581", width=3,
    )

    hdr_x0, hdr_y0 = margin + 26, margin + 22
    hdr_x1, hdr_y1 = width - margin - 26, margin + 104
    d.rounded_rectangle([hdr_x0, hdr_y0, hdr_x1, hdr_y1], radius=16, fill="#F1F8E9", outline="#C5E1A5", width=3)

    title_font = _load_pil_font(38, bold=True)
    note_font = _load_pil_font(20, bold=True)
    legend_font = _load_pil_font(21, bold=True)

    title_txt = (custom_title if custom_title is not None else song.get("name", "My Song")).strip() or "My Song"
    d.text((hdr_x0 + 24, (hdr_y0 + hdr_y1) // 2), title_txt, font=title_font, fill="#1B5E20", anchor="lm")

    dot_r = 12
    rx = hdr_x1 - 26 - (len(NOTES) - 1) * 32
    ry = (hdr_y0 + hdr_y1) // 2
    for i, mn in enumerate(NOTES):
        cx = rx + i * 32
        d.ellipse([cx - dot_r, ry - dot_r, cx + dot_r, ry + dot_r], fill=mn["color"], outline="#263238", width=2)

    total_beats = int(song.get("beats", 8))
    beats_per_row = 8
    num_rows = 1 if total_beats <= 8 else 4

    beat_notes = {b: [] for b in range(total_beats)}
    for cell in song.get("cells", []):
        if len(cell) >= 2:
            r_id, c_id = int(cell[0]), int(cell[1])
            if 0 <= c_id < total_beats and 0 <= r_id < 8:
                beat_notes[c_id].append(r_id)
    for b in beat_notes:
        beat_notes[b] = sorted(set(beat_notes[b]))

    if num_rows == 4:
        last_used_beat = 0
        for b in range(total_beats):
            if beat_notes[b]:
                last_used_beat = b
        num_rows = max(1, (last_used_beat // beats_per_row) + 1)

    legend_h = 104
    systems_top = hdr_y1 + 22
    systems_bot = height - margin - legend_h - 14
    avail_h = systems_bot - systems_top
    sys_h = avail_h / float(num_rows)

    line_gap = min(22, max(14, int(sys_h * 0.135)))
    note_r = int(line_gap * 0.80)

    staff_left = margin + 42
    staff_right = width - margin - 42

    for row_idx in range(num_rows):
        row_center_y = systems_top + (row_idx + 0.5) * sys_h
        top_line_y = row_center_y - 2.0 * line_gap
        bot_line_y = top_line_y + 4.0 * line_gap

        for k in range(5):
            ly = top_line_y + k * line_gap
            d.line([(staff_left, ly), (staff_right, ly)], fill="#37474F", width=2)

        d.line([(staff_left, top_line_y), (staff_left, bot_line_y)], fill="#1F2937", width=4)
        if row_idx == num_rows - 1:
            d.line([(staff_right - 9, top_line_y), (staff_right - 9, bot_line_y)], fill="#1F2937", width=3)
            d.line([(staff_right, top_line_y), (staff_right, bot_line_y)], fill="#1F2937", width=7)
        else:
            d.line([(staff_right, top_line_y), (staff_right, bot_line_y)], fill="#1F2937", width=4)

        clef_x = staff_left + 42
        _draw_treble_clef(d, clef_x, top_line_y, line_gap)
        notes_start_x = staff_left + 94

        usable_w = (staff_right - 22) - notes_start_x
        mid_bar_x = notes_start_x + usable_w * 0.5
        d.line([(mid_bar_x, top_line_y), (mid_bar_x, bot_line_y)], fill="#455A64", width=3)

        half_w = usable_w * 0.5
        for local_b in range(beats_per_row):
            abs_b = row_idx * beats_per_row + local_b
            if local_b < 4:
                bx = notes_start_x + (local_b + 0.5) * (half_w / 4.0)
            else:
                bx = mid_bar_x + ((local_b - 4) + 0.5) * (half_w / 4.0)

            n_ids = beat_notes.get(abs_b, [])
            if not n_ids:
                _draw_quarter_rest(d, bx, top_line_y + 2.0 * line_gap, line_gap)
                continue

            for nid in n_ids:
                mn = NOTES[nid]
                step = MAGIC_STAFF_STEPS[nid]
                ny = bot_line_y - step * (line_gap * 0.5)
                txt_col = "#212121" if nid in (2, 4) else "#FFFFFF"

                if nid == 0:
                    lw_led = int(note_r * 1.65)
                    d.line([(bx - lw_led, ny), (bx + lw_led, ny)], fill="#1F2937", width=3)

                d.ellipse(
                    [bx - note_r, ny - note_r, bx + note_r, ny + note_r],
                    fill=mn["color"], outline="#1F2937", width=3,
                )
                if show_letters:
                    d.text((bx, ny), mn["name"], font=note_font, fill=txt_col, anchor="mm")

    leg_x0, leg_y0 = margin + 26, height - margin - legend_h
    leg_x1, leg_y1 = width - margin - 26, height - margin - 20
    d.rounded_rectangle([leg_x0, leg_y0, leg_x1, leg_y1], radius=16, fill="#F5F5F4", outline="#D6D3D1", width=2)

    slot_w = (leg_x1 - leg_x0 - 28) / float(len(NOTES))
    cy = (leg_y0 + leg_y1) // 2
    kr = 22
    for i, mn in enumerate(NOTES):
        kx = leg_x0 + 14 + (i + 0.5) * slot_w
        txt_col = "#212121" if i in (2, 4) else "#FFFFFF"
        d.ellipse([kx - kr, cy - kr, kx + kr, cy + kr], fill=mn["color"], outline="#1F2937", width=3)
        d.text((kx, cy), mn["name"], font=legend_font, fill=txt_col, anchor="mm")

    return img

def _collect_exportable_songs():
    _autosave_loop()
    _autosave_long_song()
    songs = []
    loop_cells = [[r, c] for r in range(8) for c in range(NUM_BEATS) if loop_grid[r][c]]
    songs.append({
        "kind": "8-Beat Loop",
        "name": "My 8-Beat Loop",
        "beats": NUM_BEATS,
        "cells": loop_cells,
    })
    long_songs, active_idx = _ensure_long_songs()
    for idx, s in enumerate(long_songs):
        songs.append({
            "kind": "32-Beat Song",
            "name": s.get("name", f"My Song {idx + 1}"),
            "beats": COMP_BEATS,
            "cells": s.get("cells", []),
        })
    default_sel = 0 if mode != "COMPOSE" else min(len(songs) - 1, 1 + active_idx)
    return songs, default_sel

def compose_print_sheet(card1, card2=None):
    """Composes a US Letter sheet @ 200 DPI (1700x2200) with 1 half-sheet card or 2 stacked half-sheet cards."""
    sheet = Image.new("RGB", (1700, 2200), "#FFFFFF")
    sheet.paste(card1, (0, 0))
    d = ImageDraw.Draw(sheet)
    # Dashed fold / cut guide at mid-page (5.5 in = 1100 px)
    for x in range(28, 1672, 28):
        d.line([(x, 1100), (x + 14, 1100)], fill="#9E9E9E", width=2)
    if card2 is not None:
        sheet.paste(card2, (0, 1100))
    return sheet

def open_print_preview():
    if loop_playing:
        stop_playback()
    if comp_playing:
        stop_comp_playback()
    _cancel_echo_timer()
    play_ui_click()

    songs, default_sel = _collect_exportable_songs()

    win = tk.Toplevel(root)
    win.title("Print & Export Sheet Music Card")
    win.configure(bg="#dfd3b8")
    win.attributes("-fullscreen", True)
    win.grab_set()

    sel1 = tk.IntVar(value=default_sel)
    title1_var = tk.StringVar(value=songs[default_sel]["name"])

    two_up_var = tk.BooleanVar(value=False)
    default_sel2 = (default_sel + 1) % len(songs)
    sel2 = tk.IntVar(value=default_sel2)
    title2_var = tk.StringVar(value=songs[default_sel2]["name"])

    show_letters_var = tk.BooleanVar(value=True)
    current_sheet = {"img": None}
    preview_ref = {"photo": None}
    suppress = {"flag": False}

    # Top Bar: Title + Back
    hdr = tk.Frame(win, bg="#cbbba0", pady=6, padx=12)
    hdr.pack(fill=tk.X)

    tk.Label(
        hdr, text="Print Preview — Half-Sheet Music Cards (8.5\" × 5.5\")",
        font=(ui_font, 13, "bold"), bg="#cbbba0", fg="#3e2723"
    ).pack(side=tk.LEFT)

    tk.Button(
        hdr, text="✕ Back", command=win.destroy,
        font=(ui_font, 11, "bold"), bg="#e53935", fg="white", padx=14, pady=4, bd=0, takefocus=0, cursor="hand2"
    ).pack(side=tk.RIGHT)

    # Row 1: Top Half-Sheet Card Selector & Editable Title
    row1 = tk.Frame(win, bg="#e8dec5", pady=5, padx=12)
    row1.pack(fill=tk.X)

    tk.Label(row1, text="Top Half:", font=(ui_font, 10, "bold"), bg="#e8dec5", fg="#1b5e20").pack(side=tk.LEFT, padx=(0, 6))
    kind1_lbl = tk.Label(row1, text="", font=(ui_font, 10, "bold"), bg="#fff8e1", fg="#1b5e20", padx=8, pady=2, relief=tk.RIDGE, bd=2)

    def pick_song1(delta):
        play_ui_click()
        idx = (sel1.get() + delta) % len(songs)
        sel1.set(idx)
        suppress["flag"] = True
        title1_var.set(songs[idx]["name"])
        suppress["flag"] = False
        refresh_preview()

    tk.Button(row1, text="◀", command=lambda: pick_song1(-1), font=(ui_font, 10, "bold"), bg="#1565c0", fg="white", padx=8, pady=2, bd=0, takefocus=0, cursor="hand2").pack(side=tk.LEFT, padx=2)
    kind1_lbl.pack(side=tk.LEFT, padx=3)
    tk.Button(row1, text="▶", command=lambda: pick_song1(1), font=(ui_font, 10, "bold"), bg="#1565c0", fg="white", padx=8, pady=2, bd=0, takefocus=0, cursor="hand2").pack(side=tk.LEFT, padx=(2, 8))

    tk.Label(row1, text="Title:", font=(ui_font, 10, "bold"), bg="#e8dec5", fg="#3e2723").pack(side=tk.LEFT)
    ent1 = tk.Entry(row1, textvariable=title1_var, font=(ui_font, 11, "bold"), bg="#fffdf7", fg="#1b5e20", width=22, relief=tk.SUNKEN, bd=2)
    ent1.pack(side=tk.LEFT, padx=(4, 10))

    tk.Checkbutton(
        row1, text="Letters", variable=show_letters_var, command=lambda: refresh_preview(),
        font=(ui_font, 10, "bold"), bg="#e8dec5", fg="#3e2723", selectcolor="#fff8e1", takefocus=0, cursor="hand2"
    ).pack(side=tk.LEFT, padx=4)

    tk.Checkbutton(
        row1, text="+ 2nd Song on Bottom Half", variable=two_up_var, command=lambda: _toggle_two_up(),
        font=(ui_font, 10, "bold"), bg="#e8dec5", fg="#1565c0", selectcolor="#fff8e1", takefocus=0, cursor="hand2"
    ).pack(side=tk.LEFT, padx=6)

    # Row 2: Optional Bottom Half-Sheet Card Selector (shown when 2nd Song is checked)
    row2 = tk.Frame(win, bg="#dfd3b8", pady=5, padx=12)
    tk.Label(row2, text="Bottom Half:", font=(ui_font, 10, "bold"), bg="#dfd3b8", fg="#1565c0").pack(side=tk.LEFT, padx=(0, 6))
    kind2_lbl = tk.Label(row2, text="", font=(ui_font, 10, "bold"), bg="#fff8e1", fg="#1565c0", padx=8, pady=2, relief=tk.RIDGE, bd=2)

    def pick_song2(delta):
        play_ui_click()
        idx = (sel2.get() + delta) % len(songs)
        sel2.set(idx)
        suppress["flag"] = True
        title2_var.set(songs[idx]["name"])
        suppress["flag"] = False
        refresh_preview()

    tk.Button(row2, text="◀", command=lambda: pick_song2(-1), font=(ui_font, 10, "bold"), bg="#1565c0", fg="white", padx=8, pady=2, bd=0, takefocus=0, cursor="hand2").pack(side=tk.LEFT, padx=2)
    kind2_lbl.pack(side=tk.LEFT, padx=3)
    tk.Button(row2, text="▶", command=lambda: pick_song2(1), font=(ui_font, 10, "bold"), bg="#1565c0", fg="white", padx=8, pady=2, bd=0, takefocus=0, cursor="hand2").pack(side=tk.LEFT, padx=(2, 8))

    tk.Label(row2, text="Title:", font=(ui_font, 10, "bold"), bg="#dfd3b8", fg="#3e2723").pack(side=tk.LEFT)
    ent2 = tk.Entry(row2, textvariable=title2_var, font=(ui_font, 11, "bold"), bg="#fffdf7", fg="#1565c0", width=22, relief=tk.SUNKEN, bd=2)
    ent2.pack(side=tk.LEFT, padx=(4, 8))

    def _on_title_edit(*_args):
        if not suppress["flag"]:
            refresh_preview()

    title1_var.trace_add("write", _on_title_edit)
    title2_var.trace_add("write", _on_title_edit)

    def _toggle_two_up():
        play_ui_click()
        if two_up_var.get():
            row2.pack(fill=tk.X, after=row1)
        else:
            row2.pack_forget()
        refresh_preview()

    # Action Bar: Status + Parent-Gated Print & Export PDF
    act_bar = tk.Frame(win, bg="#ede4ce", pady=6, padx=12)
    act_bar.pack(fill=tk.X)

    prev_status = tk.Label(
        act_bar, text="Edit titles above, then Print or Export PDF (Parent Check required).",
        font=(ui_font, 10, "bold"), bg="#ede4ce", fg="#4e342e"
    )
    prev_status.pack(side=tk.LEFT)

    def _safe_name(txt):
        cleaned = "".join(ch if ch.isalnum() or ch in (" ", "-", "_") else "_" for ch in txt).strip()
        return cleaned.replace(" ", "_") or "xylo_card"

    def _do_print_to_printer():
        if current_sheet["img"] is None:
            return
        t1 = title1_var.get().strip() or songs[sel1.get()]["name"]
        pdf_path = os.path.join(EXPORT_DIR, _safe_name(t1) + "_print.pdf")
        current_sheet["img"].save(pdf_path, "PDF", resolution=200.0)
        sysname = platform.system()
        try:
            if sysname in ("Linux", "Darwin") and shutil.which("lp"):
                subprocess.Popen(["lp", "-o", "PageSize=Letter", pdf_path], stderr=subprocess.DEVNULL)
                prev_status.config(text=f"Sent '{t1}' sheet to printer!")
                speak_text("Printing music card!")
            elif sysname == "Windows":
                os.startfile(pdf_path, "print")
                prev_status.config(text=f"Sent '{t1}' sheet to Windows print queue!")
            else:
                prev_status.config(text=f"Saved print-ready PDF: {pdf_path}")
        except Exception as e:
            prev_status.config(text=f"Saved PDF ({e})")

    def _do_export_pdf():
        if current_sheet["img"] is None:
            return
        t1 = title1_var.get().strip() or songs[sel1.get()]["name"]
        default_file = _safe_name(t1) + ("_2cards.pdf" if two_up_var.get() else "_halfsheet.pdf")
        path = filedialog.asksaveasfilename(
            parent=win,
            initialdir=EXPORT_DIR,
            initialfile=default_file,
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
        )
        if path:
            current_sheet["img"].save(path, "PDF", resolution=200.0)
            prev_status.config(text=f"Exported PDF: {os.path.basename(path)}")
            speak_text("Saved PDF!")

    def ask_parent_print_or_pdf(action_kind):
        play_ui_click()
        a = random.randint(4, 9)
        b = random.randint(3, 8)
        ans = a + b
        verb = "Print Card" if action_kind == "PRINT" else "Export PDF"

        dlg = tk.Toplevel(win)
        dlg.title("Parent Check")
        dlg.configure(bg="#fdf6e3")
        dlg.geometry("420x230+302+185")
        dlg.transient(win)
        dlg.grab_set()

        tk.Label(
            dlg, text=f"Parent Check to {verb}",
            font=(ui_font, 13, "bold"), bg="#fdf6e3", fg="#3e2723"
        ).pack(pady=(14, 4))

        tk.Label(
            dlg, text=f"What is {a} + {b}?",
            font=(ui_font, 13), bg="#fdf6e3", fg="#5c4d36"
        ).pack(pady=(2, 8))

        ent = tk.Entry(dlg, font=(ui_font, 16, "bold"), justify="center", width=8)
        ent.pack(pady=4)
        ent.focus_set()

        err_lbl = tk.Label(dlg, text="", font=(ui_font, 10, "bold"), bg="#fdf6e3", fg="#e53935")
        err_lbl.pack()

        def verify(event=None):
            if ent.get().strip() == str(ans):
                dlg.destroy()
                if action_kind == "PRINT":
                    _do_print_to_printer()
                else:
                    _do_export_pdf()
            else:
                play_uh_oh()
                err_lbl.config(text="Try again!")
                ent.delete(0, tk.END)

        ent.bind("<Return>", verify)

        btn_row = tk.Frame(dlg, bg="#fdf6e3")
        btn_row.pack(pady=10)
        tk.Button(
            btn_row, text=verb, command=verify,
            font=(ui_font, 11, "bold"), bg="#2e7d32" if action_kind == "PRINT" else "#8e24aa",
            fg="white", padx=14, pady=5, bd=0, cursor="hand2"
        ).pack(side=tk.LEFT, padx=8)
        tk.Button(
            btn_row, text="Cancel", command=dlg.destroy,
            font=(ui_font, 11, "bold"), bg="#6d4c41", fg="white", padx=14, pady=5, bd=0, cursor="hand2"
        ).pack(side=tk.LEFT, padx=8)

    act_btn = {"font": (ui_font, 11, "bold"), "fg": "white", "padx": 14, "pady": 4, "bd": 0, "takefocus": 0, "cursor": "hand2"}
    tk.Button(act_bar, text="🖨 Print", command=lambda: ask_parent_print_or_pdf("PRINT"), bg="#2e7d32", **act_btn).pack(side=tk.RIGHT, padx=4)
    tk.Button(act_bar, text="Export PDF", command=lambda: ask_parent_print_or_pdf("PDF"), bg="#8e24aa", **act_btn).pack(side=tk.RIGHT, padx=4)

    # Live US Letter Sheet Preview Canvas (showing half-sheet card + optional 2nd card)
    prev_wrap = tk.Frame(win, bg="#c5b89a", padx=6, pady=6)
    prev_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(4, 10))

    prev_canvas = tk.Canvas(prev_wrap, bg="#dfd3b8", highlightthickness=0)
    prev_canvas.pack(fill=tk.BOTH, expand=True)

    def refresh_preview(event=None):
        s1 = songs[sel1.get()]
        kind1_lbl.config(text=f"{sel1.get() + 1}/{len(songs)}: {s1['kind']}")
        c1 = render_music_card(s1, custom_title=title1_var.get(), show_letters=show_letters_var.get())

        c2 = None
        if two_up_var.get():
            s2 = songs[sel2.get()]
            kind2_lbl.config(text=f"{sel2.get() + 1}/{len(songs)}: {s2['kind']}")
            c2 = render_music_card(s2, custom_title=title2_var.get(), show_letters=show_letters_var.get())

        sheet = compose_print_sheet(c1, c2)
        current_sheet["img"] = sheet

        cw = max(200, prev_canvas.winfo_width())
        ch = max(140, prev_canvas.winfo_height())
        scale = min((cw - 16) / float(sheet.width), (ch - 16) / float(sheet.height))
        nw = max(80, int(sheet.width * scale))
        nh = max(60, int(sheet.height * scale))
        resized = sheet.resize((nw, nh), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(resized)
        preview_ref["photo"] = photo

        prev_canvas.delete("all")
        prev_canvas.create_image(cw // 2, ch // 2, image=photo, anchor="center")

    prev_canvas.bind("<Configure>", refresh_preview)
    refresh_preview()

# --- Startup & Main Window (1024x600 Fullscreen) ---
generate_xylo_sounds()

root = tk.Tk()
root.title("Pentatonic Xylophone & Loop Lab")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg="#e8dec5")

ui_font = "DejaVu Sans" if "DejaVu Sans" in tkfont.families() else "Helvetica"

# Top Bar
top_bar = tk.Frame(root, bg="#dfd3b8", pady=6)
top_bar.pack(fill=tk.X)

top_btn = {"font": (ui_font, 11, "bold"), "fg": "white", "padx": 10, "pady": 4, "takefocus": 0, "cursor": "hand2"}

free_btn = tk.Button(top_bar, text="Free Play", command=lambda: set_mode("FREE"), bg="#00897b", relief=tk.SUNKEN, bd=3, **top_btn)
free_btn.pack(side=tk.LEFT, padx=(10, 4))

echo_btn = tk.Button(top_bar, text="Echo Game", command=lambda: set_mode("ECHO"), bg="#546e7a", relief=tk.FLAT, bd=0, **top_btn)
echo_btn.pack(side=tk.LEFT, padx=4)

comp_btn = tk.Button(top_bar, text="Song Maker", command=lambda: set_mode("COMPOSE"), bg="#546e7a", relief=tk.FLAT, bd=0, **top_btn)
comp_btn.pack(side=tk.LEFT, padx=4)

scale_btn = tk.Button(
    top_bar,
    text="Scale: Simple" if is_simple_mode() else "Scale: Major 8",
    command=toggle_scale_mode,
    bg="#6d4c41" if is_simple_mode() else "#00897b",
    relief=tk.FLAT,
    bd=0,
    **top_btn,
)
scale_btn.pack(side=tk.LEFT, padx=(8, 4))

inst_btn = tk.Button(
    top_bar,
    text=f"Sound: {INSTRUMENT_LABELS.get(state.get('instrument', 'WOOD'), 'Wood')}",
    command=cycle_instrument,
    bg="#1e88e5",
    relief=tk.FLAT,
    bd=0,
    **top_btn,
)
inst_btn.pack(side=tk.LEFT, padx=(10, 4))

tempo_btn = tk.Button(
    top_bar,
    text=f"Speed: {TEMPOS[state.get('tempo_idx', 1)][0]}",
    command=cycle_tempo,
    bg="#fb8c00",
    relief=tk.FLAT,
    bd=0,
    **top_btn,
)
tempo_btn.pack(side=tk.LEFT, padx=4)

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", relief=tk.FLAT, bd=0, **top_btn).pack(side=tk.RIGHT, padx=(4, 10))
voice_btn = tk.Button(
    top_bar,
    text="\u266a Voice" if state.get("voice_on", True) else "\u2715 Muted",
    command=toggle_voice,
    bg="#00897b" if state.get("voice_on", True) else "#8d826c",
    relief=tk.FLAT,
    bd=0,
    **top_btn,
)
voice_btn.pack(side=tk.RIGHT, padx=4)

print_btn = tk.Button(
    top_bar,
    text="🖨 Print",
    command=open_print_preview,
    bg="#2e7d32",
    relief=tk.FLAT,
    bd=0,
    **top_btn,
)
print_btn.pack(side=tk.RIGHT, padx=4)

# Status / Prompt Banner
status_lbl = tk.Label(
    root,
    text=_default_free_status(),
    font=(ui_font, 11, "bold"),
    bg="#ede4ce",
    fg="#5c4d36",
    pady=4,
)
status_lbl.pack(fill=tk.X)

# Upper Half: 8-Bar Pentatonic Xylophone Canvas
xylo_wrap = tk.Frame(root, bg="#c5b89a", padx=4, pady=4)
xylo_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(6, 4))

xylo_canvas = tk.Canvas(xylo_wrap, bg="#fdf6e3", highlightthickness=0, cursor="hand2")
xylo_canvas.pack(fill=tk.BOTH, expand=True)
xylo_canvas.bind("<Configure>", draw_xylophone)
xylo_canvas.bind("<Motion>", on_xylo_motion)
xylo_canvas.bind("<Leave>", on_xylo_leave)
xylo_canvas.bind("<Button-1>", on_xylo_press)
xylo_canvas.bind("<B1-Motion>", on_xylo_drag)
xylo_canvas.bind("<ButtonRelease-1>", on_xylo_release)

# Lower Half (Mode 1): 8-Beat Pattern Loop Sequencer
sequencer_panel = tk.Frame(root, bg="#dfd3b8", padx=8, pady=6)
sequencer_panel.pack(fill=tk.BOTH, expand=True, padx=14, pady=(2, 10))

# Left Controls Column inside Sequencer
seq_ctrl = tk.Frame(sequencer_panel, bg="#dfd3b8")
seq_ctrl.pack(side=tk.LEFT, fill=tk.Y, padx=(2, 8))

play_once_btn = tk.Button(
    seq_ctrl,
    text="▶ PLAY",
    command=play_once,
    font=(ui_font, 15, "bold"),
    bg="#2e7d32",
    fg="white",
    pady=10,
    padx=12,
    bd=0,
    takefocus=0,
    cursor="hand2",
)
play_once_btn.pack(fill=tk.X, pady=(2, 4))

ctrl_btn = {"font": (ui_font, 10, "bold"), "fg": "white", "pady": 4, "padx": 10, "bd": 0, "takefocus": 0, "cursor": "hand2"}

loop_play_btn = tk.Button(seq_ctrl, text="↻ Loop", command=toggle_loop_playback, bg="#1565c0", **ctrl_btn)
loop_play_btn.pack(fill=tk.X, pady=(0, 4))

tk.Button(seq_ctrl, text="Starter Tune", command=load_preset_loop, bg="#8e24aa", **ctrl_btn).pack(fill=tk.X, pady=2)
loop_undo_btn = tk.Button(
    seq_ctrl,
    text="↶ Undo",
    command=undo_loop,
    bg="#607d8b",
    disabledforeground="#e0e0e0",
    state=tk.DISABLED,
    **ctrl_btn,
)
loop_undo_btn.pack(fill=tk.X, pady=2)

tk.Button(seq_ctrl, text="Clear Loop", command=clear_loop_grid, bg="#fb8c00", **ctrl_btn).pack(fill=tk.X, pady=(2, 2))

# Right 9x8 Interactive Canvas Grid inside Sequencer
seq_grid_wrap = tk.Frame(sequencer_panel, bg="#c5b89a", padx=3, pady=3)
seq_grid_wrap.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

seq_canvas = tk.Canvas(seq_grid_wrap, bg="#fdf6e3", height=230, highlightthickness=0, cursor="hand2")
seq_canvas.pack(fill=tk.BOTH, expand=True)
seq_canvas.bind("<Configure>", refresh_loop_grid_ui)
seq_canvas.bind("<Button-1>", on_seq_press)
seq_canvas.bind("<B1-Motion>", on_seq_drag)
seq_canvas.bind("<ButtonRelease-1>", on_seq_release)

# Lower Half (Mode 2): Echo Ear-Training Game Panel (hidden until Echo Game is selected)
echo_panel = tk.Frame(root, bg="#dfd3b8", padx=14, pady=12)

echo_top = tk.Frame(echo_panel, bg="#dfd3b8")
echo_top.pack(fill=tk.X, pady=(0, 8))

tk.Button(
    echo_top, text="◀ Tune",
    command=lambda: start_echo_level(state.get("echo_level_idx", 0) - 1, auto_play=True),
    font=(ui_font, 11, "bold"), bg="#2196f3", fg="white", padx=12, pady=5, bd=0, takefocus=0, cursor="hand2"
).pack(side=tk.LEFT, padx=4)

tk.Button(
    echo_top, text="Tune ▶",
    command=lambda: start_echo_level(state.get("echo_level_idx", 0) + 1, auto_play=True),
    font=(ui_font, 11, "bold"), bg="#2196f3", fg="white", padx=12, pady=5, bd=0, takefocus=0, cursor="hand2"
).pack(side=tk.LEFT, padx=4)

echo_title_lbl = tk.Label(echo_top, text="Level 1", font=(ui_font, 14, "bold"), bg="#dfd3b8", fg="#2b2b2b")
echo_title_lbl.pack(side=tk.LEFT, expand=True)

tk.Button(
    echo_top, text="♪ Hear Again",
    command=play_echo_demo,
    font=(ui_font, 13, "bold"), bg="#7b1fa2", fg="white", padx=16, pady=6, bd=0, takefocus=0, cursor="hand2"
).pack(side=tk.RIGHT, padx=6)

echo_slots_frame = tk.Frame(echo_panel, bg="#dfd3b8")
echo_slots_frame.pack(fill=tk.BOTH, expand=True, pady=6)

echo_slot_lbls = []
for i in range(6):
    echo_slots_frame.columnconfigure(i, weight=1, uniform="echoslot")
    lbl = tk.Label(
        echo_slots_frame,
        text="",
        font=(ui_font, 15, "bold"),
        bg="#ede4ce",
        fg="#6d5d44",
        relief=tk.RIDGE,
        bd=2,
    )
    lbl.grid(row=0, column=i, sticky="nsew", padx=8, pady=6)
    echo_slot_lbls.append(lbl)

# Full-Height (Mode 3): 32-Beat Multi-Page Song Maker Studio
compose_panel = tk.Frame(root, bg="#dfd3b8", padx=10, pady=8)

# Top 4-Page Visual Storyboard Strip
overview_canvas = tk.Canvas(compose_panel, bg="#dfd3b8", height=84, highlightthickness=0, cursor="hand2")
overview_canvas.pack(fill=tk.X, pady=(0, 6))
overview_canvas.bind("<Configure>", draw_comp_overview)
overview_canvas.bind("<Button-1>", on_overview_click)

# Main Body: Left Controls + Tall 8-Beat Page Editor
comp_body = tk.Frame(compose_panel, bg="#dfd3b8")
comp_body.pack(fill=tk.BOTH, expand=True)

comp_ctrl = tk.Frame(comp_body, bg="#dfd3b8")
comp_ctrl.pack(side=tk.LEFT, fill=tk.Y, padx=(2, 10))

comp_play_btn = tk.Button(
    comp_ctrl, text="▶ PLAY SONG", command=toggle_comp_playback,
    font=(ui_font, 14, "bold"), bg="#2e7d32", fg="white", pady=10, padx=10, bd=0, takefocus=0, cursor="hand2"
)
comp_play_btn.pack(fill=tk.X, pady=(2, 4))

tk.Button(
    comp_ctrl, text="▶ This Page", command=lambda: toggle_comp_playback(page_only=True),
    font=(ui_font, 11, "bold"), bg="#2e7d32", fg="white", pady=5, padx=8, bd=0, takefocus=0, cursor="hand2"
).pack(fill=tk.X, pady=(0, 6))

# Big Prev / Next Page Flip Buttons
nav_row = tk.Frame(comp_ctrl, bg="#dfd3b8")
nav_row.pack(fill=tk.X, pady=(0, 3))
tk.Button(
    nav_row, text="◀ Prev", command=lambda: set_comp_page(comp_page - 1),
    font=(ui_font, 11, "bold"), bg="#1565c0", fg="white", pady=5, padx=6, bd=0, takefocus=0, cursor="hand2"
).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
tk.Button(
    nav_row, text="Next ▶", command=lambda: set_comp_page(comp_page + 1),
    font=(ui_font, 11, "bold"), bg="#1565c0", fg="white", pady=5, padx=6, bd=0, takefocus=0, cursor="hand2"
).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(2, 0))

# Direct P1..P4 Page Buttons
page_row = tk.Frame(comp_ctrl, bg="#dfd3b8")
page_row.pack(fill=tk.X, pady=(0, 6))
comp_page_btns = []
for p in range(4):
    pb = tk.Button(
        page_row, text=f"P{p + 1}", command=lambda idx=p: set_comp_page(idx),
        font=(ui_font, 10, "bold"), bg="#00897b" if p == 0 else "#6d4c41", fg="white",
        relief=tk.SUNKEN if p == 0 else tk.FLAT, bd=3 if p == 0 else 0,
        padx=6, pady=4, takefocus=0, cursor="hand2"
    )
    pb.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=1)
    comp_page_btns.append(pb)

tk.Button(comp_ctrl, text="+ New Song", command=new_blank_long_song, bg="#00897b", **ctrl_btn).pack(fill=tk.X, pady=2)
my_songs_btn = tk.Button(comp_ctrl, text="★ Songs (1/1)", command=open_song_gallery, bg="#6d4c41", **ctrl_btn)
rename_song_btn = tk.Button(
    comp_ctrl,
    text="✎ Rename",
    command=rename_active_long_song,
    bg="#0288d1",
    **ctrl_btn,
)

def _update_rename_btn_visibility():
    if "rename_song_btn" not in globals():
        return
    if is_simple_mode():
        rename_song_btn.pack_forget()
    else:
        rename_song_btn.pack(fill=tk.X, pady=2, after=my_songs_btn)


my_songs_btn.pack(fill=tk.X, pady=2)
tk.Button(comp_ctrl, text="Full Song", command=load_full_song_preset, bg="#8e24aa", **ctrl_btn).pack(fill=tk.X, pady=2)
comp_undo_btn = tk.Button(
    comp_ctrl,
    text="↶ Undo",
    command=undo_comp,
    bg="#607d8b",
    disabledforeground="#e0e0e0",
    state=tk.DISABLED,
    **ctrl_btn,
)
comp_undo_btn.pack(fill=tk.X, pady=2)
tk.Button(comp_ctrl, text="Clear Song", command=clear_comp_grid, bg="#fb8c00", **ctrl_btn).pack(fill=tk.X, pady=(2, 2))

comp_grid_wrap = tk.Frame(comp_body, bg="#c5b89a", padx=3, pady=3)
comp_grid_wrap.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

comp_canvas = tk.Canvas(comp_grid_wrap, bg="#fdf6e3", highlightthickness=0, cursor="hand2")
comp_canvas.pack(fill=tk.BOTH, expand=True)
comp_canvas.bind("<Configure>", refresh_comp_grid_ui)
comp_canvas.bind("<Button-1>", on_comp_press)
comp_canvas.bind("<B1-Motion>", on_comp_drag)
comp_canvas.bind("<ButtonRelease-1>", on_comp_release)

root.bind_all("<KeyPress>", on_key_press)
_restore_autosaved_loop()
saved_page = state.get("comp_page", 0)
_load_active_long_song()
_update_rename_btn_visibility()
refresh_loop_grid_ui()
saved_mode = state.get("mode", "FREE")
if saved_mode in ("COMPOSE", "ECHO"):
    set_mode(saved_mode, speak=False)
set_comp_page(saved_page)
root.mainloop()

