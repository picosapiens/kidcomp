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
from tkinter import messagebox, simpledialog
import tkinter.font as tkfont
import os
import re
import subprocess
import shutil
import random
import platform
import wave
import math
import struct
from datetime import datetime

# Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORY_DIR = os.path.join(BASE_DIR, "stories")
SOUND_DIR = os.path.join(BASE_DIR, "sounds")
STATE_FILE = os.path.join(STORY_DIR, ".last_active")

os.makedirs(STORY_DIR, exist_ok=True)
os.makedirs(SOUND_DIR, exist_ok=True)

# 5 Basket Zones (0 = center keys like G/H, 4 = outer edge keys like Q/P)
# 5 Basket Zones x 3 Velocity/Strike Variations = 15 unique mechanical keystrokes
BASKET_SOUNDS = [
    [os.path.join(SOUND_DIR, f"key_z{z}_v{v}.wav") for v in range(3)]
    for z in range(5)
]
SPACE_SOUND = os.path.join(SOUND_DIR, "space.wav")
SHIFT_SOUND = os.path.join(SOUND_DIR, "shift_latch.wav")
RETURN_SOUND = os.path.join(SOUND_DIR, "return.wav")
ERASE_SOUND = os.path.join(SOUND_DIR, "erase.wav")
STAMP_SOUND = os.path.join(SOUND_DIR, "stamp.wav")
PLATEN_TICK_SOUND = os.path.join(SOUND_DIR, "platen_tick.wav")
PLATEN_WARN_SOUND = os.path.join(SOUND_DIR, "platen_warn.wav")

# US Letter Paper Geometry (8.5" x 11" with 0.75" margins)
PAGE_PRINT_WIDTH_PT = 504.0
PAGE_PRINT_HEIGHT_PT = 684.0
RED_BAND_THRESHOLD_PT = PAGE_PRINT_HEIGHT_PT - 108.0  # Bottom 1.5" warning zone of each page
PICA_PT = 20.0
ELITE_PT = 15.0
COURIER_WIDTH_RATIO = 0.60
LINE_LEADING_RATIO = 1.20

AUTOSAVE_MS = 10000

current_pitch = "pica"
active_style = "none"  # Mutually exclusive: "none", "bold", "italic", or "underline"

current_file = None
dirty = False
last_visual_line = -1
in_red_warning_band = False

FUN_SYMBOLS = [
    ("★", "#ff9800"),
    ("♥", "#e91e63"),
    ("☺", "#4caf50"),
    ("☀", "#fbc02d"),
    ("♫", "#9c27b0"),
    ("✿", "#ff5722"),
    ("⚡", "#03a9f4"),
    ("✔", "#009688"),
]

# Physical keyboard distance from center of typebar basket (0 = center, 4 = outer edge)
BASKET_ZONES = {
    "g": 0, "h": 0, "t": 0, "y": 0, "b": 0, "n": 0, "5": 0, "6": 0, "7": 0,
    "f": 1, "j": 1, "r": 1, "u": 1, "v": 1, "m": 1, "4": 1, "8": 1,
    "d": 2, "k": 2, "e": 2, "i": 2, "c": 2, ",": 2, "3": 2, "9": 2,
    "s": 3, "l": 3, "w": 3, "o": 3, "x": 3, ".": 3, "2": 3, "0": 3,
    "a": 4, ";": 4, "q": 4, "p": 4, "z": 4, "/": 4, "1": 4, "-": 4, "=": 4, "[": 4, "]": 4, "'": 4,
}

# --- Pick a Scalable Monospace Font Available on This System ---
def pick_scalable_mono_font():
    available = {f.lower(): f for f in tkfont.families()}
    for candidate in ("Courier New", "Liberation Mono", "DejaVu Sans Mono", "FreeMono", "Courier"):
        if candidate.lower() in available:
            return available[candidate.lower()]
    return "TkFixedFont"

# --- Authentic Mechanical Sound Synthesis ---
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

def generate_typewriter_sounds():
    rate = 44100

    # Simple 2-pole resonant bandpass filter for non-tonal acoustic impacts
    def bandpass_filter(raw_signal, center_freq, q_factor):
        w0 = 2.0 * math.pi * center_freq / rate
        alpha = math.sin(w0) / (2.0 * q_factor)
        b0 = alpha
        b2 = -alpha
        a0 = 1.0 + alpha
        a1 = -2.0 * math.cos(w0)
        a2 = 1.0 - alpha

        b0 /= a0
        b2 /= a0
        a1 /= a0
        a2 /= a0

        out = [0.0] * len(raw_signal)
        x1 = x2 = y1 = y2 = 0.0
        for idx, x0 in enumerate(raw_signal):
            y0 = b0 * x0 + b2 * x2 - a1 * y1 - a2 * y2
            out[idx] = y0
            x2, x1 = x1, x0
            y2, y1 = y1, y0
        return out

    # 1. Acoustic Impulse-Based Mechanical Typewriter Keystrokes (5 zones x 3 variations)
    for zone_idx in range(5):
        for var_idx in range(3):
            path = BASKET_SOUNDS[zone_idx][var_idx]
            if os.path.exists(path):
                continue

            rng = random.Random(500 + zone_idx * 17 + var_idx * 31)
            duration = 0.075
            n = int(rate * duration)

            # Separate acoustic excitation buffers
            slug_exc = [0.0] * n     # Steel slug hitting rubber platen + paper
            chassis_exc = [0.0] * n  # Cast-iron body & carriage rail shock
            escapement_exc = [0.0] * n  # Gear tooth escapement + return clatter

            # Timing varies slightly by basket zone (center = faster, outer = wider arc) and strike variation
            impact_s = int(rate * (0.005 + zone_idx * 0.001 + var_idx * 0.0005))
            escapement_s = impact_s + int(rate * 0.004)
            return_s = int(rate * (0.034 + zone_idx * 0.002 + var_idx * 0.0025))

            # A. Initial key-lever linkage click (0 - 3ms)
            for i in range(int(rate * 0.003)):
                t = i / rate
                chassis_exc[i] += rng.uniform(-1.0, 1.0) * 0.45 * math.exp(-t * 900)

            # B. Hard steel type-slug striking paper on vulcanized rubber platen
            # Acoustic signature: ~1.5ms broadband crack + 4ms dense rubber/paper thump
            for i in range(impact_s, min(n, impact_s + int(rate * 0.018))):
                ti = (i - impact_s) / rate
                # Ultra-short impulse spike (the "crack" of steel hitting ribbon/paper)
                crack = rng.uniform(-1.0, 1.0) * (1.4 if ti < 0.0012 else 0.35) * math.exp(-ti * 420)
                slug_exc[i] += crack
                chassis_exc[i] += rng.uniform(-1.0, 1.0) * 0.85 * math.exp(-ti * 260)

            # C. Escapement pawl tripping 1 tooth (~4ms after slug impact)
            for i in range(escapement_s, min(n, escapement_s + int(rate * 0.008))):
                te = (i - escapement_s) / rate
                escapement_exc[i] += rng.uniform(-1.0, 1.0) * 0.65 * math.exp(-te * 650)

            # D. Typebar falling back into slotted segment + key-cap return stop
            for i in range(return_s, min(n, return_s + int(rate * 0.022))):
                tr = (i - return_s) / rate
                # Double micro-rattle as the bar settles in the basket
                rattle_env = math.exp(-tr * 320) + (0.55 * math.exp(-(tr - 0.009) * 450) if tr > 0.009 else 0.0)
                escapement_exc[i] += rng.uniform(-1.0, 1.0) * 0.48 * rattle_env

            # Shape each buffer through physical body resonances (no pure sine tones!)
            # Platen + paper crackle centered around 1250 Hz - 1550 Hz
            platen_f = 1520 - zone_idx * 55 + (var_idx - 1) * 35
            platen_body = bandpass_filter(slug_exc, platen_f, q_factor=1.4)

            # Cast-iron frame & platen roller core thump around 260 Hz - 330 Hz
            frame_f = 320 - zone_idx * 14 + (var_idx - 1) * 10
            frame_thump = bandpass_filter(chassis_exc, frame_f, q_factor=2.1)

            # High-frequency steel linkage & segment clatter around 3800 Hz - 4400 Hz
            metal_f = 4300 - zone_idx * 140 + (var_idx - 1) * 90
            metal_clatter = bandpass_filter(escapement_exc, metal_f, q_factor=1.8)

            # Mix & normalize with crisp transient punch
            samples = []
            for i in range(n):
                mix = (
                    platen_body[i] * 2.6 +
                    frame_thump[i] * 2.4 +
                    metal_clatter[i] * 1.9 +
                    slug_exc[i] * 0.32  # Raw broadband transient snap
                )
                samples.append(mix)

            peak = max(abs(s) for s in samples) or 1.0
            samples = [(s / peak) * 0.92 for s in samples]
            _write_wav(path, samples, rate)

    # 2. Hollow Chassis Thud + Steel Spacebar Bail Clack
    if not os.path.exists(SPACE_SOUND):
        rng = random.Random(42)
        n = int(rate * 0.095)
        exc = [0.0] * n
        for i in range(n):
            t = i / rate
            # Heavy bar bottoming out at 0ms + spring return clack at 42ms
            exc[i] += rng.uniform(-1.0, 1.0) * 1.2 * math.exp(-t * 140)
            if t >= 0.042:
                tr = t - 0.042
                exc[i] += rng.uniform(-1.0, 1.0) * 0.55 * math.exp(-tr * 290)
        low_box = bandpass_filter(exc, 155, q_factor=2.4)
        mid_bar = bandpass_filter(exc, 620, q_factor=1.6)
        hi_clack = bandpass_filter(exc, 2800, q_factor=1.5)
        samples = [low_box[i] * 2.8 + mid_bar[i] * 1.5 + hi_clack[i] * 1.2 + exc[i] * 0.18 for i in range(n)]
        peak = max(abs(s) for s in samples) or 1.0
        _write_wav(SPACE_SOUND, [(s / peak) * 0.90 for s in samples], rate)

    # 3. Heavy Mechanical Basket-Shift / Caps Lock Latch ("ka-clink")
    if not os.path.exists(SHIFT_SOUND):
        rng = random.Random(61)
        n = int(rate * 0.095)
        exc = [0.0] * n
        latch_idx = int(rate * 0.038)
        for i in range(n):
            t = i / rate
            exc[i] += rng.uniform(-1.0, 1.0) * 0.95 * math.exp(-t * 130)
            if i >= latch_idx:
                tl = (i - latch_idx) / rate
                exc[i] += rng.uniform(-1.0, 1.0) * 1.15 * math.exp(-tl * 240)
        heavy_body = bandpass_filter(exc, 230, q_factor=2.2)
        latch_metal = bandpass_filter(exc, 2650, q_factor=2.5)
        samples = [heavy_body[i] * 2.5 + latch_metal[i] * 2.0 + exc[i] * 0.2 for i in range(n)]
        peak = max(abs(s) for s in samples) or 1.0
        _write_wav(SHIFT_SOUND, [(s / peak) * 0.88 for s in samples], rate)

    # 4. Mechanical Carriage Return: lever click -> fast ratchet zip -> solid end-stop klunk
    if not os.path.exists(RETURN_SOUND):
        rng = random.Random(77)
        n = int(rate * 0.34)
        samples = [0.0] * n
        stop_idx = int(rate * 0.23)

        for i in range(n):
            t = i / rate
            val = 0.0

            if t < 0.03:
                val += math.sin(2 * math.pi * 240 * t) * 0.55 * math.exp(-t * 140)
                val += rng.uniform(-1.0, 1.0) * 0.45 * math.exp(-t * 200)

            if 0.02 <= t <= 0.23:
                ts = t - 0.02
                tooth_rate = 58.0 - 40.0 * ts
                tooth = max(0.0, math.sin(2 * math.pi * tooth_rate * ts)) ** 6
                slide_noise = rng.uniform(-1.0, 1.0) * (0.22 + 0.38 * tooth)
                rail_hum = math.sin(2 * math.pi * (380 - 300 * ts) * ts) * 0.22 * tooth
                val += slide_noise + rail_hum

            if i >= stop_idx:
                tk_stop = (i - stop_idx) / rate
                thump_low = math.sin(2 * math.pi * 92 * tk_stop) * 0.9 * math.exp(-tk_stop * 55)
                thump_mid = math.sin(2 * math.pi * 210 * tk_stop) * 0.45 * math.exp(-tk_stop * 90)
                stop_click = rng.uniform(-1.0, 1.0) * 0.4 * math.exp(-tk_stop * 180)
                val += thump_low + thump_mid + stop_click

            samples[i] = val

        _write_wav(RETURN_SOUND, samples, rate)

    # 5. Correction Tape / Film Strip Sound (dry papery crinkle + crisp film snap)
    if not os.path.exists(ERASE_SOUND):
        rng = random.Random(55)
        n = int(rate * 0.085)
        samples = []
        prev = 0.0
        for i in range(n):
            t = i / rate
            white = rng.uniform(-1.0, 1.0)
            crinkle = white - 0.85 * prev
            prev = white
            env1 = math.sin(min(1.0, t / 0.045) * math.pi) * 0.55 if t < 0.045 else 0.0
            env2 = math.exp(-(t - 0.045) * 160) * 0.75 if t >= 0.045 else 0.0
            snap_tone = math.sin(2 * math.pi * 1150 * (t - 0.045)) * 0.25 * env2 if t >= 0.045 else 0.0
            samples.append(crinkle * (env1 + env2) + snap_tone)
        _write_wav(ERASE_SOUND, samples, rate)

    # 6. Fun Rubber Stamp ("ka-chunk" ink-pad press + bouncy pop)
    if not os.path.exists(STAMP_SOUND):
        rng = random.Random(33)
        n = int(rate * 0.14)
        samples = []
        pop_idx = int(rate * 0.055)
        for i in range(n):
            t = i / rate
            down = math.sin(2 * math.pi * (160 - 600 * t) * t) * 0.65 * math.exp(-t * 65)
            squish = rng.uniform(-1.0, 1.0) * 0.22 * math.exp(-t * 90)
            val = down + squish

            if i >= pop_idx:
                tp = (i - pop_idx) / rate
                pop_freq = 260 + 3200 * tp
                pop = math.sin(2 * math.pi * pop_freq * tp) * 0.75 * math.exp(-tp * 42)
                val += pop
            samples.append(val)
        _write_wav(STAMP_SOUND, samples, rate)

    # 7. Crisp Platen Paper-Feed Ratchet Tick (per line rolled)
    if not os.path.exists(PLATEN_TICK_SOUND):
        rng = random.Random(91)
        n = int(rate * 0.022)
        exc = [rng.uniform(-1.0, 1.0) * math.exp(-(i / rate) * 340) for i in range(n)]
        gear = bandpass_filter(exc, 1650, q_factor=2.4)
        peak = max(abs(s) for s in gear) or 1.0
        _write_wav(PLATEN_TICK_SOUND, [(s / peak) * 0.75 for s in gear], rate)

    # 8. Bottom-of-Page Red Warning Band Platen Ratchet (tighter, higher brass tension click)
    if not os.path.exists(PLATEN_WARN_SOUND):
        rng = random.Random(92)
        n = int(rate * 0.028)
        exc = [rng.uniform(-1.0, 1.0) * math.exp(-(i / rate) * 260) for i in range(n)]
        brass = bandpass_filter(exc, 2850, q_factor=3.5)
        peak = max(abs(s) for s in brass) or 1.0
        _write_wav(PLATEN_WARN_SOUND, [(s / peak) * 0.85 for s in brass], rate)


# --- Audio Playback ---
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

def play_key_for_char(ch):
    zone = BASKET_ZONES.get(ch.lower(), 2)
    variation = random.randint(0, 2)
    play_sound(BASKET_SOUNDS[zone][variation])

# --- Cross-Platform Offline Text-to-Speech & "Uh-oh" Cue ---
tts_process = None
speech_enabled = True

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
    if not speech_enabled or not phrase:
        return
    clean = " ".join(str(phrase).split()).strip()
    if not clean:
        return

    stop_speech()
    system = platform.system()
    try:
        if system == "Linux" and TTS_CMD:
            if TTS_CMD in ("espeak-ng", "espeak"):
                tts_process = subprocess.Popen(
                    [TTS_CMD, "-s", str(speed), "-p", str(pitch), clean],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                tts_process = subprocess.Popen(
                    [TTS_CMD, clean],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        elif system == "Darwin":
            tts_process = subprocess.Popen(
                ["say", "-r", "165", clean],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        elif system == "Windows":
            safe_phrase = clean.replace("'", "''")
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

def play_uh_oh():
    global tts_process
    if not speech_enabled:
        return
    stop_speech()
    if platform.system() == "Linux" and shutil.which("espeak-ng"):
        try:
            tts_process = subprocess.Popen(
                ["espeak-ng", "-v", "en-us+f3", "-s", "195", "-p", "65", "[['?V:?oU]]"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return
        except Exception:
            pass
    speak_text("Uh oh!", speed="175", pitch="65")

def speak_word_before_cursor():
    before = text_area.get("insert linestart", tk.INSERT)
    m = re.search(r"([A-Za-z0-9']+)$", before)
    if m:
        speak_text(m.group(1), speed="155", pitch="62")

# --- Combined Font Tag Helper (Pitch + Mutually Exclusive Bold / Italic / Underline) ---
def make_style_tag(pitch, style):
    return f"style_{pitch}_{style}"

def get_active_tag():
    return make_style_tag(current_pitch, active_style)

def parse_tag_parts(tag_name):
    # Returns (pitch, style) where style is "none", "bold", "italic", or "underline"
    pitch = "elite" if tag_name.startswith("style_elite_") else "pica"
    for s in ("bold", "italic", "underline"):
        if tag_name.endswith(f"_{s}"):
            return pitch, s
    return pitch, "none"

def register_all_style_tags(widget, font_family, pica_size, elite_size):
    for pitch, sz in (("pica", pica_size), ("elite", elite_size)):
        for style in ("none", "bold", "italic", "underline"):
            tag = make_style_tag(pitch, style)
            fnt = tkfont.Font(
                family=font_family,
                size=sz,
                weight="bold" if style == "bold" else "normal",
                slant="italic" if style == "italic" else "roman",
                underline=(style == "underline"),
            )
            widget.tag_configure(tag, font=fnt)

def strip_all_style_tags(widget, start_idx, end_idx):
    for pitch in ("pica", "elite"):
        for style in ("none", "bold", "italic", "underline"):
            widget.tag_remove(make_style_tag(pitch, style), start_idx, end_idx)

# --- RTF Encoder & Decoder (US Letter + 0.75" Margins + Pitch + Mutually Exclusive Style) ---
def export_widget_to_rtf(widget):
    rtf_body = []
    index = "1.0"
    end_index = widget.index("end-1c")

    cur_p, cur_style = "pica", "none"

    while widget.compare(index, "<", end_index):
        tags = widget.tag_names(index)
        style_tag = next((t for t in tags if t.startswith("style_")), "style_pica_none")
        p, st = parse_tag_parts(style_tag)

        if p != cur_p:
            rtf_body.append("\\fs30 " if p == "elite" else "\\fs40 ")
            cur_p = p

        if st != cur_style:
            if cur_style == "bold":
                rtf_body.append("\\b0 ")
            elif cur_style == "italic":
                rtf_body.append("\\i0 ")
            elif cur_style == "underline":
                rtf_body.append("\\ulnone ")

            if st == "bold":
                rtf_body.append("\\b ")
            elif st == "italic":
                rtf_body.append("\\i ")
            elif st == "underline":
                rtf_body.append("\\ul ")
            cur_style = st

        char = widget.get(index)
        code = ord(char)
        if char == "\\":
            rtf_body.append("\\\\")
        elif char == "{":
            rtf_body.append("\\{")
        elif char == "}":
            rtf_body.append("\\}")
        elif char == "\n":
            rtf_body.append("\\par\n")
        elif code < 128:
            rtf_body.append(char)
        else:
            signed_code = code if code < 32768 else code - 65536
            rtf_body.append(f"\\u{signed_code}?")
        index = widget.index(f"{index}+1c")

    return (
        "{\\rtf1\\ansi\\deff0{\\fonttbl{\\f0 Courier New;}}\n"
        "\\paperw12240\\paperh15840\\margl1080\\margr1080\\margt1080\\margb1080\n"
        "\\fs40 " + "".join(rtf_body) + "\n}"
    )

def load_rtf_to_widget(rtf_data, widget, max_lines=None):
    widget.delete("1.0", tk.END)
    body = re.sub(r"^\{\\rtf1.*?(?=\\fs(?:30|38|40|44)\s?)", "", rtf_data, flags=re.DOTALL)
    body = body.rstrip("}\r\n ")
    body = body.replace("\\par\n", "\n").replace("\\par", "\n")

    def decode_unicode(match):
        val = int(match.group(1))
        if val < 0:
            val += 65536
        return chr(val)

    body = re.sub(r"\\u(-?\d+)\??", decode_unicode, body)
    body = body.replace("\\\\", "\\").replace("\\{", "{").replace("\\}", "}")

    if max_lines is not None:
        lines = body.splitlines()[:max_lines]
        body = "\n".join(lines)

    tokens = re.split(r"(\\(?:fs(?:30|38|40|44)|b0|b|i0|i|ulnone|ul)\s?)", body)
    p, st = "pica", "none"

    for tok in tokens:
        if not tok:
            continue
        cmd = tok.strip()
        if cmd == "\\fs30":
            p = "elite"
        elif cmd in ("\\fs38", "\\fs40", "\\fs44"):
            p = "pica"
        elif cmd == "\\b":
            st = "bold"
        elif cmd == "\\b0" and st == "bold":
            st = "none"
        elif cmd == "\\i":
            st = "italic"
        elif cmd == "\\i0" and st == "italic":
            st = "none"
        elif cmd == "\\ul":
            st = "underline"
        elif cmd == "\\ulnone" and st == "underline":
            st = "none"
        else:
            tag = make_style_tag(p, st)
            widget.insert(tk.END, tok, (tag,))

# --- Automatic Persistence (Paper-in-Platen Behavior) ---
def make_new_filename():
    return f"Story_{datetime.now().strftime('%Y%m%d_%H%M%S')}.rtf"

def save_state_pointer(filename):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write(filename)

def auto_save(force=False):
    global dirty, current_file
    if not current_file:
        current_file = make_new_filename()
        save_state_pointer(current_file)

    content = text_area.get("1.0", "end-1c")
    file_path = os.path.join(STORY_DIR, current_file)

    if not content.strip() and not os.path.exists(file_path):
        dirty = False
        return

    if dirty or force:
        with open(file_path, "w", encoding="ascii", errors="ignore") as f:
            f.write(export_widget_to_rtf(text_area))
        save_state_pointer(current_file)
        dirty = False

def periodic_autosave():
    auto_save(force=False)
    root.after(AUTOSAVE_MS, periodic_autosave)

def load_story_file(filename):
    global current_file, dirty
    file_path = os.path.join(STORY_DIR, filename)
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            raw_rtf = f.read()
        load_rtf_to_widget(raw_rtf, text_area)
        text_area.edit_reset()
        current_file = filename
        save_state_pointer(current_file)
        dirty = False
        file_badge.config(text=current_file)
        update_page_guides()

def restore_last_session():
    global current_file
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            last_name = f.read().strip()
        if last_name and os.path.exists(os.path.join(STORY_DIR, last_name)):
            load_story_file(last_name)
            return

    files = sorted(
        (f for f in os.listdir(STORY_DIR) if f.lower().endswith(".rtf") and not f.startswith("_")),
        key=lambda fn: os.path.getmtime(os.path.join(STORY_DIR, fn)),
        reverse=True,
    )
    if files:
        load_story_file(files[0])
    else:
        current_file = make_new_filename()
        save_state_pointer(current_file)
        file_badge.config(text=current_file)

# --- Real-Time US Letter Print Layout, Red Warning Band & Page Break Simulator ---
page_dividers = []

def clear_page_dividers():
    for div in page_dividers:
        div.destroy()
    page_dividers.clear()

def compute_letter_page_breaks():
    global in_red_warning_band
    end_line = int(text_area.index("end-1c").split(".")[0])
    cursor_idx = text_area.index(tk.INSERT)

    elite_spans = []
    for tag in text_area.tag_names():
        if tag.startswith("style_elite_"):
            ranges = text_area.tag_ranges(tag)
            for i in range(0, len(ranges), 2):
                elite_spans.append((str(ranges[i]), str(ranges[i + 1])))

    def is_elite(pos_str):
        for start, stop in elite_spans:
            if text_area.compare(pos_str, ">=", start) and text_area.compare(pos_str, "<", stop):
                return True
        return False

    y_used_pt = 0.0
    break_indices = []
    current_page_num = 1
    cursor_page = 1
    cursor_y_on_page = 0.0
    cursor_found = False

    for line_num in range(1, end_line + 1):
        line_text = text_area.get(f"{line_num}.0", f"{line_num}.end")

        if not line_text:
            active_pt = ELITE_PT if current_pitch == "elite" else PICA_PT
            line_h = active_pt * LINE_LEADING_RATIO
            if y_used_pt + line_h > PAGE_PRINT_HEIGHT_PT and y_used_pt > 0:
                current_page_num += 1
                break_indices.append((current_page_num, f"{line_num}.0"))
                y_used_pt = 0.0
            if not cursor_found and text_area.compare(cursor_idx, "<=", f"{line_num}.0"):
                cursor_page = current_page_num
                cursor_y_on_page = y_used_pt + line_h
                cursor_found = True
            y_used_pt += line_h
            continue

        char_specs = []
        for col, ch in enumerate(line_text):
            pos = f"{line_num}.{col}"
            pt = ELITE_PT if is_elite(pos) else PICA_PT
            w_ratio = 0.85 if ord(ch) > 127 else COURIER_WIDTH_RATIO
            char_specs.append((col, ch, pt, pt * w_ratio))

        wrapped_lines = []
        line_start_col = 0
        line_w = 0.0
        line_max_pt = 0.0

        i = 0
        n = len(char_specs)
        while i < n:
            col, ch, pt, w = char_specs[i]

            if ch != " ":
                word_end = i
                word_w = 0.0
                word_max_pt = 0.0
                while word_end < n and char_specs[word_end][1] != " ":
                    word_w += char_specs[word_end][3]
                    word_max_pt = max(word_max_pt, char_specs[word_end][2])
                    word_end += 1

                if line_w > 0 and line_w + word_w > PAGE_PRINT_WIDTH_PT:
                    wrapped_lines.append((line_start_col, col, line_max_pt))
                    line_start_col = col
                    line_w = 0.0
                    line_max_pt = 0.0

                if word_w > PAGE_PRINT_WIDTH_PT:
                    for k in range(i, word_end):
                        c_col, _, c_pt, c_w = char_specs[k]
                        if line_w > 0 and line_w + c_w > PAGE_PRINT_WIDTH_PT:
                            wrapped_lines.append((line_start_col, c_col, line_max_pt))
                            line_start_col = c_col
                            line_w = 0.0
                            line_max_pt = 0.0
                        line_w += c_w
                        line_max_pt = max(line_max_pt, c_pt)
                else:
                    line_w += word_w
                    line_max_pt = max(line_max_pt, word_max_pt)

                i = word_end
            else:
                if line_w + w > PAGE_PRINT_WIDTH_PT and line_w > 0:
                    wrapped_lines.append((line_start_col, col, line_max_pt))
                    line_start_col = col + 1
                    line_w = 0.0
                    line_max_pt = 0.0
                else:
                    line_w += w
                    line_max_pt = max(line_max_pt, pt)
                i += 1

        if line_start_col < n or not wrapped_lines:
            fallback_pt = line_max_pt if line_max_pt > 0 else (ELITE_PT if current_pitch == "elite" else PICA_PT)
            wrapped_lines.append((line_start_col, n, fallback_pt))

        for start_c, end_c, max_pt in wrapped_lines:
            line_h = max_pt * LINE_LEADING_RATIO
            if y_used_pt + line_h > PAGE_PRINT_HEIGHT_PT and y_used_pt > 0:
                current_page_num += 1
                break_indices.append((current_page_num, f"{line_num}.{start_c}"))
                y_used_pt = 0.0

            if not cursor_found and text_area.compare(cursor_idx, "<=", f"{line_num}.{end_c}"):
                cursor_page = current_page_num
                cursor_y_on_page = y_used_pt + line_h
                cursor_found = True

            y_used_pt += line_h

    if not cursor_found:
        cursor_page = current_page_num
        cursor_y_on_page = y_used_pt

    in_red_warning_band = cursor_y_on_page >= RED_BAND_THRESHOLD_PT

    return break_indices, current_page_num, cursor_page

def update_page_guides(event=None):
    clear_page_dividers()
    break_indices, total_pages, cursor_page = compute_letter_page_breaks()

    if in_red_warning_band:
        page_counter.config(text=f"Page {cursor_page} of {total_pages} (End Soon)", fg="#b71c1c")
    else:
        page_counter.config(text=f"Page {cursor_page} of {total_pages}", fg="#4a4031")

    widget_width = text_area.winfo_width()
    if widget_width < 100:
        return

    for next_page_num, tk_idx in break_indices:
        bbox = text_area.dlineinfo(tk_idx)
        if bbox:
            y_pos = bbox[1] - 2
            bar = tk.Frame(text_area, bg="#c9b995", height=20)
            bar.place(x=0, y=y_pos, width=widget_width)
            tk.Label(
                bar,
                text=f"✂ - - - - - - - - - - - -   PAGE {next_page_num} STARTS HERE (US LETTER)   - - - - - - - - - - - - ✂",
                font=("Courier", 9, "bold"),
                bg="#e3d5b4",
                fg="#6b5b41",
            ).pack(fill=tk.BOTH, expand=True)
            page_dividers.append(bar)

# --- Platen Paper-Feed Ratchet Handler ---
def check_platen_ratchet(play_click=True):
    global last_visual_line
    update_page_guides()
    cur_disp = text_area.count("1.0", tk.INSERT, "displaylines")
    vis_line = cur_disp[0] if cur_disp else 0
    if vis_line != last_visual_line:
        last_visual_line = vis_line
        if play_click:
            play_sound(PLATEN_WARN_SOUND if in_red_warning_band else PLATEN_TICK_SOUND)

def on_platen_scroll(direction):
    text_area.yview_scroll(direction, "units")
    play_sound(PLATEN_WARN_SOUND if in_red_warning_band else PLATEN_TICK_SOUND)
    root.after_idle(update_page_guides)

# --- Parent Math Gate Helper ---
def pass_parent_gate(action_label, parent_win=None):
    if parent_win is None:
        parent_win = root
    a, b = random.randint(4, 9), random.randint(4, 9)
    answer = simpledialog.askinteger(
        "Parent Check", f"To {action_label}, solve:  {a} + {b} = ?", parent=parent_win
    )
    return answer == a + b

# --- UI Actions & Mutually Exclusive Formatting (Plus Selection Support) ---
def refresh_style_buttons():
    bold_btn.config(bg="#2b2b2b" if active_style == "bold" else "#9e937d")
    italic_btn.config(bg="#2b2b2b" if active_style == "italic" else "#9e937d")
    underline_btn.config(bg="#2b2b2b" if active_style == "underline" else "#9e937d")

def apply_selection_transform(new_pitch=None, new_style=None):
    """Applies pitch or style changes to highlighted text while preserving the other attribute."""
    global dirty
    if not text_area.tag_ranges(tk.SEL):
        return False

    sel_start = text_area.index(tk.SEL_FIRST)
    sel_end = text_area.index(tk.SEL_LAST)
    idx = sel_start

    while text_area.compare(idx, "<", sel_end):
        next_idx = text_area.index(f"{idx}+1c")
        tags = text_area.tag_names(idx)
        existing_tag = next((t for t in tags if t.startswith("style_")), "style_pica_none")
        p, st = parse_tag_parts(existing_tag)

        target_p = new_pitch if new_pitch is not None else p
        target_st = new_style if new_style is not None else st

        strip_all_style_tags(text_area, idx, next_idx)
        text_area.tag_add(make_style_tag(target_p, target_st), idx, next_idx)
        idx = next_idx

    dirty = True
    update_page_guides()
    return True

def toggle_type_pitch():
    global current_pitch
    if current_pitch == "pica":
        current_pitch = "elite"
        pitch_btn.config(text="Aa small", bg="#455a64")
    else:
        current_pitch = "pica"
        pitch_btn.config(text="Aa BIG", bg="#2b2b2b")

    apply_selection_transform(new_pitch=current_pitch)
    play_sound(SHIFT_SOUND)
    update_page_guides()
    text_area.focus_set()

def undo_action():
    global dirty
    try:
        text_area.edit_undo()
        dirty = True
        check_platen_ratchet(play_click=False)
        play_uh_oh()
    except tk.TclError:
        play_sound(ERASE_SOUND)
    text_area.focus_set()

def toggle_speech():
    global speech_enabled
    speech_enabled = not speech_enabled
    if speech_enabled:
        voice_btn.config(text="🔊 Voice", bg="#00897b")
        speak_text("Voice on")
    else:
        voice_btn.config(text="🔇 Muted", bg="#8d826c")
        stop_speech()
    text_area.focus_set()

def read_entire_page():
    content = text_area.get("1.0", "end-1c").strip()
    if content:
        # Strip decorative symbol stamps before reading words aloud
        spoken = re.sub(r"[★♥☺☀♫✿⚡✔]+", " ", content)
        speak_text(spoken, speed="145", pitch="60")
    else:
        speak_text("The page is blank. Type some words first!")
    text_area.focus_set()

def select_style(target_style):
    global active_style
    # Clicking the already-active button turns formatting off; clicking another switches exclusively
    active_style = "none" if active_style == target_style else target_style
    refresh_style_buttons()
    apply_selection_transform(new_style=active_style)
    play_sound(SHIFT_SOUND)
    text_area.focus_set()

def insert_tagged_text(text_str):
    global dirty
    if text_area.tag_ranges(tk.SEL):
        text_area.delete(tk.SEL_FIRST, tk.SEL_LAST)
    tag = get_active_tag()
    text_area.insert(tk.INSERT, text_str, (tag,))
    dirty = True
    check_platen_ratchet(play_click=False)

def on_key_press(event):
    if event.keysym in ("Shift_L", "Shift_R", "Caps_Lock"):
        play_sound(SHIFT_SOUND)
        return
    if event.keysym in ("Up", "Down", "Prior", "Next"):
        root.after_idle(lambda: check_platen_ratchet(play_click=True))
        return
    if event.keysym == "Return":
        speak_word_before_cursor()
        text_area.edit_separator()
        play_sound(RETURN_SOUND)
        return
    if event.keysym == "space":
        speak_word_before_cursor()
        text_area.edit_separator()
        play_sound(SPACE_SOUND)
        insert_tagged_text(" ")
        return "break"
    if event.keysym in ("BackSpace", "Delete"):
        text_area.edit_separator()
        play_sound(ERASE_SOUND)
        return
    if len(event.char) == 1 and event.char.isprintable() and not (event.state & 0x4):
        play_key_for_char(event.char)
        insert_tagged_text(event.char)
        return "break"

def on_key_release(event):
    global dirty
    if event.keysym in ("Return", "BackSpace", "Delete"):
        dirty = True
        check_platen_ratchet(play_click=False)

def insert_symbol(symbol):
    insert_tagged_text(symbol)
    text_area.focus_set()
    play_sound(STAMP_SOUND)

def reset_to_blank_sheet(play_return=True):
    global current_file, dirty
    text_area.edit_reset()
    text_area.delete("1.0", tk.END)
    current_file = make_new_filename()
    save_state_pointer(current_file)
    dirty = False
    file_badge.config(text=current_file)
    if play_return:
        play_sound(RETURN_SOUND)
    check_platen_ratchet(play_click=False)

def new_story():
    auto_save(force=True)
    reset_to_blank_sheet(play_return=True)
    text_area.focus_set()

def quit_app():
    auto_save(force=True)
    stop_speech()
    root.destroy()

def open_story_stack():
    auto_save(force=True)

    def get_story_files():
        return sorted(
            (f for f in os.listdir(STORY_DIR) if f.lower().endswith(".rtf") and not f.startswith("_")),
            key=lambda fn: os.path.getmtime(os.path.join(STORY_DIR, fn)),
            reverse=True,
        )

    if not get_story_files():
        messagebox.showinfo("Open Story", "No saved stories yet!", parent=root)
        text_area.focus_set()
        return

    picker = tk.Toplevel(root)
    picker.title("Pick a Paper from the Stack")
    picker.geometry("620x480")
    picker.configure(bg="#e8dec5")
    picker.transient(root)
    picker.grab_set()

    header = tk.Frame(picker, bg="#e8dec5", pady=8)
    header.pack(fill=tk.X)
    tk.Label(
        header, text="Tap a Page to Load It:", font=("Courier", 15, "bold"), bg="#e8dec5", fg="#3b3222"
    ).pack(side=tk.LEFT, padx=16)
    tk.Button(
        header, text="Cancel", command=lambda: (picker.destroy(), text_area.focus_set()),
        font=("Courier", 12, "bold"), bg="#8d826c", fg="white", padx=12, pady=3, bd=0
    ).pack(side=tk.RIGHT, padx=16)

    canvas = tk.Canvas(picker, bg="#e8dec5", highlightthickness=0)
    scrollbar = tk.Scrollbar(picker, orient="vertical", command=canvas.yview)
    stack_frame = tk.Frame(canvas, bg="#e8dec5")

    stack_frame.bind(
        "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    canvas.create_window((0, 0), window=stack_frame, anchor="nw", width=582)
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0), pady=(0, 10))
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=(0, 10))

    def choose_file(fn):
        load_story_file(fn)
        play_sound(RETURN_SOUND)
        picker.destroy()
        text_area.focus_set()

    def delete_file_card(fn):
        if not pass_parent_gate(f"delete {fn}", parent_win=picker):
            return
        target_path = os.path.join(STORY_DIR, fn)
        try:
            if os.path.exists(target_path):
                os.remove(target_path)
            play_sound(ERASE_SOUND)
            if fn == current_file:
                reset_to_blank_sheet(play_return=False)
            render_cards()
        except Exception as e:
            messagebox.showerror("Delete Error", f"Could not delete file: {e}", parent=picker)

    def render_cards():
        for child in stack_frame.winfo_children():
            child.destroy()

        files = get_story_files()
        if not files:
            picker.destroy()
            text_area.focus_set()
            return

        for fn in files:
            full_path = os.path.join(STORY_DIR, fn)
            try:
                with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                    raw_rtf = f.read()
            except Exception:
                continue

            shadow = tk.Frame(stack_frame, bg="#c5b89a", padx=2, pady=2)
            shadow.pack(fill=tk.X, padx=10, pady=6)

            card = tk.Frame(shadow, bg="#fdf6e3", padx=12, pady=8, cursor="hand2")
            card.pack(fill=tk.BOTH, expand=True)

            preview = tk.Text(
                card,
                font=(mono_family, 12),
                bg="#fdf6e3",
                fg="#2b2b2b",
                height=3,
                wrap=tk.WORD,
                borderwidth=0,
                highlightthickness=0,
                cursor="hand2",
            )
            register_all_style_tags(preview, mono_family, pica_size=12, elite_size=9)
            load_rtf_to_widget(raw_rtf, preview, max_lines=3)
            if not preview.get("1.0", "end-1c").strip():
                preview.insert("1.0", "(Blank page)")
            preview.config(state=tk.DISABLED)
            preview.pack(fill=tk.X)

            footer = tk.Frame(card, bg="#fdf6e3")
            footer.pack(fill=tk.X, pady=(5, 0))

            mod_str = datetime.fromtimestamp(os.path.getmtime(full_path)).strftime("%b %d, %I:%M %p")
            active_mark = " [CURRENT]" if fn == current_file else ""
            tk.Label(
                footer,
                text=f"{mod_str}{active_mark}",
                font=("Courier", 8, "bold"),
                bg="#fdf6e3",
                fg="#8c7d65",
            ).pack(side=tk.LEFT)

            tk.Button(
                footer,
                text="Delete",
                command=lambda f_name=fn: delete_file_card(f_name),
                font=("Courier", 8, "bold"),
                bg="#d9534f",
                fg="white",
                padx=7,
                pady=1,
                bd=0,
                cursor="hand2",
            ).pack(side=tk.RIGHT, padx=(8, 0))

            tk.Label(
                footer,
                text=fn,
                font=("Courier", 8),
                bg="#fdf6e3",
                fg="#a3947b",
            ).pack(side=tk.RIGHT)

            for widget_part in (card, preview, footer):
                widget_part.bind("<Button-1>", lambda e, f_name=fn: choose_file(f_name))

    render_cards()

def toddler_safe_print():
    auto_save(force=True)
    content = text_area.get("1.0", "end-1c").strip()
    if not content:
        return

    if not pass_parent_gate("print", parent_win=root):
        text_area.focus_set()
        return

    file_path = os.path.join(STORY_DIR, current_file)
    system = platform.system()
    try:
        if system == "Linux":
            res = subprocess.run(["which", "libreoffice"], capture_output=True)
            if res.returncode == 0:
                subprocess.Popen(["libreoffice", "--headless", "-p", file_path])
            else:
                temp_txt = os.path.join(STORY_DIR, "_print_temp.txt")
                with open(temp_txt, "w", encoding="utf-8") as tf:
                    tf.write(content)
                subprocess.Popen(["lp", temp_txt])
        elif system == "Windows":
            os.startfile(file_path, "print")
        elif system == "Darwin":
            subprocess.Popen(["lp", file_path])
        messagebox.showinfo("Printing", "Sent story to the printer!", parent=root)
    except Exception as e:
        messagebox.showerror("Print Error", f"Could not print: {e}", parent=root)
    text_area.focus_set()

# --- Generate Sounds on First Run ---
generate_typewriter_sounds()

# --- Main Window Setup (Optimized for 1024x600 & higher) ---
root = tk.Tk()
root.title("Kid Typewriter")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg="#e8dec5")

mono_family = pick_scalable_mono_font()

# Top Control Bar
top_bar = tk.Frame(root, bg="#dfd3b8", pady=6)
top_bar.pack(fill=tk.X)

btn_style = {"font": ("Courier", 11, "bold"), "fg": "white", "padx": 9, "pady": 3, "bd": 0, "takefocus": 0}

tk.Button(top_bar, text="New Page", command=new_story, bg="#ff9800", **btn_style).pack(side=tk.LEFT, padx=(6, 4))
tk.Button(top_bar, text="Open Stack", command=open_story_stack, bg="#2196f3", **btn_style).pack(side=tk.LEFT, padx=4)
tk.Button(top_bar, text="↶ Undo", command=undo_action, bg="#e67e22", **btn_style).pack(side=tk.LEFT, padx=4)

status_frame = tk.Frame(top_bar, bg="#dfd3b8")
status_frame.pack(side=tk.LEFT, expand=True)

page_counter = tk.Label(
    status_frame, text="Page 1 of 1", font=("Courier", 11, "bold"), bg="#dfd3b8", fg="#4a4031"
)
page_counter.pack()

file_badge = tk.Label(
    status_frame, text="", font=("Courier", 8), bg="#dfd3b8", fg="#8c7d65"
)
file_badge.pack()

tk.Button(top_bar, text="Quit", command=quit_app, bg="#e53935", **btn_style).pack(side=tk.RIGHT, padx=(4, 6))
tk.Button(top_bar, text="Print", command=toddler_safe_print, bg="#607d8b", **btn_style).pack(side=tk.RIGHT, padx=4)
voice_btn = tk.Button(top_bar, text="🔊 Voice", command=toggle_speech, bg="#00897b", **btn_style)
voice_btn.pack(side=tk.RIGHT, padx=4)
tk.Button(top_bar, text="Read Page", command=read_entire_page, bg="#16a085", **btn_style).pack(side=tk.RIGHT, padx=4)

# Fun Symbol Stamp Bar + Typeface Pitch & Mutually Exclusive Style Toggles
symbol_bar = tk.Frame(root, bg="#ede4ce", pady=5)
symbol_bar.pack(fill=tk.X)

tk.Label(symbol_bar, text="Stamps:", font=("Courier", 11, "bold"), bg="#ede4ce", fg="#555").pack(side=tk.LEFT, padx=6)

for sym, color in FUN_SYMBOLS:
    tk.Button(
        symbol_bar,
        text=sym,
        command=lambda s=sym: insert_symbol(s),
        font=("DejaVu Sans", 13, "bold"),
        bg=color,
        fg="white",
        width=2,
        bd=0,
        takefocus=0,
    ).pack(side=tk.LEFT, padx=2)

# Right-side Style & Pitch Controls
pitch_btn = tk.Button(
    symbol_bar,
    text="Aa BIG",
    command=toggle_type_pitch,
    font=("Courier", 10, "bold"),
    bg="#2b2b2b",
    fg="white",
    padx=8,
    pady=3,
    bd=0,
    takefocus=0,
)
pitch_btn.pack(side=tk.RIGHT, padx=(4, 8))

underline_btn = tk.Button(
    symbol_bar,
    text="U",
    command=lambda: select_style("underline"),
    font=(mono_family, 11, "bold underline"),
    bg="#9e937d",
    fg="white",
    width=2,
    pady=2,
    bd=0,
    takefocus=0,
)
underline_btn.pack(side=tk.RIGHT, padx=2)

italic_btn = tk.Button(
    symbol_bar,
    text="I",
    command=lambda: select_style("italic"),
    font=(mono_family, 11, "bold italic"),
    bg="#9e937d",
    fg="white",
    width=2,
    pady=2,
    bd=0,
    takefocus=0,
)
italic_btn.pack(side=tk.RIGHT, padx=2)

bold_btn = tk.Button(
    symbol_bar,
    text="B",
    command=lambda: select_style("bold"),
    font=(mono_family, 11, "bold"),
    bg="#9e937d",
    fg="white",
    width=2,
    pady=2,
    bd=0,
    takefocus=0,
)
bold_btn.pack(side=tk.RIGHT, padx=2)

# Paper Sheet Frame
paper_holder = tk.Frame(root, bg="#d8ccb0", padx=24, pady=10)
paper_holder.pack(expand=True, fill=tk.BOTH)

default_pica_font = tkfont.Font(family=mono_family, size=20)

text_area = tk.Text(
    paper_holder,
    font=default_pica_font,
    bg="#fdf6e3",
    fg="#2b2b2b",
    wrap=tk.WORD,
    padx=28,
    pady=22,
    borderwidth=2,
    relief=tk.FLAT,
    insertwidth=4,
    undo=True,
    autoseparators=False,
)
register_all_style_tags(text_area, mono_family, pica_size=20, elite_size=15)

text_area.pack(expand=True, fill=tk.BOTH)
text_area.focus_set()

text_area.bind("<KeyPress>", on_key_press)
text_area.bind("<KeyRelease>", on_key_release)
text_area.bind("<Configure>", update_page_guides)
text_area.bind("<ButtonRelease-1>", lambda e: check_platen_ratchet(play_click=False))

# Mouse wheel platen rolling
text_area.bind("<MouseWheel>", lambda e: (on_platen_scroll(-1 if e.delta > 0 else 1), "break")[1])
text_area.bind("<Button-4>", lambda e: (on_platen_scroll(-1), "break")[1])
text_area.bind("<Button-5>", lambda e: (on_platen_scroll(1), "break")[1])

# Restore last active document & start periodic autosave
root.after(100, restore_last_session)
root.after(AUTOSAVE_MS, periodic_autosave)

root.mainloop()
