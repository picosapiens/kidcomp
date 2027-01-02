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

import os
import subprocess
import sys
import tempfile
import time
import tkinter as tk

try:
    import fcntl
except ImportError:
    fcntl = None
    try:
        import msvcrt
    except ImportError:
        msvcrt = None

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(BASE_DIR, "icons")
LOCK_FILE = os.path.join(tempfile.gettempdir(), "kids-launcher.lock")

# (Button Label, Icon Base Name, Launch Target, Is Python Script, Muted Tile Color)
APPS = [
    ("Paint",        "kidspaint",    "kidspaint.py",    True, "#8E6C68"),  # Muted terracotta
    ("Print Shop",   "kidsprint",    "kidsprint.py",    True, "#6B7C6E"),  # Muted olive-sage
    ("Mouse",        "kidsmouse",    "kidsmouse.py",    True, "#9A7B5C"),  # Warm clay
    ("Robot Lab",    "kidsrobot",    "kidsrobot.py",    True, "#8F8258"),  # Soft ochre
    ("Xylophone",    "kidsxylo",     "kidsxylo.py",     True, "#856072"),  # Muted rose-plum
    ("Typewriter",   "kidstype",     "kidstype.py",     True, "#5E8371"),  # Sage green
    ("Story Writer", "kidsstory",    "kidsstory.py",    True, "#5A7D82"),  # Dusty teal
    ("Keyboard",     "kidskeyboard", "kidskeyboard.py", True, "#5D738A"),  # Slate blue
    ("Calc",         "kidscalc",     "kidscalc.py",     True, "#746785"),  # Muted plum
    ("Dictionary",   "kidsdict",     "kidsdict.py",     True, "#566573"),  # Cool charcoal
    ("Wikipedia",    "kidswiki",     "kidswiki.py",     True, "#54728C"),  # Steel blue
    ("Tiles",        "kidstiles",    "kidstiles.py",    True, "#8A715B"),  # Warm walnut
    ("Marble Lab",   "kidsmarble",   "kidsmarble.py",   True, "#5E8371"),  # Sage green
]

BG_COLOR = "#252A30"
TEXT_COLOR = "#F4F6F7"
IDLE_BORDER = "#363D45"
HOVER_BORDER = "#FFD54F"  # Bright warm gold selection frame
FULLSCREEN_EXTERNAL_APPS = {"ktuberling", "klettres"}
GRID_COLS = 5
ICON_SIZE = 72


def _lighten_hex(hex_color, amount=0.28):
    """Blends a hex RGB color toward white by `amount` (0.0–1.0) for crisp hover states."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = min(255, int(r + (255 - r) * amount))
    g = min(255, int(g + (255 - g) * amount))
    b = min(255, int(b + (255 - b) * amount))
    return f"#{r:02X}{g:02X}{b:02X}"


def _acquire_lock(path):
    """Acquires a non-blocking cross-platform file lock; returns file handle or None if busy."""
    fd = open(path, "w")
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        if msvcrt is not None:
            fd.write("1")
            fd.flush()
            fd.seek(0)
            msvcrt.locking(fd.fileno(), msvcrt.LK_NBLCK, 1)
            return fd
        return fd
    except OSError:
        fd.close()
        return None


def _release_lock(fd, path):
    if fd is None:
        return
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_UN)
        elif msvcrt is not None:
            fd.seek(0)
            msvcrt.locking(fd.fileno(), msvcrt.LK_UNLCK, 1)
    except OSError:
        pass
    try:
        fd.close()
    except OSError:
        pass
    try:
        os.remove(path)
    except OSError:
        pass


class KidsLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("Play Time")
        self.root.configure(bg=BG_COLOR)
        self.root.attributes("-fullscreen", True)

        # Block accidental kid exits, allow parent exit via Ctrl+Shift+Q
        self.root.bind("<Escape>", lambda e: "break")
        self.root.bind_all("<Control-Shift-Q>", self.parent_exit)
        self.root.bind_all("<Control-Shift-q>", self.parent_exit)

        self.launching = False
        self.icon_refs = []
        self.tiles = []
        self.build_ui()

    def parent_exit(self, event=None):
        self.root.destroy()

    def load_icon(self, base_name):
        """Loads <BASE_DIR>/icons/<base_name>.png (or .gif) scaled cleanly to ICON_SIZE."""
        for ext in (".png", ".gif"):
            path = os.path.join(ICON_DIR, base_name + ext)
            if os.path.exists(path):
                try:
                    if HAS_PIL:
                        img = Image.open(path).convert("RGBA")
                        if img.size != (ICON_SIZE, ICON_SIZE):
                            img = img.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
                        photo = ImageTk.PhotoImage(img)
                    else:
                        photo = tk.PhotoImage(file=path)
                    self.icon_refs.append(photo)
                    return photo
                except Exception:
                    pass
        return None

    def _on_tile_enter(self, frame, btn, hover_bg):
        frame.configure(bg=HOVER_BORDER)
        btn.configure(bg=hover_bg, activebackground=hover_bg, fg="#FFFFFF")

    def _on_tile_leave(self, frame, btn, base_bg):
        frame.configure(bg=IDLE_BORDER)
        btn.configure(bg=base_bg, activebackground=base_bg, fg=TEXT_COLOR)

    def build_ui(self):
        container = tk.Frame(self.root, bg=BG_COLOR)
        container.pack(fill="both", expand=True, padx=24, pady=20)

        # Hidden parent exit hotspot: triple-click top-right corner margin
        exit_spot = tk.Label(self.root, text="", bg=BG_COLOR, width=3, height=1)
        exit_spot.place(relx=1.0, rely=0.0, anchor="ne")
        exit_spot.bind("<Triple-Button-1>", self.parent_exit)

        rows = (len(APPS) + GRID_COLS - 1) // GRID_COLS
        for r in range(rows):
            container.grid_rowconfigure(r, weight=1, uniform="row")
        for c in range(GRID_COLS):
            container.grid_columnconfigure(c, weight=1, uniform="col")

        for idx, (label, icon_name, target, is_py, color) in enumerate(APPS):
            r = idx // GRID_COLS
            c = idx % GRID_COLS
            photo = self.load_icon(icon_name)
            hover_color = _lighten_hex(color, 0.28)

            # Frame acts as a reliable 5px border ring across X11/Windows/macOS
            frame = tk.Frame(container, bg=IDLE_BORDER, padx=5, pady=5)
            frame.grid(row=r, column=c, sticky="nsew", padx=8, pady=8)

            btn_kwargs = {
                "text": label,
                "font": ("Sans", 18, "bold"),
                "fg": TEXT_COLOR,
                "bg": color,
                "activebackground": hover_color,
                "activeforeground": "#FFFFFF",
                "relief": "flat",
                "highlightthickness": 0,
                "bd": 0,
                "cursor": "hand2",
                "takefocus": 0,
                "command": lambda t=target, p=is_py: self.launch_app(t, p),
            }
            if photo is not None:
                btn_kwargs["image"] = photo
                btn_kwargs["compound"] = "top"
                btn_kwargs["pady"] = 8

            btn = tk.Button(frame, **btn_kwargs)
            btn.pack(fill="both", expand=True)

            frame.bind("<Enter>", lambda e, f=frame, b=btn, hc=hover_color: self._on_tile_enter(f, b, hc))
            frame.bind("<Leave>", lambda e, f=frame, b=btn, bc=color: self._on_tile_leave(f, b, bc))
            btn.bind("<Enter>", lambda e, f=frame, b=btn, hc=hover_color: self._on_tile_enter(f, b, hc))
            btn.bind("<Leave>", lambda e, f=frame, b=btn, bc=color: self._on_tile_leave(f, b, bc))
            self.tiles.append((frame, btn, color))

    def _reset_all_hover(self):
        for frame, btn, base_bg in self.tiles:
            frame.configure(bg=IDLE_BORDER)
            btn.configure(bg=base_bg, activebackground=base_bg, fg=TEXT_COLOR)

    def _force_wmctrl_fullscreen(self, app_name):
        for _ in range(32):
            try:
                res = subprocess.run(
                    ["wmctrl", "-lx"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                )
                if app_name.lower() in res.stdout.lower():
                    time.sleep(0.2)
                    subprocess.run(
                        ["wmctrl", "-x", "-r", app_name, "-b", "add,fullscreen"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    return
            except FileNotFoundError:
                return
            time.sleep(0.25)

    def launch_app(self, target, is_py):
        if self.launching:
            return
        self.launching = True

        lock_fd = _acquire_lock(LOCK_FILE)
        if lock_fd is None:
            self.launching = False
            return

        if is_py:
            script_path = os.path.join(BASE_DIR, target)
            cmd = [sys.executable, script_path]
        else:
            cmd = [target]

        self.root.withdraw()
        self.root.update()

        try:
            proc = subprocess.Popen(cmd, cwd=BASE_DIR)
            if not is_py and target in FULLSCREEN_EXTERNAL_APPS:
                self._force_wmctrl_fullscreen(target)
            proc.wait()
        except Exception as e:
            print(f"Failed to launch {cmd}: {e}", file=sys.stderr)
        finally:
            _release_lock(lock_fd, LOCK_FILE)
            self.launching = False
            self._reset_all_hover()
            self.root.deiconify()
            self.root.attributes("-fullscreen", True)
            self.root.lift()
            self.root.focus_force()


def main():
    root = tk.Tk()
    KidsLauncher(root)
    root.mainloop()


if __name__ == "__main__":
    main()
