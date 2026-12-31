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

    # Place-value Tens-Rods + Ones when count exceeds 60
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

    # Draw subtle 10-frame containers behind each row of 10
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

# --- Calculator Actions ---
def refresh_display():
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
    bonk_warning = False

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
    bonk_warning = False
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
    bonk_warning = False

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
        mul_btn.grid(row=2, column=3, sticky="nsew", padx=5, pady=5)
        div_btn.grid(row=3, column=3, sticky="nsew", padx=5, pady=5)
    else:
        mode_btn.config(text="Mode: Simple", bg="#78909c")
        mul_btn.grid_remove()
        div_btn.grid_remove()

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

# Top Control Bar (Settings & Quit only — Clear & Equals live on the right keypad)
top_bar = tk.Frame(root, bg="#dfd3b8", pady=7)
top_bar.pack(fill=tk.X)

top_btn_style = {"font": (ui_font_family, 12, "bold"), "fg": "white", "padx": 12, "pady": 4, "bd": 0, "takefocus": 0}

init_shape_name, _ = SHAPES[state["shape_idx"] % len(SHAPES)]
shape_btn = tk.Button(
    top_bar, text=f"Shape: {init_shape_name}", command=cycle_shape, bg="#2196f3", **top_btn_style
)
shape_btn.pack(side=tk.LEFT, padx=10)

voice_btn = tk.Button(top_bar, text="Voice: ON", command=toggle_voice, bg="#00897b", **top_btn_style)
voice_btn.pack(side=tk.LEFT, padx=6)

mode_btn = tk.Button(
    top_bar,
    text="Mode: Simple",
    command=toggle_mode,
    font=(ui_font_family, 10, "bold"),
    fg="white",
    bg="#78909c",
    padx=10,
    pady=5,
    bd=0,
    takefocus=0,
)
mode_btn.pack(side=tk.LEFT, padx=12)

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", **top_btn_style).pack(side=tk.RIGHT, padx=10)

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

tk.Button(
    keypad,
    text="=",
    command=press_equals,
    font=(ui_font_family, 32, "bold"),
    bg="#43a047",
    fg="white",
    activebackground="#388e3c",
    bd=0,
    takefocus=0,
).grid(row=4, column=2, columnspan=2, sticky="nsew", padx=5, pady=(6, 4))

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
apply_mode_ui()
root.bind("<KeyPress>", on_key_press)
root.after(150, refresh_display)

root.mainloop()
