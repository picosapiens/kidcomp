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


# Install necessary packages with:
# sudo apt install python3 python3-tk python3-pil python3-pil.imagetk kiwix-tools espeak-ng fonts-dejavu-core


import tkinter as tk
from tkinter import messagebox
import tkinter.font as tkfont
import urllib.request
import urllib.parse
import urllib.error
from html.parser import HTMLParser
import json
import subprocess
import platform
import shutil
import atexit
import time
import glob
import io
import os
import re
import wave
import tempfile

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

# --- Configuration ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ZIM_PATH = ""  # Optional explicit path; leaves blank to auto-detect *.zim in BASE_DIR
SETTINGS_FILE = os.path.join(BASE_DIR, "wiki_settings.json")
TEMP_SPEECH_WAV = os.path.join(tempfile.gettempdir(), "kidswiki_speech.wav")

KIWIX_HOST = "127.0.0.1"
KIWIX_PORT = 8765
KIWIX_BASE_URL = f"http://{KIWIX_HOST}:{KIWIX_PORT}"

# Warm Paper & Wood Palette (matching Kid Typewriter)
BG_DESKTOP = "#e8dec5"
BG_TOPBAR = "#dfd3b8"
BG_SUBBAR = "#ede4ce"
BG_CARD_BORDER = "#d8ccb0"
BG_PAPER = "#fdf6e3"
FG_INK = "#2b2b2b"
FG_MUTED = "#6b5b41"

# 4-State Volume Profiles for espeak-ng
VOLUME_LEVELS = [
    {"label": "Vol: LOUD", "amp": 200, "bg": "#4caf50"},
    {"label": "Vol: MED",  "amp": 120, "bg": "#2196f3"},
    {"label": "Vol: LOW",  "amp": 60,  "bg": "#ff9800"},
    {"label": "Vol: MUTE", "amp": 0,   "bg": "#9e937d"},
]

# Kid-Friendly 2-Level Visual Topic Tree
TOPIC_TREE = [
    {
        "title": "Animals",
        "color": "#ff9800",
        "query": "Animal",
        "items": [
            ("Lion", "Lion"),
            ("Tiger", "Tiger"),
            ("Elephant", "Elephant"),
            ("Giraffe", "Giraffe"),
            ("Zebra", "Zebra"),
            ("Blue Whale", "Blue whale"),
            ("Dolphin", "Dolphin"),
            ("Shark", "Shark"),
            ("Octopus", "Octopus"),
            ("Penguin", "Penguin"),
            ("Owl", "Owl"),
            ("Eagle", "Eagle"),
        ],
    },
    {
        "title": "Space",
        "color": "#3f51b5",
        "query": "Outer space",
        "items": [
            ("Sun", "Sun"),
            ("Moon", "Moon"),
            ("Earth", "Earth"),
            ("Mars", "Mars"),
            ("Jupiter", "Jupiter"),
            ("Saturn", "Saturn"),
            ("Comet", "Comet"),
            ("Asteroid", "Asteroid"),
            ("Galaxy", "Galaxy"),
            ("Rocket", "Rocket"),
            ("Astronaut", "Astronaut"),
            ("Space Station", "International Space Station"),
        ],
    },
    {
        "title": "Vehicles",
        "color": "#e91e63",
        "query": "Vehicle",
        "items": [
            ("Train", "Train"),
            ("Fire Engine", "Fire engine"),
            ("Police Car", "Police car"),
            ("Bus", "Bus"),
            ("Tractor", "Tractor"),
            ("Airplane", "Airplane"),
            ("Helicopter", "Helicopter"),
            ("Submarine", "Submarine"),
            ("Ship", "Ship"),
            ("Sailboat", "Sailboat"),
            ("Bicycle", "Bicycle"),
            ("Motorcycle", "Motorcycle"),
        ],
    },
    {
        "title": "Dinosaurs",
        "color": "#4caf50",
        "query": "Dinosaur",
        "items": [
            ("Tyrannosaurus", "Tyrannosaurus"),
            ("Triceratops", "Triceratops"),
            ("Stegosaurus", "Stegosaurus"),
            ("Brachiosaurus", "Brachiosaurus"),
            ("Velociraptor", "Velociraptor"),
            ("Ankylosaurus", "Ankylosaurus"),
            ("Allosaurus", "Allosaurus"),
            ("Diplodocus", "Diplodocus"),
            ("Spinosaurus", "Spinosaurus"),
            ("Pteranodon", "Pteranodon"),
            ("Mammoth", "Mammoth"),
            ("Fossil", "Fossil"),
        ],
    },
    {
        "title": "Earth & Nature",
        "color": "#009688",
        "query": "Earth",
        "items": [
            ("Volcano", "Volcano"),
            ("Rainbow", "Rainbow"),
            ("Lightning", "Lightning"),
            ("Tornado", "Tornado"),
            ("Snow", "Snow"),
            ("Ocean", "Ocean"),
            ("Waterfall", "Waterfall"),
            ("River", "River"),
            ("Mountain", "Mountain"),
            ("Desert", "Desert"),
            ("Forest", "Forest"),
            ("Tree", "Tree"),
        ],
    },
    {
        "title": "Machines",
        "color": "#607d8b",
        "query": "Machine",
        "items": [
            ("Robot", "Robot"),
            ("Computer", "Computer"),
            ("Clock", "Clock"),
            ("Telescope", "Telescope"),
            ("Microscope", "Microscope"),
            ("Camera", "Camera"),
            ("Windmill", "Windmill"),
            ("Bridge", "Bridge"),
            ("Lighthouse", "Lighthouse"),
            ("Crane", "Crane (machine)"),
            ("Gear", "Gear"),
            ("Magnet", "Magnet"),
        ],
    },
    {
        "title": "Bugs & Crawlies",
        "color": "#8bc34a",
        "query": "Insect",
        "items": [
            ("Butterfly", "Butterfly"),
            ("Bee", "Bee"),
            ("Ladybug", "Ladybird"),
            ("Ant", "Ant"),
            ("Dragonfly", "Dragonfly"),
            ("Spider", "Spider"),
            ("Caterpillar", "Caterpillar"),
            ("Grasshopper", "Grasshopper"),
            ("Beetle", "Beetle"),
            ("Firefly", "Firefly"),
            ("Snail", "Snail"),
            ("Earthworm", "Earthworm"),
        ],
    },
    {
        "title": "Food & Plants",
        "color": "#f44336",
        "query": "Fruit",
        "items": [
            ("Apple", "Apple"),
            ("Banana", "Banana"),
            ("Strawberry", "Strawberry"),
            ("Watermelon", "Watermelon"),
            ("Pumpkin", "Pumpkin"),
            ("Corn", "Maize"),
            ("Sunflower", "Sunflower"),
            ("Cactus", "Cactus"),
            ("Mushroom", "Mushroom"),
            ("Bread", "Bread"),
            ("Cheese", "Cheese"),
            ("Chocolate", "Chocolate"),
        ],
    },
    {
        "title": "Ocean Life",
        "color": "#0288d1",
        "query": "Ocean",
        "items": [
            ("Sea Turtle", "Sea turtle"),
            ("Jellyfish", "Jellyfish"),
            ("Starfish", "Starfish"),
            ("Seahorse", "Seahorse"),
            ("Crab", "Crab"),
            ("Lobster", "Lobster"),
            ("Walrus", "Walrus"),
            ("Seal", "Pinniped"),
            ("Coral Reef", "Coral reef"),
            ("Squid", "Squid"),
            ("Manta Ray", "Manta ray"),
            ("Clownfish", "Clownfish"),
        ],
    },
    {
        "title": "Music & Art",
        "color": "#9c27b0",
        "query": "Musical instrument",
        "items": [
            ("Piano", "Piano"),
            ("Guitar", "Guitar"),
            ("Drum", "Drum"),
            ("Violin", "Violin"),
            ("Trumpet", "Trumpet"),
            ("Flute", "Flute"),
            ("Painting", "Painting"),
            ("Sculpture", "Sculpture"),
            ("Rainbow", "Rainbow"),
            ("Origami", "Origami"),
            ("Puppet", "Puppet"),
            ("Circus", "Circus"),
        ],
    },
    {
        "title": "Human Body",
        "color": "#ff5722",
        "query": "Human body",
        "items": [
            ("Brain", "Brain"),
            ("Heart", "Heart"),
            ("Lung", "Lung"),
            ("Skeleton", "Skeleton"),
            ("Eye", "Eye"),
            ("Ear", "Ear"),
            ("Tooth", "Tooth"),
            ("Muscle", "Muscle"),
            ("Blood", "Blood"),
            ("Skin", "Skin"),
            ("Sleep", "Sleep"),
            ("Exercise", "Exercise"),
        ],
    },
    {
        "title": "Places & Wonders",
        "color": "#795548",
        "query": "Castle",
        "items": [
            ("Castle", "Castle"),
            ("Pyramid", "Pyramid"),
            ("Great Wall", "Great Wall of China"),
            ("Eiffel Tower", "Eiffel Tower"),
            ("Statue of Liberty", "Statue of Liberty"),
            ("Island", "Island"),
            ("Cave", "Cave"),
            ("Glacier", "Glacier"),
            ("Farm", "Farm"),
            ("Library", "Library"),
            ("Museum", "Museum"),
            ("Zoo", "Zoo"),
        ],
    },
]

BLOCKED_TERMS = {
    # Violence, weapons, crime, war
    "murder", "homicide", "suicide", "serial killer", "massacre", "torture",
    "terrorism", "terrorist", "weapon", "firearm", "assault rifle", "execution",
    "genocide", "war crime", "crime", "criminal", "prison", "homelessness",
    # Adult or mature anatomical topics
    "sexual", "sexuality", "pornography", "prostitution", "erotic",
    "nudity", "nude", "reproduction", "intercourse", "abortion",
    "penis", "vulva", "vagina", "testicle", "scrotum",
    # Drugs, alcohol, self-harm
    "cocaine", "heroin", "methamphetamine", "marijuana", "cannabis", "overdose",
    "addiction", "alcoholism", "tobacco", "cigarette", "self-harm", "illegal drug",
    # Profanity & hate speech categories
    "profanity", "obscenity", "slur", "hate speech", "white supremacy",
}

def is_topic_blocked(title_or_path, raw_html=""):
    """Returns True if the title, URL path, or Wikipedia categories match BLOCKED_TERMS."""
    haystack = urllib.parse.unquote(title_or_path or "").replace("_", " ").lower()
    for term in BLOCKED_TERMS:
        if re.search(rf"\b{re.escape(term)}s?\b", haystack):
            return True

    # Also inspect Wikipedia category links at the bottom of the raw HTML
    if raw_html:
        cats = re.findall(r"Category:([^\"'<>]+)", raw_html, flags=re.IGNORECASE)
        cat_text = " ".join(urllib.parse.unquote(c).replace("_", " ").lower() for c in cats)
        for term in BLOCKED_TERMS:
            if re.search(rf"\b{re.escape(term)}s?\b", cat_text):
                return True

    return False



# --- Global Runtime State ---
kiwix_proc = None
espeak_proc = None
zim_prefix = "wikipedia_en"  # e.g., "/wikipedia_en_simple_all_maxi_2024-06" when served by kiwix-serve

volume_idx = 0
nav_history = []   # List of {"path": ..., "title": ...}
nav_pos = -1       # Current index in nav_history; -1 means Home screen
current_category = None
category_page = 0

article_paragraphs = []   # List of {"text": str, "img_idx": int}
article_images = []       # List of {"src": str, "caption": str}
article_related_links = []  # Full list of non-blocked outgoing links for the Explore menu
explore_overlay = None
explore_photo_refs = []
current_img_idx = 0
active_photo_ref = None   # Keep single active ImageTk reference to save RAM
thumb_cache = {}          # Bounded LRU cache: (query_or_path, max_w, max_h) -> (PhotoImage, resolved_path)
MAX_THUMB_CACHE = 72

sentences_data = []       # List of {"idx": int, "para_idx": int, "text": str, "words": [...]}
current_sent_idx = -1
auto_stop_after_idx = -1
word_timer_id = None
poll_timer_id = None
hover_timer_id = None


# --- Kiwix Server Lifecycle & Cleanup ---
def find_zim_file():
    if ZIM_PATH and os.path.exists(ZIM_PATH):
        return ZIM_PATH
    matches = sorted(glob.glob(os.path.join(BASE_DIR, "*.zim")))
    for m in matches:
        if "simple" in os.path.basename(m).lower():
            return m
    return matches[0] if matches else None


wav_end_time = 0.0

def update_read_button_ui(is_reading):
    if "read_again_btn" not in globals():
        return
    if is_reading:
        read_again_btn.config(text="Stop", bg="#e53935")
    else:
        read_again_btn.config(text="Read", bg="#ff9800")

def _spawn_tts(text, speed_wpm=140, amp=200):
    system = platform.system()
    if system == "Linux":
        for cmd in ("espeak-ng", "espeak"):
            if shutil.which(cmd):
                return subprocess.Popen(
                    [cmd, "-s", str(speed_wpm), "-p", "58", "-a", str(amp), text],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
    elif system == "Darwin":
        return subprocess.Popen(
            ["say", "-r", str(speed_wpm + 15), text],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    elif system == "Windows":
        safe_text = text.replace("'", "''")
        ps_rate = -3 if speed_wpm <= 110 else 0
        ps_vol = max(10, min(100, int(round(amp / 2.0))))
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {ps_rate}; "
            f"$s.Volume = {ps_vol}; "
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


def _is_speech_playing():
    if espeak_proc is not None:
        return espeak_proc.poll() is None
    return wav_end_time > time.monotonic()


def stop_speech():
    global espeak_proc, word_timer_id, poll_timer_id, current_sent_idx, wav_end_time
    cancel_hover_speech()
    cancel_word_timers()
    current_sent_idx = -1
    update_read_button_ui(False)
    if word_timer_id is not None:
        try:
            root.after_cancel(word_timer_id)
        except Exception:
            pass
        word_timer_id = None
    if poll_timer_id is not None:
        try:
            root.after_cancel(poll_timer_id)
        except Exception:
            pass
        poll_timer_id = None
    if espeak_proc is not None:
        try:
            if espeak_proc.poll() is None:
                espeak_proc.terminate()
                espeak_proc.wait(timeout=0.5)
        except Exception:
            try:
                espeak_proc.kill()
            except Exception:
                pass
        espeak_proc = None
    if wav_end_time > 0:
        wav_end_time = 0.0
        if platform.system() == "Windows":
            try:
                import winsound
                winsound.PlaySound(None, 0)
            except Exception:
                pass



def cleanup_processes():
    global kiwix_proc, zoom_overlay, zoom_photo_ref, explore_overlay, explore_photo_refs
    stop_speech()
    if explore_overlay is not None:
        try:
            if explore_overlay.winfo_exists():
                explore_overlay.destroy()
        except Exception:
            pass
        explore_overlay = None
        explore_photo_refs.clear()
    if zoom_overlay is not None:
        try:
            if zoom_overlay.winfo_exists():
                zoom_overlay.destroy()
        except Exception:
            pass
        zoom_overlay = None
        zoom_photo_ref = None
    if kiwix_proc is not None:
        try:
            if kiwix_proc.poll() is None:
                kiwix_proc.terminate()
                kiwix_proc.wait(timeout=1.5)
        except Exception:
            try:
                kiwix_proc.kill()
            except Exception:
                pass
        kiwix_proc = None



atexit.register(cleanup_processes)


def start_kiwix_server(zim_file):
    global kiwix_proc, zim_prefix
    cmd = ["kiwix-serve", "--address", KIWIX_HOST, "--port", str(KIWIX_PORT), zim_file]
    try:
        kiwix_proc = subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except FileNotFoundError:
        return False, "kiwix-serve was not found. Install kiwix-tools first."
    except Exception as e:
        return False, f"Could not launch kiwix-serve: {e}"

    # Poll localhost until kiwix-serve responds
    deadline = time.time() + 10.0
    while time.time() < deadline:
        if kiwix_proc.poll() is not None:
            return False, "kiwix-serve exited unexpectedly."
        try:
            with urllib.request.urlopen(KIWIX_BASE_URL + "/", timeout=0.6) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
                base_name = os.path.splitext(os.path.basename(zim_file))[0]
                prefix_candidates = []

                # Check links on the Kiwix library root page
                for m in re.finditer(r'href="(/[^"#?]+)"', html):
                    p = m.group(1)
                    if p.startswith("/viewer#"):
                        # Modern kiwix-serve uses /viewer#<zim_name>/... and serves content under /content/<zim_name>
                        vname = p.split("#", 1)[1].split("/", 1)[0]
                        if vname:
                            prefix_candidates.extend([f"/content/{vname}", f"/{vname}"])
                    else:
                        seg = "/" + p.strip("/").split("/")[0]
                        if seg not in ("/", "/skin", "/catch", "/search", "/suggest", "/catalog", "/viewer"):
                            prefix_candidates.append(seg)

                prefix_candidates.extend([
                    "/wikipedia_en",
                    "/content/wikipedia_en",
                    f"/{base_name}",
                    f"/content/{base_name}",
                ])

                # Pick the first prefix that actually serves a real article (e.g., Sun or Main_Page)
                seen = set()
                for cand in prefix_candidates:
                    if cand in seen:
                        continue
                    seen.add(cand)
                    for probe in ("Sun", "A/Sun", "Main_Page", "A/Main_Page"):
                        try:
                            with urllib.request.urlopen(f"{KIWIX_BASE_URL}{cand}/{probe}", timeout=0.5) as r2:
                                if r2.status == 200:
                                    zim_prefix = cand
                                    return True, "Ready"
                        except Exception:
                            pass

                zim_prefix = "/wikipedia_en"
                return True, "Ready"
        except Exception:
            time.sleep(0.2)

    return False, "Timed out waiting for kiwix-serve to start."


# --- Persistence (wiki_settings.json) ---
def save_settings():
    cur_article = None
    if 0 <= nav_pos < len(nav_history):
        cur_article = nav_history[nav_pos]
    data = {
        "volume_idx": volume_idx,
        "nav_history": nav_history[-25:],
        "nav_pos": min(nav_pos, 24),
        "current_article": cur_article,
    }
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


def load_settings():
    global volume_idx, nav_history, nav_pos
    if not os.path.exists(SETTINGS_FILE):
        return None
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        v = int(data.get("volume_idx", 0))
        volume_idx = v if 0 <= v < len(VOLUME_LEVELS) else 0
        nav_history = data.get("nav_history", [])
        nav_pos = int(data.get("nav_pos", -1))
        if not (0 <= nav_pos < len(nav_history)):
            nav_pos = -1
        return data.get("current_article")
    except Exception:
        return None


# --- HTML Article Parser (Extracts Clean Paragraphs, Images & Related Links) ---
class SimpleWikiParser(HTMLParser):
    SKIP_TAGS = {
        "script", "style", "table", "sup", "sub", "nav", "footer",
        "header", "aside", "noscript", "svg", "math"
    }
    SKIP_CLASSES = {
        "infobox", "navbox", "vertical-navbox", "metadata", "ambox",
        "mw-editsection", "reference", "reflist", "references",
        "toc", "hatnote", "dablink", "sistersitebox", "catlinks",
        "printfooter", "mw-jump-link", "nomobile", "noprint"
    }

    def __init__(self, base_article_url):
        super().__init__()
        self.base_url = base_article_url
        self.title = ""
        self.in_title_tag = False
        self.in_h1 = False
        self.skip_depth = 0
        self.in_table_depth = 0

        self.in_p = False
        self.cur_p_chunks = []
        self.in_li = False
        self.cur_li_chunks = []
        self.paragraphs = []       # list of {"text": str, "img_idx": int}
        self.images = []           # list of {"src": str, "caption": str}
        self.seen_img_srcs = set()

        self.in_caption = False
        self.caption_chunks = []

        self.links = []            # list of {"title": str, "href": str}
        self.seen_hrefs = set()
        self.cur_link_href = None
        self.cur_link_text = []

    def _has_skip_class(self, attrs_dict):
        cls_val = attrs_dict.get("class", "")
        if not cls_val:
            return False
        tokens = set(cls_val.split())
        return bool(tokens & self.SKIP_CLASSES)

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)

        if self.skip_depth > 0:
            self.skip_depth += 1
            return

        if tag == "table":
            self.in_table_depth += 1
            return

        if tag in self.SKIP_TAGS or (self.in_table_depth == 0 and self._has_skip_class(attrs_dict)):
            self.skip_depth = 1
            return

        if tag == "title":
            self.in_title_tag = True
        elif tag == "h1":
            self.in_h1 = True
            self.title = ""
        elif tag == "p":
            self.in_p = True
            self.cur_p_chunks = []
        elif tag == "li" and self.in_table_depth == 0:
            self.in_li = True
            self.cur_li_chunks = []
        elif tag == "figcaption":
            self.in_caption = True
            self.caption_chunks = []
        elif tag == "img":
            src = attrs_dict.get("src") or attrs_dict.get("data-src") or ""
            alt = attrs_dict.get("alt", "").strip()
            try:
                w = int(attrs_dict.get("width", "0"))
                h = int(attrs_dict.get("height", "0"))
            except ValueError:
                w, h = 0, 0

            # Also check pixel width encoded in filename (e.g., "220px-Lion.jpg")
            px_match = re.search(r"(?:^|/)(\d+)px-", src)
            if px_match and w == 0:
                w = int(px_match.group(1))
                if h == 0:
                    h = w

            # Prefer the largest URL in srcset (e.g., 2x or 1.5x) if present in the ZIM
            srcset = attrs_dict.get("srcset", "")
            if srcset:
                best_src = src
                best_mult = 1.0
                for entry in srcset.split(","):
                    parts = entry.strip().split()
                    if not parts:
                        continue
                    cand_url = parts[0]
                    mult = 1.0
                    if len(parts) > 1 and parts[1].endswith("x"):
                        try:
                            mult = float(parts[1][:-1])
                        except ValueError:
                            mult = 1.0
                    if mult > best_mult:
                        best_mult = mult
                        best_src = cand_url
                if best_src != src:
                    src = best_src
                    if w > 0:
                        w = int(w * best_mult)
                    if h > 0:
                        h = int(h * best_mult)

            # Ignore tiny UI icons, flags, maps, and speaker symbols
            if src and not src.startswith("data:") and (w == 0 or w >= 55) and (h == 0 or h >= 55):
                low = src.lower()
                if not any(bad in low for bad in ("icon", "logo", "ambox", "padlock", "loudspeaker", "edit-clear", "disambig", "flag_of")):
                    full_src = urllib.parse.urljoin(self.base_url, src)
                    if full_src not in self.seen_img_srcs:
                        self.seen_img_srcs.add(full_src)
                        self.images.append({"src": full_src, "caption": alt, "w": w, "h": h})

        elif tag == "a":
            href = attrs_dict.get("href", "")
            if href and not href.startswith(("#", "http://", "https://", "//")):
                full_href = urllib.parse.urljoin(self.base_url, href)
                parsed = urllib.parse.urlparse(full_href)
                leaf = parsed.path.split("/")[-1]
                # Keep internal ZIM article links (both legacy /A/ and modern /<zim>/<Title>)
                if (
                    parsed.netloc in ("", f"{KIWIX_HOST}:{KIWIX_PORT}")
                    and ":" not in leaf
                    and not leaf.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", ".gif", ".css", ".js"))
                    and "/I/" not in parsed.path
                    and "/_assets_/" not in parsed.path
                ):
                    self.cur_link_href = parsed.path
                    self.cur_link_text = []

    def handle_endtag(self, tag):
        if self.skip_depth > 0:
            self.skip_depth -= 1
            return

        if tag == "table" and self.in_table_depth > 0:
            self.in_table_depth -= 1
            return

        if tag == "title":
            self.in_title_tag = False
        elif tag == "h1":
            self.in_h1 = False
        elif tag == "p" and self.in_p:
            self.in_p = False
            raw_text = "".join(self.cur_p_chunks)
            clean = clean_wiki_text(raw_text)
            # Keep meaningful sentences/paragraphs
            if len(clean) >= 25 and any(c.isalpha() for c in clean):
                img_idx = max(0, len(self.images) - 1) if self.images else -1
                self.paragraphs.append({"text": clean, "img_idx": img_idx})
            self.cur_p_chunks = []
        elif tag == "li" and self.in_li:
            self.in_li = False
            raw_text = "".join(self.cur_li_chunks)
            clean = clean_wiki_text(raw_text)
            if len(clean) >= 4 and any(c.isalpha() for c in clean):
                if not clean.endswith((".", "!", "?")):
                    clean += "."
                img_idx = max(0, len(self.images) - 1) if self.images else -1
                self.paragraphs.append({"text": f"\u2022 {clean}", "img_idx": img_idx})
            self.cur_li_chunks = []
        elif tag == "figcaption" and self.in_caption:
            self.in_caption = False
            cap = clean_wiki_text("".join(self.caption_chunks))
            if cap and self.images:
                self.images[-1]["caption"] = cap
            self.caption_chunks = []
        elif tag == "a" and self.cur_link_href:
            label = clean_wiki_text("".join(self.cur_link_text))
            href = self.cur_link_href
            self.cur_link_href = None
            if (
                label
                and 2 <= len(label) <= 28
                and href not in self.seen_hrefs
                and label.lower() != self.title.lower()
            ):
                self.seen_hrefs.add(href)
                self.links.append({"title": label, "href": href})

    def handle_data(self, data):
        if self.skip_depth > 0 or self.in_table_depth > 0:
            return
        if self.in_h1:
            self.title += data
        elif self.in_title_tag and not self.title:
            self.title += data
        if self.in_p:
            self.cur_p_chunks.append(data)
        if self.in_li:
            self.cur_li_chunks.append(data)
        if self.in_caption:
            self.caption_chunks.append(data)
        if self.cur_link_href is not None:
            self.cur_link_text.append(data)


def filter_high_res_images(images, paragraphs, min_dim=140):
    """Drops small low-res thumbnails whenever larger images exist in the article."""
    if len(images) <= 1:
        return images, paragraphs

    has_large = any(
        (img.get("w", 0) == 0 or img.get("w", 0) >= min_dim)
        and (img.get("h", 0) == 0 or img.get("h", 0) >= min_dim)
        for img in images
    )
    if not has_large:
        return images, paragraphs

    kept_images = []
    old_to_new = {}
    for old_idx, img in enumerate(images):
        w = img.get("w", 0)
        h = img.get("h", 0)
        if (w == 0 or w >= min_dim) and (h == 0 or h >= min_dim):
            old_to_new[old_idx] = len(kept_images)
            kept_images.append(img)

    if not kept_images:
        return images, paragraphs

    # Remap paragraph image pointers to the closest kept high-res image
    for p in paragraphs:
        orig = p.get("img_idx", -1)
        if orig in old_to_new:
            p["img_idx"] = old_to_new[orig]
        elif orig >= 0:
            earlier = [old_to_new[i] for i in old_to_new if i <= orig]
            p["img_idx"] = earlier[-1] if earlier else 0

    return kept_images, paragraphs



def clean_wiki_text(text):
    text = re.sub(r"\[\s*\d+\s*\]", "", text)
    text = re.sub(r"\[\s*edit\s*\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[\s*citation needed\s*\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\(\s*listen\s*\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# --- Kiwix HTTP Helpers ---
def fetch_url_bytes(url_or_path, timeout=3.0):
    if url_or_path.startswith("http://") or url_or_path.startswith("https://"):
        url = url_or_path
    else:
        if not url_or_path.startswith("/"):
            url_or_path = "/" + url_or_path
        url = KIWIX_BASE_URL + url_or_path
    req = urllib.request.Request(url, headers={"User-Agent": "KidsWiki/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), resp.geturl()


def resolve_article_path(query):
    """Resolves a human title or path into a valid kiwix-serve URL path."""
    q = query.strip()
    if not q:
        return None

    # Direct ZIM path already supplied
    if q.startswith("/") and len(q) > 2:
        return q

    # Try exact, sentence-case ("International space station"), and title-case ("International Space Station")
    variants = []
    for variant in (q, q[0].upper() + q[1:], q.title()):
        slug = urllib.parse.quote(variant.replace(" ", "_"), safe="_()-'")
        if slug not in variants:
            variants.append(slug)

    for slug in variants:
        for cand in (
            f"{zim_prefix}/{slug}",
            f"{zim_prefix}/A/{slug}",
            f"/content{zim_prefix}/{slug}" if not zim_prefix.startswith("/content/") else "",
        ):
            if not cand:
                continue
            try:
                _, final_url = fetch_url_bytes(cand, timeout=1.2)
                return urllib.parse.urlparse(final_url).path
            except Exception:
                pass

    content_name = zim_prefix.strip("/").split("/")[-1]
    encoded_q = urllib.parse.quote(q)

    # 1. Query kiwix-serve /suggest JSON API (handles lowercase & partial multi-word queries)
    for suggest_url in (
        f"{KIWIX_BASE_URL}/suggest?content={urllib.parse.quote(content_name)}&term={encoded_q}",
        f"{KIWIX_BASE_URL}/suggest?term={encoded_q}",
    ):
        try:
            raw, _ = fetch_url_bytes(suggest_url, timeout=2.0)
            suggestions = json.loads(raw.decode("utf-8", errors="ignore"))
            for item in suggestions:
                raw_path = item.get("path") or item.get("value") or ""
                if not raw_path:
                    continue
                if raw_path.startswith("/"):
                    return raw_path
                # /suggest often returns relative paths like "International_Space_Station" or "A/..."
                cand = f"{zim_prefix}/{raw_path.lstrip('/')}"
                try:
                    _, final_url = fetch_url_bytes(cand, timeout=1.2)
                    return urllib.parse.urlparse(final_url).path
                except Exception:
                    pass
        except Exception:
            pass

    # 2. Fallback: full-text /search HTML results
    for search_url in (
        f"{KIWIX_BASE_URL}/search?content={urllib.parse.quote(content_name)}&pattern={encoded_q}",
        f"{KIWIX_BASE_URL}/search?pattern={encoded_q}",
    ):
        try:
            raw, _ = fetch_url_bytes(search_url, timeout=2.5)
            html = raw.decode("utf-8", errors="ignore")
            for href in re.findall(r'href="([^"#?]+)"', html):
                if href.startswith("/viewer#"):
                    target = "/" + href.split("#", 1)[1].lstrip("/")
                    return f"/content{target}" if zim_prefix.startswith("/content/") else target
                full = urllib.parse.urljoin(KIWIX_BASE_URL, href)
                p = urllib.parse.urlparse(full).path
                if (
                    f"/{content_name}/" in p
                    and not p.endswith("/")
                    and not any(p.startswith(skip) for skip in ("/skin", "/search", "/suggest", "/catalog"))
                ):
                    return p
        except Exception:
            pass

    return None



def decode_image_bytes(raw_bytes, max_w, max_h, upscale=False):
    if not HAS_PIL or not raw_bytes:
        return None
    try:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im = im.convert("RGB")
            w, h = im.size
            if w <= 0 or h <= 0:
                return None
            scale = min(max_w / w, max_h / h)
            if not upscale:
                scale = min(1.0, scale)
            new_w = max(1, int(round(w * scale)))
            new_h = max(1, int(round(h * scale)))
            if (new_w, new_h) != (w, h):
                resample = getattr(Image, "Resampling", Image).LANCZOS
                im = im.resize((new_w, new_h), resample)
            return ImageTk.PhotoImage(im)
    except Exception:
        return None



def fetch_article_lead_thumbnail(query_or_path, max_w=135, max_h=88):
    cache_key = (query_or_path, max_w, max_h)
    if cache_key in thumb_cache:
        val = thumb_cache.pop(cache_key)
        thumb_cache[cache_key] = val
        return val

    path = resolve_article_path(query_or_path)
    if not path:
        return None, None
    try:
        raw, final_url = fetch_url_bytes(path, timeout=2.0)
        parser = SimpleWikiParser(final_url)
        parser.feed(raw.decode("utf-8", errors="ignore"))
        best_images = sorted(
            parser.images, key=lambda im: im.get("w", 0), reverse=True
        )
        for img_info in best_images[:3]:
            img_bytes, _ = fetch_url_bytes(img_info["src"], timeout=2.0)
            tk_img = decode_image_bytes(img_bytes, max_w, max_h)
            if tk_img is not None:
                if len(thumb_cache) >= MAX_THUMB_CACHE:
                    thumb_cache.pop(next(iter(thumb_cache)))
                thumb_cache[cache_key] = (tk_img, path)
                return tk_img, path
        return None, path
    except Exception:
        return None, path



# --- Speech Synthesis & Synchronized Sentence/Word Highlighting ---
def speak_phrase(text, speed=140):
    """Speaks short UI prompts, topic names, or single words without modifying article highlights."""
    global espeak_proc
    stop_speech()
    amp = VOLUME_LEVELS[volume_idx]["amp"]
    if amp <= 0 or not text.strip():
        return
    try:
        espeak_proc = _spawn_tts(text.strip(), speed_wpm=speed, amp=amp)
    except Exception:
        espeak_proc = None


def schedule_hover_speech(label):
    global hover_timer_id
    is_reading_article = (
        current_sent_idx != -1
        and espeak_proc is not None
        and espeak_proc.poll() is None
    )
    if is_reading_article:
        return
    if hover_timer_id is not None:
        try:
            root.after_cancel(hover_timer_id)
        except Exception:
            pass
    hover_timer_id = root.after(180, lambda: speak_phrase(label))


def cancel_hover_speech():
    global hover_timer_id
    if hover_timer_id is not None:
        try:
            root.after_cancel(hover_timer_id)
        except Exception:
            pass
        hover_timer_id = None



def clear_read_highlights():
    article_text.tag_remove("active_sentence", "1.0", tk.END)
    article_text.tag_remove("active_word", "1.0", tk.END)


word_timer_ids = []

def cancel_word_timers():
    global word_timer_ids
    for tid in word_timer_ids:
        try:
            root.after_cancel(tid)
        except Exception:
            pass
    word_timer_ids.clear()

def highlight_word_at(sent_idx, w_start, w_end):
    if sent_idx != current_sent_idx:
        return
    article_text.tag_remove("active_word", "1.0", tk.END)
    article_text.tag_add("active_word", w_start, w_end)


def poll_sentence_completion(sent_idx):
    global poll_timer_id, current_sent_idx, wav_end_time
    if sent_idx != current_sent_idx:
        return
    if _is_speech_playing():
        poll_timer_id = root.after(120, lambda: poll_sentence_completion(sent_idx))
        return

    wav_end_time = 0.0
    article_text.tag_remove("active_word", "1.0", tk.END)
    next_idx = sent_idx + 1
    if next_idx <= auto_stop_after_idx and next_idx < len(sentences_data):
        read_sentence(next_idx, auto_stop_idx=auto_stop_after_idx)
    else:
        current_sent_idx = -1
        update_read_button_ui(False)


def prepare_speech_text(text):
    """Returns (spoken_text, kept_char_spans) with skipped parentheticals excluded."""
    skip_ranges = []

    for match in re.finditer(r"\(([^()]*)\)", text):
        inner = match.group(1)
        is_non_latin = bool(re.search(r"[^\x00-\u024F\s.,;:'\"\-–—/0-9()]", inner))
        is_etymology = bool(
            re.search(
                r"\b(?:from\s+(?:Greek|Latin|Old|Ancient|French|German)|lit\.|pronounced|IPA)\b",
                inner,
                flags=re.IGNORECASE,
            )
        )
        is_too_long = len(inner.split()) > 4

        if is_non_latin or is_etymology or is_too_long:
            skip_ranges.append((match.start(), match.end()))

    if not skip_ranges:
        return text, [(0, len(text))]

    kept_spans = []
    parts = []
    cursor = 0
    for s_start, s_end in skip_ranges:
        if cursor < s_start:
            kept_spans.append((cursor, s_start))
            parts.append(text[cursor:s_start])
        cursor = s_end
    if cursor < len(text):
        kept_spans.append((cursor, len(text)))
        parts.append(text[cursor:])

    cleaned = "".join(parts)
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned, kept_spans


def synthesize_timed_speech(speech_text, amp, num_display_words):
    """Renders WAV + exact per-word start timestamps (ms) using espeak-ng --pho."""
    cmd_base = ["espeak-ng", "-s", "140", "-p", "58", "-a", str(amp)]

    # 1. Measure exact per-word durations from espeak-ng phoneme timing output
    word_weights_ms = []
    try:
        pho_res = subprocess.run(
            cmd_base + ["-q", "--pho", speech_text],
            capture_output=True,
            text=True,
            timeout=2.0,
        )
        cur_word_ms = 0
        for line in pho_res.stdout.splitlines():
            stripped = line.strip()
            if not stripped:
                # Blank line in --pho output marks a word/clause boundary
                if cur_word_ms > 0:
                    word_weights_ms.append(cur_word_ms)
                    cur_word_ms = 0
                continue
            parts = stripped.split()
            if len(parts) >= 2 and parts[1].isdigit():
                dur = int(parts[1])
                if parts[0] == "_":
                    # Pause phoneme: attach to previous word if one exists
                    if word_weights_ms:
                        word_weights_ms[-1] += dur
                    else:
                        cur_word_ms += dur
                else:
                    cur_word_ms += dur
        if cur_word_ms > 0:
            word_weights_ms.append(cur_word_ms)
    except Exception:
        word_weights_ms = []

    # 2. Render the actual audio file to TEMP_SPEECH_WAV
    try:
        subprocess.run(
            cmd_base + ["-w", TEMP_SPEECH_WAV, speech_text],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3.0,
            check=True,
        )
        with wave.open(TEMP_SPEECH_WAV, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate() or 22050
            total_ms = max(300, int((frames / float(rate)) * 1000.0))
    except Exception:
        return None, [], max(600, int((num_display_words / 150.0) * 60000.0))

    # 3. Map phoneme word durations onto the visible spoken_word_spans
    if len(word_weights_ms) == num_display_words and sum(word_weights_ms) > 0:
        scale = total_ms / float(sum(word_weights_ms))
        scaled_durs = [max(60, int(round(w * scale))) for w in word_weights_ms]
    else:
        # Fallback: weight words by syllable/character length rather than flat average
        raw_words = speech_text.split()
        if len(raw_words) == num_display_words:
            weights = [max(2, len(re.sub(r"[^A-Za-z0-9]", "", w))) for w in raw_words]
        else:
            weights = [1] * max(1, num_display_words)
        scale = total_ms / float(sum(weights))
        scaled_durs = [max(60, int(round(w * scale))) for w in weights]

    start_times_ms = []
    elapsed = 0
    for d in scaled_durs:
        start_times_ms.append(elapsed)
        elapsed += d

    return TEMP_SPEECH_WAV, start_times_ms, total_ms



def read_sentence(sent_idx, auto_stop_idx=None):
    global current_sent_idx, auto_stop_after_idx, espeak_proc, poll_timer_id
    if not (0 <= sent_idx < len(sentences_data)):
        return

    stop_speech()
    cancel_word_timers()
    clear_read_highlights()

    current_sent_idx = sent_idx
    update_read_button_ui(True)
    if auto_stop_idx is not None:
        auto_stop_after_idx = auto_stop_idx

    s_info = sentences_data[sent_idx]
    article_text.tag_add("active_sentence", s_info["start"], s_info["end"])
    article_text.see(s_info["start"])

    # Sync illustration to the paragraph of the active sentence
    target_img = s_info["img_idx"]
    if 0 <= target_img < len(article_images) and target_img != current_img_idx:
        show_article_image(target_img)

    raw_text = s_info["text"]
    all_words = s_info["words"]
    speech_text, kept_spans = prepare_speech_text(raw_text)

    if not speech_text:
        speech_text = raw_text
        spoken_word_spans = all_words
    else:
        token_offsets = [m.start() for m in re.finditer(r"\S+", raw_text)]
        spoken_word_spans = []
        for idx, w_span in enumerate(all_words):
            if idx < len(token_offsets):
                c_pos = token_offsets[idx]
                if any(ks <= c_pos < ke for ks, ke in kept_spans):
                    spoken_word_spans.append(w_span)
        if not spoken_word_spans:
            spoken_word_spans = all_words

    num_spoken = max(1, len(spoken_word_spans))
    amp = VOLUME_LEVELS[volume_idx]["amp"]

    if amp > 0:
        if platform.system() == "Linux" and shutil.which("espeak-ng"):
            wav_path, start_times_ms, total_ms = synthesize_timed_speech(
                speech_text, amp, num_spoken
            )
            if wav_path and os.path.exists(wav_path):
                try:
                    espeak_proc = subprocess.Popen(
                        ["aplay", "-q", wav_path],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                except Exception:
                    espeak_proc = None

                for (w_s, w_e), delay_ms in zip(spoken_word_spans, start_times_ms):
                    tid = root.after(
                        delay_ms,
                        lambda s=sent_idx, a=w_s, b=w_e: highlight_word_at(s, a, b),
                    )
                    word_timer_ids.append(tid)

                poll_timer_id = root.after(120, lambda: poll_sentence_completion(sent_idx))
                return
        else:
            espeak_proc = _spawn_tts(speech_text, speed_wpm=140, amp=amp)

    # Cross-platform / Muted visual karaoke pacing weighted by word length
    weights = [max(2, len(re.sub(r"[^A-Za-z0-9]", "", w))) for w in speech_text.split()]
    if len(weights) != num_spoken:
        weights = [1] * num_spoken
    total_ms = max(600, int((num_spoken / 140.0) * 60000.0))
    scale = total_ms / float(sum(weights))
    elapsed = 0
    for (w_s, w_e), w_len in zip(spoken_word_spans, weights):
        tid = root.after(
            elapsed,
            lambda s=sent_idx, a=w_s, b=w_e: highlight_word_at(s, a, b),
        )
        word_timer_ids.append(tid)
        elapsed += max(80, int(round(w_len * scale)))

    if espeak_proc is not None:
        poll_timer_id = root.after(120, lambda: poll_sentence_completion(sent_idx))
    else:
        poll_timer_id = root.after(total_ms, lambda: poll_sentence_completion(sent_idx))





# --- UI Rendering: Article View, Right-Pane Image & Related Topics ---
def show_article_image(idx):
    global current_img_idx, active_photo_ref
    if not article_images:
        active_photo_ref = None
        img_label.config(image="", text="No picture for this page")
        img_caption.config(text="")
        img_counter.config(text="0 / 0")
        prev_img_btn.config(state=tk.DISABLED)
        next_img_btn.config(state=tk.DISABLED)
        return

    current_img_idx = max(0, min(idx, len(article_images) - 1))
    info = article_images[current_img_idx]

    img_counter.config(text=f"Picture {current_img_idx + 1} of {len(article_images)}")
    prev_img_btn.config(state=tk.NORMAL if current_img_idx > 0 else tk.DISABLED)
    next_img_btn.config(state=tk.NORMAL if current_img_idx < len(article_images) - 1 else tk.DISABLED)

    cap = info.get("caption") or current_article_title()
    img_caption.config(text=cap[:95])

    root.update_idletasks()
    box_w = max(200, img_label.winfo_width() - 6)
    box_h = max(150, img_label.winfo_height() - 6)

    try:
        raw_bytes, _ = fetch_url_bytes(info["src"], timeout=2.5)
        photo = decode_image_bytes(raw_bytes, max_w=box_w, max_h=box_h, upscale=True)
        if photo is not None:
            active_photo_ref = photo
            img_label.config(image=active_photo_ref, text="")
        else:
            active_photo_ref = None
            img_label.config(image="", text="(Picture unavailable)")
    except Exception:
        active_photo_ref = None
        img_label.config(image="", text="(Could not load picture)")


zoom_photo_ref = None
zoom_overlay = None


def open_image_zoom(event=None):
    global zoom_photo_ref, zoom_overlay
    if not article_images or not (0 <= current_img_idx < len(article_images)):
        return

    if zoom_overlay is not None and zoom_overlay.winfo_exists():
        zoom_overlay.destroy()
        zoom_overlay = None
        zoom_photo_ref = None
        return

    stop_speech()
    clear_read_highlights()

    info = article_images[current_img_idx]
    cap_text = (info.get("caption") or current_article_title() or "").strip()

    zoom_overlay = tk.Frame(root, bg=BG_DESKTOP)
    zoom_overlay.place(relx=0, rely=0, relwidth=1.0, relheight=1.0)
    zoom_overlay.lift()

    zoom_word_timer = None
    zoom_poll_timer = None
    zoom_proc = None

    def close_image_zoom(e=None):
        nonlocal zoom_word_timer, zoom_poll_timer, zoom_proc
        global zoom_photo_ref, zoom_overlay
        if zoom_word_timer is not None:
            try:
                root.after_cancel(zoom_word_timer)
            except Exception:
                pass
        if zoom_poll_timer is not None:
            try:
                root.after_cancel(zoom_poll_timer)
            except Exception:
                pass
        if zoom_proc is not None:
            try:
                if zoom_proc.poll() is None:
                    zoom_proc.terminate()
                    zoom_proc.wait(timeout=0.4)
            except Exception:
                try:
                    zoom_proc.kill()
                except Exception:
                    pass
        root.unbind("<Escape>")
        zoom_photo_ref = None
        if zoom_overlay is not None and zoom_overlay.winfo_exists():
            zoom_overlay.destroy()
        zoom_overlay = None

    root.bind("<Escape>", close_image_zoom)

    # Top bar with large Close Picture button
    z_top = tk.Frame(zoom_overlay, bg=BG_TOPBAR, pady=6)
    z_top.pack(fill=tk.X)

    tk.Label(
        z_top,
        text=f"{current_article_title()} ({current_img_idx + 1} of {len(article_images)})",
        font=("DejaVu Sans", 14, "bold"),
        bg=BG_TOPBAR,
        fg=FG_INK,
    ).pack(side=tk.LEFT, padx=14)

    tk.Button(
        z_top,
        text="Close Picture",
        command=close_image_zoom,
        font=("DejaVu Sans", 12, "bold"),
        bg="#e53935",
        fg="white",
        padx=14,
        pady=4,
        bd=0,
        cursor="hand2",
    ).pack(side=tk.RIGHT, padx=12)

    # Highlighted caption box packed at the bottom first so it always reserves its space
    z_cap_box = tk.Text(
        zoom_overlay,
        font=("DejaVu Sans", 18, "bold"),
        bg=BG_PAPER,
        fg=FG_INK,
        wrap=tk.WORD,
        height=2,
        padx=16,
        pady=8,
        borderwidth=0,
        highlightthickness=2,
        highlightbackground=BG_CARD_BORDER,
        cursor="hand2",
    )
    z_cap_box.pack(side=tk.BOTTOM, fill=tk.X, padx=14, pady=(4, 10))
    z_cap_box.tag_configure("active_sentence", background="#fff59d")
    z_cap_box.tag_configure("active_word", background="#ffb300", foreground="#000000")
    z_cap_box.tag_raise("active_word", "active_sentence")

    # Large picture frame fills the middle space
    z_pic_frame = tk.Frame(zoom_overlay, bg=BG_PAPER, padx=10, pady=8)
    z_pic_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=14, pady=(8, 4))

    z_img_lbl = tk.Label(z_pic_frame, bg="#f3ebd3", cursor="hand2")
    z_img_lbl.pack(fill=tk.BOTH, expand=True)
    z_img_lbl.bind("<Button-1>", close_image_zoom)

    root.update_idletasks()
    avail_w = max(400, z_img_lbl.winfo_width() - 8)
    avail_h = max(250, z_img_lbl.winfo_height() - 8)

    try:
        raw_bytes, _ = fetch_url_bytes(info["src"], timeout=2.5)
        photo = decode_image_bytes(raw_bytes, max_w=avail_w, max_h=avail_h, upscale=True)
        if photo is not None:
            zoom_photo_ref = photo
            z_img_lbl.config(image=zoom_photo_ref)
        else:
            z_img_lbl.config(text="(Picture unavailable)", font=("DejaVu Sans", 14))
    except Exception:
        z_img_lbl.config(text="(Could not load full picture)", font=("DejaVu Sans", 14))

    if not cap_text:
        z_cap_box.config(state=tk.DISABLED)
        return

    # Tokenize caption words for synchronized highlighting
    cap_words = []
    for tok in re.findall(r"\S+|\s+", cap_text):
        if tok.isspace():
            z_cap_box.insert("end-1c", tok)
        else:
            w_s = z_cap_box.index("end-1c")
            z_cap_box.insert("end-1c", tok)
            w_e = z_cap_box.index("end-1c")
            cap_words.append((w_s, w_e))
    z_cap_box.config(state=tk.DISABLED)

    def start_caption_read(e=None):
        nonlocal zoom_word_timer, zoom_poll_timer, zoom_proc
        if zoom_word_timer is not None:
            root.after_cancel(zoom_word_timer)
        if zoom_poll_timer is not None:
            root.after_cancel(zoom_poll_timer)
        if zoom_proc is not None and zoom_proc.poll() is None:
            try:
                zoom_proc.terminate()
            except Exception:
                pass

        if not z_cap_box.winfo_exists():
            return

        z_cap_box.tag_remove("active_sentence", "1.0", tk.END)
        z_cap_box.tag_remove("active_word", "1.0", tk.END)
        z_cap_box.tag_add("active_sentence", "1.0", "end-1c")

        num_w = max(1, len(cap_words))
        est_ms = max(600, int((num_w / 140.0) * 60000.0))
        ms_per_w = max(160, est_ms // num_w)

        def step_word(w_idx):
            nonlocal zoom_word_timer
            if not z_cap_box.winfo_exists():
                return
            z_cap_box.tag_remove("active_word", "1.0", tk.END)
            if w_idx < len(cap_words):
                z_cap_box.tag_add("active_word", cap_words[w_idx][0], cap_words[w_idx][1])
                if w_idx + 1 < len(cap_words):
                    zoom_word_timer = root.after(ms_per_w, lambda: step_word(w_idx + 1))

        def check_done():
            nonlocal zoom_poll_timer
            if not z_cap_box.winfo_exists():
                return
            if zoom_proc is not None and zoom_proc.poll() is None:
                zoom_poll_timer = root.after(120, check_done)
            else:
                z_cap_box.tag_remove("active_word", "1.0", tk.END)

        step_word(0)
        amp = VOLUME_LEVELS[volume_idx]["amp"]
        if amp > 0:
            try:
                zoom_proc = _spawn_tts(cap_text, speed_wpm=140, amp=amp)
                zoom_poll_timer = root.after(150, check_done)
            except Exception:
                zoom_poll_timer = root.after(est_ms, check_done)
        else:
            zoom_poll_timer = root.after(est_ms, check_done)

    # Tapping the caption replays it; opening the zoom starts reading immediately
    z_cap_box.bind("<Button-1>", start_caption_read)
    root.after(120, start_caption_read)




def render_related_cards(links):
    for child in related_grid.winfo_children():
        child.destroy()

    shown = 0
    for link in links:
        if shown >= 4:
            break
        if is_topic_blocked(link["title"]) or is_topic_blocked(link["href"]):
            continue
        thumb, resolved_path = fetch_article_lead_thumbnail(link["href"], max_w=82, max_h=52)
        if thumb is None or not resolved_path:
            continue

        col = shown % 2
        row = shown // 2

        card = tk.Button(
            related_grid,
            text=link["title"],
            image=thumb,
            compound=tk.TOP,
            font=("DejaVu Sans", 10, "bold"),
            bg="#fdf6e3",
            fg=FG_INK,
            activebackground="#ffe082",
            relief=tk.FLAT,
            bd=1,
            padx=4,
            pady=4,
            cursor="hand2",
            command=lambda p=resolved_path, t=link["title"]: navigate_to_article(p, t, speak_title=True),
        )
        card.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)
        card.bind("<Enter>", lambda e, t=link["title"]: schedule_hover_speech(t))
        card.bind("<Leave>", lambda e: cancel_hover_speech())
        shown += 1

    if shown == 0:
        tk.Label(
            related_grid,
            text="Tap Home to explore more topics!",
            font=("DejaVu Sans", 10),
            bg=BG_SUBBAR,
            fg=FG_MUTED,
        ).pack(expand=True, pady=12)


def open_explore_menu():
    global explore_overlay, explore_photo_refs
    if not article_related_links:
        speak_phrase("No more related topics here.")
        messagebox.showinfo("Explore", "No additional related topics found for this page.", parent=root)
        return

    if explore_overlay is not None and explore_overlay.winfo_exists():
        explore_overlay.destroy()
        explore_overlay = None
        explore_photo_refs.clear()
        return

    stop_speech()
    clear_read_highlights()

    explore_overlay = tk.Frame(root, bg=BG_DESKTOP)
    explore_overlay.place(relx=0, rely=0, relwidth=1.0, relheight=1.0)
    explore_overlay.lift()

    # Cap at 18 candidates (3 pages of 6 tiles) so paging stays snappy
    candidates = article_related_links[:18]
    state = {"page": 0}

    def close_explore(e=None):
        global explore_overlay
        cancel_hover_speech()
        root.unbind("<Escape>")
        explore_photo_refs.clear()
        if explore_overlay is not None and explore_overlay.winfo_exists():
            explore_overlay.destroy()
        explore_overlay = None

    root.bind("<Escape>", close_explore)

    # Top Header Bar
    e_top = tk.Frame(explore_overlay, bg=BG_TOPBAR, pady=6)
    e_top.pack(fill=tk.X)

    e_heading = tk.Label(
        e_top,
        text=f"More About {current_article_title()}:",
        font=("DejaVu Sans", 15, "bold"),
        bg=BG_TOPBAR,
        fg=FG_INK,
    )
    e_heading.pack(side=tk.LEFT, padx=14)

    e_close_btn = tk.Button(
        e_top,
        text="Back to Page",
        command=close_explore,
        font=("DejaVu Sans", 12, "bold"),
        bg="#e53935",
        fg="white",
        padx=14,
        pady=4,
        bd=0,
        cursor="hand2",
    )
    e_close_btn.pack(side=tk.RIGHT, padx=12)
    e_close_btn.bind("<Enter>", lambda e: schedule_hover_speech("Back to page"))
    e_close_btn.bind("<Leave>", lambda e: cancel_hover_speech())

    e_next_btn = tk.Button(
        e_top,
        text="More >",
        command=lambda: render_explore_page(state["page"] + 1),
        font=("DejaVu Sans", 12, "bold"),
        bg="#2196f3",
        fg="white",
        padx=12,
        pady=4,
        bd=0,
        cursor="hand2",
    )
    e_next_btn.bind("<Enter>", lambda e: schedule_hover_speech("More topics"))
    e_next_btn.bind("<Leave>", lambda e: cancel_hover_speech())

    e_prev_btn = tk.Button(
        e_top,
        text="< Back",
        command=lambda: render_explore_page(state["page"] - 1),
        font=("DejaVu Sans", 12, "bold"),
        bg="#2196f3",
        fg="white",
        padx=12,
        pady=4,
        bd=0,
        cursor="hand2",
    )
    e_prev_btn.bind("<Enter>", lambda e: schedule_hover_speech("Previous topics"))
    e_prev_btn.bind("<Leave>", lambda e: cancel_hover_speech())

    e_grid = tk.Frame(explore_overlay, bg=BG_CARD_BORDER, padx=12, pady=10)
    e_grid.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)

    def select_related_topic(path, title):
        close_explore()
        navigate_to_article(path, title, speak_title=True)

    def render_explore_page(page):
        cancel_hover_speech()
        explore_photo_refs.clear()
        for child in e_grid.winfo_children():
            child.destroy()

        e_prev_btn.pack_forget()
        e_next_btn.pack_forget()

        per_page = 6
        total_pages = max(1, (len(candidates) + per_page - 1) // per_page)
        state["page"] = max(0, min(page, total_pages - 1))
        start = state["page"] * per_page
        batch = candidates[start : start + per_page]

        e_heading.config(
            text=f"Explore Related Topics ({state['page'] + 1} of {total_pages}):"
        )
        if state["page"] < total_pages - 1:
            e_next_btn.pack(side=tk.RIGHT, padx=4)
        if state["page"] > 0:
            e_prev_btn.pack(side=tk.RIGHT, padx=4)

        for idx, link in enumerate(batch):
            r = idx // 3
            c = idx % 3
            thumb, resolved = fetch_article_lead_thumbnail(
                link["href"], max_w=150, max_h=95
            )
            if thumb is not None:
                explore_photo_refs.append(thumb)

            target_path = resolved or link["href"]
            label = link["title"]

            btn = tk.Button(
                e_grid,
                text=label,
                image=thumb if thumb else "",
                compound=tk.TOP if thumb else tk.NONE,
                font=("DejaVu Sans", 15, "bold"),
                bg=BG_PAPER,
                fg=FG_INK,
                activebackground="#ffe082",
                relief=tk.FLAT,
                bd=2,
                cursor="hand2",
                command=lambda p=target_path, t=label: select_related_topic(p, t),
            )
            btn.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)
            btn.bind("<Enter>", lambda e, t=label: schedule_hover_speech(t))
            btn.bind("<Leave>", lambda e: cancel_hover_speech())

        for r in range(2):
            e_grid.grid_rowconfigure(r, weight=1)
        for c in range(3):
            e_grid.grid_columnconfigure(c, weight=1)

    render_explore_page(0)



def split_into_sentences(paragraph_text):
    parts = re.split(r"(?<=[.!?])\s+", paragraph_text.strip())
    return [p.strip() for p in parts if p.strip()]


def populate_article_view(title, paragraphs, images, links):
    global article_paragraphs, article_images, article_related_links
    global sentences_data, current_sent_idx

    stop_speech()
    article_paragraphs = paragraphs
    article_images = images
    article_related_links = [
        lk for lk in links
        if not is_topic_blocked(lk["title"]) and not is_topic_blocked(lk["href"])
    ]
    sentences_data = []
    current_sent_idx = -1

    article_title_lbl.config(text=title)
    article_text.config(state=tk.NORMAL)
    article_text.delete("1.0", tk.END)

    for tag_name in list(article_text.tag_names()):
        if tag_name.startswith("sent_"):
            article_text.tag_delete(tag_name)

    sent_counter = 0
    for p_idx, p_info in enumerate(paragraphs):
        p_sentences = split_into_sentences(p_info["text"])
        for s_idx_in_p, s_text in enumerate(p_sentences):
            s_start = article_text.index("end-1c")
            words_spans = []

            # Tokenize words and whitespace so every word gets exact tk.Text indices
            tokens = re.findall(r"\S+|\s+", s_text)
            for tok in tokens:
                if tok.isspace():
                    article_text.insert("end-1c", tok)
                else:
                    w_start = article_text.index("end-1c")
                    article_text.insert("end-1c", tok)
                    w_end = article_text.index("end-1c")
                    words_spans.append((w_start, w_end))

            s_end = article_text.index("end-1c")
            tag_id = f"sent_{sent_counter}"
            article_text.tag_add(tag_id, s_start, s_end)
            article_text.tag_bind(
                tag_id,
                "<Button-1>",
                lambda e, idx=sent_counter: read_sentence(idx, auto_stop_idx=idx),
            )

            sentences_data.append(
                {
                    "idx": sent_counter,
                    "para_idx": p_idx,
                    "img_idx": p_info["img_idx"],
                    "text": s_text,
                    "start": s_start,
                    "end": s_end,
                    "words": words_spans,
                }
            )
            sent_counter += 1

            if s_idx_in_p < len(p_sentences) - 1:
                article_text.insert("end-1c", " ")

        article_text.insert("end-1c", "\n\n")

    article_text.config(state=tk.DISABLED)
    article_text.yview_moveto(0.0)

    # Show first image and related picture links
    show_article_image(0)
    root.update_idletasks()
    render_related_cards(links)

    # Automatically read up to the first 3 sentences, stopping at the end of paragraph 1
    if sentences_data:
        first_para_indices = [
            s["idx"] for s in sentences_data if s["para_idx"] == 0
        ]
        if first_para_indices:
            stop_at = min(2, first_para_indices[-1])
            root.after(200, lambda: read_sentence(0, auto_stop_idx=stop_at))



# --- Navigation & Home Topic Tree ---
def current_article_title():
    if 0 <= nav_pos < len(nav_history):
        return nav_history[nav_pos]["title"]
    return ""


def update_nav_buttons():
    back_btn.config(state=tk.NORMAL if nav_pos > 0 else tk.DISABLED)
    fwd_btn.config(state=tk.NORMAL if nav_pos < len(nav_history) - 1 else tk.DISABLED)


def switch_to_home_view():
    article_split.pack_forget()
    home_frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)


def switch_to_article_view():
    home_frame.pack_forget()
    article_split.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)


def render_topic_grid(category=None, page=0):
    global current_category, category_page
    stop_speech()
    current_category = category

    for child in topic_grid_container.winfo_children():
        child.destroy()

    grid_prev_btn.pack_forget()
    grid_next_btn.pack_forget()
    home_back_cat_btn.pack_forget()

    per_page = 6

    if category is None:
        total_pages = max(1, (len(TOPIC_TREE) + per_page - 1) // per_page)
        category_page = max(0, min(page, total_pages - 1))
        start = category_page * per_page
        page_cats = TOPIC_TREE[start : start + per_page]

        home_heading.config(text=f"Pick a Topic (Page {category_page + 1} of {total_pages}):")
        if category_page < total_pages - 1:
            grid_next_btn.pack(side=tk.RIGHT, padx=6)
            grid_next_btn.bind("<Enter>", lambda e: schedule_hover_speech("More topics"))
            grid_next_btn.bind("<Leave>", lambda e: cancel_hover_speech())
        if category_page > 0:
            grid_prev_btn.pack(side=tk.RIGHT, padx=4)
            grid_prev_btn.bind("<Enter>", lambda e: schedule_hover_speech("Previous topics"))
            grid_prev_btn.bind("<Leave>", lambda e: cancel_hover_speech())

        for idx, cat in enumerate(page_cats):
            r = idx // 3
            c = idx % 3
            thumb, _ = fetch_article_lead_thumbnail(cat["query"], max_w=150, max_h=95)

            btn = tk.Button(
                topic_grid_container,
                text=cat["title"],
                image=thumb if thumb else "",
                compound=tk.TOP if thumb else tk.NONE,
                font=("DejaVu Sans", 16, "bold"),
                bg=cat["color"],
                fg="white",
                activebackground="#2b2b2b",
                activeforeground="white",
                relief=tk.FLAT,
                bd=0,
                cursor="hand2",
                command=lambda c_obj=cat: (
                    speak_phrase(c_obj["title"]),
                    render_topic_grid(c_obj, page=0),
                ),
            )
            btn.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)
            btn.bind("<Enter>", lambda e, t=cat["title"]: schedule_hover_speech(t))
            btn.bind("<Leave>", lambda e: cancel_hover_speech())
    else:
        items = category["items"]
        total_pages = max(1, (len(items) + per_page - 1) // per_page)
        category_page = max(0, min(page, total_pages - 1))
        start = category_page * per_page
        page_items = items[start : start + per_page]

        home_heading.config(text=f"{category['title']} (Page {category_page + 1} of {total_pages}):")
        home_back_cat_btn.pack(side=tk.RIGHT, padx=6)
        home_back_cat_btn.bind("<Enter>", lambda e: schedule_hover_speech("All topics"))
        home_back_cat_btn.bind("<Leave>", lambda e: cancel_hover_speech())

        if category_page < total_pages - 1:
            grid_next_btn.pack(side=tk.RIGHT, padx=4)
            grid_next_btn.bind("<Enter>", lambda e: schedule_hover_speech("More pictures"))
            grid_next_btn.bind("<Leave>", lambda e: cancel_hover_speech())
        if category_page > 0:
            grid_prev_btn.pack(side=tk.RIGHT, padx=4)
            grid_prev_btn.bind("<Enter>", lambda e: schedule_hover_speech("Previous pictures"))
            grid_prev_btn.bind("<Leave>", lambda e: cancel_hover_speech())

        for idx, (label, query) in enumerate(page_items):
            r = idx // 3
            c = idx % 3
            thumb, resolved = fetch_article_lead_thumbnail(query, max_w=150, max_h=95)

            btn = tk.Button(
                topic_grid_container,
                text=label,
                image=thumb if thumb else "",
                compound=tk.TOP if thumb else tk.NONE,
                font=("DejaVu Sans", 15, "bold"),
                bg=BG_PAPER,
                fg=FG_INK,
                activebackground="#ffe082",
                relief=tk.FLAT,
                bd=2,
                cursor="hand2",
                command=lambda p=resolved or query, t=label: navigate_to_article(
                    p, t, speak_title=True
                ),
            )
            btn.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)
            btn.bind("<Enter>", lambda e, t=label: schedule_hover_speech(t))
            btn.bind("<Leave>", lambda e: cancel_hover_speech())

    for r in range(2):
        topic_grid_container.grid_rowconfigure(r, weight=1)
    for c in range(3):
        topic_grid_container.grid_columnconfigure(c, weight=1)



def go_home():
    global nav_pos
    stop_speech()
    if explore_overlay is not None and explore_overlay.winfo_exists():
        explore_overlay.destroy()
    switch_to_home_view()
    render_topic_grid(None)
    update_nav_buttons()


def navigate_to_article(path_or_query, display_title=None, push_history=True, speak_title=False):
    global nav_history, nav_pos

    path = resolve_article_path(path_or_query)
    if not path:
        messagebox.showinfo("Not Found", f"Could not find an article for '{path_or_query}'.", parent=root)
        return

    if is_topic_blocked(path_or_query) or is_topic_blocked(path):
        speak_phrase("Let's pick another topic.")
        messagebox.showinfo("Kid Safe Mode", "That topic is hidden. Let's pick another one!", parent=root)
        return

    if explore_overlay is not None and explore_overlay.winfo_exists():
        explore_overlay.destroy()

    try:
        raw, final_url = fetch_url_bytes(path, timeout=3.5)
        html_str = raw.decode("utf-8", errors="ignore")
        if is_topic_blocked(final_url, html_str):
            speak_phrase("Let's pick another topic.")
            messagebox.showinfo("Kid Safe Mode", "That topic is hidden. Let's pick another one!", parent=root)
            return
        parser = SimpleWikiParser(final_url)
        parser.feed(html_str)
        parser.images, parser.paragraphs = filter_high_res_images(parser.images, parser.paragraphs)
    except Exception as e:
        messagebox.showerror("Load Error", f"Could not open article: {e}", parent=root)
        return

    clean_title = clean_wiki_text(parser.title) or display_title or path.split("/")[-1].replace("_", " ")
    clean_title = re.sub(r"\s*-\s*Simple English Wikipedia.*$", "", clean_title, flags=re.IGNORECASE)

    if push_history:
        # Trim forward stack if navigating after Back
        if nav_pos < len(nav_history) - 1:
            nav_history = nav_history[: nav_pos + 1]
        if not nav_history or nav_history[-1]["path"] != path:
            nav_history.append({"path": path, "title": clean_title})
            nav_pos = len(nav_history) - 1

    update_nav_buttons()
    save_settings()
    switch_to_article_view()

    if speak_title:
        speak_phrase(clean_title)
        root.after(700, lambda: populate_article_view(clean_title, parser.paragraphs, parser.images, parser.links))
    else:
        populate_article_view(clean_title, parser.paragraphs, parser.images, parser.links)


def go_back():
    global nav_pos
    if nav_pos > 0:
        nav_pos -= 1
        entry = nav_history[nav_pos]
        navigate_to_article(entry["path"], entry["title"], push_history=False)


def go_forward():
    global nav_pos
    if nav_pos < len(nav_history) - 1:
        nav_pos += 1
        entry = nav_history[nav_pos]
        navigate_to_article(entry["path"], entry["title"], push_history=False)


def on_adult_search(event=None):
    query = search_entry.get().strip()
    if not query:
        return
    search_entry.delete(0, tk.END)
    article_text.focus_set()
    navigate_to_article(query, display_title=query, push_history=True)


def cycle_volume():
    global volume_idx
    volume_idx = (volume_idx + 1) % len(VOLUME_LEVELS)
    apply_volume_ui()
    save_settings()
    if VOLUME_LEVELS[volume_idx]["amp"] > 0:
        speak_phrase("Hello")
    else:
        stop_speech()


def apply_volume_ui():
    lvl = VOLUME_LEVELS[volume_idx]
    vol_btn.config(text=lvl["label"], bg=lvl["bg"])

def toggle_read_stop():
    if current_sent_idx != -1:
        stop_speech()
        clear_read_highlights()
    elif sentences_data:
        stop_at = min(
            2,
            max((s["idx"] for s in sentences_data if s["para_idx"] == 0), default=0),
        )
        read_sentence(0, auto_stop_idx=stop_at)

def on_article_right_click(event):
    """Right-clicking any word inside an article speaks that word slowly to help decoding."""
    try:
        idx = article_text.index(f"@{event.x},{event.y}")
        line_num, col = map(int, idx.split("."))
        line_txt = article_text.get(f"{line_num}.0", f"{line_num}.end")
        if not line_txt:
            return
        for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)?", line_txt):
            if m.start() <= col <= m.end():
                clicked_word = m.group(0)
                if len(clicked_word) >= 1:
                    clear_read_highlights()
                    article_text.tag_add(
                        "active_word",
                        f"{line_num}.{m.start()}",
                        f"{line_num}.{m.end()}",
                    )
                    speak_phrase(clicked_word, speed=105)
                return
    except Exception:
        pass


def on_quit():
    save_settings()
    cleanup_processes()
    root.destroy()


# --- Main Window Setup (1024x600 Fullscreen) ---
root = tk.Tk()
root.title("Kids Wiki Reader")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg=BG_DESKTOP)
root.protocol("WM_DELETE_WINDOW", on_quit)

# Top Navigation & Adult Search Bar
top_bar = tk.Frame(root, bg=BG_TOPBAR, pady=6)
top_bar.pack(fill=tk.X)

btn_cfg = {
    "font": ("DejaVu Sans", 11, "bold"),
    "fg": "white",
    "padx": 10,
    "pady": 4,
    "bd": 0,
    "cursor": "hand2",
    "takefocus": 0,
}

home_btn = tk.Button(
    top_bar,
    text="\u2302 Home",
    command=go_home,
    font=("DejaVu Sans", 14, "bold"),
    bg="#ff9800",
    fg="white",
    activebackground="#e65100",
    activeforeground="white",
    padx=14,
    pady=4,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
home_btn.pack(side=tk.LEFT, padx=(8, 8))
home_btn.bind("<Enter>", lambda e: schedule_hover_speech("Home"))
home_btn.bind("<Leave>", lambda e: cancel_hover_speech())

back_btn = tk.Button(top_bar, text="< Back", command=go_back, bg="#2196f3", state=tk.DISABLED, **btn_cfg)
back_btn.pack(side=tk.LEFT, padx=4)

fwd_btn = tk.Button(top_bar, text="Next >", command=go_forward, bg="#2196f3", state=tk.DISABLED, **btn_cfg)
fwd_btn.pack(side=tk.LEFT, padx=4)

# Adult Search Entry
search_frame = tk.Frame(top_bar, bg=BG_TOPBAR)
search_frame.pack(side=tk.LEFT, expand=True, padx=8)

tk.Label(
    search_frame, text="Find:", font=("DejaVu Sans", 10, "bold"), bg=BG_TOPBAR, fg=FG_MUTED
).pack(side=tk.LEFT, padx=(0, 4))

search_entry = tk.Entry(
    search_frame,
    font=("DejaVu Sans", 12),
    bg=BG_PAPER,
    fg=FG_INK,
    width=18,
    relief=tk.FLAT,
    bd=2,
)
search_entry.pack(side=tk.LEFT, ipady=3)
search_entry.bind("<Return>", on_adult_search)

go_btn = tk.Button(search_frame, text="Go", command=on_adult_search, bg="#607d8b", **btn_cfg)
go_btn.pack(side=tk.LEFT, padx=(4, 0))

# Right Controls: Volume Toggle & Quit
quit_btn = tk.Button(top_bar, text="Quit", command=on_quit, bg="#e53935", **btn_cfg)
quit_btn.pack(side=tk.RIGHT, padx=(4, 8))

vol_btn = tk.Button(top_bar, text="Vol: LOUD", command=cycle_volume, bg="#4caf50", **btn_cfg)
vol_btn.pack(side=tk.RIGHT, padx=4)

# --- View 1: 2-Level Visual Topic Home Screen ---
home_frame = tk.Frame(root, bg=BG_CARD_BORDER, padx=12, pady=10)

home_header = tk.Frame(home_frame, bg=BG_CARD_BORDER)
home_header.pack(fill=tk.X, pady=(0, 6))

home_heading = tk.Label(
    home_header,
    text="Pick a Topic to Explore:",
    font=("DejaVu Sans", 16, "bold"),
    bg=BG_CARD_BORDER,
    fg=FG_INK,
)
home_heading.pack(side=tk.LEFT, padx=8)

home_back_cat_btn = tk.Button(
    home_header,
    text="All Topics",
    command=lambda: render_topic_grid(None),
    font=("DejaVu Sans", 11, "bold"),
    bg="#8d826c",
    fg="white",
    padx=12,
    pady=4,
    bd=0,
    cursor="hand2",
)

grid_next_btn = tk.Button(
    home_header,
    text="More >",
    command=lambda: render_topic_grid(current_category, category_page + 1),
    font=("DejaVu Sans", 11, "bold"),
    bg="#2196f3",
    fg="white",
    padx=12,
    pady=4,
    bd=0,
    cursor="hand2",
)

grid_prev_btn = tk.Button(
    home_header,
    text="< Back",
    command=lambda: render_topic_grid(current_category, category_page - 1),
    font=("DejaVu Sans", 11, "bold"),
    bg="#2196f3",
    fg="white",
    padx=12,
    pady=4,
    bd=0,
    cursor="hand2",
)

topic_grid_container = tk.Frame(home_frame, bg=BG_CARD_BORDER)
topic_grid_container.pack(fill=tk.BOTH, expand=True)

# --- View 2: Split-Screen Article Reader (58% Left Text / 42% Right Picture & Links) ---
article_split = tk.Frame(root, bg=BG_DESKTOP)

# Left Pane (~58% width -> ~576px on 1024px screen)
left_pane = tk.Frame(article_split, bg=BG_CARD_BORDER, padx=8, pady=8, width=576)
left_pane.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
left_pane.pack_propagate(False)

title_bar = tk.Frame(left_pane, bg=BG_PAPER, padx=14, pady=8)
title_bar.pack(fill=tk.X)

article_title_lbl = tk.Label(
    title_bar,
    text="",
    font=("DejaVu Sans", 19, "bold"),
    bg=BG_PAPER,
    fg=FG_INK,
    anchor="w",
    justify=tk.LEFT,
    wraplength=420,
)
article_title_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

read_again_btn = tk.Button(
    title_bar,
    text="Read",
    command=toggle_read_stop,
    font=("DejaVu Sans", 11, "bold"),
    bg="#ff9800",
    fg="white",
    padx=10,
    pady=4,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
read_again_btn.pack(side=tk.RIGHT)

explore_footer = tk.Frame(left_pane, bg=BG_SUBBAR, padx=10, pady=6)
explore_footer.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))

explore_btn = tk.Button(
    explore_footer,
    text="Explore More Topics",
    command=open_explore_menu,
    font=("DejaVu Sans", 13, "bold"),
    bg="#4caf50",
    fg="white",
    activebackground="#2e7d32",
    activeforeground="white",
    padx=16,
    pady=5,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
explore_btn.pack(fill=tk.X)
explore_btn.bind("<Enter>", lambda e: schedule_hover_speech("Explore more topics"))
explore_btn.bind("<Leave>", lambda e: cancel_hover_speech())

text_container = tk.Frame(left_pane, bg=BG_PAPER)
text_container.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

text_scroll = tk.Scrollbar(text_container, width=18)
text_scroll.pack(side=tk.RIGHT, fill=tk.Y)

reader_font = tkfont.Font(family="DejaVu Sans", size=18)
article_text = tk.Text(
    text_container,
    font=reader_font,
    bg=BG_PAPER,
    fg=FG_INK,
    wrap=tk.WORD,
    padx=16,
    pady=10,
    spacing1=4,
    spacing2=6,
    spacing3=10,
    borderwidth=0,
    highlightthickness=0,
    cursor="hand2",
    yscrollcommand=text_scroll.set,
    state=tk.DISABLED,
)
article_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
text_scroll.config(command=article_text.yview)
article_text.bind("<Button-3>", on_article_right_click)

# Highlighting Tags: Soft Yellow Sentence + Bright Gold Active Word
article_text.tag_configure("active_sentence", background="#fff59d")
article_text.tag_configure("active_word", background="#ffb300", foreground="#000000")
article_text.tag_raise("active_word", "active_sentence")

# Right Pane (~42% width -> ~414px on 1024px screen)
right_pane = tk.Frame(article_split, bg=BG_CARD_BORDER, padx=8, pady=8, width=414)
right_pane.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(6, 0))
right_pane.pack_propagate(False)

# Upper Right: Paragraph-Synced Illustration + Prev/Next Controls
pic_card = tk.Frame(right_pane, bg=BG_PAPER, padx=8, pady=8)
pic_card.pack(fill=tk.BOTH, expand=True)

img_label = tk.Label(
    pic_card,
    text="Loading picture...",
    font=("DejaVu Sans", 11),
    bg="#f3ebd3",
    fg=FG_MUTED,
    cursor="hand2",
)
img_label.pack(fill=tk.BOTH, expand=True)
img_label.bind("<Button-1>", open_image_zoom)

img_caption = tk.Label(
    pic_card,
    text="",
    font=("DejaVu Sans", 10, "italic"),
    bg=BG_PAPER,
    fg=FG_MUTED,
    wraplength=375,
    justify=tk.CENTER,
)
img_caption.pack(fill=tk.X, pady=(4, 4))

img_nav_bar = tk.Frame(pic_card, bg=BG_PAPER)
img_nav_bar.pack(fill=tk.X)

prev_img_btn = tk.Button(
    img_nav_bar,
    text="< Prev Pic",
    command=lambda: show_article_image(current_img_idx - 1),
    font=("DejaVu Sans", 10, "bold"),
    bg="#8d826c",
    fg="white",
    padx=8,
    pady=2,
    bd=0,
    cursor="hand2",
)
prev_img_btn.pack(side=tk.LEFT)

img_counter = tk.Label(
    img_nav_bar, text="0 / 0", font=("DejaVu Sans", 10, "bold"), bg=BG_PAPER, fg=FG_MUTED
)
img_counter.pack(side=tk.LEFT, expand=True)

next_img_btn = tk.Button(
    img_nav_bar,
    text="Next Pic >",
    command=lambda: show_article_image(current_img_idx + 1),
    font=("DejaVu Sans", 10, "bold"),
    bg="#8d826c",
    fg="white",
    padx=8,
    pady=2,
    bd=0,
    cursor="hand2",
)
next_img_btn.pack(side=tk.RIGHT)

# Lower Right: Related Article Picture Cards
related_box = tk.Frame(right_pane, bg=BG_SUBBAR, padx=6, pady=6, height=185)
related_box.pack(fill=tk.X, pady=(8, 0))
related_box.pack_propagate(False)

tk.Label(
    related_box,
    text="Explore Related Pictures:",
    font=("DejaVu Sans", 10, "bold"),
    bg=BG_SUBBAR,
    fg=FG_MUTED,
    anchor="w",
).pack(fill=tk.X, padx=4, pady=(0, 2))

related_grid = tk.Frame(related_box, bg=BG_SUBBAR)
related_grid.pack(fill=tk.BOTH, expand=True)
related_grid.grid_rowconfigure(0, weight=1)
related_grid.grid_rowconfigure(1, weight=1)
related_grid.grid_columnconfigure(0, weight=1)
related_grid.grid_columnconfigure(1, weight=1)


# --- Startup Boot Sequence ---
def boot_app():
    saved_article = load_settings()
    apply_volume_ui()

    zim_file = find_zim_file()
    if not zim_file:
        messagebox.showerror(
            "Missing ZIM File",
            f"No .zim file found in:\n{BASE_DIR}\n\nPlace your Simple English Wikipedia .zim file there and restart.",
            parent=root,
        )
        return

    ok, msg = start_kiwix_server(zim_file)
    if not ok:
        messagebox.showerror("Kiwix Startup Error", msg, parent=root)
        return

    if saved_article and saved_article.get("path"):
        update_nav_buttons()
        navigate_to_article(
            saved_article["path"],
            saved_article.get("title"),
            push_history=False,
        )
    else:
        go_home()


root.after(100, boot_app)
root.mainloop()
