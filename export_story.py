#!/usr/bin/env python3
"""
export_story.py
Grownup Story Exporter for KidStory (32-bit antiX Linux friendly).
Exports saved stories from ./stories/ to:
  1. Foldable Half-Sheet Booklet PDF (2-up saddle-stitch imposition for duplex printing)
  2. Cut-and-Staple Half-Sheet PDF (2-up sequential pages for single-sided printing)
  3. Optional Coloring Book Mode (converts illustrations to black-and-white line art)
  4. Email-ready narrated MP4 video (with bottom caption strip + voice/TTS audio)
  5. Single Page Illustration PNG (text-free, optional coloring book mode)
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

import colorsys
import json
import math
import os
import platform
import shutil
import subprocess
import tempfile
import textwrap
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk

LOGIC_W, LOGIC_H = 750, 420
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "story_assets")
MANIFEST_PATH = os.path.join(ASSETS_DIR, "manifest.json")
STORIES_DIR = os.path.join(BASE_DIR, "stories")
DEFAULT_EXPORT_DIR = (
    os.path.expanduser("~/Desktop")
    if os.path.isdir(os.path.expanduser("~/Desktop"))
    else os.path.join(BASE_DIR, "exports")
)

# US Letter Landscape at 150 DPI (low RAM footprint, crisp print quality)
SHEET_W, SHEET_H = 1650, 1275
HALF_W, HALF_H = SHEET_W // 2, SHEET_H

PEOPLE_IDS = {"princess", "king", "adv_wizard"}
SKIN_BASE_RGB = (250, 215, 160)  # #FAD7A0
SKIN_TONES = [
    (253, 235, 208),  # #FDEBD0 Fair
    (250, 215, 160),  # #FAD7A0 Warm Peach
    (224, 172, 105),  # #E0AC69 Golden Tan
    (165, 105, 79),   # #A5694F Medium Brown
    (110, 63, 42),    # #6E3F2A Deep Brown
]

PAINT_SWATCHES = [
    ((231, 76, 60), (192, 57, 43)),    # Red
    ((52, 152, 219), (41, 128, 185)),  # Blue
    ((46, 204, 113), (39, 174, 96)),   # Green
    ((155, 89, 182), (142, 68, 173)),  # Purple
    ((243, 156, 18), (211, 84, 0)),    # Gold / Orange
]

PROTECTED_RGBS = {
    (28, 40, 51), (44, 62, 80), (0, 0, 0), (255, 255, 255),
    (255, 253, 247), (236, 240, 241), (189, 195, 199), (149, 165, 166),
    (133, 193, 233), (174, 214, 241), (214, 234, 248), (93, 173, 226),
}


def load_person_prop_ids():
    ids = set(PEOPLE_IDS)
    if os.path.exists(MANIFEST_PATH):
        try:
            with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
                raw = json.load(f)
            for info in raw.get("themes", {}).values():
                for entry in info.get("props", []):
                    is_pers = entry[3] if len(entry) > 3 else entry[0].startswith("ppl_")
                    if is_pers:
                        ids.add(entry[0])
        except Exception:
            pass
    return ids


PERSON_PROP_IDS = load_person_prop_ids()


def is_person_prop(prop_id):
    return prop_id.startswith("ppl_") or prop_id in PERSON_PROP_IDS


def recolor_sticker_image(rgba_img, prop_id, color_idx):
    color_idx = int(color_idx) % 5
    if is_person_prop(prop_id):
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

    if color_idx == 0:
        return rgba_img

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
            hue_diff = min(abs(ph - src_h), 1.0 - abs(ph - src_h))
            if ps > 0.18 and hue_diff <= 0.09:
                ratio = pv / max(0.01, src_v)
                new_v = max(0.15, min(1.0, 0.88 * ratio))
                nr, ng, nb = colorsys.hsv_to_rgb(dst_h, dst_s, new_v)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    return out


def load_font(size, bold=False):
    system = platform.system()
    if system == "Windows":
        win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        candidates = [
            os.path.join(win_fonts, "arialbd.ttf" if bold else "arial.ttf"),
            os.path.join(win_fonts, "segoeuib.ttf" if bold else "segoeui.ttf"),
        ]
    elif system == "Darwin":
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


def to_coloring_lineart(rgb_img):
    """Extracts crisp, uniform 2px black outlines on white paper for coloring."""
    gray = rgb_img.convert("L")
    dilated = gray.filter(ImageFilter.MaxFilter(3))
    eroded = gray.filter(ImageFilter.MinFilter(3))
    edges = ImageChops.difference(dilated, eroded)
    inv = ImageOps.invert(edges)
    # Threshold at 232 so even subtle pastel boundaries (clouds, sheep) become solid lines
    return inv.point(lambda p: 0 if p < 232 else 255).convert("RGB")


def render_story_illustration(story_dir, page, coloring_mode=False):
    """Composites a page's background and scaled/flipped/recolored stickers at 750x420."""
    bg_type = page.get("bg_type", "theme")
    bg_val = page.get("bg_value", "blank")
    if bg_type == "custom":
        bg_path = os.path.join(story_dir, bg_val)
    else:
        bg_path = os.path.join(ASSETS_DIR, "backgrounds", f"{bg_val}.png")

    if os.path.exists(bg_path):
        canvas = Image.open(bg_path).convert("RGBA").resize((LOGIC_W, LOGIC_H), Image.Resampling.LANCZOS)
    else:
        canvas = Image.new("RGBA", (LOGIC_W, LOGIC_H), "#FFFDF7")

    for item in page.get("props", []):
        prop_path = os.path.join(ASSETS_DIR, "props", f"{item['id']}.png")
        if not os.path.exists(prop_path):
            continue
        pimg = Image.open(prop_path).convert("RGBA")
        pimg = recolor_sticker_image(pimg, item["id"], item.get("color_idx", 0))
        if item.get("flip"):
            pimg = ImageOps.mirror(pimg)
        sc = float(item.get("scale", 1.0))
        nw = max(16, int(pimg.width * sc))
        nh = max(16, int(pimg.height * sc))
        pimg = pimg.resize((nw, nh), Image.Resampling.LANCZOS)
        px = int(item["x"] - nw // 2)
        py = int(item["y"] - nh // 2)
        canvas.alpha_composite(pimg, (px, py))

    rgb = canvas.convert("RGB")
    if coloring_mode:
        rgb = to_coloring_lineart(rgb)
    return rgb


def render_half_page_cover(title, author, first_illus):
    """Renders a half-letter cover page (825x1275)."""
    card = Image.new("RGB", (HALF_W, HALF_H), "#FFFFFF")
    d = ImageDraw.Draw(card)

    # Decorative double border
    d.rectangle([36, 36, HALF_W - 36, HALF_H - 36], outline="#2C3E50", width=4)
    d.rectangle([48, 48, HALF_W - 48, HALF_H - 48], outline="#85C1E9", width=2)

    title_font = load_font(44, bold=True)
    sub_font = load_font(26, bold=False)

    # Wrapped title centered near top
    wrapped = textwrap.wrap(title.strip() or "My Story", width=22)[:3]
    ty = 110
    for line in wrapped:
        bbox = d.textbbox((0, 0), line, font=title_font)
        lw = bbox[2] - bbox[0]
        d.text(((HALF_W - lw) // 2, ty), line, fill="#1C2833", font=title_font)
        ty += 58

    # Framed cover illustration
    pic_w = HALF_W - 140
    pic_h = int(pic_w * (LOGIC_H / LOGIC_W))
    pic = first_illus.resize((pic_w, pic_h), Image.Resampling.LANCZOS)
    px = (HALF_W - pic_w) // 2
    py = max(ty + 40, 340)
    card.paste(pic, (px, py))
    d.rectangle([px - 3, py - 3, px + pic_w + 3, py + pic_h + 3], outline="#1C2833", width=3)

    # Author byline near bottom
    if author.strip():
        byline = f"By {author.strip()}"
        bbox = d.textbbox((0, 0), byline, font=sub_font)
        bw = bbox[2] - bbox[0]
        d.text(((HALF_W - bw) // 2, py + pic_h + 75), byline, fill="#34495E", font=sub_font)

    return card


def render_half_page_story(illus, text, page_num, total_pages):
    """Renders a single half-letter story page (825x1275) with illustration on top and text below."""
    card = Image.new("RGB", (HALF_W, HALF_H), "#FFFFFF")
    d = ImageDraw.Draw(card)

    margin = 54
    pic_w = HALF_W - margin * 2
    pic_h = int(pic_w * (LOGIC_H / LOGIC_W))
    pic = illus.resize((pic_w, pic_h), Image.Resampling.LANCZOS)
    card.paste(pic, (margin, 64))
    d.rectangle([margin - 2, 62, margin + pic_w + 2, 64 + pic_h + 2], outline="#1C2833", width=3)

    body_font = load_font(27, bold=False)
    num_font = load_font(20, bold=True)

    clean_txt = (text or "").strip()
    ty = 64 + pic_h + 48
    if clean_txt:
        for para in clean_txt.splitlines():
            lines = textwrap.wrap(para, width=38) or [""]
            for line in lines:
                if ty > HALF_H - 110:
                    break
                d.text((margin, ty), line, fill="#1C2833", font=body_font)
                ty += 40
            ty += 10

    p_label = f"{page_num}"
    bbox = d.textbbox((0, 0), p_label, font=num_font)
    pw = bbox[2] - bbox[0]
    d.text(((HALF_W - pw) // 2, HALF_H - 68), p_label, fill="#5D6D7E", font=num_font)
    return card


def compose_two_up_sheets(half_pages, cut_line=False):
    """Places pairs of half-pages onto 1650x1275 US Letter Landscape sheets."""
    blank_half = Image.new("RGB", (HALF_W, HALF_H), "#FFFFFF")
    padded = list(half_pages)
    if len(padded) % 2 == 1:
        padded.append(blank_half)

    sheets = []
    for i in range(0, len(padded), 2):
        sheet = Image.new("RGB", (SHEET_W, SHEET_H), "#FFFFFF")
        sheet.paste(padded[i], (0, 0))
        sheet.paste(padded[i + 1], (HALF_W, 0))
        d = ImageDraw.Draw(sheet)
        if cut_line:
            # Dashed cut guide down the center for single-sided flip book
            for y in range(20, SHEET_H - 20, 28):
                d.line([(HALF_W, y), (HALF_W, min(SHEET_H - 20, y + 14))], fill="#95A5A6", width=2)
        else:
            # Subtle fold tick marks at top and bottom for double-sided booklet
            d.line([(HALF_W, 12), (HALF_W, 34)], fill="#BDC3C7", width=2)
            d.line([(HALF_W, SHEET_H - 34), (HALF_W, SHEET_H - 12)], fill="#BDC3C7", width=2)
        sheets.append(sheet)
    return sheets


def impose_saddle_stitch(half_pages):
    """
    Reorders half-pages into saddle-stitch booklet signatures (multiples of 4)
    so printing double-sided (flip on short edge) and folding in half yields
    a properly ordered book.
    """
    blank_half = Image.new("RGB", (HALF_W, HALF_H), "#FFFFFF")
    pages = list(half_pages)
    while len(pages) % 4 != 0:
        pages.append(blank_half)

    n = len(pages)
    imposed = []
    for s in range(n // 4):
        # Front of sheet: [last - 2s, first + 2s]
        imposed.append(pages[n - 1 - 2 * s])
        imposed.append(pages[2 * s])
        # Back of sheet: [first + 2s + 1, last - 2s - 1]
        imposed.append(pages[2 * s + 1])
        imposed.append(pages[n - 2 - 2 * s])
    return imposed


def build_pdf(story_dir, meta, title, author, layout_mode, coloring_mode, out_pdf_path):
    pages_data = meta.get("pages", [])
    if not pages_data:
        raise ValueError("This story has no pages.")

    illustrations = [render_story_illustration(story_dir, p, coloring_mode=coloring_mode) for p in pages_data]
    half_pages = [render_half_page_cover(title, author, illustrations[0])]

    for idx, (p, illus) in enumerate(zip(pages_data, illustrations), start=1):
        half_pages.append(render_half_page_story(illus, p.get("text", ""), idx, len(pages_data)))

    if layout_mode == "booklet":
        ordered = impose_saddle_stitch(half_pages)
        sheets = compose_two_up_sheets(ordered, cut_line=False)
    else:
        sheets = compose_two_up_sheets(half_pages, cut_line=True)

    sheets[0].save(
        out_pdf_path,
        "PDF",
        resolution=150.0,
        save_all=True,
        append_images=sheets[1:],
    )


def render_video_frame(illus, caption_text, page_idx, total_pages):
    """Renders an 854x480 (16:9) frame with illustration on top and bottom caption strip."""
    vw, vh = 854, 480
    cap_h = 84
    stage_h = vh - cap_h

    frame = Image.new("RGB", (vw, vh), "#17202A")
    # Fit 750x420 illustration proportionally inside 854x396
    pic = ImageOps.pad(illus, (vw, stage_h), method=Image.Resampling.LANCZOS, color="#17202A")
    frame.paste(pic, (0, 0))

    d = ImageDraw.Draw(frame)
    d.rectangle([0, stage_h, vw, vh], fill="#FFFDF7")
    d.line([(0, stage_h), (vw, stage_h)], fill="#F1C40F", width=3)

    cap_font = load_font(22, bold=False)
    num_font = load_font(15, bold=True)

    clean = " ".join((caption_text or "").strip().split())
    if clean:
        lines = textwrap.wrap(clean, width=62)[:2]
        ty = stage_h + (14 if len(lines) == 2 else 26)
        for line in lines:
            bbox = d.textbbox((0, 0), line, font=cap_font)
            lw = bbox[2] - bbox[0]
            d.text(((vw - lw) // 2, ty), line, fill="#1C2833", font=cap_font)
            ty += 30
    else:
        badge = f"Page {page_idx} of {total_pages}"
        bbox = d.textbbox((0, 0), badge, font=num_font)
        bw = bbox[2] - bbox[0]
        d.text(((vw - bw) // 2, stage_h + 30), badge, fill="#7F8C8D", font=num_font)

    return frame

def _synthesize_tts_wav(text, out_wav_path):
    """Generates a narrated WAV file using espeak-ng (Linux), say (macOS), or SAPI (Windows)."""
    system = platform.system()
    if system == "Linux":
        for cmd in ("espeak-ng", "espeak"):
            if shutil.which(cmd):
                subprocess.run(
                    [cmd, "-s", "145", "-p", "55", "-w", out_wav_path, text],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                return os.path.exists(out_wav_path) and os.path.getsize(out_wav_path) > 512
    elif system == "Darwin" and shutil.which("say"):
        aiff_path = out_wav_path + ".aiff"
        subprocess.run(
            ["say", "-r", "160", "-o", aiff_path, text],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if os.path.exists(aiff_path):
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", aiff_path, "-ar", "16000", "-ac", "1", out_wav_path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                os.remove(aiff_path)
            except OSError:
                pass
            return os.path.exists(out_wav_path) and os.path.getsize(out_wav_path) > 512
    elif system == "Windows":
        safe_text = text.replace("'", "''")
        safe_path = out_wav_path.replace("'", "''")
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$s.Rate = 0; "
            f"$s.SetOutputToWaveFile('{safe_path}'); "
            f"$s.Speak('{safe_text}'); "
            "$s.Dispose()"
        )
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_script],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
        )
        return os.path.exists(out_wav_path) and os.path.getsize(out_wav_path) > 512
    return False


def build_email_video(story_dir, meta, title, author, out_mp4_path):
    if shutil.which("ffmpeg") is None:
        system = platform.system()
        if system == "Windows":
            hint = "Install it with:\n\nwinget install Gyan.FFmpeg"
        elif system == "Darwin":
            hint = "Install it with:\n\nbrew install ffmpeg"
        else:
            hint = "Install it in a terminal with:\n\nsudo apt update && sudo apt install ffmpeg"
        raise RuntimeError(f"ffmpeg is not installed.\n{hint}")

    pages_data = meta.get("pages", [])
    if not pages_data:
        raise ValueError("This story has no pages.")

    with tempfile.TemporaryDirectory(prefix="kidstory_vid_") as tmpdir:
        segment_paths = []

        # Title card (3 seconds)
        first_illus = render_story_illustration(story_dir, pages_data[0], coloring_mode=False)
        cover_sub = f"{title} — By {author}" if author.strip() else title
        title_frame = render_video_frame(first_illus, cover_sub, 0, len(pages_data))
        title_png = os.path.join(tmpdir, "seg_000.png")
        title_mp4 = os.path.join(tmpdir, "seg_000.mp4")
        title_frame.save(title_png)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-loop", "1", "-framerate", "2", "-i", title_png,
                "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono",
                "-t", "3",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "64k", "-shortest",
                title_mp4,
            ],
            check=True,
        )
        segment_paths.append(title_mp4)

        for idx, page in enumerate(pages_data, start=1):
            illus = render_story_illustration(story_dir, page, coloring_mode=False)
            txt = (page.get("text") or "").strip()
            frame = render_video_frame(illus, txt, idx, len(pages_data))
            png_path = os.path.join(tmpdir, f"seg_{idx:03d}.png")
            seg_mp4 = os.path.join(tmpdir, f"seg_{idx:03d}.mp4")
            frame.save(png_path)

            wav_name = page.get("voice_file") or f"page_{idx:02d}.wav"
            wav_path = os.path.join(story_dir, wav_name)
            has_voice = os.path.exists(wav_path) and os.path.getsize(wav_path) > 1024

            audio_input = None

            if has_voice:
                audio_input = wav_path
            elif txt:
                tts_wav = os.path.join(tmpdir, f"tts_{idx:03d}.wav")
                if _synthesize_tts_wav(txt, tts_wav):
                    audio_input = tts_wav

            if audio_input:
                cmd = [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-loop", "1", "-framerate", "2", "-i", png_path,
                    "-i", audio_input,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "16000", "-ac", "1", "-b:a", "64k",
                    "-shortest",
                    seg_mp4,
                ]
            else:
                cmd = [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-loop", "1", "-framerate", "2", "-i", png_path,
                    "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono",
                    "-t", "4",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "64k", "-shortest",
                    seg_mp4,
                ]

            subprocess.run(cmd, check=True)
            segment_paths.append(seg_mp4)

        concat_txt = os.path.join(tmpdir, "concat.txt")
        with open(concat_txt, "w", encoding="utf-8") as f:
            for sp in segment_paths:
                f.write(f"file '{sp}'\n")

        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", concat_txt,
                "-c", "copy",
                out_mp4_path,
            ],
            check=True,
        )


class StoryExporterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("KidStory — Grownup Export & Print Tool")
        self.root.geometry("820x610")
        self.root.configure(bg="#2C3E50")

        self.stories = []
        self.selected_idx = None
        self.thumb_photo = None

        self.title_var = tk.StringVar(value="My Story")
        self.author_var = tk.StringVar(value="")
        self.pdf_layout_var = tk.StringVar(value="booklet")
        self.coloring_var = tk.BooleanVar(value=False)

        self.png_page_var = tk.IntVar(value=1)
        self.png_coloring_var = tk.BooleanVar(value=False)

        self.build_ui()
        self.scan_stories()

    def build_ui(self):
        hdr = tk.Frame(self.root, bg="#1B2631", height=54)
        hdr.pack(side="top", fill="x")
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="KidStory — Print & Share Exporter",
            bg="#1B2631", fg="#F7DC6F", font=("Sans", 15, "bold")
        ).pack(side="left", padx=16, pady=12)

        tk.Button(
            hdr, text="Refresh List", bg="#3498DB", fg="white",
            font=("Sans", 10, "bold"), bd=0, padx=10, pady=5,
            command=self.scan_stories
        ).pack(side="right", padx=14, pady=10)

        body = tk.Frame(self.root, bg="#2C3E50")
        body.pack(fill="both", expand=True, padx=14, pady=10)

        # Left column: Story list
        left = tk.Frame(body, bg="#ECF0F1", width=270, bd=2, relief="groove")
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        tk.Label(
            left, text="Saved Stories", bg="#34495E", fg="white",
            font=("Sans", 11, "bold"), pady=6
        ).pack(fill="x")

        self.listbox = tk.Listbox(
            left, font=("Sans", 11), bg="white", fg="#1C2833",
            selectbackground="#3498DB", selectforeground="white", bd=0
        )
        self.listbox.pack(fill="both", expand=True, padx=4, pady=4)
        self.listbox.bind("<<ListboxSelect>>", self.on_select_story)

        # Right column: Preview + Metadata + Export Options
        right = tk.Frame(body, bg="#ECF0F1", bd=2, relief="groove")
        right.pack(side="right", fill="both", expand=True)

        top_info = tk.Frame(right, bg="#ECF0F1")
        top_info.pack(fill="x", padx=12, pady=8)

        self.preview_lbl = tk.Label(
            top_info, text="No Preview", bg="#BDC3C7", fg="#2C3E50",
            width=26, height=8, font=("Sans", 10, "bold")
        )
        self.preview_lbl.pack(side="left", padx=(0, 12))

        meta_form = tk.Frame(top_info, bg="#ECF0F1")
        meta_form.pack(side="left", fill="both", expand=True)

        tk.Label(meta_form, text="Book Title:", bg="#ECF0F1", fg="#2C3E50", font=("Sans", 10, "bold")).pack(anchor="w")
        tk.Entry(meta_form, textvariable=self.title_var, font=("Sans", 12)).pack(fill="x", pady=(2, 6))

        tk.Label(meta_form, text="Author Byline (Optional):", bg="#ECF0F1", fg="#2C3E50", font=("Sans", 10, "bold")).pack(anchor="w")
        tk.Entry(meta_form, textvariable=self.author_var, font=("Sans", 12)).pack(fill="x", pady=(2, 4))

        self.meta_summary_lbl = tk.Label(
            meta_form, text="", bg="#ECF0F1", fg="#5D6D7E", font=("Sans", 9, "italic")
        )
        self.meta_summary_lbl.pack(anchor="w", pady=(2, 0))

        # PDF Options Box
        pdf_box = tk.LabelFrame(
            right, text=" Printable PDF Options (US Letter Landscape) ",
            bg="#ECF0F1", fg="#1B4F72", font=("Sans", 11, "bold"), padx=10, pady=6
        )
        pdf_box.pack(fill="x", padx=12, pady=(2, 6))

        tk.Radiobutton(
            pdf_box,
            text="Foldable Half-Sheet Booklet (Double-sided: fold in half & staple spine)",
            variable=self.pdf_layout_var,
            value="booklet",
            bg="#ECF0F1",
            fg="#1C2833",
            font=("Sans", 10),
        ).pack(anchor="w")

        tk.Radiobutton(
            pdf_box,
            text="2-Per-Page Flip Book (Single-sided: cut down center line & staple left edge)",
            variable=self.pdf_layout_var,
            value="cut_flip",
            bg="#ECF0F1",
            fg="#1C2833",
            font=("Sans", 10),
        ).pack(anchor="w", pady=(2, 2))

        pdf_bottom = tk.Frame(pdf_box, bg="#ECF0F1")
        pdf_bottom.pack(fill="x", pady=(2, 0))

        tk.Checkbutton(
            pdf_bottom,
            text="Coloring Book Mode (black-and-white outlines)",
            variable=self.coloring_var,
            bg="#ECF0F1",
            fg="#8E44AD",
            font=("Sans", 10, "bold"),
        ).pack(side="left")

        tk.Button(
            pdf_bottom,
            text="Export Printable PDF...",
            bg="#27AE60",
            fg="white",
            font=("Sans", 10, "bold"),
            bd=0,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self.export_pdf_clicked,
        ).pack(side="right")

        # Video Export Box
        vid_box = tk.LabelFrame(
            right, text=" Email-Ready Video Export (MP4) ",
            bg="#ECF0F1", fg="#1B4F72", font=("Sans", 11, "bold"), padx=10, pady=6
        )
        vid_box.pack(fill="x", padx=12, pady=(0, 6))

        vid_row = tk.Frame(vid_box, bg="#ECF0F1")
        vid_row.pack(fill="x")

        tk.Label(
            vid_row,
            text="Small H.264 video with captions & voice/TTS.",
            bg="#ECF0F1",
            fg="#2C3E50",
            font=("Sans", 9),
        ).pack(side="left")

        tk.Button(
            vid_row,
            text="Export Video (MP4)...",
            bg="#E67E22",
            fg="white",
            font=("Sans", 10, "bold"),
            bd=0,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self.export_video_clicked,
        ).pack(side="right")

        # Single Page Illustration PNG Box
        png_box = tk.LabelFrame(
            right, text=" Single Page Illustration (PNG — No Text) ",
            bg="#ECF0F1", fg="#1B4F72", font=("Sans", 11, "bold"), padx=10, pady=6
        )
        png_box.pack(fill="x", padx=12, pady=(0, 8))

        png_top = tk.Frame(png_box, bg="#ECF0F1")
        png_top.pack(fill="x")

        tk.Label(
            png_top, text="Page #:", bg="#ECF0F1", fg="#2C3E50", font=("Sans", 10, "bold")
        ).pack(side="left")

        self.page_spin = tk.Spinbox(
            png_top,
            from_=1,
            to=1,
            width=4,
            textvariable=self.png_page_var,
            font=("Sans", 11),
            command=self.on_png_page_changed,
        )
        self.page_spin.pack(side="left", padx=(4, 12))
        self.page_spin.bind("<KeyRelease>", lambda _e: self.on_png_page_changed())

        tk.Checkbutton(
            png_top,
            text="Coloring Book Mode",
            variable=self.png_coloring_var,
            bg="#ECF0F1",
            fg="#8E44AD",
            font=("Sans", 10, "bold"),
            command=self.on_png_page_changed,
        ).pack(side="left")

        tk.Button(
            png_top,
            text="Export PNG...",
            bg="#2980B9",
            fg="white",
            font=("Sans", 10, "bold"),
            bd=0,
            padx=12,
            pady=5,
            cursor="hand2",
            command=self.export_png_clicked,
        ).pack(side="right")

        self.status_lbl = tk.Label(
            self.root, text="Select a story on the left to begin.",
            bg="#1B2631", fg="#ECF0F1", font=("Sans", 10), anchor="w", padx=12, pady=4
        )
        self.status_lbl.pack(side="bottom", fill="x")

    def scan_stories(self):
        self.stories.clear()
        self.listbox.delete(0, "end")

        if os.path.isdir(STORIES_DIR):
            for folder in sorted(os.listdir(STORIES_DIR), reverse=True):
                fpath = os.path.join(STORIES_DIR, folder)
                sjson = os.path.join(fpath, "story.json")
                if os.path.isfile(sjson):
                    try:
                        with open(sjson, "r", encoding="utf-8") as f:
                            meta = json.load(f)
                        self.stories.append((fpath, meta))
                        pcount = len(meta.get("pages", []))
                        self.listbox.insert("end", f"{meta.get('title', 'My Story')} ({pcount}p)")
                    except Exception:
                        pass

        if self.stories:
            self.listbox.selection_set(0)
            self.on_select_story()
        else:
            self.status_lbl.config(text="No saved stories found in ./stories/.")

    def _update_preview(self, page_idx_zero_based=0, coloring=False):
        if self.selected_idx is None:
            return
        folder, meta = self.stories[self.selected_idx]
        pages = meta.get("pages", [])
        if not pages:
            return
        idx = max(0, min(len(pages) - 1, page_idx_zero_based))
        img = render_story_illustration(folder, pages[idx], coloring_mode=coloring)
        img = img.resize((200, 112), Image.Resampling.LANCZOS)
        self.thumb_photo = ImageTk.PhotoImage(img)
        self.preview_lbl.config(image=self.thumb_photo, text="", width=200, height=112)

    def on_png_page_changed(self):
        if self.selected_idx is None:
            return
        try:
            pnum = int(self.png_page_var.get())
        except Exception:
            return
        self._update_preview(pnum - 1, coloring=self.png_coloring_var.get())

    def on_select_story(self, _event=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        self.selected_idx = sel[0]
        folder, meta = self.stories[self.selected_idx]
        self.title_var.set(meta.get("title", "My Story"))
        pages = meta.get("pages", [])
        max_p = max(1, len(pages))
        self.page_spin.config(from_=1, to=max_p)
        self.png_page_var.set(1)

        voice_count = sum(
            1 for i, p in enumerate(pages, start=1)
            if os.path.exists(os.path.join(folder, p.get("voice_file") or f"page_{i:02d}.wav"))
        )
        self.meta_summary_lbl.config(
            text=f"{len(pages)} pages • {voice_count} voice recording(s)"
        )
        self._update_preview(0, coloring=self.png_coloring_var.get())

    def _safe_slug(self):
        raw = self.title_var.get().strip() or "story"
        return "".join(c.lower() if c.isalnum() else "_" for c in raw).strip("_") or "story"

    def export_png_clicked(self):
        if self.selected_idx is None:
            return
        folder, meta = self.stories[self.selected_idx]
        pages = meta.get("pages", [])
        if not pages:
            messagebox.showerror("Export Error", "This story has no pages.", parent=self.root)
            return

        try:
            page_num = int(self.png_page_var.get())
        except Exception:
            page_num = 1
        page_num = max(1, min(len(pages), page_num))

        os.makedirs(DEFAULT_EXPORT_DIR, exist_ok=True)
        is_coloring = self.png_coloring_var.get()
        suffix = "_coloring" if is_coloring else ""
        default_name = f"{self._safe_slug()}_page_{page_num:02d}{suffix}.png"

        out_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save Page Illustration (PNG)",
            initialdir=DEFAULT_EXPORT_DIR,
            initialfile=default_name,
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png")],
        )
        if not out_path:
            return

        self.status_lbl.config(text=f"Rendering page {page_num} PNG...")
        self.root.update_idletasks()
        try:
            illus = render_story_illustration(folder, pages[page_num - 1], coloring_mode=is_coloring)
            illus.save(out_path, "PNG")
            self.status_lbl.config(text=f"Saved PNG: {out_path}")
            messagebox.showinfo(
                "Illustration Exported",
                f"Saved Page {page_num} illustration to:\n{out_path}",
                parent=self.root,
            )
        except Exception as exc:
            self.status_lbl.config(text="PNG export failed.")
            messagebox.showerror("Export Error", str(exc), parent=self.root)

    def export_pdf_clicked(self):
        if self.selected_idx is None:
            return
        folder, meta = self.stories[self.selected_idx]
        os.makedirs(DEFAULT_EXPORT_DIR, exist_ok=True)
        suffix = "_coloring" if self.coloring_var.get() else ""
        default_name = f"{self._safe_slug()}_{self.pdf_layout_var.get()}{suffix}.pdf"

        out_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save Printable PDF",
            initialdir=DEFAULT_EXPORT_DIR,
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
        )
        if not out_path:
            return

        self.status_lbl.config(text="Building PDF... please wait.")
        self.root.update_idletasks()
        try:
            build_pdf(
                folder,
                meta,
                self.title_var.get(),
                self.author_var.get(),
                self.pdf_layout_var.get(),
                self.coloring_var.get(),
                out_path,
            )
            self.status_lbl.config(text=f"Saved PDF: {out_path}")
            hint = (
                "Print double-sided (Flip on Short Edge), fold in half, and staple the center spine."
                if self.pdf_layout_var.get() == "booklet"
                else "Print single-sided, cut down the dashed center line, stack in order, and staple the left edge."
            )
            messagebox.showinfo("PDF Exported", f"Saved to:\n{out_path}\n\nPrinting tip:\n{hint}", parent=self.root)
        except Exception as exc:
            self.status_lbl.config(text="PDF export failed.")
            messagebox.showerror("Export Error", str(exc), parent=self.root)

    def export_video_clicked(self):
        if self.selected_idx is None:
            return
        folder, meta = self.stories[self.selected_idx]
        os.makedirs(DEFAULT_EXPORT_DIR, exist_ok=True)
        default_name = f"{self._safe_slug()}.mp4"

        out_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="Save Email Video (MP4)",
            initialdir=DEFAULT_EXPORT_DIR,
            initialfile=default_name,
            defaultextension=".mp4",
            filetypes=[("MP4 Video", "*.mp4")],
        )
        if not out_path:
            return

        self.status_lbl.config(text="Encoding MP4 video... this may take a few seconds.")
        self.root.update_idletasks()
        try:
            build_email_video(folder, meta, self.title_var.get(), self.author_var.get(), out_path)
            size_kb = os.path.getsize(out_path) // 1024
            self.status_lbl.config(text=f"Saved Video ({size_kb} KB): {out_path}")
            messagebox.showinfo(
                "Video Exported",
                f"Saved email-ready video ({size_kb} KB) to:\n{out_path}",
                parent=self.root,
            )
        except Exception as exc:
            self.status_lbl.config(text="Video export failed.")
            messagebox.showerror("Export Error", str(exc), parent=self.root)


if __name__ == "__main__":
    root = tk.Tk()
    app = StoryExporterApp(root)
    root.mainloop()
