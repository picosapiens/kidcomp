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
from tkinter import messagebox
import tkinter.font as tkfont
import urllib.request
import urllib.parse
import urllib.error
from html.parser import HTMLParser
import difflib
import subprocess
import platform
import random
import shutil
import atexit
import time
import glob
import json
import io
import os
import re
import html

# --- Configuration ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ZIM_PATH = ""  # Optional explicit path; leave blank to auto-detect *wiktionary*.zim in BASE_DIR
SETTINGS_FILE = os.path.join(BASE_DIR, "dict_settings.json")

KIWIX_HOST = "127.0.0.1"
KIWIX_PORT = 8766  # Separate port from kidswiki.py (8765) so both can coexist
KIWIX_BASE_URL = f"http://{KIWIX_HOST}:{KIWIX_PORT}"

# Warm Paper & Wood Palette (matching kidswiki.py & Kid Typewriter)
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

# Starter Words Shown Before Typing (and Used to Seed Phonetic Vocabulary)
STARTER_WORDS = [
    "adventure", "airplane", "alligator", "amazing", "animal", "apple",
    "astronaut", "autumn", "balloon", "banana", "bicycle", "butterfly",
    "caterpillar", "castle", "cloud", "compass", "curious", "dinosaur",
    "dolphin", "dragonfly", "earth", "elephant", "engine", "explore",
    "feather", "firefly", "forest", "fossil", "friend", "galaxy",
    "gentle", "giraffe", "glacier", "guitar", "hammer", "happy",
    "helicopter", "hibernation", "horizon", "island", "jellyfish", "journey",
    "kangaroo", "kindness", "kitchen", "ladybug", "lantern", "library",
    "lighthouse", "lightning", "lion", "magnet", "mammoth", "microscope",
    "mountain", "mushroom", "mystery", "nature", "neptune", "ocean",
    "octopus", "origami", "owl", "penguin", "piano", "planet",
    "puzzle", "pyramid", "rainbow", "river", "robot", "rocket",
    "sailboat", "saturn", "science", "seahorse", "shadow", "shark",
    "skeleton", "snowflake", "spaceship", "spider", "squirrel", "starfish",
    "submarine", "sunflower", "telescope", "thunder", "tiger", "tornado",
    "tractor", "train", "treasure", "triceratops", "turtle", "umbrella",
    "universe", "valley", "volcano", "walrus", "waterfall", "whale",
    "whisper", "windmill", "wonder", "zebra",
]

BLOCKED_TERMS = {
    "murder", "homicide", "suicide", "torture", "terrorism", "terrorist",
    "weapon", "firearm", "genocide", "crime", "criminal", "prison",
    "sexual", "sexuality", "pornography", "prostitution", "erotic",
    "nudity", "nude", "intercourse", "abortion", "penis", "vulva",
    "vagina", "testicle", "scrotum", "cocaine", "heroin", "methamphetamine",
    "marijuana", "cannabis", "overdose", "addiction", "alcoholism",
    "tobacco", "cigarette", "self-harm", "profanity", "obscenity",
    "slur", "hate speech",
}

# --- Global Runtime State ---
kiwix_proc = None
espeak_proc = None
zim_prefix = "/wiktionary_en-simple"

volume_idx = 0
nav_history = []   # List of {"path": ..., "word": ...}
nav_pos = -1

vocab_words = []          # Sorted lowercase words for prefix/fuzzy lookup
soundex_index = {}        # Soundex code -> list of lowercase words
word_set = set()          # Fast membership check

sentences_data = []       # List of {"idx": int, "text": str, "start": str, "end": str, "words": [...]}
current_sent_idx = -1
auto_stop_after_idx = -1
word_timer_ids = []
poll_timer_id = None
hover_timer_id = None
search_debounce_id = None


def is_word_blocked(word_or_path):
    haystack = urllib.parse.unquote(word_or_path or "").replace("_", " ").lower()
    for term in BLOCKED_TERMS:
        if re.search(rf"\b{re.escape(term)}s?\b", haystack):
            return True
    return False


# --- Phonetic (Soundex) & Fuzzy Vocabulary Index ---
def compute_soundex(word):
    """Standard American Soundex code for phonetic matching (e.g., 'elefant' -> E415)."""
    w = re.sub(r"[^a-zA-Z]", "", word).upper()
    if not w:
        return ""
    first = w[0]
    mapping = {
        "B": "1", "F": "1", "P": "1", "V": "1",
        "C": "2", "G": "2", "J": "2", "K": "2", "Q": "2", "S": "2", "X": "2", "Z": "2",
        "D": "3", "T": "3",
        "L": "4",
        "M": "5", "N": "5",
        "R": "6",
    }
    encoded = [first]
    prev_code = mapping.get(first, "")
    for ch in w[1:]:
        code = mapping.get(ch, "")
        if code and code != prev_code:
            encoded.append(code)
        if ch not in ("H", "W"):
            prev_code = code
        if len(encoded) == 4:
            break
    return "".join(encoded).ljust(4, "0")


VOCAB_CACHE_FILE = os.path.join(BASE_DIR, "vocab_cache.json")

def build_local_vocabulary():
    """Loads starter words + /usr/share/dict/words into RAM, caching to disk for instant startup."""
    global vocab_words, soundex_index, word_set

    if os.path.exists(VOCAB_CACHE_FILE):
        try:
            with open(VOCAB_CACHE_FILE, "r", encoding="utf-8") as f:
                cached = json.load(f)
            vocab_words = cached["words"]
            soundex_index = cached["soundex"]
            word_set = set(vocab_words)
            return
        except Exception:
            pass

    collected = set(w.lower() for w in STARTER_WORDS)
    for dpath in ("/usr/share/dict/words", "/usr/share/dict/american-english"):
        if os.path.exists(dpath):
            try:
                with open(dpath, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        w = line.strip()
                        if (
                            w.isalpha()
                            and w.islower()
                            and 2 <= len(w) <= 18
                            and not is_word_blocked(w)
                        ):
                            collected.add(w)
                break
            except Exception:
                pass

    vocab_words = sorted(collected)
    word_set = collected
    s_idx = {}
    for w in vocab_words:
        code = compute_soundex(w)
        if code:
            s_idx.setdefault(code, []).append(w)
    soundex_index = s_idx

    try:
        with open(VOCAB_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump({"words": vocab_words, "soundex": soundex_index}, f)
    except Exception:
        pass


# --- Kiwix Server Lifecycle & Cleanup ---
def find_wiktionary_zim():
    if ZIM_PATH and os.path.exists(ZIM_PATH):
        return ZIM_PATH
    matches = sorted(glob.glob(os.path.join(BASE_DIR, "*.zim")))
    for m in matches:
        name = os.path.basename(m).lower()
        if "wiktionary" in name and "simple" in name:
            return m
    for m in matches:
        if "wiktionary" in os.path.basename(m).lower():
            return m
    return None


def cancel_word_timers():
    global word_timer_ids
    for tid in word_timer_ids:
        try:
            root.after_cancel(tid)
        except Exception:
            pass
    word_timer_ids.clear()


def cancel_hover_speech():
    global hover_timer_id
    if hover_timer_id is not None:
        try:
            root.after_cancel(hover_timer_id)
        except Exception:
            pass
        hover_timer_id = None


def update_read_button_ui(is_reading):
    if "read_def_btn" not in globals():
        return
    if is_reading:
        read_def_btn.config(text="Stop", bg="#e53935")
    else:
        read_def_btn.config(text="Read", bg="#ff9800")


def stop_speech():
    global espeak_proc, poll_timer_id, current_sent_idx
    cancel_hover_speech()
    cancel_word_timers()
    current_sent_idx = -1
    update_read_button_ui(False)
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


def cleanup_processes():
    global kiwix_proc
    stop_speech()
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

    deadline = time.time() + 10.0
    while time.time() < deadline:
        if kiwix_proc.poll() is not None:
            return False, "kiwix-serve exited unexpectedly."
        try:
            with urllib.request.urlopen(KIWIX_BASE_URL + "/", timeout=0.6) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
                base_name = os.path.splitext(os.path.basename(zim_file))[0]
                prefix_candidates = []

                for m in re.finditer(r'href="(/[^"#?]+)"', html):
                    p = m.group(1)
                    if p.startswith("/viewer#"):
                        vname = p.split("#", 1)[1].split("/", 1)[0]
                        if vname:
                            prefix_candidates.extend([f"/content/{vname}", f"/{vname}"])
                    else:
                        seg = "/" + p.strip("/").split("/")[0]
                        if seg not in ("/", "/skin", "/catch", "/search", "/suggest", "/catalog", "/viewer"):
                            prefix_candidates.append(seg)

                prefix_candidates.extend([
                    "/wiktionary_en-simple",
                    "/content/wiktionary_en-simple",
                    "/wiktionary_en",
                    "/content/wiktionary_en",
                    f"/{base_name}",
                    f"/content/{base_name}",
                ])

                seen = set()
                for cand in prefix_candidates:
                    if cand in seen:
                        continue
                    seen.add(cand)
                    for probe in ("apple", "A/apple", "water", "A/water", "Main_Page", "A/Main_Page"):
                        try:
                            with urllib.request.urlopen(f"{KIWIX_BASE_URL}{cand}/{probe}", timeout=0.5) as r2:
                                if r2.status == 200:
                                    zim_prefix = cand
                                    return True, "Ready"
                        except Exception:
                            pass

                zim_prefix = "/wiktionary_en-simple"
                return True, "Ready"
        except Exception:
            time.sleep(0.05)

    return False, "Timed out waiting for kiwix-serve to start."


# --- Persistence (dict_settings.json) ---
def save_settings():
    cur_entry = nav_history[nav_pos] if 0 <= nav_pos < len(nav_history) else None
    data = {
        "volume_idx": volume_idx,
        "nav_history": nav_history[-25:],
        "nav_pos": min(nav_pos, 24),
        "current_entry": cur_entry,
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
        return data.get("current_entry")
    except Exception:
        return None


# --- Kiwix HTTP & Candidate Suggestion Helpers ---
def fetch_url_bytes(url_or_path, timeout=2.5):
    if url_or_path.startswith("http://") or url_or_path.startswith("https://"):
        url = url_or_path
    else:
        if not url_or_path.startswith("/"):
            url_or_path = "/" + url_or_path
        url = KIWIX_BASE_URL + url_or_path
    req = urllib.request.Request(url, headers={"User-Agent": "KidsDict/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), resp.geturl()


def query_kiwix_suggestions(prefix, limit=8):
    """Queries kiwix-serve /suggest API for live exact-prefix Wiktionary entries."""
    q = prefix.strip()
    if not q:
        return []
    content_name = zim_prefix.strip("/").split("/")[-1]
    encoded_q = urllib.parse.quote(q)
    results = []
    seen = set()

    for suggest_url in (
        f"{KIWIX_BASE_URL}/suggest?content={urllib.parse.quote(content_name)}&term={encoded_q}",
        f"{KIWIX_BASE_URL}/suggest?term={encoded_q}",
    ):
        try:
            raw, _ = fetch_url_bytes(suggest_url, timeout=1.2)
            items = json.loads(raw.decode("utf-8", errors="ignore"))
            for item in items:
                raw_label = (item.get("label") or item.get("value") or "").strip()
                unescaped = html.unescape(raw_label)
                label = re.sub(r"<[^>]+>", "", unescaped).strip()
                raw_path = (item.get("path") or "").strip()
                if (
                    not label
                    or ":" in label
                    or "containing '" in label.lower()
                    or raw_path.startswith("/search")
                    or is_word_blocked(label)
                ):
                    continue
                low = label.lower()
                if low in seen:
                    continue
                seen.add(low)
                if raw_path:
                    full_path = raw_path if raw_path.startswith("/") else f"{zim_prefix}/{raw_path.lstrip('/')}"
                else:
                    slug = urllib.parse.quote(label.replace(" ", "_"), safe="_()-'")
                    full_path = f"{zim_prefix}/{slug}"
                results.append({"word": label, "path": full_path, "source": "exact"})
                if len(results) >= limit:
                    return results
            if results:
                return results
        except Exception:
            pass
    return results


def get_hybrid_candidates(typed_text, max_candidates=8):
    """Combines Kiwix prefix matches with local phonetic (Soundex) & fuzzy spelling guesses."""
    q = typed_text.strip()
    if not q:
        sample = random.sample(STARTER_WORDS, min(max_candidates, len(STARTER_WORDS)))
        return [
            {"word": w, "path": f"{zim_prefix}/{w}", "source": "starter"}
            for w in sample
        ]

    candidates = query_kiwix_suggestions(q, limit=max_candidates)
    seen_lower = {c["word"].lower() for c in candidates}

    if len(candidates) >= max_candidates:
        return candidates[:max_candidates]

    q_low = q.lower()

    # 1. Local prefix matches (in case kiwix /suggest missed capitalization variants)
    for w in vocab_words:
        if w.startswith(q_low) and w not in seen_lower:
            seen_lower.add(w)
            candidates.append({"word": w, "path": f"{zim_prefix}/{w}", "source": "prefix"})
            if len(candidates) >= max_candidates:
                return candidates

    # 2. Phonetic (Soundex) matches — rescues spellings like "elefant", "dolfin", "fantom"
    if len(q_low) >= 2:
        q_code = compute_soundex(q_low)
        phonetic_pool = soundex_index.get(q_code, [])
        if phonetic_pool:
            # Rank phonetic neighbors by edit similarity to what the child typed
            ranked_phonetic = difflib.get_close_matches(
                q_low, phonetic_pool, n=max_candidates, cutoff=0.45
            )
            for w in ranked_phonetic:
                if w not in seen_lower:
                    seen_lower.add(w)
                    candidates.append({"word": w, "path": f"{zim_prefix}/{w}", "source": "phonetic"})
                    if len(candidates) >= max_candidates:
                        return candidates

    # 3. General fuzzy edit-distance matches across the local vocabulary
    if len(q_low) >= 2 and len(candidates) < max_candidates:
        fuzzy_matches = difflib.get_close_matches(
            q_low, vocab_words, n=max_candidates * 2, cutoff=0.62
        )
        for w in fuzzy_matches:
            if w not in seen_lower:
                seen_lower.add(w)
                candidates.append({"word": w, "path": f"{zim_prefix}/{w}", "source": "fuzzy"})
                if len(candidates) >= max_candidates:
                    break

    return candidates[:max_candidates]


def resolve_word_path(word_or_path):
    q = word_or_path.strip()
    if not q:
        return None
    if q.startswith("/") and len(q) > 2:
        return q

    variants = []
    for v in (q, q.lower(), q[0].upper() + q[1:]):
        slug = urllib.parse.quote(v.replace(" ", "_"), safe="_()-'")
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

    # Fallback to /suggest top result
    sugg = query_kiwix_suggestions(q, limit=1)
    if sugg:
        return sugg[0]["path"]
    return None


# --- Simple English Wiktionary HTML Parser ---
class SimpleWiktionaryParser(HTMLParser):
    SKIP_TAGS = {
        "script", "style", "table", "sup", "sub", "nav", "footer",
        "header", "aside", "noscript", "svg", "math", "img"
    }
    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"
    }
    SKIP_CLASSES = {
        "mw-editsection", "reference", "reflist", "references", "toc",
        "catlinks", "printfooter", "mw-jump-link", "sister-wikipedia",
        "audiotable", "inflection-table", "NavFrame", "noprint",
        "vector-header", "vector-main-menu", "vector-page-toolbar",
        "mw-footer", "mw-indicators"
    }
    POS_HEADINGS = {
        "noun", "verb", "adjective", "adverb", "pronoun",
        "preposition", "conjunction", "interjection", "determiner", "article"
    }
    STOP_HEADINGS = {
        "translations", "references", "further reading", "external links",
        "french", "spanish", "german", "italian", "portuguese", "russian",
        "japanese", "chinese", "korean", "arabic", "latin", "greek"
    }
    GRAMMAR_TERMS = {
        "transitive", "intransitive", "countable", "uncountable",
        "singular", "plural", "informal", "formal", "slang",
        "figurative", "literary", "archaic", "obsolete", "rare",
        "dated", "idiomatic", "colloquial", "dialect", "american",
        "british", "australian", "canadian", "received pronunciation",
        "general american", "ipa", "sampa", "enpr", "noun", "verb",
        "adjective", "adverb", "pronoun", "preposition", "conjunction",
        "interjection", "determiner", "article", "participle",
        "present participle", "past participle", "simple past",
        "third-person singular", "comparative", "superlative"
    }

    def __init__(self, base_url):
        super().__init__()
        self.base_url = base_url
        self.headword = ""
        self.in_h1 = False
        self.in_title = False
        self.skip_depth = 0

        self.in_parsoid_section = False
        self.section_depth = 0

        self.in_heading = False
        self.cur_heading = []
        self.current_pos = ""
        self.stopped = False

        self.list_stack = []
        self.in_p = False
        self.cur_p_chunks = []
        self.in_li = False
        self.cur_li_tag = ""
        self.cur_li_chunks = []

        self.entries = []          # list of {"pos": str, "text": str, "kind": "def"|"example"|"note"}
        self.related_words = []    # list of {"word": str, "href": str}
        self.priority_related = [] # links from Synonyms / Related words sections
        self.in_related_section = False
        self.seen_related = set()
        self.cur_link_href = None
        self.cur_link_text = []

    def _has_skip_class(self, attrs_dict):
        cls_val = attrs_dict.get("class", "")
        if not cls_val:
            return False
        return bool(set(cls_val.split()) & self.SKIP_CLASSES)

    def _record_candidate_line(self, raw_text, is_example=False, allow_pos_header=False):
        if self.stopped:
            return
        clean = clean_dict_text(raw_text)
        if not clean:
            return

        low = re.sub(r"[^a-z\s]", "", clean.lower()).strip()
        if allow_pos_header and low in self.POS_HEADINGS:
            self.current_pos = low.capitalize()
            return

        # Skip IPA, SAMPA, rhymes, hyphenation, and standalone phonetic brackets
        if (
            "IPA" in clean
            or "SAMPA" in clean
            or "enPR:" in clean
            or "Rhymes:" in clean
            or "Hyphenation:" in clean
            or bool(re.match(r"^\([A-Za-z\s,.-]+\)\s*(?:/[^/]+/|\[[^\]]+\])", clean))
            or bool(re.match(r"^(?:/[^/]+/|\[[^\]]+\])[.,;]?$", clean))
        ):
            return

        # Skip etymology/morphology formulas ("compute + -er", "com + puter") and inline thesaurus lines
        if (
            "+" in clean
            or re.match(
                r"^(?:From|Borrowed from|Derived from|Synonyms?|Antonyms?|Hyponyms?|Hypernyms?|Related words?|Derived terms?)\b\s*:?",
                clean,
                flags=re.IGNORECASE,
            )
        ):
            return

        # Strip leading manual numbering ("1. ") and grammar tags like "(transitive)" or "(countable)"
        clean = re.sub(r"^\d+\.\s*", "", clean)
        clean = re.sub(
            r"^\(\s*(?:transitive|intransitive|countable|uncountable|singular|plural|informal|formal|slang|figurative|literary|archaic|obsolete|usually\s+\w+|\s|&|,|or)+\)\s*",
            "",
            clean,
            flags=re.IGNORECASE,
        )
        if len(clean) < 8 or not any(c.isalpha() for c in clean):
            return

        if re.match(r"^(?:Singular|Plural|Present|Past|Comparative|Superlative)\b", clean) and len(clean.split()) <= 6:
            return
        if re.search(r"\b(?:third-person singular|simple past|past participle|present participle)\b", clean, flags=re.IGNORECASE):
            return

        if not clean.endswith((".", "!", "?")):
            clean += "."

        if clean.lower().startswith("example:"):
            is_example = True
            clean = re.sub(r"^example:\s*", "", clean, flags=re.IGNORECASE)

        self.entries.append(
            {
                "pos": self.current_pos or "Meaning",
                "text": clean,
                "kind": "example" if is_example else "def",
            }
        )

    def _flush_p(self):
        if self.in_p:
            self.in_p = False
            self._record_candidate_line("".join(self.cur_p_chunks), is_example=False, allow_pos_header=True)
            self.cur_p_chunks = []

    def _flush_li(self):
        if self.in_li:
            self.in_li = False
            if "ol" in self.list_stack or self.cur_li_tag == "dd":
                raw_joined = "".join(self.cur_li_chunks)
                clean_preview = clean_dict_text(raw_joined)
                active_pos = self.current_pos or "Meaning"
                has_def_for_pos = any(
                    e["pos"] == active_pos and e["kind"] == "def" for e in self.entries
                )
                looks_like_def = bool(
                    re.match(r"^(?:A|An|The|Someone|Something|To)\b", clean_preview)
                )
                is_nested = (
                    (len(self.list_stack) >= 2 or self.cur_li_tag == "dd")
                    and has_def_for_pos
                    and not looks_like_def
                )
                self._record_candidate_line(
                    raw_joined, is_example=is_nested, allow_pos_header=False
                )
            self.cur_li_chunks = []


    def close(self):
        self._flush_p()
        self._flush_li()
        super().close()

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if self.skip_depth > 0:
            if tag not in self.VOID_TAGS:
                self.skip_depth += 1
            return

        if tag == "section" and "data-mw-section-id" in attrs_dict:
            self._flush_p()
            self._flush_li()
            self.in_parsoid_section = True
            self.section_depth += 1
            return

        if tag == "h1":
            self._flush_p()
            self.in_h1 = True
            self.headword = ""
            return
        if tag == "title":
            self.in_title = True
            return

        # Ignore all Vector 2022 menus/sidebars outside Parsoid content <section> blocks
        if not self.in_parsoid_section:
            return

        if tag in self.SKIP_TAGS or self._has_skip_class(attrs_dict):
            self._flush_p()
            self.skip_depth = 1
            return

        if tag in ("h2", "h3", "h4"):
            self._flush_p()
            self._flush_li()
            self.in_heading = True
            self.cur_heading = []
        elif tag in ("ol", "ul"):
            self._flush_p()
            self.list_stack.append(tag)
        elif tag in ("li", "dd"):
            self._flush_p()
            self._flush_li()
            self.in_li = True
            self.cur_li_tag = tag
            self.cur_li_chunks = []
        elif tag == "p":
            self._flush_p()
            self.in_p = True
            self.cur_p_chunks = []
        elif tag == "a":
            href = attrs_dict.get("href", "")
            if href and not href.startswith(("#", "http://", "https://", "//")):
                full_href = urllib.parse.urljoin(self.base_url, href)
                parsed = urllib.parse.urlparse(full_href)
                leaf = parsed.path.split("/")[-1]
                if (
                    parsed.netloc in ("", f"{KIWIX_HOST}:{KIWIX_PORT}")
                    and ":" not in leaf
                    and "/I/" not in parsed.path
                    and "/_assets_/" not in parsed.path
                ):
                    self.cur_link_href = parsed.path
                    self.cur_link_text = []

    def handle_endtag(self, tag):
        if self.skip_depth > 0:
            self.skip_depth -= 1
            return

        if tag == "h1":
            self.in_h1 = False
            return
        if tag == "title":
            self.in_title = False
            return

        if tag == "section" and self.section_depth > 0:
            self._flush_p()
            self._flush_li()
            self.section_depth -= 1
            if self.section_depth == 0:
                self.in_parsoid_section = False
            return

        if not self.in_parsoid_section:
            return
        elif tag in ("h2", "h3", "h4") and self.in_heading:
            self.in_heading = False
            h_text = clean_dict_text("".join(self.cur_heading))
            low = re.sub(r"[^a-z\s]", "", h_text.lower()).strip()
            self.in_related_section = low in (
                "synonyms", "antonyms", "related words", "related terms", "see also"
            )
            if low in self.STOP_HEADINGS:
                self.stopped = True
            else:
                for pos_word in self.POS_HEADINGS:
                    if low == pos_word or low.startswith(pos_word + " "):
                        self.current_pos = pos_word.capitalize()
                        break
            self.cur_heading = []
        elif tag in ("ol", "ul") and self.list_stack:
            self._flush_li()
            self.list_stack.pop()
        elif tag in ("li", "dd"):
            self._flush_li()
        elif tag == "p":
            self._flush_p()
        elif tag == "a" and self.cur_link_href:
            label = clean_dict_text("".join(self.cur_link_text))
            href = self.cur_link_href
            self.cur_link_href = None
            low = label.lower()
            if (
                label
                and label.isalpha()
                and 3 <= len(label) <= 18
                and low not in self.seen_related
                and low not in self.GRAMMAR_TERMS
                and low != self.headword.strip().lower()
                and not is_word_blocked(label)
            ):
                self.seen_related.add(low)
                entry = {"word": label, "href": href}
                if self.in_related_section:
                    self.priority_related.append(entry)
                else:
                    self.related_words.append(entry)


    def handle_data(self, data):
        if self.skip_depth > 0:
            return
        if self.in_h1:
            self.headword += data
            return
        if self.in_title and not self.headword:
            self.headword += data
            return
        if not self.in_parsoid_section:
            return
        if self.in_heading:
            self.cur_heading.append(data)
        if self.in_li:
            self.cur_li_chunks.append(data)
        if self.in_p:
            self.cur_p_chunks.append(data)
        if self.cur_link_href is not None:
            self.cur_link_text.append(data)



def clean_dict_text(text):
    text = re.sub(r"\[\s*\d+\s*\]", "", text)
    text = re.sub(r"\[\s*edit\s*\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    return text


# --- In-Memory Timed Speech Synthesis & Karaoke Highlighting (Zero Disk Writes) ---
def _spawn_tts(text, speed_wpm=135, amp=200):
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
        ps_rate = -3 if speed_wpm <= 105 else 0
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


def speak_phrase(text, speed=135):
    """Speaks candidate words or headwords without touching definition highlights."""
    global espeak_proc
    stop_speech()
    amp = VOLUME_LEVELS[volume_idx]["amp"]
    if amp <= 0 or not text.strip():
        return
    try:
        espeak_proc = _spawn_tts(text.strip(), speed_wpm=speed, amp=amp)
    except Exception:
        espeak_proc = None


def schedule_hover_speech(word_text):
    global hover_timer_id
    is_reading_def = (
        current_sent_idx != -1
        and espeak_proc is not None
        and espeak_proc.poll() is None
    )
    if is_reading_def:
        return
    cancel_hover_speech()
    hover_timer_id = root.after(180, lambda: speak_phrase(word_text))


def prepare_speech_text(text):
    """Strips IPA pronunciations and non-Latin etymologies while tracking kept spans."""
    skip_ranges = []
    for match in re.finditer(r"(\([^()]*\)|/[^/\s]+/)", text):
        inner = match.group(1)
        is_ipa_or_non_latin = bool(re.search(r"[^\x00-\u024F\s.,;:'\"\-–—/0-9()]", inner))
        is_slash_ipa = inner.startswith("/") and inner.endswith("/") and len(inner) > 2
        is_etymology = bool(
            re.search(
                r"\b(?:from\s+(?:Greek|Latin|Old|Ancient|French|German)|lit\.|pronounced|IPA)\b",
                inner,
                flags=re.IGNORECASE,
            )
        )
        if is_ipa_or_non_latin or is_slash_ipa or is_etymology or len(inner.split()) > 5:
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

def clear_read_highlights():
    def_text.tag_remove("active_sentence", "1.0", tk.END)
    def_text.tag_remove("active_word", "1.0", tk.END)


def highlight_word_at(sent_idx, w_start, w_end):
    if sent_idx != current_sent_idx:
        return
    def_text.tag_remove("active_word", "1.0", tk.END)
    def_text.tag_add("active_word", w_start, w_end)


def poll_sentence_completion(sent_idx):
    global poll_timer_id, current_sent_idx
    if sent_idx != current_sent_idx:
        return
    if espeak_proc is not None and espeak_proc.poll() is None:
        poll_timer_id = root.after(120, lambda: poll_sentence_completion(sent_idx))
        return

    def_text.tag_remove("active_word", "1.0", tk.END)
    next_idx = sent_idx + 1
    if next_idx <= auto_stop_after_idx and next_idx < len(sentences_data):
        read_sentence(next_idx, auto_stop_idx=auto_stop_after_idx)
    else:
        current_sent_idx = -1
        update_read_button_ui(False)


def read_sentence(sent_idx, auto_stop_idx=None):
    global current_sent_idx, auto_stop_after_idx, espeak_proc, poll_timer_id
    if not (0 <= sent_idx < len(sentences_data)):
        return

    stop_speech()
    clear_read_highlights()

    current_sent_idx = sent_idx
    update_read_button_ui(True)
    if auto_stop_idx is not None:
        auto_stop_after_idx = auto_stop_idx

    s_info = sentences_data[sent_idx]
    def_text.tag_add("active_sentence", s_info["start"], s_info["end"])
    def_text.see(s_info["start"])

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

    # Weight word durations by character length so longer words stay highlighted proportionally
    raw_words = speech_text.split()
    if len(raw_words) == num_spoken:
        weights = [max(3, len(re.sub(r"[^A-Za-z0-9]", "", w))) for w in raw_words]
    else:
        weights = [4] * num_spoken

    est_total_ms = max(600, int((num_spoken / 160.0) * 60000.0))
    scale = est_total_ms / float(sum(weights))

    elapsed = 0
    for (w_s, w_e), w_len in zip(spoken_word_spans, weights):
        tid = root.after(
            elapsed,
            lambda s=sent_idx, a=w_s, b=w_e: highlight_word_at(s, a, b),
        )
        word_timer_ids.append(tid)
        elapsed += max(110, int(round(w_len * scale)))

    if amp > 0:
        try:
            espeak_proc = _spawn_tts(speech_text, speed_wpm=140, amp=amp)
            if espeak_proc is not None:
                poll_timer_id = root.after(120, lambda: poll_sentence_completion(sent_idx))
            else:
                poll_timer_id = root.after(est_total_ms, lambda: poll_sentence_completion(sent_idx))
        except Exception:
            espeak_proc = None
            poll_timer_id = root.after(est_total_ms, lambda: poll_sentence_completion(sent_idx))
    else:
        poll_timer_id = root.after(est_total_ms, lambda: poll_sentence_completion(sent_idx))


# --- UI Rendering: Live Candidate Guesses & Definition Reader ---
def refresh_candidate_buttons(typed_text=""):
    for child in cand_grid.winfo_children():
        child.destroy()

    matches = get_hybrid_candidates(typed_text, max_candidates=8)
    if not matches:
        tk.Label(
            cand_grid,
            text="Keep typing letters to see word guesses!",
            font=("DejaVu Sans", 13),
            bg=BG_SUBBAR,
            fg=FG_MUTED,
        ).pack(expand=True)
        return

    for idx, item in enumerate(matches):
        r = idx // 2
        c = idx % 2
        word_lbl = item["word"]
        src = item["source"]

        # Exact/prefix matches use warm paper; phonetic/fuzzy guesses use soft sky tint
        bg_col = BG_PAPER if src in ("exact", "prefix", "starter") else "#e3f2fd"

        btn = tk.Button(
            cand_grid,
            text=word_lbl,
            font=("DejaVu Sans", 15, "bold"),
            bg=bg_col,
            fg=FG_INK,
            activebackground="#ffe082",
            relief=tk.FLAT,
            bd=2,
            padx=6,
            pady=6,
            wraplength=175,
            cursor="hand2",
            takefocus=0,
            command=lambda p=item["path"], w=word_lbl: select_candidate_word(p, w),
        )
        btn.grid(row=r, column=c, sticky="nsew", padx=5, pady=5)
        btn.bind("<Enter>", lambda e, w=word_lbl: schedule_hover_speech(w))
        btn.bind("<Leave>", lambda e: cancel_hover_speech())

    for r in range(4):
        cand_grid.grid_rowconfigure(r, weight=1, uniform="cand_row")
    for c in range(2):
        cand_grid.grid_columnconfigure(c, weight=1, uniform="cand_col")


def select_candidate_word(path_or_word, display_word):
    cancel_hover_speech()
    open_word_definition(path_or_word, display_word, push_history=True, speak_headword=True)


def split_into_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def render_related_word_pills(related_list):
    for child in related_strip.winfo_children():
        child.destroy()

    shown = 0
    for item in related_list:
        if shown >= 5:
            break
        w = item["word"]
        btn = tk.Button(
            related_strip,
            text=w,
            font=("DejaVu Sans", 11, "bold"),
            bg=BG_PAPER,
            fg=FG_INK,
            activebackground="#ffe082",
            relief=tk.FLAT,
            bd=1,
            padx=10,
            pady=4,
            cursor="hand2",
            takefocus=0,
            command=lambda p=item["href"], lbl=w: select_candidate_word(p, lbl),
        )
        btn.pack(side=tk.LEFT, padx=4)
        btn.bind("<Enter>", lambda e, lbl=w: schedule_hover_speech(lbl))
        btn.bind("<Leave>", lambda e: cancel_hover_speech())
        shown += 1

    if shown == 0:
        tk.Label(
            related_strip,
            text="Type any word on the left to hear & read its meaning!",
            font=("DejaVu Sans", 10),
            bg=BG_SUBBAR,
            fg=FG_MUTED,
        ).pack(side=tk.LEFT, padx=6)


def populate_definition_view(word, entries, related_words, speak_headword=False):
    global sentences_data, current_sent_idx
    stop_speech()
    sentences_data = []
    current_sent_idx = -1

    headword_lbl.config(text=word)
    def_text.config(state=tk.NORMAL)
    def_text.delete("1.0", tk.END)

    for tag_name in list(def_text.tag_names()):
        if tag_name.startswith("sent_"):
            def_text.tag_delete(tag_name)

    if not entries:
        def_text.insert("1.0", f"No simple definition found for '{word}'. Try another word on the left!")
        def_text.config(state=tk.DISABLED)
        render_related_word_pills(related_words)
        return

    sent_counter = 0
    last_pos = None
    def_num = 0

    for entry_idx, entry in enumerate(entries[:10]):
        pos = entry.get("pos", "")
        kind = entry.get("kind", "def")
        text = entry.get("text", "")

        if pos and pos != last_pos:
            if last_pos is not None:
                def_text.insert("end-1c", "\n")
            def_text.insert("end-1c", f"{pos}\n", ("pos_header",))
            last_pos = pos
            def_num = 0

        if kind == "def":
            def_num += 1
            def_text.insert("end-1c", f"{def_num}. ", ("num_bullet",))
        elif kind == "example":
            def_text.insert("end-1c", "    Example: ", ("example_label",))

        entry_sentences = split_into_sentences(text)
        for s_idx, s_text in enumerate(entry_sentences):
            s_start = def_text.index("end-1c")
            words_spans = []

            for tok in re.findall(r"\S+|\s+", s_text):
                if tok.isspace():
                    def_text.insert("end-1c", tok)
                else:
                    w_start = def_text.index("end-1c")
                    def_text.insert("end-1c", tok)
                    w_end = def_text.index("end-1c")
                    words_spans.append((w_start, w_end))

            s_end = def_text.index("end-1c")
            tag_id = f"sent_{sent_counter}"
            if kind == "example":
                def_text.tag_add("example_body", s_start, s_end)
            def_text.tag_add(tag_id, s_start, s_end)
            def_text.tag_bind(
                tag_id,
                "<Button-1>",
                lambda e, idx=sent_counter: read_sentence(idx, auto_stop_idx=idx),
            )

            sentences_data.append(
                {
                    "idx": sent_counter,
                    "entry_idx": entry_idx,
                    "text": s_text,
                    "start": s_start,
                    "end": s_end,
                    "words": words_spans,
                }
            )
            sent_counter += 1

            if s_idx < len(entry_sentences) - 1:
                def_text.insert("end-1c", " ")

        def_text.insert("end-1c", "\n\n")

    def_text.config(state=tk.DISABLED)
    def_text.yview_moveto(0.0)
    render_related_word_pills(related_words)

    if sentences_data:
        first_def_indices = [s["idx"] for s in sentences_data if s["entry_idx"] == 0]
        stop_at = min(1, first_def_indices[-1]) if first_def_indices else 0
        if speak_headword:
            speak_phrase(word)
            root.after(700, lambda: read_sentence(0, auto_stop_idx=stop_at))
        else:
            root.after(180, lambda: read_sentence(0, auto_stop_idx=stop_at))


def open_word_definition(path_or_word, display_word=None, push_history=True, speak_headword=False):
    global nav_history, nav_pos

    if is_word_blocked(path_or_word) or is_word_blocked(display_word or ""):
        speak_phrase("Let's pick another word.")
        return

    path = resolve_word_path(path_or_word)
    if not path:
        speak_phrase("Word not found.")
        messagebox.showinfo("Not Found", f"Could not find '{path_or_word}' in the dictionary.", parent=root)
        return

    try:
        raw, final_url = fetch_url_bytes(path, timeout=3.0)
        html_str = raw.decode("utf-8", errors="ignore")
        parser = SimpleWiktionaryParser(final_url)
        parser.feed(html_str)
        parser.close()
    except Exception as e:
        messagebox.showerror("Load Error", f"Could not open word: {e}", parent=root)
        return

    clean_word = clean_dict_text(parser.headword) or display_word or path.split("/")[-1].replace("_", " ")
    clean_word = re.sub(r"\s*-\s*Simple English Wiktionary.*$", "", clean_word, flags=re.IGNORECASE)

    if push_history:
        if nav_pos < len(nav_history) - 1:
            nav_history = nav_history[: nav_pos + 1]
        if not nav_history or nav_history[-1]["path"] != path:
            nav_history.append({"path": path, "word": clean_word})
            nav_pos = len(nav_history) - 1

    update_nav_buttons()
    save_settings()
    combined_related = parser.priority_related + parser.related_words
    populate_definition_view(clean_word, parser.entries, combined_related, speak_headword=speak_headword)


# --- Typing & Toolbar Actions ---
def on_typing_changed(event=None):
    global search_debounce_id
    if search_debounce_id is not None:
        try:
            root.after_cancel(search_debounce_id)
        except Exception:
            pass
    typed = type_entry.get()
    # Debounce by 110ms so fast typing feels snappy without flooding kiwix-serve
    search_debounce_id = root.after(110, lambda: refresh_candidate_buttons(typed))


def on_entry_return(event=None):
    typed = type_entry.get().strip()
    if not typed:
        return
    matches = get_hybrid_candidates(typed, max_candidates=1)
    if matches:
        select_candidate_word(matches[0]["path"], matches[0]["word"])
    else:
        open_word_definition(typed, typed, push_history=True, speak_headword=True)


def clear_typing_box():
    cancel_hover_speech()
    type_entry.delete(0, tk.END)
    type_entry.focus_set()
    refresh_candidate_buttons("")

def toggle_read_stop():
    if current_sent_idx != -1:
        stop_speech()
        clear_read_highlights()
    elif sentences_data:
        stop_at = min(
            1,
            max((s["idx"] for s in sentences_data if s.get("entry_idx") == 0), default=0),
        )
        read_sentence(0, auto_stop_idx=stop_at)


def surprise_random_word():
    cancel_hover_speech()
    cur_word = headword_lbl.cget("text").strip().lower()
    pool = [w for w in STARTER_WORDS if w.lower() != cur_word] or STARTER_WORDS
    chosen = random.choice(pool)
    type_entry.delete(0, tk.END)
    type_entry.insert(0, chosen)
    refresh_candidate_buttons(chosen)
    open_word_definition(chosen, chosen, push_history=True, speak_headword=True)
    type_entry.focus_set()


def on_definition_right_click(event):
    """Right-clicking any word inside a definition looks up that word."""
    try:
        idx = def_text.index(f"@{event.x},{event.y}")
        line_num, col = map(int, idx.split("."))
        line_txt = def_text.get(f"{line_num}.0", f"{line_num}.end")
        if not line_txt:
            return
        for m in re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)?", line_txt):
            if m.start() <= col <= m.end():
                clicked_word = m.group(0)
                if len(clicked_word) >= 2 and not is_word_blocked(clicked_word):
                    type_entry.delete(0, tk.END)
                    type_entry.insert(0, clicked_word)
                    refresh_candidate_buttons(clicked_word)
                    open_word_definition(clicked_word, clicked_word, push_history=True, speak_headword=True)
                return
    except Exception:
        pass


def backspace_typing_box():
    cancel_hover_speech()
    cur = type_entry.get()
    if cur:
        type_entry.delete(len(cur) - 1, tk.END)
        on_typing_changed()
    type_entry.focus_set()


def update_nav_buttons():
    back_btn.config(state=tk.NORMAL if nav_pos > 0 else tk.DISABLED)
    fwd_btn.config(state=tk.NORMAL if nav_pos < len(nav_history) - 1 else tk.DISABLED)


def go_back():
    global nav_pos
    if nav_pos > 0:
        nav_pos -= 1
        entry = nav_history[nav_pos]
        type_entry.delete(0, tk.END)
        type_entry.insert(0, entry["word"])
        refresh_candidate_buttons(entry["word"])
        open_word_definition(entry["path"], entry["word"], push_history=False, speak_headword=True)


def go_forward():
    global nav_pos
    if nav_pos < len(nav_history) - 1:
        nav_pos += 1
        entry = nav_history[nav_pos]
        type_entry.delete(0, tk.END)
        type_entry.insert(0, entry["word"])
        refresh_candidate_buttons(entry["word"])
        open_word_definition(entry["path"], entry["word"], push_history=False, speak_headword=True)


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


def on_quit():
    save_settings()
    cleanup_processes()
    root.destroy()


# --- Main Window Setup (1024x600 Fullscreen) ---
root = tk.Tk()
root.title("Kids Talking Dictionary")
root.geometry("1024x600")
root.attributes("-fullscreen", True)
root.configure(bg=BG_DESKTOP)
root.protocol("WM_DELETE_WINDOW", on_quit)

# Top Navigation Bar
top_bar = tk.Frame(root, bg=BG_TOPBAR, pady=6)
top_bar.pack(fill=tk.X)

btn_cfg = {
    "font": ("DejaVu Sans", 11, "bold"),
    "fg": "white",
    "padx": 12,
    "pady": 4,
    "bd": 0,
    "cursor": "hand2",
    "takefocus": 0,
}

back_btn = tk.Button(top_bar, text="< Back", command=go_back, bg="#2196f3", state=tk.DISABLED, **btn_cfg)
back_btn.pack(side=tk.LEFT, padx=(10, 4))

fwd_btn = tk.Button(top_bar, text="Next >", command=go_forward, bg="#2196f3", state=tk.DISABLED, **btn_cfg)
fwd_btn.pack(side=tk.LEFT, padx=4)

surprise_btn = tk.Button(top_bar, text="★ Surprise", command=surprise_random_word, bg="#8e24aa", **btn_cfg)
surprise_btn.pack(side=tk.LEFT, padx=6)

tk.Label(
    top_bar,
    text="Kids Talking Dictionary",
    font=("DejaVu Sans", 15, "bold"),
    bg=BG_TOPBAR,
    fg=FG_INK,
).pack(side=tk.LEFT, expand=True)

quit_btn = tk.Button(top_bar, text="Quit", command=on_quit, bg="#e53935", **btn_cfg)
quit_btn.pack(side=tk.RIGHT, padx=(4, 10))

vol_btn = tk.Button(top_bar, text="Vol: LOUD", command=cycle_volume, bg="#4caf50", **btn_cfg)
vol_btn.pack(side=tk.RIGHT, padx=4)

# Main Split Container (42% Left Typing & Candidate Guesses / 58% Right Definition Reader)
main_split = tk.Frame(root, bg=BG_DESKTOP)
main_split.pack(fill=tk.BOTH, expand=True, padx=14, pady=10)

# Left Pane (~420px): Large Typing Box + Live Hover-to-Speak Candidate Grid
left_pane = tk.Frame(main_split, bg=BG_CARD_BORDER, padx=8, pady=8, width=420)
left_pane.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 6))
left_pane.pack_propagate(False)

type_box_frame = tk.Frame(left_pane, bg=BG_PAPER, padx=10, pady=8)
type_box_frame.pack(fill=tk.X)

tk.Label(
    type_box_frame,
    text="Type a Word:",
    font=("DejaVu Sans", 11, "bold"),
    bg=BG_PAPER,
    fg=FG_MUTED,
    anchor="w",
).pack(fill=tk.X)

entry_row = tk.Frame(type_box_frame, bg=BG_PAPER)
entry_row.pack(fill=tk.X, pady=(4, 0))

clear_btn = tk.Button(
    entry_row,
    text="Clear",
    command=clear_typing_box,
    font=("DejaVu Sans", 11, "bold"),
    bg="#e53935",
    fg="white",
    padx=10,
    pady=8,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
clear_btn.pack(side=tk.RIGHT, padx=(4, 0))
clear_btn.bind("<Enter>", lambda e: schedule_hover_speech("Clear"))
clear_btn.bind("<Leave>", lambda e: cancel_hover_speech())

bksp_btn = tk.Button(
    entry_row,
    text="\u232b",
    command=backspace_typing_box,
    font=("DejaVu Sans", 14, "bold"),
    bg="#ff9800",
    fg="white",
    padx=10,
    pady=6,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
bksp_btn.pack(side=tk.RIGHT, padx=(6, 0))
bksp_btn.bind("<Enter>", lambda e: schedule_hover_speech("Backspace"))
bksp_btn.bind("<Leave>", lambda e: cancel_hover_speech())

type_entry = tk.Entry(
    entry_row,
    font=("DejaVu Sans", 22, "bold"),
    bg="#fffdf7",
    fg=FG_INK,
    width=10,
    relief=tk.SOLID,
    bd=1,
    insertwidth=3,
)
type_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=4)
type_entry.bind("<KeyRelease>", on_typing_changed)
type_entry.bind("<Return>", on_entry_return)


cand_header = tk.Label(
    left_pane,
    text="Point to Hear • Tap to Read:",
    font=("DejaVu Sans", 11, "bold"),
    bg=BG_SUBBAR,
    fg=FG_MUTED,
    pady=5,
)
cand_header.pack(fill=tk.X, pady=(8, 0))

cand_grid = tk.Frame(left_pane, bg=BG_SUBBAR, padx=4, pady=4)
cand_grid.pack(fill=tk.BOTH, expand=True)

# Right Pane (~564px): Headword, Read Button, Definition Text & Related Words
right_pane = tk.Frame(main_split, bg=BG_CARD_BORDER, padx=8, pady=8)
right_pane.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))

word_header = tk.Frame(right_pane, bg=BG_PAPER, padx=14, pady=8)
word_header.pack(fill=tk.X)

headword_lbl = tk.Label(
    word_header,
    text="Welcome!",
    font=("DejaVu Sans", 22, "bold"),
    bg=BG_PAPER,
    fg=FG_INK,
    anchor="w",
)
headword_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

say_word_btn = tk.Button(
    word_header,
    text="Say Word",
    command=lambda: speak_phrase(headword_lbl.cget("text"), speed=135),
    font=("DejaVu Sans", 11, "bold"),
    bg="#2196f3",
    fg="white",
    padx=10,
    pady=5,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
say_word_btn.pack(side=tk.RIGHT, padx=(6, 0))

slow_word_btn = tk.Button(
    word_header,
    text="\u25d4 Slow",
    command=lambda: speak_phrase(headword_lbl.cget("text"), speed=95),
    font=("DejaVu Sans", 11, "bold"),
    bg="#00897b",
    fg="white",
    padx=10,
    pady=5,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
slow_word_btn.pack(side=tk.RIGHT, padx=(6, 0))

read_def_btn = tk.Button(
    word_header,
    text="Read",
    command=toggle_read_stop,
    font=("DejaVu Sans", 11, "bold"),
    bg="#ff9800",
    fg="white",
    padx=12,
    pady=5,
    bd=0,
    cursor="hand2",
    takefocus=0,
)
read_def_btn.pack(side=tk.RIGHT)

# Related Words Strip at Bottom of Right Pane
related_footer = tk.Frame(right_pane, bg=BG_SUBBAR, padx=8, pady=6)
related_footer.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))

tk.Label(
    related_footer,
    text="Related:",
    font=("DejaVu Sans", 10, "bold"),
    bg=BG_SUBBAR,
    fg=FG_MUTED,
).pack(side=tk.LEFT, padx=(2, 6))

related_strip = tk.Frame(related_footer, bg=BG_SUBBAR)
related_strip.pack(side=tk.LEFT, fill=tk.X, expand=True)

# Definition Text Area
def_container = tk.Frame(right_pane, bg=BG_PAPER)
def_container.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

def_scroll = tk.Scrollbar(def_container, width=18)
def_scroll.pack(side=tk.RIGHT, fill=tk.Y)

def_text = tk.Text(
    def_container,
    font=("DejaVu Sans", 18),
    bg=BG_PAPER,
    fg=FG_INK,
    wrap=tk.WORD,
    padx=16,
    pady=12,
    spacing1=4,
    spacing2=6,
    spacing3=8,
    borderwidth=0,
    highlightthickness=0,
    cursor="hand2",
    yscrollcommand=def_scroll.set,
    state=tk.DISABLED,
)
def_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
def_scroll.config(command=def_text.yview)
def_text.bind("<Button-3>", on_definition_right_click)

# Formatting & Karaoke Highlight Tags
def_text.tag_configure("pos_header", font=("DejaVu Sans", 13, "bold"), foreground="#e65100")
def_text.tag_configure("num_bullet", font=("DejaVu Sans", 17, "bold"), foreground="#6b5b41")
def_text.tag_configure("example_label", font=("DejaVu Sans", 15, "italic"), foreground="#6b5b41")
def_text.tag_configure("example_body", font=("DejaVu Sans", 17, "italic"), foreground="#3e3526")
def_text.tag_configure("active_sentence", background="#fff59d")
def_text.tag_configure("active_word", background="#ffb300", foreground="#000000")
def_text.tag_raise("active_word", "active_sentence")


# --- Startup Boot Sequence ---
def boot_app():
    saved_entry = load_settings()
    apply_volume_ui()

    # Paint starter candidate buttons & placeholder immediately so the screen is never blank
    initial_word = saved_entry.get("word", "") if saved_entry else ""
    if initial_word:
        type_entry.insert(0, initial_word)
    refresh_candidate_buttons(initial_word)
    headword_lbl.config(text="Loading dictionary...")
    root.update_idletasks()
    root.update()

    build_local_vocabulary()

    zim_file = find_wiktionary_zim()
    if not zim_file:
        messagebox.showerror(
            "Missing Wiktionary ZIM",
            f"No Wiktionary .zim file found in:\n{BASE_DIR}\n\n"
            "Download wiktionary_en-simple_all_nopic_*.zim into that folder and restart.",
            parent=root,
        )
        return

    ok, msg = start_kiwix_server(zim_file)
    if not ok:
        messagebox.showerror("Kiwix Startup Error", msg, parent=root)
        return

    if saved_entry and saved_entry.get("path"):
        update_nav_buttons()
        refresh_candidate_buttons(saved_entry.get("word", ""))
        open_word_definition(
            saved_entry["path"],
            saved_entry.get("word"),
            push_history=False,
            speak_headword=False,
        )
    else:
        refresh_candidate_buttons("")
        open_word_definition("explore", "explore", push_history=True, speak_headword=False)

    type_entry.focus_set()


root.after(100, boot_app)
root.mainloop()
