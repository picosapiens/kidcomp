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
import time
import random
import math
import wave
import struct
import shutil
import subprocess
import platform
import zlib

# --- Paths & Setup ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DRAWINGS_DIR = os.path.join(BASE_DIR, "drawings")
STATE_FILE = os.path.join(DRAWINGS_DIR, ".last_active")
SOUND_DIR = os.path.join(BASE_DIR, "sounds_paint")
SETTINGS_FILE = os.path.join(BASE_DIR, "paint_settings.json")
ICON_FILE = os.path.join(BASE_DIR, "kidspaint_96.png")

os.makedirs(DRAWINGS_DIR, exist_ok=True)
os.makedirs(SOUND_DIR, exist_ok=True)

STAMP_SOUND = os.path.join(SOUND_DIR, "stamp.wav")
UNDO_SOUND = os.path.join(SOUND_DIR, "undo.wav")
NEW_SOUND = os.path.join(SOUND_DIR, "new_sheet.wav")
CLICK_SOUND = os.path.join(SOUND_DIR, "click.wav")

# --- Pure-Python PNG Writer (for 96x96 Icon) ---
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

def generate_paint_icon():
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
                set_px(x, y, 253, 246, 227)

    dots = [
        (24, 24, 229, 57, 53),
        (48, 24, 255, 179, 0),
        (72, 24, 30, 136, 229),
    ]
    for dx, dy, r, g, b in dots:
        for y in range(dy - 9, dy + 10):
            for x in range(dx - 9, dx + 10):
                if (x - dx) ** 2 + (y - dy) ** 2 <= 81:
                    set_px(x, y, r, g, b)

    for t in range(0, 56):
        cx = 24 + t
        cy = 76 - int(t * 0.72)
        rad = 6 if t < 38 else 9
        col = (141, 110, 99) if t < 36 else (67, 160, 71)
        for y in range(cy - rad, cy + rad + 1):
            for x in range(cx - rad, cx + rad + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= rad * rad:
                    set_px(x, y, *col)

    write_png_rgba(ICON_FILE, w, h, buf)

# --- Built-In Sound Effects ---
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

def generate_paint_sounds():
    rate = 44100
    if not os.path.exists(STAMP_SOUND):
        n = int(rate * 0.14)
        samples = [
            math.sin(2 * math.pi * (160 + 260 * math.exp(-(i / rate) * 25)) * (i / rate))
            * 0.55
            * math.exp(-(i / rate) * 26)
            for i in range(n)
        ]
        _write_wav(STAMP_SOUND, samples, rate)

    if not os.path.exists(UNDO_SOUND):
        n = int(rate * 0.16)
        samples = [
            math.sin(2 * math.pi * (540 - 300 * (i / rate)) * (i / rate))
            * 0.35
            * math.sin(min(1.0, (i / rate) / 0.16) * math.pi)
            for i in range(n)
        ]
        _write_wav(UNDO_SOUND, samples, rate)

    if not os.path.exists(NEW_SOUND):
        n = int(rate * 0.25)
        samples = [0.0] * n
        for st, freq in ((0.0, 523.25), (0.08, 659.25)):
            s_idx = int(rate * st)
            for i in range(s_idx, min(n, s_idx + int(rate * 0.15))):
                dt = (i - s_idx) / rate
                samples[i] += math.sin(2 * math.pi * freq * dt) * 0.3 * math.exp(-dt * 10)
        _write_wav(NEW_SOUND, samples, rate)

    if not os.path.exists(CLICK_SOUND):
        n = int(rate * 0.05)
        samples = [math.sin(2 * math.pi * 680 * (i / rate)) * 0.28 * math.exp(-(i / rate) * 70) for i in range(n)]
        _write_wav(CLICK_SOUND, samples, rate)

def play_sound(path):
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

tts_process = None

def find_tts_engine():
    for cmd in ("espeak-ng", "espeak", "spd-say"):
        if shutil.which(cmd):
            return cmd
    return None

TTS_CMD = find_tts_engine()

def speak_text(phrase):
    global tts_process
    if not phrase:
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


# --- Palette, Brushes, Stamps & Papers ---
COLORS = [
    ("Red", "#e53935"),
    ("Orange", "#fb8c00"),
    ("Yellow", "#fdd835"),
    ("Green", "#43a047"),
    ("Blue", "#1e88e5"),
    ("Purple", "#8e24aa"),
    ("Pink", "#ec407a"),
    ("Brown", "#6d4c41"),
    ("Black", "#212121"),
    ("PAPER", "paper"),
    ("RAINBOW", "rainbow"),
]

RAINBOW_HEX = ["#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa", "#ec407a"]

BRUSH_SIZES = [
    (8, 5),
    (18, 9),
    (34, 14),
]

PAPERS = [
    ("Cream", "#fffdf7", "#4a4031"),
    ("Chalk", "#263238", "#eceff1"),
    ("Sky", "#e3f2fd", "#1565c0"),
]

STAMPS = ["Star", "Heart", "Smile", "Sun", "Flower", "Paw"]

DEFAULT_SETTINGS = {
    "color": "#e53935",
    "rainbow": False,
    "paper_color": False,
    "advanced_mode": False,
    "brush_size": 18,
    "paper_idx": 0,
}

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = DEFAULT_SETTINGS.copy()
            merged.update(data)
            return merged
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()

def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except Exception:
        pass

settings = load_settings()

# --- Drawing State ---
strokes = []
active_stroke = None
active_line = None
active_text_box = None
active_tool = "brush"
shift_held = False
last_pointer_pos = None
rainbow_step = 0
last_sound_time = 0.0
current_file = None
gallery_window = None
cleared_backup = None

# --- Advanced Modifiers & Color Resolution ---
def get_active_stamp_size():
    base = settings["brush_size"]
    if settings.get("advanced_mode") and shift_held:
        return int(base * 2.2)
    return base

def snap_line_endpoint(x1, y1, x2, y2):
    if not (settings.get("advanced_mode") and shift_held):
        return x2, y2
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist == 0:
        return x2, y2
    snapped_ang = round(math.atan2(dy, dx) / (math.pi / 4)) * (math.pi / 4)
    return x1 + math.cos(snapped_ang) * dist, y1 + math.sin(snapped_ang) * dist

def resolve_paint_color(col, paper_idx=None):
    if col == "paper":
        idx = settings["paper_idx"] if paper_idx is None else paper_idx
        return PAPERS[idx % len(PAPERS)][1]
    return col

def next_brush_color(for_storage=False):
    global rainbow_step
    if settings["rainbow"]:
        col = RAINBOW_HEX[rainbow_step % len(RAINBOW_HEX)]
        rainbow_step += 1
        return col
    if settings.get("paper_color"):
        return "paper" if for_storage else resolve_paint_color("paper")
    return settings["color"]

# --- Vector Drawing Helpers ---
def draw_stamp_on_canvas(target_canvas, kind, x, y, size, color, min_radius=18, border_w=2, tags=None, ghost=False):
    r = max(min_radius, size * 1.45)
    outline = "#212121" if color != "#212121" else "#ffffff"
    fill_col = "" if ghost else color
    dash_pat = (4, 3) if ghost else None
    kw = {"outline": outline, "width": border_w}
    if tags:
        kw["tags"] = tags
    if dash_pat:
        kw["dash"] = dash_pat

    if kind == "Star":
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.extend([x + math.cos(ang) * rad, y + math.sin(ang) * rad])
        target_canvas.create_polygon(pts, fill=fill_col, **kw)

    elif kind == "Heart":
        pts = []
        for i in range(40):
            t = (i / 40.0) * 2 * math.pi
            hx = 16 * (math.sin(t) ** 3)
            hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.extend([x + (hx / 16.0) * r, y + (hy / 16.0) * r])
        target_canvas.create_polygon(pts, fill=fill_col, smooth=True, **kw)

    elif kind == "Smile":
        target_canvas.create_oval(x - r * 0.85, y - r * 0.85, x + r * 0.85, y + r * 0.85, fill=fill_col, **kw)
        eye_r = max(1.5, r * 0.12)
        eye_kw = {"fill": "" if ghost else outline, "outline": outline if ghost else ""}
        if tags:
            eye_kw["tags"] = tags
        target_canvas.create_oval(x - r * 0.35, y - r * 0.32, x - r * 0.35 + eye_r * 2, y - r * 0.32 + eye_r * 2, **eye_kw)
        target_canvas.create_oval(x + r * 0.35 - eye_r * 2, y - r * 0.32, x + r * 0.35, y - r * 0.32 + eye_r * 2, **eye_kw)
        arc_kw = {"start": 195, "extent": 150, "style": tk.ARC, "outline": outline, "width": max(2, border_w)}
        if tags:
            arc_kw["tags"] = tags
        if dash_pat:
            arc_kw["dash"] = dash_pat
        target_canvas.create_arc(x - r * 0.45, y - r * 0.15, x + r * 0.45, y + r * 0.48, **arc_kw)

    elif kind == "Sun":
        ray_kw = {"fill": outline, "width": max(2, int(r * 0.22)), "capstyle": tk.ROUND}
        if tags:
            ray_kw["tags"] = tags
        if dash_pat:
            ray_kw["dash"] = dash_pat
        for i in range(8):
            ang = i * math.pi / 4
            x1 = x + math.cos(ang) * r * 0.72
            y1 = y + math.sin(ang) * r * 0.72
            x2 = x + math.cos(ang) * r * 1.15
            y2 = y + math.sin(ang) * r * 1.15
            target_canvas.create_line(x1, y1, x2, y2, **ray_kw)
        target_canvas.create_oval(x - r * 0.65, y - r * 0.65, x + r * 0.65, y + r * 0.65, fill=fill_col, **kw)

    elif kind == "Flower":
        petal_kw = {"outline": outline, "width": max(1, border_w - 1)}
        if tags:
            petal_kw["tags"] = tags
        if dash_pat:
            petal_kw["dash"] = dash_pat
        for i in range(6):
            ang = i * math.pi / 3
            px = x + math.cos(ang) * r * 0.56
            py = y + math.sin(ang) * r * 0.56
            target_canvas.create_oval(px - r * 0.36, py - r * 0.36, px + r * 0.36, py + r * 0.36, fill=fill_col, **petal_kw)
        center_fill = "" if ghost else "#fdd835"
        target_canvas.create_oval(x - r * 0.32, y - r * 0.32, x + r * 0.32, y + r * 0.32, fill=center_fill, **petal_kw)

    elif kind == "Paw":
        target_canvas.create_oval(x - r * 0.55, y - r * 0.05, x + r * 0.55, y + r * 0.82, fill=fill_col, **kw)
        toe_kw = {"outline": outline, "width": max(1, border_w - 1)}
        if tags:
            toe_kw["tags"] = tags
        if dash_pat:
            toe_kw["dash"] = dash_pat
        for ox, oy in ((-0.58, -0.45), (-0.20, -0.78), (0.20, -0.78), (0.58, -0.45)):
            target_canvas.create_oval(x + ox * r - r * 0.24, y + oy * r - r * 0.24, x + ox * r + r * 0.24, y + oy * r + r * 0.24, fill=fill_col, **toe_kw)

def draw_brush_icon(target_canvas, cx, cy):
    target_canvas.create_line(cx - 12, cy + 12, cx + 2, cy - 2, fill="#d7ccc8", width=6, capstyle=tk.ROUND)
    target_canvas.create_line(cx + 2, cy - 2, cx + 6, cy - 6, fill="#90a4ae", width=7)
    target_canvas.create_polygon(
        cx + 4, cy - 8,
        cx + 14, cy - 13,
        cx + 10, cy - 3,
        fill="#ffeb3b",
        outline="#212121",
        width=1,
    )

def draw_line_icon(target_canvas, cx, cy):
    target_canvas.create_line(cx - 14, cy + 10, cx + 14, cy - 10, fill="#fffdf7", width=4, capstyle=tk.ROUND)
    for px, py in ((cx - 14, cy + 10), (cx + 14, cy - 10)):
        target_canvas.create_oval(px - 4, py - 4, px + 4, py + 4, fill="#ffeb3b", outline="#212121", width=1)

def draw_text_icon(target_canvas, cx, cy):
    target_canvas.create_text(
        cx, cy,
        text="T",
        font=(ui_font, 18, "bold"),
        fill="#fffdf7",
    )

def get_text_font_size(brush_w):
    if brush_w <= 10:
        return 18
    elif brush_w <= 22:
        return 28
    elif brush_w <= 40:
        return 42
    return 64

def draw_text_on_canvas(target_canvas, text, x, y, width, color, scale=1.0, tags=None):
    px_size = max(8, int(get_text_font_size(width) * scale))
    kw = {
        "text": text,
        "font": (ui_font, px_size, "bold"),
        "fill": color,
        "anchor": "w",
    }
    if tags:
        kw["tags"] = tags
    target_canvas.create_text(x, y, **kw)


def draw_brush_stroke_on_canvas(target_canvas, st, sx=1.0, sy=1.0, paper_idx=None):
    w = max(1, st["width"] * sx)
    r = w / 2.0
    for seg in st["segments"]:
        x1, y1, x2, y2 = seg["x1"] * sx, seg["y1"] * sy, seg["x2"] * sx, seg["y2"] * sy
        col = resolve_paint_color(seg["color"], paper_idx)
        if x1 == x2 and y1 == y2:
            target_canvas.create_oval(x1 - r, y1 - r, x1 + r, y1 + r, fill=col, outline="")
        else:
            target_canvas.create_line(
                x1, y1, x2, y2,
                fill=col,
                width=w,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
            )

def redraw_canvas():
    canvas.delete("all")
    p_idx = settings["paper_idx"] % len(PAPERS)
    _, paper_bg, _ = PAPERS[p_idx]
    canvas.configure(bg=paper_bg)

    for idx, st in enumerate(strokes):
        if st["type"] == "brush":
            draw_brush_stroke_on_canvas(canvas, st, paper_idx=p_idx)
        elif st["type"] == "stamp":
            col = resolve_paint_color(st["color"], p_idx)
            draw_stamp_on_canvas(canvas, st["kind"], st["x"], st["y"], st["width"], col)
        elif st["type"] == "text":
            col = resolve_paint_color(st["color"], p_idx)
            draw_text_on_canvas(canvas, st["text"], st["x"], st["y"], st["width"], col, tags=f"text_idx_{idx}")

# --- Automatic Persistence (Paper-on-the-Easel Behavior) ---
def make_new_filename():
    return f"drawing_{time.strftime('%Y%m%d_%H%M%S')}.json"

def save_state_pointer(filename):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            f.write(filename)
    except Exception:
        pass

def auto_save_current(force=False):
    global current_file
    if not current_file:
        current_file = make_new_filename()
        save_state_pointer(current_file)

    fpath = os.path.join(DRAWINGS_DIR, current_file)
    if not strokes and not os.path.exists(fpath) and not force:
        return

    payload = {
        "paper_idx": settings["paper_idx"],
        "strokes": strokes,
    }
    try:
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(payload, f)
        save_state_pointer(current_file)
    except Exception:
        pass

def load_drawing_file(filename):
    global current_file, cleared_backup
    fpath = os.path.join(DRAWINGS_DIR, filename)
    if not os.path.exists(fpath):
        return False
    try:
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        cleared_backup = None
        strokes.clear()
        strokes.extend(data.get("strokes", []))
        settings["paper_idx"] = data.get("paper_idx", 0) % len(PAPERS)
        current_file = filename
        save_state_pointer(current_file)
        redraw_canvas()
        refresh_tool_highlights()
        return True
    except Exception:
        return False

def restore_last_drawing():
    global current_file
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                last_name = f.read().strip()
            if last_name and load_drawing_file(last_name):
                return
        except Exception:
            pass

    files = sorted(
        (f for f in os.listdir(DRAWINGS_DIR) if f.endswith(".json") and not f.startswith("_")),
        key=lambda fn: os.path.getmtime(os.path.join(DRAWINGS_DIR, fn)),
        reverse=True,
    )
    if files and load_drawing_file(files[0]):
        return

    current_file = make_new_filename()
    save_state_pointer(current_file)
    redraw_canvas()

def close_active_text_box():
    global active_text_box
    if active_text_box is not None:
        try:
            active_text_box.destroy()
        except Exception:
            pass
        active_text_box = None

def finish_active_stroke():
    close_active_text_box()
    global active_stroke, active_line
    if active_stroke is not None or active_line is not None:
        active_stroke = None
        active_line = None
        auto_save_current()
    update_brush_indicator(False)

def cancel_active_stroke(event=None):
    close_active_text_box()
    global active_stroke, active_line
    if active_stroke is not None:
        if strokes and strokes[-1] is active_stroke:
            strokes.pop()
        active_stroke = None
        update_brush_indicator(False)
        redraw_canvas()
        play_sound(UNDO_SOUND)
        if event is not None:
            update_cursor_preview(event.x, event.y)
        elif last_pointer_pos is not None:
            update_cursor_preview(*last_pointer_pos)
    elif active_line is not None:
        active_line = None
        update_brush_indicator(False)
        play_sound(UNDO_SOUND)
        if event is not None:
            update_cursor_preview(event.x, event.y)
        elif last_pointer_pos is not None:
            update_cursor_preview(*last_pointer_pos)

def update_brush_indicator(is_painting):
    if is_painting:
        if settings["rainbow"]:
            frame_col = "#2e7d32"
        elif settings.get("paper_color"):
            frame_col = "#1565c0"
        else:
            frame_col = settings["color"]
        canvas_wrap.config(bg=frame_col)
        canvas.config(cursor="pencil")
    else:
        canvas_wrap.config(bg="#c5b89a")
        canvas.config(cursor="crosshair")

def update_cursor_preview(x, y):
    canvas.delete("cursor_preview")
    # Hide preview while actively painting a freehand brush stroke
    if active_tool == "brush" and active_stroke is not None:
        return

    ring_col = "#ffffff" if settings["paper_idx"] == 1 else "#212121"

    if active_tool == "line":
        w = settings["brush_size"]
        ex, ey = x, y
        if active_line is not None:
            ex, ey = snap_line_endpoint(active_line["x1"], active_line["y1"], x, y)
            live_col = resolve_paint_color(active_line["color"])
            canvas.create_line(
                active_line["x1"], active_line["y1"], ex, ey,
                fill=live_col,
                width=w,
                capstyle=tk.ROUND,
                tags="cursor_preview",
            )
        r = w / 2.0
        fill_col = RAINBOW_HEX[rainbow_step % len(RAINBOW_HEX)] if settings["rainbow"] else resolve_paint_color("paper" if settings.get("paper_color") else settings["color"])
        canvas.create_oval(
            ex - r, ey - r, ex + r, ey + r,
            fill=fill_col,
            outline=ring_col,
            width=2,
            tags="cursor_preview",
        )
        return

    if active_tool == "text":
        if active_text_box is not None:
            return
        px_size = get_text_font_size(get_active_stamp_size())
        canvas.create_text(
            x, y,
            text="Abc",
            font=(ui_font, px_size, "bold"),
            fill=ring_col,
            anchor="w",
            tags="cursor_preview",
        )
        return

    if active_tool == "brush":
        r = settings["brush_size"] / 2.0
        fill_col = RAINBOW_HEX[rainbow_step % len(RAINBOW_HEX)] if settings["rainbow"] else resolve_paint_color("paper" if settings.get("paper_color") else settings["color"])
        canvas.create_oval(
            x - r, y - r, x + r, y + r,
            fill=fill_col,
            outline=ring_col,
            width=2,
            tags="cursor_preview",
        )
    else:
        guide_col = "#212121" if settings["paper_idx"] == 1 else "#ffffff"
        draw_stamp_on_canvas(
            canvas,
            active_tool,
            x,
            y,
            get_active_stamp_size(),
            guide_col,
            border_w=2,
            tags="cursor_preview",
            ghost=True,
        )

def hide_cursor_preview(_event=None):
    canvas.delete("cursor_preview")

def prompt_canvas_text(x, y, width, edit_idx=None):
    global active_text_box
    close_active_text_box()

    existing = strokes[edit_idx] if (edit_idx is not None and 0 <= edit_idx < len(strokes)) else None
    if existing is not None:
        x = existing["x"]
        y = existing["y"]
        width = existing["width"]
        stored_col = existing["color"]
        canvas.itemconfigure(f"text_idx_{edit_idx}", state="hidden")
    else:
        stored_col = next_brush_color(for_storage=True)

    live_col = resolve_paint_color(stored_col)
    px_size = get_text_font_size(width)
    p_bg = PAPERS[settings["paper_idx"] % len(PAPERS)][1]

    entry = tk.Entry(
        canvas,
        font=(ui_font, min(32, px_size), "bold"),
        fg=live_col,
        bg=p_bg,
        insertbackground=live_col,
        relief=tk.SOLID,
        bd=2,
        width=18,
    )

    if existing is not None:
        entry.insert(0, existing["text"])
        entry.select_range(0, tk.END)

    cw = max(200, canvas.winfo_width())
    ch = max(150, canvas.winfo_height())
    place_x = min(max(10, x), cw - 240)
    place_y = min(max(24, y), ch - 30)
    entry.place(x=place_x, y=place_y, anchor="w")
    entry.focus_set()
    active_text_box = entry

    def commit(_event=None):
        txt = entry.get().strip()
        close_active_text_box()
        if existing is not None:
            if txt:
                existing["text"] = txt
                play_sound(STAMP_SOUND)
            else:
                strokes.pop(edit_idx)
                play_sound(UNDO_SOUND)
            auto_save_current(force=True)
            redraw_canvas()
        elif txt:
            strokes.append({
                "type": "text",
                "text": txt,
                "x": place_x,
                "y": place_y,
                "width": width,
                "color": stored_col,
            })
            play_sound(STAMP_SOUND)
            auto_save_current()
            redraw_canvas()

    def cancel(_event=None):
        close_active_text_box()
        if existing is not None:
            redraw_canvas()
        play_sound(UNDO_SOUND)

    entry.bind("<Return>", commit)
    entry.bind("<Escape>", cancel)
    entry.bind("<ButtonPress-3>", cancel)


def new_paper():
    global current_file, cleared_backup
    finish_active_stroke()
    if strokes:
        auto_save_current(force=True)
    strokes.clear()
    cleared_backup = None
    current_file = make_new_filename()
    save_state_pointer(current_file)
    play_sound(NEW_SOUND)
    redraw_canvas()
    refresh_tool_highlights()

def cycle_paper_color():
    finish_active_stroke()
    settings["paper_idx"] = (settings["paper_idx"] + 1) % len(PAPERS)
    save_settings()
    play_sound(CLICK_SOUND)
    auto_save_current(force=True)
    redraw_canvas()
    refresh_tool_highlights()
    speak_text(f"{PAPERS[settings['paper_idx']][0]} paper")

def clear_canvas_undoable():
    global cleared_backup
    finish_active_stroke()
    if not strokes:
        return
    cleared_backup = list(strokes)
    strokes.clear()
    play_sound(NEW_SOUND)
    auto_save_current(force=True)
    redraw_canvas()

def flash_undo_button():
    if not undo_btn.winfo_exists():
        return
    undo_btn.config(bg="#ffd54f", fg="#3b3222")
    root.after(180, lambda: undo_btn.winfo_exists() and undo_btn.config(bg="#ef6c00", fg="white"))

def show_undo_whoosh(stroke_data):
    if not stroke_data:
        return

    # Find the center of the undone stroke, stamp, or text
    stype = stroke_data.get("type")
    if stype == "brush" and stroke_data.get("segments"):
        pts = [(s["x1"], s["y1"]) for s in stroke_data["segments"]]
        pts.append((stroke_data["segments"][-1]["x2"], stroke_data["segments"][-1]["y2"]))
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
    elif stype in ("stamp", "text"):
        cx, cy = stroke_data.get("x", 400), stroke_data.get("y", 250)
    else:
        return

    ring_col = "#ffffff" if settings["paper_idx"] == 1 else "#ef6c00"

    def _animate_puff(step=0):
        canvas.delete("undo_whoosh")
        if step >= 5:
            return
        r = 14 + step * 11
        width = max(1, 4 - step)
        canvas.create_oval(
            cx - r, cy - r, cx + r, cy + r,
            outline=ring_col,
            width=width,
            dash=(6, 4),
            tags="undo_whoosh",
        )
        root.after(35, lambda: _animate_puff(step + 1))

    _animate_puff(0)

def speak_uh_oh():
    global tts_process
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
                    [TTS_CMD, "-v", "en-us+f3", "-s", "195", "-p", "65", "[['?V:?oU]]"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                tts_process = subprocess.Popen(
                    [TTS_CMD, "Uh-oh!"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        elif system == "Darwin":
            tts_process = subprocess.Popen(
                ["say", "-r", "210", "Uh-oh!"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Windows":
            speak_text("Uh oh!")
    except Exception:
        pass

def undo_stroke():
    global cleared_backup
    finish_active_stroke()
    if strokes:
        cleared_backup = None
        removed = strokes.pop()
        flash_undo_button()
        play_sound(UNDO_SOUND)
        speak_uh_oh()
        auto_save_current(force=True)
        redraw_canvas()
        show_undo_whoosh(removed)
    elif cleared_backup:
        strokes.extend(cleared_backup)
        cleared_backup = None
        flash_undo_button()
        play_sound(NEW_SOUND)
        auto_save_current(force=True)
        redraw_canvas()

def toggle_advanced_mode():
    finish_active_stroke()
    if settings.get("advanced_mode"):
        settings["advanced_mode"] = False
        if settings.get("paper_color"):
            settings["paper_color"] = False
        if active_tool in ("line", "text"):
            select_tool("brush")
        save_settings()
        apply_mode_ui()
        refresh_tool_highlights()
    else:
        def enable_adv():
            settings["advanced_mode"] = True
            save_settings()
            apply_mode_ui()
            refresh_tool_highlights()
        ask_parent_math("Unlock Advanced Mode", enable_adv)


# --- Parent Math Gate (for Delete, Print & Advanced Mode) ---
def ask_parent_math(title_text, on_success):
    gate = tk.Toplevel(root)
    gate.title(title_text)
    gate.configure(bg="#fdf6e3")
    gate.transient(root)
    gate.grab_set()

    a = random.randint(3, 9)
    b = random.randint(2, 8)
    answer = a + b

    tk.Label(gate, text="Parent Check", font=(ui_font, 16, "bold"), bg="#fdf6e3", fg="#3b3222").pack(pady=(16, 4))
    tk.Label(gate, text=f"What is {a} + {b}?", font=(ui_font, 14), bg="#fdf6e3", fg="#3b3222").pack(pady=4)

    entry = tk.Entry(gate, font=(ui_font, 16), width=8, justify="center")
    entry.pack(pady=8)
    entry.focus_set()

    status = tk.Label(gate, text="", font=(ui_font, 11), bg="#fdf6e3", fg="#c62828")
    status.pack()

    def check(_event=None):
        try:
            if int(entry.get().strip()) == answer:
                gate.destroy()
                on_success()
            else:
                status.config(text="Try again.")
        except ValueError:
            status.config(text="Enter a number.")

    entry.bind("<Return>", check)
    tk.Button(gate, text="OK", command=check, bg="#2e7d32", fg="white", font=(ui_font, 12, "bold"), padx=16, pady=6, bd=0).pack(pady=(4, 16))

def _load_paint_pil_font(size):
    sysname = platform.system()
    if sysname == "Windows":
        win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        candidates = [
            os.path.join(win_fonts, "segoeuib.ttf"),
            os.path.join(win_fonts, "arialbd.ttf"),
        ]
    elif sysname == "Darwin":
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/Library/Fonts/Arial Bold.ttf",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
    for p in candidates:
        if os.path.exists(p):
            try:
                from PIL import ImageFont
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    from PIL import ImageFont
    return ImageFont.load_default()


def _render_strokes_to_pil(scale=2.0):
    from PIL import Image, ImageDraw
    cw = max(200, canvas.winfo_width())
    ch = max(150, canvas.winfo_height())
    w, h = int(cw * scale), int(ch * scale)
    p_idx = settings["paper_idx"] % len(PAPERS)
    _, paper_bg, _ = PAPERS[p_idx]

    img = Image.new("RGB", (w, h), paper_bg)
    d = ImageDraw.Draw(img)

    for st in strokes:
        stype = st.get("type")
        if stype == "brush":
            bw = max(1, int(round(st["width"] * scale)))
            r = bw / 2.0
            for seg in st["segments"]:
                x1, y1 = seg["x1"] * scale, seg["y1"] * scale
                x2, y2 = seg["x2"] * scale, seg["y2"] * scale
                col = resolve_paint_color(seg["color"], p_idx)
                if x1 == x2 and y1 == y2:
                    d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=col)
                else:
                    d.line([(x1, y1), (x2, y2)], fill=col, width=bw)
                    d.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=col)
                    d.ellipse([x2 - r, y2 - r, x2 + r, y2 + r], fill=col)
        elif stype == "stamp":
            col = resolve_paint_color(st["color"], p_idx)
            r = max(18 * scale, st["width"] * 1.45 * scale)
            x, y = st["x"] * scale, st["y"] * scale
            outline = "#212121" if col != "#212121" else "#ffffff"
            kind = st["kind"]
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
                d.ellipse([x - r * 0.85, y - r * 0.85, x + r * 0.85, y + r * 0.85], fill=col, outline=outline, width=max(2, int(2 * scale)))
                eye_r = max(2, r * 0.12)
                d.ellipse([x - r * 0.35, y - r * 0.32, x - r * 0.35 + eye_r * 2, y - r * 0.32 + eye_r * 2], fill=outline)
                d.ellipse([x + r * 0.35 - eye_r * 2, y - r * 0.32, x + r * 0.35, y - r * 0.32 + eye_r * 2], fill=outline)
                d.arc([x - r * 0.45, y - r * 0.15, x + r * 0.45, y + r * 0.48], start=15, end=165, fill=outline, width=max(2, int(2 * scale)))
            elif kind == "Sun":
                for i in range(8):
                    ang = i * math.pi / 4
                    d.line(
                        [(x + math.cos(ang) * r * 0.72, y + math.sin(ang) * r * 0.72),
                         (x + math.cos(ang) * r * 1.15, y + math.sin(ang) * r * 1.15)],
                        fill=outline,
                        width=max(2, int(r * 0.22)),
                    )
                d.ellipse([x - r * 0.65, y - r * 0.65, x + r * 0.65, y + r * 0.65], fill=col, outline=outline, width=max(2, int(2 * scale)))
            elif kind == "Flower":
                for i in range(6):
                    ang = i * math.pi / 3
                    px = x + math.cos(ang) * r * 0.56
                    py = y + math.sin(ang) * r * 0.56
                    d.ellipse([px - r * 0.36, py - r * 0.36, px + r * 0.36, py + r * 0.36], fill=col, outline=outline, width=1)
                d.ellipse([x - r * 0.32, y - r * 0.32, x + r * 0.32, y + r * 0.32], fill="#fdd835", outline=outline, width=1)
            elif kind == "Paw":
                d.ellipse([x - r * 0.55, y - r * 0.05, x + r * 0.55, y + r * 0.82], fill=col, outline=outline, width=max(2, int(2 * scale)))
                for ox, oy in ((-0.58, -0.45), (-0.20, -0.78), (0.20, -0.78), (0.58, -0.45)):
                    d.ellipse(
                        [x + ox * r - r * 0.24, y + oy * r - r * 0.24, x + ox * r + r * 0.24, y + oy * r + r * 0.24],
                        fill=col,
                        outline=outline,
                        width=1,
                    )
        elif stype == "text":
            col = resolve_paint_color(st["color"], p_idx)
            px_size = max(12, int(get_text_font_size(st["width"]) * scale))
            fnt = _load_paint_pil_font(px_size)
            d.text((st["x"] * scale, st["y"] * scale), st["text"], font=fnt, fill=col, anchor="lm")

    return img


def print_drawing():
    finish_active_stroke()
    auto_save_current()

    def do_print():
        system = platform.system()
        pdf_path = os.path.join(BASE_DIR, "_print_temp.pdf")
        try:
            img = _render_strokes_to_pil(scale=2.0)
            img.save(pdf_path, "PDF", resolution=150.0)
            if system in ("Linux", "Darwin") and shutil.which("lp"):
                subprocess.Popen(["lp", pdf_path], stderr=subprocess.DEVNULL)
            elif system == "Windows":
                os.startfile(pdf_path, "print")
        except Exception:
            pass

    ask_parent_math("Parent Print Check", do_print)

# --- Scrollable Gallery Window (Click Preview Directly to Open) ---
def open_gallery():
    global gallery_window
    finish_active_stroke()
    auto_save_current()
    if gallery_window is not None and gallery_window.winfo_exists():
        gallery_window.lift()
        return

    gallery_window = tk.Toplevel(root)
    gallery_window.title("Tap a Picture to Open It")
    gallery_window.geometry("780x500")
    gallery_window.configure(bg="#efe6cf")
    gallery_window.transient(root)

    header = tk.Frame(gallery_window, bg="#dfd3b8", pady=6)
    header.pack(fill=tk.X)
    tk.Label(
        header,
        text="Tap a Picture to Open It",
        font=(ui_font, 14, "bold"),
        bg="#dfd3b8",
        fg="#3b3222",
    ).pack(side=tk.LEFT, padx=14)
    tk.Button(
        header,
        text="Close",
        command=gallery_window.destroy,
        bg="#8d826c",
        fg="white",
        font=(ui_font, 11, "bold"),
        bd=0,
        padx=12,
        pady=4,
    ).pack(side=tk.RIGHT, padx=14)

    files = sorted(
        (f for f in os.listdir(DRAWINGS_DIR) if f.endswith(".json") and not f.startswith("_")),
        key=lambda fn: os.path.getmtime(os.path.join(DRAWINGS_DIR, fn)),
        reverse=True,
    )

    if not files:
        tk.Label(
            gallery_window,
            text="No saved drawings yet!",
            font=(ui_font, 16, "bold"),
            bg="#efe6cf",
            fg="#4a4031",
        ).pack(expand=True)
        return

    scroll_wrap = tk.Frame(gallery_window, bg="#efe6cf")
    scroll_wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    gal_canvas = tk.Canvas(scroll_wrap, bg="#efe6cf", highlightthickness=0)
    scrollbar = tk.Scrollbar(scroll_wrap, orient="vertical", command=gal_canvas.yview, width=22)
    grid = tk.Frame(gal_canvas, bg="#efe6cf")

    grid.bind(
        "<Configure>",
        lambda _e: gal_canvas.configure(scrollregion=gal_canvas.bbox("all")),
    )
    gal_canvas.create_window((0, 0), window=grid, anchor="nw")
    gal_canvas.configure(yscrollcommand=scrollbar.set)

    gal_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _on_mousewheel(event):
        if not gal_canvas.winfo_exists():
            return
        if event.num == 4:
            gal_canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            gal_canvas.yview_scroll(1, "units")
        elif getattr(event, "delta", 0):
            gal_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    gallery_window.bind("<MouseWheel>", _on_mousewheel)
    gallery_window.bind("<Button-4>", _on_mousewheel)
    gallery_window.bind("<Button-5>", _on_mousewheel)

    cw = max(1, canvas.winfo_width())
    ch = max(1, canvas.winfo_height())
    scale = min(205.0 / cw, 135.0 / ch)
    thumb_w = max(120, int(cw * scale))
    thumb_h = max(80, int(ch * scale))

    for idx, fname in enumerate(files):
        fpath = os.path.join(DRAWINGS_DIR, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue

        p_idx = data.get("paper_idx", 0) % len(PAPERS)
        is_cur = (fname == current_file)
        card = tk.Frame(
            grid,
            bg="#fffdf7",
            padx=8,
            pady=8,
            highlightthickness=3 if is_cur else 2,
            highlightbackground="#2e7d32" if is_cur else "#c5b89a",
            cursor="hand2",
        )
        card.grid(row=idx // 3, column=idx % 3, padx=8, pady=8, sticky="nsew")

        mini = tk.Canvas(
            card,
            width=thumb_w,
            height=thumb_h,
            bg=PAPERS[p_idx][1],
            highlightthickness=0,
            cursor="hand2",
        )
        mini.pack()

        for st in data.get("strokes", []):
            if st.get("type") == "brush":
                draw_brush_stroke_on_canvas(mini, st, scale, scale, paper_idx=p_idx)
            elif st.get("type") == "stamp":
                col = resolve_paint_color(st["color"], p_idx)
                draw_stamp_on_canvas(mini, st["kind"], st["x"] * scale, st["y"] * scale, max(8, st["width"] * scale), col)
            elif st.get("type") == "text":
                col = resolve_paint_color(st["color"], p_idx)
                draw_text_on_canvas(mini, st["text"], st["x"] * scale, st["y"] * scale, st["width"], col, scale=scale)

        def load_this(_event=None, fn=fname):
            load_drawing_file(fn)
            play_sound(NEW_SOUND)
            gallery_window.destroy()

        mini.bind("<Button-1>", load_this)
        card.bind("<Button-1>", load_this)
        mini.bind("<MouseWheel>", _on_mousewheel)
        mini.bind("<Button-4>", _on_mousewheel)
        mini.bind("<Button-5>", _on_mousewheel)

        btn_row = tk.Frame(card, bg="#fffdf7")
        btn_row.pack(fill=tk.X, pady=(6, 0))

        def delete_this(fn=fname, path=fpath):
            def do_del():
                global current_file
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass
                if fn == current_file:
                    strokes.clear()
                    current_file = make_new_filename()
                    save_state_pointer(current_file)
                    redraw_canvas()
                gallery_window.destroy()
                open_gallery()
            ask_parent_math("Parent Delete Check", do_del)

        tk.Button(
            btn_row,
            text="Delete",
            command=delete_this,
            bg="#e53935",
            fg="white",
            font=(ui_font, 9, "bold"),
            bd=0,
            padx=8,
            pady=2,
        ).pack(side=tk.RIGHT)

# --- Canvas Mouse Handlers ---
def on_press(event):
    global active_stroke, active_line, last_sound_time, shift_held, cleared_backup
    x, y = event.x, event.y
    shift_held = bool(event.state & 0x0001)

    # 1. Straight-Line Tool (click-to-start, click-to-end; Shift snaps to 45 deg)
    if active_tool == "line":
        if active_line is None:
            col = next_brush_color(for_storage=True)
            active_line = {
                "x1": x,
                "y1": y,
                "width": settings["brush_size"],
                "color": col,
            }
            update_brush_indicator(True)
            play_sound(CLICK_SOUND)
        else:
            ex, ey = snap_line_endpoint(active_line["x1"], active_line["y1"], x, y)
            st = {
                "type": "brush",
                "width": active_line["width"],
                "segments": [{
                    "x1": active_line["x1"],
                    "y1": active_line["y1"],
                    "x2": ex,
                    "y2": ey,
                    "color": active_line["color"],
                }],
            }
            strokes.append(st)
            finish_active_stroke()
            cleared_backup = None
            redraw_canvas()
            play_sound(CLICK_SOUND)
            update_cursor_preview(x, y)
        return

    if active_tool == "text":
        finish_active_stroke()
        hide_cursor_preview()
        prompt_canvas_text(x, y, get_active_stamp_size())
        return

    # 2. Stamps (single click; Shift in Advanced Mode makes extra-large)
    if active_tool != "brush":
        finish_active_stroke()
        hide_cursor_preview()
        stamp_w = get_active_stamp_size()
        stored_col = next_brush_color(for_storage=True)
        live_col = resolve_paint_color(stored_col)
        st = {
            "type": "stamp",
            "kind": active_tool,
            "x": x,
            "y": y,
            "width": stamp_w,
            "color": stored_col,
        }
        strokes.append(st)
        draw_stamp_on_canvas(canvas, active_tool, x, y, stamp_w, live_col)
        cleared_backup = None
        play_sound(STAMP_SOUND)
        auto_save_current()
        update_cursor_preview(x, y)
        return

    # 3. Freehand Sticky Brush (second click lifts brush)
    if active_stroke is not None:
        finish_active_stroke()
        cleared_backup = None
        play_sound(CLICK_SOUND)
        update_cursor_preview(x, y)
        return

    # 4. Freehand Sticky Brush (first click puts brush down)
    hide_cursor_preview()
    stored_col = next_brush_color(for_storage=True)
    live_col = resolve_paint_color(stored_col)
    w = settings["brush_size"]
    r = w / 2.0
    canvas.create_oval(x - r, y - r, x + r, y + r, fill=live_col, outline="")

    active_stroke = {
        "type": "brush",
        "width": w,
        "last_x": x,
        "last_y": y,
        "segments": [{"x1": x, "y1": y, "x2": x, "y2": y, "color": stored_col}],
    }
    strokes.append(active_stroke)
    cleared_backup = None
    update_brush_indicator(True)

    now = time.time()
    if now - last_sound_time > 0.25:
        play_sound(CLICK_SOUND)
        last_sound_time = now

def on_right_click(event):
    if active_stroke is not None or active_line is not None or active_text_box is not None:
        cancel_active_stroke(event)
        return

    if not settings.get("advanced_mode"):
        return

    # Check overlapping canvas items near the right-click point
    hit_items = canvas.find_overlapping(event.x - 4, event.y - 4, event.x + 4, event.y + 4)
    for item_id in reversed(hit_items):
        for tag in canvas.gettags(item_id):
            if tag.startswith("text_idx_"):
                try:
                    idx = int(tag.split("_")[-1])
                    if 0 <= idx < len(strokes) and strokes[idx].get("type") == "text":
                        hide_cursor_preview()
                        prompt_canvas_text(event.x, event.y, settings["brush_size"], edit_idx=idx)
                        return
                except ValueError:
                    pass

def on_move(event):
    global last_pointer_pos, shift_held
    x, y = event.x, event.y
    last_pointer_pos = (x, y)
    shift_held = bool(event.state & 0x0001)

    if active_tool != "brush" or active_stroke is None:
        update_cursor_preview(x, y)
        return

    lx, ly = active_stroke["last_x"], active_stroke["last_y"]
    if math.hypot(x - lx, y - ly) < 2:
        return

    stored_col = next_brush_color(for_storage=True)
    live_col = resolve_paint_color(stored_col)
    w = active_stroke["width"]

    canvas.create_line(
        lx, ly, x, y,
        fill=live_col,
        width=w,
        capstyle=tk.ROUND,
        joinstyle=tk.ROUND,
    )

    active_stroke["segments"].append({"x1": lx, "y1": ly, "x2": x, "y2": y, "color": stored_col})
    active_stroke["last_x"] = x
    active_stroke["last_y"] = y

def on_leave(event):
    global last_pointer_pos
    last_pointer_pos = None
    hide_cursor_preview(event)

def on_shift_change(is_down):
    global shift_held
    shift_held = is_down
    if last_pointer_pos is not None and (active_tool not in ("brush", "line") or active_line is not None):
        update_cursor_preview(*last_pointer_pos)

def on_key_release(event):
    if "Shift" in event.keysym or (event.state & 0x0001):
        on_shift_change(False)

# --- Tool Selection & Mode Helpers ---
color_widgets = {}
size_canvases = {}
tool_canvases = {}

def select_color(label, val):
    global active_tool
    finish_active_stroke()
    if active_tool not in ("brush", "line", "text"):
        active_tool = "brush"
    settings["rainbow"] = (val == "rainbow")
    settings["paper_color"] = (val == "paper")
    if val not in ("rainbow", "paper"):
        settings["color"] = val
    save_settings()
    play_sound(CLICK_SOUND)
    refresh_tool_highlights()

def select_size(px):
    finish_active_stroke()
    settings["brush_size"] = px
    save_settings()
    play_sound(CLICK_SOUND)
    refresh_tool_highlights()

def select_tool(name):
    global active_tool
    finish_active_stroke()
    active_tool = name
    if name not in ("brush", "line", "text") and settings.get("paper_color"):
        settings["paper_color"] = False
        save_settings()
    play_sound(CLICK_SOUND)
    refresh_tool_highlights()

def apply_mode_ui():
    is_adv = settings.get("advanced_mode", False)
    mode_btn.config(
        text="Mode: Advanced" if is_adv else "Mode: Simple",
        bg="#7b1fa2" if is_adv else "#546e7a",
    )

    paper_w = color_widgets.get("PAPER")
    rainbow_w = color_widgets.get("RAINBOW")
    if paper_w is not None and rainbow_w is not None:
        if is_adv:
            paper_w.pack(pady=2, fill=tk.X, before=rainbow_w)
            paper_w.event_generate("<Configure>")
        else:
            paper_w.pack_forget()

    line_cv = tool_canvases.get("line")
    text_cv = tool_canvases.get("text")
    if line_cv is not None:
        if is_adv:
            line_cv.pack(fill=tk.X, pady=(0, 4), after=brush_cv)
            if text_cv is not None:
                text_cv.pack(fill=tk.X, pady=(0, 4), after=line_cv)
        else:
            if text_cv is not None:
                text_cv.pack_forget()
            line_cv.pack_forget()

def refresh_tool_highlights():
    if "paper_btn" in globals():
        p_name, p_bg, p_fg = PAPERS[settings["paper_idx"] % len(PAPERS)]
        paper_btn.config(text=f"Paper: {p_name}", bg=p_bg, fg=p_fg)
    for lbl, widget in color_widgets.items():
        if lbl == "RAINBOW":
            is_active = settings["rainbow"]
        elif lbl == "PAPER":
            is_active = settings.get("paper_color", False)
            if settings.get("advanced_mode"):
                widget.event_generate("<Configure>")
        else:
            is_active = (
                not settings["rainbow"]
                and not settings.get("paper_color", False)
                and dict(COLORS)[lbl] == settings["color"]
            )
        widget.config(highlightthickness=3 if is_active else 0)

    for px, cv in size_canvases.items():
        is_active = settings["brush_size"] == px
        cv.config(bg="#2e7d32" if is_active else "#8d826c", highlightthickness=2 if is_active else 0)

    for name, cv in tool_canvases.items():
        is_active = active_tool == name
        if name == "brush":
            active_bg = "#1565c0"
        elif name == "line":
            active_bg = "#7b1fa2"
        elif name == "text":
            active_bg = "#00897b"
        else:
            active_bg = "#ef6c00"
        cv.config(bg=active_bg if is_active else "#8d826c", highlightthickness=2 if is_active else 0)


def quit_app():
    finish_active_stroke()
    auto_save_current()
    save_settings()
    root.destroy()

# --- Startup Assets ---
generate_paint_icon()
generate_paint_sounds()

# --- Main Window (1024x600 Fullscreen) ---
root = tk.Tk()
root.title("Kid Paint")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg="#e8dec5")

ui_font = "DejaVu Sans" if "DejaVu Sans" in tkfont.families() else "Helvetica"

# Top Bar
top_bar = tk.Frame(root, bg="#dfd3b8", pady=6)
top_bar.pack(fill=tk.X)

top_btn = {"font": (ui_font, 11, "bold"), "fg": "white", "bd": 0, "padx": 10, "pady": 5}
tk.Button(top_bar, text="New Paper", command=new_paper, bg="#2e7d32", **top_btn).pack(side=tk.LEFT, padx=(10, 4))

paper_btn = tk.Button(
    top_bar,
    text=f"Paper: {PAPERS[settings['paper_idx'] % len(PAPERS)][0]}",
    command=cycle_paper_color,
    font=(ui_font, 10, "bold"),
    bg=PAPERS[settings["paper_idx"] % len(PAPERS)][1],
    fg=PAPERS[settings["paper_idx"] % len(PAPERS)][2],
    relief=tk.RAISED,
    bd=2,
    padx=9,
    pady=4,
    cursor="hand2",
)
paper_btn.pack(side=tk.LEFT, padx=4)

tk.Button(top_bar, text="Gallery", command=open_gallery, bg="#1e88e5", **top_btn).pack(side=tk.LEFT, padx=4)

undo_btn = tk.Button(
    top_bar,
    text="↩ Undo",
    command=undo_stroke,
    font=(ui_font, 13, "bold"),
    bg="#ef6c00",
    activebackground="#e65100",
    fg="white",
    activeforeground="white",
    relief=tk.RAISED,
    bd=2,
    padx=14,
    pady=4,
    cursor="hand2",
)
undo_btn.pack(side=tk.LEFT, padx=(8, 4))

tk.Button(top_bar, text="Clear", command=clear_canvas_undoable, bg="#8d6e63", **top_btn).pack(side=tk.LEFT, padx=4)
tk.Button(top_bar, text="Print", command=print_drawing, bg="#6d4c41", **top_btn).pack(side=tk.LEFT, padx=4)

mode_btn = tk.Button(top_bar, text="Mode: Simple", command=toggle_advanced_mode, bg="#546e7a", **top_btn)
mode_btn.pack(side=tk.LEFT, padx=8)

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", **top_btn).pack(side=tk.RIGHT, padx=10)

# Main Workspace
body = tk.Frame(root, bg="#e8dec5")
body.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

# Left Color Palette
left_panel = tk.Frame(body, bg="#dfd3b8", width=84, padx=6, pady=6)
left_panel.pack(side=tk.LEFT, fill=tk.Y)
left_panel.pack_propagate(False)

for label, col in COLORS:
    if col == "rainbow":
        rb = tk.Canvas(
            left_panel,
            height=34,
            bg="#ffffff",
            bd=0,
            highlightthickness=0,
            highlightbackground="#212121",
            cursor="hand2",
        )
        rb.pack(pady=2, fill=tk.X)

        def _draw_rainbow_swatch(event, cv=rb):
            cv.delete("all")
            w = cv.winfo_width()
            h = cv.winfo_height()
            stripe_w = w / len(RAINBOW_HEX)
            for idx, hex_c in enumerate(RAINBOW_HEX):
                cv.create_rectangle(
                    idx * stripe_w, 0, (idx + 1) * stripe_w + 1, h,
                    fill=hex_c, outline=""
                )

        rb.bind("<Configure>", _draw_rainbow_swatch)
        rb.bind("<Button-1>", lambda _e: select_color("RAINBOW", "rainbow"))
        color_widgets[label] = rb
    elif col == "paper":
        pw = tk.Canvas(
            left_panel,
            height=34,
            bg=PAPERS[settings["paper_idx"]][1],
            bd=0,
            highlightthickness=0,
            highlightbackground="#212121",
            cursor="hand2",
        )

        def _draw_paper_swatch(_event=None, cv=pw):
            cv.delete("all")
            p_bg = PAPERS[settings["paper_idx"] % len(PAPERS)][1]
            cv.configure(bg=p_bg)

        pw.bind("<Configure>", _draw_paper_swatch)
        pw.bind("<Button-1>", lambda _e: select_color("PAPER", "paper"))
        color_widgets[label] = pw
    else:
        swatch = tk.Canvas(
            left_panel,
            height=34,
            bg=col,
            bd=0,
            highlightthickness=0,
            highlightbackground="#212121",
            cursor="hand2",
        )
        swatch.pack(pady=2, fill=tk.X)
        swatch.bind("<Button-1>", lambda _e, l=label, c=col: select_color(l, c))
        color_widgets[label] = swatch

# Center Canvas
canvas_wrap = tk.Frame(body, bg="#c5b89a", padx=5, pady=5)
canvas_wrap.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=8)

canvas = tk.Canvas(canvas_wrap, bg=PAPERS[settings["paper_idx"]][1], highlightthickness=0, cursor="crosshair")
canvas.pack(fill=tk.BOTH, expand=True)

canvas.bind("<ButtonPress-1>", on_press)
canvas.bind("<ButtonPress-3>", on_right_click)
if platform.system() == "Darwin":
    canvas.bind("<ButtonPress-2>", on_right_click)
canvas.bind("<Motion>", on_move)
canvas.bind("<Leave>", on_leave)
root.bind("<KeyPress-Shift_L>", lambda _e: on_shift_change(True))
root.bind("<KeyPress-Shift_R>", lambda _e: on_shift_change(True))
root.bind("<KeyRelease>", on_key_release)
root.bind("<FocusOut>", lambda _e: on_shift_change(False))

# Right Icon-Only Tool Panel
right_panel = tk.Frame(body, bg="#dfd3b8", width=84, padx=6, pady=6)
right_panel.pack(side=tk.RIGHT, fill=tk.Y)
right_panel.pack_propagate(False)

brush_cv = tk.Canvas(
    right_panel,
    height=38,
    bg="#8d826c",
    bd=0,
    highlightthickness=0,
    highlightbackground="#212121",
    cursor="hand2",
)
brush_cv.pack(fill=tk.X, pady=(0, 4))
brush_cv.bind("<Configure>", lambda e, cv=brush_cv: (cv.delete("all"), draw_brush_icon(cv, e.width / 2, e.height / 2)))
brush_cv.bind("<Button-1>", lambda _e: select_tool("brush"))
tool_canvases["brush"] = brush_cv

line_cv = tk.Canvas(
    right_panel,
    height=36,
    bg="#8d826c",
    bd=0,
    highlightthickness=0,
    highlightbackground="#212121",
    cursor="hand2",
)
line_cv.bind("<Configure>", lambda e, cv=line_cv: (cv.delete("all"), draw_line_icon(cv, e.width / 2, e.height / 2)))
line_cv.bind("<Button-1>", lambda _e: select_tool("line"))
tool_canvases["line"] = line_cv

text_cv = tk.Canvas(
    right_panel,
    height=34,
    bg="#8d826c",
    bd=0,
    highlightthickness=0,
    highlightbackground="#212121",
    cursor="hand2",
)
text_cv.bind("<Configure>", lambda e, cv=text_cv: (cv.delete("all"), draw_text_icon(cv, e.width / 2, e.height / 2)))
text_cv.bind("<Button-1>", lambda _e: select_tool("text"))
tool_canvases["text"] = text_cv

tk.Frame(right_panel, height=2, bg="#b5a788").pack(fill=tk.X, pady=4)

for px, dot_r in BRUSH_SIZES:
    sz_cv = tk.Canvas(
        right_panel,
        height=30,
        bg="#8d826c",
        bd=0,
        highlightthickness=0,
        highlightbackground="#212121",
        cursor="hand2",
    )
    sz_cv.pack(fill=tk.X, pady=2)

    def _draw_dot(event, cv=sz_cv, r=dot_r):
        cv.delete("all")
        cx, cy = event.width / 2, event.height / 2
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#fffdf7", outline="#212121", width=1)

    sz_cv.bind("<Configure>", _draw_dot)
    sz_cv.bind("<Button-1>", lambda _e, p=px: select_size(p))
    size_canvases[px] = sz_cv

tk.Frame(right_panel, height=2, bg="#b5a788").pack(fill=tk.X, pady=4)

STAMP_ICON_COLORS = {
    "Star": "#fdd835",
    "Heart": "#ff5252",
    "Smile": "#ffeb3b",
    "Sun": "#ffb300",
    "Flower": "#ff80ab",
    "Paw": "#d7ccc8",
}

for stamp_name in STAMPS:
    st_cv = tk.Canvas(
        right_panel,
        height=34,
        bg="#8d826c",
        bd=0,
        highlightthickness=0,
        highlightbackground="#212121",
        cursor="hand2",
    )
    st_cv.pack(fill=tk.X, pady=2)

    def _draw_stamp_btn(event, cv=st_cv, kind=stamp_name):
        cv.delete("all")
        draw_stamp_on_canvas(
            cv,
            kind,
            event.width / 2,
            event.height / 2,
            size=9,
            color=STAMP_ICON_COLORS[kind],
            min_radius=11,
            border_w=1,
        )

    st_cv.bind("<Configure>", _draw_stamp_btn)
    st_cv.bind("<Button-1>", lambda _e, s=stamp_name: select_tool(s))
    tool_canvases[stamp_name] = st_cv

apply_mode_ui()
refresh_tool_highlights()
root.after(100, restore_last_drawing)
root.mainloop()
