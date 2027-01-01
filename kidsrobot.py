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

# --- Paths & Configuration ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE_DIR, "sounds_robot")
SETTINGS_FILE = os.path.join(BASE_DIR, "robot_settings.json")
ICON_DIR = os.path.join(BASE_DIR, "icons")
ICON_FILE = os.path.join(ICON_DIR, "kidsrobot.png")

os.makedirs(SOUND_DIR, exist_ok=True)
os.makedirs(ICON_DIR, exist_ok=True)

STEP_SOUND = os.path.join(SOUND_DIR, "robot_step.wav")
JUMP_SOUND = os.path.join(SOUND_DIR, "robot_jump.wav")
STAR_SOUND = os.path.join(SOUND_DIR, "robot_star.wav")
WIN_SOUND = os.path.join(SOUND_DIR, "robot_win.wav")
BONK_SOUND = os.path.join(SOUND_DIR, "robot_bonk.wav")
SPLASH_SOUND = os.path.join(SOUND_DIR, "robot_splash.wav")
CLICK_SOUND = os.path.join(SOUND_DIR, "robot_click.wav")

GRID_COLS = 7
GRID_ROWS = 5
MAX_STEPS = 14

COMMANDS = {
    "UP":    {"label": "Up",    "arrow": "▲", "dx": 0,  "dy": -1, "bg": "#1e88e5"},
    "DOWN":  {"label": "Down",  "arrow": "▼", "dx": 0,  "dy": 1,  "bg": "#00897b"},
    "LEFT":  {"label": "Left",  "arrow": "◀", "dx": -1, "dy": 0,  "bg": "#fb8c00"},
    "RIGHT": {"label": "Right", "arrow": "▶", "dx": 1,  "dy": 0,  "bg": "#43a047"},
    "JUMP":  {"label": "Jump",  "arrow": "⤴", "dx": 0,  "dy": 0,  "bg": "#8e24aa"},
}

# Built-in progressive levels (0-indexed coordinates: (col, row))
LEVELS = [
    {
        "name": "Level 1: First Steps",
        "story": "Can you guide Robot across the meadow to reach the red flag?",
        "robot": (1, 2), "dir": "RIGHT", "goal": (4, 2),
        "rocks": [], "puddles": [], "stars": [(2, 2)],
    },
    {
        "name": "Level 2: Turn the Corner",
        "story": "Grab the golden star at the corner, then turn up toward the flag!",
        "robot": (1, 3), "dir": "RIGHT", "goal": (4, 1),
        "rocks": [], "puddles": [], "stars": [(4, 3)],
    },
    {
        "name": "Level 3: Around the Rock",
        "story": "A big boulder is blocking the trail! Steer Robot safely around it.",
        "robot": (1, 2), "dir": "RIGHT", "goal": (5, 2),
        "rocks": [(3, 2)], "puddles": [], "stars": [(3, 1)],
    },
    {
        "name": "Level 4: Puddle Hop!",
        "story": "Oh no, a deep blue puddle! Use Jump to leap right over it!",
        "robot": (1, 2), "dir": "RIGHT", "goal": (5, 2),
        "rocks": [], "puddles": [(3, 2)], "stars": [(2, 2)],
    },
    {
        "name": "Level 5: Two Stars",
        "story": "Collect both shiny stars on your way to the flag!",
        "robot": (1, 1), "dir": "DOWN", "goal": (5, 3),
        "rocks": [(3, 1), (3, 2)], "puddles": [], "stars": [(1, 3), (4, 3)],
    },
    {
        "name": "Level 6: Splash Guard",
        "story": "Two puddles guard the bridge! Line up your jumps carefully.",
        "robot": (0, 2), "dir": "RIGHT", "goal": (6, 2),
        "rocks": [(2, 1), (2, 3)], "puddles": [(2, 2), (4, 2)], "stars": [(3, 2)],
    },
    {
        "name": "Level 7: Zig-Zag Path",
        "story": "Weave through the rocky canyon to reach the high flag!",
        "robot": (1, 4), "dir": "UP", "goal": (5, 0),
        "rocks": [(1, 1), (3, 3), (5, 3)], "puddles": [], "stars": [(3, 2), (5, 1)],
    },
    {
        "name": "Level 8: Leap Frog",
        "story": "Head down the path, hop the puddle, and pick up both stars!",
        "robot": (1, 0), "dir": "DOWN", "goal": (1, 4),
        "rocks": [(2, 2)], "puddles": [(1, 2)], "stars": [(1, 1), (1, 3)],
    },
    {
        "name": "Level 9: Crater Canyon",
        "story": "Cross the canyon walls and jump the center puddle to win!",
        "robot": (0, 4), "dir": "RIGHT", "goal": (6, 0),
        "rocks": [(2, 4), (2, 3), (4, 1), (4, 0)],
        "puddles": [(3, 2)],
        "stars": [(2, 2), (4, 2)],
    },
    {
        "name": "Level 10: Master Explorer",
        "story": "Final mission! Collect all three stars and reach the flag!",
        "robot": (0, 0), "dir": "RIGHT", "goal": (6, 4),
        "rocks": [(2, 0), (2, 1), (4, 3), (4, 4)],
        "puddles": [(3, 2), (5, 4)],
        "stars": [(2, 2), (4, 2), (6, 2)],
    },
]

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

def generate_robot_sounds():
    rate = 44100
    if not os.path.exists(CLICK_SOUND):
        n = int(rate * 0.045)
        samples = [math.sin(2 * math.pi * 620 * (i / rate)) * 0.3 * math.exp(-(i / rate) * 65) for i in range(n)]
        _write_wav(CLICK_SOUND, samples, rate)

    if not os.path.exists(STEP_SOUND):
        n = int(rate * 0.11)
        samples = [
            math.sin(2 * math.pi * (280 + 140 * (i / n)) * (i / rate)) * 0.4 * math.exp(-(i / rate) * 22)
            for i in range(n)
        ]
        _write_wav(STEP_SOUND, samples, rate)

    if not os.path.exists(JUMP_SOUND):
        n = int(rate * 0.22)
        samples = [
            math.sin(2 * math.pi * (320 + 520 * (i / n)) * (i / rate)) * 0.45 * math.exp(-(i / rate) * 11)
            for i in range(n)
        ]
        _write_wav(JUMP_SOUND, samples, rate)

    if not os.path.exists(STAR_SOUND):
        n = int(rate * 0.24)
        samples = [0.0] * n
        for st, freq in ((0.0, 880.0), (0.08, 1318.5)):
            s_idx = int(rate * st)
            for i in range(s_idx, min(n, s_idx + int(rate * 0.15))):
                dt = (i - s_idx) / rate
                samples[i] += math.sin(2 * math.pi * freq * dt) * 0.35 * math.exp(-dt * 12)
        _write_wav(STAR_SOUND, samples, rate)

    if not os.path.exists(WIN_SOUND):
        n = int(rate * 0.55)
        samples = [0.0] * n
        for st, freq in ((0.0, 523.25), (0.11, 659.25), (0.22, 783.99), (0.33, 1046.5)):
            s_idx = int(rate * st)
            for i in range(s_idx, min(n, s_idx + int(rate * 0.22))):
                dt = (i - s_idx) / rate
                samples[i] += math.sin(2 * math.pi * freq * dt) * 0.35 * math.exp(-dt * 8)
        _write_wav(WIN_SOUND, samples, rate)

    if not os.path.exists(BONK_SOUND):
        n = int(rate * 0.26)
        samples = [
            math.sin(2 * math.pi * (175 - 60 * (i / n)) * (i / rate)) * 0.5 * math.exp(-(i / rate) * 10)
            for i in range(n)
        ]
        _write_wav(BONK_SOUND, samples, rate)

    if not os.path.exists(SPLASH_SOUND):
        rng = random.Random(404)
        n = int(rate * 0.30)
        samples = []
        for i in range(n):
            t = i / rate
            bubble = math.sin(2 * math.pi * (340 + 260 * math.sin(2 * math.pi * 18 * t)) * t) * 0.35
            spray = rng.uniform(-1.0, 1.0) * 0.45 * math.sin(min(1.0, t / 0.04) * (math.pi / 2))
            samples.append((bubble + spray) * math.exp(-t * 8.5))
        _write_wav(SPLASH_SOUND, samples, rate)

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

# --- Cross-Platform Offline Speech & "Uh-oh" Cue ---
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

def speak_text(phrase, speed="150", pitch="60"):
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
    "level_idx": 0,
    "voice_on": True,
    "stars_earned": 0,
    "hint_path": True,
    "saved_mazes": [],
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

# --- Game & Sandbox State ---
build_mode = False
build_brush = "ROCK"      # Active tile stamp in Build Mode: ROCK, PUDDLE, STAR, GOAL, ROBOT
single_step_mode = False  # True when stepping 1 command at a time via "1 Step"
program_queue = []        # List of command keys: ["RIGHT", "JUMP", ...]
insert_idx = None
running = False
exec_step_idx = -1
failed_step_idx = -1
run_timer_id = None
confetti_items = []

# Current active level layout (copied from LEVELS[idx] or edited in Build Mode)
board_data = {
    "robot": (1, 2),
    "dir": "RIGHT",
    "goal": (4, 2),
    "rocks": set(),
    "puddles": set(),
    "stars": set(),
}

# Live runtime robot position & animation offsets during execution
live_robot = {
    "x": 1, "y": 2, "dir": "RIGHT", "hop": 0,
    "ox": 0.0, "oy": 0.0, "dizzy": False, "stuck": False,
}
crash_fx = None    # {"kind": "bump"|"splash", "x": float, "y": float, "progress": float}
star_burst = None  # {"x": float, "y": float, "step": int}
collected_stars = set()
path_trail = []    # List of (x1, y1, x2, y2, is_jump) segments traced during a run

def update_level_header():
    lvl_name = LEVELS[state["level_idx"]]["name"]
    total_s = len(board_data["stars"])
    got_s = len(collected_stars)
    if total_s > 0:
        tray = " ".join("★" if i < got_s else "☆" for i in range(total_s))
        level_lbl.config(text=f"{lvl_name}   [{tray}]   Total ★ {state['stars_earned']}")
    else:
        level_lbl.config(text=f"{lvl_name}   Total ★ {state['stars_earned']}")


def load_level(idx, speak_intro=True):
    global running, exec_step_idx, failed_step_idx, run_timer_id, insert_idx
    if run_timer_id is not None:
        try:
            root.after_cancel(run_timer_id)
        except Exception:
            pass
        run_timer_id = None

    running = False
    exec_step_idx = -1
    failed_step_idx = -1
    insert_idx = None
    confetti_items.clear()

    idx = idx % len(LEVELS)
    state["level_idx"] = idx
    save_settings()

    lvl = LEVELS[idx]
    board_data["robot"] = tuple(lvl["robot"])
    board_data["dir"] = lvl["dir"]
    board_data["goal"] = tuple(lvl["goal"])
    board_data["rocks"] = set(tuple(p) for p in lvl["rocks"])
    board_data["puddles"] = set(tuple(p) for p in lvl["puddles"])
    board_data["stars"] = set(tuple(p) for p in lvl["stars"])

    program_queue.clear()
    reset_robot_to_start(clear_fail=True)
    update_level_header()

    story_text = lvl.get("story", "Pick arrows below (or press Arrow keys & Space), then press GO!")
    if not build_mode:
        hint_lbl.config(text=story_text)
    if speak_intro:
        speak_text(story_text)

def reset_robot_to_start(clear_fail=True):
    global running, exec_step_idx, failed_step_idx, star_burst, crash_fx
    running = False
    star_burst = None
    exec_step_idx = -1
    if clear_fail:
        failed_step_idx = -1
    rx, ry = board_data["robot"]
    live_robot["x"] = rx
    live_robot["y"] = ry
    live_robot["dir"] = board_data["dir"]
    live_robot["hop"] = 0
    live_robot["ox"] = 0.0
    live_robot["oy"] = 0.0
    live_robot["dizzy"] = False
    live_robot["stuck"] = False
    crash_fx = None
    collected_stars.clear()
    path_trail.clear()
    update_level_header()
    refresh_queue_ui()
    draw_board()

# --- Program Queue Controls (with Insert-Before-Slot Editing) ---
def set_insert_slot(idx):
    """Right-clicking a filled slot (or tapping an empty slot) targets that spot for insertion."""
    global insert_idx
    if running or build_mode:
        return
    if idx >= len(program_queue):
        insert_idx = None
    elif insert_idx == idx:
        insert_idx = None
    else:
        insert_idx = idx
    play_sound(CLICK_SOUND)
    if insert_idx is not None:
        speak_text(f"Insert before step {insert_idx + 1}", speed="175")
    refresh_queue_ui()

def add_command(cmd_key):
    global failed_step_idx, insert_idx
    if running or build_mode:
        return
    if len(program_queue) >= MAX_STEPS:
        play_sound(BONK_SOUND)
        speak_text("Queue is full! Press Go!")
        return
    failed_step_idx = -1
    if insert_idx is not None and 0 <= insert_idx <= len(program_queue):
        program_queue.insert(insert_idx, cmd_key)
        insert_idx += 1
        if insert_idx >= len(program_queue):
            insert_idx = None
    else:
        program_queue.append(cmd_key)
        insert_idx = None
    play_sound(CLICK_SOUND)
    speak_text(COMMANDS[cmd_key]["label"], speed="175")
    reset_robot_to_start(clear_fail=True)

def remove_last_command():
    global failed_step_idx, insert_idx
    if running:
        return
    if program_queue:
        if insert_idx is not None and 0 < insert_idx <= len(program_queue):
            program_queue.pop(insert_idx - 1)
            insert_idx = max(0, insert_idx - 1) if program_queue else None
        else:
            program_queue.pop()
            insert_idx = None
        failed_step_idx = -1
        play_sound(CLICK_SOUND)
        reset_robot_to_start(clear_fail=True)

def remove_command_at(idx):
    global failed_step_idx, insert_idx
    if running:
        return
    if 0 <= idx < len(program_queue):
        program_queue.pop(idx)
        failed_step_idx = -1
        if insert_idx is not None:
            if idx < insert_idx:
                insert_idx = max(0, insert_idx - 1)
            elif insert_idx >= len(program_queue):
                insert_idx = None
        play_sound(CLICK_SOUND)
        reset_robot_to_start(clear_fail=True)
    else:
        # Clicking an empty slot clears any active insert cursor
        if insert_idx is not None:
            insert_idx = None
            play_sound(CLICK_SOUND)
            refresh_queue_ui()

def clear_program():
    global run_timer_id, insert_idx
    if run_timer_id is not None:
        try:
            root.after_cancel(run_timer_id)
        except Exception:
            pass
        run_timer_id = None
    program_queue.clear()
    insert_idx = None
    play_sound(CLICK_SOUND)
    reset_robot_to_start(clear_fail=True)

# --- Step-by-Step Robot Execution ---
def compute_ghost_path():
    """Simulates queued commands from START to help count squares without spoiling obstacle collisions."""
    if not state.get("hint_path", True) or not program_queue:
        return []
    gx, gy = board_data["robot"]
    gdir = board_data["dir"]
    segs = []
    for cmd_key in program_queue:
        if cmd_key == "JUMP":
            dx = COMMANDS[gdir]["dx"]
            dy = COMMANDS[gdir]["dy"]
            nx, ny = gx + dx * 2, gy + dy * 2
            if not (0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS):
                break
            segs.append((gx, gy, nx, ny, True))
            gx, gy = nx, ny
        else:
            gdir = cmd_key
            dx = COMMANDS[cmd_key]["dx"]
            dy = COMMANDS[cmd_key]["dy"]
            nx, ny = gx + dx, gy + dy
            if not (0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS):
                break
            segs.append((gx, gy, nx, ny, False))
            gx, gy = nx, ny
    return segs

def run_program():
    global running, exec_step_idx, failed_step_idx, single_step_mode, insert_idx
    insert_idx = None
    if running:
        if run_timer_id is not None:
            root.after_cancel(run_timer_id)
        reset_robot_to_start(clear_fail=True)
        return

    if build_mode:
        toggle_build_mode()

    if not program_queue:
        play_sound(BONK_SOUND)
        speak_text("Pick arrows first!")
        return

    single_step_mode = False
    reset_robot_to_start(clear_fail=True)
    running = True
    exec_step_idx = 0
    refresh_queue_ui()
    execute_next_step()

def step_once():
    """Advances the robot by a single queued card so parent & child can trace step by step."""
    global running, exec_step_idx, failed_step_idx, single_step_mode, insert_idx
    insert_idx = None
    if running:
        return
    if build_mode:
        toggle_build_mode()
    if not program_queue:
        play_sound(BONK_SOUND)
        speak_text("Pick arrows first!")
        return

    # If starting fresh or recovering from a crash/completion, reset to step 0
    if failed_step_idx != -1 or exec_step_idx < 0 or exec_step_idx >= len(program_queue):
        reset_robot_to_start(clear_fail=True)
        exec_step_idx = 0

    single_step_mode = True
    running = True
    refresh_queue_ui()
    execute_next_step()

def _handle_step_crash(step_i, target_x, target_y, kind, reason_speech):
    global running, failed_step_idx, crash_fx, run_timer_id
    running = False
    failed_step_idx = step_i
    refresh_queue_ui()

    start_x, start_y = float(live_robot["x"]), float(live_robot["y"])
    dx = target_x - start_x
    dy = target_y - start_y

    if kind == "splash":
        # Hop into the puddle, splash, sink slightly, and stay stuck on the puddle tile
        path_trail.append((int(round(start_x)), int(round(start_y)), target_x, target_y, abs(dx) + abs(dy) > 1))
        splash_frames = [
            (0.35, 0.28, 0.0,   False, False),
            (0.75, 0.42, 0.0,   False, False),
            (1.00, 0.00, 0.0,   True,  True),   # Peak splash impact
            (1.00, -0.10, -0.07, True, True),
            (1.00, -0.14, 0.07,  True, True),
            (1.00, -0.12, -0.04, True, False),
            (1.00, -0.12, 0.0,   True, False),
        ]

        def step_splash(f_idx=0):
            global crash_fx, run_timer_id
            if f_idx >= len(splash_frames):
                live_robot["x"] = target_x
                live_robot["y"] = target_y
                live_robot["ox"] = 0.0
                live_robot["oy"] = 0.0
                live_robot["hop"] = 0
                live_robot["dizzy"] = True
                live_robot["stuck"] = True
                crash_fx = None
                draw_board()
                run_timer_id = root.after(650, lambda: speak_text(reason_speech))
                return

            t_frac, arc, shake, is_dizzy, show_fx = splash_frames[f_idx]
            perp_x = -dy * shake
            perp_y = dx * shake
            live_robot["ox"] = dx * t_frac + perp_x
            live_robot["oy"] = dy * t_frac - arc + perp_y
            live_robot["dizzy"] = is_dizzy

            if show_fx:
                crash_fx = {
                    "kind": "splash",
                    "x": float(target_x),
                    "y": float(target_y),
                    "progress": (f_idx - 1) / 3.0,
                }
            else:
                crash_fx = None

            if f_idx == 2:
                play_sound(SPLASH_SOUND)

            draw_board()
            run_timer_id = root.after(65, lambda: step_splash(f_idx + 1))

        step_splash(0)
        return

    # Bump into a solid rock or wall: lunge halfway, bonk, wobble, and spring back
    reach = 0.48
    impact_x = start_x + dx * reach
    impact_y = start_y + dy * reach

    frames = [
        (0.25, 0.0, 0.0,   False, False),
        (0.55, 0.0, 0.0,   False, False),
        (1.00, 0.0, 0.0,   True,  True),
        (0.92, 0.0, -0.10, True,  True),
        (0.85, 0.0, 0.10,  True,  True),
        (0.60, 0.0, -0.06, True,  False),
        (0.28, 0.0, 0.0,   True,  False),
        (0.00, 0.0, 0.0,   True,  False),
    ]

    def step_bump(f_idx=0):
        global crash_fx, run_timer_id
        if f_idx >= len(frames):
            live_robot["ox"] = 0.0
            live_robot["oy"] = 0.0
            live_robot["hop"] = 0
            crash_fx = None
            draw_board()
            run_timer_id = root.after(650, lambda: speak_text(reason_speech))
            return

        t_frac, arc, shake, is_dizzy, show_fx = frames[f_idx]
        perp_x = -dy * shake
        perp_y = dx * shake
        live_robot["ox"] = dx * reach * t_frac + perp_x
        live_robot["oy"] = dy * reach * t_frac - arc + perp_y
        live_robot["dizzy"] = is_dizzy

        if show_fx:
            crash_fx = {
                "kind": "bump",
                "x": impact_x,
                "y": impact_y,
                "progress": (f_idx - 1) / 3.0,
            }
        else:
            crash_fx = None

        if f_idx == 2:
            play_sound(BONK_SOUND)

        draw_board()
        run_timer_id = root.after(60, lambda: step_bump(f_idx + 1))

    step_bump(0)


def _advance_after_celebration(target_level_idx):
    """Waits until both confetti/star animation and TTS speech finish before loading the next level."""
    global run_timer_id
    speech_active = (
        state.get("voice_on", True)
        and tts_process is not None
        and tts_process.poll() is None
    )
    if confetti_items or speech_active:
        run_timer_id = root.after(150, lambda: _advance_after_celebration(target_level_idx))
        return
    run_timer_id = root.after(350, lambda: load_level(target_level_idx, speak_intro=True))


def execute_next_step():
    global running, exec_step_idx, run_timer_id
    if not running:
        return

    if exec_step_idx >= len(program_queue):
        running = False
        exec_step_idx = -1
        refresh_queue_ui()
        if (live_robot["x"], live_robot["y"]) != board_data["goal"]:
            play_sound(BONK_SOUND)
            speak_text("Almost! Add more steps to reach the flag!")
        return

    refresh_queue_ui()
    cmd_key = program_queue[exec_step_idx]
    rx, ry = live_robot["x"], live_robot["y"]

    if cmd_key == "JUMP":
        facing = live_robot["dir"]
        dx = COMMANDS[facing]["dx"]
        dy = COMMANDS[facing]["dy"]
        mid_x, mid_y = rx + dx, ry + dy
        land_x, land_y = rx + dx * 2, ry + dy * 2

        if not (0 <= land_x < GRID_COLS and 0 <= land_y < GRID_ROWS):
            _handle_step_crash(exec_step_idx, mid_x, mid_y, "bump", "Oops! Too close to the edge to jump!")
            return
        if (mid_x, mid_y) in board_data["rocks"]:
            _handle_step_crash(exec_step_idx, mid_x, mid_y, "bump", "Bonk! Can't jump over a tall rock!")
            return
        if (land_x, land_y) in board_data["rocks"]:
            _handle_step_crash(exec_step_idx, land_x, land_y, "bump", "Bonk! A rock is on the landing spot!")
            return
        if (land_x, land_y) in board_data["puddles"]:
            _handle_step_crash(exec_step_idx, land_x, land_y, "splash", "Splash! Landed in a puddle!")
            return

        live_robot["x"] = land_x
        live_robot["y"] = land_y
        live_robot["hop"] = 1
        path_trail.append((rx, ry, land_x, land_y, True))
        play_sound(JUMP_SOUND)
    else:
        dx = COMMANDS[cmd_key]["dx"]
        dy = COMMANDS[cmd_key]["dy"]
        live_robot["dir"] = cmd_key
        nx, ny = rx + dx, ry + dy

        if not (0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS):
            _handle_step_crash(exec_step_idx, nx, ny, "bump", "Oops! Robot hit the wall!")
            return
        if (nx, ny) in board_data["rocks"]:
            _handle_step_crash(exec_step_idx, nx, ny, "bump", "Bonk! A rock is in the way!")
            return
        if (nx, ny) in board_data["puddles"]:
            _handle_step_crash(exec_step_idx, nx, ny, "splash", "Splash! Use Jump to hop over puddles!")
            return

        live_robot["x"] = nx
        live_robot["y"] = ny
        live_robot["hop"] = 0
        path_trail.append((rx, ry, nx, ny, False))
        play_sound(STEP_SOUND)

    pos = (live_robot["x"], live_robot["y"])
    if pos in board_data["stars"] and pos not in collected_stars:
        collected_stars.add(pos)
        state["stars_earned"] += 1
        save_settings()
        update_level_header()
        play_sound(STAR_SOUND)
        trigger_star_burst(pos[0], pos[1])

    draw_board()

    if pos == board_data["goal"]:
        running = False
        exec_step_idx = -1
        refresh_queue_ui()
        play_sound(WIN_SOUND)
        total_s = len(board_data["stars"])
        all_stars = (total_s > 0 and len(collected_stars) >= total_s)
        spawn_confetti(star_bonus=all_stars)
        if all_stars:
            speak_text("Super star run! You got every star and reached the flag!")
        else:
            speak_text("Yay! Robot made it!")
        if not build_mode:
            run_timer_id = root.after(300, lambda: _advance_after_celebration(state["level_idx"] + 1))
        return

    exec_step_idx += 1
    if single_step_mode:
        running = False
        if exec_step_idx >= len(program_queue):
            exec_step_idx = -1
            refresh_queue_ui()
            if (live_robot["x"], live_robot["y"]) != board_data["goal"]:
                speak_text("End of steps! Add more or press Reset.")
        else:
            refresh_queue_ui()
    else:
        run_timer_id = root.after(520, execute_next_step)


# --- Sandbox Build Mode (Click Tiles to Customize Maze) ---

def select_build_brush(brush_key):
    global build_brush
    build_brush = brush_key
    play_sound(CLICK_SOUND)
    for key, btn in build_brush_btns.items():
        btn.config(
            relief=tk.SUNKEN if key == build_brush else tk.FLAT,
            bd=3 if key == build_brush else 0,
        )

def save_custom_maze():
    mazes = state.setdefault("saved_mazes", [])
    entry = {
        "name": f"My Maze {len(mazes) + 1}",
        "robot": list(board_data["robot"]),
        "dir": board_data["dir"],
        "goal": list(board_data["goal"]),
        "rocks": [list(p) for p in sorted(board_data["rocks"])],
        "puddles": [list(p) for p in sorted(board_data["puddles"])],
        "stars": [list(p) for p in sorted(board_data["stars"])],
    }
    mazes.append(entry)
    if len(mazes) > 8:
        mazes.pop(0)
    save_settings()
    play_sound(STAR_SOUND)
    level_lbl.config(text=f"Saved: {entry['name']}   ★ {state['stars_earned']}")
    speak_text(f"Saved {entry['name']}!")

def load_custom_maze():
    mazes = state.get("saved_mazes", [])
    if not mazes:
        play_sound(BONK_SOUND)
        speak_text("No saved mazes yet! Use Build Maze first.")
        return
    idx = getattr(load_custom_maze, "idx", 0) % len(mazes)
    load_custom_maze.idx = idx + 1
    m = mazes[idx]
    board_data["robot"] = tuple(m["robot"])
    board_data["dir"] = m["dir"]
    board_data["goal"] = tuple(m["goal"])
    board_data["rocks"] = set(tuple(p) for p in m["rocks"])
    board_data["puddles"] = set(tuple(p) for p in m["puddles"])
    board_data["stars"] = set(tuple(p) for p in m["stars"])
    program_queue.clear()
    reset_robot_to_start(clear_fail=True)
    level_lbl.config(text=f"{m['name']}   ★ {state['stars_earned']}")
    play_sound(CLICK_SOUND)
    speak_text(m["name"])

def toggle_build_mode():
    global build_mode
    if running:
        return
    build_mode = not build_mode
    if build_mode:
        build_btn.config(text="Done Building", bg="#e65100")
        hint_lbl.pack_forget()
        build_bar.pack(fill=tk.X, after=top_bar)
        select_build_brush(build_brush)
        speak_text("Build mode! Pick a piece and tap squares.")
    else:
        build_btn.config(text="Build Maze", bg="#546e7a")
        build_bar.pack_forget()
        story_text = LEVELS[state["level_idx"]].get(
            "story", "Pick arrows below (or press Arrow keys & Space), then press GO!"
        )
        hint_lbl.config(text=story_text)
        hint_lbl.pack(fill=tk.X, after=top_bar)
        speak_text("Play mode!")
    reset_robot_to_start(clear_fail=True)

def on_board_click(event):
    if not build_mode or running:
        return
    w = max(200, board.winfo_width())
    h = max(160, board.winfo_height())
    pad = 16
    cell_w = (w - pad * 2) / GRID_COLS
    cell_h = (h - pad * 2) / GRID_ROWS
    col = int((event.x - pad) // cell_w)
    row = int((event.y - pad) // cell_h)
    if not (0 <= col < GRID_COLS and 0 <= row < GRID_ROWS):
        return

    pt = (col, row)
    if build_brush == "ROBOT":
        if pt == board_data["robot"]:
            dirs = ["RIGHT", "DOWN", "LEFT", "UP"]
            board_data["dir"] = dirs[(dirs.index(board_data["dir"]) + 1) % 4]
        else:
            board_data["rocks"].discard(pt)
            board_data["puddles"].discard(pt)
            board_data["stars"].discard(pt)
            if pt == board_data["goal"]:
                board_data["goal"] = (GRID_COLS - 1, GRID_ROWS - 1) if pt != (GRID_COLS - 1, GRID_ROWS - 1) else (0, 0)
            board_data["robot"] = pt
    elif build_brush == "GOAL":
        if pt != board_data["robot"]:
            board_data["rocks"].discard(pt)
            board_data["puddles"].discard(pt)
            board_data["stars"].discard(pt)
            board_data["goal"] = pt
    elif build_brush == "ROCK":
        if pt not in (board_data["robot"], board_data["goal"]):
            board_data["puddles"].discard(pt)
            board_data["stars"].discard(pt)
            if pt in board_data["rocks"]:
                board_data["rocks"].remove(pt)
            else:
                board_data["rocks"].add(pt)
    elif build_brush == "PUDDLE":
        if pt not in (board_data["robot"], board_data["goal"]):
            board_data["rocks"].discard(pt)
            board_data["stars"].discard(pt)
            if pt in board_data["puddles"]:
                board_data["puddles"].remove(pt)
            else:
                board_data["puddles"].add(pt)
    elif build_brush == "STAR":
        if pt not in (board_data["robot"], board_data["goal"]):
            board_data["rocks"].discard(pt)
            board_data["puddles"].discard(pt)
            if pt in board_data["stars"]:
                board_data["stars"].remove(pt)
            else:
                board_data["stars"].add(pt)

    play_sound(CLICK_SOUND)
    reset_robot_to_start(clear_fail=True)

# --- Board & Robot Vector Renderer ---
def trigger_star_burst(gx, gy):
    global star_burst
    star_burst = {"x": float(gx), "y": float(gy), "step": 0}

    def anim_star(s=0):
        global star_burst
        if star_burst is None or s > 5:
            star_burst = None
            draw_board()
            return
        star_burst["step"] = s
        draw_board()
        root.after(45, lambda: anim_star(s + 1))

    anim_star(0)

def spawn_confetti(star_bonus=False):
    confetti_items.clear()
    w = max(400, board.winfo_width())
    colors = ["#e53935", "#fdd835", "#43a047", "#1e88e5", "#8e24aa", "#fb8c00"]
    count = 46 if star_bonus else 28
    for i in range(count):
        is_star = bool(star_bonus and i % 2 == 0)
        confetti_items.append({
            "x": random.uniform(40, w - 40),
            "y": random.uniform(-80, 30),
            "vy": random.uniform(3.2, 6.2) if is_star else random.uniform(4.5, 9.0),
            "spin": random.uniform(0, math.pi * 2),
            "vspin": random.choice([-0.14, -0.10, 0.10, 0.14]),
            "color": "#fdd835" if is_star else random.choice(colors),
            "is_star": is_star,
        })
    animate_confetti()

def animate_confetti():
    if not confetti_items:
        return
    h = board.winfo_height()
    for c in confetti_items:
        c["y"] += c["vy"]
        c["spin"] = c.get("spin", 0.0) + c.get("vspin", 0.0)
    confetti_items[:] = [c for c in confetti_items if c["y"] < h]
    draw_board()
    if confetti_items:
        root.after(45, animate_confetti)

def draw_robot_sprite(cx, cy, r, facing, hopping=False, dizzy=False, stuck=False):
    oy = -10 if hopping else (6 if stuck else 0)
    cy += oy

    # Shadow
    board.create_oval(cx - r * 0.65, cy + r * 0.62 - oy, cx + r * 0.65, cy + r * 0.85 - oy, fill="#c5b89a", outline="")

    # Antenna
    board.create_line(cx, cy - r * 0.68, cx, cy - r * 0.98, fill="#455a64", width=3)
    ant_col = "#ff5252" if dizzy else "#ffca28"
    board.create_oval(cx - 5, cy - r * 1.08, cx + 5, cy - r * 0.88, fill=ant_col, outline="#2b2b2b", width=2)

    # Body / Head
    body_col = "#81d4fa" if dizzy else "#4fc3f7"
    board.create_rectangle(
        cx - r * 0.68, cy - r * 0.68, cx + r * 0.68, cy + r * 0.62,
        fill=body_col, outline="#2b2b2b", width=3
    )

    # Eyes (X eyes when bumped/splashed, directional pupils otherwise)
    shift_x = {"LEFT": -5, "RIGHT": 5}.get(facing, 0)
    shift_y = {"UP": -4, "DOWN": 4}.get(facing, 0)
    for ex in (-r * 0.28, r * 0.28):
        if dizzy:
            ex_c, ey_c = cx + ex, cy - 4
            board.create_line(ex_c - 6, ey_c - 6, ex_c + 6, ey_c + 6, fill="#b71c1c", width=3)
            board.create_line(ex_c - 6, ey_c + 6, ex_c + 6, ey_c - 6, fill="#b71c1c", width=3)
        else:
            board.create_oval(
                cx + ex - 8 + shift_x, cy - 12 + shift_y,
                cx + ex + 8 + shift_x, cy + 4 + shift_y,
                fill="white", outline="#2b2b2b", width=2
            )
            board.create_oval(
                cx + ex - 3 + shift_x * 1.3, cy - 7 + shift_y * 1.3,
                cx + ex + 3 + shift_x * 1.3, cy - 1 + shift_y * 1.3,
                fill="#212121", outline=""
            )

    # Direction badge at bottom of robot
    arrow_ch = COMMANDS[facing]["arrow"]
    board.create_rectangle(cx - 16, cy + r * 0.16, cx + 16, cy + r * 0.52, fill="#fff9c4", outline="#2b2b2b", width=1)
    board.create_text(cx, cy + r * 0.34, text=arrow_ch, font=(ui_font, 11, "bold"), fill="#212121")
    if stuck:
        board.create_arc(
            cx - r * 0.85, cy + r * 0.15,
            cx + r * 0.85, cy + r * 0.65,
            start=180, extent=180, style=tk.ARC,
            outline="#0288d1", width=3,
        )

def draw_board(event=None):
    board.delete("all")
    w = board.winfo_width()
    h = board.winfo_height()
    if w < 100 or h < 100:
        return

    pad = 16
    cell_w = (w - pad * 2) / GRID_COLS
    cell_h = (h - pad * 2) / GRID_ROWS
    rad = min(cell_w, cell_h) * 0.38

    for r in range(GRID_ROWS):
        for c in range(GRID_COLS):
            x0 = pad + c * cell_w
            y0 = pad + r * cell_h
            x1 = x0 + cell_w
            y1 = y0 + cell_h
            cx = (x0 + x1) / 2.0
            cy = (y0 + y1) / 2.0

            tile_bg = "#fdf6e3" if (r + c) % 2 == 0 else "#f4ebd3"
            board.create_rectangle(x0, y0, x1, y1, fill=tile_bg, outline="#d7cbb0", width=2)

            pt = (c, r)
            # Starting Launchpad ("START")
            if pt == board_data["robot"]:
                board.create_oval(
                    cx - rad * 0.82, cy - rad * 0.82,
                    cx + rad * 0.82, cy + rad * 0.82,
                    fill="#e8f5e9", outline="#43a047", width=2, dash=(4, 3)
                )
                board.create_text(
                    cx, cy + rad * 0.52,
                    text="START",
                    font=(ui_font, 8, "bold"),
                    fill="#2e7d32",
                )
            # Tall Craggy Boulder (cannot be walked through or jumped over)
            if pt in board_data["rocks"]:
                # Ground shadow
                board.create_oval(
                    cx - rad * 1.12, cy + rad * 0.45,
                    cx + rad * 1.12, cy + rad * 0.96,
                    fill="#bcaaa4", outline=""
                )
                # Jagged faceted boulder silhouette (tall peak signals no jumping)
                boulder_pts = [
                    cx - rad * 1.05, cy + rad * 0.62,
                    cx - rad * 1.12, cy + rad * 0.05,
                    cx - rad * 0.72, cy - rad * 0.78,
                    cx - rad * 0.12, cy - rad * 1.06,
                    cx + rad * 0.58, cy - rad * 0.85,
                    cx + rad * 1.10, cy - rad * 0.12,
                    cx + rad * 1.02, cy + rad * 0.64,
                    cx + rad * 0.25, cy + rad * 0.80,
                ]
                board.create_polygon(
                    boulder_pts,
                    fill="#607d8b", outline="#263238", width=3, joinstyle=tk.ROUND
                )
                # Upper sunlit rock facet
                top_facet = [
                    cx - rad * 0.68, cy - rad * 0.68,
                    cx - rad * 0.12, cy - rad * 0.98,
                    cx + rad * 0.48, cy - rad * 0.76,
                    cx + rad * 0.18, cy - rad * 0.18,
                    cx - rad * 0.45, cy - rad * 0.22,
                ]
                board.create_polygon(top_facet, fill="#90a4ae", outline="")
                # Lower dark shadow facet & rock crack lines
                bot_facet = [
                    cx + rad * 0.18, cy - rad * 0.18,
                    cx + rad * 1.00, cy - rad * 0.08,
                    cx + rad * 0.94, cy + rad * 0.58,
                    cx + rad * 0.22, cy + rad * 0.72,
                    cx - rad * 0.10, cy + rad * 0.25,
                ]
                board.create_polygon(bot_facet, fill="#455a64", outline="")
                board.create_line(
                    cx - rad * 0.45, cy - rad * 0.22,
                    cx - rad * 0.10, cy + rad * 0.25,
                    cx - rad * 0.35, cy + rad * 0.62,
                    fill="#263238", width=2
                )
                board.create_line(
                    cx - rad * 0.10, cy + rad * 0.25,
                    cx + rad * 0.45, cy + rad * 0.15,
                    fill="#263238", width=2
                )

            # Wide, Deep Water Puddle (spans the lane so it must be jumped over!)
            elif pt in board_data["puddles"]:
                # Muddy bank rim spanning nearly the full tile width
                board.create_oval(
                    cx - rad * 1.24, cy - rad * 0.92,
                    cx + rad * 1.24, cy + rad * 0.92,
                    fill="#8d6e63", outline="#5d4037", width=2
                )
                # Outer bright water basin
                board.create_oval(
                    cx - rad * 1.14, cy - rad * 0.80,
                    cx + rad * 1.14, cy + rad * 0.80,
                    fill="#039be5", outline="#01579b", width=3
                )
                # Deep dark-blue center pool (signals deep water)
                board.create_oval(
                    cx - rad * 0.78, cy - rad * 0.50,
                    cx + rad * 0.78, cy + rad * 0.50,
                    fill="#0277bd", outline=""
                )
                # Concentric wave ripples & surface glint
                board.create_arc(
                    cx - rad * 0.62, cy - rad * 0.35,
                    cx + rad * 0.62, cy + rad * 0.35,
                    start=20, extent=140, style=tk.ARC, outline="#b3e5fc", width=2
                )
                board.create_arc(
                    cx - rad * 0.48, cy - rad * 0.22,
                    cx + rad * 0.48, cy + rad * 0.22,
                    start=205, extent=130, style=tk.ARC, outline="#e1f5fe", width=2
                )

            # Collectible Star
            if pt in board_data["stars"] and pt not in collected_stars:
                pts = []
                for k in range(10):
                    ang = -math.pi / 2 + k * math.pi / 5
                    sr = rad * 0.72 if k % 2 == 0 else rad * 0.32
                    pts.extend([cx + math.cos(ang) * sr, cy + math.sin(ang) * sr])
                board.create_polygon(pts, fill="#fdd835", outline="#f57f17", width=2)

            # Goal Flag
            if pt == board_data["goal"]:
                board.create_oval(cx - rad * 0.75, cy + rad * 0.35, cx + rad * 0.75, cy + rad * 0.8, fill="#a5d6a7", outline="#2e7d32", width=2)
                board.create_line(cx - 8, cy + rad * 0.55, cx - 8, cy - rad * 0.85, fill="#4e342e", width=4)
                board.create_polygon(
                    cx - 6, cy - rad * 0.85,
                    cx + rad * 0.85, cy - rad * 0.45,
                    cx - 6, cy - rad * 0.05,
                    fill="#e53935", outline="#b71c1c", width=2
                )

    # Draw faint ghost preview path while planning (when Hint Path is ON and not running)
    if not running and not path_trail and state.get("hint_path", True):
        for gx1, gy1, gx2, gy2, g_jump in compute_ghost_path():
            gsx = pad + (gx1 + 0.5) * cell_w
            gsy = pad + (gy1 + 0.5) * cell_h
            gex = pad + (gx2 + 0.5) * cell_w
            gey = pad + (gy2 + 0.5) * cell_h
            if g_jump:
                gmx = (gsx + gex) / 2.0
                gmy = (gsy + gey) / 2.0 - rad * 1.05
                board.create_line(
                    gsx, gsy, gmx, gmy, gex, gey,
                    smooth=True, fill="#b0bec5", width=3, dash=(3, 6), capstyle=tk.ROUND,
                )
            else:
                board.create_line(
                    gsx, gsy, gex, gey,
                    fill="#b0bec5", width=3, dash=(3, 6), capstyle=tk.ROUND,
                )
            board.create_oval(gex - 4, gey - 4, gex + 4, gey + 4, fill="#cfd8dc", outline="#90a4ae", width=1)

    # Draw dotted trail showing the robot's path so far
    for idx, (x1, y1, x2, y2, is_jump) in enumerate(path_trail):
        sx = pad + (x1 + 0.5) * cell_w
        sy = pad + (y1 + 0.5) * cell_h
        ex = pad + (x2 + 0.5) * cell_w
        ey = pad + (y2 + 0.5) * cell_h

        if is_jump:
            mx = (sx + ex) / 2.0
            my = (sy + ey) / 2.0 - rad * 1.15
            board.create_line(
                sx, sy, mx, my, ex, ey,
                smooth=True,
                fill="#8e24aa",
                width=4,
                dash=(6, 5),
                capstyle=tk.ROUND,
            )
        else:
            board.create_line(
                sx, sy, ex, ey,
                fill="#ef6c00",
                width=4,
                dash=(6, 5),
                capstyle=tk.ROUND,
            )

        # Waypoint dot at each visited tile
        dot_col = "#8e24aa" if is_jump else "#ef6c00"
        board.create_oval(ex - 5, ey - 5, ex + 5, ey + 5, fill=dot_col, outline="#fffdf7", width=1)

    # Draw Robot on top (including fractional lunge/wobble offsets)
    rx = live_robot["x"] + live_robot.get("ox", 0.0)
    ry = live_robot["y"] + live_robot.get("oy", 0.0)
    rcx = pad + (rx + 0.5) * cell_w
    rcy = pad + (ry + 0.5) * cell_h
    draw_robot_sprite(
        rcx, rcy, rad,
        live_robot["dir"],
        hopping=bool(live_robot["hop"]),
        dizzy=bool(live_robot.get("dizzy", False)),
        stuck=bool(live_robot.get("stuck", False)),
    )

    # Draw collision starburst ("BONK!") or puddle splash ripples ("SPLASH!")
    if crash_fx is not None:
        fx_x = pad + (crash_fx["x"] + 0.5) * cell_w
        fx_y = pad + (crash_fx["y"] + 0.5) * cell_h
        prog = crash_fx["progress"]
        if crash_fx["kind"] == "bump":
            pts = []
            for k in range(12):
                ang = k * math.pi / 6
                sr = rad * (0.95 + 0.25 * prog) if k % 2 == 0 else rad * 0.45
                pts.extend([fx_x + math.cos(ang) * sr, fx_y + math.sin(ang) * sr])
            board.create_polygon(pts, fill="#ff5252", outline="#fff59d", width=2)
            board.create_text(fx_x, fx_y, text="BONK!", font=(ui_font, 10, "bold"), fill="white")
        elif crash_fx["kind"] == "splash":
            ring_r = rad * (0.8 + 0.55 * prog)
            board.create_oval(
                fx_x - ring_r, fx_y - ring_r * 0.65,
                fx_x + ring_r, fx_y + ring_r * 0.65,
                outline="#e1f5fe", width=3
            )
            for ang_deg in (-145, -110, -70, -35):
                ang = math.radians(ang_deg)
                dist = rad * (0.75 + 0.65 * prog)
                dx_p = fx_x + math.cos(ang) * dist
                dy_p = fx_y + math.sin(ang) * dist
                board.create_oval(dx_p - 5, dy_p - 5, dx_p + 5, dy_p + 5, fill="#4fc3f7", outline="#0277bd", width=1)

    # Draw golden sparkle burst when a star is collected
    if star_burst is not None:
        sx = pad + (star_burst["x"] + 0.5) * cell_w
        sy = pad + (star_burst["y"] + 0.5) * cell_h
        st = star_burst["step"]
        for k in range(8):
            ang = k * math.pi / 4
            d1 = rad * (0.35 + st * 0.14)
            d2 = rad * (0.65 + st * 0.18)
            board.create_line(
                sx + math.cos(ang) * d1, sy + math.sin(ang) * d1,
                sx + math.cos(ang) * d2, sy + math.sin(ang) * d2,
                fill="#fbc02d", width=3, capstyle=tk.ROUND
            )

    # Draw celebratory confetti (plus large, spinning golden stars on a full-star run!)
    for c in confetti_items:
        if c.get("is_star"):
            spin = c.get("spin", 0.0)
            # Outer white glow star so it pops against both cream tiles and obstacles
            halo_pts = []
            star_pts = []
            for k in range(10):
                ang = -math.pi / 2 + spin + k * math.pi / 5
                hr = 23 if k % 2 == 0 else 10.5
                sr = 19 if k % 2 == 0 else 8.5
                halo_pts.extend([c["x"] + math.cos(ang) * hr, c["y"] + math.sin(ang) * hr])
                star_pts.extend([c["x"] + math.cos(ang) * sr, c["y"] + math.sin(ang) * sr])
            board.create_polygon(halo_pts, fill="#fffde7", outline="")
            board.create_polygon(star_pts, fill="#ffeb3b", outline="#e65100", width=2)
        else:
            board.create_rectangle(c["x"] - 5, c["y"] - 5, c["x"] + 5, c["y"] + 5, fill=c["color"], outline="")

# --- Refresh Program Queue Slots ---
def refresh_queue_ui():
    for idx, slot_btn in enumerate(queue_slots):
        is_insert_target = (not running and insert_idx == idx)
        if idx < len(program_queue):
            cmd_key = program_queue[idx]
            info = COMMANDS[cmd_key]
            bg = info["bg"]
            fg = "white"
            bd = 2
            relief = tk.RAISED
            top_tag = f"▾ {idx + 1}" if is_insert_target else f"{idx + 1}"
            if idx == failed_step_idx:
                bg = "#d32f2f"
                bd = 4
            elif idx == exec_step_idx:
                bg = "#fdd835"
                fg = "#212121"
                bd = 4
            elif is_insert_target:
                bd = 4
                relief = tk.GROOVE
            slot_btn.config(
                text=f"{top_tag}\n{info['arrow']} {info['label']}",
                bg=bg,
                fg=fg,
                relief=relief,
                bd=bd,
            )
        else:
            slot_btn.config(
                text=f"{idx + 1}\n·",
                bg="#ede4ce",
                fg="#8c7d65",
                relief=tk.FLAT,
                bd=1,
            )

    go_btn.config(
        text="⏹ STOP" if running else "▶ GO!",
        bg="#e53935" if running else "#2e7d32",
    )
    draw_board()


# --- Top Bar Toggles & Keyboard Controls ---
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

def toggle_hint_path():
    state["hint_path"] = not state.get("hint_path", True)
    save_settings()
    hint_btn.config(
        text="Hint: ON" if state["hint_path"] else "Hint: OFF",
        bg="#7b1fa2" if state["hint_path"] else "#8d826c",
    )
    play_sound(CLICK_SOUND)
    draw_board()

def quit_app():
    save_settings()
    stop_speech()
    root.destroy()

def on_key_press(event):
    ks = event.keysym
    if ks == "Up":
        add_command("UP")
        return "break"
    if ks == "Down":
        add_command("DOWN")
        return "break"
    if ks == "Left":
        add_command("LEFT")
        return "break"
    if ks == "Right":
        add_command("RIGHT")
        return "break"
    if ks == "space":
        add_command("JUMP")
        return "break"
    if ks in ("Return", "KP_Enter"):
        run_program()
        return "break"
    if ks in ("BackSpace", "Delete"):
        remove_last_command()
        return "break"
    if ks == "Escape":
        clear_program()
        return "break"

# --- Startup & Main Window (1024x600 Fullscreen) ---
generate_robot_sounds()

root = tk.Tk()
root.title("Robot Action Lab")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg="#e8dec5")

ui_font = "DejaVu Sans" if "DejaVu Sans" in tkfont.families() else "Helvetica"

# Top Bar
top_bar = tk.Frame(root, bg="#dfd3b8", pady=6)
top_bar.pack(fill=tk.X)

top_btn = {"font": (ui_font, 11, "bold"), "fg": "white", "padx": 10, "pady": 4, "bd": 0, "takefocus": 0, "cursor": "hand2"}

tk.Button(top_bar, text="◀ Level", command=lambda: load_level(state["level_idx"] - 1), bg="#2196f3", **top_btn).pack(side=tk.LEFT, padx=(10, 4))
tk.Button(top_bar, text="Level ▶", command=lambda: load_level(state["level_idx"] + 1), bg="#2196f3", **top_btn).pack(side=tk.LEFT, padx=4)

build_btn = tk.Button(top_bar, text="Build Maze", command=toggle_build_mode, bg="#546e7a", **top_btn)
build_btn.pack(side=tk.LEFT, padx=(8, 4))

tk.Button(top_bar, text="My Mazes", command=load_custom_maze, bg="#6d4c41", **top_btn).pack(side=tk.LEFT, padx=4)

hint_btn = tk.Button(
    top_bar,
    text="Hint: ON" if state.get("hint_path", True) else "Hint: OFF",
    command=toggle_hint_path,
    bg="#7b1fa2" if state.get("hint_path", True) else "#8d826c",
    **top_btn,
)
hint_btn.pack(side=tk.LEFT, padx=4)

level_lbl = tk.Label(top_bar, text="Level 1", font=(ui_font, 14, "bold"), bg="#dfd3b8", fg="#2b2b2b")
level_lbl.pack(side=tk.LEFT, expand=True)

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", **top_btn).pack(side=tk.RIGHT, padx=(4, 10))
voice_btn = tk.Button(
    top_bar,
    text="\u266a Voice" if state.get("voice_on", True) else "\u2715 Muted",
    command=toggle_voice,
    bg="#00897b" if state.get("voice_on", True) else "#8d826c",
    **top_btn,
)
voice_btn.pack(side=tk.RIGHT, padx=4)

# Build Mode Stamp Bar (shown only when Build Maze is active)
build_bar = tk.Frame(root, bg="#d7cbb0", pady=4)
build_brush_btns = {}
for b_key, b_lbl, b_col in (
    ("ROCK",   "Rock",   "#546e7a"),
    ("PUDDLE", "Puddle", "#0288d1"),
    ("STAR",   "Star",   "#f9a825"),
    ("GOAL",   "Flag",   "#e53935"),
    ("ROBOT",  "Robot",  "#00897b"),
):
    bb = tk.Button(
        build_bar,
        text=b_lbl,
        command=lambda k=b_key: select_build_brush(k),
        font=(ui_font, 11, "bold"),
        bg=b_col,
        fg="white",
        padx=10,
        pady=3,
        bd=0,
        takefocus=0,
        cursor="hand2",
    )
    bb.pack(side=tk.LEFT, padx=5)
    build_brush_btns[b_key] = bb

tk.Button(
    build_bar,
    text="Save Maze",
    command=save_custom_maze,
    font=(ui_font, 11, "bold"),
    bg="#2e7d32",
    fg="white",
    padx=12,
    pady=3,
    bd=0,
    takefocus=0,
    cursor="hand2",
).pack(side=tk.RIGHT, padx=8)

# Guidance Banner
hint_lbl = tk.Label(
    root,
    text="Pick arrows below (or press Arrow keys & Space), then press GO!",
    font=(ui_font, 11, "bold"),
    bg="#ede4ce",
    fg="#5c4d36",
    pady=4,
)
hint_lbl.pack(fill=tk.X)

# Center Grid Board
board_wrap = tk.Frame(root, bg="#c5b89a", padx=4, pady=4)
board_wrap.pack(fill=tk.BOTH, expand=True, padx=14, pady=(6, 4))

board = tk.Canvas(board_wrap, bg="#fdf6e3", highlightthickness=0, cursor="hand2")
board.pack(fill=tk.BOTH, expand=True)
board.bind("<Configure>", draw_board)
board.bind("<Button-1>", on_board_click)

# Program Sequence Strip (10 numbered slots; click any slot to remove it)
queue_frame = tk.Frame(root, bg="#dfd3b8", padx=10, pady=5)
queue_frame.pack(fill=tk.X, padx=14, pady=(2, 4))

queue_slots = []
for i in range(MAX_STEPS):
    queue_frame.columnconfigure(i, weight=1, uniform="qslot")
    sb = tk.Button(
        queue_frame,
        text=f"{i + 1}\n·",
        command=lambda idx=i: remove_command_at(idx),
        font=(ui_font, 10, "bold"),
        bg="#ede4ce",
        fg="#8c7d65",
        bd=1,
        pady=4,
        takefocus=0,
        cursor="hand2",
    )
    sb.grid(row=0, column=i, sticky="nsew", padx=3)
    sb.bind("<Button-3>", lambda e, idx=i: set_insert_slot(idx))
    if platform.system() == "Darwin":
        sb.bind("<Button-2>", lambda e, idx=i: set_insert_slot(idx))
    queue_slots.append(sb)


# Bottom Command Deck (5 Big Action Cards + Undo, Clear, and GO!)
deck_frame = tk.Frame(root, bg="#e8dec5", padx=14)
deck_frame.pack(fill=tk.X, pady=(2, 10))

for c_idx, cmd_key in enumerate(("LEFT", "UP", "DOWN", "RIGHT", "JUMP")):
    info = COMMANDS[cmd_key]
    deck_frame.columnconfigure(c_idx, weight=2, uniform="cmd")
    tk.Button(
        deck_frame,
        text=f"{info['arrow']} {info['label']}",
        command=lambda k=cmd_key: add_command(k),
        font=(ui_font, 15, "bold"),
        bg=info["bg"],
        fg="white",
        activebackground="#212121",
        activeforeground="white",
        pady=10,
        bd=0,
        takefocus=0,
        cursor="hand2",
    ).grid(row=0, column=c_idx, sticky="nsew", padx=4)

deck_frame.columnconfigure(5, weight=1)
tk.Button(
    deck_frame,
    text="⌫ Step",
    command=remove_last_command,
    font=(ui_font, 12, "bold"),
    bg="#8d6e63",
    fg="white",
    pady=10,
    bd=0,
    takefocus=0,
    cursor="hand2",
).grid(row=0, column=5, sticky="nsew", padx=3)

deck_frame.columnconfigure(6, weight=1)
tk.Button(
    deck_frame,
    text="↺ Reset",
    command=lambda: (play_sound(CLICK_SOUND), reset_robot_to_start(clear_fail=True)),
    font=(ui_font, 12, "bold"),
    bg="#546e7a",
    fg="white",
    pady=10,
    bd=0,
    takefocus=0,
    cursor="hand2",
).grid(row=0, column=6, sticky="nsew", padx=3)

deck_frame.columnconfigure(7, weight=1)
tk.Button(
    deck_frame,
    text="Clear",
    command=clear_program,
    font=(ui_font, 12, "bold"),
    bg="#fb8c00",
    fg="white",
    pady=10,
    bd=0,
    takefocus=0,
    cursor="hand2",
).grid(row=0, column=7, sticky="nsew", padx=3)

deck_frame.columnconfigure(8, weight=1)
tk.Button(
    deck_frame,
    text="1 Step",
    command=step_once,
    font=(ui_font, 12, "bold"),
    bg="#1565c0",
    fg="white",
    pady=10,
    bd=0,
    takefocus=0,
    cursor="hand2",
).grid(row=0, column=8, sticky="nsew", padx=3)

deck_frame.columnconfigure(9, weight=2)
go_btn = tk.Button(
    deck_frame,
    text="▶ GO!",
    command=run_program,
    font=(ui_font, 16, "bold"),
    bg="#2e7d32",
    fg="white",
    pady=10,
    bd=0,
    takefocus=0,
    cursor="hand2",
)
go_btn.grid(row=0, column=9, sticky="nsew", padx=(5, 4))

root.bind_all("<KeyPress>", on_key_press)
root.after(120, lambda: load_level(state["level_idx"], speak_intro=False))
root.mainloop()
