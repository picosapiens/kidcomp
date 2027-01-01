#!/usr/bin/env python3
"""
kidsstory.py
Simplified Storybook Weaver-style application for low-spec systems.
"""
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

import copy
from datetime import datetime
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import tkinter as tk
import colorsys
import platform
import wave
from tkinter import messagebox, simpledialog
from PIL import Image, ImageOps, ImageTk

LOGIC_W, LOGIC_H = 750, 420
MIN_W, MIN_H = 1024, 600
MAX_RECORD_SECONDS = 30

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "story_assets")
MANIFEST_PATH = os.path.join(ASSETS_DIR, "manifest.json")
DRAWINGS_DIR = os.path.join(BASE_DIR, "drawings")
STORIES_DIR = os.path.join(BASE_DIR, "stories")
SESSION_PATH = os.path.join(STORIES_DIR, "last_session.json")


def default_page(bg_type="theme", bg_value="blank", props=None, text=""):
    return {
        "bg_type": bg_type,      # "theme" or "custom"
        "bg_value": bg_value,  # theme id or relative filename in story folder
        "props": props if props is not None else [],
        "text": text,
    }


STARTERS = [
    {
        "title": "Rocket in the Woods",
        "prompt": "A shiny rocket landed in the quiet woods! Who stepped out, and what happened next?",
        "page": default_page(
            "theme",
            "woods",
            [
                {"id": "rocket", "x": 455, "y": 245, "scale": 1.35, "flip": False},
                {"id": "bear", "x": 205, "y": 310, "scale": 1.15, "flip": False},
            ],
            "A shiny rocket landed in the woods.",
        ),
    },
    {
        "title": "Dragon at the Castle",
        "prompt": "A friendly green dragon visited the castle gate! What did the princess say?",
        "page": default_page(
            "theme",
            "castle",
            [
                {"id": "dragon", "x": 435, "y": 285, "scale": 1.35, "flip": True},
                {"id": "princess", "x": 225, "y": 315, "scale": 1.15, "flip": False},
            ],
            "A friendly green dragon visited the castle gate!",
        ),
    },
    {
        "title": "Deep Sea Treasure",
        "prompt": "A shiny treasure chest is hiding under the ocean! Who finds it?",
        "page": default_page(
            "theme",
            "ocean",
            [
                {"id": "chest", "x": 450, "y": 355, "scale": 1.15, "flip": False},
                {"id": "submarine", "x": 220, "y": 210, "scale": 1.2, "flip": False},
            ],
            "A shiny treasure chest is hiding under the ocean!",
        ),
    },
    {
        "title": "Blast Off to Space",
        "prompt": "A little astronaut found a glowing planet! Who lives there?",
        "page": default_page(
            "theme",
            "space",
            [
                {"id": "astronaut", "x": 230, "y": 290, "scale": 1.25, "flip": False},
                {"id": "alien", "x": 450, "y": 300, "scale": 1.2, "flip": True},
            ],
            "A little astronaut found a glowing planet!",
        ),
    },
]

SKIN_BASE_RGB = (250, 215, 160)  # #FAD7A0
SKIN_TONES = [
    (253, 235, 208),  # #FDEBD0 Fair
    (250, 215, 160),  # #FAD7A0 Warm Peach
    (224, 172, 105),  # #E0AC69 Golden Tan
    (165, 105, 79),   # #A5694F Medium Brown
    (110, 63, 42),    # #6E3F2A Deep Brown
]

# Paint variants for non-people stickers: (primary_rgb, secondary_shade_rgb)
PAINT_SWATCHES = [
    ((231, 76, 60), (192, 57, 43)),    # Red
    ((52, 152, 219), (41, 128, 185)),  # Blue
    ((46, 204, 113), (39, 174, 96)),   # Green
    ((155, 89, 182), (142, 68, 173)),  # Purple
    ((243, 156, 18), (211, 84, 0)),    # Gold / Orange
]

# Neutrals/details that should never be recolored on objects
PROTECTED_RGBS = {
    (28, 40, 51), (44, 62, 80), (0, 0, 0), (255, 255, 255),
    (255, 253, 247), (236, 240, 241), (189, 195, 199), (149, 165, 166),
    (133, 193, 233), (174, 214, 241), (214, 234, 248), (93, 173, 226),
}


def recolor_sticker_image(rgba_img, prop_id, color_idx, is_person=False):
    color_idx = int(color_idx) % 5
    if is_person:
        target_skin = SKIN_TONES[color_idx]
        if target_skin == SKIN_BASE_RGB:
            return rgba_img
        out = rgba_img.copy()
        px = out.load()
        w, h = out.size
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a > 0 and abs(r - SKIN_BASE_RGB[0]) <= 6 and abs(g - SKIN_BASE_RGB[1]) <= 6 and abs(b - SKIN_BASE_RGB[2]) <= 6:
                    px[x, y] = (target_skin[0], target_skin[1], target_skin[2], a)
        return out

    # Index 0 keeps the sticker's original generated colors
    if color_idx == 0:
        return rgba_img

    # Find the sticker's dominant non-protected body color
    counts = {}
    for r, g, b, a in rgba_img.getdata():
        if a > 200 and (r, g, b) not in PROTECTED_RGBS:
            counts[(r, g, b)] = counts.get((r, g, b), 0) + 1
    if not counts:
        return rgba_img

    primary_src = max(counts.items(), key=lambda kv: kv[1])[0]
    src_h, src_s, src_v = colorsys.rgb_to_hsv(
        primary_src[0] / 255.0, primary_src[1] / 255.0, primary_src[2] / 255.0
    )

    # Target hue & saturation from PAINT_SWATCHES
    new_pri = PAINT_SWATCHES[(color_idx - 1) % len(PAINT_SWATCHES)][0]
    dst_h, dst_s, _ = colorsys.rgb_to_hsv(
        new_pri[0] / 255.0, new_pri[1] / 255.0, new_pri[2] / 255.0
    )

    out = rgba_img.copy()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0 or (r, g, b) in PROTECTED_RGBS:
                continue
            ph, ps, pv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            # Match any pixel in the same color family (circular hue distance <= 0.09)
            hue_diff = min(abs(ph - src_h), 1.0 - abs(ph - src_h))
            if ps > 0.18 and hue_diff <= 0.09:
                # Preserve the original pixel's relative light/dark shading
                ratio = pv / max(0.01, src_v)
                new_v = max(0.15, min(1.0, 0.88 * ratio))
                nr, ng, nb = colorsys.hsv_to_rgb(dst_h, dst_s, new_v)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    return out



class KidsStoryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("KidStory")
        self.root.geometry("1024x600")
        self.root.configure(bg="#2B3A4A")
        self.root.attributes("-fullscreen", True)
        self.root.update_idletasks()
        sw = max(MIN_W, self.root.winfo_screenwidth())
        sh = max(MIN_H, self.root.winfo_screenheight())
        self.root.geometry(f"{sw}x{sh}+0+0")
        def keep_cursor_off_bottom(event):
            if event.y_root >= sh - 2:
                self.root.event_generate("<Motion>", warp=True, x=event.x_root, y=sh - 6)

        self.root.bind("<Motion>", keep_cursor_off_bottom, add="+")

        self.stage_w = int(sw * 0.73)
        self.stage_h = max(380, sh - 190)
        self._last_layout_size = (0, 0)

        self.manifest = self.load_manifest()
        self.img_cache = {}
        self.thumb_cache = {}
        self.prop_labels = {}
        self.prop_theme_map = {}
        for theme_id, info in self.manifest["themes"].items():
            for entry in info["props"]:
                pid, label = entry[0], entry[1]
                self.prop_labels[pid] = label
                self.prop_theme_map[pid] = theme_id

        self.advanced_mode = False
        self.speech_enabled = True
        self.active_prop_tab = "woods"
        self.tray_page = 0
        self.selected_prop_idx = None
        self.pending_prop_id = None
        self.drag_offset = None
        self._hover_after_id = None

        self.story_dir = None
        self.story_title = "My Story"
        self.pages = []
        self.page_idx = 0

        self.rec_proc = None
        self.play_proc = None
        self.speech_proc = None
        self.speech_gen = 0
        self.rec_seconds = 0
        self.rec_timer_id = None

        self.play_mode = False
        self.auto_advance = tk.BooleanVar(value=True)
        self.play_poll_id = None
        self.play_after_ids = []

        self.moving_prop = False
        self.undo_stack = []

        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_quit)
        self.resumed = self.resume_last_session()
        if not self.resumed:
            self.show_start_menu(silent=True)
        self.root.after(250, self.on_startup)

    def _run_modal(self, fn):
        try:
            return fn()
        finally:
            self.root.focus_force()

    def _make_dialog(self, title, w_ratio=0.78, h_ratio=0.78):
        dlg = tk.Toplevel(self.root)
        dlg.title(title)
        dlg.geometry(self._dialog_geometry(w_ratio, h_ratio))
        dlg.configure(bg="#2C3E50")
        dlg.transient(self.root)
        dlg.grab_set()

        return dlg

    # ---------- Asset & Audio Helpers ----------

    def load_manifest(self):
        if not os.path.exists(MANIFEST_PATH):
            messagebox.showerror(
                "Missing Assets",
                "story_assets/manifest.json was not found.\nRun build_story_assets.py first.",
            )
            sys.exit(1)
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f)

        if "theme_order" not in raw:
            raw["theme_order"] = list(raw.get("themes", {}).keys())
        if "sticker_tabs" not in raw:
            raw["sticker_tabs"] = list(raw["theme_order"])
        if "scenes" not in raw:
            raw["scenes"] = [
                {"id": tid, "name": raw["themes"][tid]["name"], "theme": tid}
                for tid in raw["theme_order"]
            ]
        self.scene_to_theme = {s["id"]: s["theme"] for s in raw["scenes"]}
        self.scene_names = {s["id"]: s["name"] for s in raw["scenes"]}
        self.person_prop_ids = set()
        for info in raw.get("themes", {}).values():
            for entry in info.get("props", []):
                is_pers = entry[3] if len(entry) > 3 else entry[0].startswith("ppl_")
                if is_pers:
                    self.person_prop_ids.add(entry[0])
        return raw


    def _spawn_tts_process(self, text, rate_wpm=145, pitch=55):
        system = platform.system()
        if system == "Linux":
            for cmd in ("espeak-ng", "espeak"):
                if shutil.which(cmd):
                    return subprocess.Popen(
                        [cmd, "-s", str(rate_wpm), "-p", str(pitch), text],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
        elif system == "Darwin":
            return subprocess.Popen(
                ["say", "-r", str(rate_wpm + 15), text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Windows":
            safe_text = text.replace("'", "''")
            ps_script = (
                "Add-Type -AssemblyName System.Speech; "
                "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.Rate = 0; "
                f"$s.Speak('{safe_text}')"
            )
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            return subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
            )
        return None

    def _kill_proc(self, proc):
        if proc is None:
            return
        try:
            if proc.poll() is None:
                if platform.system() == "Windows":
                    creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=creation_flags,
                    )
                else:
                    proc.terminate()
                    proc.wait(timeout=0.4)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def speak(self, text, on_done=None, force=False):
        self.stop_speech()
        if not force and not getattr(self, "speech_enabled", True):
            if on_done:
                self.root.after(400, on_done)
            return
        text = (text or "").strip()
        if not text:
            if on_done:
                on_done()
            return
        self.speech_gen += 1
        gen = self.speech_gen

        def worker():
            proc = None
            try:
                if gen != self.speech_gen:
                    return
                proc = self._spawn_tts_process(text)
                if gen != self.speech_gen:
                    self._kill_proc(proc)
                    return
                self.speech_proc = proc
                if proc is not None:
                    proc.wait()
                else:
                    time.sleep(max(0.5, len(text.split()) * 0.35))
            except Exception:
                pass
            finally:
                if self.speech_proc is proc:
                    self.speech_proc = None
                if on_done and gen == self.speech_gen:
                    self.root.after(0, on_done)

        threading.Thread(target=worker, daemon=True).start()

    def stop_speech(self):
        self.speech_gen += 1
        proc = self.speech_proc
        self.speech_proc = None
        self._kill_proc(proc)

    def _get_wav_duration_sec(self, wav_path):
        try:
            with wave.open(wav_path, "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                if rate > 0:
                    return frames / float(rate)
        except Exception:
            pass
        return 1.5

    def _start_wav_playback(self, wav_path):
        self.stop_audio_playback()
        system = platform.system()
        self.play_end_time = 0.0
        if system == "Linux":
            self.play_proc = subprocess.Popen(
                ["aplay", "-q", wav_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Darwin":
            self.play_proc = subprocess.Popen(
                ["afplay", wav_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Windows":
            import winsound
            winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            self.play_end_time = time.monotonic() + self._get_wav_duration_sec(wav_path)

    def _is_wav_playing(self):
        if self.play_proc is not None:
            return self.play_proc.poll() is None
        return getattr(self, "play_end_time", 0.0) > time.monotonic()

    def stop_audio_playback(self):
        if self.play_proc and self.play_proc.poll() is None:
            try:
                self.play_proc.terminate()
            except Exception:
                pass
        self.play_proc = None
        if getattr(self, "play_end_time", 0.0) > 0:
            self.play_end_time = 0.0
            if platform.system() == "Windows":
                try:
                    import winsound
                    winsound.PlaySound(None, 0)
                except Exception:
                    pass

    def _normalize_wav(self, wav_path, target_rms=7000, max_gain=35.0):
        import math
        import struct
        if not os.path.exists(wav_path) or os.path.getsize(wav_path) <= 1024:
            return
        try:
            with wave.open(wav_path, "rb") as wf:
                params = wf.getparams()
                if params.sampwidth != 2:
                    return
                raw = wf.readframes(params.nframes)
            count = len(raw) // 2
            if count == 0:
                return
            samples = struct.unpack(f"<{count}h", raw)

            mean_val = sum(samples) / float(count)
            centered = [s - mean_val for s in samples]

            rms = math.sqrt(sum(s * s for s in centered) / float(count))
            if rms < 12:
                return

            gain = min(max_gain, target_rms / float(rms))
            if gain <= 1.05:
                return

            knee = 24000.0
            headroom = 32500.0 - knee
            boosted = []
            for s in centered:
                v = s * gain
                av = abs(v)
                if av > knee:
                    sign = 1.0 if v >= 0 else -1.0
                    v = sign * (knee + headroom * math.tanh((av - knee) / headroom))
                boosted.append(int(max(-32768, min(32767, v))))

            out_raw = struct.pack(f"<{count}h", *boosted)
            with wave.open(wav_path, "wb") as wf:
                wf.setparams(params)
                wf.writeframes(out_raw)
        except Exception:
            pass

    def _is_recording_active(self):
        if self.rec_proc is not None and self.rec_proc.poll() is None:
            return True
        stop_ev = getattr(self, "rec_stop_event", None)
        return stop_ev is not None and not stop_ev.is_set()

    def stop_recording(self, update_ui=True):
        was_recording = self._is_recording_active()
        if self.rec_timer_id:
            self.root.after_cancel(self.rec_timer_id)
            self.rec_timer_id = None

        if self.rec_proc is not None and self.rec_proc.poll() is None:
            try:
                self.rec_proc.send_signal(signal.SIGINT)
                self.rec_proc.wait(timeout=1.5)
            except Exception:
                try:
                    self.rec_proc.terminate()
                except Exception:
                    pass
        self.rec_proc = None

        if getattr(self, "rec_stop_event", None) is not None:
            self.rec_stop_event.set()
            th = getattr(self, "rec_thread", None)
            if th and th.is_alive():
                th.join(timeout=1.5)
            self.rec_stop_event = None
            self.rec_thread = None

        if was_recording and self.pages:
            self._normalize_wav(self.get_page_wav_path())
        if update_ui:
            self.update_voice_controls()


    def stop_all_media(self):
        if getattr(self, "_hover_after_id", None):
            try:
                self.root.after_cancel(self._hover_after_id)
            except Exception:
                pass
            self._hover_after_id = None
        self.stop_recording(update_ui=False)
        self.stop_audio_playback()
        self.stop_speech()
        for aid in self.play_after_ids:
            try:
                self.root.after_cancel(aid)
            except Exception:
                pass
        self.play_after_ids.clear()
        if self.play_poll_id:
            try:
                self.root.after_cancel(self.play_poll_id)
            except Exception:
                pass
            self.play_poll_id = None

    def write_session_state(self):
        os.makedirs(STORIES_DIR, exist_ok=True)
        state = {
            "story_dir": self.story_dir or "",
            "page_idx": self.page_idx,
            "in_editor": bool(self.pages and (self.top_bar.winfo_ismapped() or self.play_mode)),
            "advanced_mode": bool(self.advanced_mode),
            "speech_enabled": bool(self.speech_enabled),
        }
        with open(SESSION_PATH, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)


    def resume_last_session(self):
        if not os.path.isfile(SESSION_PATH):
            return False
        try:
            with open(SESSION_PATH, "r", encoding="utf-8") as f:
                state = json.load(f)

            self.advanced_mode = bool(state.get("advanced_mode", False))
            if self.advanced_mode:
                self.mode_btn.config(text="Advanced Mode", bg="#D35400")
            else:
                self.mode_btn.config(text="Simple Mode", bg="#8E44AD")
            self.sync_title_widget()

            self.speech_enabled = bool(state.get("speech_enabled", True))
            self.update_speech_button()

            folder = state.get("story_dir", "")
            sjson = os.path.join(folder, "story.json")
            if not os.path.isfile(sjson):
                return False
            with open(sjson, "r", encoding="utf-8") as f:
                meta = json.load(f)
            self.story_dir = folder
            self.story_title = meta.get("title", "My Story")
            self.pages = meta.get("pages") or [default_page("theme", "blank")]
            self.page_idx = max(0, min(len(self.pages) - 1, int(state.get("page_idx", 0))))
            if state.get("in_editor", True):
                self.show_editor()
                self.load_page_to_ui()
                return True
        except Exception:
            pass
        return False



    def on_startup(self):
        self.root.focus_force()
        if getattr(self, "resumed", False):
            self.speak(
                f"Welcome back to {self.story_title}, page {self.page_idx + 1}! "
            )
        else:
            self.speak(
                "Welcome to Story Writer! Choose Blank Page to start from scratch, "
                "My Drawing to use one of your paintings, "
                "or pick one of the Story Starters below."
            )

    def get_bg_photo(self, page, width=None, height=None):
        width = self.stage_w if width is None else width
        height = self.stage_h if height is None else height
        bg_type = page.get("bg_type", "theme")
        bg_val = page.get("bg_value", "blank")
        key = ("bg", bg_type, bg_val, width, height)
        if key in self.img_cache:
            return self.img_cache[key]

        if bg_type == "custom" and self.story_dir:
            path = os.path.join(self.story_dir, bg_val)
        else:
            path = os.path.join(ASSETS_DIR, "backgrounds", f"{bg_val}.png")

        if not os.path.exists(path):
            img = Image.new("RGB", (width, height), "#FFFDF7")
        else:
            img = Image.open(path).convert("RGB")
            if img.size != (width, height):
                img = img.resize((width, height), Image.Resampling.LANCZOS)

        photo = ImageTk.PhotoImage(img)
        self.img_cache[key] = photo
        return photo

    def get_prop_photo(self, prop_id, scale=1.0, flip=False, color_idx=0):
        scale = round(max(0.5, min(3.0, scale)), 2)
        color_idx = int(color_idx) % 5
        key = ("prop", prop_id, scale, bool(flip), color_idx)
        if key in self.img_cache:
            return self.img_cache[key]

        path = os.path.join(ASSETS_DIR, "props", f"{prop_id}.png")
        if not os.path.exists(path):
            img = Image.new("RGBA", (96, 96), (255, 0, 0, 128))
        else:
            img = Image.open(path).convert("RGBA")
            img = recolor_sticker_image(img, prop_id, color_idx, is_person=(prop_id in self.person_prop_ids))
            if flip:
                img = ImageOps.mirror(img)
            if scale != 1.0:
                nw = max(24, int(img.width * scale))
                nh = max(24, int(img.height * scale))
                img = img.resize((nw, nh), Image.Resampling.LANCZOS)

        photo = ImageTk.PhotoImage(img)
        self.img_cache[key] = photo
        return photo

    def get_icon_thumb(self, path, size=(64, 44)):
        key = ("thumb", path, size)
        if key in self.thumb_cache:
            return self.thumb_cache[key]
        img = Image.open(path).convert("RGBA")
        img.thumbnail(size, Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        self.thumb_cache[key] = photo
        return photo

    def get_scene_button_icon(self, size=(48, 32)):
        key = ("scene_icon", size)
        if key in self.thumb_cache:
            return self.thumb_cache[key]
        from PIL import ImageDraw
        w, h = size
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Warm wooden picture-frame border & sky
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=5, fill="#85C1E9", outline="#FFFDF7", width=2)
        # Sun & fluffy cloud
        d.ellipse([6, 4, 15, 13], fill="#F7DC6F")
        d.ellipse([24, 5, 40, 12], fill="#FFFFFF")
        # Distant mountain & rolling green hill
        d.polygon([(14, h - 6), (27, 11), (40, h - 6)], fill="#5D6D7E")
        d.polygon([(23, 16), (27, 11), (31, 16)], fill="#FFFFFF")
        d.chord([-6, h - 16, w + 6, h + 8], 180, 360, fill="#2ECC71")
        photo = ImageTk.PhotoImage(img)
        self.thumb_cache[key] = photo
        return photo

    def get_blank_page_icon(self, size=(68, 68)):
        key = ("blank_page_icon", size)
        if key in self.thumb_cache:
            return self.thumb_cache[key]
        from PIL import ImageDraw
        w, h = size
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Crisp white storybook page with folded corner & ruling lines
        d.polygon(
            [(10, 6), (46, 6), (58, 18), (58, 62), (10, 62)],
            fill="#FFFDF7",
            outline="#1C2833",
        )
        d.polygon([(46, 6), (46, 18), (58, 18)], fill="#D5D8DC", outline="#1C2833")
        for ly in (26, 36, 46):
            d.line([(18, ly), (48, ly)], fill="#AED6F1", width=2)
        # Yellow pencil angled across bottom-right
        d.line([(36, 54), (58, 32)], fill="#F1C40F", width=6)
        d.polygon([(32, 58), (35, 51), (39, 55)], fill="#FAD7A0", outline="#1C2833")
        d.ellipse([56, 29, 62, 35], fill="#EC7063", outline="#1C2833", width=1)
        photo = ImageTk.PhotoImage(img)
        self.thumb_cache[key] = photo
        return photo

    def get_kidpaint_icon(self, size=(68, 68)):
        key = ("kidpaint_icon", size)
        if key in self.thumb_cache:
            return self.thumb_cache[key]
        from PIL import ImageDraw
        w, h = size
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Wooden artist palette with thumb hole
        d.ellipse([6, 12, 60, 58], fill="#F5CBA7", outline="#1C2833", width=3)
        d.ellipse([16, 38, 25, 47], fill="#2980B9", outline="#1C2833", width=2)
        # Bright paint dabs (Red, Yellow, Green, Purple)
        for px, py, col in [
            (22, 23, "#E74C3C"),
            (35, 19, "#F1C40F"),
            (47, 25, "#2ECC71"),
            (48, 39, "#9B59B6"),
        ]:
            d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=col, outline="#1C2833", width=1)
        # Angled paintbrush across palette
        d.line([(30, 56), (58, 16)], fill="#7E5109", width=5)
        d.polygon([(54, 18), (64, 8), (61, 22)], fill="#E67E22", outline="#1C2833")
        photo = ImageTk.PhotoImage(img)
        self.thumb_cache[key] = photo
        return photo

    def get_saved_stories_icon(self, size=(36, 32)):
        key = ("saved_stories_icon", size)
        if key in self.thumb_cache:
            return self.thumb_cache[key]
        from PIL import ImageDraw
        w, h = size
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Hardcover purple-and-gold open storybook
        d.rounded_rectangle([2, 6, w - 3, h - 3], radius=3, fill="#F39C12", outline="#1C2833", width=2)
        # Left & right curved cream book pages
        mid = w // 2
        d.polygon([(5, 6), (mid, 8), (mid, h - 5), (5, h - 7)], fill="#FFFDF7", outline="#1C2833")
        d.polygon([(w - 6, 6), (mid, 8), (mid, h - 5), (w - 6, h - 7)], fill="#FEF9E7", outline="#1C2833")
        # Mini story lines & red bookmark ribbon
        for ly in (12, 17, 22):
            d.line([(8, ly), (mid - 3, ly + 1)], fill="#85C1E9", width=1)
            d.line([(mid + 3, ly + 1), (w - 9, ly)], fill="#85C1E9", width=1)
        d.polygon([(mid + 2, 7), (mid + 6, 7), (mid + 6, 17), (mid + 4, 14), (mid + 2, 17)], fill="#E74C3C")
        photo = ImageTk.PhotoImage(img)
        self.thumb_cache[key] = photo
        return photo

    def get_play_story_icon(self, size=(28, 28)):
        key = ("play_story_icon", size)
        if key in self.thumb_cache:
            return self.thumb_cache[key]
        from PIL import ImageDraw
        w, h = size
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Bright emerald circle badge with bold white play triangle
        d.ellipse([1, 1, w - 2, h - 2], fill="#27AE60", outline="#FFFDF7", width=2)
        d.polygon(
            [(10, 7), (22, h // 2), (10, h - 7)],
            fill="#FFFDF7",
            outline="#1E8449",
        )
        photo = ImageTk.PhotoImage(img)
        self.thumb_cache[key] = photo
        return photo

    def _bind_hover_speech(self, widget, text, delay_ms=260):
        def _maybe_speak():
            try:
                if widget.winfo_exists() and str(widget.cget("state")) != "disabled":
                    self.speak(text)
            except Exception:
                pass

        def on_enter(_event):
            if getattr(self, "_hover_after_id", None):
                try:
                    self.root.after_cancel(self._hover_after_id)
                except Exception:
                    pass
                self._hover_after_id = None
            try:
                if str(widget.cget("state")) == "disabled":
                    return
            except Exception:
                return
            self._hover_after_id = self.root.after(delay_ms, _maybe_speak)

        def on_leave(_event):
            if getattr(self, "_hover_after_id", None):
                try:
                    self.root.after_cancel(self._hover_after_id)
                except Exception:
                    pass
                self._hover_after_id = None

        widget.bind("<Enter>", on_enter, add="+")
        widget.bind("<Leave>", on_leave, add="+")

    # ---------- UI Construction ----------

    def show_editor(self):
        self.start_frame.pack_forget()
        self.play_frame.pack_forget()
        self.top_bar.pack(side="top", fill="x")
        self.editor_frame.pack(fill="both", expand=True)
        self.root.update_idletasks()
        self.sync_stage_size()

    def show_start_menu(self, silent=False):
        if self.pages:
            self.sync_ui_to_page_data()
        self.stop_all_media()
        self.play_mode = False

        self.top_bar.pack_forget()
        self.editor_frame.pack_forget()
        self.play_frame.pack_forget()

        for w in self.start_frame.winfo_children():
            w.destroy()
        self.start_frame.pack(fill="both", expand=True)

        # Header Strip
        hdr = tk.Frame(self.start_frame, bg="#17202A", height=64)
        hdr.pack(side="top", fill="x")
        hdr.pack_propagate(False)

        tk.Label(
            hdr,
            text="KidStory — Choose How to Begin",
            bg="#17202A",
            fg="#F7DC6F",
            font=("Sans", 20, "bold"),
        ).pack(side="left", padx=20, pady=12)

        tk.Button(
            hdr,
            text="Quit",
            font=("Sans", 12, "bold"),
            bg="#C0392B",
            fg="white",
            bd=0,
            padx=16,
            pady=8,
            takefocus=0,
            cursor="hand2",
            command=self.on_quit,
        ).pack(side="right", padx=16, pady=10)

        saved_icon = self.get_saved_stories_icon(size=(36, 32))
        saved_btn = tk.Button(
            hdr,
            text="My Saved Stories",
            image=saved_icon,
            compound="left",
            font=("Sans", 12, "bold"),
            bg="#8E44AD",
            fg="white",
            activebackground="#9B59B6",
            bd=0,
            padx=14,
            pady=6,
            takefocus=0,
            cursor="hand2",
            command=self.open_load_story_dialog,
        )
        saved_btn.image = saved_icon
        saved_btn.pack(side="right", padx=6, pady=10)
        self._bind_hover_speech(
            saved_btn,
            "My Saved Stories. Open a story you made earlier.",
        )

        # Top Big Action Cards: Blank Page vs My KidPaint Drawing
        top_row = tk.Frame(self.start_frame, bg="#1F2D3D")
        top_row.pack(fill="x", padx=24, pady=(16, 10))

        blank_icon = self.get_blank_page_icon(size=(68, 68))
        blank_btn = tk.Button(
            top_row,
            text="Blank Page\nStart with an empty page and build your own scene",
            image=blank_icon,
            compound="left",
            anchor="w",
            justify="left",
            font=("Sans", 13, "bold"),
            bg="#27AE60",
            fg="white",
            activebackground="#2ECC71",
            padx=14,
            pady=8,
            bd=0,
            takefocus=0,
            cursor="hand2",
            command=lambda: self.new_blank_story(silent=False),
        )
        blank_btn.image = blank_icon
        blank_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self._bind_hover_speech(
            blank_btn,
            "Blank Page. Start with an empty page and build your own scene.",
        )

        paint_icon = self.get_kidpaint_icon(size=(68, 68))
        paint_btn = tk.Button(
            top_row,
            text="My Drawing\nUse one of the pictures you painted as the background",
            image=paint_icon,
            compound="left",
            anchor="w",
            justify="left",
            font=("Sans", 13, "bold"),
            bg="#2980B9",
            fg="white",
            activebackground="#3498DB",
            padx=14,
            pady=8,
            bd=0,
            takefocus=0,
            cursor="hand2",
            command=self.open_kidspaint_gallery,
        )
        paint_btn.image = paint_icon
        paint_btn.pack(side="left", fill="x", expand=True, padx=(10, 0))
        self._bind_hover_speech(
            paint_btn,
            "My Drawing. Use one of the pictures you painted as the background.",
        )

        # Story Starters Section (paginated 2x2 grid; expansion starters appear on Page 2+)
        all_starters = list(STARTERS) + list(self.manifest.get("starters", []))
        per_page = 4
        total_spages = max(1, (len(all_starters) + per_page - 1) // per_page)
        self.starter_page = max(0, min(total_spages - 1, getattr(self, "starter_page", 0)))

        st_hdr = tk.Frame(self.start_frame, bg="#1F2D3D")
        st_hdr.pack(fill="x", padx=26, pady=(6, 4))

        tk.Label(
            st_hdr,
            text="Or Pick a Story Starter:",
            bg="#1F2D3D",
            fg="#ECF0F1",
            font=("Sans", 15, "bold"),
        ).pack(side="left")

        grid = tk.Frame(self.start_frame, bg="#1F2D3D")
        grid.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        def render_starters(p_idx):
            self.starter_page = max(0, min(total_spages - 1, p_idx))
            for w in grid.winfo_children():
                w.destroy()

            chunk = all_starters[self.starter_page * per_page : (self.starter_page + 1) * per_page]
            for idx, st in enumerate(chunk):
                r, c = divmod(idx, 2)
                bg_id = st["page"]["bg_value"]
                bg_path = os.path.join(ASSETS_DIR, "backgrounds", f"{bg_id}.png")
                thumb = self.get_icon_thumb(bg_path, size=(155, 104))

                card = tk.Button(
                    grid,
                    text=f"{st['title']}\n\n{st['page']['text']}",
                    image=thumb,
                    compound="left",
                    anchor="w",
                    justify="left",
                    wraplength=280,
                    font=("Sans", 12, "bold"),
                    bg="#ECF0F1",
                    fg="#1C2833",
                    activebackground="#F9E79F",
                    padx=12,
                    pady=10,
                    bd=0,
                    takefocus=0,
                    cursor="hand2",
                    command=lambda s=st: self.start_from_starter(s),
                )
                card.image = thumb
                card.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")
                self._bind_hover_speech(
                    card,
                    f"{st['title']}. {st['page']['text']}",
                )

            grid.columnconfigure(0, weight=1)
            grid.columnconfigure(1, weight=1)
            grid.rowconfigure(0, weight=1)
            grid.rowconfigure(1, weight=1)

            if total_spages > 1:
                st_page_lbl.config(text=f"Page {self.starter_page + 1} / {total_spages}")
                st_prev_btn.config(
                    state="normal" if self.starter_page > 0 else "disabled",
                    bg="#E67E22" if self.starter_page > 0 else "#566573",
                )
                st_next_btn.config(
                    state="normal" if self.starter_page < total_spages - 1 else "disabled",
                    bg="#E67E22" if self.starter_page < total_spages - 1 else "#566573",
                )

        if total_spages > 1:
            st_next_btn = tk.Button(
                st_hdr,
                text="More Starters ▶",
                font=("Sans", 11, "bold"),
                bg="#E67E22",
                fg="white",
                bd=0,
                padx=12,
                pady=4,
                takefocus=0,
                cursor="hand2",
                command=lambda: render_starters(self.starter_page + 1),
            )
            st_next_btn.pack(side="right", padx=(4, 2))

            st_page_lbl = tk.Label(
                st_hdr,
                text="",
                bg="#1F2D3D",
                fg="#F7DC6F",
                font=("Sans", 11, "bold"),
            )
            st_page_lbl.pack(side="right", padx=8)

            st_prev_btn = tk.Button(
                st_hdr,
                text="◀ Prev",
                font=("Sans", 11, "bold"),
                bg="#E67E22",
                fg="white",
                bd=0,
                padx=12,
                pady=4,
                takefocus=0,
                cursor="hand2",
                command=lambda: render_starters(self.starter_page - 1),
            )
            st_prev_btn.pack(side="right", padx=2)

        render_starters(self.starter_page)

        if not silent:
            self.speak(
                "Choose Blank Page, My Kid Paint Drawing, or pick a Story Starter."
            )
        self.schedule_autosave()


    def build_ui(self):
        sw = max(MIN_W, self.root.winfo_screenwidth())

        # Top Navigation Bar
        self.top_bar = tk.Frame(self.root, bg="#1F2D3D", height=54)
        self.top_bar.pack(side="top", fill="x")
        self.top_bar.pack_propagate(False)

        btn_cfg = {
            "font": ("Sans", 11, "bold"),
            "bd": 0,
            "relief": "flat",
            "padx": 10,
            "pady": 6,
            "takefocus": 0,
            "cursor": "hand2",
        }

        home_btn = tk.Button(
            self.top_bar, text="🏠 Home", bg="#3498DB", fg="white",
            font=("Sans", 13, "bold"), bd=0, relief="flat",
            padx=14, pady=7, takefocus=0, cursor="hand2",
            command=self.show_start_menu,
        )
        home_btn.pack(side="left", padx=(8, 6), pady=6)
        self._bind_hover_speech(
            home_btn,
            "Home. Go back to the start menu.",
        )

        self.undo_btn = tk.Button(
            self.top_bar, text="↶ Undo", bg="#E67E22", fg="white",
            state="disabled", command=self.undo_action, **btn_cfg
        )
        self.undo_btn.pack(side="left", padx=4, pady=8)
        self._bind_hover_speech(
            self.undo_btn,
            "Undo last change.",
        )

        # Page navigation cluster
        nav_frame = tk.Frame(self.top_bar, bg="#1F2D3D")
        nav_frame.pack(side="left", padx=14)

        self.prev_btn = tk.Button(
            nav_frame, text="< Prev", bg="#5D6D7E", fg="white",
            command=self.prev_page, **btn_cfg
        )
        self.prev_btn.pack(side="left", padx=3)
        self._bind_hover_speech(self.prev_btn, "Page back.")

        self.page_lbl = tk.Label(
            nav_frame, text="Page 1 / 1", bg="#1F2D3D", fg="#F7DC6F",
            font=("Sans", 12, "bold"), width=10
        )
        self.page_lbl.pack(side="left", padx=4)

        self.next_btn = tk.Button(
            nav_frame, text="Next >", bg="#5D6D7E", fg="white",
            command=self.next_page, **btn_cfg
        )
        self.next_btn.pack(side="left", padx=3)
        self._bind_hover_speech(self.next_btn, "Page forward.")

        add_page_btn = tk.Button(
            nav_frame, text="+ Page", bg="#16A085", fg="white",
            command=self.add_page, **btn_cfg
        )
        add_page_btn.pack(side="left", padx=4)
        self._bind_hover_speech(add_page_btn, "New page.")

        # Right side buttons: Play Story, Mode, Help, Quit
        tk.Button(
            self.top_bar, text="Quit", bg="#C0392B", fg="white",
            command=self.on_quit, **btn_cfg
        ).pack(side="right", padx=(4, 8), pady=8)

        self.mode_btn = tk.Button(
            self.top_bar, text="Simple Mode", bg="#8E44AD", fg="white",
            command=self.toggle_mode, **btn_cfg
        )
        self.mode_btn.pack(side="right", padx=4, pady=8)

        self.speech_btn = tk.Button(
            self.top_bar, text="🔊 Speech On", bg="#16A085", fg="white",
            command=self.toggle_speech, **btn_cfg
        )
        self.speech_btn.pack(side="right", padx=4, pady=8)

        play_icon = self.get_play_story_icon(size=(28, 28))
        play_btn = tk.Button(
            self.top_bar,
            text=" Play Story",
            image=play_icon,
            compound="left",
            font=("Sans", 13, "bold"),
            bg="#E67E22",
            fg="white",
            activebackground="#F39C12",
            activeforeground="white",
            bd=2,
            relief="raised",
            padx=14,
            pady=5,
            takefocus=0,
            cursor="hand2",
            command=self.enter_play_mode,
        )
        play_btn.image = play_icon
        play_btn.pack(side="right", padx=8, pady=6)
        self._bind_hover_speech(
            play_btn,
            "Play Story.",
        )

        # Main Editor Container
        self.editor_frame = tk.Frame(self.root, bg="#2B3A4A")
        self.editor_frame.pack(fill="both", expand=True)
        self.editor_frame.bind("<Configure>", self.on_editor_resize)

        # Right Column (~25% of screen width, bounded vertically)
        right_w = max(250, int(sw * 0.25))
        self.right_col = tk.Frame(self.editor_frame, bg="#ECF0F1", width=right_w)
        self.right_col.pack(side="right", fill="y", padx=(3, 6), pady=6)
        self.right_col.pack_propagate(False)

        # Left Column (takes all remaining ~75% width)
        self.left_col = tk.Frame(self.editor_frame, bg="#2B3A4A")
        self.left_col.pack(side="left", fill="both", expand=True, padx=(6, 3), pady=6)

        # Pack bottom controls FIRST so they are guaranteed visible on 600px+ screens
        self.tray_frame = tk.Frame(self.left_col, bg="#1F2D3D", height=76)
        self.tray_frame.pack(side="bottom", fill="x")
        self.tray_frame.pack_propagate(False)

        self.adv_tab_bar = tk.Frame(self.left_col, bg="#2B3A4A", height=28)

        self.prop_bar = tk.Frame(self.left_col, bg="#34495E", height=34)
        self.prop_bar.pack(side="bottom", fill="x", pady=(3, 2))
        self.prop_bar.pack_propagate(False)

        pbtn_cfg = {
            "font": ("Sans", 9, "bold"),
            "bd": 0,
            "padx": 6,
            "pady": 2,
            "takefocus": 0,
            "cursor": "hand2",
        }
        self.prop_action_btns = []
        for label, cmd, col, cue in [
            ("➕ Bigger", lambda: self.modify_selected_prop(scale_delta=0.18), "#2980B9", "Make bigger."),
            ("➖ Smaller", lambda: self.modify_selected_prop(scale_delta=-0.18), "#2980B9", "Make smaller."),
            ("◐ Color", lambda: self.modify_selected_prop(cycle_color=True), "#D35400", "Change color."),
            ("⇄ Flip", lambda: self.modify_selected_prop(flip=True), "#16A085", "Flip around."),
            ("⬆ Front", lambda: self.modify_selected_prop(bring_front=True), "#8E44AD", "Bring to front."),
            ("✖ Remove", self.delete_selected_prop, "#C0392B", "Remove sticker."),
        ]:
            b = tk.Button(self.prop_bar, text=label, bg=col, fg="white", command=cmd, **pbtn_cfg)
            b.pack(side="right", padx=2, pady=3)
            self._bind_hover_speech(b, cue)
            self.prop_action_btns.append(b)

        # Stage Canvas fills remaining top-left area
        self.stage_canvas = tk.Canvas(
            self.left_col, width=self.stage_w, height=self.stage_h,
            bg="#FFFDF7", highlightthickness=2, highlightbackground="#1F2D3D"
        )
        self.stage_canvas.pack(side="top", fill="both", expand=True)
        self.stage_canvas.bind("<Button-1>", self.on_stage_press)
        self.stage_canvas.bind("<Motion>", self.on_stage_motion)
        self.stage_canvas.bind("<Configure>", self.on_stage_resize)
        self.stage_canvas.bind("<Button-3>", self.on_stage_right_click)
        self.root.bind("<Escape>", self.cancel_placement)

        # Story Title Strip (editable in Advanced Mode)
        title_box = tk.Frame(self.right_col, bg="#34495E")
        title_box.pack(side="top", fill="x", padx=5, pady=(5, 2))

        tk.Label(
            title_box, text="Title:", bg="#34495E", fg="#F7DC6F",
            font=("Sans", 10, "bold")
        ).pack(side="left", padx=(6, 4), pady=4)

        self.title_var = tk.StringVar(value=self.story_title)
        self.title_entry = tk.Entry(
            title_box,
            textvariable=self.title_var,
            font=("Sans", 11, "bold"),
            bg="#FFFFFF",
            fg="#1C2833",
            disabledbackground="#34495E",
            disabledforeground="#ECF0F1",
            bd=0,
            state="disabled",
        )
        self.title_entry.pack(side="left", fill="x", expand=True, padx=(0, 6), pady=4)
        self.title_entry.bind("<KeyRelease>", self.on_title_changed)


        # Voice Section (2x2 button grid inside right_col)
        voice_box = tk.Frame(self.right_col, bg="#D6EAF8", bd=2, relief="groove")
        voice_box.pack(side="top", fill="x", padx=5, pady=(5, 4))

        tk.Label(
            voice_box, text="My Voice Narration", bg="#D6EAF8", fg="#1B4F72",
            font=("Sans", 11, "bold")
        ).pack(side="top", pady=(4, 1))

        self.voice_status_lbl = tk.Label(
            voice_box, text="No voice recording yet",
            bg="#D6EAF8", fg="#2C3E50", font=("Sans", 9), wraplength=right_w - 24
        )
        self.voice_status_lbl.pack(side="top", pady=(0, 4))

        vbtn_grid = tk.Frame(voice_box, bg="#D6EAF8")
        vbtn_grid.pack(side="top", fill="x", padx=6, pady=(0, 6))
        vbtn_grid.columnconfigure(0, weight=1)
        vbtn_grid.columnconfigure(1, weight=1)

        vcfg = {
            "font": ("Sans", 10, "bold"),
            "bd": 0,
            "pady": 5,
            "takefocus": 0,
            "cursor": "hand2",
        }
        self.rec_btn = tk.Button(
            vbtn_grid, text="● Record", bg="#E74C3C", fg="white",
            command=self.start_recording, **vcfg
        )
        self.rec_btn.grid(row=0, column=0, padx=2, pady=2, sticky="ew")

        self.stop_voice_btn = tk.Button(
            vbtn_grid, text="■ Stop", bg="#7F8C8D", fg="white",
            command=self.stop_voice_or_play, **vcfg
        )
        self.stop_voice_btn.grid(row=0, column=1, padx=2, pady=2, sticky="ew")

        self.play_voice_btn = tk.Button(
            vbtn_grid, text="▶ Listen", bg="#27AE60", fg="white",
            command=self.play_current_voice, **vcfg
        )
        self.play_voice_btn.grid(row=1, column=0, padx=2, pady=2, sticky="ew")

        self.del_voice_btn = tk.Button(
            vbtn_grid, text="Clear", bg="#95A5A6", fg="white",
            command=self.delete_current_voice, **vcfg
        )
        self.del_voice_btn.grid(row=1, column=1, padx=2, pady=2, sticky="ew")

        # Story Words Section
        text_hdr = tk.Frame(self.right_col, bg="#ECF0F1")
        text_hdr.pack(side="top", fill="x", padx=6, pady=(2, 2))

        tk.Label(
            text_hdr, text="Story Words", bg="#ECF0F1", fg="#2C3E50",
            font=("Sans", 11, "bold")
        ).pack(side="left")

        tk.Button(
            text_hdr, text="Read", bg="#3498DB", fg="white",
            font=("Sans", 9, "bold"), bd=0, padx=8, pady=2, takefocus=0,
            command=self.preview_read_text
        ).pack(side="right")

        text_wrap = tk.Frame(self.right_col, bg="#BDC3C7", bd=1)
        text_wrap.pack(side="top", fill="both", expand=True, padx=5, pady=(0, 5))

        self.story_text = tk.Text(
            text_wrap,
            font=("Sans", 15),
            wrap="word",
            bg="#FFFFFF",
            fg="#1C2833",
            padx=8,
            pady=8,
            bd=0,
            undo=True,
        )
        self.story_text.pack(fill="both", expand=True)

        # Play Mode & Start Menu Overlay Frames
        self.play_frame = tk.Frame(self.root, bg="#1B2631")
        self.start_frame = tk.Frame(self.root, bg="#1F2D3D")

        self.autosave_after_id = None
        self.story_text.bind("<KeyRelease>", self.schedule_autosave)

    def schedule_autosave(self, _event=None):
        if self.autosave_after_id:
            self.root.after_cancel(self.autosave_after_id)
        self.autosave_after_id = self.root.after(3000, lambda: self.save_current_story(silent=True))

    def save_current_story(self, silent=True):
        if getattr(self, "autosave_after_id", None):
            try:
                self.root.after_cancel(self.autosave_after_id)
            except Exception:
                pass
            self.autosave_after_id = None

        if not self.pages:
            return
        self.sync_ui_to_page_data()
        if not self.story_dir:
            self.story_dir = self.create_story_folder(self.story_title)

        data = {
            "title": self.story_title,
            "updated": datetime.now().isoformat(timespec="seconds"),
            "pages": self.pages,
        }
        with open(os.path.join(self.story_dir, "story.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        # Update composite thumbnail of page 1 for the My Stories shelf
        try:
            p0 = self.pages[0]
            if p0.get("bg_type") == "custom":
                bgp = os.path.join(self.story_dir, p0["bg_value"])
            else:
                bgp = os.path.join(ASSETS_DIR, "backgrounds", f"{p0.get('bg_value', 'blank')}.png")
            thumb = Image.open(bgp).convert("RGBA").resize((LOGIC_W, LOGIC_H), Image.Resampling.LANCZOS)
            for item in p0.get("props", []):
                pp = os.path.join(ASSETS_DIR, "props", f"{item['id']}.png")
                if os.path.exists(pp):
                    pimg = Image.open(pp).convert("RGBA")
                    pimg = recolor_sticker_image(pimg, item["id"], item.get("color_idx", 0), is_person=(item["id"] in self.person_prop_ids))
                    if item.get("flip"):
                        pimg = ImageOps.mirror(pimg)
                    sc = item.get("scale", 1.0)
                    pimg = pimg.resize((max(16, int(pimg.width * sc)), max(16, int(pimg.height * sc))))
                    px = int(item["x"] - pimg.width // 2)
                    py = int(item["y"] - pimg.height // 2)
                    thumb.alpha_composite(pimg, (px, py))
            thumb = thumb.convert("RGB").resize((220, 146), Image.Resampling.LANCZOS)
            thumb.save(os.path.join(self.story_dir, "thumb.png"))
        except Exception:
            pass

        self.write_session_state()


    def sync_stage_size(self):
        bw = int(self.stage_canvas.cget("highlightthickness")) * 2
        cw = max(300, self.stage_canvas.winfo_width() - bw)
        ch = max(220, self.stage_canvas.winfo_height() - bw)
        if (cw, ch) != (self.stage_w, self.stage_h):
            self.stage_w, self.stage_h = cw, ch
            if self.pages:
                self.render_stage()

    def sync_title_widget(self):
        if hasattr(self, "title_var"):
            self.title_var.set(self.story_title)
        if hasattr(self, "title_entry"):
            self.title_entry.config(state="normal" if self.advanced_mode else "disabled")

    def on_title_changed(self, _event=None):
        new_title = self.title_var.get().strip()
        self.story_title = new_title if new_title else "My Story"
        self.schedule_autosave()

    def on_stage_resize(self, event):
        bw = int(self.stage_canvas.cget("highlightthickness")) * 2
        cw = max(300, event.width - bw)
        ch = max(220, event.height - bw)
        if (cw, ch) != (self.stage_w, self.stage_h):
            self.stage_w, self.stage_h = cw, ch
            if self.pages:
                self.render_stage()

    def on_editor_resize(self, event):
        if event.width < 400 or event.height < 300:
            return
        if (event.width, event.height) == self._last_layout_size:
            return
        self._last_layout_size = (event.width, event.height)

        right_w = max(250, int(event.width * 0.25))
        self.right_col.config(width=right_w)
        self.voice_status_lbl.config(wraplength=right_w - 24)
        self.root.after_idle(self.sync_stage_size)


    def stage_scale_factor(self, target_w=None, target_h=None):
        tw = self.stage_w if target_w is None else target_w
        th = self.stage_h if target_h is None else target_h
        return min(tw / LOGIC_W, th / LOGIC_H)

    def to_canvas_xy(self, lx, ly, target_w=None, target_h=None):
        tw = self.stage_w if target_w is None else target_w
        th = self.stage_h if target_h is None else target_h
        return int(lx * (tw / LOGIC_W)), int(ly * (th / LOGIC_H))

    def to_logic_xy(self, cx, cy):
        return (
            max(20, min(LOGIC_W - 20, int(cx * (LOGIC_W / max(1, self.stage_w))))),
            max(20, min(LOGIC_H - 6, int(cy * (LOGIC_H / max(1, self.stage_h))))),
        )

    def play_uh_oh(self):
        if not getattr(self, "speech_enabled", True):
            return
        self.stop_speech()
        if platform.system() == "Linux" and shutil.which("espeak-ng"):
            try:
                self.speech_proc = subprocess.Popen(
                    ["espeak-ng", "-v", "en-us+f3", "-s", "195", "-p", "65", "[['?V:?oU]]"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return
            except Exception:
                pass
        self.speak("Uh oh!")

    def push_undo(self):
        if not self.pages:
            return
        snap = copy.deepcopy(self.pages[self.page_idx])
        self.undo_stack.append(snap)
        if len(self.undo_stack) > 25:
            self.undo_stack.pop(0)
        if hasattr(self, "undo_btn"):
            self.undo_btn.config(state="normal")

    def undo_action(self):
        if not self.undo_stack:
            return
        self.pages[self.page_idx] = self.undo_stack.pop()
        self.selected_prop_idx = None
        self.moving_prop = False
        if hasattr(self, "undo_btn"):
            self.undo_btn.config(state="normal" if self.undo_stack else "disabled")
        self.render_stage()
        self.refresh_tray()
        self.play_uh_oh()
        self.schedule_autosave()


    # ---------- Story & Page Management ----------

    def create_story_folder(self, title):
        slug = "".join(c.lower() if c.isalnum() else "_" for c in title).strip("_") or "story"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder = os.path.join(STORIES_DIR, f"{slug}_{stamp}")
        os.makedirs(folder, exist_ok=True)
        return folder

    def sync_ui_to_page_data(self):
        if not self.pages:
            return
        self.pages[self.page_idx]["text"] = self.story_text.get("1.0", "end-1c").strip()

    def load_page_to_ui(self):
        self.stop_all_media()
        self.undo_stack.clear()
        self.undo_btn.config(state="disabled")
        self.moving_prop = False
        self.selected_prop_idx = None
        self.pending_prop_id = None
        page = self.pages[self.page_idx]

        self.page_lbl.config(text=f"Page {self.page_idx + 1} / {len(self.pages)}")
        self.prev_btn.config(state="normal" if self.page_idx > 0 else "disabled")
        self.next_btn.config(state="normal" if self.page_idx < len(self.pages) - 1 else "disabled")

        self.story_text.delete("1.0", "end")
        self.story_text.insert("1.0", page.get("text", ""))
        self.sync_title_widget()

        if not self.advanced_mode:
            if page.get("bg_type") == "theme":
                self.active_prop_tab = self.scene_to_theme.get(page.get("bg_value"), "woods")
            else:
                self.active_prop_tab = "blank"

        self.refresh_tray()
        self.render_stage()
        self.update_voice_controls()

    def new_blank_story(self, silent=False):
        self.stop_all_media()
        self.show_editor()
        self.story_title = "My Story"
        self.story_dir = self.create_story_folder(self.story_title)
        self.pages = [default_page("theme", "blank")]
        self.page_idx = 0
        self.load_page_to_ui()
        if not silent:
            self.speak("New blank page ready! Pick stickers at the bottom or record your voice.")

    def start_from_starter(self, starter):
        self.stop_all_media()
        self.show_editor()
        self.story_title = starter["title"]
        self.story_dir = self.create_story_folder(self.story_title)
        self.pages = [copy.deepcopy(starter["page"])]
        self.page_idx = 0
        self.load_page_to_ui()
        self.save_current_story(silent=True)
        self.speak(starter["prompt"])

    def start_from_painting(self, src_png_path):
        self.stop_all_media()
        self.show_editor()
        base_name = os.path.splitext(os.path.basename(src_png_path))[0]
        self.story_title = f"Story {base_name}"
        self.story_dir = self.create_story_folder(self.story_title)
        dest_name = "bg_page_01.png"
        dest_path = os.path.join(self.story_dir, dest_name)

        src = Image.open(src_png_path).convert("RGB")
        # Fit proportionally inside LOGIC_W x LOGIC_H without stretching
        framed = ImageOps.pad(
            src,
            (LOGIC_W, LOGIC_H),
            method=Image.Resampling.LANCZOS,
            color="#FFFDF7",
            centering=(0.5, 0.5),
        )
        framed.save(dest_path)

        self.pages = [default_page("custom", dest_name)]
        self.page_idx = 0
        self.load_page_to_ui()
        self.save_current_story(silent=True)
        self.speak("Your painting is on the page! Add stickers or record your voice to tell the story.")

    def add_page(self):
        if self.moving_prop:
            self.cancel_placement()
        self.sync_ui_to_page_data()
        cur = self.pages[self.page_idx]
        bg_type = cur.get("bg_type", "theme")
        bg_val = cur.get("bg_value", "blank")
        if bg_type == "custom":
            new_pg = default_page("theme", "blank")
        else:
            new_pg = default_page("theme", bg_val)
        self.pages.insert(self.page_idx + 1, new_pg)
        self.page_idx += 1
        self.load_page_to_ui()
        self.speak(f"Page {self.page_idx + 1}. What happens next?")
        self.schedule_autosave()

    def prev_page(self):
        if self.moving_prop:
            self.cancel_placement()
        if self.page_idx > 0:
            self.sync_ui_to_page_data()
            self.page_idx -= 1
            self.load_page_to_ui()
        self.schedule_autosave()

    def next_page(self):
        if self.moving_prop:
            self.cancel_placement()
        if self.page_idx < len(self.pages) - 1:
            self.sync_ui_to_page_data()
            self.page_idx += 1
            self.load_page_to_ui()
        self.schedule_autosave()

    # ---------- Stage & Sticker Interaction ----------

    def render_stage(self):
        self.stage_canvas.delete("all")
        page = self.pages[self.page_idx]
        bg_photo = self.get_bg_photo(page, self.stage_w, self.stage_h)
        self.stage_canvas.create_image(0, 0, anchor="nw", image=bg_photo)

        sf = self.stage_scale_factor()
        for idx, item in enumerate(page.get("props", [])):
            is_grabbed = idx == self.selected_prop_idx and self.moving_prop
            lift = 1.06 if is_grabbed else 1.0
            disp_scale = item.get("scale", 1.0) * sf * lift
            photo = self.get_prop_photo(
                item["id"],
                disp_scale,
                item.get("flip", False),
                item.get("color_idx", 0),
            )
            cx, cy = self.to_canvas_xy(item["x"], item["y"])

            if idx == self.selected_prop_idx:
                hw = photo.width() // 2 + 5
                hh = photo.height() // 2 + 5
                if self.moving_prop:
                    # Grabbed state: 6% lift + translucent gold highlight + solid orange border
                    self.stage_canvas.create_rectangle(
                        cx - hw, cy - hh, cx + hw, cy + hh,
                        fill="#F7DC6F", stipple="gray25",
                        outline="#E67E22", width=3,
                    )
                else:
                    # Selected (parked) state: settled size + hollow dashed yellow outline
                    self.stage_canvas.create_rectangle(
                        cx - hw, cy - hh, cx + hw, cy + hh,
                        outline="#F1C40F", width=3, dash=(6, 4),
                    )

            self.stage_canvas.create_image(cx, cy, anchor="center", image=photo, tags=("prop", f"prop_{idx}"))

        if self.moving_prop and self.selected_prop_idx is not None:
            self.stage_canvas.config(cursor="fleur")
        else:
            self.stage_canvas.config(cursor="hand2")

        self.update_prop_bar()

    def update_prop_bar(self):
        props = self.pages[self.page_idx]["props"]
        has_sel = self.selected_prop_idx is not None and 0 <= self.selected_prop_idx < len(props)
        for b in self.prop_action_btns:
            b.config(state="normal" if has_sel else "disabled")

    def queue_prop_placement(self, prop_id, spawn_lx=None):
        if self.moving_prop:
            self.cancel_placement()
        self.push_undo()
        props = self.pages[self.page_idx]["props"]
        start_color = random.randint(0, 4) if (prop_id in self.person_prop_ids) else 0
        new_item = {
            "id": prop_id,
            "x": (LOGIC_W // 2) if spawn_lx is None else spawn_lx,
            "y": LOGIC_H - 12,
            "scale": 1.0,
            "flip": False,
            "color_idx": start_color,
        }
        props.append(new_item)
        self.selected_prop_idx = len(props) - 1
        self.moving_prop = True
        self.render_stage()
        self.speak(self.prop_labels.get(prop_id, prop_id))
        self.schedule_autosave()

    def find_prop_at(self, x, y):
        props = self.pages[self.page_idx]["props"]
        sf = self.stage_scale_factor()
        for idx in range(len(props) - 1, -1, -1):
            item = props[idx]
            disp_scale = item.get("scale", 1.0) * sf
            photo = self.get_prop_photo(
                item["id"],
                disp_scale,
                item.get("flip", False),
                item.get("color_idx", 0),
            )
            cx, cy = self.to_canvas_xy(item["x"], item["y"])
            hw = photo.width() // 2
            hh = photo.height() // 2
            if abs(x - cx) <= hw and abs(y - cy) <= hh:
                return idx
        return None

    def on_stage_press(self, event):
        lx, ly = self.to_logic_xy(event.x, event.y)
        props = self.pages[self.page_idx]["props"]

        # Second click while carrying a sticker drops it in place (keeping it selected for resizing)
        if self.moving_prop and self.selected_prop_idx is not None and 0 <= self.selected_prop_idx < len(props):
            item = props[self.selected_prop_idx]
            item["x"] = lx
            item["y"] = ly
            self.moving_prop = False
            self.render_stage()
            self.schedule_autosave()
            return

        # First click: select a sticker and begin carrying it with the pointer
        hit = self.find_prop_at(event.x, event.y)
        if hit is not None:
            self.push_undo()
            self.selected_prop_idx = hit
            self.moving_prop = True
            self.render_stage()
        elif self.selected_prop_idx is not None:
            # Clicking empty space deselects the placed sticker
            self.selected_prop_idx = None
            self.moving_prop = False
            self.render_stage()

    def cancel_placement(self, _event=None):
        if not self.moving_prop:
            return
        if self.undo_stack:
            self.pages[self.page_idx] = self.undo_stack.pop()
        self.selected_prop_idx = None
        self.moving_prop = False
        if hasattr(self, "undo_btn"):
            self.undo_btn.config(state="normal" if self.undo_stack else "disabled")
        self.render_stage()
        self.schedule_autosave()

    def on_stage_right_click(self, event):
        if self.moving_prop:
            self.cancel_placement()
            return

        hit = self.find_prop_at(event.x, event.y)
        if hit is not None:
            self.selected_prop_idx = hit
            self.moving_prop = False
            self.render_stage()
        elif self.selected_prop_idx is not None:
            self.selected_prop_idx = None
            self.moving_prop = False
            self.render_stage()

    def update_speech_button(self):
        if hasattr(self, "speech_btn"):
            if self.speech_enabled:
                self.speech_btn.config(text="🔊 Speech On", bg="#16A085")
            else:
                self.speech_btn.config(text="🔇 Speech Off", bg="#7F8C8D")

    def toggle_speech(self):
        self.speech_enabled = not self.speech_enabled
        self.update_speech_button()
        self.write_session_state()
        if self.speech_enabled:
            self.speak("Speech on.")
        else:
            self.stop_speech()

    def on_stage_motion(self, event):
        if self.moving_prop and self.selected_prop_idx is not None:
            props = self.pages[self.page_idx]["props"]
            if 0 <= self.selected_prop_idx < len(props):
                lx, ly = self.to_logic_xy(event.x, event.y)
                props[self.selected_prop_idx]["x"] = lx
                props[self.selected_prop_idx]["y"] = ly
                self.render_stage()

    def modify_selected_prop(self, scale_delta=0.0, flip=False, bring_front=False, cycle_color=False):
        props = self.pages[self.page_idx]["props"]
        if self.selected_prop_idx is None or not (0 <= self.selected_prop_idx < len(props)):
            return
        self.push_undo()
        self.moving_prop = False
        item = props[self.selected_prop_idx]
        if scale_delta:
            item["scale"] = round(max(0.5, min(3.0, item.get("scale", 1.0) + scale_delta)), 2)
        if cycle_color:
            item["color_idx"] = (int(item.get("color_idx", 0)) + 1) % 5
        if flip:
            item["flip"] = not item.get("flip", False)
        if bring_front and self.selected_prop_idx < len(props) - 1:
            props.append(props.pop(self.selected_prop_idx))
            self.selected_prop_idx = len(props) - 1
        self.render_stage()
        self.schedule_autosave()

    def delete_selected_prop(self):
        props = self.pages[self.page_idx]["props"]
        if self.selected_prop_idx is None or not (0 <= self.selected_prop_idx < len(props)):
            return
        self.push_undo()
        props.pop(self.selected_prop_idx)
        self.selected_prop_idx = None
        self.moving_prop = False
        self.render_stage()
        self.schedule_autosave()


    def on_stage_release(self, _event):
        self.drag_offset = None


    # ---------- Bottom Sticker Tray & Simple/Advanced Mode ----------

    def select_prop_tab(self, theme_id):
        self.active_prop_tab = theme_id
        self.tray_page = 0
        self.refresh_tray()

    def shift_tray_page(self, delta):
        self.tray_page = max(0, self.tray_page + delta)
        self.refresh_tray()

    def refresh_tray(self):
        for w in self.tray_frame.winfo_children():
            w.destroy()

        if self.advanced_mode:
            self.adv_tab_bar.pack(side="bottom", fill="x", after=self.tray_frame, pady=(2, 1))
            for w in self.adv_tab_bar.winfo_children():
                w.destroy()

            all_tabs = self.manifest["sticker_tabs"]
            tabs_per_page = 7
            if self.active_prop_tab in all_tabs:
                tab_page = all_tabs.index(self.active_prop_tab) // tabs_per_page
            else:
                tab_page = getattr(self, "adv_tab_page", 0)
            self.adv_tab_page = tab_page

            t_start = tab_page * tabs_per_page
            visible_tabs = all_tabs[t_start : t_start + tabs_per_page]

            # Pack "More Themes ➔" on the right first so theme tabs stretch cleanly up to it
            if len(all_tabs) > tabs_per_page:
                next_t_idx = ((tab_page + 1) * tabs_per_page) % len(all_tabs)
                tk.Button(
                    self.adv_tab_bar,
                    text="More Themes ➔",
                    font=("Sans", 9, "bold"),
                    bg="#16A085",
                    fg="white",
                    activebackground="#1ABC9C",
                    bd=0,
                    padx=10,
                    pady=3,
                    takefocus=0,
                    cursor="hand2",
                    command=lambda nt=all_tabs[next_t_idx]: self.select_prop_tab(nt),
                ).pack(side="right", padx=(4, 2))

            # Stretch theme buttons across the remaining width
            fill_row = len(visible_tabs) >= tabs_per_page
            for tid in visible_tabs:
                tname = self.manifest["themes"][tid]["name"]
                tk.Button(
                    self.adv_tab_bar,
                    text=tname,
                    font=("Sans", 9, "bold"),
                    bg="#F39C12" if tid == self.active_prop_tab else "#34495E",
                    fg="white",
                    activebackground="#F5B041",
                    bd=0,
                    padx=12 if not fill_row else 4,
                    pady=3,
                    takefocus=0,
                    cursor="hand2",
                    command=lambda t=tid: self.select_prop_tab(t),
                ).pack(
                    side="left",
                    fill="x" if fill_row else "none",
                    expand=fill_row,
                    padx=2,
                )
        else:
            self.adv_tab_bar.pack_forget()
            self.tray_page = 0

        # Scene Picker Button on the left of the tray with framed landscape icon
        scene_icon = self.get_scene_button_icon(size=(44, 30))
        scene_btn = tk.Button(
            self.tray_frame,
            image=scene_icon,
            text="Scenes",
            compound="top",
            font=("Sans", 9, "bold"),
            bg="#D35400",
            fg="white",
            activebackground="#E67E22",
            activeforeground="white",
            bd=2,
            relief="raised",
            width=58,
            height=62,
            takefocus=0,
            cursor="hand2",
            command=self.open_scene_picker,
        )
        scene_btn.image = scene_icon
        scene_btn.pack(side="left", padx=(4, 4), pady=5)
        self._bind_hover_speech(
            scene_btn,
            "Change background picture.",
        )

        all_props = self.manifest["themes"][self.active_prop_tab]["props"]
        if self.advanced_mode:
            visible_pool = all_props
        else:
            visible_pool = [p for p in all_props if not (len(p) > 2 and p[2])]

        per_page = 7 if self.advanced_mode and len(visible_pool) > 8 else 8
        total_pages = max(1, (len(visible_pool) + per_page - 1) // per_page)
        self.tray_page = max(0, min(total_pages - 1, self.tray_page))
        start = self.tray_page * per_page
        page_items = visible_pool[start : start + per_page]

        if self.advanced_mode and total_pages > 1:
            nav_box = tk.Frame(self.tray_frame, bg="#1F2D3D")
            nav_box.pack(side="left", padx=(2, 3), pady=4)

            top_arrows = tk.Frame(nav_box, bg="#1F2D3D")
            top_arrows.pack(side="top")

            tk.Button(
                top_arrows,
                text="◀",
                font=("Sans", 11, "bold"),
                bg="#E67E22" if self.tray_page > 0 else "#34495E",
                fg="white",
                bd=0,
                width=2,
                height=2,
                state="normal" if self.tray_page > 0 else "disabled",
                takefocus=0,
                cursor="hand2",
                command=lambda: self.shift_tray_page(-1),
            ).pack(side="left", padx=1)

            tk.Button(
                top_arrows,
                text="▶",
                font=("Sans", 11, "bold"),
                bg="#E67E22" if self.tray_page < total_pages - 1 else "#34495E",
                fg="white",
                bd=0,
                width=2,
                height=2,
                state="normal" if self.tray_page < total_pages - 1 else "disabled",
                takefocus=0,
                cursor="hand2",
                command=lambda: self.shift_tray_page(1),
            ).pack(side="left", padx=1)

            tk.Label(
                nav_box,
                text=f"Page {self.tray_page + 1}/{total_pages}",
                bg="#1F2D3D",
                fg="#F7DC6F",
                font=("Sans", 8, "bold"),
            ).pack(side="top", pady=(2, 0))

        # Uniform grid container so all sticker buttons span the remaining width evenly
        stickers_box = tk.Frame(self.tray_frame, bg="#1F2D3D")
        stickers_box.pack(side="left", fill="both", expand=True, padx=(2, 4), pady=5)
        stickers_box.grid_rowconfigure(0, weight=1)

        slot_count = max(per_page, len(page_items))
        for col_i in range(slot_count):
            stickers_box.grid_columnconfigure(col_i, weight=1, uniform="sticker_slot")

        for col_i, entry in enumerate(page_items):
            pid, label = entry[0], entry[1]
            ppath = os.path.join(ASSETS_DIR, "props", f"{pid}.png")
            thumb = self.get_icon_thumb(ppath, size=(38, 34))
            b = tk.Button(
                stickers_box,
                image=thumb,
                text=label.split()[-1],
                compound="top",
                font=("Sans", 8, "bold"),
                bg="#ECF0F1",
                fg="#1C2833",
                activebackground="#F9E79F",
                bd=0,
                takefocus=0,
                cursor="hand2",
            )
            b.config(
                command=lambda p=pid, btn=b, box=stickers_box: self.queue_prop_placement(
                    p,
                    self.to_logic_xy(box.winfo_x() + btn.winfo_x() + btn.winfo_width() // 2, 0)[0],
                )
            )
            b.image = thumb
            b.grid(row=0, column=col_i, sticky="nsew", padx=2)


    def toggle_mode(self):
        if self.advanced_mode:
            self.advanced_mode = False
            self.tray_page = 0
            self.mode_btn.config(text="Simple Mode", bg="#8E44AD")
            page = self.pages[self.page_idx]
            if page.get("bg_type") == "theme":
                self.active_prop_tab = self.scene_to_theme.get(page.get("bg_value"), "woods")
            else:
                self.active_prop_tab = "blank"
            self.refresh_tray()
            if hasattr(self, "sync_title_widget"):
                self.sync_title_widget()
            self.write_session_state()
            self.speak("Simple mode on.")
            return

        a, b = random.randint(6, 14), random.randint(4, 12)
        ans = self._run_modal(
            lambda: simpledialog.askinteger(
                "Parent Check",
                f"Unlock Advanced Mode (all stickers & scenes):\n\nWhat is {a} + {b}?",
                parent=self.root,
            )
        )
        if ans == a + b:
            self.advanced_mode = True
            self.tray_page = 0
            self.mode_btn.config(text="Advanced Mode", bg="#D35400")
            self.refresh_tray()
            if hasattr(self, "sync_title_widget"):
                self.sync_title_widget()
            self.write_session_state()
            self.speak("Advanced mode unlocked! All sticker tabs and extra stickers are now open.")
        elif ans is not None:
            self._run_modal(
                lambda: messagebox.showinfo("Try Again", "That answer wasn't quite right.", parent=self.root)
            )

    # ---------- Voice Recording & Playback (ALSA arecord / aplay) ----------

    def get_page_wav_path(self, page_index=None):
        idx = self.page_idx if page_index is None else page_index
        page = self.pages[idx]
        wav_name = page.get("voice_file") or f"page_{idx + 1:02d}.wav"
        page["voice_file"] = wav_name
        if not self.story_dir:
            self.story_dir = self.create_story_folder(self.story_title)
        return os.path.join(self.story_dir, wav_name)

    def has_valid_recording(self, page_index=None):
        path = self.get_page_wav_path(page_index)
        return os.path.exists(path) and os.path.getsize(path) > 1024

    def update_voice_controls(self):
        is_rec = self._is_recording_active()
        is_play = self._is_wav_playing()
        has_wav = self.has_valid_recording()

        if is_rec:
            self.voice_status_lbl.config(
                text=f"● Recording... {self.rec_seconds}s / {MAX_RECORD_SECONDS}s",
                fg="#C0392B",
            )
            self.rec_btn.config(state="disabled")
            self.stop_voice_btn.config(state="normal", bg="#E67E22")
            self.play_voice_btn.config(state="disabled")
            self.del_voice_btn.config(state="disabled")
        elif is_play:
            self.voice_status_lbl.config(text="▶ Playing your voice...", fg="#1E8449")
            self.rec_btn.config(state="disabled")
            self.stop_voice_btn.config(state="normal", bg="#E67E22")
            self.play_voice_btn.config(state="disabled")
            self.del_voice_btn.config(state="disabled")
        else:
            self.rec_btn.config(state="normal")
            self.stop_voice_btn.config(state="disabled", bg="#7F8C8D")
            if has_wav:
                self.voice_status_lbl.config(text="✔ Voice recording saved on this page", fg="#1E8449")
                self.play_voice_btn.config(state="normal")
                self.del_voice_btn.config(state="normal")
            else:
                self.voice_status_lbl.config(text="No voice recording on this page yet", fg="#2C3E50")
                self.play_voice_btn.config(state="disabled")
                self.del_voice_btn.config(state="disabled")

    def _detect_capture_device(self):
        try:
            out = subprocess.check_output(["arecord", "-l"], stderr=subprocess.DEVNULL, text=True)
            m = re.search(r"card\s+(\d+):.*?device\s+(\d+):", out)
            if m:
                return f"plughw:{m.group(1)},{m.group(2)}"
        except Exception:
            pass
        return "plughw:0,0"

    def start_recording(self):
        self.stop_all_media()
        wav_path = self.get_page_wav_path()

        if platform.system() == "Linux":
            base_cmd = ["arecord", "-q", "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "wav"]
            try:
                proc = subprocess.Popen(
                    base_cmd + [wav_path],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                time.sleep(0.35)
                if proc.poll() is not None:
                    fallback_dev = self._detect_capture_device()
                    proc = subprocess.Popen(
                        base_cmd[:1] + ["-D", fallback_dev] + base_cmd[1:] + [wav_path],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                self.rec_proc = proc
            except FileNotFoundError:
                self._run_modal(
                    lambda: messagebox.showerror(
                        "Microphone Tool Missing",
                        "arecord (alsa-utils) is not installed.",
                        parent=self.root,
                    )
                )
                return
        else:
            try:
                import sounddevice as sd
            except ImportError:
                self._run_modal(
                    lambda: messagebox.showinfo(
                        "Microphone Setup",
                        "To record voice on Windows/macOS, install sounddevice:\n\npip install sounddevice",
                        parent=self.root,
                    )
                )
                return

            stop_ev = threading.Event()
            self.rec_stop_event = stop_ev

            def record_worker():
                try:
                    with wave.open(wav_path, "wb") as wf:
                        wf.setnchannels(1)
                        wf.setsampwidth(2)
                        wf.setframerate(16000)

                        def callback(indata, frames, time_info, status):
                            wf.writeframes(bytes(indata))

                        with sd.RawInputStream(
                            samplerate=16000, channels=1, dtype="int16", callback=callback
                        ):
                            while not stop_ev.is_set():
                                time.sleep(0.05)
                except Exception:
                    stop_ev.set()

            self.rec_thread = threading.Thread(target=record_worker, daemon=True)
            self.rec_thread.start()

        self.rec_seconds = 0
        self.update_voice_controls()
        self.tick_recording()

    def tick_recording(self):
        if not self._is_recording_active():
            self.rec_proc = None
            self.rec_stop_event = None
            self.update_voice_controls()
            return
        self.rec_seconds += 1
        self.update_voice_controls()
        if self.rec_seconds >= MAX_RECORD_SECONDS:
            self.stop_recording(update_ui=True)
            self.speak("Recording finished!")
            return
        self.rec_timer_id = self.root.after(1000, self.tick_recording)

    def stop_voice_or_play(self):
        self.stop_recording(update_ui=False)
        self.stop_audio_playback()
        self.update_voice_controls()

    def play_current_voice(self):
        if not self.has_valid_recording():
            return
        self.stop_all_media()
        wav_path = self.get_page_wav_path()
        try:
            self._start_wav_playback(wav_path)
        except Exception:
            return
        self.update_voice_controls()
        self.poll_editor_playback()

    def poll_editor_playback(self):
        if self._is_wav_playing():
            self.root.after(150, self.poll_editor_playback)
        else:
            self.play_proc = None
            self.play_end_time = 0.0
            self.update_voice_controls()

    def delete_current_voice(self):
        self.stop_all_media()
        wav_path = self.get_page_wav_path()
        if os.path.exists(wav_path):
            os.remove(wav_path)
        self.update_voice_controls()
        self.speak("Voice recording cleared.")

    def preview_read_text(self):
        txt = self.story_text.get("1.0", "end-1c").strip()
        if txt:
            self.speak(txt)
        else:
            self.speak("Type some words in the box first, or record your voice above.")

    # ---------- Dialogs: New Story, Scene Picker, My Stories ----------

    def open_new_story_dialog(self):
        self.stop_all_media()
        self.speak(
            "Choose how to start your story! Pick a Blank Page, one of your paintings from Kid Paint, "
            "or a Story Starter."
        )
        dlg = tk.Toplevel(self.root)
        dlg.title("Start a New Story")
        dlg.geometry("820x480")
        dlg.configure(bg="#2C3E50")
        dlg.transient(self.root)
        dlg.grab_set()

        tk.Label(
            dlg, text="How do you want to start your story?",
            bg="#2C3E50", fg="#F7DC6F", font=("Sans", 16, "bold")
        ).pack(pady=(12, 8))

        top_row = tk.Frame(dlg, bg="#2C3E50")
        top_row.pack(fill="x", padx=20, pady=6)

        tk.Button(
            top_row,
            text="Blank Page\n(Start from scratch)",
            font=("Sans", 13, "bold"),
            bg="#27AE60",
            fg="white",
            width=24,
            height=3,
            bd=0,
            cursor="hand2",
            command=lambda: [dlg.destroy(), self.new_blank_story(silent=False)],
        ).pack(side="left", expand=True, padx=8)

        tk.Button(
            top_row,
            text="My Drawing\n(Use a picture you painted)",
            font=("Sans", 13, "bold"),
            bg="#2980B9",
            fg="white",
            width=24,
            height=3,
            bd=0,
            cursor="hand2",
            command=lambda: [dlg.destroy(), self.open_kidspaint_gallery()],
        ).pack(side="left", expand=True, padx=8)

        tk.Label(
            dlg, text="Or pick a Story Starter:",
            bg="#2C3E50", fg="white", font=("Sans", 13, "bold")
        ).pack(pady=(12, 6))

        grid = tk.Frame(dlg, bg="#2C3E50")
        grid.pack(fill="both", expand=True, padx=20, pady=4)

        for idx, st in enumerate(STARTERS):
            r, c = divmod(idx, 2)
            bg_id = st["page"]["bg_value"]
            bg_path = os.path.join(ASSETS_DIR, "backgrounds", f"{bg_id}.png")
            thumb = self.get_icon_thumb(bg_path, size=(110, 74))

            card = tk.Button(
                grid,
                text=f"{st['title']}\n{st['page']['text']}",
                image=thumb,
                compound="left",
                anchor="w",
                justify="left",
                wraplength=230,
                font=("Sans", 10, "bold"),
                bg="#ECF0F1",
                fg="#1C2833",
                padx=8,
                pady=6,
                bd=0,
                cursor="hand2",
                command=lambda s=st: [dlg.destroy(), self.start_from_starter(s)],
            )
            card.image = thumb
            card.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")

        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

    def _dialog_geometry(self, w_ratio=0.78, h_ratio=0.78):
        rw = max(MIN_W, self.root.winfo_width())
        rh = max(MIN_H, self.root.winfo_height())
        dw = int(rw * w_ratio)
        dh = int(rh * h_ratio)
        dx = (rw - dw) // 2
        dy = (rh - dh) // 2
        return f"{dw}x{dh}+{dx}+{dy}"

    def open_kidspaint_gallery(self):
        pngs = []
        if os.path.isdir(DRAWINGS_DIR):
            for fn in sorted(os.listdir(DRAWINGS_DIR), reverse=True):
                if fn.lower().endswith(".png") and not fn.startswith("."):
                    pngs.append(os.path.join(DRAWINGS_DIR, fn))

        if not pngs:
            self.speak("I did not find any Kid Paint drawings yet. Let's start with a blank page!")
            self._run_modal(
                lambda: messagebox.showinfo(
                    "No Paintings Found",
                    f"No drawings were found in:\n{DRAWINGS_DIR}\n\nDraw a picture in KidPaint first, or pick a scene!",
                    parent=self.root,
                )
            )
            return

        self.speak("Click one of your paintings to use it as your story picture!")
        dlg = self._make_dialog("Pick a Painting from KidPaint", 0.76, 0.78)

        tk.Label(
            dlg, text="Pick one of your KidPaint drawings:",
            bg="#2C3E50", fg="#F7DC6F", font=("Sans", 15, "bold")
        ).pack(pady=10)

        grid = tk.Frame(dlg, bg="#2C3E50")
        grid.pack(fill="both", expand=True, padx=16, pady=6)

        for idx, path in enumerate(pngs[:9]):
            r, c = divmod(idx, 3)
            thumb = self.get_icon_thumb(path, size=(200, 120))
            btn = tk.Button(
                grid,
                image=thumb,
                bg="#ECF0F1",
                bd=2,
                cursor="hand2",
                command=lambda p=path: [dlg.destroy(), self.start_from_painting(p)],
            )
            btn.image = thumb
            btn.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")

        for col in range(3):
            grid.columnconfigure(col, weight=1)

    def open_scene_picker(self):
        if self.moving_prop:
            self.cancel_placement()
        self.speak("Pick a background picture for this page.")
        dlg = self._make_dialog("Pick a Scene", 0.84, 0.82)

        scenes = self.manifest["scenes"]
        cols, rows = 5, 2
        per_page = cols * rows
        total_pages = max(1, (len(scenes) + per_page - 1) // per_page)
        state = {"page": 0}

        # Automatically open to the page containing the current scene
        cur_bg = self.pages[self.page_idx].get("bg_value")
        for i, sc in enumerate(scenes):
            if sc["id"] == cur_bg:
                state["page"] = i // per_page
                break

        hdr = tk.Frame(dlg, bg="#2C3E50")
        hdr.pack(fill="x", padx=14, pady=(8, 4))

        title_lbl = tk.Label(
            hdr, text="Choose a Scene for This Page:",
            bg="#2C3E50", fg="#F7DC6F", font=("Sans", 15, "bold")
        )
        title_lbl.pack(side="left")

        tk.Button(
            hdr, text="Close", font=("Sans", 11, "bold"),
            bg="#7F8C8D", fg="white", bd=0, padx=12, pady=4,
            takefocus=0, cursor="hand2", command=dlg.destroy
        ).pack(side="right")

        grid = tk.Frame(dlg, bg="#2C3E50")
        grid.pack(fill="both", expand=True, padx=12, pady=4)

        nav = tk.Frame(dlg, bg="#2C3E50", height=48)
        nav.pack(fill="x", padx=14, pady=(2, 8))

        prev_btn = tk.Button(
            nav, text="◀ Previous Scenes", font=("Sans", 12, "bold"),
            bg="#E67E22", fg="white", bd=0, padx=16, pady=6,
            takefocus=0, cursor="hand2",
            command=lambda: render_page(state["page"] - 1),
        )
        prev_btn.pack(side="left")

        page_lbl = tk.Label(
            nav, text="", bg="#2C3E50", fg="#ECF0F1", font=("Sans", 12, "bold")
        )
        page_lbl.pack(side="left", expand=True)

        next_btn = tk.Button(
            nav, text="More Scenes ▶", font=("Sans", 12, "bold"),
            bg="#E67E22", fg="white", bd=0, padx=16, pady=6,
            takefocus=0, cursor="hand2",
            command=lambda: render_page(state["page"] + 1),
        )
        next_btn.pack(side="right")

        def render_page(p_idx):
            state["page"] = max(0, min(total_pages - 1, p_idx))
            for w in grid.winfo_children():
                w.destroy()

            start = state["page"] * per_page
            chunk = scenes[start : start + per_page]

            for idx, sc in enumerate(chunk):
                r, c = divmod(idx, cols)
                sid = sc["id"]
                sname = sc["name"]
                bg_path = os.path.join(ASSETS_DIR, "backgrounds", f"{sid}.png")
                thumb = self.get_icon_thumb(bg_path, size=(136, 86))
                btn = tk.Button(
                    grid,
                    image=thumb,
                    text=sname,
                    compound="top",
                    font=("Sans", 10, "bold"),
                    bg="#ECF0F1",
                    fg="#1C2833",
                    activebackground="#F9E79F",
                    bd=0,
                    pady=6,
                    takefocus=0,
                    cursor="hand2",
                    command=lambda s=sid: [dlg.destroy(), self.apply_scene_theme(s)],
                )
                btn.image = thumb
                btn.grid(row=r, column=c, padx=6, pady=6, sticky="nsew")

            for col in range(cols):
                grid.columnconfigure(col, weight=1)
            for row in range(rows):
                grid.rowconfigure(row, weight=1)

            if total_pages > 1:
                page_lbl.config(text=f"Page {state['page'] + 1} of {total_pages}")
                prev_btn.config(
                    state="normal" if state["page"] > 0 else "disabled",
                    bg="#E67E22" if state["page"] > 0 else "#566573",
                )
                next_btn.config(
                    state="normal" if state["page"] < total_pages - 1 else "disabled",
                    bg="#E67E22" if state["page"] < total_pages - 1 else "#566573",
                )
            else:
                nav.pack_forget()

        render_page(state["page"])


    def apply_scene_theme(self, scene_id):
        self.push_undo()
        page = self.pages[self.page_idx]
        page["bg_type"] = "theme"
        page["bg_value"] = scene_id
        parent_theme = self.scene_to_theme.get(scene_id, "woods")
        if not self.advanced_mode:
            self.active_prop_tab = parent_theme
            self.tray_page = 0
        self.refresh_tray()
        self.render_stage()
        self.schedule_autosave()
        self.speak(self.scene_names.get(scene_id, scene_id))


    def open_load_story_dialog(self):
        self.stop_all_media()
        found = []
        if os.path.isdir(STORIES_DIR):
            for folder in sorted(os.listdir(STORIES_DIR), reverse=True):
                sjson = os.path.join(STORIES_DIR, folder, "story.json")
                if os.path.isfile(sjson):
                    try:
                        with open(sjson, "r", encoding="utf-8") as f:
                            meta = json.load(f)
                        found.append((os.path.join(STORIES_DIR, folder), meta))
                    except Exception:
                        pass

        if not found:
            self.speak("No saved stories yet. Make a story and press Home to begin!")
            self._run_modal(
                lambda: messagebox.showinfo("No Saved Stories", "No saved stories yet!", parent=self.root)
            )
            return

        dlg = self._make_dialog("My Saved Stories", 0.78, 0.80)

        hdr = tk.Frame(dlg, bg="#2C3E50")
        hdr.pack(fill="x", padx=16, pady=(10, 4))

        tk.Label(
            hdr, text="Pick a Story to Open:",
            bg="#2C3E50", fg="#F7DC6F", font=("Sans", 15, "bold")
        ).pack(side="left")

        tk.Button(
            hdr, text="Close", font=("Sans", 11, "bold"),
            bg="#7F8C8D", fg="white", bd=0, padx=12, pady=4,
            cursor="hand2", command=dlg.destroy
        ).pack(side="right")

        grid = tk.Frame(dlg, bg="#2C3E50")
        grid.pack(fill="both", expand=True, padx=16, pady=6)

        for idx, (folder_path, meta) in enumerate(found[:6]):
            r, c = divmod(idx, 3)
            card = tk.Frame(grid, bg="#ECF0F1", bd=2, relief="ridge")
            card.grid(row=r, column=c, padx=8, pady=8, sticky="nsew")

            tpath = os.path.join(folder_path, "thumb.png")
            if not os.path.exists(tpath):
                tpath = os.path.join(ASSETS_DIR, "backgrounds", "blank.png")
            thumb = self.get_icon_thumb(tpath, size=(180, 108))
            title_txt = meta.get("title", "My Story")
            label = f"{title_txt} ({len(meta.get('pages', []))}p)"

            open_btn = tk.Button(
                card,
                image=thumb,
                text=label,
                compound="top",
                font=("Sans", 10, "bold"),
                bg="#ECF0F1",
                fg="#1C2833",
                activebackground="#F9E79F",
                bd=0,
                pady=4,
                cursor="hand2",
                command=lambda fp=folder_path, m=meta: [dlg.destroy(), self.load_story_bundle(fp, m)],
            )
            open_btn.image = thumb
            open_btn.pack(fill="both", expand=True, padx=4, pady=(4, 2))

            tk.Button(
                card,
                text="🗑 Delete",
                font=("Sans", 9, "bold"),
                bg="#C0392B",
                fg="white",
                activebackground="#E74C3C",
                bd=0,
                pady=3,
                cursor="hand2",
                command=lambda fp=folder_path, t=title_txt, d=dlg: self.delete_story_bundle(fp, t, d),
            ).pack(fill="x", padx=6, pady=(0, 6))

        for col in range(3):
            grid.columnconfigure(col, weight=1)
        for row in range(2):
            grid.rowconfigure(row, weight=1)

    def delete_story_bundle(self, folder_path, title, parent_dlg):
        a, b = random.randint(6, 14), random.randint(4, 12)
        ans = self._run_modal(
            lambda: simpledialog.askinteger(
                "Parent Check — Delete Story",
                f"Permanently delete \"{title}\"?\n\nParent check: What is {a} + {b}?",
                parent=parent_dlg,
            )
        )
        # Re-raise parent_dlg above root
        if parent_dlg.winfo_exists():
            parent_dlg.lift()

        if ans is None:
            return
        if ans != a + b:
            messagebox.showinfo("Cancelled", "That answer wasn't right. Story was not deleted.", parent=parent_dlg)
            if parent_dlg.winfo_exists():
                parent_dlg.lift()
            return

        was_active = self.story_dir and os.path.abspath(self.story_dir) == os.path.abspath(folder_path)
        try:
            shutil.rmtree(folder_path)
        except Exception as exc:
            messagebox.showerror("Delete Failed", f"Could not delete story:\n{exc}", parent=parent_dlg)
            if parent_dlg.winfo_exists():
                parent_dlg.lift()
            return

        if was_active:
            self.story_dir = None
            self.pages = []
            self.page_idx = 0
            self.write_session_state()

        self.play_uh_oh()
        parent_dlg.destroy()

        has_any = any(
            os.path.isfile(os.path.join(STORIES_DIR, f, "story.json"))
            for f in os.listdir(STORIES_DIR)
        ) if os.path.isdir(STORIES_DIR) else False

        if has_any:
            self.open_load_story_dialog()
        elif was_active:
            self.show_start_menu(silent=True)


    def load_story_bundle(self, folder_path, meta):
        self.show_editor()
        self.story_dir = folder_path
        self.story_title = meta.get("title", "My Story")
        self.pages = meta.get("pages") or [default_page("theme", "blank")]
        self.page_idx = 0
        self.load_page_to_ui()
        self.speak(f"Opened {self.story_title}.")

    # ---------- Exclusive Play Mode (Voice OR KidWiki Word Highlighting) ----------

    def enter_play_mode(self):
        if self.moving_prop:
            self.cancel_placement()
        self.sync_ui_to_page_data()
        self.stop_all_media()
        self.play_mode = True
        self.page_idx = 0

        self.start_frame.pack_forget()
        self.top_bar.pack_forget()
        self.editor_frame.pack_forget()
        for w in self.play_frame.winfo_children():
            w.destroy()
        self.play_frame.pack(fill="both", expand=True)

        rw = max(MIN_W, self.root.winfo_width())
        rh = max(MIN_H, self.root.winfo_height())
        self.play_stage_w = int(rw * 0.72)
        self.play_stage_h = max(360, rh - 76)

        # Play Mode Top Control Strip
        pbar = tk.Frame(self.play_frame, bg="#17202A", height=52)
        pbar.pack(side="top", fill="x")
        pbar.pack_propagate(False)

        bcfg = {
            "font": ("Sans", 11, "bold"),
            "bd": 0,
            "padx": 12,
            "pady": 6,
            "takefocus": 0,
            "cursor": "hand2",
        }

        tk.Button(
            pbar, text="← Back to Edit", bg="#E67E22", fg="white",
            command=self.exit_play_mode, **bcfg
        ).pack(side="left", padx=10, pady=8)

        self.play_prev_btn = tk.Button(
            pbar, text="< Prev", bg="#5D6D7E", fg="white",
            command=self.play_prev_page, **bcfg
        )
        self.play_prev_btn.pack(side="left", padx=4, pady=8)

        self.play_page_lbl = tk.Label(
            pbar, text="Page 1 / 1", bg="#17202A", fg="#F7DC6F",
            font=("Sans", 13, "bold"), width=12
        )
        self.play_page_lbl.pack(side="left", padx=6)

        self.play_next_btn = tk.Button(
            pbar, text="Next >", bg="#5D6D7E", fg="white",
            command=self.play_next_page, **bcfg
        )
        self.play_next_btn.pack(side="left", padx=4, pady=8)

        tk.Button(
            pbar, text="Replay Page", bg="#27AE60", fg="white",
            command=self.render_play_page, **bcfg
        ).pack(side="left", padx=8, pady=8)

        tk.Checkbutton(
            pbar,
            text="Auto-Turn Pages",
            variable=self.auto_advance,
            bg="#17202A",
            fg="white",
            selectcolor="#2C3E50",
            activebackground="#17202A",
            activeforeground="white",
            font=("Sans", 11, "bold"),
            takefocus=0,
        ).pack(side="right", padx=12)

        # Book Body (Illustration Left + Reader Pane Right)
        body = tk.Frame(self.play_frame, bg="#1B2631")
        body.pack(fill="both", expand=True, padx=10, pady=8)

        self.play_canvas = tk.Canvas(
            body, bg="#FFFDF7", highlightthickness=3, highlightbackground="#F7DC6F"
        )
        self.play_canvas.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.play_canvas.bind("<Configure>", self.on_play_canvas_resize)

        right_book = tk.Frame(body, bg="#FFFDF7", bd=3, relief="ridge")
        right_book.pack(side="right", fill="both", expand=True)

        self.play_badge = tk.Label(
            right_book, text="", bg="#FFFDF7", fg="#2980B9",
            font=("Sans", 11, "bold")
        )
        self.play_badge.pack(side="top", anchor="w", padx=12, pady=(10, 2))

        self.play_text = tk.Text(
            right_book,
            font=("Sans", 20),
            wrap="word",
            bg="#FFFDF7",
            fg="#1C2833",
            padx=12,
            pady=10,
            bd=0,
            state="disabled",
            cursor="arrow",
        )
        self.play_text.pack(fill="both", expand=True)
        self.play_text.tag_configure("active_sent", background="#FEF9E7")
        self.play_text.tag_configure("active_word", background="#F1C40F", foreground="#000000")

        self.render_play_page()

    def exit_play_mode(self):
        self.stop_all_media()
        self.play_mode = False
        self.play_frame.pack_forget()
        self.show_editor()
        self.load_page_to_ui()

    def play_prev_page(self):
        if self.page_idx > 0:
            self.page_idx -= 1
            self.render_play_page()

    def play_next_page(self):
        if self.page_idx < len(self.pages) - 1:
            self.page_idx += 1
            self.render_play_page()

    def on_play_page_finished(self):
        if not self.play_mode:
            return
        if self.auto_advance.get() and self.page_idx < len(self.pages) - 1:
            aid = self.root.after(900, self.play_next_page)
            self.play_after_ids.append(aid)

    def on_play_canvas_resize(self, event):
        bw = int(self.play_canvas.cget("highlightthickness")) * 2
        pw = max(300, event.width - bw)
        ph = max(220, event.height - bw)
        if (pw, ph) != (self.play_stage_w, self.play_stage_h):
            self.play_stage_w, self.play_stage_h = pw, ph
            if self.play_mode and self.pages:
                self.render_play_page()

    def render_play_page(self):
        self.stop_all_media()
        page = self.pages[self.page_idx]

        self.play_page_lbl.config(text=f"Page {self.page_idx + 1} / {len(self.pages)}")
        self.play_prev_btn.config(state="normal" if self.page_idx > 0 else "disabled")
        self.play_next_btn.config(state="normal" if self.page_idx < len(self.pages) - 1 else "disabled")

        # Render full illustration scaled dynamically to Play Mode canvas
        self.play_canvas.delete("all")
        bg_photo = self.get_bg_photo(page, self.play_stage_w, self.play_stage_h)
        self.play_canvas.create_image(0, 0, anchor="nw", image=bg_photo)
        sf = self.stage_scale_factor(self.play_stage_w, self.play_stage_h)
        for item in page.get("props", []):
            disp_scale = item.get("scale", 1.0) * sf
            photo = self.get_prop_photo(
                item["id"],
                disp_scale,
                item.get("flip", False),
                item.get("color_idx", 0),
            )
            cx, cy = self.to_canvas_xy(item["x"], item["y"], self.play_stage_w, self.play_stage_h)
            self.play_canvas.create_image(cx, cy, anchor="center", image=photo)

        txt = page.get("text", "").strip()
        self.play_text.config(state="normal")
        self.play_text.delete("1.0", "end")
        self.play_text.insert("1.0", txt if txt else "(Voice-only page)")
        self.play_text.config(state="disabled")

        # Exclusive Playback Rule: Voice recording if present, else speak text with highlighting
        if self.has_valid_recording(self.page_idx):
            self.play_badge.config(text="🔊 Playing Recorded Voice", fg="#1E8449")
            wav_path = self.get_page_wav_path(self.page_idx)
            try:
                self._start_wav_playback(wav_path)
                self.poll_book_voice()
            except Exception:
                self.on_play_page_finished()
        elif txt:
            self.play_badge.config(text="🗣️ Reading Story Words", fg="#2980B9")
            self.play_highlighted_sentences(txt)
        else:
            self.play_badge.config(text="Silent Picture Page", fg="#7F8C8D")
            aid = self.root.after(2200, self.on_play_page_finished)
            self.play_after_ids.append(aid)

    def poll_book_voice(self):
        if not self.play_mode:
            return
        if self._is_wav_playing():
            self.play_poll_id = self.root.after(150, self.poll_book_voice)
        else:
            self.play_proc = None
            self.play_end_time = 0.0
            self.on_play_page_finished()

    def play_highlighted_sentences(self, full_text):
        # Split text into sentence spans with character offsets matching tk.Text indices
        sentences = []
        for m in re.finditer(r"[^.!?]+[.!?]*", full_text):
            s_text = m.group(0)
            if s_text.strip():
                sentences.append((m.start(), m.end(), s_text))

        if not sentences:
            self.on_play_page_finished()
            return

        def read_sentence(s_idx):
            if not self.play_mode:
                return
            if s_idx >= len(sentences):
                self.play_text.tag_remove("active_sent", "1.0", "end")
                self.play_text.tag_remove("active_word", "1.0", "end")
                self.on_play_page_finished()
                return

            s_start, s_end, s_text = sentences[s_idx]
            self.play_text.tag_remove("active_sent", "1.0", "end")
            self.play_text.tag_remove("active_word", "1.0", "end")
            self.play_text.tag_add("active_sent", f"1.0+{s_start}c", f"1.0+{s_end}c")
            self.play_text.see(f"1.0+{s_start}c")

            words = list(re.finditer(r"\S+", s_text))
            # Estimate pacing at ~145 wpm (~410 ms/word, scaled slightly by word length)
            elapsed_ms = 0
            for wm in words:
                w_start = s_start + wm.start()
                w_end = s_start + wm.end()
                aid = self.root.after(
                    elapsed_ms,
                    lambda ws=w_start, we=w_end: self.highlight_word_span(ws, we),
                )
                self.play_after_ids.append(aid)
                elapsed_ms += max(260, min(650, 180 + len(wm.group(0)) * 45))

            self.speak(s_text.strip(), on_done=lambda: read_sentence(s_idx + 1))

        read_sentence(0)

    def highlight_word_span(self, w_start, w_end):
        if not self.play_mode:
            return
        self.play_text.tag_remove("active_word", "1.0", "end")
        self.play_text.tag_add("active_word", f"1.0+{w_start}c", f"1.0+{w_end}c")

    # ---------- Quit ----------

    def on_quit(self):
        if self.pages:
            self.save_current_story()
        self.stop_all_media()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = KidsStoryApp(root)
    root.mainloop()
