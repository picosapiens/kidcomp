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
from tkinter import simpledialog, messagebox
from PIL import Image, ImageDraw, ImageTk

# --- Paths & Persistence ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOUND_DIR = os.path.join(BASE_DIR, "sounds_tiles")
SETTINGS_FILE = os.path.join(BASE_DIR, "tiles_settings.json")

DEFAULT_STATE = {
    "voice_on": True,
    "advanced_mode": False,
    "mode": "FREE",         # "FREE" or "PUZZLE"
    "mirror_mode": "NONE",  # "NONE", "V", "H", "QUAD"
    "puzzle_idx": 0,
    "stars_earned": 0,
    "free_tiles": [],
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
            env = min(1.0, i / 120.0) * max(0.0, 1.0 - (i / float(n_samples)) ** 1.6)
            val = math.sin(2.0 * math.pi * freq * t) * vol * env
            frames.extend(struct.pack("<h", int(max(-32767, min(32767, val * 32767)))))
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(bytes(frames))


CLICK_SOUND = os.path.join(SOUND_DIR, "click.wav")
SNAP_SOUND = os.path.join(SOUND_DIR, "snap.wav")
ROTATE_SOUND = os.path.join(SOUND_DIR, "rotate.wav")
CLEAR_SOUND = os.path.join(SOUND_DIR, "clear.wav")
WIN_SOUND = os.path.join(SOUND_DIR, "win.wav")

_generate_wav(CLICK_SOUND, [520], 0.045, 0.22)
_generate_wav(SNAP_SOUND, [660, 880], 0.045, 0.24)
_generate_wav(ROTATE_SOUND, [440, 554], 0.035, 0.18)
_generate_wav(CLEAR_SOUND, [390, 290], 0.06, 0.22)
_generate_wav(WIN_SOUND, [523, 659, 784, 1047], 0.09, 0.28)


def play_sound(wav_path):
    if not os.path.exists(wav_path):
        return
    for player in (["aplay", "-q", wav_path], ["paplay", wav_path]):
        try:
            subprocess.Popen(player, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return
        except Exception:
            continue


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


# --- Pattern Block Geometry (Shared Side Length S = 44px) ---
SIDE = 44.0
H_TRI = SIDE * math.sqrt(3.0) / 2.0  # ~38.1051 px


def _build_base_polygons():
    s = SIDE
    h = H_TRI
    return {
        "hexagon": {
            "label": "Hexagon",
            "fill": "#fdd835",
            "hint_fill": "#fff59d",
            "outline": "#b28900",
            "pts": [
                (s, 0.0),
                (s * 0.5, h),
                (-s * 0.5, h),
                (-s, 0.0),
                (-s * 0.5, -h),
                (s * 0.5, -h),
            ],
        },
        "trapezoid": {
            "label": "Trapezoid",
            "fill": "#e53935",
            "hint_fill": "#ffcdd2",
            "outline": "#8e0000",
            "pts": [
                (-s, h * 0.5),
                (s, h * 0.5),
                (s * 0.5, -h * 0.5),
                (-s * 0.5, -h * 0.5),
            ],
        },
        "rhombus": {
            "label": "Rhombus",
            "fill": "#1e88e5",
            "hint_fill": "#bbdefb",
            "outline": "#0d47a1",
            "pts": [
                (-s * 0.75, h * 0.5),
                (s * 0.25, h * 0.5),
                (s * 0.75, -h * 0.5),
                (-s * 0.25, -h * 0.5),
            ],
        },
        "triangle": {
            "label": "Triangle",
            "fill": "#43a047",
            "hint_fill": "#c8e6c9",
            "outline": "#1b5e20",
            "pts": [
                (-s * 0.5, h / 3.0),
                (s * 0.5, h / 3.0),
                (0.0, -2.0 * h / 3.0),
            ],
        },
        "square": {
            "label": "Square",
            "fill": "#fb8c00",
            "hint_fill": "#ffe0b2",
            "outline": "#a04000",
            "pts": [
                (-s * 0.5, s * 0.5),
                (s * 0.5, s * 0.5),
                (s * 0.5, -s * 0.5),
                (-s * 0.5, -s * 0.5),
            ],
        },
        "diamond": {
            "label": "Diamond",
            "fill": "#d7ccc8",
            "hint_fill": "#efebe9",
            "outline": "#6d4c41",
            "pts": [
                (-s * (1.0 + math.cos(math.radians(30.0))) * 0.5, s * 0.25),
                (s * (1.0 - math.cos(math.radians(30.0))) * 0.5, s * 0.25),
                (s * (1.0 + math.cos(math.radians(30.0))) * 0.5, -s * 0.25),
                (-s * (1.0 - math.cos(math.radians(30.0))) * 0.5, -s * 0.25),
            ],
        },
    }


SHAPES = _build_base_polygons()
SHAPE_ORDER = ["hexagon", "trapezoid", "rhombus", "triangle", "square", "diamond"]


def get_world_vertices(kind, cx, cy, angle_deg):
    rad = math.radians(angle_deg)
    ca = math.cos(rad)
    sa = math.sin(rad)
    verts = []
    for px, py in SHAPES[kind]["pts"]:
        rx = px * ca - py * sa
        ry = px * sa + py * ca
        verts.append((cx + rx, cy + ry))
    return verts


def get_edge_midpoints(verts):
    n = len(verts)
    mids = []
    for i in range(n):
        x1, y1 = verts[i]
        x2, y2 = verts[(i + 1) % n]
        mx = (x1 + x2) * 0.5
        my = (y1 + y2) * 0.5
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180.0
        mids.append((mx, my, ang))
    return mids


def point_in_poly(x, y, verts):
    inside = False
    n = len(verts)
    j = n - 1
    for i in range(n):
        xi, yi = verts[i]
        xj, yj = verts[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


# --- Built-In Tangram / Pattern-Block Puzzles (Exact Flush Edge-to-Edge Geometry) ---
PUZZLES = [
    {
        "name": "Sailboat",
        "hint": "Trapezoid hull + Triangle sail",
        "slots": [
            {"kind": "trapezoid", "dx": 0.0, "dy": H_TRI * 0.5, "angle": 180},
            {"kind": "triangle", "dx": 0.0, "dy": -H_TRI / 3.0, "angle": 0},
        ],
    },
    {
        "name": "Cozy House",
        "hint": "Square walls + Triangle roof",
        "slots": [
            {"kind": "square", "dx": 0.0, "dy": SIDE * 0.5, "angle": 0},
            {"kind": "triangle", "dx": 0.0, "dy": -H_TRI / 3.0, "angle": 0},
        ],
    },
    {
        "name": "Rocket Ship",
        "hint": "Square body + 3 Triangles (nose & fins)",
        "slots": [
            {"kind": "square", "dx": 0.0, "dy": 8.0, "angle": 0},
            {"kind": "triangle", "dx": 0.0, "dy": 8.0 - SIDE * 0.5 - H_TRI / 3.0, "angle": 0},
            {"kind": "triangle", "dx": -(SIDE * 0.5 + H_TRI / 3.0), "dy": 8.0, "angle": 270},
            {"kind": "triangle", "dx": (SIDE * 0.5 + H_TRI / 3.0), "dy": 8.0, "angle": 90},
        ],
    },
    {
        "name": "Garden Turtle",
        "hint": "Hexagon shell + Triangle head & tail + 2 Rhombus flippers",
        "slots": [
            # Hexagon shell
            {"kind": "hexagon", "dx": 0.0, "dy": 0.0, "angle": 0},
            # Triangle head on the right edge
            {"kind": "triangle", "dx": SIDE + H_TRI / 3.0, "dy": 0.0, "angle": 270},
            # Triangle tail on the left edge
            {"kind": "triangle", "dx": -(SIDE + H_TRI / 3.0), "dy": 0.0, "angle": 90},
            # Left & right angled Rhombus flippers flush along the bottom edge
            {"kind": "rhombus", "dx": -SIDE * 0.5, "dy": H_TRI * 1.5, "angle": 60},
            {"kind": "rhombus", "dx": SIDE * 0.5, "dy": H_TRI * 1.5, "angle": 120},
        ],
    },
    {
        "name": "Spinning Pinwheel",
        "hint": "3 Blue Rhombuses spinning around the center",
        "slots": [
            {
                "kind": "rhombus",
                "dx": SIDE * 0.75 * math.cos(math.radians(a)) + H_TRI * 0.5 * math.sin(math.radians(a)),
                "dy": SIDE * 0.75 * math.sin(math.radians(a)) - H_TRI * 0.5 * math.cos(math.radians(a)),
                "angle": a,
            }
            for a in (0, 120, 240)
        ],
    },
    {
        "name": "Sunny Flower",
        "hint": "Hexagon center + 6 Triangle petals",
        "slots": [
            {"kind": "hexagon", "dx": 0.0, "dy": 0.0, "angle": 0},
            {"kind": "triangle", "dx": 0.0, "dy": -(H_TRI + H_TRI / 3.0), "angle": 0},
            {"kind": "triangle", "dx": (H_TRI + H_TRI / 3.0) * math.cos(math.radians(30)), "dy": -(H_TRI + H_TRI / 3.0) * 0.5, "angle": 60},
            {"kind": "triangle", "dx": (H_TRI + H_TRI / 3.0) * math.cos(math.radians(30)), "dy": (H_TRI + H_TRI / 3.0) * 0.5, "angle": 120},
            {"kind": "triangle", "dx": 0.0, "dy": (H_TRI + H_TRI / 3.0), "angle": 180},
            {"kind": "triangle", "dx": -(H_TRI + H_TRI / 3.0) * math.cos(math.radians(30)), "dy": (H_TRI + H_TRI / 3.0) * 0.5, "angle": 240},
            {"kind": "triangle", "dx": -(H_TRI + H_TRI / 3.0) * math.cos(math.radians(30)), "dy": -(H_TRI + H_TRI / 3.0) * 0.5, "angle": 300},
        ],
    },
]

# --- Runtime Application State ---
tiles = []              # list of dicts: {"id", "kind", "x", "y", "angle"}
next_tile_id = 1
selected_id = None
moving_tile = False     # True while a tile is grabbed and following the cursor
grab_backup = None      # None if newly spawned; else {"x", "y", "angle"} to restore on cancel
undo_stack = []         # snapshots of tiles list
puzzle_solved = False
puzzle_star_given = False
sparkle_items = []      # celebration particles
next_btn_rect = None    # (x1, y1, x2, y2) of on-canvas Next Puzzle button when solved
last_escape_time = 0.0
icon_cache = {}


def _alloc_id():
    global next_tile_id
    tid = next_tile_id
    next_tile_id += 1
    return tid


def _get_tile(tid):
    for t in tiles:
        if t["id"] == tid:
            return t
    return None


def push_undo():
    undo_stack.append(copy.deepcopy(tiles))
    if len(undo_stack) > 25:
        undo_stack.pop(0)
    update_action_buttons()


def _sync_free_tiles_to_state():
    if state["mode"] == "FREE":
        state["free_tiles"] = [
            {"kind": t["kind"], "x": round(t["x"], 1), "y": round(t["y"], 1), "angle": t["angle"] % 360}
            for t in tiles
        ]
        save_settings()


# --- Custom PIL Icons for Rotate / Copy / Remove ---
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
        # Arrowhead pointing clockwise at ~70 deg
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
        # Arrowhead pointing counter-clockwise at ~110 deg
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
    d.rectangle([6, 2, size - 2, size - 6], fill=color, outline="#1b4f72", width=1)
    photo = ImageTk.PhotoImage(img)
    icon_cache[key] = photo
    return photo


# --- Vertex-Accurate Mirror Symmetry ---
def get_mirrored_polygons(tile, w, h):
    """Returns list of reflected vertex lists for the active mirror_mode."""
    cx = w * 0.5
    cy = h * 0.5
    mm = state.get("mirror_mode", "NONE")
    if mm == "NONE":
        return []

    base_verts = get_world_vertices(tile["kind"], tile["x"], tile["y"], tile["angle"])
    polys = []
    if mm in ("V", "QUAD"):
        if abs(tile["x"] - cx) > 4.0:
            polys.append([(2.0 * cx - vx, vy) for vx, vy in base_verts])
    if mm in ("H", "QUAD"):
        if abs(tile["y"] - cy) > 4.0:
            polys.append([(vx, 2.0 * cy - vy) for vx, vy in base_verts])
    if mm == "QUAD":
        if abs(tile["x"] - cx) > 4.0 or abs(tile["y"] - cy) > 4.0:
            polys.append([(2.0 * cx - vx, 2.0 * cy - vy) for vx, vy in base_verts])
    return polys


# --- Magnetic Edge-to-Edge Snap Computation & Live Preview ---
def compute_snap_target(tile, w, h):
    """Returns (snap_x, snap_y, snap_angle) if within magnetic range, else None."""
    # 1. In Puzzle Mode, snap directly onto matching silhouette slots first
    if state["mode"] == "PUZZLE":
        puz = PUZZLES[state["puzzle_idx"] % len(PUZZLES)]
        cx, cy = w * 0.5, h * 0.5
        best_d = 30.0
        best_slot = None
        for slot in puz["slots"]:
            if slot["kind"] != tile["kind"]:
                continue
            sx = cx + slot["dx"]
            sy = cy + slot["dy"]
            d = math.hypot(tile["x"] - sx, tile["y"] - sy)
            if d < best_d:
                best_d = d
                best_slot = (sx, sy, slot["angle"])
        if best_slot is not None:
            return best_slot

    # 2. Snap edge-to-edge against any other placed tile
    my_verts = get_world_vertices(tile["kind"], tile["x"], tile["y"], tile["angle"])
    my_mids = get_edge_midpoints(my_verts)

    best_dist = 20.0
    best_pos = None
    for other in tiles:
        if other["id"] == tile["id"]:
            continue
        ov = get_world_vertices(other["kind"], other["x"], other["y"], other["angle"])
        omids = get_edge_midpoints(ov)
        for mx, my, mang in my_mids:
            for ox, oy, oang in omids:
                ang_diff = abs((mang - oang + 90.0) % 180.0 - 90.0)
                if ang_diff > 12.0:
                    continue
                dist = math.hypot(ox - mx, oy - my)
                if dist < best_dist:
                    new_cx = tile["x"] + (ox - mx)
                    new_cy = tile["y"] + (oy - my)
                    new_cx = tile["x"] + (ox - mx)
                    new_cy = tile["y"] + (oy - my)
                    if math.hypot(new_cx - other["x"], new_cy - other["y"]) > SIDE * 0.48:
                        best_dist = dist
                        best_pos = (new_cx, new_cy, tile["angle"])

    return best_pos


def try_snap_tile(tile, w, h):
    target = compute_snap_target(tile, w, h)
    if target is not None:
        tile["x"], tile["y"], tile["angle"] = target
        return True
    return False


def check_puzzle_completion(w, h):
    global puzzle_solved, puzzle_star_given
    if state["mode"] != "PUZZLE" or puzzle_solved:
        return
    puz = PUZZLES[state["puzzle_idx"] % len(PUZZLES)]
    cx, cy = w * 0.5, h * 0.5

    for slot in puz["slots"]:
        sx = cx + slot["dx"]
        sy = cy + slot["dy"]
        matched = False
        for t in tiles:
            if t["kind"] == slot["kind"] and math.hypot(t["x"] - sx, t["y"] - sy) < 12.0:
                matched = True
                break
        if not matched:
            return

    puzzle_solved = True
    if not puzzle_star_given:
        puzzle_star_given = True
        state["stars_earned"] = state.get("stars_earned", 0) + 1
        save_settings()
    play_sound(WIN_SOUND)
    speak_text(f"Awesome! You built the {puz['name']}! Click the green Next Puzzle button to play the next one!")
    update_top_buttons()
    _spawn_sparkles(cx, cy)


def _spawn_sparkles(cx, cy):
    colors = ["#fdd835", "#ff7043", "#29b6f6", "#66bb6a", "#ab47bc"]
    for _ in range(24):
        ang = random.uniform(0, 2 * math.pi)
        spd = random.uniform(2.5, 7.5)
        sparkle_items.append({
            "x": cx,
            "y": cy,
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd - 2.0,
            "r": random.randint(5, 9),
            "col": random.choice(colors),
            "life": random.randint(18, 28),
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
root.title("KidTiles - Pattern Blocks & Symmetry")
root.configure(bg="#f5ecd8")
root.attributes("-fullscreen", True)

ui_font = "DejaVu Sans"

# Top Control Bar (Clean & Uncluttered)
top_bar = tk.Frame(root, bg="#e8dcc4", height=54, bd=0)
top_bar.pack(side=tk.TOP, fill=tk.X)
top_bar.pack_propagate(False)

btn_style = {
    "font": (ui_font, 11, "bold"),
    "bd": 0,
    "fg": "white",
    "padx": 12,
    "pady": 6,
    "takefocus": 0,
    "cursor": "hand2",
}


def make_top_btn(parent, text, bg, cmd, side=tk.LEFT, padx=4):
    b = tk.Button(parent, text=text, bg=bg, activebackground=bg, activeforeground="white", command=cmd, **btn_style)
    b.pack(side=side, padx=padx, pady=7)
    return b


def cancel_grab():
    """Cancels an active click-to-grab carry (removes newly spawned tile or restores moved tile)."""
    global selected_id, moving_tile, grab_backup
    if not moving_tile:
        return
    t = _get_tile(selected_id) if selected_id is not None else None
    if t is not None:
        if grab_backup is None:
            tiles.remove(t)
            selected_id = tiles[-1]["id"] if tiles else None
        else:
            t["x"] = grab_backup["x"]
            t["y"] = grab_backup["y"]
            t["angle"] = grab_backup["angle"]
    moving_tile = False
    grab_backup = None
    play_sound(CLEAR_SOUND)
    _sync_free_tiles_to_state()
    update_action_buttons()
    redraw_board()


def undo_last():
    global selected_id, moving_tile, grab_backup
    if moving_tile:
        cancel_grab()
        return
    if not undo_stack:
        return
    tiles[:] = undo_stack.pop()
    selected_id = tiles[-1]["id"] if tiles else None
    moving_tile = False
    grab_backup = None
    play_uh_oh()
    _sync_free_tiles_to_state()
    update_action_buttons()
    redraw_board()


def toggle_mode():
    global puzzle_solved, puzzle_star_given, selected_id, moving_tile, grab_backup
    if moving_tile:
        cancel_grab()
    undo_stack.clear()
    play_sound(CLICK_SOUND)
    if state["mode"] == "FREE":
        _sync_free_tiles_to_state()
        state["mode"] = "PUZZLE"
        tiles.clear()
        selected_id = None
        moving_tile = False
        grab_backup = None
        puzzle_solved = False
        puzzle_star_given = False
        puz = PUZZLES[state["puzzle_idx"] % len(PUZZLES)]
        speak_text(f"Puzzle mode! Build the {puz['name']}.")
    else:
        state["mode"] = "FREE"
        _restore_free_tiles()
        speak_text("Free build mode!")
    save_settings()
    update_top_buttons()
    update_action_buttons()
    redraw_board()


def toggle_skill_level():
    """Parent-gated Simple (Ages 3-5) vs Advanced (Ages 5-7) mode toggle."""
    if state.get("advanced_mode", False):
        state["advanced_mode"] = False
        if state.get("mirror_mode") in ("H", "QUAD"):
            state["mirror_mode"] = "V"
        save_settings()
        update_top_buttons()
        redraw_board()
        speak_text("Simple mode on.")
        return

    a, b = random.randint(6, 14), random.randint(4, 12)
    ans = simpledialog.askinteger(
        "Parent Check",
        f"Unlock Advanced Mode (pure shadow puzzles & 4-way mirror):\n\nWhat is {a} + {b}?",
        parent=root,
    )
    root.focus_force()
    if ans == a + b:
        state["advanced_mode"] = True
        save_settings()
        update_top_buttons()
        redraw_board()
        speak_text("Advanced mode unlocked!")
    elif ans is not None:
        messagebox.showinfo("Try Again", "That answer wasn't quite right.", parent=root)
        root.focus_force()


def cycle_mirror():
    play_sound(CLICK_SOUND)
    order = ["NONE", "V", "H", "QUAD"] if state.get("advanced_mode", False) else ["NONE", "V"]
    cur = state.get("mirror_mode", "NONE")
    if cur not in order:
        cur = "NONE"
    nxt = order[(order.index(cur) + 1) % len(order)]
    state["mirror_mode"] = nxt
    save_settings()
    labels = {
        "NONE": "Mirror off",
        "V": "Left and right mirror",
        "H": "Top and bottom mirror",
        "QUAD": "Four way kaleidoscope mirror",
    }
    speak_text(labels[nxt])
    update_top_buttons()
    redraw_board()


def next_puzzle():
    global puzzle_solved, puzzle_star_given, selected_id, moving_tile, grab_backup
    if moving_tile:
        cancel_grab()
    undo_stack.clear()
    play_sound(CLICK_SOUND)
    state["puzzle_idx"] = (state.get("puzzle_idx", 0) + 1) % len(PUZZLES)
    save_settings()
    tiles.clear()
    selected_id = None
    moving_tile = False
    grab_backup = None
    puzzle_solved = False
    update_top_buttons()
    puzzle_star_given = False
    puz = PUZZLES[state["puzzle_idx"]]
    speak_text(f"Build the {puz['name']}!")
    update_top_buttons()
    update_action_buttons()
    redraw_board()


def rotate_selected(delta_deg=30):
    if selected_id is None:
        return
    t = _get_tile(selected_id)
    if t is None:
        return
    if not moving_tile:
        push_undo()
    t["angle"] = (t["angle"] + delta_deg) % 360
    play_sound(ROTATE_SOUND)
    if not moving_tile:
        w = max(200, canvas.winfo_width())
        h = max(200, canvas.winfo_height())
        try_snap_tile(t, w, h)
        check_puzzle_completion(w, h)
        _sync_free_tiles_to_state()
    redraw_board()


def copy_selected():
    """Stamps a duplicate of the selected tile (keeping its current angle) ready to place."""
    global selected_id, moving_tile, grab_backup
    if selected_id is None:
        return
    src = _get_tile(selected_id)
    if src is None:
        return
    if moving_tile:
        moving_tile = False
        grab_backup = None
    push_undo()
    tid = _alloc_id()
    dup = {
        "id": tid,
        "kind": src["kind"],
        "x": src["x"] + 26.0,
        "y": src["y"] + 26.0,
        "angle": src["angle"],
    }
    tiles.append(dup)
    selected_id = tid
    moving_tile = True
    grab_backup = None
    play_sound(CLICK_SOUND)
    speak_text(f"Another {SHAPES[src['kind']]['label']}")
    update_action_buttons()
    redraw_board()


def delete_selected():
    global selected_id, moving_tile, grab_backup
    if selected_id is None:
        return
    t = _get_tile(selected_id)
    if t is not None:
        push_undo()
        tiles.remove(t)
        play_sound(CLEAR_SOUND)
    moving_tile = False
    grab_backup = None
    selected_id = tiles[-1]["id"] if tiles else None
    _sync_free_tiles_to_state()
    update_action_buttons()
    redraw_board()


def clear_all_tiles():
    global selected_id, moving_tile, grab_backup, puzzle_solved
    if not tiles:
        return
    push_undo()
    tiles.clear()
    selected_id = None
    moving_tile = False
    grab_backup = None
    puzzle_solved = False
    update_top_buttons()
    play_sound(CLEAR_SOUND)
    speak_text("Cleared!")
    _sync_free_tiles_to_state()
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
    if moving_tile:
        cancel_grab()
    _sync_free_tiles_to_state()
    save_settings()
    root.destroy()


mode_btn = make_top_btn(top_bar, "Mode: Free Build", "#5e8371", toggle_mode)
mirror_btn = make_top_btn(top_bar, "Mirror: Off", "#5d738a", cycle_mirror)
next_puz_btn = make_top_btn(top_bar, "Next Puzzle ➔", "#ef6c00", next_puzzle)
undo_btn = make_top_btn(top_bar, "↶ Undo", "#d97724", undo_last)
clear_btn = make_top_btn(top_bar, "Clear All", "#9a7b5c", clear_all_tiles)

quit_btn = make_top_btn(top_bar, "Quit", "#566573", quit_app, side=tk.RIGHT, padx=6)
skill_btn = make_top_btn(top_bar, "Simple Mode", "#8e44ad", toggle_skill_level, side=tk.RIGHT, padx=4)
voice_btn = make_top_btn(top_bar, "Voice: ON", "#54728c", toggle_voice, side=tk.RIGHT, padx=4)


def update_top_buttons():
    if state["mode"] == "FREE":
        mode_btn.config(text="Mode: Free Build", bg="#5e8371")
        mirror_btn.pack(side=tk.LEFT, padx=4, pady=7, after=mode_btn)
        next_puz_btn.pack_forget()
    else:
        mode_btn.config(text="Mode: Puzzles", bg="#ef6c00")
        mirror_btn.pack_forget()
        next_puz_btn.config(
            text="★ Next Puzzle ➔" if puzzle_solved else "Next Puzzle ➔",
            bg="#2e7d32" if puzzle_solved else "#ef6c00",
        )
        next_puz_btn.pack(side=tk.LEFT, padx=4, pady=7, after=mode_btn)

    m_names = {
        "NONE": ("Mirror: Off", "#5d738a"),
        "V": ("Mirror: Left/Right", "#00897b"),
        "H": ("Mirror: Top/Bottom", "#00897b"),
        "QUAD": ("Mirror: 4-Way", "#6a1b9a"),
    }
    m_txt, m_bg = m_names.get(state.get("mirror_mode", "NONE"), ("Mirror: Off", "#5d738a"))
    mirror_btn.config(text=m_txt, bg=m_bg)

    if state.get("advanced_mode", False):
        skill_btn.config(text="Advanced Mode", bg="#d35400")
    else:
        skill_btn.config(text="Simple Mode", bg="#8e44ad")

    if state.get("voice_on", True):
        voice_btn.config(text="Voice: ON", bg="#54728c")
    else:
        voice_btn.config(text="Voice: OFF", bg="#8d826c")


# --- Main Workspace: Left Shape Tray + Right Board & Visual Tile Action Bar ---
main_wrap = tk.Frame(root, bg="#f5ecd8")
main_wrap.pack(fill=tk.BOTH, expand=True)

palette_canvas = tk.Canvas(main_wrap, width=136, bg="#efe4ce", highlightthickness=0, cursor="hand2")
palette_canvas.pack(side=tk.LEFT, fill=tk.Y)

right_area = tk.Frame(main_wrap, bg="#fdf8ee")
right_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

# Dedicated Bottom Tile Action Bar (with crisp curved-arrow PIL icons)
action_bar = tk.Frame(right_area, bg="#e8dcc4", height=54, bd=0)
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
    "padx": 14,
    "pady": 6,
    "takefocus": 0,
    "cursor": "hand2",
}

rot_l_btn = tk.Button(
    action_bar,
    text=" Turn Left",
    image=rot_l_icon,
    compound=tk.LEFT,
    bg="#5c6bc0",
    activebackground="#3f51b5",
    activeforeground="white",
    command=lambda: rotate_selected(-30),
    **act_btn_cfg,
)
rot_l_btn.image = rot_l_icon
rot_l_btn.pack(side=tk.LEFT, padx=(14, 6), pady=7)

rot_r_btn = tk.Button(
    action_bar,
    text=" Turn Right",
    image=rot_r_icon,
    compound=tk.LEFT,
    bg="#3949ab",
    activebackground="#283593",
    activeforeground="white",
    command=lambda: rotate_selected(30),
    **act_btn_cfg,
)
rot_r_btn.image = rot_r_icon
rot_r_btn.pack(side=tk.LEFT, padx=6, pady=7)

copy_btn = tk.Button(
    action_bar,
    text=" Copy Tile",
    image=copy_icon,
    compound=tk.LEFT,
    bg="#00897b",
    activebackground="#00695c",
    activeforeground="white",
    command=copy_selected,
    **act_btn_cfg,
)
copy_btn.image = copy_icon
copy_btn.pack(side=tk.LEFT, padx=6, pady=7)

del_btn = tk.Button(
    action_bar,
    text="✖ Remove",
    bg="#c0392b",
    activebackground="#962d22",
    activeforeground="white",
    command=delete_selected,
    **act_btn_cfg,
)
del_btn.pack(side=tk.LEFT, padx=6, pady=7)

hint_lbl = tk.Label(
    action_bar,
    text="Click a shape on the left to start!",
    bg="#e8dcc4",
    fg="#5d4e37",
    font=(ui_font, 10, "bold"),
)
hint_lbl.pack(side=tk.RIGHT, padx=14)

canvas = tk.Canvas(right_area, bg="#fdf8ee", highlightthickness=0, cursor="hand2")
canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)


def update_action_buttons():
    has_sel = selected_id is not None and _get_tile(selected_id) is not None
    tile_state = tk.NORMAL if has_sel else tk.DISABLED
    rot_l_btn.config(state=tile_state, bg="#5c6bc0" if has_sel else "#a6acaf")
    rot_r_btn.config(state=tile_state, bg="#3949ab" if has_sel else "#a6acaf")
    copy_btn.config(state=tile_state, bg="#00897b" if has_sel else "#a6acaf")
    del_btn.config(state=tile_state, bg="#c0392b" if has_sel else "#a6acaf")

    has_undo = len(undo_stack) > 0
    undo_btn.config(state=tk.NORMAL if has_undo else tk.DISABLED, bg="#d97724" if has_undo else "#a6acaf")

    if moving_tile:
        hint_lbl.config(text="Click board to drop • Turn Left/Right or Wheel rotates • Right-click cancels")
    elif has_sel:
        hint_lbl.config(text="Click tile to pick up • Turn Left/Right rotates • Copy stamps another")
    else:
        hint_lbl.config(text="Click a shape on the left • Click any tile on the board to move it")


def draw_palette():
    palette_canvas.delete("all")
    h = max(460, palette_canvas.winfo_height())
    row_h = h / float(len(SHAPE_ORDER))
    palette_canvas.create_line(135, 0, 135, h, fill="#d7c9ae", width=2)

    for idx, kind in enumerate(SHAPE_ORDER):
        cy = row_h * (idx + 0.5) - 6
        cx = 68
        palette_canvas.create_rectangle(
            10, idx * row_h + 6, 126, (idx + 1) * row_h - 6,
            fill="#faf3e3", outline="#d7c9ae", width=2, tags=(f"pal_{kind}",)
        )
        verts = get_world_vertices(kind, cx, cy, 0)
        scaled = [(cx + (vx - cx) * 0.62, cy + (vy - cy) * 0.62) for vx, vy in verts]
        flat = [coord for pt in scaled for coord in pt]
        palette_canvas.create_polygon(
            *flat,
            fill=SHAPES[kind]["fill"],
            outline=SHAPES[kind]["outline"],
            width=2,
            tags=(f"pal_{kind}",),
        )
        palette_canvas.create_text(
            cx, (idx + 1) * row_h - 17,
            text=SHAPES[kind]["label"],
            font=(ui_font, 9, "bold"),
            fill="#4a4031",
            tags=(f"pal_{kind}",),
        )


def queue_tile_placement(kind, spawn_y=None):
    """Spawns a new tile attached to the cursor until the child clicks on the board to drop it."""
    global selected_id, moving_tile, grab_backup
    if moving_tile:
        cancel_grab()

    push_undo()
    w = max(300, canvas.winfo_width())
    h = max(300, canvas.winfo_height())
    sx = 56.0
    sy = max(48.0, min(h - 36.0, float(spawn_y if spawn_y is not None else h * 0.5)))

    tid = _alloc_id()
    tile = {"id": tid, "kind": kind, "x": sx, "y": sy, "angle": 0}
    tiles.append(tile)
    selected_id = tid
    moving_tile = True
    grab_backup = None  # None marks a newly spawned tile so cancel_grab() removes it cleanly

    play_sound(CLICK_SOUND)
    speak_text(SHAPES[kind]["label"])
    update_action_buttons()
    redraw_board()


def on_palette_press(event):
    h = max(460, palette_canvas.winfo_height())
    row_h = h / float(len(SHAPE_ORDER))
    idx = int(event.y // row_h)
    if 0 <= idx < len(SHAPE_ORDER):
        kind = SHAPE_ORDER[idx]
        queue_tile_placement(kind, spawn_y=event.y)


# --- Board Rendering ---
def redraw_board():
    canvas.delete("all")
    w = max(300, canvas.winfo_width())
    h = max(300, canvas.winfo_height())
    cx, cy = w * 0.5, h * 0.5

    # Subtle dot grid
    step = 44
    for gx in range(int(cx % step), w, step):
        for gy in range(int(cy % step), h, step):
            canvas.create_oval(gx - 1, gy - 1, gx + 1, gy + 1, fill="#e4dac4", outline="")

    global next_btn_rect
    next_btn_rect = None

    # Mode Banner & Star Counter
    if state["mode"] == "PUZZLE":
        puz = PUZZLES[state["puzzle_idx"] % len(PUZZLES)]
        title_txt = (
            f"★ Awesome! You built the {puz['name']}! ★"
            if puzzle_solved
            else f"Puzzle {state['puzzle_idx'] + 1}/{len(PUZZLES)}: {puz['name']}  ({puz['hint']})"
        )
        canvas.create_text(
            cx, 22, text=title_txt,
            font=(ui_font, 14 if puzzle_solved else 13, "bold"),
            fill="#2e7d32" if puzzle_solved else "#4a4031",
        )
        is_adv = state.get("advanced_mode", False)
        for slot in puz["slots"]:
            verts = get_world_vertices(slot["kind"], cx + slot["dx"], cy + slot["dy"], slot["angle"])
            flat = [c for pt in verts for c in pt]
            slot_fill = "#e6decb" if is_adv else SHAPES[slot["kind"]]["hint_fill"]
            slot_out = "#8d826c" if is_adv else SHAPES[slot["kind"]]["outline"]
            canvas.create_polygon(*flat, fill=slot_fill, outline=slot_out, width=2, dash=(5, 3))

        if puzzle_solved:
            bw, bh = 230, 48
            bx1, by1 = cx - bw * 0.5, h - 68
            bx2, by2 = cx + bw * 0.5, by1 + bh
            next_btn_rect = (bx1, by1, bx2, by2)
            # Soft drop shadow + bright green button
            canvas.create_rectangle(bx1 + 3, by1 + 4, bx2 + 3, by2 + 4, fill="#1b5e20", outline="")
            canvas.create_rectangle(bx1, by1, bx2, by2, fill="#2e7d32", outline="#ffffff", width=3)
            canvas.create_text(
                cx, (by1 + by2) * 0.5,
                text="Next Puzzle ➔",
                font=(ui_font, 15, "bold"),
                fill="#ffffff",
            )

    canvas.create_text(
        w - 18, 22,
        text=f"★ {state.get('stars_earned', 0)}",
        font=(ui_font, 13, "bold"),
        fill="#ef6c00",
        anchor="e",
    )

    # Live Magnetic Snap Preview Outline while carrying a tile
    if moving_tile and selected_id is not None:
        carried = _get_tile(selected_id)
        if carried is not None:
            snap_target = compute_snap_target(carried, w, h)
            if snap_target is not None:
                sx, sy, sang = snap_target
                sverts = get_world_vertices(carried["kind"], sx, sy, sang)
                sflat = [c for pt in sverts for c in pt]
                canvas.create_polygon(
                    *sflat,
                    fill="",
                    outline="#00897b",
                    width=3,
                    dash=(6, 4),
                )

    # Draw Mirrored Reflections First, Then Primary Tiles
    if state["mode"] == "FREE" and state.get("mirror_mode", "NONE") != "NONE":
        for t in tiles:
            for rverts in get_mirrored_polygons(t, w, h):
                flat = [c for pt in rverts for c in pt]
                canvas.create_polygon(
                    *flat,
                    fill=SHAPES[t["kind"]]["fill"],
                    outline=SHAPES[t["kind"]]["outline"],
                    width=2,
                    stipple="gray75",
                )

    for t in tiles:
        is_sel = (t["id"] == selected_id)
        is_grabbed = is_sel and moving_tile
        verts = get_world_vertices(t["kind"], t["x"], t["y"], t["angle"])
        if is_grabbed:
            verts = [(t["x"] + (vx - t["x"]) * 1.06, t["y"] + (vy - t["y"]) * 1.06) for vx, vy in verts]
        flat = [c for pt in verts for c in pt]

        canvas.create_polygon(
            *flat,
            fill=SHAPES[t["kind"]]["fill"],
            outline="#e67e22" if is_grabbed else ("#111111" if is_sel else SHAPES[t["kind"]]["outline"]),
            width=4 if is_sel else 2,
        )
        if is_sel:
            canvas.create_oval(
                t["x"] - 4, t["y"] - 4, t["x"] + 4, t["y"] + 4,
                fill="#f7dc6f" if is_grabbed else "#ffffff",
                outline="#111111",
                width=2,
            )

    if moving_tile and selected_id is not None:
        canvas.config(cursor="fleur")
    else:
        canvas.config(cursor="hand2")

    # Celebration Sparkles
    for sp in sparkle_items:
        r = sp["r"]
        canvas.create_oval(sp["x"] - r, sp["y"] - r, sp["x"] + r, sp["y"] + r, fill=sp["col"], outline="")


# --- Canvas Click-to-Grab / Click-to-Drop & Keyboard Interactions ---
def find_tile_at(x, y):
    for t in reversed(tiles):
        verts = get_world_vertices(t["kind"], t["x"], t["y"], t["angle"])
        if point_in_poly(x, y, verts):
            return t
    return None


def on_canvas_press(event):
    global selected_id, moving_tile, grab_backup
    if state["mode"] == "PUZZLE" and puzzle_solved and next_btn_rect is not None:
        bx1, by1, bx2, by2 = next_btn_rect
        if bx1 <= event.x <= bx2 and by1 <= event.y <= by2:
            next_puzzle()
            return
    w = max(300, canvas.winfo_width())
    h = max(300, canvas.winfo_height())

    # Second click while carrying a tile drops and snaps it in place
    if moving_tile and selected_id is not None:
        t = _get_tile(selected_id)
        if t is not None:
            t["x"] = max(28.0, min(w - 28.0, float(event.x)))
            t["y"] = max(44.0, min(h - 24.0, float(event.y)))
            moving_tile = False
            grab_backup = None
            if try_snap_tile(t, w, h):
                play_sound(SNAP_SOUND)
            else:
                play_sound(CLICK_SOUND)
            check_puzzle_completion(w, h)
            _sync_free_tiles_to_state()
            update_action_buttons()
            redraw_board()
            return

    # First click: pick up an existing tile so it follows the pointer
    hit = find_tile_at(event.x, event.y)
    if hit is not None:
        push_undo()
        tiles.remove(hit)
        tiles.append(hit)
        selected_id = hit["id"]
        grab_backup = {"x": hit["x"], "y": hit["y"], "angle": hit["angle"]}
        moving_tile = True
        play_sound(CLICK_SOUND)
        update_action_buttons()
        redraw_board()
    elif selected_id is not None:
        selected_id = None
        moving_tile = False
        grab_backup = None
        update_action_buttons()
        redraw_board()


def on_root_motion(event):
    """Tracks cursor across both palette and board so spawned tiles glide immediately."""
    if not moving_tile or selected_id is None:
        return
    t = _get_tile(selected_id)
    if t is None:
        return
    w = max(300, canvas.winfo_width())
    h = max(300, canvas.winfo_height())
    cx = event.x_root - canvas.winfo_rootx()
    cy = event.y_root - canvas.winfo_rooty()
    t["x"] = max(28.0, min(w - 28.0, float(cx)))
    t["y"] = max(44.0, min(h - 24.0, float(cy)))
    redraw_board()


def on_canvas_right_click(event):
    global selected_id
    if moving_tile:
        cancel_grab()
        if undo_stack:
            undo_stack.pop()
            update_action_buttons()
        return

    hit = find_tile_at(event.x, event.y)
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
        rotate_selected(-30)
    elif delta < 0 or num == 5:
        rotate_selected(30)


def on_key_press(event):
    global last_escape_time
    ks = event.keysym.lower()
    if ks in ("r", "right", "up"):
        rotate_selected(30)
    elif ks in ("q", "left", "down"):
        rotate_selected(-30)
    elif ks in ("c", "d"):
        copy_selected()
    elif ks == "z":
        undo_last()
    elif ks in ("backspace", "delete"):
        delete_selected()
    elif ks == "space":
        if state["mode"] == "PUZZLE" and puzzle_solved:
            next_puzzle()
        else:
            rotate_selected(30)
    elif ks == "escape":
        if moving_tile:
            cancel_grab()
            if undo_stack:
                undo_stack.pop()
                update_action_buttons()
            return
        now = time.time()
        if now - last_escape_time < 1.2:
            quit_app()
        else:
            last_escape_time = now
            speak_text("Press Escape again to quit")


def _restore_free_tiles():
    global selected_id, moving_tile, grab_backup
    tiles.clear()
    moving_tile = False
    grab_backup = None
    for item in state.get("free_tiles", []):
        kind = item.get("kind", "hexagon")
        if kind in SHAPES:
            tid = _alloc_id()
            tiles.append({
                "id": tid,
                "kind": kind,
                "x": float(item.get("x", 420.0)),
                "y": float(item.get("y", 260.0)),
                "angle": int(item.get("angle", 0)) % 360,
            })
    selected_id = tiles[-1]["id"] if tiles else None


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

if state["mode"] == "FREE":
    _restore_free_tiles()
update_top_buttons()
update_action_buttons()
root.after(80, lambda: (draw_palette(), redraw_board()))
root.mainloop()
