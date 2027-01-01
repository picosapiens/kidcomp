#!/usr/bin/env python3
"""
build_story_assets.py
Generates cartoon backgrounds, 210 transparent stickers (21 per category =
3 full pages in Advanced Mode), and story_assets/manifest.json for KidStory.

Can also be imported as a library to render or save individual backgrounds
and stickers (or the entire asset set) at any positive scale factor:

    import build_story_assets as bsa

    bg = bsa.render_background("woods", scale=2)      # 1500x840 RGB Image
    prop = bsa.render_prop("rocket", scale=4)         # 384x384 RGBA Image
    bsa.draw_background("space", "space_2x.png", scale=2)
    bsa.draw_prop("bear", "bear_4x.png", scale=4)
    bsa.build_all(assets_dir="story_assets_hd", scale=2)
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


import json
import math
import os
import random
from PIL import Image, ImageDraw

ASSETS_DIR = "story_assets"
BG_DIR = os.path.join(ASSETS_DIR, "backgrounds")
PROPS_DIR = os.path.join(ASSETS_DIR, "props")
MANIFEST_PATH = os.path.join(ASSETS_DIR, "manifest.json")

BG_W, BG_H = 750, 420
PROP_SIZE = 96
INK = "#1C2833"


BACKGROUND_IDS = (
    "blank",
    "woods",
    "space",
    "ocean",
    "town",
    "castle",
    "home",
    "blank_night",
    "woods_cabin",
    "space_ship",
    "ocean_beach",
    "town_shop",
    "castle_hall",
    "home_yard",
    "town_park",
)


def _validate_scale(scale):
    if (
        isinstance(scale, bool)
        or not isinstance(scale, (int, float))
        or not math.isfinite(scale)
        or scale <= 0
    ):
        raise ValueError(f"scale must be a positive finite number, got {scale!r}")
    return scale


class _ScaledDraw:
    """Thin ImageDraw wrapper that scales coordinates, radii, and stroke widths."""

    def __init__(self, draw, scale):
        self._draw = draw
        self._scale = scale

    def _xy(self, xy):
        if not xy:
            return xy
        s = self._scale
        if isinstance(xy[0], (tuple, list)):
            return [(x * s, y * s) for x, y in xy]
        return [v * s for v in xy]

    def _w(self, width):
        if width <= 0:
            return 0
        return max(1, round(width * self._scale))

    def _shape_kwargs(self, fill, outline, width):
        kw = {"fill": fill, "outline": outline}
        if outline is not None:
            kw["width"] = self._w(width)
        return kw

    def arc(self, xy, start, end, fill=None, width=1):
        self._draw.arc(self._xy(xy), start, end, fill=fill, width=self._w(width))

    def chord(self, xy, start, end, fill=None, outline=None, width=1):
        self._draw.chord(
            self._xy(xy), start, end, **self._shape_kwargs(fill, outline, width)
        )

    def ellipse(self, xy, fill=None, outline=None, width=1):
        self._draw.ellipse(
            self._xy(xy), **self._shape_kwargs(fill, outline, width)
        )

    def line(self, xy, fill=None, width=1, joint=None):
        eff_width = width if width > 0 else 1
        self._draw.line(
            self._xy(xy), fill=fill, width=self._w(eff_width), joint=joint
        )

    def polygon(self, xy, fill=None, outline=None, width=1):
        self._draw.polygon(
            self._xy(xy), **self._shape_kwargs(fill, outline, width)
        )

    def rectangle(self, xy, fill=None, outline=None, width=1):
        self._draw.rectangle(
            self._xy(xy), **self._shape_kwargs(fill, outline, width)
        )

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
        self._draw.rounded_rectangle(
            self._xy(xy),
            radius=radius * self._scale,
            **self._shape_kwargs(fill, outline, width),
        )


def _new_canvas(mode, width, height, color, scale):
    scale = _validate_scale(scale)
    if scale == 1:
        img = Image.new(mode, (width, height), color)
        return img, ImageDraw.Draw(img)
    scaled_w = max(1, round(width * scale))
    scaled_h = max(1, round(height * scale))
    img = Image.new(mode, (scaled_w, scaled_h), color)
    return img, _ScaledDraw(ImageDraw.Draw(img), scale)


def _generate_bg_stars():
    rng = random.Random(42)
    space = [
        (rng.randint(16, BG_W - 16), rng.randint(16, 295), rng.choice([3, 4]))
        for _ in range(42)
    ]
    blank_night = [
        (rng.randint(16, BG_W - 16), rng.randint(16, 275), rng.choice([3, 4]))
        for _ in range(40)
    ]
    space_ship = [
        (rng.randint(220, BG_W - 220), rng.randint(48, 140))
        for _ in range(30)
    ]
    return {"space": space, "blank_night": blank_night, "space_ship": space_ship}


_BG_STARS = _generate_bg_stars()


def render_background(bg_id, scale=1):
    """Renders a single background scene by id and returns an RGB PIL Image."""
    _validate_scale(scale)

    if bg_id == "blank":
        # 1. Blank Page
        img, d = _new_canvas("RGB", BG_W, BG_H, "#FFFDF7", scale)
        d.rectangle([6, 6, BG_W - 7, BG_H - 7], outline="#EAECEE", width=3)
    elif bg_id == "woods":
        # 2. Woods
        img, d = _new_canvas("RGB", BG_W, BG_H, "#AED6F1", scale)
        d.ellipse([60, 35, 130, 105], fill="#F7DC6F")
        for cx, cy in [(220, 60), (480, 50), (620, 80)]:
            d.ellipse([cx, cy, cx + 90, cy + 40], fill="#FFFFFF")
            d.ellipse([cx + 25, cy - 12, cx + 75, cy + 32], fill="#FFFFFF")
        d.rectangle([0, 260, BG_W, BG_H], fill="#58D68D")
        d.rectangle([0, 315, BG_W, BG_H], fill="#28B463")
        for tx in [70, 190, 560, 670]:
            d.rectangle([tx - 10, 200, tx + 10, 290], fill="#7E5109", outline=INK, width=2)
            d.ellipse([tx - 42, 130, tx + 42, 215], fill="#1E8449", outline=INK, width=2)
    elif bg_id == "space":
        # 3. Space (with properly occluded ring behind planet)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#17202A", scale)
        for sx, sy, r in _BG_STARS["space"]:
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill="#FEF9E7")
        d.arc([535, 70, 675, 102], 180, 360, fill="#F7DC6F", width=4)
        d.ellipse([560, 40, 650, 130], fill="#AF7AC5", outline="#F1C40F", width=3)
        d.arc([535, 70, 675, 102], 0, 180, fill="#F7DC6F", width=4)
        d.chord([-60, 310, BG_W + 60, 540], 180, 360, fill="#5D6D7E", outline="#85929E", width=3)
        for cx, cy, cr in [(160, 365, 24), (390, 350, 32), (590, 372, 20)]:
            d.ellipse([cx - cr, cy - cr // 2, cx + cr, cy + cr // 2], fill="#34495E", outline="#85929E", width=2)
    elif bg_id == "ocean":
        # 4. Ocean
        img, d = _new_canvas("RGB", BG_W, BG_H, "#85C1E9", scale)
        d.rectangle([0, 95, BG_W, BG_H], fill="#2E86C1")
        for wx in range(0, BG_W, 50):
            d.arc([wx, 82, wx + 50, 108], 180, 360, fill="#D6EAF8", width=3)
        d.rectangle([0, 355, BG_W, BG_H], fill="#F5CBA7")
        for kx in [80, 110, 640, 675]:
            d.line([(kx, 360), (kx - 8, 310), (kx + 8, 260), (kx - 6, 215)], fill="#1E8449", width=8)
    elif bg_id == "town":
        # 5. Town
        img, d = _new_canvas("RGB", BG_W, BG_H, "#AED6F1", scale)
        d.rectangle([0, 275, BG_W, 335], fill="#82E0AA")
        d.rectangle([0, 335, BG_W, BG_H], fill="#566573")
        for dx in range(20, BG_W, 75):
            d.rectangle([dx, 374, dx + 42, 382], fill="#F7DC6F")
        for bx, bw, bh, col in [(60, 110, 150, "#F5B041"), (200, 130, 185, "#EC7063"), (520, 140, 165, "#5DADE2")]:
            d.rectangle([bx, 285 - bh, bx + bw, 285], fill=col, outline=INK, width=3)
            for wy in range(285 - bh + 20, 255, 36):
                for wx in range(bx + 18, bx + bw - 22, 34):
                    d.rectangle([wx, wy, wx + 18, wy + 20], fill="#FEF9E7", outline=INK, width=2)
    elif bg_id == "castle":
        # 6. Castle
        img, d = _new_canvas("RGB", BG_W, BG_H, "#AED6F1", scale)
        d.rectangle([0, 290, BG_W, BG_H], fill="#58D68D")
        # Central wall & battlements bounded cleanly between the two side towers (x=265..500)
        d.rectangle([230, 155, 520, 295], fill="#BDC3C7", outline=INK, width=3)
        for cx in range(272, 485, 32):
            d.rectangle([cx, 138, cx + 18, 156], fill="#BDC3C7", outline=INK, width=2)
        # Left & right flanking towers drawn in front
        for tx in [210, 500]:
            d.rectangle([tx, 115, tx + 55, 295], fill="#AEB6BF", outline=INK, width=3)
            d.polygon([(tx - 6, 115), (tx + 27, 68), (tx + 61, 115)], fill="#C0392B", outline=INK)
        d.chord([335, 210, 415, 375], 180, 360, fill="#6E2C00", outline=INK, width=3)
    elif bg_id == "home":
        # 7. Home (Indoor)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#FCF3CF", scale)
        d.rectangle([0, int(BG_H * 0.56), BG_W, int(BG_H * 0.68)], fill="#F5CBA7", outline="#D5A072", width=2)
        d.rectangle([0, int(BG_H * 0.68), BG_W, BG_H], fill="#BA7A45", outline=INK, width=2)
        for fy in range(int(BG_H * 0.74), BG_H, 26):
            d.line([(0, fy), (BG_W, fy)], fill="#9C6130", width=2)
        wx1, wy1, wx2, wy2 = 85, 55, 245, 195
        d.rectangle([wx1, wy1, wx2, wy2], fill="#85C1E9", outline="#7E5109", width=6)
        d.ellipse([wx1 + 18, wy1 + 16, wx1 + 52, wy1 + 50], fill="#F7DC6F")
        d.rectangle([wx1, wy2 - 36, wx2, wy2], fill="#58D68D")
        d.line([((wx1 + wx2) // 2, wy1), ((wx1 + wx2) // 2, wy2)], fill="#7E5109", width=5)
        d.line([(wx1, (wy1 + wy2) // 2), (wx2, (wy1 + wy2) // 2)], fill="#7E5109", width=5)
        d.rectangle([500, 68, 635, 165], fill="#FFFFFF", outline="#7E5109", width=5)
        d.polygon([(518, 152), (558, 98), (595, 152)], fill="#52BE80")
        d.polygon([(555, 152), (590, 108), (620, 152)], fill="#27AE60")
        d.ellipse([180, int(BG_H * 0.73), BG_W - 180, int(BG_H * 0.95)], fill="#E74C3C", outline="#F1C40F", width=5)
        d.ellipse([215, int(BG_H * 0.76), BG_W - 215, int(BG_H * 0.92)], fill="#3498DB", outline="#FFFDF7", width=3)
    elif bg_id == "blank_night":
        # 8. Night Sky (Blank theme alternate)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#1B2631", scale)
        for sx, sy, r in _BG_STARS["blank_night"]:
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill="#FEF9E7")
        d.ellipse([580, 45, 655, 120], fill="#F7DC6F")
        d.ellipse([602, 40, 672, 112], fill="#1B2631")
        d.rectangle([0, 310, BG_W, BG_H], fill="#145A32")
    elif bg_id == "woods_cabin":
        # 9. Inside Cabin (Woods theme interior)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#A04000", scale)
        for ly in range(0, 290, 32):
            d.rectangle([0, ly, BG_W, ly + 30], fill="#873600", outline="#5D2906", width=3)
        d.rectangle([0, 290, BG_W, BG_H], fill="#6E2C00", outline=INK, width=2)
        d.rectangle([90, 65, 240, 195], fill="#AED6F1", outline="#5D2906", width=6)
        d.polygon([(115, 190), (150, 110), (185, 190)], fill="#1E8449")
        d.line([(165, 65), (165, 195)], fill="#5D2906", width=5)
        d.line([(90, 130), (240, 130)], fill="#5D2906", width=5)
        # Stone fireplace on right
        d.rectangle([490, 120, 660, 290], fill="#7F8C8D", outline=INK, width=4)
        d.chord([530, 185, 620, 360], 180, 360, fill="#1C2833")
        d.polygon([(575, 225), (595, 285), (555, 285)], fill="#E67E22")
    elif bg_id == "space_ship":
        # 10. Inside Spaceship (detailed deck, bulkheads, radar screens, pilot chairs & viewscreen)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#34495E", scale)
        # Angled metallic hull bulkheads & ceiling ribs
        d.polygon([(0, 0), (BG_W, 0), (BG_W - 60, 46), (60, 46)], fill="#1F2D3D", outline=INK)
        d.polygon([(0, 0), (85, 46), (85, 295), (0, 340)], fill="#2C3E50", outline=INK)
        d.polygon([(BG_W, 0), (BG_W - 85, 46), (BG_W - 85, 295), (BG_W, 340)], fill="#2C3E50", outline=INK)
        for rx in (190, 560):
            d.line([(rx, 0), (rx, 295)], fill="#1F2D3D", width=6)

        # Compact upper viewscreen (leaves plenty of wall space for ship consoles)
        d.rounded_rectangle([205, 36, BG_W - 205, 152], radius=18, fill="#0B132B", outline="#BDC3C7", width=6)
        for sx, sy in _BG_STARS["space_ship"]:
            d.ellipse([sx, sy, sx + 2, sy + 2], fill="#FFFFFF")
        #d.ellipse([465, 62, 512, 109], fill="#E67E22")

        # Left & right wall computer monitors (radar + ship status bars)
        d.rounded_rectangle([102, 82, 182, 168], radius=8, fill="#117A65", outline="#BDC3C7", width=4)
        d.ellipse([120, 102, 164, 146], outline="#58D68D", width=2)
        d.line([(142, 124), (158, 110)], fill="#A3E4D7", width=2)

        d.rounded_rectangle([BG_W - 182, 82, BG_W - 102, 168], radius=8, fill="#1B4F72", outline="#BDC3C7", width=4)
        for bi, bcol in enumerate(["#2ECC71", "#F1C40F", "#3498DB", "#E74C3C"]):
            by = 98 + bi * 15
            d.rectangle([BG_W - 168, by, BG_W - 118 - bi * 8, by + 8], fill=bcol)

        # Hatch door on far left wall
        d.rounded_rectangle([18, 125, 72, 275], radius=10, fill="#566573", outline=INK, width=3)
        d.ellipse([36, 188, 54, 206], outline="#F1C40F", width=3)

        # Metal deck floor with hazard stripes
        d.rectangle([0, 295, BG_W, BG_H], fill="#5D6D7E", outline=INK, width=2)
        for gx in range(40, BG_W, 95):
            d.line([(gx, 295), (gx - 35, BG_H)], fill="#34495E", width=3)
        d.rectangle([0, 295, BG_W, 307], fill="#F1C40F", outline=INK, width=1)
        for hx in range(0, BG_W, 36):
            d.polygon([(hx, 295), (hx + 18, 295), (hx + 8, 307), (hx - 10, 307)], fill=INK)

        # Central wrap-around pilot console + two swivel chairs
        d.polygon([(145, 295), (BG_W - 145, 295), (BG_W - 185, 222), (185, 222)], fill="#85929E", outline=INK)
        d.polygon([(195, 222), (BG_W - 195, 222), (BG_W - 210, 185), (210, 185)], fill="#2C3E50", outline="#BDC3C7")
        for bx, col in [(225, "#E74C3C"), (265, "#2ECC71"), (305, "#F1C40F"), (425, "#3498DB"), (465, "#E74C3C"), (505, "#2ECC71")]:
            d.ellipse([bx, 240, bx + 22, 256], fill=col, outline=INK, width=2)
        # Pilot steering yoke
        d.line([(375, 222), (375, 198)], fill="#BDC3C7", width=5)
        d.arc([350, 186, 400, 210], 0, 180, fill=INK, width=5)
    elif bg_id == "ocean_beach":
        # 11. Sandy Beach (Ocean theme shore)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#85C1E9", scale)
        d.ellipse([590, 35, 665, 110], fill="#F7DC6F")
        d.rectangle([0, 195, BG_W, 285], fill="#2E86C1")
        for wx in range(0, BG_W, 55):
            d.arc([wx, 272, wx + 55, 296], 0, 180, fill="#FFFFFF", width=4)
        d.rectangle([0, 285, BG_W, BG_H], fill="#F9E79F")
    elif bg_id == "town_shop":
        # 12. Inside a Shop (Town theme interior)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#FEF9E7", scale)
        # Display window & shelves
        d.rectangle([55, 45, 275, 205], fill="#D6EAF8", outline="#BA7A45", width=6)
        for sy in [85, 145, 205]:
            d.rectangle([330, sy, 685, sy + 12], fill="#BA7A45", outline=INK, width=2)
            for ix, col in enumerate(["#E74C3C", "#F1C40F", "#2ECC71", "#9B59B6", "#3498DB"]):
                d.rounded_rectangle([350 + ix * 64, sy - 26, 392 + ix * 64, sy], radius=6, fill=col, outline=INK, width=2)
        # Wood floor & shop counter
        d.rectangle([0, 300, BG_W, BG_H], fill="#D59B6A", outline=INK, width=2)
        d.rectangle([140, 245, 460, 325], fill="#E67E22", outline=INK, width=3)
        d.rectangle([130, 235, 470, 248], fill="#F5CBA7", outline=INK, width=2)
    elif bg_id == "castle_hall":
        # 13. Castle Throne Room (Castle theme interior)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#D7DBDD", scale)
        for sx in range(0, BG_W, 75):
            d.line([(sx, 0), (sx, 300)], fill="#AEB6BF", width=2)
        for sy in range(0, 300, 45):
            d.line([(0, sy), (BG_W, sy)], fill="#AEB6BF", width=2)
        # Tall arched stained-glass windows
        for wx in [140, 530]:
            d.chord([wx, 45, wx + 80, 140], 180, 360, fill="#85C1E9", outline=INK, width=3)
            d.rectangle([wx, 92, wx + 80, 210], fill="#85C1E9", outline=INK, width=3)
        # Stone floor & royal red carpet
        d.rectangle([0, 300, BG_W, BG_H], fill="#95A5A6", outline=INK, width=2)
        d.polygon([(310, 300), (440, 300), (490, BG_H), (260, BG_H)], fill="#C0392B", outline="#F1C40F")
    elif bg_id == "home_yard":
        # 14. Sunny Backyard (Home theme exterior)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#AED6F1", scale)
        d.ellipse([60, 35, 130, 105], fill="#F7DC6F")
        d.rectangle([0, 265, BG_W, BG_H], fill="#58D68D")
        # Wooden backyard fence across middle
        d.rectangle([0, 215, BG_W, 225], fill="#BA7A45", outline=INK, width=2)
        d.rectangle([0, 250, BG_W, 260], fill="#BA7A45", outline=INK, width=2)
        for fx in range(8, BG_W, 38):
            d.rectangle([fx, 185, fx + 26, 275], fill="#D59B6A", outline=INK, width=2)
    elif bg_id == "town_park":
        # 15. Park / Playground (Town theme outdoor)
        img, d = _new_canvas("RGB", BG_W, BG_H, "#AED6F1", scale)
        d.ellipse([60, 32, 126, 98], fill="#F7DC6F")
        for cx, cy in [(230, 52), (510, 46)]:
            d.ellipse([cx, cy, cx + 88, cy + 36], fill="#FFFFFF")
            d.ellipse([cx + 22, cy - 12, cx + 70, cy + 28], fill="#FFFFFF")
        # Rolling green lawn & winding walking path
        d.rectangle([0, 245, BG_W, BG_H], fill="#58D68D")
        d.polygon([(0, 355), (260, 325), (520, 345), (BG_W, 315), (BG_W, 375), (490, 405), (220, 385), (0, 412)], fill="#F5CBA7")
        # Shade trees in background
        for tx in (85, 665):
            d.rectangle([tx - 9, 185, tx + 9, 260], fill="#7E5109", outline=INK, width=2)
            d.ellipse([tx - 40, 120, tx + 40, 198], fill="#27AE60", outline=INK, width=2)
        # Swing set on left
        d.line([(165, 270), (205, 145), (245, 270)], fill="#E74C3C", width=5)
        d.line([(205, 145), (325, 145)], fill="#E74C3C", width=6)
        d.line([(285, 270), (325, 145), (365, 270)], fill="#E74C3C", width=5)
        for sx in (242, 292):
            d.line([(sx, 145), (sx, 232)], fill="#566573", width=2)
            d.rectangle([sx - 12, 230, sx + 12, 236], fill="#F1C40F", outline=INK, width=2)
        # Slide & climbing tower on right
        d.rectangle([455, 175, 515, 270], fill="#F39C12", outline=INK, width=3)
        d.polygon([(448, 175), (485, 138), (522, 175)], fill="#C0392B", outline=INK)
        d.polygon([(515, 195), (610, 268), (592, 274), (515, 212)], fill="#3498DB", outline=INK)
    else:
        raise ValueError(f"Unknown background id: {bg_id!r}")

    return img


def draw_background(bg_id, out_path, scale=1):
    """Renders a single background scene and saves it to out_path."""
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    img = render_background(bg_id, scale=scale)
    img.save(out_path)
    return img


def draw_backgrounds(out_dir=None, scale=1):
    """Renders all background scenes into out_dir (defaults to BG_DIR)."""
    _validate_scale(scale)
    target_dir = BG_DIR if out_dir is None else out_dir
    os.makedirs(target_dir, exist_ok=True)
    paths = []
    for bg_id in BACKGROUND_IDS:
        out_path = os.path.join(target_dir, f"{bg_id}.png")
        draw_background(bg_id, out_path, scale=scale)
        paths.append(out_path)
    return paths




def _draw_person(d, shirt, pants="#2C3E50", hair="#5D4037", hat=None, scale_y=1.0, dress=False, beard=False, glasses=False, apron=False):
    top_y = int(14 + (1.0 - scale_y) * 34)
    head_r = int(15 * max(0.82, scale_y))
    cx = 48
    # Hair back
    d.ellipse([cx - head_r - 2, top_y - 2, cx + head_r + 2, top_y + head_r * 2], fill=hair, outline=INK, width=2)
    # Arms
    arm_y1 = top_y + head_r * 2 + 4
    arm_y2 = int(66 if scale_y > 0.85 else 74)
    d.line([(cx - 16, arm_y1), (cx - 24, arm_y2)], fill=shirt, width=7)
    d.line([(cx + 16, arm_y1), (cx + 24, arm_y2)], fill=shirt, width=7)
    d.ellipse([cx - 28, arm_y2 - 4, cx - 20, arm_y2 + 4], fill="#FAD7A0", outline=INK, width=1)
    d.ellipse([cx + 20, arm_y2 - 4, cx + 28, arm_y2 + 4], fill="#FAD7A0", outline=INK, width=1)
    # Torso / Dress
    torso_top = top_y + head_r * 2 - 1
    if dress:
        d.polygon([(cx - 14, torso_top), (cx + 14, torso_top), (cx + 24, 78), (cx - 24, 78)], fill=shirt, outline=INK)
    else:
        d.rounded_rectangle([cx - 16, torso_top, cx + 16, 66], radius=7, fill=shirt, outline=INK, width=2)
        if apron:
            d.rectangle([cx - 11, torso_top + 6, cx + 11, 66], fill="#FFFFFF", outline=INK, width=1)
        d.rectangle([cx - 14, 64, cx - 3, 86], fill=pants, outline=INK, width=2)
        d.rectangle([cx + 3, 64, cx + 14, 86], fill=pants, outline=INK, width=2)
    # Shoes
    d.ellipse([cx - 17, 83, cx - 2, 91], fill="#1C2833")
    d.ellipse([cx + 2, 83, cx + 17, 91], fill="#1C2833")
    # Head
    d.ellipse([cx - head_r, top_y, cx + head_r, top_y + head_r * 2], fill="#FAD7A0", outline=INK, width=2)
    ey = top_y + int(head_r * 0.85)
    d.ellipse([cx - 7, ey, cx - 3, ey + 4], fill=INK)
    d.ellipse([cx + 3, ey, cx + 7, ey + 4], fill=INK)
    if glasses:
        d.ellipse([cx - 10, ey - 2, cx - 1, ey + 7], outline=INK, width=2)
        d.ellipse([cx + 1, ey - 2, cx + 10, ey + 7], outline=INK, width=2)
        d.line([(cx - 1, ey + 2), (cx + 1, ey + 2)], fill=INK, width=2)
    d.arc([cx - 6, ey + 4, cx + 6, ey + 12], 15, 165, fill=INK, width=2)
    if beard:
        d.chord([cx - 12, ey + 5, cx + 12, top_y + head_r * 2 + 4], 0, 180, fill="#D7DBDD", outline=INK, width=2)
    if hat == "fire":
        d.polygon([(cx - 20, top_y + 5), (cx + 20, top_y + 5), (cx + 12, top_y - 8), (cx - 12, top_y - 8)], fill="#F1C40F", outline=INK)
    elif hat == "police":
        d.rectangle([cx - 16, top_y - 5, cx + 16, top_y + 4], fill="#1B4F72", outline=INK, width=2)
        d.rectangle([cx - 18, top_y + 3, cx + 18, top_y + 6], fill=INK)
    elif hat == "chef":
        d.ellipse([cx - 14, top_y - 12, cx + 14, top_y + 2], fill="#FFFFFF", outline=INK, width=2)
        d.rectangle([cx - 11, top_y - 3, cx + 11, top_y + 4], fill="#FFFFFF", outline=INK, width=2)
    elif hat == "cap":
        d.chord([cx - 15, top_y - 6, cx + 15, top_y + 10], 180, 360, fill="#E74C3C", outline=INK, width=2)
        d.line([(cx, top_y + 3), (cx + 20, top_y + 3)], fill="#E74C3C", width=4)
    elif hat == "pirate":
        d.polygon([(cx - 22, top_y + 4), (cx + 22, top_y + 4), (cx + 10, top_y - 10), (cx - 10, top_y - 10)], fill="#1C2833", outline=INK)
        d.ellipse([cx - 3, top_y - 6, cx + 3, top_y], fill="#FFFFFF")


def render_prop(pid, scale=1):
    """Renders a single transparent sticker by id and returns an RGBA PIL Image."""
    img, d = _new_canvas("RGBA", PROP_SIZE, PROP_SIZE, (0, 0, 0, 0), scale)

    # ================= 1. BLANK / UNIVERSAL (21) =================
    if pid == "sun":
        for a in range(0, 360, 30):
            rad = math.radians(a)
            d.line([(48 + int(24 * math.cos(rad)), 48 + int(24 * math.sin(rad))),
                    (48 + int(42 * math.cos(rad)), 48 + int(42 * math.sin(rad)))], fill="#F39C12", width=4)
        d.ellipse([24, 24, 72, 72], fill="#F7DC6F", outline=INK, width=3)
    elif pid == "cloud":
        for x0, y0, x1, y1 in [(12, 42, 44, 70), (28, 24, 66, 68), (50, 40, 84, 70)]:
            d.ellipse([x0, y0, x1, y1], fill="#FFFFFF", outline=INK, width=3)
        # Fill interior seams so the cloud stays one clean shape
        for x0, y0, x1, y1 in [(15, 45, 41, 67), (31, 27, 63, 65), (53, 43, 81, 67)]:
            d.ellipse([x0, y0, x1, y1], fill="#FFFFFF")
    elif pid == "star":
        d.polygon([(48, 8), (58, 36), (88, 38), (64, 56), (72, 86), (48, 68), (24, 86), (32, 56), (8, 38), (38, 36)], fill="#F1C40F", outline=INK)
    elif pid == "flower":
        d.line([(48, 48), (48, 90)], fill="#27AE60", width=5)
        for px, py in [(48, 22), (68, 36), (60, 56), (36, 56), (28, 36)]:
            d.ellipse([px - 12, py - 12, px + 12, py + 12], fill="#EC7063", outline=INK, width=2)
        d.ellipse([38, 30, 58, 50], fill="#F7DC6F", outline=INK, width=2)
    elif pid == "happy_face":
        d.ellipse([14, 14, 82, 82], fill="#F7DC6F", outline=INK, width=3)
        d.ellipse([32, 34, 40, 42], fill=INK)
        d.ellipse([56, 34, 64, 42], fill=INK)
        d.arc([30, 42, 66, 68], 15, 165, fill=INK, width=4)
    elif pid == "house":
        d.rectangle([20, 44, 76, 86], fill="#F5CBA7", outline=INK, width=3)
        d.polygon([(14, 44), (48, 14), (82, 44)], fill="#E74C3C", outline=INK)
        d.rectangle([42, 60, 56, 86], fill="#7E5109", outline=INK, width=2)
    elif pid == "tree_basic":
        d.rectangle([42, 54, 54, 88], fill="#7E5109", outline=INK, width=2)
        d.ellipse([20, 14, 76, 62], fill="#27AE60", outline=INK, width=3)
    elif pid == "rock":
        d.chord([14, 40, 82, 92], 180, 360, fill="#95A5A6", outline=INK, width=3)
    elif pid == "adv_balloon":
        d.line([(48, 62), (46, 78), (50, 92)], fill=INK, width=3)
        d.ellipse([24, 10, 72, 62], fill="#E74C3C", outline=INK, width=3)
        d.polygon([(44, 62), (52, 62), (48, 67)], fill="#C0392B", outline=INK)
    elif pid == "adv_rainbow":
        for i, col in enumerate(["#E74C3C", "#E67E22", "#F1C40F", "#2ECC71", "#3498DB", "#9B59B6"]):
            m = 8 + i * 5
            d.arc([m, 22 + i * 5, 96 - m, 110 - i * 5], 180, 360, fill=col, width=5)
    elif pid == "adv_gift":
        d.rectangle([20, 34, 76, 86], fill="#3498DB", outline=INK, width=3)
        d.rectangle([16, 26, 80, 38], fill="#2980B9", outline=INK, width=3)
        d.rectangle([43, 26, 53, 86], fill="#F1C40F", outline=INK, width=2)
    elif pid == "adv_speech":
        d.rounded_rectangle([10, 14, 86, 66], radius=16, fill="#FFFFFF", outline=INK, width=3)
        d.polygon([(30, 66), (44, 66), (24, 84)], fill="#FFFFFF", outline=INK)
    elif pid == "adv_kite":
        d.polygon([(48, 10), (78, 42), (48, 74), (18, 42)], fill="#9B59B6", outline=INK, width=3)
        d.line([(48, 74), (40, 84), (54, 92)], fill="#E74C3C", width=3)
    elif pid == "adv_heart":
        d.ellipse([16, 18, 50, 52], fill="#E74C3C", outline=INK, width=3)
        d.ellipse([46, 18, 80, 52], fill="#E74C3C", outline=INK, width=3)
        d.polygon([(18, 42), (78, 42), (48, 84)], fill="#E74C3C", outline=INK)
        # Clean inner fill so the top lobes join smoothly
        d.ellipse([19, 21, 47, 49], fill="#E74C3C")
        d.ellipse([49, 21, 77, 49], fill="#E74C3C")
        d.polygon([(21, 41), (75, 41), (48, 80)], fill="#E74C3C")
    elif pid == "adv_raincloud":
        for x0, y0, x1, y1 in [(14, 24, 46, 52), (30, 12, 66, 50), (50, 24, 82, 52)]:
            d.ellipse([x0, y0, x1, y1], fill="#85929E", outline=INK, width=2)
        for rx in (28, 42, 56, 70):
            d.line([(rx, 58), (rx - 5, 76)], fill="#3498DB", width=3)
    elif pid == "adv_lightning":
        d.polygon([(54, 10), (26, 52), (46, 52), (38, 88), (72, 42), (50, 42)], fill="#F1C40F", outline=INK)
    elif pid == "adv_snowman":
        d.ellipse([24, 52, 72, 90], fill="#FFFFFF", outline=INK, width=3)
        d.ellipse([30, 26, 66, 58], fill="#FFFFFF", outline=INK, width=3)
        d.polygon([(48, 40), (66, 44), (48, 47)], fill="#E67E22")
        d.rectangle([34, 12, 62, 26], fill=INK)
    elif pid == "adv_fence":
        d.rectangle([12, 42, 84, 50], fill="#BA7A45", outline=INK, width=2)
        d.rectangle([12, 64, 84, 72], fill="#BA7A45", outline=INK, width=2)
        for fx in (18, 38, 58, 74):
            d.rectangle([fx, 28, fx + 10, 86], fill="#D59B6A", outline=INK, width=2)
    elif pid == "adv_bridge":
        d.arc([10, 36, 86, 94], 180, 360, fill="#873600", width=10)
        d.arc([10, 24, 86, 82], 180, 360, fill="#BA7A45", width=4)
    elif pid == "adv_trophy":
        d.polygon([(28, 18), (68, 18), (60, 54), (36, 54)], fill="#F1C40F", outline=INK)
        d.rectangle([44, 54, 52, 72], fill="#F39C12", outline=INK, width=2)
        d.rectangle([30, 72, 66, 84], fill="#7E5109", outline=INK, width=2)
    elif pid == "adv_music":
        d.ellipse([22, 62, 40, 78], fill=INK)
        d.ellipse([54, 54, 72, 70], fill=INK)
        d.line([(38, 70), (38, 24), (70, 16), (70, 62)], fill=INK, width=5)

    # ================= 2. WOODS (21) =================
    elif pid == "bear":
        # Full standing brown bear with legs, arms, belly, and ears
        d.rectangle([28, 68, 42, 88], fill="#6E2C00", outline=INK, width=2)
        d.rectangle([54, 68, 68, 88], fill="#6E2C00", outline=INK, width=2)
        d.ellipse([16, 44, 34, 66], fill="#7E3508", outline=INK, width=2)
        d.ellipse([62, 44, 80, 66], fill="#7E3508", outline=INK, width=2)
        d.ellipse([24, 40, 72, 78], fill="#873600", outline=INK, width=3)
        d.ellipse([35, 48, 61, 72], fill="#D59B6A")
        d.ellipse([24, 10, 38, 24], fill="#6E2C00", outline=INK, width=2)
        d.ellipse([58, 10, 72, 24], fill="#6E2C00", outline=INK, width=2)
        d.ellipse([28, 14, 68, 48], fill="#873600", outline=INK, width=3)
        d.ellipse([39, 32, 57, 44], fill="#F5CBA7")
        d.ellipse([44, 34, 52, 39], fill=INK)
        d.ellipse([38, 24, 43, 29], fill=INK)
        d.ellipse([53, 24, 58, 29], fill=INK)
    elif pid == "deer":
        # Branched antlers & large ears behind head
        d.line([(64, 20), (58, 7)], fill="#5D2906", width=3)
        d.line([(60, 13), (53, 10)], fill="#5D2906", width=2)
        d.line([(72, 20), (78, 7)], fill="#5D2906", width=3)
        d.line([(76, 13), (83, 10)], fill="#5D2906", width=2)
        d.ellipse([54, 15, 64, 27], fill="#CA6F1E", outline=INK, width=2)
        d.ellipse([72, 15, 82, 27], fill="#CA6F1E", outline=INK, width=2)
        d.ellipse([56, 18, 62, 25], fill="#F5B7B1")
        d.ellipse([74, 18, 80, 25], fill="#F5B7B1")

        # Fluffy white tail & 4 slender legs with dark hooves
        d.polygon([(20, 48), (9, 42), (16, 56)], fill="#FFFDF7", outline=INK)
        for lx in (23, 33, 51, 60):
            d.rectangle([lx, 63, lx + 5, 83], fill="#BA6B2C", outline=INK, width=2)
            d.rectangle([lx, 83, lx + 5, 88], fill="#2C3E50", outline=INK, width=1)

        # Warm chestnut body, cream belly, and dappled fawn spots
        d.ellipse([16, 42, 68, 69], fill="#CA6F1E", outline=INK, width=3)
        d.arc([24, 54, 58, 68], 10, 170, fill="#FAD7A0", width=4)
        for sx, sy in [(29, 49), (41, 47), (52, 50), (35, 55), (47, 55)]:
            d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill="#FEF9E7")

        # Graceful neck & white chest bib
        d.polygon([(52, 52), (60, 26), (73, 30), (66, 58)], fill="#CA6F1E", outline=INK)
        d.polygon([(64, 34), (72, 34), (67, 56)], fill="#FFFDF7")
        d.ellipse([20, 44, 65, 66], fill="#CA6F1E")
        for sx, sy in [(29, 49), (41, 47), (52, 50), (35, 55), (47, 55)]:
            d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill="#FEF9E7")

        # Gentle head, cream muzzle, black nose, and big eye with highlight
        d.ellipse([57, 18, 84, 36], fill="#CA6F1E", outline=INK, width=3)
        d.ellipse([73, 25, 86, 35], fill="#FAD7A0", outline=INK, width=2)
        d.ellipse([81, 25, 87, 30], fill=INK)
        d.ellipse([66, 22, 72, 28], fill=INK)
        d.ellipse([67, 23, 69, 25], fill="#FFFFFF")
    elif pid == "bunny":
        d.ellipse([32, 8, 44, 38], fill="#ECF0F1", outline=INK, width=2)
        d.ellipse([52, 8, 64, 38], fill="#ECF0F1", outline=INK, width=2)
        d.ellipse([28, 30, 68, 64], fill="#FFFFFF", outline=INK, width=3)
        d.ellipse([30, 56, 66, 88], fill="#FFFFFF", outline=INK, width=3)
        d.ellipse([38, 40, 44, 46], fill=INK)
        d.ellipse([52, 40, 58, 46], fill=INK)
        d.ellipse([44, 48, 52, 54], fill="#F1948A")
    elif pid == "squirrel":
        # Cute sitting squirrel with curled S-curve bushy tail, cream tummy, tufted ears, and mini acorn
        # Big curled bushy tail on the right
        d.ellipse([48, 16, 90, 62], fill="#A04000", outline=INK, width=3)
        d.ellipse([44, 42, 84, 82], fill="#A04000", outline=INK, width=3)
        d.ellipse([51, 19, 87, 59], fill="#A04000")
        d.ellipse([47, 45, 81, 79], fill="#A04000")
        d.arc([54, 24, 82, 68], 270, 95, fill="#E59866", width=5)
        # Sitting body & cream tummy
        d.ellipse([22, 42, 58, 84], fill="#D35400", outline=INK, width=3)
        d.ellipse([24, 48, 44, 78], fill="#F5CBA7")
        # Hind foot & front paws holding a mini acorn
        d.ellipse([18, 76, 38, 86], fill="#BA4A00", outline=INK, width=2)
        d.ellipse([24, 54, 34, 64], fill="#CA6F1E", outline=INK, width=2)
        d.ellipse([16, 56, 26, 68], fill="#6E2C00", outline=INK, width=1)
        # Head & tufted ears
        d.polygon([(34, 24), (36, 10), (44, 22)], fill="#D35400", outline=INK)
        d.polygon([(44, 24), (48, 10), (54, 24)], fill="#D35400", outline=INK)
        d.ellipse([20, 20, 56, 50], fill="#D35400", outline=INK, width=3)
        # Bright eye, rosy cheek, pink nose, and little teeth
        d.ellipse([28, 28, 35, 35], fill=INK)
        d.ellipse([29, 29, 32, 32], fill="#FFFFFF")
        d.ellipse([34, 36, 42, 42], fill="#F5B7B1")
        d.ellipse([18, 34, 24, 39], fill="#1C2833")
        d.rectangle([22, 41, 27, 46], fill="#FFFFFF", outline=INK, width=1)
    elif pid == "pine_tree":
        d.rectangle([42, 68, 54, 88], fill="#6E2C00", outline=INK, width=2)
        for y0, w0 in [(12, 24), (30, 34), (48, 42)]:
            d.polygon([(48, y0), (48 + w0, y0 + 28), (48 - w0, y0 + 28)], fill="#1E8449", outline=INK)
    elif pid == "mushroom":
        # Toadstool mushroom with flared stem, ruffled collar ring, gills, and spotted red cap
        # Flared cream stem & ruffled collar ring
        d.polygon([(40, 44), (56, 44), (62, 86), (34, 86)], fill="#FCF3CF", outline=INK)
        d.ellipse([34, 80, 62, 88], fill="#FCF3CF", outline=INK, width=2)
        d.polygon([(41, 46), (55, 46), (60, 84), (36, 84)], fill="#FCF3CF")
        d.ellipse([34, 50, 62, 60], fill="#F9E79F", outline=INK, width=2)
        # Underside gills & rounded red toadstool cap
        d.ellipse([18, 38, 78, 54], fill="#F5CBA7", outline=INK, width=2)
        d.chord([14, 12, 82, 66], 180, 360, fill="#E74C3C", outline=INK, width=3)
        d.ellipse([14, 34, 82, 46], fill="#C0392B", outline=INK, width=2)
        d.chord([17, 15, 79, 62], 180, 360, fill="#E74C3C")
        # Varied white toadstool spots
        for sx, sy, r in [(32, 28, 6), (52, 22, 7), (66, 31, 5), (43, 35, 5), (24, 36, 4)]:
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill="#FFFFFF", outline="#FADBD8", width=1)
    elif pid == "bird":
        # Little orange bird legs & three-toed feet
        for lx in (42, 54):
            d.line([(lx, 68), (lx, 83)], fill="#E67E22", width=3)
            d.line([(lx - 5, 85), (lx, 82), (lx + 5, 85)], fill="#E67E22", width=2)

        # Forked blue tail feathers extending left
        d.polygon([(26, 50), (6, 38), (14, 52), (6, 62), (26, 60)], fill="#2471A3", outline=INK)

        # Plump perched bluebird body & pale cream-blue chest
        d.ellipse([22, 32, 68, 72], fill="#3498DB", outline=INK, width=3)
        d.chord([36, 40, 68, 72], 280, 120, fill="#D6EAF8", outline=INK, width=1)

        # Round head & cute top head-feather crest
        d.polygon([(48, 20), (42, 10), (52, 17), (56, 11), (57, 20)], fill="#2980B9", outline=INK)
        d.ellipse([42, 18, 74, 50], fill="#3498DB", outline=INK, width=3)
        d.ellipse([26, 34, 65, 68], fill="#3498DB")
        d.chord([38, 42, 66, 70], 290, 110, fill="#D6EAF8")

        # Layered wing with feather curve
        d.ellipse([26, 42, 54, 62], fill="#2471A3", outline=INK, width=2)
        d.arc([30, 46, 50, 58], 10, 170, fill="#5499C7", width=2)

        # Golden open-smile beak, big eye with white highlight, and cheek spot
        d.polygon([(71, 31), (88, 36), (71, 41)], fill="#F39C12", outline=INK)
        d.line([(72, 36), (84, 36)], fill="#BA4A00", width=1)
        d.ellipse([57, 25, 66, 34], fill="#FFFFFF", outline=INK, width=2)
        d.ellipse([60, 27, 65, 32], fill=INK)
        d.ellipse([61, 28, 63, 30], fill="#FFFFFF")
        d.ellipse([61, 36, 67, 41], fill="#5499C7")
    elif pid == "log":
        d.rounded_rectangle([12, 52, 84, 76], radius=10, fill="#7E5109", outline=INK, width=3)
        d.ellipse([70, 52, 84, 76], fill="#F5CBA7", outline=INK, width=2)
    elif pid == "adv_fox":
        # Full-body sitting orange fox with white-tipped bushy tail, chest bib, and pointed ears
        # Fluffy bushy tail curving up on the left
        d.ellipse([6, 44, 42, 78], fill="#E67E22", outline=INK, width=2)
        d.ellipse([6, 42, 22, 58], fill="#FFFDF7", outline=INK, width=1)
        # Sitting body & white chest patch
        d.ellipse([28, 44, 68, 84], fill="#E67E22", outline=INK, width=3)
        d.ellipse([42, 48, 64, 78], fill="#FFFDF7")
        # Front paws & hind foot
        d.rectangle([42, 70, 49, 88], fill="#D35400", outline=INK, width=2)
        d.rectangle([55, 70, 62, 88], fill="#D35400", outline=INK, width=2)
        d.ellipse([40, 83, 51, 90], fill="#1C2833")
        d.ellipse([53, 83, 64, 90], fill="#1C2833")
        # Pointed ears with dark tips
        d.polygon([(30, 26), (34, 8), (46, 22)], fill="#E67E22", outline=INK)
        d.polygon([(66, 26), (62, 8), (50, 22)], fill="#E67E22", outline=INK)
        # Head with white cheek patches, eyes, and black nose
        d.polygon([(26, 24), (70, 24), (48, 52)], fill="#E67E22", outline=INK)
        d.polygon([(28, 30), (48, 52), (38, 32)], fill="#FFFDF7")
        d.polygon([(68, 30), (48, 52), (58, 32)], fill="#FFFDF7")
        d.ellipse([38, 30, 44, 36], fill=INK)
        d.ellipse([52, 30, 58, 36], fill=INK)
        d.ellipse([44, 46, 52, 52], fill=INK)
    elif pid == "adv_owl":
        d.ellipse([22, 20, 74, 86], fill="#7E5109", outline=INK, width=3)
        d.ellipse([30, 48, 66, 82], fill="#F5CBA7")
        d.ellipse([28, 28, 47, 47], fill="#FFFDF7", outline=INK, width=2)
        d.ellipse([49, 28, 68, 47], fill="#FFFDF7", outline=INK, width=2)
        d.ellipse([35, 35, 41, 41], fill=INK)
        d.ellipse([55, 35, 61, 41], fill=INK)
        d.polygon([(44, 45), (52, 45), (48, 54)], fill="#F39C12", outline=INK)
    elif pid == "adv_campfire":
        d.rectangle([18, 72, 78, 82], fill="#6E2C00", outline=INK, width=2)
        d.polygon([(48, 16), (68, 54), (58, 66), (38, 66), (28, 54)], fill="#E74C3C", outline=INK)
        d.polygon([(48, 28), (60, 56), (48, 66), (36, 56)], fill="#F1C40F")
    elif pid == "adv_tent":
        d.polygon([(48, 16), (86, 82), (10, 82)], fill="#27AE60", outline=INK, width=3)
        d.polygon([(48, 44), (62, 82), (34, 82)], fill="#145A32", outline=INK)
    elif pid == "adv_acorn":
        # Tapered acorn nut with highlight, scalloped cross-hatched cap, and curved stem
        # Curved stem on top
        d.arc([44, 8, 64, 28], 180, 290, fill="#5D2906", width=5)
        # Tapered acorn nut body (rounded upper shoulders + pointed tip)
        d.ellipse([26, 30, 70, 78], fill="#CA6F1E", outline=INK, width=3)
        d.polygon([(29, 58), (67, 58), (48, 88)], fill="#CA6F1E", outline=INK)
        # Smooth interior fill where oval meets tapered tip
        d.ellipse([29, 33, 67, 75], fill="#CA6F1E")
        d.polygon([(31, 56), (65, 56), (48, 85)], fill="#CA6F1E")
        # Warm highlight & subtle shading on nut
        d.arc([34, 42, 54, 72], 120, 230, fill="#F5CBA7", width=3)
        # Textured dark-brown cap with scalloped bottom brim
        d.chord([20, 18, 76, 52], 180, 360, fill="#6E2C00", outline=INK, width=3)
        for sx in range(21, 71, 10):
            d.ellipse([sx, 31, sx + 10, 41], fill="#6E2C00", outline=INK, width=2)
        d.chord([23, 21, 73, 48], 180, 360, fill="#6E2C00")
        # Cross-hatch texture lines on cap
        for cx in (32, 44, 56):
            d.line([(cx, 23), (cx + 8, 33)], fill="#4A1C00", width=2)
            d.line([(cx + 8, 23), (cx, 33)], fill="#4A1C00", width=2)
    elif pid == "adv_butterfly":
        d.ellipse([14, 18, 46, 52], fill="#F39C12", outline=INK, width=2)
        d.ellipse([50, 18, 82, 52], fill="#F39C12", outline=INK, width=2)
        d.ellipse([18, 48, 46, 78], fill="#E67E22", outline=INK, width=2)
        d.ellipse([50, 48, 78, 78], fill="#E67E22", outline=INK, width=2)
        d.rounded_rectangle([44, 20, 52, 80], radius=4, fill=INK)
    elif pid == "adv_raccoon":
        d.ellipse([22, 24, 74, 76], fill="#85929E", outline=INK, width=3)
        d.rounded_rectangle([26, 38, 70, 54], radius=6, fill="#1C2833")
        d.ellipse([33, 42, 41, 50], fill="#FFFFFF")
        d.ellipse([55, 42, 63, 50], fill="#FFFFFF")
        d.ellipse([43, 56, 53, 64], fill=INK)
    elif pid == "adv_hedgehog":
        # Cute side-profile hedgehog with clear face, spiky back dome, ear, smile, and tiny feet
        for fx in (24, 36, 52, 64):
            d.ellipse([fx - 5, 70, fx + 5, 81], fill="#5D2906", outline=INK, width=2)
        # Radiating spiky quills around back & crown
        spine_tips = [(10, 60), (9, 45), (15, 31), (26, 21), (39, 19), (51, 24), (60, 35)]
        for i in range(len(spine_tips) - 1):
            x1, y1 = spine_tips[i]
            x2, y2 = spine_tips[i + 1]
            d.polygon([(x1, y1), ((x1 + x2) // 2, (y1 + y2) // 2 - 6), (x2, y2), (38, 60)], fill="#6E2C00", outline=INK)
        # Solid tan body + extended snout on right
        d.ellipse([14, 34, 74, 77], fill="#F5CBA7", outline=INK, width=2)
        d.polygon([(52, 34), (88, 56), (56, 72)], fill="#F5CBA7", outline=INK)
        d.ellipse([18, 38, 70, 73], fill="#F5CBA7")
        # Rounded spiny brown back dome (pulled back so face is unobstructed)
        d.chord([12, 24, 62, 86], 180, 360, fill="#7E3508", outline=INK, width=3)
        # Round ear, unobstructed eye, little smile, and black button nose
        d.ellipse([50, 32, 61, 43], fill="#D59B6A", outline=INK, width=2)
        d.ellipse([66, 44, 72, 50], fill=INK)
        d.arc([66, 52, 78, 62], 15, 165, fill=INK, width=2)
        d.ellipse([83, 52, 91, 60], fill=INK)
    elif pid == "adv_snail":
        d.rounded_rectangle([14, 62, 84, 78], radius=8, fill="#F5CBA7", outline=INK, width=2)
        d.ellipse([24, 26, 66, 68], fill="#D35400", outline=INK, width=3)
        d.ellipse([36, 38, 54, 56], outline="#F7DC6F", width=3)
    elif pid == "adv_beehive":
        for i, w0 in enumerate([26, 38, 44, 38, 24]):
            y0 = 18 + i * 13
            d.rounded_rectangle([48 - w0 // 2, y0, 48 + w0 // 2, y0 + 14], radius=6, fill="#F1C40F", outline=INK, width=2)
        d.ellipse([42, 48, 54, 62], fill="#6E2C00")
    elif pid == "adv_bee":
        d.ellipse([30, 16, 48, 38], fill="#D6EAF8", outline=INK, width=2)
        d.ellipse([48, 16, 66, 38], fill="#D6EAF8", outline=INK, width=2)
        d.ellipse([22, 34, 74, 70], fill="#F1C40F", outline=INK, width=3)
        d.rectangle([38, 35, 44, 69], fill=INK)
        d.rectangle([52, 35, 58, 69], fill=INK)
    elif pid == "adv_spider":
        for ly in (38, 48, 58):
            d.line([(14, ly - 8), (34, ly), (62, ly), (82, ly - 8)], fill=INK, width=3)
        d.ellipse([32, 32, 64, 66], fill="#2C3E50", outline=INK, width=3)
        d.ellipse([40, 44, 46, 50], fill="#E74C3C")
        d.ellipse([50, 44, 56, 50], fill="#E74C3C")
    elif pid == "adv_canoe":
        # Open canoe interior cavity & two wooden bench seats (thwarts)
        d.ellipse([16, 40, 80, 62], fill="#6E2C00", outline=INK, width=2)
        d.rectangle([32, 43, 38, 59], fill="#D59B6A", outline=INK, width=1)
        d.rectangle([58, 43, 64, 59], fill="#D59B6A", outline=INK, width=1)

        # Curved outer wooden canoe hull with upturned bow & stern points
        hull_pts = [
            (6, 44), (16, 48), (34, 52), (62, 52), (80, 48), (90, 44),
            (84, 66), (70, 76), (48, 79), (26, 76), (12, 66),
        ]
        d.polygon(hull_pts, fill="#BA4A00", outline=INK)

        # Upper wooden gunwale rim & warm wood-plank shading
        d.arc([8, 42, 88, 56], 0, 180, fill="#F5CBA7", width=4)
        d.arc([14, 50, 82, 73], 10, 170, fill="#E59866", width=2)
        # Decorative bow & stern lashings
        d.line([(12, 48), (15, 58)], fill="#FCF3CF", width=2)
        d.line([(84, 48), (81, 58)], fill="#FCF3CF", width=2)

        # Wide-bladed wooden canoe paddle resting diagonally across the canoe
        d.line([(26, 20), (68, 72)], fill="#873600", width=4)
        d.rounded_rectangle([21, 16, 31, 22], radius=2, fill="#D59B6A", outline=INK, width=1)
        d.polygon(
            [(56, 56), (64, 50), (79, 70), (74, 82), (63, 78)],
            fill="#E59866",
            outline=INK,
        )

    # ================= 3. SPACE (21) =================
    elif pid == "rocket":
        d.polygon([(48, 8), (66, 36), (66, 72), (30, 72), (30, 36)], fill="#ECF0F1", outline=INK, width=3)
        d.polygon([(48, 8), (64, 32), (32, 32)], fill="#E74C3C", outline=INK)
        d.polygon([(30, 56), (16, 78), (30, 72)], fill="#E74C3C", outline=INK)
        d.polygon([(66, 56), (80, 78), (66, 72)], fill="#E74C3C", outline=INK)
        d.ellipse([38, 38, 58, 58], fill="#5DADE2", outline=INK, width=2)
        d.polygon([(38, 72), (58, 72), (48, 90)], fill="#F39C12")
    elif pid == "astronaut":
        # Life-support backpack & helmet antenna
        d.rounded_rectangle([24, 42, 72, 74], radius=8, fill="#BDC3C7", outline=INK, width=2)
        d.line([(62, 18), (62, 6)], fill="#7F8C8D", width=3)
        d.ellipse([58, 3, 66, 11], fill="#E74C3C", outline=INK, width=1)

        # Waving spacesuit arms & dark space gloves
        d.line([(32, 52), (16, 40)], fill="#FFFFFF", width=9)
        d.line([(64, 52), (80, 62)], fill="#FFFFFF", width=9)
        d.ellipse([10, 34, 21, 45], fill="#566573", outline=INK, width=2)
        d.ellipse([75, 57, 86, 68], fill="#566573", outline=INK, width=2)

        # Spacesuit legs & heavy moon boots
        d.rectangle([34, 72, 45, 84], fill="#FFFFFF", outline=INK, width=2)
        d.rectangle([51, 72, 62, 84], fill="#FFFFFF", outline=INK, width=2)
        d.rounded_rectangle([30, 82, 46, 91], radius=4, fill="#566573", outline=INK, width=2)
        d.rounded_rectangle([50, 82, 66, 91], radius=4, fill="#566573", outline=INK, width=2)

        # Torso, utility belt & chest control unit
        d.rounded_rectangle([30, 44, 66, 76], radius=10, fill="#FFFFFF", outline=INK, width=3)
        d.rectangle([31, 67, 65, 72], fill="#E67E22", outline=INK, width=1)
        d.rounded_rectangle([38, 50, 58, 63], radius=3, fill="#D5D8DC", outline=INK, width=2)
        for bx, bcol in [(43, "#E74C3C"), (48, "#2ECC71"), (53, "#3498DB")]:
            d.ellipse([bx - 2, 54, bx + 2, 58], fill=bcol)

        # Space helmet, ear pods, dark-blue visor & friendly astronaut face
        d.rounded_rectangle([23, 25, 29, 39], radius=3, fill="#E67E22", outline=INK, width=2)
        d.rounded_rectangle([67, 25, 73, 39], radius=3, fill="#E67E22", outline=INK, width=2)
        d.ellipse([26, 12, 70, 52], fill="#FFFFFF", outline=INK, width=3)
        d.rounded_rectangle([32, 19, 64, 43], radius=11, fill="#1B4F72", outline="#5DADE2", width=2)
        # Friendly smiling face visible through visor + visor shine
        d.ellipse([37, 23, 59, 41], fill="#FAD7A0")
        d.ellipse([42, 29, 46, 33], fill=INK)
        d.ellipse([50, 29, 54, 33], fill=INK)
        d.arc([43, 33, 53, 39], 15, 165, fill=INK, width=2)
        d.arc([34, 21, 52, 35], 190, 260, fill="#FFFFFF", width=2)
    elif pid == "alien":
        # Cute friendly green Martian with 3 eyes, glowing antennae, belt, boots, and waving arms
        # Waving arms & little three-finger hands
        d.line([(32, 62), (16, 48)], fill="#2ECC71", width=7)
        d.line([(64, 62), (80, 48)], fill="#2ECC71", width=7)
        d.ellipse([11, 43, 21, 53], fill="#58D68D", outline=INK, width=2)
        d.ellipse([75, 43, 85, 53], fill="#58D68D", outline=INK, width=2)
        # Legs & space boots
        d.rectangle([36, 76, 44, 88], fill="#2ECC71", outline=INK, width=2)
        d.rectangle([52, 76, 60, 88], fill="#2ECC71", outline=INK, width=2)
        d.ellipse([32, 84, 46, 92], fill="#8E44AD", outline=INK, width=2)
        d.ellipse([50, 84, 64, 92], fill="#8E44AD", outline=INK, width=2)
        # Torso & purple space tunic belt
        d.rounded_rectangle([32, 54, 64, 80], radius=10, fill="#2ECC71", outline=INK, width=3)
        d.rectangle([32, 66, 64, 72], fill="#8E44AD", outline=INK, width=1)
        d.ellipse([44, 65, 52, 73], fill="#F1C40F", outline=INK, width=1)
        # Dual antennae with glowing yellow bulbs
        d.line([(38, 22), (30, 10)], fill="#27AE60", width=3)
        d.line([(58, 22), (66, 10)], fill="#27AE60", width=3)
        d.ellipse([25, 5, 35, 15], fill="#F7DC6F", outline=INK, width=2)
        d.ellipse([61, 5, 71, 15], fill="#F7DC6F", outline=INK, width=2)
        # Big pear-shaped alien head
        d.ellipse([22, 18, 74, 58], fill="#58D68D", outline=INK, width=3)
        # Three friendly eyes with white shine
        for ex, ey, er in [(34, 36, 5), (48, 30, 5), (62, 36, 5)]:
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill="#FFFFFF", outline=INK, width=2)
            d.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], fill=INK)
        # Happy wide smile & rosy cheeks
        d.ellipse([27, 43, 34, 48], fill="#82E0AA")
        d.ellipse([62, 43, 69, 48], fill="#82E0AA")
        d.arc([38, 41, 58, 53], 15, 165, fill=INK, width=2)
    elif pid == "ufo":
        # Classic silver flying saucer with tractor beam, tinted dome, mini pilot, and glowing rim lights
        # Soft translucent tractor beam underneath
        d.polygon([(34, 62), (62, 62), (76, 88), (20, 88)], fill="#AED6F1")
        d.line([(34, 62), (20, 88)], fill="#5DADE2", width=2)
        d.line([(62, 62), (76, 88)], fill="#5DADE2", width=2)
        # Landing tripod struts
        d.line([(28, 60), (22, 70)], fill="#566573", width=3)
        d.line([(68, 60), (74, 70)], fill="#566573", width=3)
        # Clear glass cockpit dome with cute tiny green pilot silhouette
        d.chord([26, 16, 70, 56], 180, 360, fill="#85C1E9", outline=INK, width=3)
        d.ellipse([41, 26, 55, 40], fill="#58D68D", outline=INK, width=2)
        d.ellipse([44, 30, 47, 33], fill=INK)
        d.ellipse([49, 30, 52, 33], fill=INK)
        d.arc([32, 21, 64, 48], 200, 265, fill="#FFFFFF", width=3)
        # Lower hull & wide metallic saucer rim
        d.chord([22, 44, 74, 68], 0, 180, fill="#7F8C8D", outline=INK, width=3)
        d.ellipse([8, 38, 88, 62], fill="#D7DBDD", outline=INK, width=3)
        d.arc([14, 42, 82, 58], 185, 355, fill="#FFFFFF", width=2)
        # Colorful glowing perimeter lights
        for lx, lcol in [(20, "#E74C3C"), (34, "#F1C40F"), (48, "#2ECC71"), (62, "#F1C40F"), (76, "#E74C3C")]:
            d.ellipse([lx - 4, 47, lx + 4, 55], fill=lcol, outline=INK, width=1)
    elif pid == "planet":
        d.ellipse([22, 22, 74, 74], fill="#E67E22", outline=INK, width=3)
        d.ellipse([34, 34, 46, 46], fill="#D35400")
    elif pid == "meteor":
        d.polygon([(14, 16), (62, 44), (44, 62)], fill="#F39C12")
        d.ellipse([44, 42, 82, 80], fill="#7E5109", outline=INK, width=3)
    elif pid == "robot":
        # Glowing top antenna & side ear bolts
        d.line([(48, 17), (48, 7)], fill="#566573", width=3)
        d.ellipse([43, 3, 53, 13], fill="#E74C3C", outline=INK, width=2)
        d.rectangle([21, 25, 27, 37], fill="#F39C12", outline=INK, width=2)
        d.rectangle([69, 25, 75, 37], fill="#F39C12", outline=INK, width=2)

        # Robot legs & heavy space boots
        d.rectangle([34, 72, 43, 83], fill="#7F8C8D", outline=INK, width=2)
        d.rectangle([53, 72, 62, 83], fill="#7F8C8D", outline=INK, width=2)
        d.rounded_rectangle([29, 81, 45, 90], radius=3, fill="#2C3E50", outline=INK, width=2)
        d.rounded_rectangle([51, 81, 67, 90], radius=3, fill="#2C3E50", outline=INK, width=2)

        # Articulated arms & pincer claws
        d.line([(26, 52), (14, 62)], fill="#7F8C8D", width=5)
        d.line([(70, 52), (82, 42)], fill="#7F8C8D", width=5)
        d.chord([7, 57, 21, 71], 45, 315, fill="#E67E22", outline=INK, width=2)
        d.chord([75, 34, 89, 48], 225, 135, fill="#E67E22", outline=INK, width=2)

        # Neck & detailed metallic torso with chest screen and buttons
        d.rectangle([42, 43, 54, 48], fill="#566573", outline=INK, width=1)
        d.rounded_rectangle([26, 47, 70, 75], radius=7, fill="#BDC3C7", outline=INK, width=3)
        d.rounded_rectangle([33, 52, 63, 64], radius=3, fill="#1B2631", outline="#5DADE2", width=1)
        d.line([(36, 58), (43, 58), (46, 54), (50, 62), (53, 58), (60, 58)], fill="#2ECC71", width=2)
        for bx, bcol in [(36, "#E74C3C"), (44, "#F1C40F"), (52, "#3498DB"), (60, "#2ECC71")]:
            d.ellipse([bx - 2, 67, bx + 2, 71], fill=bcol)

        # Rounded robot head & glowing visor face
        d.rounded_rectangle([26, 16, 70, 44], radius=8, fill="#D5D8DC", outline=INK, width=3)
        d.rounded_rectangle([32, 21, 64, 39], radius=5, fill="#1B2631", outline="#566573", width=2)
        d.ellipse([37, 25, 44, 32], fill="#5DADE2")
        d.ellipse([52, 25, 59, 32], fill="#5DADE2")
        d.arc([42, 30, 54, 37], 15, 165, fill="#5DADE2", width=2)
    elif pid == "flag_space":
        d.line([(28, 14), (28, 88)], fill="#ECF0F1", width=4)
        d.rectangle([30, 16, 76, 44], fill="#3498DB", outline=INK, width=2)
    elif pid in ("adv_crescent_moon", "adv_moon_crescent"):
        # Clean closed crescent moon polygon with golden shading, craters, and twinkling stars
        outer_arc = []
        inner_arc = []
        for deg in range(42, 319, 6):
            rad = math.radians(deg)
            outer_arc.append((int(50 + 36 * math.cos(rad)), int(48 + 38 * math.sin(rad))))
        for deg in range(62, 299, 6):
            rad = math.radians(deg)
            inner_arc.append((int(66 + 31 * math.cos(rad)), int(48 + 31 * math.sin(rad))))

        crescent = outer_arc + list(reversed(inner_arc))
        d.polygon(crescent, fill="#F7DC6F", outline=INK)
        d.line(outer_arc, fill=INK, width=3)
        d.line(inner_arc, fill=INK, width=3)

        # Warm golden crescent craters
        for cx, cy, cr in [(25, 34, 4), (21, 52, 5), (30, 68, 3)]:
            d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill="#F4D03F", outline="#D4AC0D", width=1)

        # Two twinkling 4-point stars nestled in the crescent curve
        for sx, sy, r in [(64, 34, 6), (74, 54, 5)]:
            d.polygon(
                [(sx, sy - r), (sx + 2, sy - 2), (sx + r, sy), (sx + 2, sy + 2),
                 (sx, sy + r), (sx - 2, sy + 2), (sx - r, sy), (sx - 2, sy - 2)],
                fill="#FEF9E7",
                outline="#F39C12",
            )
    elif pid == "adv_ring_planet":
        # Back half of ring drawn FIRST, planet drawn OVER it, front half drawn LAST
        d.arc([6, 38, 90, 62], 180, 360, fill="#F1C40F", width=6)
        d.ellipse([24, 24, 72, 72], fill="#8E44AD", outline=INK, width=3)
        d.arc([6, 38, 90, 62], 0, 180, fill="#F1C40F", width=6)
    elif pid == "adv_comet":
        d.polygon([(14, 20), (62, 46), (48, 64)], fill="#5DADE2")
        d.ellipse([48, 42, 82, 76], fill="#F7DC6F", outline=INK, width=3)
    elif pid == "adv_rover":
        # Rear dish antenna & tall camera mast with twin stereo lenses
        d.line([(26, 44), (20, 26)], fill="#7F8C8D", width=3)
        d.arc([10, 16, 28, 34], 300, 140, fill="#ECF0F1", width=4)
        d.rectangle([62, 22, 68, 44], fill="#BDC3C7", outline=INK, width=2)
        d.rounded_rectangle([54, 14, 78, 26], radius=4, fill="#ECF0F1", outline=INK, width=2)
        d.ellipse([58, 17, 64, 23], fill="#3498DB", outline=INK, width=1)
        d.ellipse([68, 17, 74, 23], fill="#E74C3C", outline=INK, width=1)

        # Rover chassis body with gold foil panel & blue solar deck
        d.rounded_rectangle([20, 42, 76, 64], radius=6, fill="#ECF0F1", outline=INK, width=3)
        d.rectangle([22, 39, 74, 44], fill="#2471A3", outline=INK, width=1)
        d.rectangle([28, 47, 56, 59], fill="#F1C40F", outline=INK, width=1)
        d.ellipse([62, 48, 71, 57], fill="#5DADE2", outline=INK, width=1)

        # Rocker-bogie suspension struts & 3 rugged off-road wheels
        d.line([(24, 62), (24, 72)], fill="#566573", width=4)
        d.line([(48, 62), (48, 72)], fill="#566573", width=4)
        d.line([(72, 62), (72, 72)], fill="#566573", width=4)
        d.line([(24, 65), (72, 65)], fill="#7F8C8D", width=3)
        for wx in (24, 48, 72):
            d.ellipse([wx - 9, 64, wx + 9, 82], fill="#2C3E50", outline=INK, width=2)
            d.ellipse([wx - 4, 69, wx + 4, 77], fill="#E67E22", outline=INK, width=1)
    elif pid == "adv_satellite":
        # Solar array support struts & angled blue solar wings with gold cell grids
        d.line([(8, 48), (88, 48)], fill="#7F8C8D", width=4)
        for x0, x1 in [(8, 34), (62, 88)]:
            d.rounded_rectangle([x0, 32, x1, 64], radius=3, fill="#2471A3", outline=INK, width=2)
            d.line([(x0 + 2, 48), (x1 - 2, 48)], fill="#F1C40F", width=1)
            d.line([((x0 + x1) // 2, 34), ((x0 + x1) // 2, 62)], fill="#F1C40F", width=1)

        # Top telemetry antenna & central satellite bus
        d.line([(48, 28), (48, 13)], fill="#BDC3C7", width=3)
        d.ellipse([44, 10, 52, 18], fill="#E74C3C", outline=INK, width=1)
        d.rounded_rectangle([35, 28, 61, 66], radius=5, fill="#ECF0F1", outline=INK, width=3)
        d.rectangle([37, 41, 59, 53], fill="#F39C12", outline=INK, width=1)
        d.ellipse([44, 32, 52, 39], fill="#5DADE2", outline=INK, width=1)

        # Bottom parabolic dish & green signal waves
        d.chord([34, 60, 62, 80], 0, 180, fill="#BDC3C7", outline=INK, width=2)
        d.line([(48, 70), (48, 78)], fill=INK, width=2)
        d.arc([36, 72, 60, 86], 25, 155, fill="#2ECC71", width=2)
        d.arc([30, 76, 66, 92], 25, 155, fill="#2ECC71", width=2)
    elif pid == "adv_crystal":
        d.polygon([(48, 10), (72, 34), (64, 84), (32, 84), (24, 34)], fill="#48C9B0", outline=INK, width=3)
    elif pid == "adv_telescope":
        d.line([(20, 26), (72, 54)], fill="#E74C3C", width=12)
        d.line([(48, 44), (32, 86)], fill=INK, width=4)
        d.line([(48, 44), (64, 86)], fill=INK, width=4)
    elif pid == "adv_earth":
        d.ellipse([18, 18, 78, 78], fill="#2E86C1", outline=INK, width=3)
        d.ellipse([28, 28, 48, 48], fill="#27AE60")
        d.ellipse([50, 46, 70, 66], fill="#27AE60")
    elif pid == "adv_shuttle":
        d.polygon([(48, 10), (62, 40), (78, 74), (18, 74), (34, 40)], fill="#FFFFFF", outline=INK)
        d.polygon([(48, 10), (56, 26), (40, 26)], fill=INK)
    elif pid == "adv_laser":
        d.rounded_rectangle([18, 36, 68, 56], radius=6, fill="#8E44AD", outline=INK, width=2)
        d.rectangle([24, 54, 36, 76], fill="#566573", outline=INK, width=2)
        d.line([(70, 46), (88, 46)], fill="#2ECC71", width=5)
    elif pid == "adv_spacedog":
        d.ellipse([30, 46, 66, 84], fill="#BA4A00", outline=INK, width=3)
        d.ellipse([24, 16, 72, 62], outline="#85C1E9", width=4)
        d.ellipse([32, 24, 64, 54], fill="#BA4A00", outline=INK, width=2)
    elif pid == "adv_station":
        d.rectangle([16, 44, 80, 52], fill="#BDC3C7", outline=INK, width=2)
        d.ellipse([36, 28, 60, 68], fill="#ECF0F1", outline=INK, width=3)
    elif pid == "adv_blackhole":
        d.ellipse([14, 14, 82, 82], fill="#8E44AD")
        d.ellipse([24, 24, 72, 72], fill="#F39C12")
        d.ellipse([34, 34, 62, 62], fill="#000000")

    # ================= 4. OCEAN (21) =================
    elif pid == "submarine":
        d.rounded_rectangle([14, 38, 82, 72], radius=18, fill="#F1C40F", outline=INK, width=3)
        d.rectangle([38, 22, 58, 40], fill="#F39C12", outline=INK, width=3)
        d.line([(48, 12), (48, 22), (58, 12)], fill=INK, width=4)
        for wx in [30, 48, 66]:
            d.ellipse([wx - 6, 49, wx + 6, 61], fill="#85C1E9", outline=INK, width=2)
    elif pid == "fish":
        # Flowing top dorsal fin, bottom pelvic fin, and fan-shaped tail fin
        d.polygon([(36, 32), (48, 16), (62, 32)], fill="#E67E22", outline=INK)
        d.polygon([(38, 64), (48, 78), (58, 64)], fill="#E67E22", outline=INK)
        d.polygon([(24, 48), (6, 28), (12, 48), (6, 68)], fill="#F39C12", outline=INK)
        d.line([(20, 48), (10, 36)], fill="#D35400", width=2)
        d.line([(20, 48), (10, 60)], fill="#D35400", width=2)

        # Plump goldfish/clownfish body with white & dark-trimmed stripes
        d.ellipse([20, 28, 78, 68], fill="#F39C12", outline=INK, width=3)
        d.polygon([(34, 31), (41, 30), (41, 66), (34, 65)], fill="#FFFFFF", outline=INK)
        d.polygon([(52, 30), (59, 31), (59, 65), (52, 66)], fill="#FFFFFF", outline=INK)

        # Side pectoral fin, big cartoon eye with highlight, rosy cheek, and smile
        d.polygon([(46, 50), (35, 62), (48, 62)], fill="#F7DC6F", outline=INK)
        d.ellipse([61, 38, 71, 48], fill="#FFFFFF", outline=INK, width=2)
        d.ellipse([64, 40, 69, 45], fill=INK)
        d.ellipse([65, 41, 67, 43], fill="#FFFFFF")
        d.arc([64, 49, 76, 58], 20, 160, fill=INK, width=2)

        # Little rising water bubbles
        for bx, by, br in [(83, 34, 4), (88, 22, 3)]:
            d.ellipse([bx - br, by - br, bx + br, by + br], fill="#D6EAF8", outline="#3498DB", width=1)
    elif pid == "shark":
        # Curved top dorsal fin, rear tail fin, and far pectoral fin
        d.polygon([(38, 36), (48, 13), (58, 36)], fill="#5D6D7E", outline=INK)
        d.polygon([(20, 50), (4, 30), (11, 50), (4, 70)], fill="#5D6D7E", outline=INK)
        d.polygon([(52, 60), (62, 74), (66, 58)], fill="#566573", outline=INK)

        # Streamlined shark torpedo body & white belly
        d.polygon(
            [(14, 50), (34, 33), (66, 33), (88, 48), (74, 62), (34, 63)],
            fill="#7F8C8D",
            outline=INK,
        )
        d.polygon(
            [(18, 52), (42, 50), (85, 49), (74, 62), (34, 63)],
            fill="#ECF0F1",
            outline=INK,
        )

        # Foreground swept pectoral fin & 3 gill slits
        d.polygon([(46, 52), (34, 76), (52, 62)], fill="#5D6D7E", outline=INK)
        for gx in (55, 60, 65):
            d.arc([gx, 41, gx + 5, 52], 260, 100, fill="#2C3E50", width=2)

        # Expressive cartoon eye with shine & toothy shark grin
        d.ellipse([69, 39, 77, 47], fill="#FFFFFF", outline=INK, width=2)
        d.ellipse([72, 41, 76, 45], fill=INK)
        d.ellipse([73, 42, 75, 44], fill="#FFFFFF")
        d.polygon([(66, 52), (84, 50), (76, 58)], fill="#C0392B", outline=INK)
        for tx in (69, 74, 79):
            d.polygon([(tx, 51), (tx + 4, 51), (tx + 2, 55)], fill="#FFFFFF")
    elif pid == "turtle":
        # Rear swimming flipper & far-side front flipper
        d.polygon([(22, 54), (8, 62), (16, 70), (28, 60)], fill="#27AE60", outline=INK)
        d.polygon([(58, 52), (72, 66), (62, 70), (50, 56)], fill="#229954", outline=INK)

        # Cream underbelly plastron & neck
        d.arc([20, 46, 76, 66], 0, 180, fill="#F9E79F", width=6)
        d.polygon([(64, 44), (78, 34), (82, 46), (68, 54)], fill="#58D68D", outline=INK)

        # Domed emerald shell with golden rim & hexagonal scute pattern
        d.chord([16, 22, 76, 80], 180, 360, fill="#1E8449", outline=INK, width=3)
        d.ellipse([15, 47, 77, 56], fill="#F4D03F", outline=INK, width=2)
        # Inner shell scutes
        d.polygon([(36, 30), (56, 30), (62, 42), (46, 47), (30, 42)], fill="#2ECC71", outline="#145A32")
        d.line([(46, 23), (46, 30)], fill="#145A32", width=2)
        d.line([(30, 42), (20, 47)], fill="#145A32", width=2)
        d.line([(62, 42), (72, 47)], fill="#145A32", width=2)

        # Large swept foreground swimming flipper
        d.polygon([(46, 54), (32, 78), (44, 80), (58, 56)], fill="#58D68D", outline=INK)

        # Cute sea turtle head, big eye with shine, and happy smile
        d.ellipse([70, 28, 92, 48], fill="#58D68D", outline=INK, width=3)
        d.ellipse([79, 32, 85, 38], fill=INK)
        d.ellipse([80, 33, 82, 35], fill="#FFFFFF")
        d.arc([78, 39, 90, 45], 15, 165, fill=INK, width=2)
    elif pid == "crab":
        # Legs, raised pincer claws, stalk eyes, spotted shell, and smile
        for lx, dir_x in [(26, -1), (24, -1), (28, -1), (70, 1), (72, 1), (68, 1)]:
            ly = 56 if lx in (26, 70) else (64 if lx in (24, 72) else 72)
            d.line([(lx, ly), (lx + dir_x * 16, ly + 8), (lx + dir_x * 20, ly + 18)], fill="#C0392B", width=4)
        # Claw arms & pincers
        d.line([(28, 44), (16, 28)], fill="#E74C3C", width=5)
        d.line([(68, 44), (80, 28)], fill="#E74C3C", width=5)
        d.chord([6, 12, 28, 34], 40, 320, fill="#E74C3C", outline=INK, width=2)
        d.chord([68, 12, 90, 34], 220, 140, fill="#E74C3C", outline=INK, width=2)
        # Eye stalks
        d.line([(38, 40), (36, 26)], fill="#C0392B", width=3)
        d.line([(58, 40), (60, 26)], fill="#C0392B", width=3)
        d.ellipse([31, 20, 41, 30], fill="#FFFFFF", outline=INK, width=2)
        d.ellipse([55, 20, 65, 30], fill="#FFFFFF", outline=INK, width=2)
        d.ellipse([34, 23, 38, 27], fill=INK)
        d.ellipse([58, 23, 62, 27], fill=INK)
        # Main shell
        d.ellipse([20, 38, 76, 76], fill="#E74C3C", outline=INK, width=3)
        d.arc([38, 54, 58, 66], 15, 165, fill=INK, width=2)
    elif pid == "chest":
        d.rectangle([20, 44, 76, 82], fill="#873600", outline=INK, width=3)
        d.chord([20, 24, 76, 64], 180, 360, fill="#A04000", outline=INK, width=3)
        d.rectangle([43, 40, 53, 56], fill="#F1C40F", outline=INK, width=2)
    elif pid == "shell":
        # Scalloped fan seashell with radiating ridges and bottom hinge
        d.polygon([(36, 74), (60, 74), (66, 84), (30, 84)], fill="#F1948A", outline=INK)
        d.chord([12, 16, 84, 88], 185, 355, fill="#FADBD8", outline=INK, width=3)
        for rx in (24, 36, 48, 60, 72):
            d.line([(48, 74), (rx, 24)], fill="#EC7063", width=2)
        for sx in range(18, 76, 12):
            d.ellipse([sx, 16, sx + 12, 28], fill="#FADBD8", outline=INK, width=2)
        d.chord([16, 22, 80, 84], 190, 350, fill="#FADBD8")
        for rx in (26, 37, 48, 59, 70):
            d.line([(48, 74), (rx, 24)], fill="#E6B0AA", width=2)
    elif pid == "boat":
        d.polygon([(14, 58), (82, 58), (70, 82), (26, 82)], fill="#873600", outline=INK, width=3)
        d.line([(48, 14), (48, 58)], fill=INK, width=4)
        d.polygon([(48, 16), (78, 50), (48, 50)], fill="#FFFFFF", outline=INK)
    elif pid == "adv_octopus":
        d.ellipse([22, 14, 74, 60], fill="#AF7AC5", outline=INK, width=3)
        for tx in (24, 38, 52, 66):
            d.rectangle([tx - 4, 52, tx + 4, 84], fill="#AF7AC5", outline=INK, width=2)
        d.ellipse([34, 32, 41, 40], fill=INK)
        d.ellipse([55, 32, 62, 40], fill=INK)
    elif pid == "adv_whale":
        d.rounded_rectangle([14, 32, 76, 74], radius=20, fill="#2E86C1", outline=INK, width=3)
        d.polygon([(74, 52), (90, 38), (90, 68)], fill="#2E86C1", outline=INK)
        d.ellipse([26, 46, 33, 53], fill=INK)
        d.line([(44, 32), (44, 16)], fill="#85C1E9", width=3)
    elif pid == "adv_starfish":
        d.polygon([(48, 10), (58, 36), (86, 38), (64, 56), (72, 84), (48, 68), (24, 84), (32, 56), (10, 38), (38, 36)], fill="#F39C12", outline=INK)
    elif pid == "adv_anchor":
        d.line([(48, 22), (48, 80)], fill="#34495E", width=6)
        d.line([(30, 36), (66, 36)], fill="#34495E", width=5)
        d.arc([22, 46, 74, 84], 0, 180, fill="#34495E", width=6)
    elif pid == "adv_seaweed":
        for sx in (30, 48, 66):
            d.line([(sx, 86), (sx - 6, 62), (sx + 6, 38), (sx - 4, 16)], fill="#1E8449", width=7)
    elif pid == "adv_bottle":
        d.rounded_rectangle([32, 34, 64, 86], radius=10, fill="#AED6F1", outline=INK, width=3)
        d.rectangle([42, 18, 54, 36], fill="#AED6F1", outline=INK, width=3)
    elif pid == "adv_dolphin":
        d.arc([14, 24, 82, 74], 180, 360, fill="#5DADE2", width=16)
        d.polygon([(44, 24), (52, 12), (58, 26)], fill="#2E86C1", outline=INK)
        d.polygon([(14, 50), (4, 42), (8, 58)], fill="#2E86C1", outline=INK)
        d.ellipse([66, 36, 71, 41], fill=INK)
    elif pid == "adv_seahorse":
        d.arc([34, 18, 66, 56], 270, 120, fill="#F39C12", width=11)
        d.arc([36, 48, 62, 82], 90, 290, fill="#F39C12", width=9)
        d.polygon([(52, 24), (68, 28), (52, 32)], fill="#E67E22", outline=INK)
        d.ellipse([48, 22, 53, 27], fill=INK)
    elif pid == "adv_jellyfish":
        d.chord([22, 16, 74, 62], 180, 360, fill="#F1948A", outline=INK, width=3)
        for tx in (32, 44, 56, 66):
            d.line([(tx, 40), (tx - 3, 62), (tx + 3, 82)], fill="#EC7063", width=3)
    elif pid == "adv_coral":
        for bx, tx, ty in [(48, 26, 26), (48, 48, 18), (48, 70, 26)]:
            d.line([(bx, 82), (tx, ty)], fill="#EC7063", width=8)
            d.ellipse([tx - 6, ty - 6, tx + 6, ty + 6], fill="#F1948A")
    elif pid == "adv_island":
        d.chord([14, 56, 82, 92], 180, 360, fill="#F7DC6F", outline=INK, width=2)
        d.line([(48, 60), (44, 24)], fill="#7E5109", width=6)
        for lx, ly in [(24, 30), (44, 14), (68, 30)]:
            d.ellipse([lx - 12, ly - 6, lx + 12, ly + 8], fill="#27AE60", outline=INK, width=2)
    elif pid == "adv_pirate_ship":
        d.polygon([(14, 56), (82, 56), (70, 82), (26, 82)], fill="#6E2C00", outline=INK, width=3)
        d.line([(48, 14), (48, 56)], fill=INK, width=4)
        d.polygon([(48, 16), (76, 48), (48, 48)], fill="#2C3E50", outline=INK)
        d.ellipse([54, 30, 62, 38], fill="#FFFFFF")
    elif pid == "adv_lighthouse":
        d.polygon([(36, 84), (60, 84), (54, 28), (42, 28)], fill="#FFFFFF", outline=INK, width=3)
        d.rectangle([38, 56, 58, 68], fill="#E74C3C")
        d.rectangle([41, 20, 55, 30], fill="#F7DC6F", outline=INK, width=2)
        d.polygon([(38, 20), (58, 20), (48, 10)], fill="#C0392B", outline=INK)
    elif pid == "car":
        d.rounded_rectangle([12, 44, 84, 70], radius=8, fill="#3498DB", outline=INK, width=3)
        d.polygon([(26, 44), (36, 26), (62, 26), (72, 44)], fill="#5DADE2", outline=INK)
        d.ellipse([20, 62, 36, 78], fill=INK)
        d.ellipse([60, 62, 76, 78], fill=INK)
    elif pid == "truck":
        # Box delivery truck facing right with cargo box, stripe, sloped cab, windshield, and wheels
        # Chassis frame & rear bumper
        d.rectangle([8, 64, 88, 71], fill="#2C3E50", outline=INK, width=2)
        d.rectangle([5, 62, 11, 72], fill="#7F8C8D", outline=INK, width=1)
        # Main cargo box (left) with roof trim, accent stripe, and rear door edge
        d.rounded_rectangle([8, 22, 58, 66], radius=4, fill="#27AE60", outline=INK, width=3)
        d.rectangle([10, 24, 56, 29], fill="#58D68D")
        d.rectangle([10, 44, 56, 51], fill="#F1C40F")
        d.line([(15, 24), (15, 64)], fill="#1E8449", width=2)
        # Front cab (right) with sloped windshield, door panel, and side mirror
        d.polygon([(58, 30), (77, 30), (88, 48), (88, 66), (58, 66)], fill="#E67E22", outline=INK)
        d.polygon([(63, 34), (75, 34), (83, 48), (63, 48)], fill="#AED6F1", outline=INK)
        d.rectangle([62, 51, 72, 54], fill="#2C3E50")
        d.rectangle([77, 36, 80, 46], fill="#2C3E50")
        # Headlight & front chrome bumper
        d.ellipse([84, 52, 90, 59], fill="#F7DC6F", outline=INK, width=1)
        d.rectangle([86, 61, 92, 71], fill="#BDC3C7", outline=INK, width=1)
        # Detailed rear & front wheels with hubcaps
        for wx in (24, 72):
            d.ellipse([wx - 10, 60, wx + 10, 80], fill="#1C2833", outline=INK, width=2)
            d.ellipse([wx - 4, 66, wx + 4, 74], fill="#BDC3C7")
    elif pid == "airplane":
        # Classic side-profile flying prop plane (faces right)
        # Rear tail fin & horizontal stabilizer
        d.polygon([(12, 46), (10, 26), (24, 26), (32, 44)], fill="#F1C40F", outline=INK)
        d.ellipse([8, 48, 28, 56], fill="#3498DB", outline=INK, width=2)
        # Main red fuselage body (tapered tail to blunt engine cowling)
        d.polygon([(14, 46), (74, 38), (74, 62), (14, 54)], fill="#E74C3C", outline=INK)
        d.rounded_rectangle([62, 38, 78, 62], radius=6, fill="#C0392B", outline=INK, width=2)
        # Yellow racing stripe along fuselage
        d.polygon([(16, 49), (74, 47), (74, 53), (16, 51)], fill="#F1C40F")
        # Cockpit cutout & pilot helmet/goggles
        d.chord([36, 30, 56, 48], 180, 360, fill="#2C3E50", outline=INK, width=2)
        d.ellipse([41, 28, 53, 40], fill="#873600", outline=INK, width=2)
        d.ellipse([48, 31, 54, 36], fill="#85C1E9", outline=INK, width=1)
        # Upper & lower blue wings with vertical struts
        d.rounded_rectangle([38, 20, 68, 27], radius=3, fill="#3498DB", outline=INK, width=2)
        d.rounded_rectangle([38, 56, 68, 63], radius=3, fill="#2980B9", outline=INK, width=2)
        d.line([(45, 27), (45, 56)], fill="#7E5109", width=2)
        d.line([(61, 27), (61, 56)], fill="#7E5109", width=2)
        # Front spinner nose & spinning propeller blades
        d.polygon([(78, 42), (87, 50), (78, 58)], fill="#F1C40F", outline=INK)
        d.ellipse([82, 24, 88, 76], fill="#BDC3C7", outline=INK, width=2)
    elif pid == "train":
        # Classic steam locomotive facing right with cowcatcher, smokestack, steam puffs, cab, and driving wheels
        # Puffs of steam rising from smokestack
        for sx, sy, r in [(70, 12, 6), (60, 8, 7), (48, 7, 6)]:
            d.ellipse([sx - r, sy - r, sx + r, sy + r], fill="#ECF0F1", outline="#BDC3C7", width=2)
        # Flared smokestack & brass steam dome
        d.polygon([(64, 36), (62, 18), (74, 18), (72, 36)], fill="#2C3E50", outline=INK)
        d.chord([44, 26, 58, 42], 180, 360, fill="#F1C40F", outline=INK, width=2)
        # Engineer cab (left) & cylindrical boiler (right)
        d.rectangle([14, 24, 42, 66], fill="#C0392B", outline=INK, width=2)
        d.rounded_rectangle([10, 19, 45, 25], radius=3, fill="#2C3E50", outline=INK, width=2)
        d.rounded_rectangle([19, 29, 36, 44], radius=3, fill="#AED6F1", outline=INK, width=2)
        d.rounded_rectangle([38, 36, 80, 62], radius=6, fill="#E74C3C", outline=INK, width=2)
        # Gold boiler bands & headlight
        d.line([(50, 36), (50, 62)], fill="#F1C40F", width=3)
        d.line([(64, 36), (64, 62)], fill="#F1C40F", width=3)
        d.ellipse([76, 38, 84, 48], fill="#F7DC6F", outline=INK, width=2)
        # Chassis frame & front cowcatcher
        d.rectangle([12, 60, 82, 68], fill="#2C3E50", outline=INK, width=2)
        d.polygon([(80, 56), (92, 72), (80, 72)], fill="#E67E22", outline=INK)
        # Two large rear driving wheels with connecting rod + smaller front wheel
        for wx in (26, 48):
            d.ellipse([wx - 11, 62, wx + 11, 84], fill="#C0392B", outline=INK, width=3)
            d.ellipse([wx - 4, 69, wx + 4, 77], fill="#F1C40F", outline=INK, width=1)
        d.line([(26, 73), (48, 73)], fill="#BDC3C7", width=4)
        d.ellipse([66, 68, 80, 82], fill="#2C3E50", outline=INK, width=2)
        d.ellipse([71, 73, 75, 77], fill="#BDC3C7")
    elif pid == "helicopter":
        # Landing skids & struts
        d.line([(36, 64), (32, 76)], fill="#566573", width=3)
        d.line([(60, 64), (64, 76)], fill="#566573", width=3)
        d.line([(22, 76), (76, 76)], fill="#2C3E50", width=4)
        d.arc([70, 68, 82, 78], 270, 90, fill="#2C3E50", width=3)
        # Tail boom, tail fin & tail rotor
        d.polygon([(38, 42), (10, 38), (10, 46), (38, 54)], fill="#F39C12", outline=INK)
        d.polygon([(8, 28), (18, 28), (22, 42), (10, 42)], fill="#E67E22", outline=INK)
        d.line([(10, 26), (10, 48)], fill="#2C3E50", width=3)
        # Main cabin body
        d.ellipse([30, 32, 82, 66], fill="#F1C40F", outline=INK, width=3)
        # Curved front cockpit windshield & side window
        d.chord([48, 34, 80, 60], 270, 65, fill="#85C1E9", outline=INK, width=2)
        d.rounded_rectangle([38, 40, 50, 52], radius=3, fill="#85C1E9", outline=INK, width=2)
        # Red accent stripe
        d.line([(32, 55), (78, 55)], fill="#E74C3C", width=3)
        # Main rotor mast & blades
        d.rectangle([52, 23, 58, 33], fill="#566573", outline=INK, width=1)
        d.line([(18, 23), (90, 23)], fill="#2C3E50", width=4)
        d.ellipse([50, 20, 60, 26], fill="#E74C3C", outline=INK, width=1)
    elif pid == "building":
        d.rectangle([24, 14, 72, 86], fill="#F5B041", outline=INK, width=3)
        for wy in [24, 44, 64]:
            d.rectangle([34, wy, 44, wy + 12], fill="#FEF9E7", outline=INK)
            d.rectangle([52, wy, 62, wy + 12], fill="#FEF9E7", outline=INK)
    elif pid == "hydrant":
        # Flanged base, ribbed barrel, domed cap, top nut, and side/front hose nozzles
        d.rectangle([28, 76, 68, 86], fill="#C0392B", outline=INK, width=2)
        d.rectangle([20, 44, 76, 56], fill="#C0392B", outline=INK, width=2)
        d.rectangle([16, 42, 22, 58], fill="#922B21", outline=INK, width=2)
        d.rectangle([74, 42, 80, 58], fill="#922B21", outline=INK, width=2)
        d.rectangle([32, 34, 64, 76], fill="#E74C3C", outline=INK, width=3)
        d.rectangle([28, 32, 68, 38], fill="#C0392B", outline=INK, width=2)
        d.chord([32, 16, 64, 48], 180, 360, fill="#E74C3C", outline=INK, width=3)
        d.rectangle([43, 10, 53, 18], fill="#C0392B", outline=INK, width=2)
        # Front hose cap & hanging chain
        d.ellipse([40, 44, 56, 60], fill="#922B21", outline=INK, width=2)
        d.ellipse([44, 48, 52, 56], fill="#BDC3C7", outline=INK, width=1)
        d.arc([30, 54, 48, 68], 20, 170, fill="#566573", width=2)
    elif pid == "bench":
        d.rectangle([16, 42, 80, 54], fill="#BA7A45", outline=INK, width=2)
        d.rectangle([16, 58, 80, 66], fill="#875A30", outline=INK, width=2)
        d.line([(24, 42), (24, 82)], fill=INK, width=4)
        d.line([(72, 42), (72, 82)], fill=INK, width=4)
    elif pid == "adv_firetruck":
        # Full-width fire truck filling the 96x96 canvas
        d.rectangle([66, 10, 82, 18], fill="#3498DB", outline=INK, width=1)
        d.rectangle([74, 10, 82, 18], fill="#E74C3C", outline=INK, width=1)
        d.rounded_rectangle([4, 28, 62, 74], radius=5, fill="#E74C3C", outline=INK, width=2)
        d.polygon([(60, 17), (84, 17), (93, 42), (93, 74), (60, 74)], fill="#C0392B", outline=INK)
        d.polygon([(65, 22), (80, 22), (88, 42), (65, 42)], fill="#AED6F1", outline=INK)
        d.rectangle([5, 47, 92, 54], fill="#FFFFFF")
        d.rectangle([10, 33, 30, 66], outline="#922B21", width=2)
        d.rectangle([34, 33, 54, 66], outline="#922B21", width=2)
        d.ellipse([15, 53, 27, 65], fill="#F1C40F", outline=INK, width=1)
        d.rectangle([90, 62, 95, 73], fill="#BDC3C7", outline=INK, width=1)
        # Overhead ladder with rungs
        d.line([(4, 20), (58, 20)], fill="#F7DC6F", width=3)
        d.line([(4, 26), (58, 26)], fill="#F7DC6F", width=3)
        for rx in range(8, 57, 8):
            d.line([(rx, 20), (rx, 26)], fill="#B7950B", width=2)
        for wx in (22, 74):
            d.ellipse([wx - 11, 63, wx + 11, 85], fill="#1C2833", outline=INK, width=2)
            d.ellipse([wx - 5, 69, wx + 5, 79], fill="#BDC3C7")
    elif pid == "adv_bus":
        # Classic yellow school bus facing right with roof flashers, windows, folding door, stop sign, and rub rails
        # Roof warning lights (red & amber)
        d.rectangle([16, 20, 24, 26], fill="#E74C3C", outline=INK, width=1)
        d.rectangle([70, 20, 78, 26], fill="#F39C12", outline=INK, width=1)
        # Main yellow bus body & front engine hood
        d.rounded_rectangle([8, 25, 82, 68], radius=7, fill="#F1C40F", outline=INK, width=3)
        d.polygon([(78, 42), (91, 45), (91, 68), (78, 68)], fill="#F39C12", outline=INK)
        d.rectangle([74, 44, 82, 66], fill="#F1C40F")
        # Front windshield & passenger windows
        d.polygon([(74, 29), (80, 29), (85, 44), (74, 44)], fill="#AED6F1", outline=INK)
        for wx in (14, 28, 42, 56):
            d.rounded_rectangle([wx, 31, wx + 11, 45], radius=2, fill="#AED6F1", outline=INK, width=2)
        # Folding front passenger door
        d.rectangle([69, 46, 77, 66], fill="#D6EAF8", outline=INK, width=2)
        d.line([(73, 46), (73, 66)], fill=INK, width=2)
        # Black safety rub rails & octagonal red STOP sign
        d.line([(9, 51), (68, 51)], fill=INK, width=3)
        d.line([(9, 60), (68, 60)], fill=INK, width=3)
        d.polygon([(36, 48), (42, 48), (45, 51), (45, 57), (42, 60), (36, 60), (33, 57), (33, 51)], fill="#E74C3C", outline="#FFFFFF")
        # Headlight & front/rear bumpers
        d.ellipse([86, 51, 92, 57], fill="#FEF9E7", outline=INK, width=1)
        d.rectangle([5, 62, 11, 69], fill="#2C3E50", outline=INK, width=1)
        d.rectangle([88, 62, 94, 69], fill="#2C3E50", outline=INK, width=1)
        # Detailed wheels with hubcaps
        for wx in (24, 72):
            d.ellipse([wx - 10, 59, wx + 10, 79], fill="#1C2833", outline=INK, width=2)
            d.ellipse([wx - 4, 65, wx + 4, 73], fill="#BDC3C7")
    elif pid == "adv_stoplight":
        d.rounded_rectangle([34, 10, 62, 74], radius=8, fill="#2C3E50", outline=INK, width=3)
        for idx, col in enumerate(["#E74C3C", "#F1C40F", "#2ECC71"]):
            y0 = 16 + idx * 18
            d.ellipse([41, y0, 55, y0 + 14], fill=col)
    elif pid == "adv_bicycle":
        # Thick black rubber tires, silver rims, spokes, and hubs
        for wx in (24, 72):
            d.ellipse([wx - 15, 50, wx + 15, 80], outline=INK, width=4)
            d.ellipse([wx - 11, 54, wx + 11, 76], outline="#BDC3C7", width=2)
            for ang in (0, 45, 90, 135):
                rad = math.radians(ang)
                dx, dy = int(10 * math.cos(rad)), int(10 * math.sin(rad))
                d.line([(wx - dx, 65 - dy), (wx + dx, 65 + dy)], fill="#7F8C8D", width=1)
            d.ellipse([wx - 3, 62, wx + 3, 68], fill="#566573", outline=INK, width=1)

        # Classic red diamond frame & front fork
        d.line([(24, 65), (44, 65), (60, 43), (38, 43), (24, 65)], fill="#E74C3C", width=4)
        d.line([(38, 43), (44, 65)], fill="#E74C3C", width=4)
        d.line([(60, 43), (72, 65)], fill="#C0392B", width=4)

        # Seatpost & cushioned black saddle
        d.line([(38, 43), (35, 34)], fill="#BDC3C7", width=3)
        d.rounded_rectangle([27, 30, 43, 36], radius=3, fill="#2C3E50", outline=INK, width=2)

        # Handlebar stem, curved silver handlebars & blue hand grips
        d.line([(60, 43), (58, 30)], fill="#BDC3C7", width=3)
        d.arc([50, 24, 66, 36], 180, 360, fill="#BDC3C7", width=3)
        d.rounded_rectangle([47, 26, 54, 31], radius=2, fill="#3498DB", outline=INK, width=1)

        # Front wicker basket & yellow bell
        d.polygon([(64, 33), (78, 33), (76, 46), (65, 46)], fill="#E59866", outline=INK)
        d.line([(65, 39), (77, 39)], fill="#873600", width=1)
        d.ellipse([56, 22, 62, 27], fill="#F1C40F", outline=INK, width=1)

        # Center chainring gear & pedals
        d.ellipse([39, 60, 49, 70], fill="#BDC3C7", outline=INK, width=2)
        d.line([(44, 65), (49, 73)], fill="#566573", width=2)
        d.rectangle([46, 72, 53, 75], fill="#2C3E50")
    elif pid == "adv_icecream":
        # Golden waffle cone with cross-hatch grid
        d.polygon([(28, 46), (68, 46), (48, 90)], fill="#E59866", outline=INK)
        for dy in (55, 65, 75):
            span = int((90 - dy) * 0.42)
            d.line([(48 - span, dy), (48 + span, dy + 4)], fill="#BA6B2C", width=2)
            d.line([(48 + span, dy), (48 - span, dy + 4)], fill="#BA6B2C", width=2)

        # Bottom mint scoop with scalloped ice-cream rim
        d.ellipse([23, 30, 73, 58], fill="#76D7C4", outline=INK, width=3)
        for sx in range(24, 67, 10):
            d.ellipse([sx, 44, sx + 11, 54], fill="#76D7C4", outline=INK, width=2)
        d.ellipse([26, 33, 70, 52], fill="#76D7C4")

        # Top strawberry scoop with scalloped rim, sprinkles & cherry
        d.ellipse([27, 15, 69, 44], fill="#F1948A", outline=INK, width=3)
        for sx in range(28, 63, 9):
            d.ellipse([sx, 29, sx + 10, 38], fill="#F1948A", outline=INK, width=2)
        d.ellipse([30, 18, 66, 36], fill="#F1948A")

        # Colorful candy sprinkles
        for spx, spy, scol in [(37, 23, "#F1C40F"), (54, 22, "#3498DB"), (45, 28, "#2ECC71"), (58, 29, "#9B59B6")]:
            d.line([(spx, spy), (spx + 4, spy + 2)], fill=scol, width=3)

        # Glossy red cherry & stem on top
        d.arc([47, 5, 59, 17], 160, 320, fill="#1E8449", width=2)
        d.ellipse([42, 10, 54, 22], fill="#E74C3C", outline=INK, width=2)
        d.ellipse([45, 13, 48, 16], fill="#FFFFFF")
    elif pid == "adv_mailbox":
        # Wooden post, support bracket & grass tuft at base
        d.rectangle([43, 54, 53, 88], fill="#875A30", outline=INK, width=2)
        d.polygon([(43, 68), (30, 54), (36, 54), (43, 62)], fill="#6E2C00", outline=INK)
        d.ellipse([34, 83, 62, 90], fill="#27AE60")

        # 3D-perspective blue mailbox body & dark arched front opening
        d.rounded_rectangle([22, 26, 76, 56], radius=14, fill="#2980B9", outline=INK, width=3)
        d.arc([26, 29, 72, 46], 190, 350, fill="#5DADE2", width=3)
        d.rounded_rectangle([18, 26, 42, 56], radius=12, fill="#1B4F72", outline=INK, width=3)

        # White envelope with red stamp peeking out the front
        d.polygon([(12, 42), (34, 38), (38, 52), (16, 56)], fill="#FFFFFF", outline=INK)
        d.line([(12, 42), (25, 48), (34, 38)], fill="#BDC3C7", width=2)
        d.rectangle([28, 41, 32, 45], fill="#E74C3C")

        # Raised red signal flag on the side
        d.line([(60, 40), (60, 14)], fill="#E74C3C", width=4)
        d.polygon([(60, 14), (74, 18), (60, 24)], fill="#E74C3C", outline=INK)
        d.ellipse([56, 36, 64, 44], fill="#F1C40F", outline=INK, width=2)
    elif pid == "adv_tractor":
        d.rectangle([28, 36, 68, 64], fill="#27AE60", outline=INK, width=3)
        d.rectangle([32, 20, 54, 38], fill="#58D68D", outline=INK, width=2)
        d.ellipse([18, 50, 46, 78], fill=INK)
        d.ellipse([58, 60, 76, 78], fill=INK)
    elif pid == "adv_ambulance":
        # Emergency ambulance facing right with roof lightbar, medical cross, stripe, and sloped cab
        # Roof emergency lightbar (red + blue)
        d.rectangle([42, 16, 62, 23], fill="#E74C3C", outline=INK, width=1)
        d.rectangle([52, 16, 62, 23], fill="#3498DB", outline=INK, width=1)
        # Main white rescue box (left) & sloped cab (right)
        d.rounded_rectangle([8, 23, 60, 68], radius=5, fill="#FFFFFF", outline=INK, width=3)
        d.polygon([(58, 28), (78, 28), (88, 46), (88, 68), (58, 68)], fill="#FFFFFF", outline=INK)
        d.rectangle([55, 30, 62, 66], fill="#FFFFFF")
        # Red emergency stripe along lower side
        d.rectangle([9, 53, 87, 59], fill="#E74C3C")
        # Bold red medical cross on rescue box
        d.rectangle([28, 30, 36, 48], fill="#E74C3C")
        d.rectangle([23, 35, 41, 43], fill="#E74C3C")
        # Small frosted rear patient window & front cab windshield
        d.rounded_rectangle([44, 30, 54, 42], radius=2, fill="#D6EAF8", outline=INK, width=2)
        d.polygon([(63, 32), (75, 32), (83, 46), (63, 46)], fill="#AED6F1", outline=INK)
        # Headlight & front/rear bumpers
        d.ellipse([84, 50, 90, 56], fill="#F7DC6F", outline=INK, width=1)
        d.rectangle([5, 62, 10, 69], fill="#7F8C8D", outline=INK, width=1)
        d.rectangle([86, 62, 92, 69], fill="#7F8C8D", outline=INK, width=1)
        # Detailed wheels with hubcaps
        for wx in (24, 72):
            d.ellipse([wx - 10, 60, wx + 10, 80], fill="#1C2833", outline=INK, width=2)
            d.ellipse([wx - 4, 66, wx + 4, 74], fill="#BDC3C7")
    elif pid == "adv_bulldozer":
        # Heavy yellow bulldozer facing right with caterpillar treads, cab, exhaust stack, and curved dozer blade
        # Exhaust stack & operator cab
        d.rectangle([50, 14, 55, 34], fill="#2C3E50", outline=INK, width=1)
        d.rounded_rectangle([20, 18, 48, 44], radius=4, fill="#F1C40F", outline=INK, width=2)
        d.rectangle([25, 22, 43, 38], fill="#AED6F1", outline=INK, width=2)
        # Yellow engine hood & chassis body
        d.rounded_rectangle([16, 38, 66, 62], radius=5, fill="#F39C12", outline=INK, width=3)
        for vx in (52, 57, 62):
            d.line([(vx, 42), (vx, 54)], fill="#B7950B", width=2)
        # Heavy hydraulic push arm
        d.line([(36, 56), (76, 64)], fill="#D68910", width=6)
        d.line([(54, 48), (74, 54)], fill="#7F8C8D", width=4)
        # Curved front steel dozer blade with bottom cutting edge
        d.polygon([(74, 42), (84, 40), (90, 58), (88, 78), (72, 78), (76, 58)], fill="#95A5A6", outline=INK)
        d.polygon([(84, 72), (92, 78), (72, 78)], fill="#566573", outline=INK)
        # Caterpillar treads & bogie drive wheels
        d.rounded_rectangle([12, 60, 66, 80], radius=10, fill="#2C3E50", outline=INK, width=3)
        d.rounded_rectangle([16, 64, 62, 76], radius=6, fill="#566573")
        for wx in (22, 34, 44, 56):
            d.ellipse([wx - 5, 65, wx + 5, 75], fill="#F1C40F", outline=INK, width=1)
    elif pid == "adv_train_car":
        d.rectangle([14, 34, 82, 68], fill="#3498DB", outline=INK, width=3)
        d.ellipse([22, 62, 36, 76], fill=INK)
        d.ellipse([60, 62, 74, 76], fill=INK)
    elif pid == "adv_hot_air":
        d.ellipse([22, 10, 74, 62], fill="#E74C3C", outline=INK, width=3)
        d.rectangle([40, 68, 56, 82], fill="#873600", outline=INK, width=2)
        d.line([(36, 58), (42, 68)], fill=INK, width=2)
        d.line([(60, 58), (54, 68)], fill=INK, width=2)
    elif pid == "adv_bridge":
        d.arc([10, 36, 86, 86], 180, 360, fill="#BA7A45", width=8)
    elif pid == "adv_streetlamp":
        d.line([(48, 24), (48, 88)], fill="#2C3E50", width=5)
        d.ellipse([36, 12, 60, 28], fill="#F7DC6F", outline=INK, width=2)

    # --- Castle (21) ---
    elif pid == "dragon":
        # Scalloped orange dragon wing behind back
        d.polygon(
            [(34, 44), (8, 22), (14, 42), (20, 38), (24, 48), (30, 44), (34, 54)],
            fill="#F39C12",
            outline=INK,
        )
        # Curving dragon tail with orange spade tip
        d.polygon([(26, 66), (6, 62), (12, 76), (30, 78)], fill="#27AE60", outline=INK)
        d.polygon([(8, 60), (2, 68), (11, 74)], fill="#E67E22", outline=INK)

        # Dorsal orange spine spikes along back
        for sx, sy in [(32, 40), (26, 48), (23, 57)]:
            d.polygon([(sx, sy), (sx - 8, sy - 2), (sx - 2, sy + 7)], fill="#F39C12", outline=INK)

        # Sturdy dragon feet & clawed toes
        d.rounded_rectangle([28, 72, 43, 88], radius=5, fill="#229954", outline=INK, width=2)
        d.rounded_rectangle([47, 72, 62, 88], radius=5, fill="#229954", outline=INK, width=2)

        # Plump dragon body, golden ribbed tummy, and little front arm
        d.ellipse([24, 38, 68, 82], fill="#27AE60", outline=INK, width=3)
        d.ellipse([39, 46, 65, 78], fill="#F7DC6F")
        for ry in (54, 62, 70):
            d.line([(43, ry), (62, ry)], fill="#D4AC0D", width=2)
        d.line([(54, 52), (68, 56)], fill="#2ECC71", width=6)

        # Little puff of orange/yellow fire near snout
        d.polygon([(82, 34), (94, 28), (90, 36), (95, 42), (82, 40)], fill="#F39C12", outline="#E74C3C")

        # Dragon horns, snout, nostrils, big eye, and friendly grin
        d.polygon([(46, 18), (40, 6), (52, 15)], fill="#F7DC6F", outline=INK)
        d.polygon([(56, 18), (56, 5), (62, 16)], fill="#F7DC6F", outline=INK)
        d.ellipse([40, 14, 78, 44], fill="#2ECC71", outline=INK, width=3)
        d.ellipse([64, 24, 84, 42], fill="#58D68D", outline=INK, width=2)
        d.ellipse([75, 28, 79, 32], fill="#145A32")
        d.ellipse([54, 21, 61, 28], fill="#FFFFFF", outline=INK, width=1)
        d.ellipse([56, 23, 60, 27], fill=INK)
        d.arc([64, 32, 81, 40], 10, 170, fill=INK, width=2)
    elif pid == "princess":
        # Flowing golden curls behind head & shoulders
        d.ellipse([24, 14, 72, 58], fill="#F7DC6F", outline=INK, width=2)
        d.ellipse([20, 32, 34, 52], fill="#F4D03F", outline=INK, width=2)
        d.ellipse([62, 32, 76, 52], fill="#F4D03F", outline=INK, width=2)

        # Puffed pink sleeves & slender arms
        d.ellipse([21, 42, 35, 54], fill="#F5B7B1", outline=INK, width=2)
        d.ellipse([61, 42, 75, 54], fill="#F5B7B1", outline=INK, width=2)
        d.line([(26, 51), (18, 67)], fill="#FAD7A0", width=5)
        d.line([(70, 51), (78, 67)], fill="#FAD7A0", width=5)

        # Layered rose-pink ballgown with ruffled hem & scalloped peplum overskirt
        d.polygon([(35, 42), (61, 42), (78, 88), (18, 88)], fill="#EC7063", outline=INK)
        d.polygon([(20, 80), (76, 80), (78, 88), (18, 88)], fill="#F5B7B1", outline=INK)
        d.polygon([(35, 42), (61, 42), (66, 62), (48, 57), (30, 62)], fill="#F1948A", outline=INK)
        d.line([(36, 55), (60, 55)], fill="#F1C40F", width=2)

        # Head, parted blonde bangs, big eyes, rosy cheeks, smile, and delicate tiara
        d.ellipse([32, 16, 64, 46], fill="#FAD7A0", outline=INK, width=2)
        d.chord([32, 15, 64, 30], 180, 360, fill="#F7DC6F", outline=INK, width=2)
        d.ellipse([40, 27, 45, 32], fill=INK)
        d.ellipse([51, 27, 56, 32], fill=INK)
        d.ellipse([36, 32, 41, 36], fill="#F5B7B1")
        d.ellipse([55, 32, 60, 36], fill="#F5B7B1")
        d.arc([43, 33, 53, 40], 15, 165, fill=INK, width=2)
        # Delicate gold princess tiara with pink gem
        d.polygon([(36, 18), (41, 9), (48, 15), (55, 9), (60, 18)], fill="#F1C40F", outline=INK)
        d.ellipse([46, 13, 50, 17], fill="#EC7063")
    elif pid == "knight":
        d.rounded_rectangle([30, 44, 66, 82], radius=8, fill="#BDC3C7", outline=INK, width=3)
        d.ellipse([30, 14, 66, 48], fill="#AEB6BF", outline=INK, width=3)
        d.rectangle([36, 28, 60, 34], fill=INK)
    elif pid == "king":
        # Royal crimson cloak with white ermine trim behind body
        d.polygon([(28, 42), (14, 88), (82, 88), (68, 42)], fill="#C0392B", outline=INK)
        d.polygon([(26, 42), (34, 42), (24, 88), (14, 88)], fill="#FFFDF7", outline=INK)
        d.polygon([(62, 42), (70, 42), (82, 88), (72, 88)], fill="#FFFDF7", outline=INK)

        # Arms & golden royal scepter
        d.line([(32, 48), (18, 64)], fill="#8E44AD", width=7)
        d.line([(64, 48), (78, 60)], fill="#8E44AD", width=7)
        d.line([(78, 64), (78, 26)], fill="#F1C40F", width=4)
        d.ellipse([72, 18, 84, 30], fill="#F1C40F", outline=INK, width=2)
        d.ellipse([76, 22, 80, 26], fill="#E74C3C")

        # Purple royal robe, gold sash & belt
        d.polygon([(32, 42), (64, 42), (72, 88), (24, 88)], fill="#8E44AD", outline=INK)
        d.line([(34, 44), (66, 78)], fill="#F1C40F", width=5)
        d.rectangle([30, 60, 66, 66], fill="#F1C40F", outline=INK, width=2)

        # Head, silver hair, fluffy white beard, eyes, and jeweled gold crown
        d.ellipse([29, 16, 67, 50], fill="#D7DBDD", outline=INK, width=2)
        d.ellipse([32, 18, 64, 48], fill="#FAD7A0", outline=INK, width=2)
        d.chord([32, 32, 64, 56], 0, 180, fill="#FFFFFF", outline=INK, width=2)
        d.ellipse([40, 27, 45, 32], fill=INK)
        d.ellipse([51, 27, 56, 32], fill=INK)
        d.arc([43, 33, 53, 40], 15, 165, fill=INK, width=2)
        # Jeweled 3-point gold crown
        d.polygon([(33, 20), (33, 8), (41, 15), (48, 6), (55, 15), (63, 8), (63, 20)], fill="#F1C40F", outline=INK)
        for jx, jcol in [(39, "#E74C3C"), (48, "#3498DB"), (57, "#2ECC71")]:
            d.ellipse([jx - 2, 15, jx + 2, 19], fill=jcol)
    elif pid == "queen":
        # Flowing royal magenta-purple gown with golden hem, puffed sleeves, necklace, and tall crown
        d.ellipse([26, 14, 70, 56], fill="#5D4037", outline=INK, width=2)
        # Puffed royal sleeves & arms
        d.ellipse([21, 42, 35, 55], fill="#AF7AC5", outline=INK, width=2)
        d.ellipse([61, 42, 75, 55], fill="#AF7AC5", outline=INK, width=2)
        d.line([(26, 52), (18, 68)], fill="#FAD7A0", width=5)
        d.line([(70, 52), (78, 68)], fill="#FAD7A0", width=5)

        # Sweeping royal gown with gold overskirt panel & bodice
        d.polygon([(34, 42), (62, 42), (78, 88), (18, 88)], fill="#8E44AD", outline=INK)
        d.polygon([(42, 56), (54, 56), (62, 88), (34, 88)], fill="#F9E79F", outline="#D4AC0D")
        d.polygon([(35, 42), (61, 42), (56, 58), (40, 58)], fill="#C0392B", outline=INK)
        # Pearl & ruby necklace
        d.arc([39, 40, 57, 48], 10, 170, fill="#F1C40F", width=2)
        d.ellipse([46, 45, 50, 49], fill="#E74C3C")

        # Head, parted bangs, big eyes, rosy cheeks, smile, and tall jeweled Queen's crown
        d.ellipse([32, 16, 64, 46], fill="#FAD7A0", outline=INK, width=2)
        d.chord([32, 15, 64, 30], 180, 360, fill="#5D4037", outline=INK, width=2)
        d.ellipse([40, 27, 45, 32], fill=INK)
        d.ellipse([51, 27, 56, 32], fill=INK)
        d.ellipse([36, 32, 41, 36], fill="#F5B7B1")
        d.ellipse([55, 32, 60, 36], fill="#F5B7B1")
        d.arc([43, 33, 53, 40], 15, 165, fill=INK, width=2)
        # Tall ornate Queen's crown
        d.polygon([(33, 18), (31, 6), (40, 14), (48, 4), (56, 14), (65, 6), (63, 18)], fill="#F1C40F", outline=INK)
        d.ellipse([46, 12, 50, 16], fill="#E74C3C")
    elif pid == "crown":
        d.polygon([(16, 72), (16, 30), (34, 52), (48, 24), (62, 52), (80, 30), (80, 72)], fill="#F1C40F", outline=INK, width=3)
    elif pid == "sword":
        d.polygon([(44, 10), (52, 10), (54, 64), (42, 64)], fill="#D7DBDD", outline=INK, width=2)
        d.rectangle([30, 62, 66, 70], fill="#F1C40F", outline=INK, width=2)
        d.rectangle([44, 70, 52, 88], fill="#7E5109", outline=INK, width=2)
    elif pid == "tower":
        d.rectangle([30, 36, 66, 88], fill="#BDC3C7", outline=INK, width=3)
        d.polygon([(24, 36), (48, 10), (72, 36)], fill="#C0392B", outline=INK)
    elif pid == "gem":
        d.polygon([(30, 24), (66, 24), (82, 44), (48, 82), (14, 44)], fill="#5DADE2", outline=INK, width=3)
    elif pid == "adv_wizard":
        # Flowing purple wizard robe, wide sleeves & golden sash
        d.line([(32, 48), (16, 62)], fill="#5B2C6F", width=9)
        d.line([(64, 48), (80, 58)], fill="#5B2C6F", width=9)
        d.ellipse([12, 58, 20, 66], fill="#FAD7A0", outline=INK, width=1)
        d.ellipse([76, 54, 84, 62], fill="#FAD7A0", outline=INK, width=1)

        d.polygon([(32, 44), (64, 44), (74, 88), (22, 88)], fill="#5B2C6F", outline=INK)
        d.rectangle([31, 60, 65, 66], fill="#F1C40F", outline=INK, width=2)
        # Gold stars on wizard robe
        for sx, sy in [(38, 76), (56, 72)]:
            d.polygon([(sx, sy - 4), (sx + 1, sy - 1), (sx + 4, sy), (sx + 1, sy + 1),
                       (sx, sy + 4), (sx - 1, sy + 1), (sx - 4, sy), (sx - 1, sy - 1)], fill="#F1C40F")

        # Magic wooden staff with glowing cyan orb in right hand
        d.line([(80, 88), (80, 26)], fill="#7E5109", width=4)
        d.ellipse([73, 16, 87, 30], fill="#5DADE2", outline=INK, width=2)
        d.ellipse([76, 19, 80, 23], fill="#FFFFFF")

        # Head, eyes, flowing white beard & wide-brimmed starry wizard hat
        d.ellipse([32, 22, 64, 52], fill="#FAD7A0", outline=INK, width=2)
        d.ellipse([40, 32, 45, 37], fill=INK)
        d.ellipse([51, 32, 56, 37], fill=INK)
        d.polygon([(31, 39), (65, 39), (48, 72)], fill="#ECF0F1", outline=INK)

        d.ellipse([18, 22, 78, 32], fill="#4A235A", outline=INK, width=2)
        d.polygon([(27, 26), (69, 26), (48, 4), (62, 10)], fill="#5B2C6F", outline=INK)
        d.polygon([(48, 12), (50, 16), (54, 16), (51, 19), (52, 23), (48, 20), (44, 23), (45, 19), (42, 16), (46, 16)], fill="#F1C40F")
    elif pid == "adv_unicorn":
        # Full-body white unicorn with rainbow mane/tail, 4 legs, and golden horn
        d.polygon([(22, 48), (6, 66), (12, 76), (24, 62)], fill="#AF7AC5", outline=INK)
        d.polygon([(22, 54), (10, 74), (20, 78), (25, 64)], fill="#5DADE2")
        d.rounded_rectangle([20, 44, 68, 70], radius=12, fill="#FFFFFF", outline=INK, width=3)
        for lx in (24, 34, 52, 62):
            d.rectangle([lx, 68, lx + 6, 88], fill="#FFFFFF", outline=INK, width=2)
            d.rectangle([lx, 83, lx + 6, 88], fill="#F1C40F")
        # Neck, head, rainbow mane, and golden horn
        d.polygon([(54, 48), (62, 20), (86, 34), (70, 56)], fill="#FFFFFF", outline=INK)
        d.polygon([(52, 24), (62, 18), (58, 44)], fill="#EC7063", outline=INK)
        d.polygon([(70, 22), (82, 6), (76, 26)], fill="#F1C40F", outline=INK)
        d.ellipse([70, 26, 75, 31], fill=INK)
        d.ellipse([81, 33, 85, 37], fill="#F1948A")
    elif pid == "adv_shield":
        d.polygon([(22, 16), (74, 16), (74, 52), (48, 86), (22, 52)], fill="#BDC3C7", outline=INK, width=3)
        d.line([(48, 18), (48, 82)], fill="#C0392B", width=6)
        d.line([(24, 44), (72, 44)], fill="#C0392B", width=6)
    elif pid == "adv_wand":
        d.line([(22, 78), (70, 26)], fill=INK, width=6)
        d.ellipse([62, 14, 82, 34], fill="#F1C40F", outline=INK, width=2)
    elif pid == "adv_potion":
        d.ellipse([26, 38, 70, 84], fill="#2ECC71", outline=INK, width=3)
        d.rectangle([41, 20, 55, 40], fill="#D5F5E3", outline=INK, width=3)
    elif pid == "adv_banner":
        d.line([(24, 12), (24, 88)], fill="#566573", width=5)
        d.polygon([(26, 16), (78, 32), (26, 50)], fill="#8E44AD", outline=INK, width=3)
    elif pid == "adv_throne":
        d.rectangle([28, 16, 68, 62], fill="#C0392B", outline=INK, width=3)
        d.rectangle([24, 56, 72, 84], fill="#F1C40F", outline=INK, width=3)
    elif pid == "adv_goblet":
        d.chord([30, 18, 66, 54], 0, 180, fill="#F1C40F", outline=INK, width=3)
        d.rectangle([45, 52, 51, 76], fill="#F1C40F", outline=INK, width=2)
        d.rectangle([34, 76, 62, 84], fill="#F1C40F", outline=INK, width=2)
    elif pid == "adv_scroll":
        d.rectangle([24, 24, 72, 72], fill="#FCF3CF", outline=INK, width=3)
        d.rounded_rectangle([18, 20, 78, 28], radius=4, fill="#F5CBA7", outline=INK, width=2)
        d.rounded_rectangle([18, 68, 78, 76], radius=4, fill="#F5CBA7", outline=INK, width=2)
    elif pid == "adv_key":
        d.ellipse([20, 34, 44, 58], outline="#F1C40F", width=6)
        d.line([(44, 46), (80, 46)], fill="#F1C40F", width=6)
        d.line([(68, 46), (68, 58)], fill="#F1C40F", width=5)
        d.line([(78, 46), (78, 58)], fill="#F1C40F", width=5)
    elif pid == "adv_lantern":
        d.rectangle([34, 30, 62, 74], fill="#F7DC6F", outline=INK, width=3)
        d.polygon([(30, 30), (66, 30), (48, 16)], fill="#2C3E50", outline=INK)
    elif pid == "adv_catapult":
        d.rectangle([20, 64, 76, 76], fill="#7E5109", outline=INK, width=2)
        d.line([(62, 64), (24, 28)], fill="#873600", width=6)
        d.ellipse([16, 20, 32, 36], fill="#95A5A6", outline=INK, width=2)
    elif pid == "adv_spellbook":
        d.rectangle([22, 20, 74, 80], fill="#5B2C6F", outline=INK, width=3)
        d.polygon([(48, 34), (52, 46), (64, 46), (54, 54), (58, 66), (48, 58), (38, 66), (42, 54), (32, 46), (44, 46)], fill="#F1C40F")

    # --- Home (Indoor, 21 — no pets here, pets moved to Animals) ---
    elif pid == "home_couch":
        d.rounded_rectangle([12, 34, 84, 72], radius=10, fill="#C0392B", outline=INK, width=3)
        d.rounded_rectangle([8, 48, 22, 76], radius=6, fill="#E74C3C", outline=INK, width=2)
        d.rounded_rectangle([74, 48, 88, 76], radius=6, fill="#E74C3C", outline=INK, width=2)
    elif pid == "home_bed":
        d.rectangle([10, 34, 18, 82], fill="#7E5109", outline=INK, width=2)
        d.rectangle([78, 48, 86, 82], fill="#7E5109", outline=INK, width=2)
        d.rectangle([16, 54, 80, 74], fill="#3498DB", outline=INK, width=3)
        d.rounded_rectangle([18, 44, 38, 56], radius=5, fill="#FFFFFF", outline=INK, width=2)
    elif pid == "home_table":
        d.rectangle([12, 38, 84, 48], fill="#BA7A45", outline=INK, width=3)
        d.rectangle([20, 48, 28, 84], fill="#875A30", outline=INK, width=2)
        d.rectangle([68, 48, 76, 84], fill="#875A30", outline=INK, width=2)
    elif pid == "home_chair":
        d.rectangle([28, 18, 36, 84], fill="#BA7A45", outline=INK, width=2)
        d.rectangle([28, 50, 68, 58], fill="#BA7A45", outline=INK, width=2)
        d.rectangle([60, 58, 68, 84], fill="#875A30", outline=INK, width=2)
    elif pid == "home_lamp":
        d.polygon([(30, 16), (66, 16), (76, 44), (20, 44)], fill="#F7DC6F", outline=INK, width=3)
        d.rectangle([45, 44, 51, 76], fill="#566573", outline=INK, width=2)
        d.ellipse([32, 74, 64, 86], fill="#2C3E50", outline=INK, width=2)
    elif pid == "home_tv":
        d.rounded_rectangle([14, 22, 82, 68], radius=8, fill="#2C3E50", outline=INK, width=3)
        d.rectangle([20, 28, 76, 62], fill="#85C1E9", outline=INK, width=2)
    elif pid == "home_toybox":
        d.rectangle([18, 42, 78, 82], fill="#F39C12", outline=INK, width=3)
        d.polygon([(16, 42), (76, 26), (80, 34), (20, 48)], fill="#E67E22", outline=INK)
    elif pid == "home_bookshelf":
        d.rectangle([22, 14, 74, 86], fill="#875A30", outline=INK, width=3)
        for sy, cols in [(22, ["#E74C3C", "#3498DB", "#2ECC71"]), (52, ["#9B59B6", "#F1C40F", "#E67E22"])]:
            d.line([(24, sy + 22), (72, sy + 22)], fill=INK, width=3)
            for i, c in enumerate(cols):
                d.rectangle([28 + i * 14, sy, 39 + i * 14, sy + 21], fill=c, outline=INK, width=1)
    elif pid == "home_clock":
        d.ellipse([20, 20, 76, 76], fill="#FFFFFF", outline="#7E5109", width=5)
        d.line([(48, 48), (48, 30)], fill=INK, width=3)
        d.line([(48, 48), (62, 48)], fill="#C0392B", width=3)
    elif pid == "home_plant":
        d.polygon([(32, 54), (64, 54), (58, 86), (38, 86)], fill="#D35400", outline=INK, width=3)
        d.ellipse([26, 26, 52, 56], fill="#27AE60", outline=INK, width=2)
        d.ellipse([44, 24, 70, 56], fill="#2ECC71", outline=INK, width=2)
    elif pid == "home_fridge":
        d.rounded_rectangle([26, 12, 70, 86], radius=6, fill="#ECF0F1", outline=INK, width=3)
        d.line([(26, 42), (70, 42)], fill=INK, width=3)
        d.line([(62, 22), (62, 34)], fill="#566573", width=3)
        d.line([(62, 50), (62, 68)], fill="#566573", width=3)
    elif pid == "home_stove":
        d.rectangle([20, 32, 76, 84], fill="#BDC3C7", outline=INK, width=3)
        d.rectangle([28, 48, 68, 76], fill="#2C3E50", outline=INK, width=2)
    elif pid == "home_bathtub":
        d.chord([14, 34, 82, 82], 0, 180, fill="#FFFFFF", outline=INK, width=3)
        d.rectangle([14, 48, 82, 58], fill="#85C1E9", outline=INK, width=2)
    elif pid == "home_pillow":
        d.rounded_rectangle([20, 32, 76, 68], radius=14, fill="#AF7AC5", outline=INK, width=3)
    elif pid == "home_rug":
        d.ellipse([14, 42, 82, 76], fill="#E74C3C", outline="#F1C40F", width=4)
    elif pid == "home_door":
        d.rectangle([28, 14, 68, 86], fill="#875A30", outline=INK, width=3)
        d.ellipse([58, 48, 64, 54], fill="#F1C40F")
    elif pid == "home_window":
        d.rectangle([20, 20, 76, 76], fill="#85C1E9", outline="#7E5109", width=4)
        d.line([(48, 20), (48, 76)], fill="#7E5109", width=3)
        d.line([(20, 48), (76, 48)], fill="#7E5109", width=3)
    elif pid == "home_crib":
        d.rectangle([16, 36, 80, 78], fill="#F5CBA7", outline=INK, width=3)
        for bx in range(24, 76, 10):
            d.line([(bx, 36), (bx, 68)], fill=INK, width=2)
    elif pid == "home_mirror":
        d.ellipse([26, 14, 70, 82], fill="#D6EAF8", outline="#F1C40F", width=5)
    elif pid == "home_fan":
        d.ellipse([24, 16, 72, 64], outline="#566573", width=4)
        d.rectangle([45, 64, 51, 82], fill="#566573")
        d.ellipse([32, 80, 64, 88], fill="#2C3E50")
    elif pid == "home_phone":
        d.rounded_rectangle([32, 18, 64, 80], radius=8, fill="#2C3E50", outline=INK, width=3)
        d.rectangle([36, 26, 60, 68], fill="#5DADE2")

    # --- People (21) ---
    elif pid == "ppl_fairy":
        # Sparkly translucent wings drawn behind the body
        d.ellipse([12, 26, 46, 56], fill="#D6EAF8", outline="#5DADE2", width=2)
        d.ellipse([50, 26, 84, 56], fill="#D6EAF8", outline="#5DADE2", width=2)
        d.ellipse([16, 48, 44, 72], fill="#E8DAEF", outline="#AF7AC5", width=2)
        d.ellipse([52, 48, 80, 72], fill="#E8DAEF", outline="#AF7AC5", width=2)
        _draw_person(d, shirt="#F1948A", hair="#F7DC6F", dress=True)
        # Golden tiara & star-tipped wand
        d.polygon([(40, 14), (44, 7), (48, 13), (52, 7), (56, 14)], fill="#F1C40F", outline=INK)
        d.line([(72, 66), (86, 32)], fill="#F1C40F", width=3)
        d.polygon(
            [(86, 22), (89, 29), (95, 30), (90, 35), (91, 41), (86, 38), (81, 41), (82, 35), (77, 30), (83, 29)],
            fill="#F1C40F",
            outline=INK,
        )
    elif pid == "ppl_baby":
        # Sitting baby with oversized head, curl of hair, pacifier, bib, and chubby legs
        # Chubby sitting legs & baby booties
        d.ellipse([20, 66, 44, 86], fill="#FAD7A0", outline=INK, width=2)
        d.ellipse([52, 66, 76, 86], fill="#FAD7A0", outline=INK, width=2)
        d.ellipse([16, 72, 32, 86], fill="#5DADE2", outline=INK, width=2)
        d.ellipse([64, 72, 80, 86], fill="#5DADE2", outline=INK, width=2)
        # Pastel yellow romper & chubby waving arms
        d.line([(32, 52), (18, 44)], fill="#FAD7A0", width=7)
        d.line([(64, 52), (78, 44)], fill="#FAD7A0", width=7)
        d.rounded_rectangle([30, 46, 66, 78], radius=14, fill="#F7DC6F", outline=INK, width=3)
        # White baby bib
        d.chord([36, 44, 60, 66], 0, 180, fill="#FFFFFF", outline="#85C1E9", width=2)
        # Oversized baby head & curly top tuft
        d.ellipse([28, 12, 68, 52], fill="#FAD7A0", outline=INK, width=3)
        d.arc([42, 4, 56, 18], 160, 380, fill="#873600", width=3)
        # Big eyes, rosy cheeks, and pacifier
        d.ellipse([37, 26, 43, 32], fill=INK)
        d.ellipse([53, 26, 59, 32], fill=INK)
        d.ellipse([32, 33, 39, 39], fill="#F5B7B1")
        d.ellipse([57, 33, 64, 39], fill="#F5B7B1")
        d.ellipse([43, 35, 53, 44], fill="#5DADE2", outline=INK, width=2)
        d.ellipse([46, 38, 50, 42], fill="#AED6F1")
    elif pid.startswith("ppl_"):
        people_styles = {
            "ppl_kid_boy": {"shirt": "#3498DB", "pants": "#2C3E50", "hair": "#5D4037", "scale_y": 0.86},
            "ppl_kid_girl": {"shirt": "#9B59B6", "hair": "#7E5109", "scale_y": 0.86, "dress": True},
            "ppl_mom": {"shirt": "#E74C3C", "hair": "#5D4037", "dress": True},
            "ppl_dad": {"shirt": "#27AE60", "pants": "#2C3E50", "hair": "#2C3E50"},
            "ppl_baby": {"shirt": "#F7DC6F", "pants": "#85C1E9", "hair": "#BA7A45", "scale_y": 0.72},
            "ppl_grandma": {"shirt": "#AF7AC5", "hair": "#D7DBDD", "dress": True, "glasses": True},
            "ppl_grandpa": {"shirt": "#5D6D7E", "pants": "#2C3E50", "hair": "#D7DBDD", "beard": True, "glasses": True},
            "ppl_firefighter": {"shirt": "#E67E22", "pants": "#E67E22", "hat": "fire"},
            "ppl_doctor": {"shirt": "#FFFFFF", "pants": "#3498DB", "glasses": True},
            "ppl_police": {"shirt": "#2874A6", "pants": "#1B4F72", "hat": "police"},
            "ppl_chef": {"shirt": "#FFFFFF", "pants": "#2C3E50", "hat": "chef", "apron": True},
            "ppl_pirate": {"shirt": "#C0392B", "pants": "#1C2833", "hat": "pirate", "beard": True},
            "ppl_superhero": {"shirt": "#E74C3C", "pants": "#2980B9"},
            "ppl_cowboy": {"shirt": "#BA7A45", "pants": "#2874A6", "hat": "fire"},
            "ppl_diver": {"shirt": "#F1C40F", "pants": "#1C2833"},
            "ppl_scientist": {"shirt": "#ECF0F1", "pants": "#566573", "glasses": True},
            "ppl_farmer": {"shirt": "#2980B9", "pants": "#1F618D", "hat": "cap"},
            "ppl_singer": {"shirt": "#8E44AD", "hair": "#F1C40F", "dress": True},
            "ppl_athlete": {"shirt": "#2ECC71", "pants": "#1C2833", "hat": "cap"},
            "ppl_clown": {"shirt": "#F39C12", "pants": "#9B59B6", "hair": "#E74C3C"},
        }
        style = people_styles.get(pid, {"shirt": "#3498DB"})
        if pid == "ppl_superhero":
            # Cape behind body
            d.polygon([(32, 44), (16, 82), (80, 82), (64, 44)], fill="#F1C40F", outline=INK)
        _draw_person(d, **style)
        if pid == "ppl_doctor":
            d.line([(48, 52), (48, 62)], fill="#E74C3C", width=4)
            d.line([(43, 57), (53, 57)], fill="#E74C3C", width=4)
        elif pid == "ppl_clown":
            d.ellipse([44, 28, 52, 36], fill="#E74C3C")
        elif pid == "ppl_diver":
            d.rounded_rectangle([36, 23, 60, 33], radius=4, fill="#85C1E9", outline=INK, width=2)

    # --- Animals (21 — clearly recognizable silhouettes & details) ---
    elif pid == "ani_dog":
        # Full side-profile puppy with floppy ear, muzzle, collar, tail, 4 legs
        d.rounded_rectangle([24, 44, 66, 70], radius=12, fill="#BA6B2C", outline=INK, width=3)
        d.polygon([(24, 50), (10, 36), (16, 56)], fill="#874C1D", outline=INK)
        d.ellipse([52, 22, 82, 50], fill="#BA6B2C", outline=INK, width=3)
        d.ellipse([70, 34, 88, 48], fill="#E59866", outline=INK, width=2)
        d.ellipse([82, 35, 88, 41], fill=INK)
        d.ellipse([54, 28, 66, 48], fill="#6E2C00", outline=INK, width=2)
        d.ellipse([66, 29, 72, 35], fill=INK)
        d.line([(54, 48), (66, 52)], fill="#E74C3C", width=4)
        for lx in (30, 40, 52, 60):
            d.rectangle([lx, 68, lx + 6, 86], fill="#874C1D", outline=INK, width=2)
    elif pid == "ani_cat":
        # Sitting tabby cat with pointed ears, whiskers, curled tail
        d.ellipse([30, 44, 66, 84], fill="#F39C12", outline=INK, width=3)
        d.arc([56, 46, 86, 84], 270, 110, fill="#E67E22", width=7)
        d.ellipse([30, 18, 66, 52], fill="#F39C12", outline=INK, width=3)
        d.polygon([(31, 28), (35, 8), (45, 22)], fill="#F39C12", outline=INK)
        d.polygon([(65, 28), (61, 8), (51, 22)], fill="#F39C12", outline=INK)
        d.ellipse([39, 30, 45, 36], fill="#2ECC71")
        d.ellipse([51, 30, 57, 36], fill="#2ECC71")
        d.polygon([(45, 38), (51, 38), (48, 42)], fill="#F1948A")
        d.line([(18, 38), (36, 40)], fill=INK, width=2)
        d.line([(18, 44), (36, 43)], fill=INK, width=2)
        d.line([(60, 40), (78, 38)], fill=INK, width=2)
        d.line([(60, 43), (78, 44)], fill=INK, width=2)
    elif pid == "ani_trex":
        # Standing T-Rex with big jaw, teeth, tiny arm, thick tail
        d.polygon([(8, 62), (32, 48), (32, 68)], fill="#27AE60", outline=INK)
        d.rounded_rectangle([28, 38, 60, 72], radius=12, fill="#27AE60", outline=INK, width=3)
        d.rounded_rectangle([46, 14, 86, 42], radius=8, fill="#2ECC71", outline=INK, width=3)
        d.polygon([(62, 30), (86, 28), (86, 36), (62, 36)], fill="#FFFFFF", outline=INK)
        d.ellipse([54, 19, 61, 26], fill="#F1C40F", outline=INK, width=1)
        d.line([(58, 48), (70, 50)], fill="#1E8449", width=4)
        d.rectangle([34, 70, 43, 88], fill="#1E8449", outline=INK, width=2)
        d.rectangle([49, 70, 58, 88], fill="#1E8449", outline=INK, width=2)
    elif pid == "ani_bronto":
        d.ellipse([20, 46, 68, 78], fill="#5DADE2", outline=INK, width=3)
        d.polygon([(6, 64), (24, 56), (24, 70)], fill="#5DADE2", outline=INK)
        d.line([(60, 54), (74, 18)], fill="#5DADE2", width=11)
        d.ellipse([64, 10, 86, 26], fill="#5DADE2", outline=INK, width=3)
        d.ellipse([74, 14, 79, 19], fill=INK)
        d.rectangle([28, 74, 36, 88], fill="#2E86C1", outline=INK, width=2)
        d.rectangle([50, 74, 58, 88], fill="#2E86C1", outline=INK, width=2)
    elif pid == "ani_steg":
        d.chord([18, 40, 74, 82], 180, 360, fill="#F39C12", outline=INK, width=3)
        for px in (26, 40, 54):
            d.polygon([(px, 42), (px + 7, 24), (px + 14, 42)], fill="#E74C3C", outline=INK)
        d.ellipse([68, 50, 88, 66], fill="#F39C12", outline=INK, width=2)
        d.rectangle([28, 62, 36, 82], fill="#D68910", outline=INK, width=2)
        d.rectangle([54, 62, 62, 82], fill="#D68910", outline=INK, width=2)
    elif pid == "ani_cow":
        # Cow with horns, black spots, pink snout, udder, 4 legs
        d.rounded_rectangle([20, 40, 68, 72], radius=10, fill="#FFFFFF", outline=INK, width=3)
        d.ellipse([30, 44, 45, 58], fill=INK)
        d.ellipse([48, 52, 62, 66], fill=INK)
        d.chord([36, 68, 54, 78], 0, 180, fill="#F5B7B1", outline=INK, width=2)
        d.ellipse([58, 22, 86, 52], fill="#FFFFFF", outline=INK, width=3)
        d.polygon([(62, 24), (58, 12), (68, 20)], fill="#F7DC6F", outline=INK)
        d.polygon([(82, 24), (86, 12), (76, 20)], fill="#F7DC6F", outline=INK)
        d.ellipse([64, 38, 84, 50], fill="#F5B7B1", outline=INK, width=2)
        d.ellipse([66, 28, 71, 33], fill=INK)
        d.ellipse([76, 28, 81, 33], fill=INK)
        for lx in (24, 34, 50, 60):
            d.rectangle([lx, 70, lx + 6, 88], fill="#FFFFFF", outline=INK, width=2)
    elif pid == "ani_pig":
        # Pink pig with curly tail, pointed ears, round snout with nostrils
        d.arc([10, 44, 24, 60], 0, 270, fill="#EC7063", width=3)
        d.ellipse([20, 38, 72, 74], fill="#F5B7B1", outline=INK, width=3)
        d.ellipse([56, 26, 86, 56], fill="#F5B7B1", outline=INK, width=3)
        d.polygon([(58, 30), (60, 16), (68, 26)], fill="#EC7063", outline=INK)
        d.polygon([(78, 30), (82, 16), (72, 26)], fill="#EC7063", outline=INK)
        d.ellipse([72, 38, 86, 50], fill="#EC7063", outline=INK, width=2)
        d.ellipse([75, 42, 78, 46], fill=INK)
        d.ellipse([80, 42, 83, 46], fill=INK)
        d.ellipse([65, 32, 70, 37], fill=INK)
        for lx in (28, 38, 52, 62):
            d.rectangle([lx, 70, lx + 6, 86], fill="#EC7063", outline=INK, width=2)
    elif pid == "ani_horse":
        # Horse with flowing mane, long face, tail, 4 legs
        d.polygon([(20, 46), (8, 72), (22, 68)], fill="#2C3E50", outline=INK)
        d.rounded_rectangle([20, 42, 68, 70], radius=10, fill="#A04000", outline=INK, width=3)
        d.polygon([(56, 48), (66, 16), (88, 34), (70, 56)], fill="#A04000", outline=INK)
        d.polygon([(54, 22), (64, 14), (60, 42)], fill="#2C3E50")
        d.ellipse([70, 24, 75, 29], fill=INK)
        for lx in (24, 34, 52, 62):
            d.rectangle([lx, 68, lx + 6, 88], fill="#6E2C00", outline=INK, width=2)
    elif pid == "ani_lion":
        # Full-body lion with curved tail, 4 legs, tawny body, and fluffy mane
        d.arc([8, 36, 30, 68], 90, 270, fill="#D68910", width=4)
        d.ellipse([6, 32, 16, 42], fill="#BA4A00", outline=INK, width=1)
        d.rounded_rectangle([22, 44, 68, 72], radius=12, fill="#F5B041", outline=INK, width=3)
        for lx in (26, 36, 52, 62):
            d.rectangle([lx, 68, lx + 6, 88], fill="#D68910", outline=INK, width=2)
        d.ellipse([46, 12, 88, 54], fill="#BA4A00", outline=INK, width=3)
        d.ellipse([53, 19, 81, 47], fill="#F5B041", outline=INK, width=2)
        d.ellipse([60, 27, 65, 32], fill=INK)
        d.ellipse([70, 27, 75, 32], fill=INK)
        d.polygon([(64, 34), (71, 34), (67, 39)], fill=INK)
    elif pid == "ani_penguin":
        d.ellipse([26, 18, 70, 84], fill=INK, outline=INK, width=3)
        d.ellipse([34, 34, 62, 80], fill="#FFFFFF")
        d.polygon([(43, 32), (53, 32), (48, 40)], fill="#F39C12")
        d.ellipse([38, 24, 43, 29], fill="#FFFFFF")
        d.ellipse([53, 24, 58, 29], fill="#FFFFFF")
    elif pid == "ani_elephant":
        d.rounded_rectangle([20, 32, 72, 74], radius=16, fill="#85929E", outline=INK, width=3)
        d.ellipse([48, 26, 72, 56], fill="#AEB6BF", outline=INK, width=2)
        d.arc([64, 38, 88, 72], 270, 90, fill="#85929E", width=9)
        d.ellipse([68, 34, 74, 40], fill=INK)
        d.rectangle([28, 70, 38, 88], fill="#566573", outline=INK, width=2)
        d.rectangle([54, 70, 64, 88], fill="#566573", outline=INK, width=2)
    elif pid == "ani_giraffe":
        d.ellipse([20, 52, 64, 78], fill="#F5B041", outline=INK, width=3)
        d.line([(56, 58), (68, 16)], fill="#F5B041", width=10)
        d.ellipse([58, 10, 80, 24], fill="#F5B041", outline=INK, width=2)
        for sx, sy in [(32, 60), (46, 62), (60, 42), (64, 28)]:
            d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill="#A04000")
        d.rectangle([26, 74, 33, 90], fill="#D68910", outline=INK, width=2)
        d.rectangle([50, 74, 57, 90], fill="#D68910", outline=INK, width=2)
    elif pid == "ani_monkey":
        # Full-body monkey with curled tail, arms, legs, belly, and big ears
        d.arc([62, 34, 90, 78], 260, 110, fill="#873600", width=5)
        d.rectangle([32, 68, 42, 88], fill="#873600", outline=INK, width=2)
        d.rectangle([54, 68, 64, 88], fill="#873600", outline=INK, width=2)
        d.line([(28, 48), (14, 64)], fill="#873600", width=7)
        d.line([(68, 48), (82, 64)], fill="#873600", width=7)
        d.ellipse([28, 42, 68, 76], fill="#873600", outline=INK, width=3)
        d.ellipse([36, 48, 60, 70], fill="#FAD7A0")
        d.ellipse([20, 18, 34, 32], fill="#BA4A00", outline=INK, width=2)
        d.ellipse([62, 18, 76, 32], fill="#BA4A00", outline=INK, width=2)
        d.ellipse([28, 12, 68, 46], fill="#873600", outline=INK, width=3)
        d.ellipse([34, 20, 62, 43], fill="#FAD7A0")
        d.ellipse([40, 24, 45, 29], fill=INK)
        d.ellipse([51, 24, 56, 29], fill=INK)
        d.arc([41, 31, 55, 39], 10, 170, fill=INK, width=2)
    elif pid == "ani_frog":
        # Sitting frog with folded hind legs, front legs, yellow belly, and big eyes
        d.ellipse([16, 62, 36, 84], fill="#27AE60", outline=INK, width=2)
        d.ellipse([60, 62, 80, 84], fill="#27AE60", outline=INK, width=2)
        d.ellipse([26, 44, 70, 82], fill="#2ECC71", outline=INK, width=3)
        d.ellipse([36, 52, 60, 76], fill="#F9E79F")
        d.line([(36, 64), (32, 86)], fill="#27AE60", width=6)
        d.line([(60, 64), (64, 86)], fill="#27AE60", width=6)
        d.ellipse([24, 24, 72, 54], fill="#2ECC71", outline=INK, width=3)
        d.ellipse([28, 12, 45, 29], fill="#2ECC71", outline=INK, width=3)
        d.ellipse([51, 12, 68, 29], fill="#2ECC71", outline=INK, width=3)
        d.ellipse([34, 17, 40, 23], fill=INK)
        d.ellipse([56, 17, 62, 23], fill=INK)
        d.arc([34, 34, 62, 47], 10, 170, fill=INK, width=3)
    elif pid == "ani_sheep":
        puffs = [(32, 44), (48, 38), (64, 44), (36, 60), (58, 60)]
        for cx, cy in puffs:
            d.ellipse([cx - 16, cy - 14, cx + 16, cy + 14], fill="#FFFFFF", outline=INK, width=3)
        for cx, cy in puffs:
            d.ellipse([cx - 13, cy - 11, cx + 13, cy + 11], fill="#FFFFFF")
        d.ellipse([62, 36, 84, 58], fill="#2C3E50", outline=INK, width=2)
        d.rectangle([34, 68, 40, 86], fill=INK)
        d.rectangle([54, 68, 60, 86], fill=INK)
    elif pid == "ani_chicken":
        d.ellipse([24, 36, 70, 74], fill="#FFFFFF", outline=INK, width=3)
        d.polygon([(66, 44), (82, 50), (66, 56)], fill="#F39C12", outline=INK)
        d.ellipse([54, 24, 66, 36], fill="#E74C3C")
        d.line([(42, 74), (42, 86)], fill="#F39C12", width=3)
        d.line([(54, 74), (54, 86)], fill="#F39C12", width=3)
    elif pid == "ani_duck":
        d.ellipse([20, 44, 68, 76], fill="#F7DC6F", outline=INK, width=3)
        d.ellipse([50, 22, 76, 48], fill="#F7DC6F", outline=INK, width=3)
        d.polygon([(72, 34), (90, 38), (72, 44)], fill="#E67E22", outline=INK)
        d.ellipse([62, 29, 68, 35], fill=INK)
    elif pid == "ani_panda":
        d.ellipse([22, 16, 38, 32], fill=INK)
        d.ellipse([58, 16, 74, 32], fill=INK)
        d.ellipse([24, 22, 72, 68], fill="#FFFFFF", outline=INK, width=3)
        d.ellipse([33, 34, 45, 48], fill=INK)
        d.ellipse([51, 34, 63, 48], fill=INK)
        d.ellipse([37, 38, 41, 42], fill="#FFFFFF")
        d.ellipse([55, 38, 59, 42], fill="#FFFFFF")
        d.ellipse([44, 50, 52, 56], fill=INK)
    elif pid == "ani_zebra":
        d.rounded_rectangle([22, 40, 70, 70], radius=10, fill="#FFFFFF", outline=INK, width=3)
        for sx in (30, 42, 54):
            d.line([(sx, 40), (sx, 70)], fill=INK, width=4)
        d.polygon([(58, 46), (68, 18), (86, 34), (70, 54)], fill="#FFFFFF", outline=INK)
        d.rectangle([26, 70, 33, 88], fill=INK)
        d.rectangle([58, 70, 65, 88], fill=INK)
    elif pid == "ani_tiger":
        # Full-body striped tiger with tail, 4 legs, orange coat, and black stripes
        d.arc([8, 34, 28, 66], 90, 270, fill="#F39C12", width=5)
        d.rounded_rectangle([20, 44, 68, 72], radius=12, fill="#F39C12", outline=INK, width=3)
        for sx in (30, 42, 54):
            d.line([(sx, 45), (sx, 60)], fill=INK, width=4)
        for lx in (24, 34, 52, 62):
            d.rectangle([lx, 68, lx + 6, 88], fill="#E67E22", outline=INK, width=2)
        d.ellipse([48, 14, 86, 50], fill="#F39C12", outline=INK, width=3)
        d.line([(50, 30), (58, 30)], fill=INK, width=3)
        d.line([(76, 30), (84, 30)], fill=INK, width=3)
        d.ellipse([59, 25, 64, 30], fill=INK)
        d.ellipse([70, 25, 75, 30], fill=INK)
        d.polygon([(64, 33), (70, 33), (67, 38)], fill="#F1948A")
    elif pid == "ani_bee":
        d.ellipse([32, 16, 52, 38], fill="#D6EAF8", outline=INK, width=2)
        d.ellipse([46, 16, 66, 38], fill="#D6EAF8", outline=INK, width=2)
        d.ellipse([22, 34, 74, 72], fill="#F1C40F", outline=INK, width=3)
        d.line([(40, 35), (40, 71)], fill=INK, width=5)
        d.line([(56, 35), (56, 71)], fill=INK, width=5)

    # --- Food & Fun (21) ---
    elif pid == "fun_cake":
        d.rectangle([20, 44, 76, 80], fill="#FADBD8", outline=INK, width=3)
        d.rectangle([20, 44, 76, 56], fill="#EC7063", outline=INK, width=2)
        for cx in (34, 48, 62):
            d.rectangle([cx - 2, 28, cx + 2, 44], fill="#3498DB")
            d.ellipse([cx - 3, 20, cx + 3, 28], fill="#F1C40F")
    elif pid == "fun_apple":
        d.ellipse([22, 28, 74, 82], fill="#E74C3C", outline=INK, width=3)
        d.line([(48, 28), (52, 14)], fill="#6E2C00", width=4)
        d.ellipse([50, 14, 68, 24], fill="#2ECC71", outline=INK, width=2)
    elif pid == "fun_pizza":
        # Golden rounded crust, marinara edge, melted cheese, pepperoni, and green toppings
        d.rounded_rectangle([12, 68, 84, 84], radius=8, fill="#D35400", outline=INK, width=3)
        # Red sauce triangle + slightly smaller golden cheese triangle
        d.polygon([(48, 12), (80, 70), (16, 70)], fill="#C0392B", outline=INK)
        d.polygon([(48, 18), (74, 68), (22, 68)], fill="#F7DC6F")
        # Melted cheese drips over crust
        for dx, dy in [(30, 70), (48, 72), (66, 70)]:
            d.ellipse([dx - 5, dy - 3, dx + 5, dy + 6], fill="#F7DC6F")
        # Pepperoni slices
        for px, py in [(48, 36), (38, 55), (58, 55), (48, 62)]:
            d.ellipse([px - 6, py - 6, px + 6, py + 6], fill="#C0392B", outline="#922B21", width=1)
            d.ellipse([px - 3, py - 3, px - 1, py - 1], fill="#EC7063")
        # Green bell pepper / basil bits
        for gx, gy in [(42, 46), (55, 45), (32, 63), (64, 62)]:
            d.rectangle([gx - 2, gy - 2, gx + 3, gy + 2], fill="#27AE60")
    elif pid == "fun_banana":
        # Smooth closed-crescent banana generated from outer and inner arcs
        outer_pts = []
        inner_pts = []
        ridge_pts = []
        for deg in range(38, 174, 6):
            rad = math.radians(deg)
            ox = int(50 + 36 * math.cos(rad))
            oy = int(42 + 38 * math.sin(rad))
            outer_pts.append((ox, oy))

            t = (deg - 38) / (174 - 38)
            # Taper smoothly toward both tips while keeping a full body in the middle
            thick = 18 * math.sin(t * math.pi) ** 0.55 + 4
            ix = int(ox - thick * math.cos(rad))
            iy = int(oy - thick * math.sin(rad))
            inner_pts.append((ix, iy))

            rx = int(ox - (thick * 0.45) * math.cos(rad))
            ry = int(oy - (thick * 0.45) * math.sin(rad))
            ridge_pts.append((rx, ry))

        crescent = outer_pts + list(reversed(inner_pts))
        d.polygon(crescent, fill="#F1C40F", outline=INK)
        d.line(outer_pts, fill=INK, width=3)
        d.line(inner_pts, fill=INK, width=3)
        d.line(ridge_pts[2:-2], fill="#D4AC0D", width=2)

        # Woody brown top stem & dark bottom tip aligned to the exact arc endpoints
        tx, ty = outer_pts[-1]
        d.polygon([(tx - 1, ty + 2), (tx + 2, ty - 11), (tx + 9, ty - 9), (tx + 6, ty + 3)], fill="#6E2C00", outline=INK)
        bx, by = outer_pts[0]
        d.ellipse([bx - 5, by - 5, bx + 4, by + 4], fill="#5D2906", outline=INK, width=2)
    elif pid == "fun_ball":
        # Classic pentagon-and-seam soccer ball
        d.ellipse([14, 14, 82, 82], fill="#FFFFFF", outline=INK, width=3)
        center = [(48, 35), (60, 44), (55, 58), (41, 58), (36, 44)]
        d.polygon(center, fill=INK)
        # Outer black patches & connecting seams
        d.polygon([(48, 14), (56, 22), (40, 22)], fill=INK)
        d.polygon([(80, 38), (72, 46), (74, 32)], fill=INK)
        d.polygon([(16, 38), (24, 46), (22, 32)], fill=INK)
        d.polygon([(68, 74), (60, 66), (72, 62)], fill=INK)
        d.polygon([(28, 74), (36, 66), (24, 62)], fill=INK)
        d.line([(48, 35), (48, 22)], fill=INK, width=2)
        d.line([(60, 44), (72, 42)], fill=INK, width=2)
        d.line([(36, 44), (24, 42)], fill=INK, width=2)
        d.line([(55, 58), (62, 67)], fill=INK, width=2)
        d.line([(41, 58), (34, 67)], fill=INK, width=2)
    elif pid == "fun_book":
        d.rectangle([20, 20, 76, 80], fill="#2980B9", outline=INK, width=3)
        d.rectangle([26, 20, 32, 80], fill="#1B4F72")
    elif pid == "fun_guitar":
        # Figure-8 acoustic guitar with soundhole, bridge, neck, headstock, and strings
        d.ellipse([18, 48, 58, 86], fill="#E67E22", outline=INK, width=3)
        d.ellipse([28, 36, 62, 68], fill="#E67E22", outline=INK, width=3)
        # Blend figure-8 waist smoothly
        d.ellipse([21, 51, 55, 83], fill="#E67E22")
        d.ellipse([31, 39, 59, 65], fill="#E67E22")
        # Soundhole, rosette ring, and bridge
        d.ellipse([37, 45, 51, 59], fill="#3E2723", outline="#F7DC6F", width=2)
        d.line([(28, 66), (40, 76)], fill="#3E2723", width=4)
        # Neck, headstock & tuning pegs
        d.line([(48, 48), (76, 18)], fill="#6E2C00", width=8)
        d.polygon([(71, 16), (82, 8), (88, 14), (79, 24)], fill="#5D2906", outline=INK)
        for px, py in [(74, 11), (78, 7), (85, 17), (81, 21)]:
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill="#BDC3C7")
        # Strings
        d.line([(33, 70), (77, 15)], fill="#FEF9E7", width=1)
        d.line([(36, 72), (80, 18)], fill="#FEF9E7", width=1)
    elif pid == "fun_backpack":
        d.rounded_rectangle([24, 24, 72, 82], radius=14, fill="#27AE60", outline=INK, width=3)
        d.rounded_rectangle([32, 50, 64, 76], radius=8, fill="#2ECC71", outline=INK, width=2)
    elif pid == "fun_cookie":
        d.ellipse([20, 20, 76, 76], fill="#D59B6A", outline=INK, width=3)
        for cx, cy in [(36, 36), (56, 34), (44, 52), (60, 56), (34, 60)]:
            d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill="#5D4037")
    elif pid == "fun_cupcake":
        d.polygon([(28, 52), (68, 52), (62, 82), (34, 82)], fill="#3498DB", outline=INK, width=2)
        d.ellipse([24, 28, 72, 58], fill="#F5B7B1", outline=INK, width=3)
        d.ellipse([43, 18, 53, 28], fill="#E74C3C")
    elif pid == "fun_watermelon":
        d.chord([14, 24, 82, 84], 0, 180, fill="#27AE60", outline=INK, width=3)
        d.chord([20, 30, 76, 78], 0, 180, fill="#E74C3C")
    elif pid == "fun_carrot":
        d.polygon([(36, 26), (60, 26), (48, 86)], fill="#E67E22", outline=INK, width=3)
        d.line([(48, 26), (40, 12)], fill="#27AE60", width=4)
        d.line([(48, 26), (56, 12)], fill="#27AE60", width=4)
    elif pid == "fun_milk":
        d.rectangle([32, 34, 64, 82], fill="#FFFFFF", outline=INK, width=3)
        d.polygon([(32, 34), (48, 18), (64, 34)], fill="#5DADE2", outline=INK)
    elif pid == "fun_teddy":
        # Plush teddy bear with ears, button eyes, muzzle, nose, smile, and paw pads
        d.ellipse([24, 14, 40, 30], fill="#BA7A45", outline=INK, width=2)
        d.ellipse([56, 14, 72, 30], fill="#BA7A45", outline=INK, width=2)
        d.ellipse([28, 18, 36, 26], fill="#FAD7A0")
        d.ellipse([60, 18, 68, 26], fill="#FAD7A0")
        # Arms & legs
        d.ellipse([16, 48, 34, 68], fill="#A06232", outline=INK, width=2)
        d.ellipse([62, 48, 80, 68], fill="#A06232", outline=INK, width=2)
        d.ellipse([24, 70, 44, 88], fill="#A06232", outline=INK, width=2)
        d.ellipse([52, 70, 72, 88], fill="#A06232", outline=INK, width=2)
        d.ellipse([28, 74, 40, 84], fill="#FAD7A0")
        d.ellipse([56, 74, 68, 84], fill="#FAD7A0")
        # Body & tummy patch
        d.ellipse([28, 46, 68, 82], fill="#BA7A45", outline=INK, width=3)
        d.ellipse([36, 52, 60, 76], fill="#FAD7A0")
        # Head, button eyes, muzzle, nose, and smile
        d.ellipse([26, 18, 70, 54], fill="#BA7A45", outline=INK, width=3)
        d.ellipse([37, 29, 43, 35], fill=INK)
        d.ellipse([53, 29, 59, 35], fill=INK)
        d.ellipse([39, 36, 57, 49], fill="#FAD7A0", outline=INK, width=1)
        d.ellipse([44, 38, 52, 43], fill="#3E2723")
        d.arc([42, 41, 54, 48], 15, 165, fill=INK, width=2)
    elif pid == "fun_drum":
        d.rectangle([22, 36, 74, 74], fill="#E74C3C", outline=INK, width=3)
        d.ellipse([22, 28, 74, 44], fill="#FEF9E7", outline=INK, width=3)
    elif pid == "fun_paintbrush":
        d.line([(24, 78), (64, 36)], fill="#873600", width=6)
        d.polygon([(60, 32), (78, 16), (72, 38)], fill="#3498DB", outline=INK)
    elif pid == "fun_camera":
        d.rounded_rectangle([18, 32, 78, 72], radius=8, fill="#2C3E50", outline=INK, width=3)
        d.ellipse([36, 40, 60, 64], fill="#85C1E9", outline="#FFFFFF", width=3)
    elif pid == "fun_trophy":
        d.chord([28, 16, 68, 56], 0, 180, fill="#F1C40F", outline=INK, width=3)
        d.rectangle([45, 54, 51, 74], fill="#F1C40F", outline=INK, width=2)
        d.rectangle([32, 74, 64, 84], fill="#7E5109", outline=INK, width=2)
    elif pid == "fun_basketball":
        d.ellipse([18, 18, 78, 78], fill="#E67E22", outline=INK, width=3)
        d.line([(48, 18), (48, 78)], fill=INK, width=2)
        d.line([(18, 48), (78, 48)], fill=INK, width=2)
    elif pid == "fun_skateboard":
        d.rounded_rectangle([12, 48, 84, 58], radius=5, fill="#9B59B6", outline=INK, width=2)
        d.ellipse([22, 58, 34, 70], fill=INK)
        d.ellipse([62, 58, 74, 70], fill=INK)
    elif pid == "fun_crayon":
        d.rectangle([38, 30, 58, 82], fill="#E74C3C", outline=INK, width=3)
        d.polygon([(38, 30), (58, 30), (48, 12)], fill="#C0392B", outline=INK)
    # --- Missing Blank / Woods / Space IDs ---
    elif pid == "adv_pond":
        d.ellipse([12, 34, 84, 76], fill="#5DADE2", outline="#2E86C1", width=4)
        d.ellipse([26, 44, 52, 58], outline="#D6EAF8", width=2)
    elif pid == "adv_moon_crescent":
        d.ellipse([18, 14, 78, 82], fill="#F7DC6F", outline=INK, width=3)
        d.ellipse([36, 14, 88, 76], fill=(0, 0, 0, 0))
    elif pid == "adv_music_note":
        d.ellipse([22, 62, 40, 78], fill=INK)
        d.ellipse([54, 54, 72, 70], fill=INK)
        d.line([(38, 70), (38, 24), (70, 16), (70, 62)], fill=INK, width=5)
    elif pid == "adv_question":
        # Continuous question mark stroke (dark outline + red fill) with matching dot
        pts = []
        for deg in range(195, 395, 10):
            rad = math.radians(deg)
            pts.append((int(48 + 16 * math.cos(rad)), int(30 + 16 * math.sin(rad))))
        # Smooth S-bend from right side of arch (x=63, y=34) into vertical stem at x=48
        pts.extend([(60, 42), (51, 48), (48, 53), (48, 63)])

        d.line(pts, fill=INK, width=14, joint="curve")
        d.ellipse([26, 23, 40, 37], fill=INK)
        d.ellipse([41, 56, 55, 70], fill=INK)

        d.line(pts, fill="#E74C3C", width=9, joint="curve")
        d.ellipse([28, 25, 38, 35], fill="#E74C3C")
        d.ellipse([43, 58, 53, 68], fill="#E74C3C")

        # Bottom dot
        d.ellipse([40, 72, 56, 88], fill="#E74C3C", outline=INK, width=3)
    elif pid == "adv_exclaim":
        d.rectangle([43, 14, 53, 62], fill="#E67E22", outline=INK, width=2)
        d.ellipse([43, 70, 53, 80], fill="#E67E22", outline=INK, width=2)
    elif pid == "adv_ladybug":
        d.ellipse([22, 26, 74, 82], fill="#E74C3C", outline=INK, width=3)
        d.chord([28, 14, 68, 42], 180, 360, fill=INK)
        d.line([(48, 30), (48, 82)], fill=INK, width=3)
        for sx, sy in [(36, 48), (60, 48), (36, 66), (60, 66)]:
            d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=INK)
    elif pid == "adv_berry_bush":
        for cx, cy in [(32, 54), (48, 42), (64, 54), (48, 62)]:
            d.ellipse([cx - 18, cy - 16, cx + 18, cy + 16], fill="#27AE60", outline=INK, width=2)
        for bx, by in [(34, 48), (52, 40), (62, 56), (44, 62), (28, 60)]:
            d.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill="#E74C3C")
    elif pid == "adv_stump":
        d.rectangle([26, 44, 70, 82], fill="#7E5109", outline=INK, width=3)
        d.ellipse([26, 36, 70, 52], fill="#F5CBA7", outline=INK, width=3)
        d.ellipse([36, 40, 60, 48], outline="#BA7A45", width=2)
    elif pid == "adv_cabin":
        d.rectangle([20, 44, 76, 84], fill="#873600", outline=INK, width=3)
        for ly in range(52, 84, 8):
            d.line([(20, ly), (76, ly)], fill="#5D2906", width=2)
        d.polygon([(12, 44), (48, 16), (84, 44)], fill="#6E2C00", outline=INK)
        d.rectangle([42, 58, 54, 84], fill="#F5CBA7", outline=INK, width=2)
    elif pid in ("adv_space_station"):
        # Main horizontal structural truss
        d.rectangle([8, 45, 88, 51], fill="#7F8C8D", outline=INK, width=2)

        # Four large double-wing solar panels (top & bottom on left and right)
        for x0, x1 in [(10, 28), (68, 86)]:
            for y0, y1 in [(14, 43), (53, 82)]:
                d.rounded_rectangle([x0, y0, x1, y1], radius=2, fill="#2471A3", outline=INK, width=2)
                d.line([(x0 + 2, (y0 + y1) // 2), (x1 - 2, (y0 + y1) // 2)], fill="#F1C40F", width=1)
                d.line([((x0 + x1) // 2, y0 + 2), ((x0 + x1) // 2, y1 - 2)], fill="#F1C40F", width=1)

        # Central vertical pressurized habitat modules & docking nodes
        d.rounded_rectangle([40, 18, 56, 78], radius=6, fill="#ECF0F1", outline=INK, width=3)
        d.rounded_rectangle([32, 38, 64, 58], radius=6, fill="#FFFFFF", outline=INK, width=3)
        # Gold thermal band, cupola window & docking tips
        d.rectangle([41, 25, 55, 33], fill="#F39C12", outline=INK, width=1)
        d.ellipse([42, 42, 54, 54], fill="#5DADE2", outline=INK, width=2)
        d.rectangle([44, 12, 52, 18], fill="#BDC3C7", outline=INK, width=2)
        d.rectangle([44, 78, 52, 84], fill="#BDC3C7", outline=INK, width=2)
    elif pid == "adv_nebula":
        d.ellipse([18, 22, 78, 74], fill="#8E44AD")
        d.ellipse([28, 30, 68, 66], fill="#EC7063")
        for sx, sy in [(32, 36), (56, 34), (48, 48), (38, 58), (62, 54)]:
            d.ellipse([sx - 3, sy - 3, sx + 3, sy + 3], fill="#FEF9E7")
    elif pid == "adv_raygun":
        d.rounded_rectangle([18, 34, 68, 54], radius=6, fill="#8E44AD", outline=INK, width=2)
        d.rectangle([24, 52, 36, 76], fill="#566573", outline=INK, width=2)
        d.line([(70, 44), (88, 44)], fill="#2ECC71", width=5)
    elif pid == "adv_jetpack":
        d.rounded_rectangle([26, 20, 44, 68], radius=8, fill="#BDC3C7", outline=INK, width=3)
        d.rounded_rectangle([52, 20, 70, 68], radius=8, fill="#BDC3C7", outline=INK, width=3)
        d.polygon([(30, 68), (40, 68), (35, 88)], fill="#F39C12")
        d.polygon([(56, 68), (66, 68), (61, 88)], fill="#F39C12")
    elif pid == "adv_crater":
        d.ellipse([14, 34, 82, 74], fill="#5D6D7E", outline=INK, width=3)
        d.ellipse([22, 42, 74, 68], fill="#34495E")
    # --- Fire-Rescue Stickers ---
    elif pid == "adv_fire":
        d.polygon([(48, 10), (74, 48), (66, 84), (30, 84), (22, 48)], fill="#E74C3C", outline=INK, width=3)
        d.polygon([(48, 26), (64, 56), (56, 84), (40, 84), (32, 56)], fill="#F39C12")
        d.polygon([(48, 44), (56, 66), (48, 84), (40, 66)], fill="#F7DC6F")
    elif pid == "adv_water_spray":
        d.arc([10, 28, 86, 86], 190, 350, fill="#3498DB", width=12)
        d.arc([16, 40, 80, 90], 195, 345, fill="#85C1E9", width=6)
        for dx, dy in [(72, 42), (82, 54), (78, 68), (66, 60)]:
            d.ellipse([dx - 5, dy - 5, dx + 5, dy + 5], fill="#5DADE2")
    elif pid == "adv_smoke":
        puffs = [(32, 58, 16), (48, 44, 20), (64, 56, 16), (46, 64, 15), (56, 30, 14)]
        for cx, cy, r in puffs:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#BDC3C7", outline=INK, width=3)
        for cx, cy, r in puffs:
            d.ellipse([cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3], fill="#BDC3C7")
    elif pid == "adv_ladder":
        d.line([(32, 10), (32, 88)], fill="#F39C12", width=6)
        d.line([(64, 10), (64, 88)], fill="#F39C12", width=6)
        for ry in range(20, 84, 14):
            d.line([(32, ry), (64, ry)], fill="#D68910", width=4)
    else:
        d.rounded_rectangle([18, 18, 78, 78], radius=14, fill="#F7DC6F", outline=INK, width=3)


    return img


def draw_prop(pid, out_path, scale=1):
    """Renders a single transparent sticker and saves it to out_path."""
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    img = render_prop(pid, scale=scale)
    img.save(out_path)
    return img


def get_manifest():
    """Returns a fresh manifest dict describing themes, sticker tabs, and scenes."""

    # Every category has 21 items (= 3 pages of 7 stickers in Advanced Mode).
    # The first 8 items of each scene theme have adv=False so Simple Mode shows 8 stickers.
    themes = {
        "blank": {
            "name": "Basic",
            "props": [
                ["sun", "Bright Sun", False],
                ["cloud", "Fluffy Cloud", False],
                ["star", "Gold Star", False],
                ["flower", "Pretty Flower", False],
                ["happy_face", "Smiley Face", False],
                ["house", "Little House", False],
                ["tree_basic", "Green Tree", False],
                ["rock", "Big Rock", False],
                ["adv_balloon", "Red Balloon", True],
                ["adv_rainbow", "Rainbow", True],
                ["adv_gift", "Gift Box", True],
                ["adv_speech", "Speech Bubble", True],
                ["adv_kite", "Flying Kite", True],
                ["adv_heart", "Big Heart", True],
                ["adv_pond", "Blue Pond", True],
                ["adv_fence", "Wooden Fence", True],
                ["adv_moon_crescent", "Night Moon", True],
                ["adv_music_note", "Music Note", True],
                ["adv_question", "Question Mark", True],
                ["adv_exclaim", "Exclamation", True],
                ["adv_lightning", "Lightning Bolt", True],
            ],
        },
        "woods": {
            "name": "Woods",
            "props": [
                ["bear", "Brown Bear", False],
                ["deer", "Forest Deer", False],
                ["bunny", "White Bunny", False],
                ["squirrel", "Squirrel", False],
                ["pine_tree", "Pine Tree", False],
                ["mushroom", "Red Mushroom", False],
                ["bird", "Blue Bird", False],
                ["log", "Fallen Log", False],
                ["adv_fox", "Little Fox", True],
                ["adv_owl", "Wise Owl", True],
                ["adv_campfire", "Campfire", True],
                ["adv_tent", "Camping Tent", True],
                ["adv_acorn", "Acorn", True],
                ["adv_butterfly", "Butterfly", True],
                ["adv_hedgehog", "Hedgehog", True],
                ["adv_snail", "Garden Snail", True],
                ["adv_ladybug", "Ladybug", True],
                ["adv_berry_bush", "Berry Bush", True],
                ["adv_stump", "Tree Stump", True],
                ["adv_cabin", "Log Cabin", True],
                ["adv_canoe", "Wooden Canoe", True],
            ],
        },
        "space": {
            "name": "Space",
            "props": [
                ["rocket", "Space Rocket", False],
                ["astronaut", "Astronaut", False, True],
                ["alien", "Friendly Alien", False],
                ["ufo", "Flying Saucer", False],
                ["planet", "Orange Planet", False],
                ["meteor", "Shooting Meteor", False],
                ["robot", "Space Robot", False],
                ["flag_space", "Space Flag", False],
                ["adv_crescent_moon", "Crescent Moon", True],
                ["adv_ring_planet", "Ringed Planet", True],
                ["adv_comet", "Comet", True],
                ["adv_rover", "Space Rover", True],
                ["adv_satellite", "Satellite", True],
                ["adv_crystal", "Space Crystal", True],
                ["adv_telescope", "Telescope", True],
                ["adv_space_station", "Space Station", True],
                ["adv_earth", "Planet Earth", True],
                ["adv_nebula", "Star Cluster", True],
                ["adv_raygun", "Space Blaster", True],
                ["adv_jetpack", "Jetpack", True],
                ["adv_crater", "Moon Crater", True],
            ],
        },
        "ocean": {
            "name": "Ocean",
            "props": [
                ["submarine", "Yellow Submarine", False],
                ["fish", "Orange Fish", False],
                ["shark", "Gray Shark", False],
                ["turtle", "Sea Turtle", False],
                ["crab", "Red Crab", False],
                ["chest", "Treasure Chest", False],
                ["shell", "Pink Seashell", False],
                ["boat", "Sailboat", False],
                ["adv_octopus", "Octopus", True],
                ["adv_whale", "Blue Whale", True],
                ["adv_starfish", "Starfish", True],
                ["adv_anchor", "Anchor", True],
                ["adv_seaweed", "Seaweed", True],
                ["adv_bottle", "Message Bottle", True],
                ["adv_dolphin", "Dolphin", True],
                ["adv_seahorse", "Seahorse", True],
                ["adv_jellyfish", "Jellyfish", True],
                ["adv_coral", "Pink Coral", True],
                ["adv_island", "Palm Island", True],
                ["adv_pirate_ship", "Pirate Ship", True],
                ["adv_lighthouse", "Lighthouse", True],
            ],
        },
        "town": {
            "name": "Town",
            "props": [
                ["adv_firetruck", "Fire Truck", False],
                ["car", "Blue Car", False],
                ["truck", "Delivery Truck", False],
                ["airplane", "Airplane", False],
                ["train", "Red Train", False],
                ["helicopter", "Helicopter", False],
                ["building", "Tall Building", False],
                ["hydrant", "Fire Hydrant", False],
                ["adv_fire", "Fire Flames", True],
                ["adv_water_spray", "Water Spray", True],
                ["adv_smoke", "Smoke Puff", True],
                ["adv_ladder", "Rescue Ladder", True],
                ["bench", "Park Bench", True],
                ["adv_bus", "School Bus", True],
                ["adv_stoplight", "Traffic Light", True],
                ["adv_bicycle", "Bicycle", True],
                ["adv_icecream", "Ice Cream", True],
                ["adv_mailbox", "Mailbox", True],
                ["adv_tractor", "Farm Tractor", True],
                ["adv_ambulance", "Ambulance", True],
                ["adv_hot_air", "Hot Air Balloon", True],
            ],
        },
        "castle": {
            "name": "Castle",
            "props": [
                ["dragon", "Green Dragon", False, False],
                ["queen", "Queen", False, True],
                ["knight", "Brave Knight", False, False],
                ["king", "King", False, True],
                ["crown", "Gold Crown", False, False],
                ["sword", "Silver Sword", False, False],
                ["tower", "Castle Tower", False, False],
                ["gem", "Blue Gem", False, False],
                ["princess", "Princess", True, True],
                ["adv_wizard", "Wizard", True, True],
                ["adv_unicorn", "Unicorn", True, False],
                ["adv_shield", "Knight Shield", True, False],
                ["adv_wand", "Magic Wand", True, False],
                ["adv_potion", "Magic Potion", True, False],
                ["adv_banner", "Castle Flag", True, False],
                ["adv_throne", "Royal Throne", True, False],
                ["adv_scroll", "Magic Scroll", True, False],
                ["adv_key", "Golden Key", True, False],
                ["adv_lantern", "Lantern", True, False],
                ["adv_catapult", "Catapult", True, False],
                ["adv_spellbook", "Spell Book", True, False],
            ],
        },
        "home": {
            "name": "Home",
            "props": [
                ["home_couch", "Cozy Couch", False],
                ["home_bed", "Bed", False],
                ["home_table", "Table", False],
                ["home_chair", "Chair", False],
                ["home_lamp", "Lamp", False],
                ["home_tv", "Television", False],
                ["home_toybox", "Toy Box", False],
                ["home_bookshelf", "Bookshelf", False],
                ["home_clock", "Wall Clock", True],
                ["home_plant", "House Plant", True],
                ["home_fridge", "Refrigerator", True],
                ["home_stove", "Kitchen Stove", True],
                ["home_bathtub", "Bathtub", True],
                ["home_pillow", "Soft Pillow", True],
                ["home_rug", "Round Rug", True],
                ["home_door", "Wooden Door", True],
                ["home_window", "Sunny Window", True],
                ["home_crib", "Baby Crib", True],
                ["home_mirror", "Mirror", True],
                ["home_fan", "Room Fan", True],
                ["home_phone", "Telephone", True],
            ],
        },
        "adv_people": {
            "name": "People",
            "props": [
                ["ppl_kid_boy", "Boy", True, True],
                ["ppl_kid_girl", "Girl", True, True],
                ["ppl_mom", "Mom", True, True],
                ["ppl_dad", "Dad", True, True],
                ["ppl_baby", "Baby", True, True],
                ["ppl_grandma", "Grandma", True, True],
                ["ppl_grandpa", "Grandpa", True, True],
                ["ppl_firefighter", "Firefighter", True, True],
                ["ppl_doctor", "Doctor", True, True],
                ["ppl_police", "Police Officer", True, True],
                ["ppl_chef", "Chef", True, True],
                ["ppl_pirate", "Pirate", True, True],
                ["ppl_fairy", "Fairy", True, True],
                ["ppl_superhero", "Superhero", True, True],
                ["ppl_cowboy", "Cowboy", True, True],
                ["ppl_diver", "Scuba Diver", True, True],
                ["ppl_scientist", "Scientist", True, True],
                ["ppl_farmer", "Farmer", True, True],
                ["ppl_singer", "Singer", True, True],
                ["ppl_athlete", "Soccer Player", True, True],
                ["ppl_clown", "Funny Clown", True, True],
            ],
        },
        "adv_animals": {
            "name": "Animals",
            "props": [
                ["ani_dog", "Puppy Dog", True],
                ["ani_cat", "Kitty Cat", True],
                ["ani_trex", "T-Rex", True],
                ["ani_bronto", "Brontosaurus", True],
                ["ani_steg", "Stegosaurus", True],
                ["ani_cow", "Farm Cow", True],
                ["ani_pig", "Pink Pig", True],
                ["ani_horse", "Brown Horse", True],
                ["ani_lion", "Lion", True],
                ["ani_penguin", "Penguin", True],
                ["ani_elephant", "Elephant", True],
                ["ani_giraffe", "Giraffe", True],
                ["ani_monkey", "Monkey", True],
                ["ani_frog", "Green Frog", True],
                ["ani_sheep", "Fluffy Sheep", True],
                ["ani_chicken", "Chicken", True],
                ["ani_duck", "Yellow Duck", True],
                ["ani_panda", "Panda Bear", True],
                ["ani_zebra", "Zebra", True],
                ["ani_tiger", "Tiger", True],
                ["ani_bee", "Bumblebee", True],
            ],
        },
        "adv_food_fun": {
            "name": "Food & Fun",
            "props": [
                ["fun_cake", "Birthday Cake", True],
                ["fun_apple", "Red Apple", True],
                ["fun_pizza", "Pizza Slice", True],
                ["fun_banana", "Banana", True],
                ["fun_ball", "Soccer Ball", True],
                ["fun_book", "Story Book", True],
                ["fun_guitar", "Guitar", True],
                ["fun_backpack", "Backpack", True],
                ["fun_cookie", "Cookie", True],
                ["fun_cupcake", "Cupcake", True],
                ["fun_watermelon", "Watermelon", True],
                ["fun_carrot", "Carrot", True],
                ["fun_milk", "Milk Carton", True],
                ["fun_teddy", "Teddy Bear", True],
                ["fun_drum", "Toy Drum", True],
                ["fun_paintbrush", "Paintbrush", True],
                ["fun_camera", "Camera", True],
                ["fun_trophy", "Gold Trophy", True],
                ["fun_basketball", "Basketball", True],
                ["fun_skateboard", "Skateboard", True],
                ["fun_crayon", "Red Crayon", True],
            ],
        },
    }

    theme_order = ["blank", "woods", "space", "ocean", "town", "castle", "home"]
    sticker_tabs = theme_order + ["adv_people", "adv_animals", "adv_food_fun"]

    scenes = [
        {"id": "blank", "name": "Blank Page", "theme": "blank"},
        {"id": "blank_night", "name": "Night Sky", "theme": "blank"},
        {"id": "woods", "name": "Sunny Woods", "theme": "woods"},
        {"id": "woods_cabin", "name": "Log Cabin", "theme": "woods"},
        {"id": "space", "name": "Planet Surface", "theme": "space"},
        {"id": "space_ship", "name": "Spaceship Inside", "theme": "space"},
        {"id": "ocean", "name": "Under the Sea", "theme": "ocean"},
        {"id": "ocean_beach", "name": "Sandy Beach", "theme": "ocean"},
        {"id": "town", "name": "Town Street", "theme": "town"},
        {"id": "town_shop", "name": "Inside a Shop", "theme": "town"},
        {"id": "town_park", "name": "Playground", "theme": "town"},
        {"id": "castle", "name": "Castle Gate", "theme": "castle"},
        {"id": "castle_hall", "name": "Throne Room", "theme": "castle"},
        {"id": "home", "name": "Living Room", "theme": "home"},
        {"id": "home_yard", "name": "Backyard", "theme": "home"},
    ]

    for info in themes.values():
        for i, entry in enumerate(info["props"]):
            if len(entry) == 3:
                info["props"][i] = [entry[0], entry[1], entry[2], False]

    manifest = {
        "theme_order": theme_order,
        "sticker_tabs": sticker_tabs,
        "scenes": scenes,
        "themes": themes,
    }
    return manifest


def build_all(assets_dir=None, scale=1):
    """Builds all backgrounds, stickers, and manifest.json at the given scale."""
    _validate_scale(scale)
    if assets_dir is None:
        out_assets_dir = ASSETS_DIR
        out_bg_dir = BG_DIR
        out_props_dir = PROPS_DIR
        out_manifest_path = MANIFEST_PATH
    else:
        out_assets_dir = assets_dir
        out_bg_dir = os.path.join(assets_dir, "backgrounds")
        out_props_dir = os.path.join(assets_dir, "props")
        out_manifest_path = os.path.join(assets_dir, "manifest.json")

    os.makedirs(out_props_dir, exist_ok=True)
    draw_backgrounds(out_dir=out_bg_dir, scale=scale)

    manifest = get_manifest()
    with open(out_manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    count = 0
    for info in manifest["themes"].values():
        for entry in info["props"]:
            pid = entry[0]
            draw_prop(pid, os.path.join(out_props_dir, f"{pid}.png"), scale=scale)
            count += 1

    print(f"Generated {len(manifest['theme_order'])} themes and {count} stickers in {out_assets_dir}/")
    return manifest


if __name__ == "__main__":
    build_all()

