#!/usr/bin/env python3
"""
kidsmarble.py
Marble Run & Contraption Lab inspired by The Incredible Machine and Widget Workshop.
"""
import os
import copy
import json
import math
import time
import wave
import struct
import random
import subprocess
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
import shutil

def _detect_audio_player():
    # Prefer aplay on lightweight ALSA sessions; fall back to PulseAudio / PipeWire
    if shutil.which("aplay"):
        return ["aplay", "-q"]
    if shutil.which("pw-play"):
        return ["pw-play"]
    if shutil.which("paplay"):
        return ["paplay"]
    return None

_AUDIO_CMD = _detect_audio_player()

# --- Paths & Persistence ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE_DIR, "sounds_marble")
SETTINGS_FILE = os.path.join(BASE_DIR, "marble_settings.json")

DEFAULT_STATE = {
    "voice_on": True,
    "mode": "PUZZLE",       # "PUZZLE" or "SANDBOX"
    "puzzle_idx": 0,
    "stars_earned": 0,
    "sandbox_dropper": [180.0, 95.0],
    "sandbox_goal": [760.0, 440.0],
    "sandbox_parts": [],
}


def load_settings():
    st = dict(DEFAULT_STATE)
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                st.update(data)
        except Exception:
            pass
    return st


state = load_settings()


def save_settings():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
    except Exception:
        pass


# --- Offline Sound & Speech ---
def _generate_wav(path, freqs, dur_each=0.055, vol=0.25):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rate = 22050
    frames = bytearray()
    for freq in freqs:
        n_samples = int(rate * dur_each)
        for i in range(n_samples):
            t = i / float(rate)
            env = min(1.0, i / 110.0) * max(0.0, 1.0 - (i / float(n_samples)) ** 1.5)
            val = math.sin(2.0 * math.pi * freq * t) * vol * env
            frames.extend(struct.pack("<h", int(max(-32767, min(32767, val * 32767)))))
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(frames))


CLICK_SOUND = os.path.join(SOUND_DIR, "click.wav")
BOUNCE_SOUND = os.path.join(SOUND_DIR, "bounce.wav")
SWITCH_SOUND = os.path.join(SOUND_DIR, "switch.wav")
BUCKET_SOUND = os.path.join(SOUND_DIR, "bucket.wav")
ROTATE_SOUND = os.path.join(SOUND_DIR, "rotate.wav")
CLEAR_SOUND = os.path.join(SOUND_DIR, "clear.wav")
WIN_SOUND = os.path.join(SOUND_DIR, "win.wav")

_generate_wav(CLICK_SOUND, [520], 0.04, 0.22)
_generate_wav(BOUNCE_SOUND, [320, 480, 680], 0.04, 0.26)
_generate_wav(SWITCH_SOUND, [740, 980], 0.04, 0.22)
_generate_wav(BUCKET_SOUND, [280, 210], 0.055, 0.24)
_generate_wav(ROTATE_SOUND, [440, 554], 0.03, 0.18)
_generate_wav(CLEAR_SOUND, [380, 270], 0.055, 0.20)
_generate_wav(WIN_SOUND, [523, 659, 784, 1047, 1318], 0.085, 0.28)


def _generate_bell_win_wav(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rate = 22050
    frames = bytearray()

    # Part 1: Full-volume stereo desk-bell "DING!" (0.70s)
    bell_samples = int(rate * 0.70)
    for i in range(bell_samples):
        t = i / float(rate)
        env = min(1.0, i / 20.0) * math.exp(-t * 1.4)
        strike = math.exp(-t * 110.0) * (
            0.5 * math.sin(2.0 * math.pi * 2489.0 * t)
            + 0.4 * math.sin(2.0 * math.pi * 3136.0 * t)
        )
        tone = (
            0.55 * math.sin(2.0 * math.pi * 1046.5 * t)
            + 0.30 * math.sin(2.0 * math.pi * 1568.0 * t)
            + 0.15 * math.sin(2.0 * math.pi * 2093.0 * t)
        )
        val = math.tanh((tone + strike) * 3.0) * 0.98 * env
        sample = int(max(-32767, min(32767, val * 32767)))
        frames.extend(struct.pack("<hh", sample, sample))

    # Part 2: Celebratory fanfare notes (C5-E5-G5-C6-E6) in stereo
    for freq in (523.25, 659.25, 783.99, 1046.50, 1318.51):
        n_samples = int(rate * 0.085)
        for i in range(n_samples):
            t = i / float(rate)
            env = min(1.0, i / 50.0) * max(0.0, 1.0 - (i / float(n_samples)) ** 1.2)
            raw = math.sin(2.0 * math.pi * freq * t) + 0.45 * math.sin(4.0 * math.pi * freq * t)
            val = math.tanh(raw * 2.4) * 0.92 * env
            sample = int(max(-32767, min(32767, val * 32767)))
            frames.extend(struct.pack("<hh", sample, sample))

    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(frames))


BELL_SOUND = os.path.join(SOUND_DIR, "bell_win.wav")
_generate_bell_win_wav(BELL_SOUND)

def play_sound(wav_path):
    if _AUDIO_CMD is None or not os.path.exists(wav_path):
        return
    try:
        subprocess.Popen(_AUDIO_CMD + [wav_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


_speech_proc = None


def speak_text(text):
    global _speech_proc
    if not state.get("voice_on", True) or not text:
        return
    try:
        if _speech_proc is not None and _speech_proc.poll() is None:
            _speech_proc.terminate()
    except Exception:
        pass
    for cmd in (
        ["espeak-ng", "-s", "155", "-p", "55", text],
        ["espeak", "-s", "155", "-p", "55", text],
    ):
        try:
            _speech_proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception:
            continue


def play_uh_oh():
    global _speech_proc
    if not state.get("voice_on", True):
        return
    try:
        if _speech_proc is not None and _speech_proc.poll() is None:
            _speech_proc.terminate()
    except Exception:
        pass
    try:
        _speech_proc = subprocess.Popen(
            ["espeak-ng", "-v", "en-us+f3", "-s", "195", "-p", "65", "[['?V:?oU]]"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return
    except Exception:
        pass
    speak_text("Uh oh!")


# --- Part Definitions & Built-In Fix-the-Track Puzzles ---
PART_DEFS = {
    "ramp": {
        "label": "Ramp",
        "color": "#d9822b",
        "outline": "#7e4610",
        "half_len": 76.0,
        "half_thick": 8.0,
        "default_angle": 15,
        "rotatable": True,
    },
    "bounce": {
        "label": "Bounce Pad",
        "color": "#e53935",
        "outline": "#8e0000",
        "half_len": 46.0,
        "half_thick": 11.0,
        "default_angle": 0,
        "rotatable": True,
    },
    "seesaw": {
        "label": "Seesaw",
        "color": "#8e44ad",
        "outline": "#4a235a",
        "half_len": 78.0,
        "half_thick": 7.0,
        "default_angle": -15,
        "rotatable": True,
    },
    "fan": {
        "label": "Up Fan",
        "color": "#00897b",
        "outline": "#004d40",
        "half_len": 40.0,
        "half_thick": 14.0,
        "default_angle": 0,
        "rotatable": False,
    },
    "bucket": {
        "label": "Bucket",
        "color": "#1e88e5",
        "outline": "#0d47a1",
        "half_len": 30.0,
        "half_thick": 22.0,
        "default_angle": 0,
        "rotatable": True,
    },
    "switch": {
        "label": "Switch",
        "color": "#fdd835",
        "outline": "#9e7700",
        "half_len": 28.0,
        "half_thick": 4.0,
        "default_angle": 15,
        "rotatable": True,
    },
    "gate": {
        "label": "Gate",
        "color": "#546e7a",
        "outline": "#263238",
        "half_len": 10.0,
        "half_thick": 48.0,
        "default_angle": 0,
        "rotatable": False,
    },
}

PALETTE_ORDER = ["ramp", "bounce", "seesaw", "fan", "bucket", "switch", "gate"]

# Coordinates designed for ~880x490 board area
# --- Verified 1-Piece Solvable Puzzles (880x490 board area) ---
PUZZLES = [
    {
        "name": "Bridge the Gap",
        "hint": "Place 1 Ramp in the middle gap so the marble rolls into the bell!",
        "dropper": [160.0, 85.0],
        "goal": [625.0, 325.0],
        "fixed_parts": [
            {"kind": "ramp", "x": 200.0, "y": 165.0, "angle": 15, "locked": True},
            {"kind": "ramp", "x": 495.0, "y": 245.0, "angle": 15, "locked": True},
        ],
    },
    {
        "name": "Trampoline Hop",
        "hint": "Put a Bounce Pad at the end of the slide to hop over the wall!",
        "dropper": [155.0, 85.0],
        "goal": [610.0, 290.0],
        "fixed_parts": [
            {"kind": "ramp", "x": 195.0, "y": 165.0, "angle": 18, "locked": True},
            {"kind": "gate", "x": 405.0, "y": 335.0, "angle": 0, "locked": True},
            {"kind": "ramp", "x": 510.0, "y": 245.0, "angle": 15, "locked": True},
        ],
    },
    {
        "name": "Wind Elevator",
        "hint": "Place an Up Fan below the gap to lift the marble onto the high ramp!",
        "dropper": [155.0, 110.0],
        "goal": [640.0, 195.0],
        "fixed_parts": [
            {"kind": "ramp", "x": 195.0, "y": 205.0, "angle": 15, "locked": True},
            {"kind": "ramp", "x": 510.0, "y": 145.0, "angle": 12, "locked": True},
        ],
    },
    {
        "name": "Seesaw Crossing",
        "hint": "Put a Seesaw between the slides so the marble tips across!",
        "dropper": [160.0, 85.0],
        "goal": [635.0, 325.0],
        "fixed_parts": [
            {"kind": "ramp", "x": 200.0, "y": 165.0, "angle": 15, "locked": True},
            {"kind": "ramp", "x": 505.0, "y": 245.0, "angle": 15, "locked": True},
        ],
    },
    {
        "name": "Tipping Bucket",
        "hint": "Catch the falling marble in a Bucket so it tips onto the slide!",
        "dropper": [255.0, 80.0],
        "goal": [615.0, 345.0],
        "fixed_parts": [
            {"kind": "ramp", "x": 380.0, "y": 265.0, "angle": 15, "locked": True},
            {"kind": "ramp", "x": 525.0, "y": 305.0, "angle": 15, "locked": True},
        ],
    },
    {
        "name": "Open the Gate",
        "hint": "Put a Switch on the slide to open the Gate blocking the bell!",
        "dropper": [155.0, 85.0],
        "goal": [645.0, 315.0],
        "fixed_parts": [
            {"kind": "ramp", "x": 195.0, "y": 165.0, "angle": 15, "locked": True},
            {"kind": "ramp", "x": 345.0, "y": 205.0, "angle": 15, "locked": True},
            {"kind": "ramp", "x": 495.0, "y": 245.0, "angle": 15, "locked": True},
            {"kind": "gate", "x": 555.0, "y": 225.0, "angle": 0, "locked": True},
        ],
    },
]

# --- Runtime Application State ---
parts = []              # list of dicts: {"id", "kind", "x", "y", "angle", "locked"}
next_part_id = 1
selected_id = None
moving_target = None    # None, ("part", part_id), ("dropper", None), or ("goal", None)
grab_backup = None
undo_stack = []

dropper_pos = [160.0, 95.0]
goal_pos = [740.0, 400.0]

sim_running = False
sim_won = False
sim_star_given = False
sim_after_id = None
ball = None             # {"x", "y", "vx", "vy", "r", "held_by", "hold_timer"}
trail_pts = []          # [(x, y), ...]
part_dyn = {}           # dynamic runtime state per part id (seesaw angle, bucket tilt/cool, switch, wind phase)
sparkle_items = []
next_btn_rect = None
last_escape_time = 0.0
icon_cache = {}

BALL_RADIUS = 13.0
SNAP_GRID = 5.0
ENDPOINT_SNAP_DIST = 18.0


def _alloc_id():
    global next_part_id
    pid = next_part_id
    next_part_id += 1
    return pid


def _get_part(pid):
    for p in parts:
        if p["id"] == pid:
            return p
    return None


def push_undo():
    undo_stack.append((copy.deepcopy(parts), list(dropper_pos), list(goal_pos)))
    if len(undo_stack) > 25:
        undo_stack.pop(0)
    update_action_buttons()


def _sync_sandbox_to_state():
    if state["mode"] == "SANDBOX":
        state["sandbox_dropper"] = [round(dropper_pos[0], 1), round(dropper_pos[1], 1)]
        state["sandbox_goal"] = [round(goal_pos[0], 1), round(goal_pos[1], 1)]
        state["sandbox_parts"] = [
            {"kind": p["kind"], "x": round(p["x"], 1), "y": round(p["y"], 1), "angle": p["angle"] % 360}
            for p in parts
        ]
        save_settings()


# --- Custom PIL Icons for Bottom Action Bar ---
def make_rotate_icon(clockwise=True, size=24, color="#ffffff"):
    key = ("rot", clockwise, size, color)
    if key in icon_cache:
        return icon_cache[key]
    scale = 3
    S = size * scale
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = int(S * 0.18)
    w = max(4, int(S * 0.13))

    if clockwise:
        d.arc([pad, pad, S - pad, S - pad], start=210, end=70, fill=color, width=w)
        ang = math.radians(70)
        r = (S - 2 * pad) * 0.5
        cx = S * 0.5 + r * math.cos(ang)
        cy = S * 0.5 + r * math.sin(ang)
        head = S * 0.20
        pts = [
            (cx - head * 0.85, cy + head * 0.15),
            (cx + head * 0.35, cy - head * 0.65),
            (cx + head * 0.35, cy + head * 0.75),
        ]
        d.polygon(pts, fill=color)
    else:
        d.arc([pad, pad, S - pad, S - pad], start=110, end=330, fill=color, width=w)
        ang = math.radians(110)
        r = (S - 2 * pad) * 0.5
        cx = S * 0.5 + r * math.cos(ang)
        cy = S * 0.5 + r * math.sin(ang)
        head = S * 0.20
        pts = [
            (cx + head * 0.85, cy + head * 0.15),
            (cx - head * 0.35, cy - head * 0.65),
            (cx - head * 0.35, cy + head * 0.75),
        ]
        d.polygon(pts, fill=color)

    out = img.resize((size, size), Image.Resampling.LANCZOS)
    photo = ImageTk.PhotoImage(out)
    icon_cache[key] = photo
    return photo


def make_copy_icon(size=22, color="#ffffff"):
    key = ("copy", size, color)
    if key in icon_cache:
        return icon_cache[key]
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([2, 6, size - 7, size - 2], outline=color, width=2)
    d.rectangle([6, 2, size - 2, size - 6], fill=color, outline="#004d40", width=1)
    photo = ImageTk.PhotoImage(img)
    icon_cache[key] = photo
    return photo


# --- Geometry & 2D Kinematics Physics Engine ---
def _oriented_box_corners(cx, cy, half_len, half_thick, angle_deg):
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    local = [
        (-half_len, -half_thick),
        (half_len, -half_thick),
        (half_len, half_thick),
        (-half_len, half_thick),
    ]
    return [(cx + lx * ca - ly * sa, cy + lx * sa + ly * ca) for lx, ly in local]


def _closest_point_on_obb(px, py, cx, cy, half_len, half_thick, angle_deg):
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    dx, dy = px - cx, py - cy
    # Project into part's local space
    lx = dx * ca + dy * sa
    ly = -dx * sa + dy * ca
    clx = max(-half_len, min(half_len, lx))
    cly = max(-half_thick, min(half_thick, ly))
    # Back to world space
    wx = cx + clx * ca - cly * sa
    wy = cy + clx * sa + cly * ca
    return wx, wy, lx, ly


def reset_simulation(keep_trail=False):
    global sim_running, sim_won, ball, part_dyn
    if sim_after_id is not None:
        try:
            root.after_cancel(sim_after_id)
        except Exception:
            pass
    sim_running = False
    sim_won = False
    ball = None
    if not keep_trail:
        trail_pts.clear()
    part_dyn.clear()
    for p in parts:
        part_dyn[p["id"]] = {
            "tilt": 0.0,
            "omega": 0.0,
            "triggered": False,
            "cooldown": 0,
            "dumped": False,
        }
    update_top_buttons()
    redraw_board()


def start_simulation():
    global sim_running, sim_won, ball, moving_target, grab_backup
    if moving_target is not None:
        cancel_grab()
    reset_simulation(keep_trail=False)
    sim_running = True
    sim_won = False
    ball = {
        "x": dropper_pos[0],
        "y": dropper_pos[1] + 22.0,
        "vx": 0.0,
        "vy": 0.0,
        "r": BALL_RADIUS,
        "held_by": None,
        "hold_timer": 0,
    }
    trail_pts.append((ball["x"], ball["y"]))
    play_sound(CLICK_SOUND)
    update_top_buttons()
    step_simulation()


def toggle_run_stop():
    if sim_running:
        reset_simulation(keep_trail=True)
        play_sound(CLEAR_SOUND)
    else:
        start_simulation()


def _switches_active():
    for p in parts:
        if p["kind"] == "switch" and part_dyn.get(p["id"], {}).get("triggered", False):
            return True
    return False


def step_simulation():
    global sim_running, sim_won, sim_star_given, sim_after_id, ball
    if not sim_running or ball is None:
        return

    w = max(400, canvas.winfo_width())
    h = max(300, canvas.winfo_height())

    # Sub-step integration (4 sub-steps per 22ms frame) prevents tunneling through thin ramps
    substeps = 4
    dt = 0.25
    gravity = 0.62
    gates_open = _switches_active()

    for _ in range(substeps):
        if ball["held_by"] is not None:
            bpart = _get_part(ball["held_by"])
            if bpart is None:
                ball["held_by"] = None
            else:
                dyn = part_dyn[bpart["id"]]
                ball["hold_timer"] += 1
                dump_dir = dyn.get("dump_dir", 1.0)
                target_tilt = dump_dir * 110.0
                dyn["tilt"] += (target_tilt - dyn["tilt"]) * 0.09
                rad = math.radians(bpart["angle"] + dyn["tilt"])
                ball["x"] = bpart["x"] + math.sin(rad) * 10.0
                ball["y"] = bpart["y"] - math.cos(rad) * 4.0
                if ball["hold_timer"] >= 52:
                    ball["held_by"] = None
                    dyn["dumped"] = True
                    dyn["cooldown"] = 45
                    ball["vx"] = dump_dir * 3.4
                    ball["vy"] = 1.0
                    play_sound(BUCKET_SOUND)
            continue

        # Apply gravity & light air drag
        ball["vy"] += gravity * dt
        ball["vx"] *= (1.0 - 0.002 * dt)
        ball["vy"] *= (1.0 - 0.002 * dt)

        # Upward Fan Wind Columns (paused when a Switch toggles fans OFF)
        if not gates_open:
            for p in parts:
                if p["kind"] == "fan":
                    if abs(ball["x"] - p["x"]) <= 44.0 and (p["y"] - 240.0) <= ball["y"] <= p["y"]:
                        ball["vy"] -= 1.28 * dt
                        ball["vx"] += (p["x"] - ball["x"]) * 0.006 * dt

        ball["x"] += ball["vx"] * dt
        ball["y"] += ball["vy"] * dt

        # Board wall bounces
        if ball["x"] - ball["r"] < 14.0:
            ball["x"] = 14.0 + ball["r"]
            ball["vx"] = abs(ball["vx"]) * 0.72
        elif ball["x"] + ball["r"] > w - 14.0:
            ball["x"] = w - 14.0 - ball["r"]
            ball["vx"] = -abs(ball["vx"]) * 0.72
        if ball["y"] - ball["r"] < 42.0:
            ball["y"] = 42.0 + ball["r"]
            ball["vy"] = abs(ball["vy"]) * 0.55

        # Collide with every contraption part
        for p in parts:
            kind = p["kind"]
            pdef = PART_DEFS[kind]
            dyn = part_dyn.setdefault(
                p["id"],
                {"tilt": 0.0, "omega": 0.0, "triggered": False, "cooldown": 0, "dumped": False},
            )
            if dyn["cooldown"] > 0:
                dyn["cooldown"] -= 1

            if kind == "gate" and gates_open:
                continue

            if kind == "bucket":
                if dyn["cooldown"] == 0 and math.hypot(ball["x"] - p["x"], ball["y"] - p["y"]) < 26.0:
                    ball["held_by"] = p["id"]
                    ball["hold_timer"] = 0
                    # Tip toward pre-tilted angle if tilted, else toward whichever side the marble landed on
                    ang_norm = ((p["angle"] + 180) % 360) - 180
                    if abs(ang_norm) >= 5:
                        dyn["dump_dir"] = 1.0 if ang_norm > 0 else -1.0
                    else:
                        offset = (ball["x"] - p["x"]) + ball["vx"] * 2.0
                        dyn["dump_dir"] = 1.0 if offset >= 0 else -1.0
                    ball["vx"] = 0.0
                    ball["vy"] = 0.0
                    play_sound(CLICK_SOUND)
                    break
                continue

            eff_angle = p["angle"] + (dyn["tilt"] if kind == "seesaw" else 0.0)
            wx, wy, lx, _ly = _closest_point_on_obb(
                ball["x"], ball["y"], p["x"], p["y"], pdef["half_len"], pdef["half_thick"], eff_angle
            )
            dx = ball["x"] - wx
            dy = ball["y"] - wy
            dist = math.hypot(dx, dy)

            if dist < ball["r"]:
                if dist > 1e-5:
                    nx, ny = dx / dist, dy / dist
                else:
                    rad = math.radians(eff_angle)
                    nx, ny = math.sin(rad), -math.cos(rad)

                # Push marble out of penetration
                overlap = ball["r"] - dist
                ball["x"] += nx * overlap
                ball["y"] += ny * overlap

                vn = ball["vx"] * nx + ball["vy"] * ny
                if vn < 0.0:
                    if kind == "bounce":
                        rad = math.radians(eff_angle)
                        bnx, bny = math.sin(rad), -math.cos(rad)
                        if bny > 0:
                            bnx, bny = -bnx, -bny
                        # Spring trampoline adds controlled boost up to a capped launch speed
                        speed = min(14.5, max(10.8, abs(vn) * 1.15))
                        ball["vx"] = ball["vx"] * 0.45 + bnx * speed
                        ball["vy"] = bny * speed
                        if dyn["cooldown"] == 0:
                            dyn["cooldown"] = 18
                            play_sound(BOUNCE_SOUND)
                    else:
                        restitution = 0.14 if kind in ("ramp", "seesaw", "switch") else 0.50
                        ball["vx"] -= (1.0 + restitution) * vn * nx
                        ball["vy"] -= (1.0 + restitution) * vn * ny
                        # Light rolling friction so marbles build steady horizontal speed on ramps
                        tx, ty = -ny, nx
                        vt = ball["vx"] * tx + ball["vy"] * ty
                        ball["vx"] -= 0.012 * vt * tx
                        ball["vy"] -= 0.012 * vt * ty

                if kind == "seesaw":
                    # Gentle pivot torque so a marble rolling from the high side crosses the center and tips the exit down
                    dyn["omega"] += (lx / pdef["half_len"]) * 0.085 * dt

                if kind == "switch":
                    wx, wy, lx, ly = _closest_point_on_obb(
                        ball["x"], ball["y"], p["x"], p["y"], pdef["half_len"], pdef["half_thick"] + 5.0, p["angle"]
                    )
                    if math.hypot(ball["x"] - wx, ball["y"] - wy) < ball["r"]:
                        if not dyn["triggered"]:
                            dyn["triggered"] = True
                            play_sound(SWITCH_SOUND)
                            has_fan = any(pt["kind"] == "fan" for pt in parts)
                            has_gate = any(pt["kind"] == "gate" for pt in parts)
                            if has_fan and has_gate:
                                speak_text("Switch clicked! Gate open and fan off!")
                            elif has_fan:
                                speak_text("Switch clicked! Fan turned off!")
                            else:
                                speak_text("Switch clicked! Gate open!")
                    continue

        # Update dynamic seesaw angles
        for p in parts:
            if p["kind"] == "seesaw":
                dyn = part_dyn[p["id"]]
                dyn["omega"] *= 0.96
                dyn["tilt"] = max(-26.0, min(26.0, dyn["tilt"] + dyn["omega"] * dt))

        # Check Goal Bell / Basket hit
        if math.hypot(ball["x"] - goal_pos[0], ball["y"] - goal_pos[1]) <= ball["r"] + 24.0:
            sim_running = False
            sim_won = True
            if state["mode"] == "PUZZLE" and not sim_star_given:
                sim_star_given = True
                state["stars_earned"] = state.get("stars_earned", 0) + 1
                save_settings()
            play_sound(BELL_SOUND)
            if state["mode"] == "PUZZLE":
                puz = PUZZLES[state["puzzle_idx"] % len(PUZZLES)]
                msg = f"Congratulations! You solved {puz['name']}! Click the green Next Puzzle button!"
            else:
                msg = "Congratulations! You reached the goal!"
            root.after(750, lambda m=msg: speak_text(m))
            update_top_buttons()
            _spawn_sparkles(goal_pos[0], goal_pos[1])
            redraw_board()
            return

        # Stop if marble falls off bottom of screen
        if ball["y"] - ball["r"] > h + 20.0:
            sim_running = False
            play_sound(CLEAR_SOUND)
            update_top_buttons()
            redraw_board()
            return

    if not trail_pts or math.hypot(ball["x"] - trail_pts[-1][0], ball["y"] - trail_pts[-1][1]) >= 12.0:
        trail_pts.append((ball["x"], ball["y"]))
        if len(trail_pts) > 160:
            trail_pts.pop(0)

    redraw_board()
    sim_after_id = root.after(22, step_simulation)


def _spawn_sparkles(cx, cy):
    colors = ["#fdd835", "#ff7043", "#29b6f6", "#66bb6a", "#ab47bc"]
    for _ in range(26):
        ang = random.uniform(0, 2 * math.pi)
        spd = random.uniform(2.5, 8.0)
        sparkle_items.append({
            "x": cx,
            "y": cy,
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd - 2.2,
            "r": random.randint(5, 9),
            "col": random.choice(colors),
            "life": random.randint(18, 30),
        })
    _tick_sparkles()


def _tick_sparkles():
    if not sparkle_items:
        return
    alive = []
    for sp in sparkle_items:
        sp["x"] += sp["vx"]
        sp["y"] += sp["vy"]
        sp["vy"] += 0.28
        sp["life"] -= 1
        if sp["life"] > 0:
            alive.append(sp)
    sparkle_items[:] = alive
    redraw_board()
    if sparkle_items:
        root.after(35, _tick_sparkles)


# --- Tkinter UI Setup ---
root = tk.Tk()
root.title("KidMarble - Contraption & Marble Run Lab")
root.configure(bg="#efe6d5")
root.attributes("-fullscreen", True)

ui_font = "DejaVu Sans"

# Top Control Bar
top_bar = tk.Frame(root, bg="#e2d5be", height=54, bd=0)
top_bar.pack(side=tk.TOP, fill=tk.X)
top_bar.pack_propagate(False)

btn_style = {
    "font": (ui_font, 11, "bold"),
    "bd": 0,
    "fg": "white",
    "padx": 11,
    "pady": 6,
    "takefocus": 0,
    "cursor": "hand2",
}


def make_top_btn(parent, text, bg, cmd, side=tk.LEFT, padx=4):
    b = tk.Button(parent, text=text, bg=bg, activebackground=bg, activeforeground="white", command=cmd, **btn_style)
    b.pack(side=side, padx=padx, pady=7)
    return b


def cancel_grab():
    global selected_id, moving_target, grab_backup
    if moving_target is None:
        return
    kind_tag, tid = moving_target
    if kind_tag == "part":
        p = _get_part(tid)
        if p is not None:
            if grab_backup is None:
                parts.remove(p)
                selected_id = parts[-1]["id"] if parts else None
            else:
                p["x"] = grab_backup["x"]
                p["y"] = grab_backup["y"]
                p["angle"] = grab_backup["angle"]
    elif kind_tag == "dropper" and grab_backup is not None:
        dropper_pos[:] = grab_backup
    elif kind_tag == "goal" and grab_backup is not None:
        goal_pos[:] = grab_backup

    moving_target = None
    grab_backup = None
    play_sound(CLEAR_SOUND)
    _sync_sandbox_to_state()
    update_action_buttons()
    redraw_board()


def undo_last():
    global selected_id, moving_target, grab_backup
    if sim_running:
        reset_simulation(keep_trail=False)
    if moving_target is not None:
        cancel_grab()
        return
    if not undo_stack:
        return
    prev_parts, prev_drop, prev_goal = undo_stack.pop()
    parts[:] = prev_parts
    dropper_pos[:] = prev_drop
    goal_pos[:] = prev_goal
    selected_id = None
    for p in reversed(parts):
        if not p.get("locked", False):
            selected_id = p["id"]
            break
    moving_target = None
    grab_backup = None
    play_uh_oh()
    _sync_sandbox_to_state()
    update_action_buttons()
    redraw_board()


def load_current_puzzle(speak_prompt=True):
    global selected_id, moving_target, grab_backup, sim_star_given
    reset_simulation(keep_trail=False)
    undo_stack.clear()
    parts.clear()
    selected_id = None
    moving_target = None
    grab_backup = None
    sim_star_given = False

    puz = PUZZLES[state["puzzle_idx"] % len(PUZZLES)]
    dropper_pos[:] = list(puz["dropper"])
    goal_pos[:] = list(puz["goal"])
    for fp in puz["fixed_parts"]:
        parts.append({
            "id": _alloc_id(),
            "kind": fp["kind"],
            "x": float(fp["x"]),
            "y": float(fp["y"]),
            "angle": int(fp["angle"]) % 360,
            "locked": bool(fp.get("locked", True)),
        })
    if speak_prompt:
        speak_text(f"{puz['name']}. {puz['hint']}")
    update_top_buttons()
    update_action_buttons()
    redraw_board()


def restore_sandbox(speak_prompt=True):
    global selected_id, moving_target, grab_backup, sim_star_given
    reset_simulation(keep_trail=False)
    undo_stack.clear()
    parts.clear()
    selected_id = None
    moving_target = None
    grab_backup = None
    sim_star_given = False

    dropper_pos[:] = list(state.get("sandbox_dropper", [180.0, 95.0]))
    goal_pos[:] = list(state.get("sandbox_goal", [760.0, 440.0]))
    for sp in state.get("sandbox_parts", []):
        kind = sp.get("kind", "ramp")
        if kind in PART_DEFS:
            parts.append({
                "id": _alloc_id(),
                "kind": kind,
                "x": float(sp.get("x", 400.0)),
                "y": float(sp.get("y", 250.0)),
                "angle": int(sp.get("angle", 0)) % 360,
                "locked": False,
            })
    if parts:
        selected_id = parts[-1]["id"]
    if speak_prompt:
        speak_text("Sandbox mode! Build your own marble run and press Spacebar to test!")
    update_top_buttons()
    update_action_buttons()
    redraw_board()


def toggle_mode():
    if moving_target is not None:
        cancel_grab()
    play_sound(CLICK_SOUND)
    if state["mode"] == "PUZZLE":
        state["mode"] = "SANDBOX"
        save_settings()
        restore_sandbox(speak_prompt=True)
    else:
        _sync_sandbox_to_state()
        state["mode"] = "PUZZLE"
        save_settings()
        load_current_puzzle(speak_prompt=True)


def next_puzzle():
    if moving_target is not None:
        cancel_grab()
    play_sound(CLICK_SOUND)
    state["puzzle_idx"] = (state.get("puzzle_idx", 0) + 1) % len(PUZZLES)
    save_settings()
    load_current_puzzle(speak_prompt=True)


def rotate_selected(delta_deg=15):
    if selected_id is None:
        return
    p = _get_part(selected_id)
    if p is None or p.get("locked", False):
        return
    if not PART_DEFS[p["kind"]]["rotatable"]:
        return
    if sim_running:
        reset_simulation(keep_trail=False)
    if moving_target is None:
        push_undo()
    p["angle"] = (p["angle"] + delta_deg) % 360
    play_sound(ROTATE_SOUND)
    _sync_sandbox_to_state()
    redraw_board()


def copy_selected():
    global selected_id, moving_target, grab_backup
    if selected_id is None:
        return
    src = _get_part(selected_id)
    if src is None:
        return
    if sim_running:
        reset_simulation(keep_trail=False)
    if moving_target is not None:
        moving_target = None
        grab_backup = None
    push_undo()
    pid = _alloc_id()
    dup = {
        "id": pid,
        "kind": src["kind"],
        "x": src["x"] + 30.0,
        "y": src["y"] + 30.0,
        "angle": src["angle"],
        "locked": False,
    }
    parts.append(dup)
    selected_id = pid
    moving_target = ("part", pid)
    grab_backup = None
    play_sound(CLICK_SOUND)
    speak_text(f"Another {PART_DEFS[src['kind']]['label']}")
    update_action_buttons()
    redraw_board()


def delete_selected():
    global selected_id, moving_target, grab_backup
    if selected_id is None:
        return
    p = _get_part(selected_id)
    if p is None or p.get("locked", False):
        return
    if sim_running:
        reset_simulation(keep_trail=False)
    push_undo()
    parts.remove(p)
    moving_target = None
    grab_backup = None
    selected_id = None
    for rem in reversed(parts):
        if not rem.get("locked", False):
            selected_id = rem["id"]
            break
    play_sound(CLEAR_SOUND)
    _sync_sandbox_to_state()
    update_action_buttons()
    redraw_board()


def clear_removable_parts():
    global selected_id, moving_target, grab_backup
    if sim_running:
        reset_simulation(keep_trail=False)
    removable = [p for p in parts if not p.get("locked", False)]
    if not removable:
        return
    push_undo()
    parts[:] = [p for p in parts if p.get("locked", False)]
    selected_id = None
    moving_target = None
    grab_backup = None
    trail_pts.clear()
    play_sound(CLEAR_SOUND)
    speak_text("Cleared your parts!")
    _sync_sandbox_to_state()
    update_action_buttons()
    redraw_board()


def toggle_voice():
    state["voice_on"] = not state.get("voice_on", True)
    save_settings()
    play_sound(CLICK_SOUND)
    if state["voice_on"]:
        speak_text("Voice on")
    update_top_buttons()


def quit_app():
    if sim_running:
        reset_simulation(keep_trail=False)
    if moving_target is not None:
        cancel_grab()
    _sync_sandbox_to_state()
    save_settings()
    root.destroy()


run_btn = make_top_btn(top_bar, "▶ Run Marble", "#2e7d32", toggle_run_stop)
mode_btn = make_top_btn(top_bar, "Mode: Puzzles", "#ef6c00", toggle_mode)
next_puz_btn = make_top_btn(top_bar, "Next Puzzle ➔", "#ef6c00", next_puzzle)
undo_btn = make_top_btn(top_bar, "↶ Undo", "#d97724", undo_last)
clear_btn = make_top_btn(top_bar, "Clear Mine", "#8e6c68", clear_removable_parts)

quit_btn = make_top_btn(top_bar, "Quit", "#566573", quit_app, side=tk.RIGHT, padx=6)
voice_btn = make_top_btn(top_bar, "Voice: ON", "#54728c", toggle_voice, side=tk.RIGHT, padx=4)


def update_top_buttons():
    if sim_running:
        run_btn.config(text="■ Stop & Reset", bg="#c62828")
    else:
        run_btn.config(text="▶ Run Marble", bg="#2e7d32")

    if state["mode"] == "PUZZLE":
        mode_btn.config(text="Mode: Puzzles", bg="#ef6c00")
        next_puz_btn.config(
            text="★ Next Puzzle ➔" if sim_won else "Next Puzzle ➔",
            bg="#2e7d32" if sim_won else "#ef6c00",
        )
        next_puz_btn.pack(side=tk.LEFT, padx=4, pady=7, after=mode_btn)
    else:
        mode_btn.config(text="Mode: Sandbox", bg="#5e8371")
        next_puz_btn.pack_forget()

    if state.get("voice_on", True):
        voice_btn.config(text="Voice: ON", bg="#54728c")
    else:
        voice_btn.config(text="Voice: OFF", bg="#8d826c")


# --- Main Workspace: Left Parts Tray + Right Contraption Board & Action Bar ---
main_wrap = tk.Frame(root, bg="#efe6d5")
main_wrap.pack(fill=tk.BOTH, expand=True)

palette_canvas = tk.Canvas(main_wrap, width=136, bg="#e6dac3", highlightthickness=0, cursor="hand2")
palette_canvas.pack(side=tk.LEFT, fill=tk.Y)

right_area = tk.Frame(main_wrap, bg="#fbf7ee")
right_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

# Bottom Part Action Bar (with PIL curved-arrow Rotate icons)
action_bar = tk.Frame(right_area, bg="#e2d5be", height=54, bd=0)
action_bar.pack(side=tk.BOTTOM, fill=tk.X)
action_bar.pack_propagate(False)

rot_l_icon = make_rotate_icon(clockwise=False, size=24)
rot_r_icon = make_rotate_icon(clockwise=True, size=24)
copy_icon = make_copy_icon(size=20)

act_btn_cfg = {
    "font": (ui_font, 11, "bold"),
    "bd": 0,
    "fg": "white",
    "disabledforeground": "#d5d8dc",
    "padx": 13,
    "pady": 6,
    "takefocus": 0,
    "cursor": "hand2",
}

rot_l_btn = tk.Button(
    action_bar,
    text=" Tilt Left",
    image=rot_l_icon,
    compound=tk.LEFT,
    bg="#5c6bc0",
    activebackground="#3f51b5",
    activeforeground="white",
    command=lambda: rotate_selected(-15),
    **act_btn_cfg,
)
rot_l_btn.image = rot_l_icon
rot_l_btn.pack(side=tk.LEFT, padx=(12, 5), pady=7)

rot_r_btn = tk.Button(
    action_bar,
    text=" Tilt Right",
    image=rot_r_icon,
    compound=tk.LEFT,
    bg="#3949ab",
    activebackground="#283593",
    activeforeground="white",
    command=lambda: rotate_selected(15),
    **act_btn_cfg,
)
rot_r_btn.image = rot_r_icon
rot_r_btn.pack(side=tk.LEFT, padx=5, pady=7)

copy_btn = tk.Button(
    action_bar,
    text=" Copy Part",
    image=copy_icon,
    compound=tk.LEFT,
    bg="#00897b",
    activebackground="#00695c",
    activeforeground="white",
    command=copy_selected,
    **act_btn_cfg,
)
copy_btn.image = copy_icon
copy_btn.pack(side=tk.LEFT, padx=5, pady=7)

del_btn = tk.Button(
    action_bar,
    text="✖ Remove",
    bg="#c0392b",
    activebackground="#962d22",
    activeforeground="white",
    command=delete_selected,
    **act_btn_cfg,
)
del_btn.pack(side=tk.LEFT, padx=5, pady=7)

hint_lbl = tk.Label(
    action_bar,
    text="Pick a part on the left • Press Spacebar to run marble!",
    bg="#e2d5be",
    fg="#5d4e37",
    font=(ui_font, 10, "bold"),
)
hint_lbl.pack(side=tk.RIGHT, padx=12)

canvas = tk.Canvas(right_area, bg="#fbf7ee", highlightthickness=0, cursor="hand2")
canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)


def update_action_buttons():
    p = _get_part(selected_id) if selected_id is not None else None
    can_edit = p is not None and not p.get("locked", False)
    can_rot = can_edit and PART_DEFS[p["kind"]]["rotatable"]

    rot_l_btn.config(state=tk.NORMAL if can_rot else tk.DISABLED, bg="#5c6bc0" if can_rot else "#a6acaf")
    rot_r_btn.config(state=tk.NORMAL if can_rot else tk.DISABLED, bg="#3949ab" if can_rot else "#a6acaf")
    copy_btn.config(state=tk.NORMAL if can_edit else tk.DISABLED, bg="#00897b" if can_edit else "#a6acaf")
    del_btn.config(state=tk.NORMAL if can_edit else tk.DISABLED, bg="#c0392b" if can_edit else "#a6acaf")

    has_undo = len(undo_stack) > 0
    undo_btn.config(state=tk.NORMAL if has_undo else tk.DISABLED, bg="#d97724" if has_undo else "#a6acaf")

    if moving_target is not None:
        hint_lbl.config(text="Click board to place • Tilt Left/Right or Wheel angles • Right-click cancels")
    elif can_edit:
        hint_lbl.config(text="Click part to move • Tilt Left/Right angles • Spacebar runs marble")
    else:
        hint_lbl.config(text="Pick a part on the left • Click your parts to move • Spacebar runs marble")


def draw_palette():
    palette_canvas.delete("all")
    h = max(460, palette_canvas.winfo_height())
    row_h = h / float(len(PALETTE_ORDER))
    palette_canvas.create_line(135, 0, 135, h, fill="#cbbba0", width=2)

    for idx, kind in enumerate(PALETTE_ORDER):
        cy = row_h * (idx + 0.5) - 7
        cx = 68
        palette_canvas.create_rectangle(
            10, idx * row_h + 6, 126, (idx + 1) * row_h - 6,
            fill="#faf4e8", outline="#cbbba0", width=2,
        )
        _draw_part_graphic(palette_canvas, kind, cx, cy, PART_DEFS[kind]["default_angle"], scale=0.58)
        palette_canvas.create_text(
            cx, (idx + 1) * row_h - 16,
            text=PART_DEFS[kind]["label"],
            font=(ui_font, 9, "bold"),
            fill="#4a4031",
        )


def queue_part_placement(kind, spawn_y=None):
    global selected_id, moving_target, grab_backup
    if sim_running:
        reset_simulation(keep_trail=False)
    if moving_target is not None:
        cancel_grab()

    push_undo()
    h = max(300, canvas.winfo_height())
    sy = max(55.0, min(h - 40.0, float(spawn_y if spawn_y is not None else h * 0.5)))

    pid = _alloc_id()
    new_part = {
        "id": pid,
        "kind": kind,
        "x": 64.0,
        "y": sy,
        "angle": PART_DEFS[kind]["default_angle"],
        "locked": False,
    }
    parts.append(new_part)
    selected_id = pid
    moving_target = ("part", pid)
    grab_backup = None

    play_sound(CLICK_SOUND)
    speak_text(PART_DEFS[kind]["label"])
    update_action_buttons()
    redraw_board()


def on_palette_press(event):
    h = max(460, palette_canvas.winfo_height())
    row_h = h / float(len(PALETTE_ORDER))
    idx = int(event.y // row_h)
    if 0 <= idx < len(PALETTE_ORDER):
        queue_part_placement(PALETTE_ORDER[idx], spawn_y=event.y)


# --- Custom Vector Drawing for Each Contraption Part ---
def _draw_part_graphic(cv, kind, cx, cy, angle_deg, scale=1.0, selected=False, locked=False, dyn=None):
    pdef = PART_DEFS[kind]
    hl = pdef["half_len"] * scale
    ht = pdef["half_thick"] * scale

    if kind == "ramp":
        pts = _oriented_box_corners(cx, cy, hl, ht, angle_deg)
        flat = [c for pt in pts for c in pt]
        cv.create_polygon(
            *flat,
            fill="#a1887f" if locked else pdef["color"],
            outline="#111111" if selected else pdef["outline"],
            width=4 if selected else 2,
        )
        # Wood grain stripe
        rad = math.radians(angle_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        cv.create_line(
            cx - hl * 0.78 * ca, cy - hl * 0.78 * sa,
            cx + hl * 0.78 * ca, cy + hl * 0.78 * sa,
            fill="#ffe0b2" if not locked else "#d7ccc8",
            width=max(2, int(3 * scale)),
        )

    elif kind == "bounce":
        pts = _oriented_box_corners(cx, cy, hl, ht, angle_deg)
        flat = [c for pt in pts for c in pt]
        cv.create_polygon(
            *flat,
            fill=pdef["color"],
            outline="#111111" if selected else pdef["outline"],
            width=4 if selected else 2,
        )
        # Yellow spring top stripe
        rad = math.radians(angle_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        off_x = math.sin(rad) * (ht * 0.55)
        off_y = -math.cos(rad) * (ht * 0.55)
        cv.create_line(
            cx - hl * 0.85 * ca + off_x, cy - hl * 0.85 * sa + off_y,
            cx + hl * 0.85 * ca + off_x, cy + hl * 0.85 * sa + off_y,
            fill="#ffee58",
            width=max(2, int(4 * scale)),
        )

    elif kind == "seesaw":
        tilt = dyn.get("tilt", 0.0) if dyn else 0.0
        eff_ang = angle_deg + tilt
        pts = _oriented_box_corners(cx, cy, hl, ht, eff_ang)
        flat = [c for pt in pts for c in pt]
        cv.create_polygon(
            *flat,
            fill=pdef["color"],
            outline="#111111" if selected else pdef["outline"],
            width=4 if selected else 2,
        )
        # Center fulcrum triangle
        f = 13.0 * scale
        cv.create_polygon(
            cx, cy, cx - f, cy + f * 1.4, cx + f, cy + f * 1.4,
            fill="#f39c12", outline="#7e5109", width=2,
        )

    elif kind == "fan":
        fan_on = not _switches_active()
        pts = _oriented_box_corners(cx, cy, hl, ht, 0)
        flat = [c for pt in pts for c in pt]
        cv.create_polygon(
            *flat,
            fill=pdef["color"] if fan_on else "#78909c",
            outline="#111111" if selected else pdef["outline"],
            width=4 if selected else 2,
        )
        # Fan blades + animated wind lines above when active
        for bx in (-hl * 0.5, 0.0, hl * 0.5):
            cv.create_oval(
                cx + bx - 7 * scale, cy - 5 * scale,
                cx + bx + 7 * scale, cy + 5 * scale,
                fill="#b2dfdb" if fan_on else "#cfd8dc",
                outline="#004d40",
                width=1,
            )
        if scale >= 0.9 and fan_on:
            phase = int(time.time() * 14) % 24
            for wx in (-24, 0, 24):
                wy1 = cy - 28 - phase
                cv.create_line(cx + wx, wy1, cx + wx, wy1 - 24, fill="#4db6ac", width=2, dash=(4, 4))

    elif kind == "bucket":
        tilt = dyn.get("tilt", 0.0) if dyn else 0.0
        eff_ang = angle_deg + tilt
        rad = math.radians(eff_ang)
        ca, sa = math.cos(rad), math.sin(rad)
        # Open-top U-cup polygon
        w_cup = 26.0 * scale
        h_cup = 22.0 * scale
        thick = 6.0 * scale
        raw = [
            (-w_cup, -h_cup),
            (-w_cup + thick, -h_cup),
            (-w_cup + thick, h_cup - thick),
            (w_cup - thick, h_cup - thick),
            (w_cup - thick, -h_cup),
            (w_cup, -h_cup),
            (w_cup, h_cup),
            (-w_cup, h_cup),
        ]
        wpts = [(cx + px * ca - py * sa, cy + px * sa + py * ca) for px, py in raw]
        flat = [c for pt in wpts for c in pt]
        cv.create_polygon(
            *flat,
            fill=pdef["color"],
            outline="#111111" if selected else pdef["outline"],
            width=4 if selected else 2,
        )
        cv.create_oval(cx - 4 * scale, cy - 4 * scale, cx + 4 * scale, cy + 4 * scale, fill="#fdd835", outline="#111111")

    elif kind == "switch":
        trig = dyn.get("triggered", False) if dyn else False
        pts = _oriented_box_corners(cx, cy, hl, ht, angle_deg)
        flat = [c for pt in pts for c in pt]
        cv.create_polygon(
            *flat,
            fill="#66bb6a" if trig else pdef["color"],
            outline="#111111" if selected else pdef["outline"],
            width=4 if selected else 2,
        )
        # Red/green button cap oriented along the switch's angle
        cap_off = (3.5 if trig else 6.5) * scale
        rad = math.radians(angle_deg)
        bx = cx + math.sin(rad) * cap_off
        by = cy - math.cos(rad) * cap_off
        cpts = _oriented_box_corners(bx, by, hl * 0.62, 2.5 * scale, angle_deg)
        cflat = [c for pt in cpts for c in pt]
        cv.create_polygon(
            *cflat,
            fill="#2e7d32" if trig else "#e53935",
            outline="#111111",
            width=1,
        )

    elif kind == "gate":
        if _switches_active():
            # Drawn faint & dashed when unlocked by a switch
            pts = _oriented_box_corners(cx, cy, hl, ht, 0)
            flat = [c for pt in pts for c in pt]
            cv.create_polygon(*flat, fill="", outline="#81c784", width=2, dash=(5, 4))
        else:
            pts = _oriented_box_corners(cx, cy, hl, ht, 0)
            flat = [c for pt in pts for c in pt]
            cv.create_polygon(*flat, fill=pdef["color"], outline=pdef["outline"], width=2)

def _draw_selection_box(cv, cx, cy, half_len, half_thick, angle_deg, is_grabbed=False):
    """KidComp convention: dashed outline when selected; bright gold fill + solid/dashed glow when grabbed."""
    pad = 8.0
    pts = _oriented_box_corners(cx, cy, half_len + pad, half_thick + pad, angle_deg)
    flat = [c for pt in pts for c in pt]
    if is_grabbed:
        # Translucent warm gold highlight fill (stipple='gray25' in Tkinter) + bright gold dashed border
        cv.create_polygon(
            *flat,
            fill="#ffd54f",
            stipple="gray25",
            outline="#ff8f00",
            width=3,
            dash=(6, 3),
        )
    else:
        # Crisp dashed selection outline when parked and selected
        cv.create_polygon(
            *flat,
            fill="",
            outline="#1565c0",
            width=2,
            dash=(5, 4),
        )

def redraw_board():
    global next_btn_rect
    next_btn_rect = None
    canvas.delete("all")
    w = max(300, canvas.winfo_width())
    h = max(300, canvas.winfo_height())
    cx = w * 0.5

    # Subtle pegboard dot grid
    step = 30
    for gx in range(30, w - 15, step):
        for gy in range(45, h - 15, step):
            canvas.create_oval(gx - 1, gy - 1, gx + 1, gy + 1, fill="#dfd3bc", outline="")

    # Mode Banner & Star Counter
    if state["mode"] == "PUZZLE":
        puz = PUZZLES[state["puzzle_idx"] % len(PUZZLES)]
        banner_txt = (
            f"★ Awesome! You solved {puz['name']}! ★"
            if sim_won
            else f"Puzzle {state['puzzle_idx'] + 1}/{len(PUZZLES)}: {puz['name']} — {puz['hint']}"
        )
        canvas.create_text(
            cx, 22,
            text=banner_txt,
            font=(ui_font, 13 if sim_won else 12, "bold"),
            fill="#2e7d32" if sim_won else "#4a4031",
        )
    else:
        canvas.create_text(
            cx, 22,
            text="Sandbox Contraption Lab — Move the Dropper, Bell & Parts, then press Spacebar!",
            font=(ui_font, 12, "bold"),
            fill="#4a4031",
        )

    canvas.create_text(
        w - 18, 22,
        text=f"★ {state.get('stars_earned', 0)}",
        font=(ui_font, 13, "bold"),
        fill="#ef6c00",
        anchor="e",
    )

    # Motion Trail Dots (helpful for kids tuning ramps!)
    for idx, (tx, ty) in enumerate(trail_pts):
        if idx % 2 == 0:
            canvas.create_oval(tx - 2.5, ty - 2.5, tx + 2.5, ty + 2.5, fill="#90caf9", outline="")

    # Draw Contraption Parts
    grabbed_part_id = moving_target[1] if (moving_target and moving_target[0] == "part") else None
    for p in parts:
        is_sel = (p["id"] == selected_id) and not p.get("locked", False)
        is_grab = (p["id"] == grabbed_part_id)
        pdef = PART_DEFS[p["kind"]]
        eff_ang = p["angle"] + (part_dyn.get(p["id"], {}).get("tilt", 0.0) if p["kind"] == "seesaw" else 0.0)

        if is_grab:
            _draw_selection_box(canvas, p["x"], p["y"], pdef["half_len"], pdef["half_thick"], eff_ang, is_grabbed=True)

        _draw_part_graphic(
            canvas,
            p["kind"],
            p["x"],
            p["y"],
            p["angle"],
            scale=1.0,
            selected=is_sel,
            locked=p.get("locked", False),
            dyn=part_dyn.get(p["id"]),
        )

        if is_sel and not is_grab:
            _draw_selection_box(canvas, p["x"], p["y"], pdef["half_len"], pdef["half_thick"], eff_ang, is_grabbed=False)

    # Draw Marble Dropper Chute
    dx, dy = dropper_pos
    if moving_target and moving_target[0] == "dropper":
        _draw_selection_box(canvas, dx, dy, 26.0, 24.0, 0, is_grabbed=True)
    canvas.create_rectangle(dx - 20, dy - 22, dx + 20, dy + 8, fill="#37474f", outline="#102027", width=2)
    canvas.create_polygon(
        dx - 24, dy + 8, dx + 24, dy + 8, dx + 16, dy + 22, dx - 16, dy + 22,
        fill="#546e7a", outline="#102027", width=2,
    )
    if not sim_running:
        # Ready marble peeking at mouth of chute
        canvas.create_oval(dx - 11, dy + 11, dx + 11, dy + 33, fill="#1e88e5", outline="#0d47a1", width=2)
        canvas.create_oval(dx - 6, dy + 15, dx - 1, dy + 20, fill="#bbdefb", outline="")

    # Draw Goal Bell / Basket
    gx, gy = goal_pos
    if moving_target and moving_target[0] == "goal":
        _draw_selection_box(canvas, gx, gy, 30.0, 30.0, 0, is_grabbed=True)
    canvas.create_oval(gx - 28, gy - 28, gx + 28, gy + 28, fill="#fff8e1", outline="#ffb300", width=3, dash=(5, 3))
    canvas.create_polygon(
        gx - 18, gy + 12, gx + 18, gy + 12,
        gx + 12, gy - 12, gx - 12, gy - 12,
        fill="#fdd835", outline="#9e7700", width=2,
    )
    canvas.create_oval(gx - 6, gy + 10, gx + 6, gy + 20, fill="#ff8f00", outline="#7e5109", width=2)

    # Draw Rolling Marble
    if ball is not None:
        bx, by, r = ball["x"], ball["y"], ball["r"]
        canvas.create_oval(bx - r, by - r, bx + r, by + r, fill="#1e88e5", outline="#0d47a1", width=2)
        canvas.create_oval(bx - r * 0.5, by - r * 0.55, bx - r * 0.1, by - r * 0.15, fill="#bbdefb", outline="")

    # Big On-Canvas Next Puzzle Button when Solved
    if state["mode"] == "PUZZLE" and sim_won:
        bw, bh = 235, 48
        bx1, by1 = cx - bw * 0.5, h - 68
        bx2, by2 = cx + bw * 0.5, by1 + bh
        next_btn_rect = (bx1, by1, bx2, by2)
        canvas.create_rectangle(bx1 + 3, by1 + 4, bx2 + 3, by2 + 4, fill="#1b5e20", outline="")
        canvas.create_rectangle(bx1, by1, bx2, by2, fill="#2e7d32", outline="#ffffff", width=3)
        canvas.create_text(
            cx, (by1 + by2) * 0.5,
            text="Next Puzzle ➔",
            font=(ui_font, 15, "bold"),
            fill="#ffffff",
        )

    # Celebration Sparkles
    for sp in sparkle_items:
        r = sp["r"]
        canvas.create_oval(sp["x"] - r, sp["y"] - r, sp["x"] + r, sp["y"] + r, fill=sp["col"], outline="")

    canvas.config(cursor="fleur" if moving_target is not None else "hand2")


# --- Click-to-Grab / Click-to-Drop, Right-Click Select, Wheel & Keyboard ---
def _snap_val(v):
    return round(v / SNAP_GRID) * SNAP_GRID


def _part_endpoints(p):
    """Returns the left and right centerline tip coordinates of a linear part."""
    kind = p["kind"]
    if kind not in ("ramp", "seesaw", "switch"):
        return []
    hl = PART_DEFS[kind]["half_len"]
    rad = math.radians(p["angle"])
    ca, sa = math.cos(rad), math.sin(rad)
    return [
        (p["x"] - hl * ca, p["y"] - hl * sa),
        (p["x"] + hl * ca, p["y"] + hl * sa),
    ]


def _apply_smart_snap(p, raw_x, raw_y):
    """Snaps Switch onto ramp surfaces, Ramp/Seesaw endpoints together, else 5px grid."""
    kind = p["kind"]

    # 1. Switch snaps flush onto the top surface of a nearby ramp
    if kind == "switch":
        best_d = 24.0
        best_pose = None
        for other in parts:
            if other["id"] == p["id"] or other["kind"] not in ("ramp", "seesaw"):
                continue
            ohl = PART_DEFS[other["kind"]]["half_len"]
            oht = PART_DEFS[other["kind"]]["half_thick"]
            wx, wy, lx, _ly = _closest_point_on_obb(
                raw_x, raw_y, other["x"], other["y"], ohl - 16.0, oht, other["angle"]
            )
            d = math.hypot(raw_x - wx, raw_y - wy)
            if d < best_d:
                best_d = d
                rad = math.radians(other["angle"])
                nx, ny = math.sin(rad), -math.cos(rad)
                if ny > 0:
                    nx, ny = -nx, -ny
                offset = PART_DEFS["switch"]["half_thick"] + 1.0
                best_pose = (wx + nx * offset, wy + ny * offset, other["angle"])
        if best_pose is not None:
            p["x"], p["y"], p["angle"] = best_pose
            return

    # 2. Ramp & Seesaw endpoints magnetically snap to other Ramp/Seesaw endpoints
    if kind in ("ramp", "seesaw"):
        hl = PART_DEFS[kind]["half_len"]
        rad = math.radians(p["angle"])
        ca, sa = math.cos(rad), math.sin(rad)
        my_offsets = [(-hl * ca, -hl * sa), (hl * ca, hl * sa)]

        best_d = ENDPOINT_SNAP_DIST
        best_xy = None
        for other in parts:
            if other["id"] == p["id"] or other["kind"] not in ("ramp", "seesaw"):
                continue
            for ox, oy in _part_endpoints(other):
                for dx_tip, dy_tip in my_offsets:
                    tip_x = raw_x + dx_tip
                    tip_y = raw_y + dy_tip
                    d = math.hypot(tip_x - ox, tip_y - oy)
                    if d < best_d:
                        cand_x = ox - dx_tip
                        cand_y = oy - dy_tip
                        if math.hypot(cand_x - other["x"], cand_y - other["y"]) > 30.0:
                            best_d = d
                            best_xy = (cand_x, cand_y)
        if best_xy is not None:
            p["x"], p["y"] = best_xy
            return

    # 3. Fallback: fine 5px pegboard grid
    p["x"] = _snap_val(raw_x)
    p["y"] = _snap_val(raw_y)


def find_movable_part_at(x, y):
    for p in reversed(parts):
        if p.get("locked", False):
            continue
        pdef = PART_DEFS[p["kind"]]
        _, _, lx, ly = _closest_point_on_obb(
            x, y, p["x"], p["y"], pdef["half_len"] + 8.0, pdef["half_thick"] + 10.0, p["angle"]
        )
        if abs(lx) <= pdef["half_len"] + 8.0 and abs(ly) <= pdef["half_thick"] + 10.0:
            return p
    return None


def on_canvas_press(event):
    global selected_id, moving_target, grab_backup
    if state["mode"] == "PUZZLE" and sim_won and next_btn_rect is not None:
        bx1, by1, bx2, by2 = next_btn_rect
        if bx1 <= event.x <= bx2 and by1 <= event.y <= by2:
            next_puzzle()
            return

    if sim_running:
        reset_simulation(keep_trail=False)

    w = max(300, canvas.winfo_width())
    h = max(300, canvas.winfo_height())

    # Second click while carrying drops the part/dropper/goal
    if moving_target is not None:
        kind_tag, tid = moving_target
        rx = max(36.0, min(w - 36.0, float(event.x)))
        ry = max(54.0, min(h - 32.0, float(event.y)))
        if kind_tag == "part":
            p = _get_part(tid)
            if p is not None:
                _apply_smart_snap(p, rx, ry)
        elif kind_tag == "dropper":
            dropper_pos[:] = [_snap_val(rx), _snap_val(ry)]
        elif kind_tag == "goal":
            goal_pos[:] = [_snap_val(rx), _snap_val(ry)]

        moving_target = None
        grab_backup = None
        play_sound(CLICK_SOUND)
        _sync_sandbox_to_state()
        update_action_buttons()
        redraw_board()
        return

    # In Sandbox mode, allow grabbing the Marble Dropper or Goal Bell
    if state["mode"] == "SANDBOX":
        if math.hypot(event.x - dropper_pos[0], event.y - dropper_pos[1]) <= 28.0:
            push_undo()
            grab_backup = list(dropper_pos)
            moving_target = ("dropper", None)
            play_sound(CLICK_SOUND)
            update_action_buttons()
            redraw_board()
            return
        if math.hypot(event.x - goal_pos[0], event.y - goal_pos[1]) <= 30.0:
            push_undo()
            grab_backup = list(goal_pos)
            moving_target = ("goal", None)
            play_sound(CLICK_SOUND)
            update_action_buttons()
            redraw_board()
            return

    # First click on an unlocked part picks it up to move
    hit = find_movable_part_at(event.x, event.y)
    if hit is not None:
        push_undo()
        parts.remove(hit)
        parts.append(hit)
        selected_id = hit["id"]
        grab_backup = {"x": hit["x"], "y": hit["y"], "angle": hit["angle"]}
        moving_target = ("part", hit["id"])
        play_sound(CLICK_SOUND)
        update_action_buttons()
        redraw_board()
    elif selected_id is not None:
        selected_id = None
        update_action_buttons()
        redraw_board()


def on_root_motion(event):
    if moving_target is None:
        return
    w = max(300, canvas.winfo_width())
    h = max(300, canvas.winfo_height())
    rx = max(36.0, min(w - 36.0, float(event.x_root - canvas.winfo_rootx())))
    ry = max(54.0, min(h - 32.0, float(event.y_root - canvas.winfo_rooty())))

    kind_tag, tid = moving_target
    if kind_tag == "part":
        p = _get_part(tid)
        if p is not None:
            _apply_smart_snap(p, rx, ry)
    elif kind_tag == "dropper":
        dropper_pos[:] = [_snap_val(rx), _snap_val(ry)]
    elif kind_tag == "goal":
        goal_pos[:] = [_snap_val(rx), _snap_val(ry)]
    redraw_board()


def on_canvas_right_click(event):
    global selected_id
    if moving_target is not None:
        cancel_grab()
        if undo_stack:
            undo_stack.pop()
            update_action_buttons()
        return

    # Right-clicking a movable part selects it without moving or rotating it
    hit = find_movable_part_at(event.x, event.y)
    if hit is not None:
        selected_id = hit["id"]
        play_sound(CLICK_SOUND)
        update_action_buttons()
        redraw_board()
    elif selected_id is not None:
        selected_id = None
        update_action_buttons()
        redraw_board()


def on_mouse_wheel(event):
    if selected_id is None:
        return
    delta = getattr(event, "delta", 0)
    num = getattr(event, "num", 0)
    if delta > 0 or num == 4:
        rotate_selected(-15)
    elif delta < 0 or num == 5:
        rotate_selected(15)


def on_key_press(event):
    global last_escape_time
    ks = event.keysym.lower()
    if ks == "space":
        if state["mode"] == "PUZZLE" and sim_won:
            next_puzzle()
        else:
            toggle_run_stop()
    elif ks in ("r", "right", "up"):
        rotate_selected(15)
    elif ks in ("q", "left", "down"):
        rotate_selected(-15)
    elif ks in ("c", "d"):
        copy_selected()
    elif ks == "z":
        undo_last()
    elif ks in ("backspace", "delete"):
        delete_selected()
    elif ks == "escape":
        if moving_target is not None:
            cancel_grab()
            if undo_stack:
                undo_stack.pop()
                update_action_buttons()
            return
        if sim_running:
            reset_simulation(keep_trail=False)
            return
        now = time.time()
        if now - last_escape_time < 1.2:
            quit_app()
        else:
            last_escape_time = now
            speak_text("Press Escape again to quit")


# --- Bindings & Startup ---
palette_canvas.bind("<Configure>", lambda e: draw_palette())
palette_canvas.bind("<Button-1>", on_palette_press)

canvas.bind("<Configure>", lambda e: redraw_board())
canvas.bind("<Button-1>", on_canvas_press)
canvas.bind("<Button-3>", on_canvas_right_click)
canvas.bind("<MouseWheel>", on_mouse_wheel)
canvas.bind("<Button-4>", on_mouse_wheel)
canvas.bind("<Button-5>", on_mouse_wheel)

root.bind_all("<Motion>", on_root_motion)
root.bind_all("<KeyPress>", on_key_press)

if state["mode"] == "PUZZLE":
    root.after(100, lambda: (draw_palette(), load_current_puzzle(speak_prompt=True)))
else:
    root.after(100, lambda: (draw_palette(), restore_sandbox(speak_prompt=True)))

root.mainloop()
