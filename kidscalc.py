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

import tkinter as tk
import tkinter.font as tkfont
from tkinter import simpledialog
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
SOUND_DIR = os.path.join(BASE_DIR, "sounds_calc")
SETTINGS_FILE = os.path.join(BASE_DIR, "calc_settings.json")
os.makedirs(SOUND_DIR, exist_ok=True)

CLICK_SOUND = os.path.join(SOUND_DIR, "key_click.wav")
OP_SOUND = os.path.join(SOUND_DIR, "op_click.wav")
CHIME_SOUND = os.path.join(SOUND_DIR, "equals_chime.wav")
BONK_SOUND = os.path.join(SOUND_DIR, "bonk.wav")
CLEAR_SOUND = os.path.join(SOUND_DIR, "clear_swipe.wav")

MAX_VISUAL_ITEMS = 60

# Blocks first by default
SHAPES = [
    ("Blocks", "block"),
    ("Stars", "star"),
    ("Hearts", "heart"),
    ("Circles", "circle"),
]

# --- Built-In Mechanical & Playful Sound Generator ---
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

def generate_calc_sounds():
    rate = 44100

    if not os.path.exists(CLICK_SOUND):
        rng = random.Random(101)
        n = int(rate * 0.04)
        samples = []
        for i in range(n):
            t = i / rate
            snap = rng.uniform(-1.0, 1.0) * 0.65 * math.exp(-t * 320)
            body = math.sin(2 * math.pi * 240 * t) * 0.55 * math.exp(-t * 180)
            samples.append(snap + body)
        _write_wav(CLICK_SOUND, samples, rate)

    if not os.path.exists(OP_SOUND):
        rng = random.Random(202)
        n = int(rate * 0.055)
        samples = []
        for i in range(n):
            t = i / rate
            clack = rng.uniform(-1.0, 1.0) * 0.55 * math.exp(-t * 240)
            tone = math.sin(2 * math.pi * 420 * t) * 0.5 * math.exp(-t * 130)
            samples.append(clack + tone)
        _write_wav(OP_SOUND, samples, rate)

    if not os.path.exists(CHIME_SOUND):
        n = int(rate * 0.42)
        samples = []
        for i in range(n):
            t = i / rate
            note1 = math.sin(2 * math.pi * 1046.5 * t) * 0.45 * math.exp(-t * 8.0)
            note2 = 0.0
            if t >= 0.07:
                t2 = t - 0.07
                note2 = math.sin(2 * math.pi * 1568.0 * t2) * 0.50 * math.exp(-t2 * 7.5)
            samples.append(note1 + note2)
        _write_wav(CHIME_SOUND, samples, rate)

    if not os.path.exists(BONK_SOUND):
        n = int(rate * 0.28)
        samples = []
        for i in range(n):
            t = i / rate
            freq = 195.0 - 420.0 * t + 950.0 * (t ** 2)
            env = math.sin(min(1.0, t / 0.015) * (math.pi / 2)) * math.exp(-t * 9.5)
            wave_val = (
                0.65 * math.sin(2 * math.pi * freq * t) +
                0.25 * math.sin(2 * math.pi * (freq * 2.0) * t)
            )
            samples.append(wave_val * env)
        _write_wav(BONK_SOUND, samples, rate)

    if not os.path.exists(CLEAR_SOUND):
        rng = random.Random(303)
        n = int(rate * 0.09)
        samples = []
        for i in range(n):
            t = i / rate
            sweep = math.sin(2 * math.pi * (650 - 3800 * t) * t) * 0.4 * math.exp(-t * 45)
            brush = rng.uniform(-1.0, 1.0) * 0.3 * math.exp(-t * 70)
            samples.append(sweep + brush)
        _write_wav(CLEAR_SOUND, samples, rate)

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
                    [TTS_CMD, "-s", "145", "-p", "65", phrase],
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
    "advanced_mode": False,
    "voice_on": True,
    "shape_idx": 0,  # 0 = Blocks
    "stage": 1,      # 1 = Balance Scale, 2 = Frog Hop, 3 = Calculator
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

# --- Calculator Logic State ---
first_num = None
pending_op = None
current_input = "0"
just_evaluated = False
last_equation_text = ""
last_visual_op = None
bonk_warning = False

# --- Stage 1 (Balance Scale) & Stage 2 (Frog Hop) State ---
current_stage = state.get("stage", 1)
if current_stage not in (1, 2, 3):
    current_stage = 1

bal_left_terms = [5]      # e.g., [5] in Simple, [4, 3] in Advanced
bal_right_base = 2        # fixed orange tokens already on right pan
bal_guess_val = 0         # live blue tokens placed on right pan
bal_solved = False
bal_star_awarded = False
bal_stars = 0

frog_max = 10
frog_start = 2
frog_target = 6
frog_landed = None        # None = live preview only; integer = committed hop
frog_hop_dir = "+"        # "+" or "-"
frog_hop_mag = 0
frog_solved = False
frog_star_awarded = False
frog_stars = 0

frog_anim_active = False
frog_anim_pos = None      # float position along number line during hop
frog_anim_y_off = 0.0     # vertical bounce offset in pixels
frog_dance_phase = 0      # > 0 while celebrating at goal
frog_anim_after_id = None

def format_number(val):
    if abs(val) < 1e-9:
        return "0"
    if float(val).is_integer():
        return str(int(round(val)))
    return f"{val:.3f}".rstrip("0").rstrip(".")

def op_to_spoken(op):
    return {
        "+": "plus",
        "-": "minus",
        "*": "times",
        "/": "divided by",
    }.get(op, "")

def op_to_symbol(op):
    return {
        "+": "+",
        "-": "−",
        "*": "×",
        "/": "÷",
    }.get(op, op)

# --- Vector Shape Drawing Helper (Supports Solid & Dashed Ghost Outlines) ---
def draw_token(cx, cy, radius, shape_kind, fill_color, outline_color, ghost=False):
    r = max(6, radius)
    dash_pat = (4, 3) if ghost else None
    fill_arg = "" if ghost else fill_color
    width_arg = 2

    if shape_kind == "block":
        board.create_rectangle(
            cx - r, cy - r, cx + r, cy + r,
            fill=fill_arg, outline=outline_color, width=width_arg, dash=dash_pat
        )
        if not ghost and r >= 10:
            board.create_rectangle(
                cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3,
                outline="#ffffff", width=1
            )
    elif shape_kind == "circle":
        board.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            fill=fill_arg, outline=outline_color, width=width_arg, dash=dash_pat
        )
    elif shape_kind == "star":
        pts = []
        for k in range(10):
            angle = -math.pi / 2 + k * math.pi / 5
            rad = r * 1.12 if k % 2 == 0 else r * 0.48
            pts.extend([cx + rad * math.cos(angle), cy + rad * math.sin(angle)])
        board.create_polygon(
            pts, fill=fill_arg, outline=outline_color, width=width_arg, dash=dash_pat
        )
    elif shape_kind == "heart":
        pts = [
            cx, cy + r * 0.95,
            cx - r * 1.05, cy - r * 0.05,
            cx - r * 0.55, cy - r * 0.85,
            cx, cy - r * 0.35,
            cx + r * 0.55, cy - r * 0.85,
            cx + r * 1.05, cy - r * 0.05,
        ]
        board.create_polygon(
            pts, smooth=True, fill=fill_arg, outline=outline_color, width=width_arg, dash=dash_pat
        )

    if ghost:
        board.create_line(
            cx - r * 0.75, cy + r * 0.75, cx + r * 0.75, cy - r * 0.75,
            fill=outline_color, width=2
        )

# --- Visual Quantity Board Renderer ---
def draw_visual_board(event=None):
    board.delete("all")
    w = board.winfo_width()
    h = board.winfo_height()
    if w < 50 or h < 50:
        return

    if current_stage == 1:
        draw_balance_board(w, h)
        return
    if current_stage == 2:
        draw_frog_board(w, h)
        return

    # --- STAGE 3: Existing Calculator Visual Board (Unmodified) ---
    shape_name, shape_kind = SHAPES[state["shape_idx"] % len(SHAPES)]

    try:
        cur_val = float(current_input)
    except ValueError:
        cur_val = 0.0

    if bonk_warning:
        caption = "Oops! Can't go below 0 in Simple Mode!"
        cap_color = "#d32f2f"
    elif pending_op and not just_evaluated and first_num is not None:
        caption = f"{format_number(first_num)} {op_to_symbol(pending_op)} {current_input}"
        cap_color = "#4a4031"
    elif last_equation_text:
        caption = last_equation_text
        cap_color = "#2e7d32"
    else:
        count_int = int(round(abs(cur_val)))
        caption = f"{format_number(cur_val)} {shape_name.lower()}" if count_int != 1 else f"1 {shape_name[:-1].lower()}"
        cap_color = "#4a4031"

    board.create_text(
        w // 2, 24,
        text=caption,
        font=(ui_font_family, 16, "bold"),
        fill=cap_color,
    )

    active_op_info = None
    if pending_op is not None and not just_evaluated and first_num is not None:
        active_op_info = (pending_op, first_num, cur_val, None)
    elif just_evaluated and last_visual_op is not None:
        active_op_info = last_visual_op

    # 1. SUBTRACTION VISUALIZATION (Solid remaining + Dashed Ghost taken away)
    if active_op_info and active_op_info[0] == "-":
        _, a_val, b_val, _ = active_op_info
        a_int = int(round(max(0.0, a_val)))
        b_int = int(round(max(0.0, b_val)))
        total_slots = max(a_int, b_int)

        if 0 < total_slots <= MAX_VISUAL_ITEMS:
            draw_subtraction_grid(w, h, a_int, b_int, shape_kind)
            return

    # 2. MULTIPLICATION VISUALIZATION (Rows x Columns Array)
    if active_op_info and active_op_info[0] == "*":
        _, a_val, b_val, _ = active_op_info
        rows_n = int(round(abs(a_val)))
        cols_n = int(round(abs(b_val)))
        if 1 <= rows_n <= 10 and 1 <= cols_n <= 10 and rows_n * cols_n <= MAX_VISUAL_ITEMS:
            draw_multiplication_array(w, h, rows_n, cols_n, shape_kind, negative=(a_val * b_val < 0))
            return

    # 3. DIVISION VISUALIZATION (Sharing Dividend Equally Across Divisor Trays)
    if active_op_info and active_op_info[0] == "/":
        _, a_val, b_val, _ = active_op_info
        dividend = int(round(abs(a_val)))
        divisor = int(round(abs(b_val)))
        if 1 <= divisor <= 10 and 0 <= dividend <= MAX_VISUAL_ITEMS:
            draw_division_trays(w, h, dividend, divisor, shape_kind)
            return

    # 4. ADDITION & SINGLE-NUMBER TEN-FRAME GRID (with Tens-Rods for > 60)
    total_abs = abs(cur_val)
    count = int(round(total_abs))
    split_at = count
    if active_op_info and active_op_info[0] == "+":
        _, a_val, b_val, _ = active_op_info
        if a_val >= 0 and b_val >= 0:
            a_int = int(round(a_val))
            b_int = int(round(b_val))
            count = a_int + b_int
            split_at = a_int

    if count == 0:
        board.create_text(
            w // 2, h // 2,
            text="0\n(Empty!)",
            font=(ui_font_family, 22, "bold"),
            fill="#9e9078",
            justify=tk.CENTER,
        )
        return

    is_negative = cur_val < 0

    if count > MAX_VISUAL_ITEMS:
        tens = count // 10
        ones = count % 10
        if tens > 40:
            board.create_text(
                w // 2, h // 2,
                text=format_number(cur_val),
                font=(ui_font_family, 34, "bold"),
                fill="#6d5d46",
            )
            return

        board.create_text(
            w // 2, 46,
            text=f"{tens} tens + {ones} ones",
            font=(ui_font_family, 12, "bold"),
            fill="#6d5d46",
        )
        rod_cols = min(10, max(1, tens))
        rod_rows = (tens - 1) // 10 + 1
        left_w = w * 0.64 if ones > 0 else w - 48
        rod_w = min(22, max(10, (left_w - 36) / rod_cols - 6))
        rod_h = min(110, max(36, (h - 90) / rod_rows - 12))

        for t_i in range(tens):
            rr, cc = divmod(t_i, 10)
            rx0 = 26 + cc * (rod_w + 6)
            ry0 = 66 + rr * (rod_h + 10)
            fill_c = "#e53935" if is_negative else "#ff8f00"
            out_c = "#8e0000" if is_negative else "#b26a00"
            board.create_rectangle(rx0, ry0, rx0 + rod_w, ry0 + rod_h, fill=fill_c, outline=out_c, width=2)
            for seg in range(1, 10):
                sy = ry0 + (rod_h * seg) / 10.0
                board.create_line(rx0 + 2, sy, rx0 + rod_w - 2, sy, fill="#fff8e1", width=1)

        if ones > 0:
            ox_start = left_w + 22
            for o_i in range(ones):
                orow, ocol = divmod(o_i, 2)
                cx = ox_start + ocol * 36 + 16
                cy = 78 + orow * 38 + 14
                fill_c = "#e53935" if is_negative else "#1e88e5"
                out_c = "#8e0000" if is_negative else "#0d47a1"
                draw_token(cx, cy, 13, shape_kind, fill_c, out_c, ghost=False)
        return

    cols = 10
    rows = max(1, (count - 1) // cols + 1)
    pad_x = 26
    top_y = 56
    avail_w = w - pad_x * 2
    avail_h = h - top_y - 20

    cell_w = avail_w / cols
    cell_h = min(avail_h / max(rows, 3), 68)
    radius = max(8, min(int(min(cell_w, cell_h) * 0.36), 22))

    for r in range(rows):
        ry0 = top_y + r * cell_h + 3
        ry1 = top_y + (r + 1) * cell_h - 3
        board.create_rectangle(
            pad_x - 4, ry0, pad_x + cols * cell_w + 4, ry1,
            fill="#f7eed7", outline="#d7cbb0", width=1
        )
        board.create_line(
            pad_x + 5 * cell_w, ry0, pad_x + 5 * cell_w, ry1,
            fill="#d7cbb0", width=1, dash=(3, 3)
        )

    for idx in range(count):
        r = idx // cols
        c = idx % cols
        cx = pad_x + c * cell_w + cell_w / 2
        cy = top_y + r * cell_h + cell_h / 2

        if is_negative:
            fill_c, out_c = "#e53935", "#8e0000"
        elif idx < split_at:
            fill_c, out_c = "#ff8f00", "#b26a00"
        else:
            fill_c, out_c = "#1e88e5", "#0d47a1"

        draw_token(cx, cy, radius, shape_kind, fill_c, out_c, ghost=False)

def draw_subtraction_grid(w, h, start_count, take_count, shape_kind):
    remaining = max(0, start_count - take_count)
    deficit = max(0, take_count - start_count)
    total_slots = start_count + deficit

    cols = 10
    rows = max(1, (total_slots - 1) // cols + 1)
    pad_x = 26
    top_y = 64
    avail_w = w - pad_x * 2
    avail_h = h - top_y - 24

    cell_w = avail_w / cols
    cell_h = min(avail_h / max(rows, 3), 68)
    radius = max(8, min(int(min(cell_w, cell_h) * 0.36), 22))

    legend_text = f"Left: {remaining}   |   Taken away: {min(start_count, take_count)}"
    if deficit > 0:
        legend_text += f"   |   Below zero: -{deficit}"
    board.create_text(
        w // 2, 46,
        text=legend_text,
        font=(ui_font_family, 11, "bold"),
        fill="#6d5d46",
    )

    for idx in range(total_slots):
        r = idx // cols
        c = idx % cols
        cx = pad_x + c * cell_w + cell_w / 2
        cy = top_y + r * cell_h + cell_h / 2

        if idx < remaining:
            draw_token(cx, cy, radius, shape_kind, "#ff8f00", "#b26a00", ghost=False)
        elif idx < start_count:
            draw_token(cx, cy, radius, shape_kind, "", "#8c7d65", ghost=True)
        else:
            draw_token(cx, cy, radius, shape_kind, "#e53935", "#8e0000", ghost=False)

def draw_multiplication_array(w, h, rows_n, cols_n, shape_kind, negative=False):
    board.create_text(
        w // 2, 46,
        text=f"{rows_n} rows of {cols_n}",
        font=(ui_font_family, 12, "bold"),
        fill="#6a1b9a",
    )

    left_margin = 76
    right_margin = 24
    top_y = 66
    bottom_y = h - 20

    avail_w = w - left_margin - right_margin
    avail_h = bottom_y - top_y

    cell_w = avail_w / max(cols_n, 4)
    cell_h = avail_h / max(rows_n, 4)
    radius = max(7, min(int(min(cell_w, cell_h) * 0.35), 21))

    row_palette = [
        ("#ff8f00", "#b26a00"),
        ("#1e88e5", "#0d47a1"),
        ("#43a047", "#1b5e20"),
        ("#8e24aa", "#4a148c"),
        ("#00897b", "#004d40"),
    ]

    for r in range(rows_n):
        cy = top_y + r * cell_h + cell_h / 2
        board.create_text(
            left_margin - 12, cy,
            text=f"Row {r + 1}:",
            font=(ui_font_family, 10, "bold"),
            fill="#6d5d46",
            anchor="e",
        )
        fill_c, out_c = ("#e53935", "#8e0000") if negative else row_palette[r % len(row_palette)]
        for c in range(cols_n):
            cx = left_margin + c * cell_w + cell_w / 2
            draw_token(cx, cy, radius, shape_kind, fill_c, out_c, ghost=False)

def draw_division_trays(w, h, dividend, divisor, shape_kind):
    per_tray = dividend // divisor
    remainder = dividend % divisor

    subtitle = f"Share {dividend} equally into {divisor} groups → {per_tray} each"
    if remainder > 0:
        subtitle += f" ({remainder} left over)"
    board.create_text(
        w // 2, 46,
        text=subtitle,
        font=(ui_font_family, 11, "bold"),
        fill="#00695c",
    )

    top_y = 66
    rem_area_h = 64 if remainder > 0 else 14
    trays_h = h - top_y - rem_area_h

    cols = min(divisor, 5)
    rows = (divisor - 1) // cols + 1
    pad_x = 18
    tray_w = (w - pad_x * 2) / cols - 10
    tray_h = trays_h / rows - 10

    palette = [
        ("#00897b", "#004d40"),
        ("#1e88e5", "#0d47a1"),
        ("#ff8f00", "#b26a00"),
        ("#8e24aa", "#4a148c"),
        ("#43a047", "#1b5e20"),
    ]

    for t_idx in range(divisor):
        r = t_idx // cols
        c = t_idx % cols
        x0 = pad_x + c * (tray_w + 10) + 5
        y0 = top_y + r * (tray_h + 10) + 5
        x1 = x0 + tray_w
        y1 = y0 + tray_h

        board.create_rectangle(
            x0, y0, x1, y1,
            fill="#f4ebd0", outline="#b8a888", width=2
        )
        board.create_text(
            (x0 + x1) / 2, y0 + 12,
            text=f"Group {t_idx + 1}",
            font=(ui_font_family, 9, "bold"),
            fill="#6d5d46",
        )

        if per_tray > 0:
            sub_cols = min(per_tray, 5)
            sub_rows = (per_tray - 1) // sub_cols + 1
            inner_top = y0 + 22
            cell_w = (tray_w - 8) / sub_cols
            cell_h = (y1 - inner_top - 4) / sub_rows
            radius = max(5, min(int(min(cell_w, cell_h) * 0.34), 16))
            fill_c, out_c = palette[t_idx % len(palette)]

            for item in range(per_tray):
                sr = item // sub_cols
                sc = item % sub_cols
                ix = x0 + 4 + sc * cell_w + cell_w / 2
                iy = inner_top + sr * cell_h + cell_h / 2
                draw_token(ix, iy, radius, shape_kind, fill_c, out_c, ghost=False)

    if remainder > 0:
        ry0 = h - rem_area_h + 4
        ry1 = h - 10
        board.create_rectangle(
            24, ry0, w - 24, ry1,
            fill="#fff8e1", outline="#d84315", width=2, dash=(4, 3)
        )
        board.create_text(
            36, (ry0 + ry1) / 2,
            text="Left over:",
            font=(ui_font_family, 11, "bold"),
            fill="#d84315",
            anchor="w",
        )
        start_x = 135
        step_x = min(38, (w - start_x - 30) / max(remainder, 1))
        for rem_i in range(remainder):
            draw_token(
                start_x + rem_i * step_x, (ry0 + ry1) / 2,
                11, shape_kind, "#ff7043", "#bf360c", ghost=False
            )

# --- Stage 1: Balance Scale Logic & Renderer (Live-Tilting) ---
def _evaluate_balance_live(announce_unbalanced=False):
    global bal_guess_val, bal_solved, bal_star_awarded, bal_stars
    guess = int(current_input)
    bal_guess_val = guess
    left_total = sum(bal_left_terms)
    right_total = bal_right_base + guess

    if right_total == left_total:
        was_solved = bal_solved
        bal_solved = True
        equals_btn.config(text="Next Puzzle ➔", font=(ui_font_family, 18, "bold"))
        if not bal_star_awarded:
            bal_star_awarded = True
            bal_stars += 1
        if not was_solved:
            play_sound(CHIME_SOUND)
            speak_text(f"Balanced! {left_total} equals {right_total}!")
    else:
        bal_solved = False
        equals_btn.config(text="Check =", font=(ui_font_family, 24, "bold"))
        if announce_unbalanced:
            play_sound(BONK_SOUND)
            side_msg = "Too heavy!" if right_total > left_total else "Too light!"
            speak_text(f"{side_msg} Right side is {right_total}")

def new_balance_puzzle(speak=True):
    global bal_left_terms, bal_right_base, bal_guess_val, bal_solved, bal_star_awarded
    global current_input, bonk_warning

    bonk_warning = False
    bal_guess_val = 0
    bal_solved = False
    bal_star_awarded = False
    current_input = "0"
    if "equals_btn" in globals():
        equals_btn.config(text="Check =", font=(ui_font_family, 24, "bold"))

    if state["advanced_mode"]:
        total = random.randint(7, 16)
        a = random.randint(2, total - 2)
        b = total - a
        bal_left_terms = [a, b]
        bal_right_base = random.randint(1, min(9, total - 1))
    else:
        total = random.randint(1, 10)
        bal_left_terms = [total]
        bal_right_base = 0

    if speak:
        left_str = " + ".join(str(x) for x in bal_left_terms)
        if bal_right_base > 0:
            speak_text(f"Balance {left_str} equals {bal_right_base} plus how many?")
        else:
            speak_text(f"Make {total} on the right pan!")
    refresh_display()

def _draw_pan_tokens(cx, pan_y, groups, shape_kind):
    """Draws subitizable 5-wide stacks of tokens resting on a balance pan."""
    total_n = sum(cnt for cnt, _, _ in groups)
    if total_n <= 0:
        return
    cols = 5
    r = 12 if total_n <= 10 else 10
    step_x = r * 2.35
    step_y = r * 2.35

    flat = []
    for cnt, fill_c, out_c in groups:
        for _ in range(cnt):
            flat.append((fill_c, out_c))

    for idx, (fill_c, out_c) in enumerate(flat):
        row = idx // cols
        col = idx % cols
        row_count = min(cols, total_n - row * cols)
        x0 = cx - ((row_count - 1) * step_x) / 2.0
        tx = x0 + col * step_x
        ty = pan_y - r - 4 - row * step_y
        draw_token(tx, ty, r, shape_kind, fill_c, out_c, ghost=False)

def draw_balance_board(w, h):
    _, shape_kind = SHAPES[state["shape_idx"] % len(SHAPES)]
    left_total = sum(bal_left_terms)
    added = int(current_input)
    right_total = bal_right_base + added

    left_expr = " + ".join(str(x) for x in bal_left_terms)
    right_entry_str = "?" if (added == 0 and not bal_solved) else str(added)
    if bal_right_base > 0:
        eq_str = f"{left_expr}  =  {bal_right_base} + {right_entry_str}"
    else:
        eq_str = f"{left_expr}  =  {right_entry_str}"

    if bal_solved:
        banner = f"Balanced!  {eq_str}"
        ban_col = "#2e7d32"
    elif added > 0 and right_total > left_total:
        banner = f"Too heavy on the right! ({right_total} > {left_total})"
        ban_col = "#d84315"
    elif added > 0 and right_total < left_total:
        banner = f"Too light on the right! ({right_total} < {left_total})"
        ban_col = "#1565c0"
    else:
        banner = f"Make it level:  {eq_str}"
        ban_col = "#4a4031"

    board.create_text(w // 2, 24, text=banner, font=(ui_font_family, 15, "bold"), fill=ban_col)
    board.create_text(w - 18, 24, text=f"★ {bal_stars}", font=(ui_font_family, 13, "bold"), fill="#ef6c00", anchor="e")

    # Live tilt angle from current weight difference
    diff = right_total - left_total
    angle_deg = max(-14.0, min(14.0, diff * 2.8))
    rad = math.radians(angle_deg)

    fulcrum_x = w * 0.5
    fulcrum_y = h * 0.72
    beam_half = min(w * 0.34, 165.0)

    # Pedestal & Fulcrum Triangle
    board.create_rectangle(fulcrum_x - 56, fulcrum_y + 42, fulcrum_x + 56, fulcrum_y + 56, fill="#8d6e63", outline="#4e342e", width=2)
    board.create_polygon(
        fulcrum_x, fulcrum_y,
        fulcrum_x - 28, fulcrum_y + 42,
        fulcrum_x + 28, fulcrum_y + 42,
        fill="#ffb300", outline="#6d4c41", width=2
    )

    cmp_sym = "=" if diff == 0 else ("<" if left_total < right_total else ">")
    board.create_text(
        fulcrum_x, fulcrum_y + 26,
        text=cmp_sym,
        font=(ui_font_family, 13, "bold"),
        fill="#2e7d32" if diff == 0 else "#4e342e",
    )

    # Tilted Beam
    lx = fulcrum_x - beam_half * math.cos(rad)
    ly = fulcrum_y - beam_half * math.sin(rad)
    rx = fulcrum_x + beam_half * math.cos(rad)
    ry = fulcrum_y + beam_half * math.sin(rad)

    beam_col = "#43a047" if bal_solved else "#5d4037"
    board.create_line(lx, ly, rx, ry, fill=beam_col, width=8, capstyle=tk.ROUND)
    board.create_oval(fulcrum_x - 8, fulcrum_y - 8, fulcrum_x + 8, fulcrum_y + 8, fill="#fff8e1", outline="#4e342e", width=2)

    # Left & Right Hanging Pans
    pan_w = 136
    drop = 22
    right_lbl = (
        f"Right: {right_total}"
        if (added > 0 or bal_solved)
        else (f"Right: {bal_right_base} + ?" if bal_right_base > 0 else "Right: ?")
    )
    for side, px, py, total_lbl, groups in [
        ("L", lx, ly - drop, f"Left: {left_total}", [(left_total, "#ff8f00", "#b26a00")]),
        (
            "R", rx, ry - drop,
            right_lbl,
            [(bal_right_base, "#ff8f00", "#b26a00"), (added, "#1e88e5", "#0d47a1")],
        ),
    ]:
        board.create_line(px, py + drop, px, py, fill="#6d4c41", width=4)
        board.create_rectangle(
            px - pan_w / 2, py, px + pan_w / 2, py + 10,
            fill="#90caf9" if side == "R" else "#d7ccc8",
            outline="#1565c0" if side == "R" else "#5d4037",
            width=2,
        )
        _draw_pan_tokens(px, py, groups, shape_kind)
        board.create_text(
            px, py + drop + 22,
            text=total_lbl,
            font=(ui_font_family, 11, "bold"),
            fill="#4e342e",
        )

    hint = "Tap Next Puzzle ➔ or try other numbers!" if bal_solved else "Type a number or tap the right pan (+1)"
    board.create_text(w // 2, h - 18, text=hint, font=(ui_font_family, 11, "bold"), fill="#6d5d46")


# --- Stage 2: Number Line Frog Hop Logic & Renderer (Animated Hops + Happy Dance) ---
def _cancel_frog_anim():
    global frog_anim_active, frog_anim_pos, frog_anim_y_off, frog_dance_phase, frog_anim_after_id
    if frog_anim_after_id is not None:
        try:
            root.after_cancel(frog_anim_after_id)
        except Exception:
            pass
        frog_anim_after_id = None
    frog_anim_active = False
    frog_anim_pos = None
    frog_anim_y_off = 0.0
    frog_dance_phase = 0

def new_frog_puzzle(speak=True):
    global frog_max, frog_start, frog_target, frog_landed, frog_hop_dir, frog_hop_mag
    global frog_solved, frog_star_awarded, current_input, bonk_warning

    _cancel_frog_anim()
    bonk_warning = False
    frog_landed = None
    frog_hop_dir = "+"
    frog_hop_mag = 0
    frog_solved = False
    frog_star_awarded = False
    current_input = "0"
    if "equals_btn" in globals():
        equals_btn.config(text="Hop =", font=(ui_font_family, 26, "bold"))

    if state["advanced_mode"]:
        frog_max = 20
        frog_start = random.randint(2, 18)
        while True:
            step = random.choice([-7, -6, -5, -4, -3, -2, 2, 3, 4, 5, 6, 7, 8])
            cand = frog_start + step
            if 0 <= cand <= frog_max and cand != frog_start:
                frog_target = cand
                break
    else:
        frog_max = 10
        frog_start = random.randint(0, 7)
        frog_target = random.randint(frog_start + 1, min(10, frog_start + 6))

    if speak:
        speak_text(f"Frog is at {frog_start}. Hop to {frog_target}!")
    refresh_display()

def _start_frog_hop_animation(start_n, end_n, raw_landed):
    global frog_anim_active, frog_anim_pos, frog_anim_y_off, frog_dance_phase, frog_anim_after_id
    _cancel_frog_anim()

    if start_n == end_n:
        _finish_frog_hop(raw_landed)
        return

    frog_anim_active = True
    frog_anim_pos = float(start_n)
    frog_anim_y_off = 0.0
    step_dir = 1 if end_n > start_n else -1
    total_hops = abs(end_n - start_n)
    substeps_per_hop = 6
    total_frames = total_hops * substeps_per_hop
    arc_h = 34.0 if frog_max <= 10 else 26.0

    def tick(frame_idx):
        global frog_anim_active, frog_anim_pos, frog_anim_y_off, frog_anim_after_id
        if current_stage != 2 or not frog_anim_active:
            return
        if frame_idx >= total_frames:
            frog_anim_active = False
            frog_anim_pos = float(end_n)
            frog_anim_y_off = 0.0
            frog_anim_after_id = None
            _finish_frog_hop(raw_landed)
            return

        hop_idx = frame_idx // substeps_per_hop
        sub_t = (frame_idx % substeps_per_hop) / float(substeps_per_hop)
        if sub_t == 0.0:
            play_sound(CLICK_SOUND)

        frog_anim_pos = start_n + step_dir * (hop_idx + sub_t)
        frog_anim_y_off = -math.sin(math.pi * sub_t) * arc_h
        draw_visual_board()
        frog_anim_after_id = root.after(32, lambda: tick(frame_idx + 1))

    tick(0)

def _finish_frog_hop(raw_landed):
    global frog_landed, frog_solved, frog_star_awarded, frog_stars
    if raw_landed < 0 or raw_landed > frog_max:
        play_sound(BONK_SOUND)
        speak_text("Splash! Off the pond!")
        frog_landed = max(0, min(frog_max, raw_landed))
        refresh_display()
        return

    frog_landed = raw_landed
    if raw_landed == frog_target:
        frog_solved = True
        equals_btn.config(text="Next Puzzle ➔", font=(ui_font_family, 18, "bold"))
        if not frog_star_awarded:
            frog_star_awarded = True
            frog_stars += 1
        play_sound(CHIME_SOUND)
        speak_text(f"Yum! Landed on {raw_landed}!")
        refresh_display()
        _start_frog_happy_dance()
    else:
        play_sound(BONK_SOUND)
        speak_text(f"Landed on {raw_landed}. Try again!")
        refresh_display()

def _start_frog_happy_dance():
    global frog_dance_phase, frog_anim_y_off, frog_anim_after_id
    dance_frames = 18

    def dance_tick(step_i):
        global frog_dance_phase, frog_anim_y_off, frog_anim_after_id
        if current_stage != 2 or not frog_solved:
            frog_dance_phase = 0
            frog_anim_y_off = 0.0
            return
        if step_i >= dance_frames:
            frog_dance_phase = 0
            frog_anim_y_off = 0.0
            frog_anim_after_id = None
            draw_visual_board()
            return

        frog_dance_phase = step_i + 1
        frog_anim_y_off = -abs(math.sin(step_i * math.pi / 3.0)) * 18.0
        draw_visual_board()
        frog_anim_after_id = root.after(75, lambda: dance_tick(step_i + 1))

    dance_tick(0)

def _draw_hop_chain(x_for, line_y, start_n, end_n, color, dash_pat):
    """Draws individual 1-unit hop bumps between start_n and end_n so children can count each jump."""
    if start_n == end_n:
        return
    step = 1 if end_n > start_n else -1
    bump_h = 26 if frog_max <= 10 else 20
    for cur_n in range(start_n, end_n, step):
        nxt_n = cur_n + step
        x0 = x_for(cur_n)
        x1 = x_for(nxt_n)
        xm = (x0 + x1) / 2.0
        board.create_line(
            x0, line_y - 16,
            xm, line_y - 16 - bump_h,
            x1, line_y - 16,
            smooth=True, fill=color, width=3, dash=dash_pat
        )

def draw_frog_board(w, h):
    _, shape_kind = SHAPES[state["shape_idx"] % len(SHAPES)]
    diff = frog_target - frog_start
    need_sign = "+" if diff >= 0 else "−"

    if frog_anim_active:
        banner = "Boing! Hopping along..."
        ban_col = "#00695c"
    elif frog_solved:
        banner = f"Yum!  {frog_start} {need_sign} {abs(diff)} = {frog_target}"
        ban_col = "#2e7d32"
    elif frog_landed is not None:
        dir_word = "too far" if (diff > 0 and frog_landed > frog_target) or (diff < 0 and frog_landed < frog_target) else "short"
        banner = f"Landed on {frog_landed} ({dir_word}) — bug is at {frog_target}!"
        ban_col = "#d84315"
    else:
        prompt_op = "" if not state["advanced_mode"] else "(+ or −) "
        banner = f"Frog at {frog_start} → Hop {prompt_op}to {frog_target}!"
        ban_col = "#4a4031"

    board.create_text(w // 2, 24, text=banner, font=(ui_font_family, 15, "bold"), fill=ban_col)
    board.create_text(w - 18, 24, text=f"★ {frog_stars}", font=(ui_font_family, 13, "bold"), fill="#ef6c00", anchor="e")

    pad_x = 34
    line_y = h * 0.68
    usable_w = w - pad_x * 2
    step_w = usable_w / float(frog_max)

    def x_for(n):
        return pad_x + n * step_w

    # Pond Water Strip & Number Line
    board.create_rectangle(pad_x - 14, line_y + 6, w - pad_x + 14, line_y + 38, fill="#bbdefb", outline="#90caf9", width=1)
    board.create_line(pad_x, line_y, w - pad_x, line_y, fill="#37474f", width=3)

    for n in range(frog_max + 1):
        tx = x_for(n)
        is_key = (n in (frog_start, frog_target) or n == frog_landed or (frog_max == 20 and n % 5 == 0))
        tick_h = 11 if is_key else 6
        board.create_line(tx, line_y - tick_h, tx, line_y + tick_h, fill="#37474f", width=2 if is_key else 1)

        if frog_max <= 10 or n % 2 == 0 or n in (frog_start, frog_target, frog_landed):
            lbl_col = "#1b5e20" if n == frog_start else ("#d84315" if n == frog_target else "#4a4031")
            board.create_text(tx, line_y + 22, text=str(n), font=(ui_font_family, 10, "bold"), fill=lbl_col)

    # Start Lilypad & Target Treat Marker
    sx = x_for(frog_start)
    tx = x_for(frog_target)
    board.create_oval(sx - 18, line_y - 6, sx + 18, line_y + 6, fill="#81c784", outline="#2e7d32", width=2)
    board.create_oval(tx - 18, line_y - 6, tx + 18, line_y + 6, fill="#a5d6a7", outline="#2e7d32", width=2)

    if not frog_solved:
        draw_token(tx, line_y - 24, 13, shape_kind, "#ff7043", "#bf360c", ghost=False)

    # Live Preview Arc, Mid-Hop Trail, or Committed Hop Arc
    frog_pos = float(frog_start)
    typed_mag = int(current_input)
    if frog_anim_active and frog_anim_pos is not None:
        reached_n = int(round(frog_anim_pos))
        _draw_hop_chain(x_for, line_y, frog_start, reached_n, "#00897b", (4, 2))
        frog_pos = frog_anim_pos
    elif frog_landed is None and typed_mag > 0:
        delta = -typed_mag if frog_hop_dir == "-" else typed_mag
        preview_end = max(0, min(frog_max, frog_start + delta))
        _draw_hop_chain(x_for, line_y, frog_start, preview_end, "#0288d1", (3, 3))
        px = x_for(preview_end)
        board.create_oval(px - 8, line_y - 24, px + 8, line_y - 8, outline="#0288d1", width=2, dash=(3, 2))
    elif frog_landed is not None:
        clamped_land = max(0, min(frog_max, frog_landed))
        arc_col = "#2e7d32" if frog_solved else "#e53935"
        _draw_hop_chain(x_for, line_y, frog_start, clamped_land, arc_col, (6, 3))
        if clamped_land != frog_start:
            lx = x_for(clamped_land)
            sign_lbl = "+" if clamped_land > frog_start else "−"
            board.create_text(
                (sx + lx) / 2.0, line_y - 52,
                text=f"{sign_lbl}{abs(clamped_land - frog_start)}",
                font=(ui_font_family, 12, "bold"),
                fill=arc_col,
            )
        frog_pos = float(clamped_land)

    # Draw Friendly Frog Avatar (with Happy Dance Wiggle, Arms, and Sparkles!)
    dance_sway = 0.0
    if frog_dance_phase > 0:
        dance_sway = math.sin(frog_dance_phase * math.pi / 2.0) * 6.0

    fx = x_for(frog_pos) + dance_sway
    fy = line_y - 24 + frog_anim_y_off

    # Dancing arms & celebratory star sparkles when solved
    if frog_solved:
        arm_wave = math.sin(frog_dance_phase * math.pi / 2.0) * 9.0 if frog_dance_phase > 0 else 4.0
        board.create_line(fx - 15, fy, fx - 27, fy - 12 - arm_wave, fill="#2e7d32", width=4, capstyle=tk.ROUND)
        board.create_line(fx + 15, fy, fx + 27, fy - 12 + arm_wave, fill="#2e7d32", width=4, capstyle=tk.ROUND)
        if frog_dance_phase > 0:
            for sp_dx, sp_dy, sp_col in [(-30, -34, "#ffb300"), (30, -34, "#ff7043"), (0, -44, "#29b6f6")]:
                jitter = ((frog_dance_phase % 3) - 1) * 3
                draw_token(fx + sp_dx + jitter, fy + sp_dy - jitter, 6, "star", sp_col, "#ef6c00", ghost=False)

    board.create_oval(fx - 17, fy - 14, fx + 17, fy + 14, fill="#43a047", outline="#1b5e20", width=2)
    board.create_oval(fx - 12, fy - 20, fx - 3, fy - 11, fill="#ffffff", outline="#1b5e20", width=2)
    board.create_oval(fx + 3, fy - 20, fx + 12, fy - 11, fill="#ffffff", outline="#1b5e20", width=2)
    board.create_oval(fx - 9, fy - 17, fx - 6, fy - 14, fill="#1b5e20", outline="")
    board.create_oval(fx + 6, fy - 17, fx + 9, fy - 14, fill="#1b5e20", outline="")
    if frog_solved:
        board.create_oval(fx - 7, fy - 2, fx + 7, fy + 8, fill="#ff7043", outline="#1b5e20", width=2)
    else:
        board.create_arc(fx - 9, fy - 4, fx + 9, fy + 8, start=200, extent=140, style=tk.ARC, outline="#1b5e20", width=2)

    hint = "Tap Next Puzzle ➔ or try other jumps!" if frog_solved else (
        "Type hops (or tap the pond) and press Hop =" if not state["advanced_mode"] else "Choose + or −, enter hops, and press Hop ="
    )
    board.create_text(w // 2, h - 18, text=hint, font=(ui_font_family, 11, "bold"), fill="#6d5d46")

# --- Direct Touchpad / Canvas Click Support for Stages 1 & 2 ---
def on_board_click(event, delta_step=1):
    global current_input, frog_hop_dir, frog_landed, frog_solved
    _cancel_frog_anim()
    w = max(100, board.winfo_width())
    if current_stage == 1:
        # Clicking the right half of the balance board steps the right-pan blocks by +1 (or -1 on right-click)
        if event.x >= w * 0.48 or delta_step < 0:
            cur_n = int(current_input)
            nxt_n = max(0, min(20, cur_n + delta_step))
            if nxt_n == cur_n:
                play_sound(BONK_SOUND)
                return
            current_input = str(nxt_n)
            play_sound(CLICK_SOUND if delta_step > 0 else CLEAR_SOUND)
            speak_text(current_input)
            _evaluate_balance_live(announce_unbalanced=False)
            refresh_display()
    elif current_stage == 2:
        # Clicking along the number line aims the frog directly at that number!
        pad_x = 34
        usable_w = max(40.0, w - pad_x * 2)
        clicked_n = int(round(((event.x - pad_x) / usable_w) * frog_max))
        clicked_n = max(0, min(frog_max, clicked_n))
        diff = clicked_n - frog_start
        if diff < 0 and not state["advanced_mode"]:
            play_sound(BONK_SOUND)
            return
        frog_solved = False
        frog_landed = None
        equals_btn.config(text="Hop =", font=(ui_font_family, 26, "bold"))
        frog_hop_dir = "-" if diff < 0 else "+"
        current_input = str(abs(diff))
        play_sound(CLICK_SOUND)
        speak_text(f"{'minus ' if diff < 0 else ''}{abs(diff)}")
        refresh_display()

# --- Calculator & Mini-Game Actions ---
def refresh_display():
    if current_stage == 1:
        left_expr = " + ".join(str(x) for x in bal_left_terms)
        sub_display_var.set(f"{left_expr} = {bal_right_base} + ?" if bal_right_base > 0 else f"{left_expr} = ?")
        display_var.set(current_input)
        display_label.config(fg="#2e7d32" if bal_solved else "#1565c0", bg="#e8f5e9" if bal_solved else "#fdf6e3")
        draw_visual_board()
        return

    if current_stage == 2:
        sub_display_var.set(f"Frog {frog_start}  →  Bug {frog_target}")
        sign_txt = "−" if frog_hop_dir == "-" else "+"
        display_var.set(f"{sign_txt}{current_input}")
        display_label.config(fg="#2e7d32" if frog_solved else "#00695c", bg="#e8f5e9" if frog_solved else "#fdf6e3")
        draw_visual_board()
        return

    # --- Stage 3: Calculator Readout ---
    display_var.set(current_input)
    awaiting_second = pending_op is not None and not just_evaluated and first_num is not None and current_input == "0"
    if bonk_warning:
        display_label.config(fg="#c62828", bg="#ffebee")
    elif current_input.startswith("-"):
        display_label.config(fg="#b71c1c", bg="#fdf6e3")
    elif awaiting_second:
        display_label.config(fg="#9e9078", bg="#fdf6e3")
    else:
        display_label.config(fg="#2b2b2b", bg="#fdf6e3")

    if pending_op and not just_evaluated and first_num is not None:
        sub_display_var.set(f"{format_number(first_num)} {op_to_symbol(pending_op)}")
    elif last_equation_text:
        sub_display_var.set(last_equation_text)
    else:
        sub_display_var.set("")

    draw_visual_board()

def press_digit(d):
    global current_input, just_evaluated, last_equation_text, last_visual_op, bonk_warning
    global bal_solved, frog_landed, frog_solved
    bonk_warning = False

    if current_stage == 1:
        # Start a fresh guess if the previous entry already solved the puzzle
        if bal_solved:
            current_input = "0"
        if len(current_input) >= 2 and current_input != "0":
            play_sound(BONK_SOUND)
            return
        val_str = d if current_input == "0" else current_input + d
        if int(val_str) > 20:
            play_sound(BONK_SOUND)
            return
        current_input = val_str
        play_sound(CLICK_SOUND)
        speak_text(current_input)
        _evaluate_balance_live(announce_unbalanced=False)
        refresh_display()
        return

    if current_stage == 2:
        _cancel_frog_anim()
        if frog_solved:
            frog_solved = False
            current_input = "0"
            equals_btn.config(text="Hop =", font=(ui_font_family, 26, "bold"))
        if len(current_input) >= 2 and current_input != "0":
            play_sound(BONK_SOUND)
            return
        val_str = d if current_input == "0" else current_input + d
        if int(val_str) > 20:
            play_sound(BONK_SOUND)
            return
        current_input = val_str
        frog_landed = None
        play_sound(CLICK_SOUND)
        speak_text(current_input)
        refresh_display()
        return

    if just_evaluated:
        current_input = d
        just_evaluated = False
        last_equation_text = ""
        last_visual_op = None
    else:
        digits_only = current_input.lstrip("-")
        if len(digits_only) >= 4 and current_input != "0":
            play_sound(BONK_SOUND)
            return
        if current_input == "0":
            current_input = d
        elif current_input == "-0":
            current_input = "-" + d
        else:
            current_input += d

    play_sound(CLICK_SOUND)
    spoken_num = f"minus {current_input[1:]}" if current_input.startswith("-") else current_input
    speak_text(spoken_num)
    refresh_display()

def press_backspace():
    global current_input, just_evaluated, last_visual_op, bonk_warning
    global frog_landed, frog_solved
    bonk_warning = False

    if current_stage == 1:
        current_input = "0" if len(current_input) <= 1 else current_input[:-1]
        play_sound(CLEAR_SOUND)
        speak_text(current_input)
        _evaluate_balance_live(announce_unbalanced=False)
        refresh_display()
        return

    if current_stage == 2:
        _cancel_frog_anim()
        current_input = "0" if len(current_input) <= 1 else current_input[:-1]
        frog_landed = None
        frog_solved = False
        equals_btn.config(text="Hop =", font=(ui_font_family, 26, "bold"))
        play_sound(CLEAR_SOUND)
        speak_text(current_input)
        refresh_display()
        return

    if just_evaluated:
        just_evaluated = False
        last_visual_op = None
    if len(current_input) <= 1 or (len(current_input) == 2 and current_input.startswith("-")):
        current_input = "0"
    else:
        current_input = current_input[:-1]
    play_sound(CLEAR_SOUND)
    spoken_num = f"minus {current_input[1:]}" if current_input.startswith("-") else current_input
    speak_text(spoken_num)
    refresh_display()

def press_clear():
    global first_num, pending_op, current_input, just_evaluated, last_equation_text, last_visual_op, bonk_warning
    if current_stage == 1:
        play_sound(CLEAR_SOUND)
        current_input = "0"
        speak_text("Clear")
        _evaluate_balance_live(announce_unbalanced=False)
        refresh_display()
        return
    if current_stage == 2:
        _cancel_frog_anim()
        play_sound(CLEAR_SOUND)
        current_input = "0"
        globals()["frog_landed"] = None
        globals()["frog_solved"] = False
        equals_btn.config(text="Hop =", font=(ui_font_family, 26, "bold"))
        speak_text("Clear")
        refresh_display()
        return

    first_num = None
    pending_op = None
    current_input = "0"
    just_evaluated = False
    last_equation_text = ""
    last_visual_op = None
    bonk_warning = False
    play_sound(CLEAR_SOUND)
    speak_text("Clear")
    refresh_display()

def press_operator(op):
    global first_num, pending_op, current_input, just_evaluated, last_equation_text, last_visual_op, bonk_warning
    global frog_hop_dir, frog_landed, frog_solved
    bonk_warning = False

    if current_stage == 1:
        return

    if current_stage == 2:
        _cancel_frog_anim()
        if op in ("+", "-"):
            if op == "-" and not state["advanced_mode"]:
                return
            frog_hop_dir = op
            frog_landed = None
            frog_solved = False
            equals_btn.config(text="Hop =", font=(ui_font_family, 26, "bold"))
            play_sound(OP_SOUND)
            speak_text("plus" if op == "+" else "minus")
            refresh_display()
        return

    if op in ("*", "/") and not state["advanced_mode"]:
        return

    if pending_op is not None and not just_evaluated and first_num is not None:
        press_equals(silent=True)

    try:
        first_num = float(current_input)
    except ValueError:
        first_num = 0.0

    pending_op = op
    current_input = "0"
    just_evaluated = False
    last_equation_text = ""
    last_visual_op = None
    play_sound(OP_SOUND)
    speak_text(op_to_spoken(op))
    refresh_display()

def press_equals(silent=False):
    global first_num, pending_op, current_input, just_evaluated, last_equation_text, last_visual_op, bonk_warning
    global frog_landed, frog_hop_mag, frog_solved, frog_star_awarded, frog_stars

    if current_stage == 1:
        if bal_solved:
            play_sound(OP_SOUND)
            new_balance_puzzle(speak=True)
            return
        _evaluate_balance_live(announce_unbalanced=True)
        refresh_display()
        return

    if current_stage == 2:
        if frog_anim_active:
            return
        if frog_solved:
            play_sound(OP_SOUND)
            new_frog_puzzle(speak=True)
            return
        mag = int(current_input)
        frog_hop_mag = mag
        delta = -mag if frog_hop_dir == "-" else mag
        raw_landed = frog_start + delta
        clamped_end = max(0, min(frog_max, raw_landed))
        _start_frog_hop_animation(frog_start, clamped_end, raw_landed)
        return

    # --- Stage 3: Existing Calculator Equals ---
    if pending_op is None or first_num is None:
        return

    try:
        second_num = float(current_input)
    except ValueError:
        second_num = 0.0

    a_val = first_num
    b_val = second_num
    a_str = format_number(a_val)
    b_str = format_number(b_val)
    op = pending_op

    # Division by zero guard
    if op == "/" and abs(b_val) < 1e-9:
        bonk_warning = True
        current_input = "0"
        first_num = None
        pending_op = None
        just_evaluated = True
        last_equation_text = "Can't divide by zero!"
        last_visual_op = None
        play_sound(BONK_SOUND)
        speak_text("Oops! Can't divide by zero")
        refresh_display()
        return

    if op == "+":
        result = a_val + b_val
    elif op == "-":
        result = a_val - b_val
    elif op == "*":
        result = a_val * b_val
    elif op == "/":
        result = a_val / b_val
    else:
        result = b_val

    # Simple Mode guardrail: block negative numbers with a playful bonk!
    if result < -1e-9 and not state["advanced_mode"]:
        bonk_warning = True
        current_input = "0"
        first_num = None
        pending_op = None
        just_evaluated = True
        last_equation_text = f"{a_str} − {b_str} → 0"
        last_visual_op = None
        play_sound(BONK_SOUND)
        if not silent:
            speak_text("Bonk! Zero!")
        refresh_display()
        return

    bonk_warning = False
    res_str = format_number(result)
    last_equation_text = f"{a_str} {op_to_symbol(op)} {b_str} = {res_str}"
    last_visual_op = (op, a_val, b_val, result)
    current_input = res_str
    first_num = None
    pending_op = None
    just_evaluated = True

    if not silent:
        play_sound(CHIME_SOUND)
        spoken_res = f"minus {res_str[1:]}" if res_str.startswith("-") else res_str
        speak_text(f"{a_str} {op_to_spoken(op)} {b_str} equals {spoken_res}")
    refresh_display()

# --- Top Bar Toggles ---
def toggle_mode():
    global bonk_warning
    if not state["advanced_mode"]:
        a, b = random.randint(4, 12), random.randint(4, 12)
        ans = simpledialog.askinteger(
            "Parent Check",
            f"Unlock Advanced Mode (×, ÷, and negative numbers):\n\nWhat is {a} + {b}?",
            parent=root,
        )
        if ans != a + b:
            if ans is not None:
                play_sound(BONK_SOUND)
            return

    state["advanced_mode"] = not state["advanced_mode"]
    save_settings()
    bonk_warning = False

    if not state["advanced_mode"] and pending_op in ("*", "/"):
        press_clear()

    apply_mode_ui()
    play_sound(OP_SOUND)
    speak_text("Advanced mode" if state["advanced_mode"] else "Simple mode")

def apply_mode_ui():
    if state["advanced_mode"]:
        mode_btn.config(text="Mode: Advanced", bg="#5e35b1")
    else:
        mode_btn.config(text="Mode: Simple", bg="#78909c")

    # Style + and - buttons to reflect whether they are active in the current stage/mode
    if current_stage == 1:
        plus_btn.config(bg="#d7cbb0", fg="#8c7d65", activebackground="#d7cbb0")
        minus_btn.config(bg="#d7cbb0", fg="#8c7d65", activebackground="#d7cbb0")
    elif current_stage == 2:
        plus_btn.config(bg="#ff8f00", fg="white", activebackground="#ef6c00")
        if state["advanced_mode"]:
            minus_btn.config(bg="#1e88e5", fg="white", activebackground="#1565c0")
        else:
            minus_btn.config(bg="#d7cbb0", fg="#8c7d65", activebackground="#d7cbb0")
    else:
        plus_btn.config(bg="#ff8f00", fg="white", activebackground="#ef6c00")
        minus_btn.config(bg="#1e88e5", fg="white", activebackground="#1565c0")

    if current_stage == 3 and state["advanced_mode"]:
        mul_btn.grid(row=2, column=3, sticky="nsew", padx=5, pady=5)
        div_btn.grid(row=3, column=3, sticky="nsew", padx=5, pady=5)
    else:
        mul_btn.grid_remove()
        div_btn.grid_remove()

    if current_stage == 1:
        new_balance_puzzle(speak=False)
    elif current_stage == 2:
        new_frog_puzzle(speak=False)

def next_stage_puzzle():
    play_sound(OP_SOUND)
    if current_stage == 1:
        new_balance_puzzle(speak=True)
    elif current_stage == 2:
        new_frog_puzzle(speak=True)

def set_stage(stage_num, speak=True):
    global current_stage, current_input, bonk_warning
    _cancel_frog_anim()
    current_stage = stage_num
    state["stage"] = stage_num
    save_settings()
    bonk_warning = False

    stage_colors = {
        1: ("#ef6c00", "#8d826c"),
        2: ("#2e7d32", "#8d826c"),
        3: ("#1565c0", "#8d826c"),
    }
    for s_idx, btn in stage_btns.items():
        active_bg, idle_bg = stage_colors[s_idx]
        btn.config(bg=active_bg if s_idx == current_stage else idle_bg)

    if current_stage == 1:
        equals_btn.config(text="Check =", font=(ui_font_family, 24, "bold"))
        new_puzzle_btn.pack(side=tk.LEFT, padx=6)
        apply_mode_ui()
        new_balance_puzzle(speak=speak)
    elif current_stage == 2:
        equals_btn.config(text="Hop =", font=(ui_font_family, 26, "bold"))
        new_puzzle_btn.pack(side=tk.LEFT, padx=6)
        apply_mode_ui()
        new_frog_puzzle(speak=speak)
    else:
        equals_btn.config(text="=", font=(ui_font_family, 32, "bold"))
        new_puzzle_btn.pack_forget()
        current_input = "0"
        apply_mode_ui()
        if speak:
            play_sound(OP_SOUND)
            speak_text("Calculator")
        refresh_display()

def toggle_voice():
    state["voice_on"] = not state["voice_on"]
    save_settings()
    apply_voice_ui()
    play_sound(CLICK_SOUND)
    if state["voice_on"]:
        speak_text("Voice on")

def apply_voice_ui():
    if state["voice_on"]:
        voice_btn.config(text="Voice: ON", bg="#00897b")
    else:
        voice_btn.config(text="Voice: OFF", bg="#8d826c")

def cycle_shape():
    state["shape_idx"] = (state["shape_idx"] + 1) % len(SHAPES)
    save_settings()
    shape_name, _ = SHAPES[state["shape_idx"]]
    shape_btn.config(text=f"Shape: {shape_name}")
    play_sound(CLICK_SOUND)
    speak_text(shape_name)
    draw_visual_board()

def quit_app():
    save_settings()
    root.destroy()

# --- Keyboard Support ---
def on_key_press(event):
    ch = event.char
    ks = event.keysym

    if ch in "0123456789" and len(ch) == 1:
        press_digit(ch)
        return "break"
    if ch == "+" or ks == "KP_Add":
        press_operator("+")
        return "break"
    if ch == "-" or ks == "KP_Subtract":
        press_operator("-")
        return "break"
    if ch in ("*", "x", "X") or ks == "KP_Multiply":
        if state["advanced_mode"]:
            press_operator("*")
        return "break"
    if ch == "/" or ks == "KP_Divide":
        if state["advanced_mode"]:
            press_operator("/")
        return "break"
    if ch == "=" or ks in ("Return", "KP_Enter"):
        press_equals()
        return "break"
    if ks in ("BackSpace", "Delete"):
        press_backspace()
        return "break"
    if ks == "Escape" or ch in ("c", "C"):
        press_clear()
        return "break"

# --- Generate Sounds on First Run ---
generate_calc_sounds()

# --- Main Window Setup (1024x600 Fullscreen) ---
root = tk.Tk()
root.title("Kid Calculator")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg="#e8dec5")

ui_font_family = "DejaVu Sans" if "DejaVu Sans" in tkfont.families() else "Helvetica"

# Top Control Bar (Stages 1-3 + Settings & Quit)
top_bar = tk.Frame(root, bg="#dfd3b8", pady=7)
top_bar.pack(fill=tk.X)

top_btn_style = {"font": (ui_font_family, 11, "bold"), "fg": "white", "padx": 10, "pady": 4, "bd": 0, "takefocus": 0}

stage_btns = {}
for s_num, s_label in [(1, "1: Balance"), (2, "2: Frog Hop"), (3, "3: Calculator")]:
    b = tk.Button(
        top_bar,
        text=s_label,
        command=lambda n=s_num: set_stage(n, speak=True),
        bg="#8d826c",
        **top_btn_style,
    )
    b.pack(side=tk.LEFT, padx=(8 if s_num == 1 else 3, 3))
    stage_btns[s_num] = b

new_puzzle_btn = tk.Button(
    top_bar, text="New Puzzle", command=next_stage_puzzle, bg="#00897b", **top_btn_style
)

init_shape_name, _ = SHAPES[state["shape_idx"] % len(SHAPES)]
shape_btn = tk.Button(
    top_bar, text=f"Shape: {init_shape_name}", command=cycle_shape, bg="#2196f3", **top_btn_style
)
shape_btn.pack(side=tk.LEFT, padx=(10, 4))

voice_btn = tk.Button(top_bar, text="Voice: ON", command=toggle_voice, bg="#00897b", **top_btn_style)
voice_btn.pack(side=tk.LEFT, padx=4)

mode_btn = tk.Button(
    top_bar,
    text="Mode: Simple",
    command=toggle_mode,
    font=(ui_font_family, 10, "bold"),
    fg="white",
    bg="#78909c",
    padx=8,
    pady=5,
    bd=0,
    takefocus=0,
)
mode_btn.pack(side=tk.LEFT, padx=4)

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", **top_btn_style).pack(side=tk.RIGHT, padx=8)

# Main Workspace Split
main_area = tk.Frame(root, bg="#e8dec5", padx=14, pady=12)
main_area.pack(expand=True, fill=tk.BOTH)
main_area.columnconfigure(0, weight=5)
main_area.columnconfigure(1, weight=5)
main_area.rowconfigure(0, weight=1)

# Left Half: Visual Quantity Canvas
board_frame = tk.Frame(main_area, bg="#c5b89a", padx=2, pady=2)
board_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

board = tk.Canvas(board_frame, bg="#fdf6e3", highlightthickness=0)
board.pack(expand=True, fill=tk.BOTH)
board.bind("<Configure>", draw_visual_board)
board.bind("<Button-1>", lambda e: on_board_click(e, 1))
board.bind("<Button-3>", lambda e: on_board_click(e, -1))

# Right Half: Digital Readout + Oversized 5-Row Keypad
right_panel = tk.Frame(main_area, bg="#e8dec5")
right_panel.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
right_panel.rowconfigure(0, weight=2)
right_panel.rowconfigure(1, weight=8)
right_panel.columnconfigure(0, weight=1)

display_box = tk.Frame(right_panel, bg="#c5b89a", padx=2, pady=2)
display_box.grid(row=0, column=0, sticky="nsew", pady=(0, 8))

display_inner = tk.Frame(display_box, bg="#fdf6e3", padx=16, pady=4)
display_inner.pack(expand=True, fill=tk.BOTH)

sub_display_var = tk.StringVar(value="")
tk.Label(
    display_inner,
    textvariable=sub_display_var,
    font=(ui_font_family, 13, "bold"),
    bg="#fdf6e3",
    fg="#8c7d65",
    anchor="e",
).pack(fill=tk.X)

display_var = tk.StringVar(value="0")
display_label = tk.Label(
    display_inner,
    textvariable=display_var,
    font=(ui_font_family, 38, "bold"),
    bg="#fdf6e3",
    fg="#2b2b2b",
    anchor="e",
)
display_label.pack(expand=True, fill=tk.BOTH)

# Keypad Grid (5 rows x 4 columns)
keypad = tk.Frame(right_panel, bg="#e8dec5")
keypad.grid(row=1, column=0, sticky="nsew")
for r in range(4):
    keypad.rowconfigure(r, weight=10)
keypad.rowconfigure(4, weight=13)  # Extra tall bottom action row for Clear & Equals
for c in range(4):
    keypad.columnconfigure(c, weight=1)

num_style = {
    "font": (ui_font_family, 24, "bold"),
    "bg": "#fdf6e3",
    "fg": "#2b2b2b",
    "activebackground": "#efe4c8",
    "bd": 0,
    "relief": tk.FLAT,
    "takefocus": 0,
}

digit_layout = [
    ("7", 0, 0), ("8", 0, 1), ("9", 0, 2),
    ("4", 1, 0), ("5", 1, 1), ("6", 1, 2),
    ("1", 2, 0), ("2", 2, 1), ("3", 2, 2),
]

for digit, r, c in digit_layout:
    tk.Button(
        keypad, text=digit, command=lambda d=digit: press_digit(d), **num_style
    ).grid(row=r, column=c, sticky="nsew", padx=5, pady=5)

# Wide "0" (cols 0-1) and Backspace (col 2) on Row 3
tk.Button(
    keypad, text="0", command=lambda: press_digit("0"), **num_style
).grid(row=3, column=0, columnspan=2, sticky="nsew", padx=5, pady=5)

tk.Button(
    keypad,
    text="⌫",
    command=press_backspace,
    font=(ui_font_family, 22, "bold"),
    bg="#d7cbb0",
    fg="#3b3222",
    activebackground="#c7b99b",
    bd=0,
    takefocus=0,
).grid(row=3, column=2, sticky="nsew", padx=5, pady=5)

# Extra-Large Clear (cols 0-1) and Equals (cols 2-3) on Row 4
tk.Button(
    keypad,
    text="Clear (C)",
    command=press_clear,
    font=(ui_font_family, 22, "bold"),
    bg="#fb8c00",
    fg="white",
    activebackground="#ef6c00",
    bd=0,
    takefocus=0,
).grid(row=4, column=0, columnspan=2, sticky="nsew", padx=5, pady=(6, 4))

equals_btn = tk.Button(
    keypad,
    text="=",
    command=press_equals,
    font=(ui_font_family, 32, "bold"),
    bg="#43a047",
    fg="white",
    activebackground="#388e3c",
    bd=0,
    takefocus=0,
)
equals_btn.grid(row=4, column=2, columnspan=2, sticky="nsew", padx=5, pady=(6, 4))

# Operator Column (Column 3, Rows 0-3)
op_font = (ui_font_family, 25, "bold")

plus_btn = tk.Button(
    keypad, text="+", command=lambda: press_operator("+"),
    font=op_font, bg="#ff8f00", fg="white", activebackground="#ef6c00", bd=0, takefocus=0
)
plus_btn.grid(row=0, column=3, sticky="nsew", padx=5, pady=5)

minus_btn = tk.Button(
    keypad, text="−", command=lambda: press_operator("-"),
    font=op_font, bg="#1e88e5", fg="white", activebackground="#1565c0", bd=0, takefocus=0
)
minus_btn.grid(row=1, column=3, sticky="nsew", padx=5, pady=5)

mul_btn = tk.Button(
    keypad, text="×", command=lambda: press_operator("*"),
    font=op_font, bg="#8e24aa", fg="white", activebackground="#6a1b9a", bd=0, takefocus=0
)

div_btn = tk.Button(
    keypad, text="÷", command=lambda: press_operator("/"),
    font=op_font, bg="#00897b", fg="white", activebackground="#00695c", bd=0, takefocus=0
)

apply_voice_ui()
root.bind("<KeyPress>", on_key_press)
root.after(150, lambda: set_stage(current_stage, speak=False))

root.mainloop()