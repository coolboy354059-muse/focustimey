"""focustimey - a focus timer app.

Designed and published by Teo (coolboy354059) in Figma, built by Muse.

Two screens, just like the design:
  1. Timer screen: a big orange ring counts down around the time left.
  2. Set a time screen: type how long to focus, then start.

v1.1.0 adds:
  - The timer keeps working when the window is closed: it hides to the
    system tray and keeps counting, and if the app is quit or the PC
    restarts, reopening it picks the timer up where it left off.
  - Spotify focus music: a button (and an auto-play switch) opens a focus
    playlist in Spotify when a session starts.
  - Polish: today's total focus time, a 5 minute break button when a
    session ends, and credit to coolboy354059.

Runs on Windows as focustimey.exe (built with PyInstaller) or from
source with any Python 3 that has tkinter (plus Pillow and pystray for
the tray icon; both are optional and the app still works without them).
"""

import json
import os
import sys
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox

try:
    import pystray
    from PIL import Image, ImageDraw
    TRAY_OK = True
except Exception:
    TRAY_OK = False

# Colors from the Figma design.
BG = "#E9E9E9"          # light gray background
INK = "#111111"         # near-black text
ORANGE = "#F5820B"      # orange progress ring
ORANGE_DARK = "#D96E00"
RING_BG = "#FFFFFF"      # white circle behind the ring
BUTTON_GRAY = "#D9D9D9"
BUTTON_TEXT = "#111111"
MUTED = "#666666"

VERSION = "1.1.0"
MAKER = "coolboy354059"
DEFAULT_PLAYLIST = "https://open.spotify.com/playlist/37i9dQZF1DWZeKCadgRdKQ"

TITLE_FONT = ("Segoe UI", 26, "bold")
HEADER_FONT = ("Segoe UI", 20, "bold")
TIME_FONT = ("Segoe UI", 52, "bold")
BODY_FONT = ("Segoe UI", 14)
SMALL_FONT = ("Segoe UI", 11)
ENTRY_FONT = ("Segoe UI", 28, "bold")
BUTTON_FONT = ("Segoe UI", 14, "bold")


def state_dir():
    """Where focustimey keeps its small save files."""
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        folder = os.path.join(base, "focustimey")
    else:
        folder = os.path.join(os.path.expanduser("~"), ".config", "focustimey")
    os.makedirs(folder, exist_ok=True)
    return folder


def _load_json(name):
    try:
        with open(os.path.join(state_dir(), name), encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_json(name, data):
    try:
        with open(os.path.join(state_dir(), name), "w", encoding="utf-8") as handle:
            json.dump(data, handle)
    except Exception:
        pass


def parse_time(text):
    """Parse 'M:SS' or 'MM:SS' (or plain seconds) into total seconds.

    Returns None when the text is not a usable time.
    """
    text = (text or "").strip()
    if not text:
        return None
    if ":" in text:
        parts = text.split(":")
        if len(parts) != 2:
            return None
        minutes, seconds = parts
        try:
            total = int(minutes) * 60 + int(seconds)
        except ValueError:
            return None
    else:
        try:
            total = int(text)
        except ValueError:
            return None
    if total <= 0 or total > 24 * 60 * 60:
        return None
    return total


def format_time(total_seconds):
    """Format total seconds as 'M:SS' (for example 90 -> '1:30')."""
    total_seconds = max(0, int(total_seconds))
    minutes, seconds = divmod(total_seconds, 60)
    return "{}:{:02d}".format(minutes, seconds)


def make_tray_icon_image():
    """A small orange ring icon for the system tray."""
    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 6, size - 6, size - 6), fill=ORANGE)
    draw.ellipse((16, 16, size - 16, size - 16), fill=(255, 255, 255, 255))
    draw.ellipse((24, 24, size - 24, size - 24), fill=ORANGE)
    return image


class FocusTimer:
    """The focustimey window."""

    def __init__(self, root):
        self.root = root
        self.root.title("focustimey")
        self.root.configure(bg=BG)
        self.root.geometry("900x680")
        self.root.minsize(700, 580)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.settings = _load_json("settings.json")
        self.playlist = self.settings.get("playlist") or DEFAULT_PLAYLIST
        self.music_auto = bool(self.settings.get("music_auto", True))

        self.total = 30          # total seconds for the current session
        self.end = None          # epoch when the running timer finishes
        self.paused_remaining = None
        self.running = False
        self._after_id = None
        self.today_seconds = 0
        self._today_date = time.strftime("%Y-%m-%d")
        self.tray_icon = None
        self.finished = False

        header = tk.Label(root, text="focustimey", font=HEADER_FONT,
                          bg=BG, fg=INK, anchor="w")
        header.pack(fill="x", padx=24, pady=(16, 0))

        self.timer_frame = tk.Frame(root, bg=BG)
        self.setup_frame = tk.Frame(root, bg=BG)
        self._build_timer_screen()
        self._build_setup_screen()
        self._restore_session()
        self.show_timer()

    # -- timer screen -------------------------------------------------
    def _build_timer_screen(self):
        self.canvas = tk.Canvas(self.timer_frame, width=380, height=380,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(pady=(16, 8))
        self.time_label = tk.Label(self.timer_frame, text="0:30",
                                   font=TIME_FONT, bg=RING_BG, fg=INK)
        self.time_label.place(in_=self.canvas, relx=0.5, rely=0.5,
                              anchor="center")

        buttons = tk.Frame(self.timer_frame, bg=BG)
        buttons.pack(pady=8)
        self.start_button = tk.Button(buttons, text="Start", font=BUTTON_FONT,
                                      bg=ORANGE, fg="white", activebackground=ORANGE_DARK,
                                      activeforeground="white", relief="flat",
                                      padx=28, pady=10, command=self.toggle)
        self.start_button.pack(side="left", padx=8)
        tk.Button(buttons, text="Reset", font=BUTTON_FONT,
                  bg=BUTTON_GRAY, fg=BUTTON_TEXT, relief="flat",
                  padx=28, pady=10, command=self.reset).pack(side="left", padx=8)
        tk.Button(buttons, text="Set time", font=BUTTON_FONT,
                  bg=BUTTON_GRAY, fg=BUTTON_TEXT, relief="flat",
                  padx=28, pady=10, command=self.show_setup).pack(side="left", padx=8)

        self.status_label = tk.Label(self.timer_frame, text="Ready to focus?",
                                     font=BODY_FONT, bg=BG, fg=INK)
        self.status_label.pack(pady=6)

        music_row = tk.Frame(self.timer_frame, bg=BG)
        music_row.pack(pady=4)
        tk.Button(music_row, text="Play focus music", font=BUTTON_FONT,
                  bg=BUTTON_GRAY, fg=BUTTON_TEXT, relief="flat",
                  padx=18, pady=8, command=self.open_playlist
                  ).pack(side="left", padx=6)
        self.break_button = tk.Button(music_row, text="Take a 5 min break",
                                      font=BUTTON_FONT, bg=BUTTON_GRAY,
                                      fg=BUTTON_TEXT, relief="flat",
                                      padx=18, pady=8, command=self.take_break)
        self.break_button.pack(side="left", padx=6)
        self.break_button.pack_forget()

        self.today_label = tk.Label(self.timer_frame, text="",
                                    font=SMALL_FONT, bg=BG, fg=MUTED)
        self.today_label.pack(pady=4)
        tk.Label(self.timer_frame, text="made by " + MAKER,
                 font=SMALL_FONT, bg=BG, fg=MUTED).pack(side="bottom", pady=8)

    def _draw_ring(self, fraction):
        """Draw the white circle and the orange ring for time remaining."""
        self.canvas.delete("all")
        self.canvas.create_oval(30, 30, 350, 350, fill=RING_BG, outline="")
        if fraction > 0:
            # Start at the top (90 degrees) and sweep clockwise.
            # A full 360 sweep draws nothing, so cap it just short.
            extent = -360 * fraction
            if extent <= -360:
                extent = -359.9
            self.canvas.create_arc(30, 30, 350, 350, start=90,
                                   extent=extent, outline=ORANGE,
                                   width=16, style="arc")

    # -- set-a-time screen --------------------------------------------
    def _build_setup_screen(self):
        tk.Label(self.setup_frame, text="Set a time", font=TITLE_FONT,
                 bg=BG, fg=INK).pack(pady=(28, 8))
        tk.Label(self.setup_frame,
                 text="How long do you want to focus?",
                 font=BODY_FONT, bg=BG, fg=INK).pack(pady=(0, 24))

        self.time_entry = tk.Entry(self.setup_frame, font=ENTRY_FONT,
                                   justify="center", width=8, relief="solid",
                                   bd=2, highlightthickness=0)
        self.time_entry.insert(0, "0:30")
        self.time_entry.pack(pady=8)
        tk.Label(self.setup_frame, text="minutes:seconds, like 25:00",
                 font=SMALL_FONT, bg=BG, fg=MUTED).pack(pady=(4, 20))

        quick = tk.Frame(self.setup_frame, bg=BG)
        quick.pack(pady=8)
        for label in ("0:30", "5:00", "10:00", "25:00"):
            tk.Button(quick, text=label, font=BUTTON_FONT,
                      bg=BUTTON_GRAY, fg=BUTTON_TEXT, relief="flat",
                      padx=18, pady=8,
                      command=lambda value=label: self._pick_time(value)
                      ).pack(side="left", padx=6)

        tk.Button(self.setup_frame, text="Start focus", font=BUTTON_FONT,
                  bg=ORANGE, fg="white", activebackground=ORANGE_DARK,
                  activeforeground="white", relief="flat",
                  padx=28, pady=10, command=self.start_from_setup
                  ).pack(pady=(20, 10))
        tk.Button(self.setup_frame, text="Back", font=BUTTON_FONT,
                  bg=BUTTON_GRAY, fg=BUTTON_TEXT, relief="flat",
                  padx=28, pady=10, command=self.show_timer).pack()

        music_box = tk.Frame(self.setup_frame, bg=BG)
        music_box.pack(pady=(14, 0))
        tk.Label(music_box, text="Focus music (Spotify playlist link)",
                 font=SMALL_FONT, bg=BG, fg=MUTED).pack()
        self.playlist_entry = tk.Entry(music_box, font=BODY_FONT, width=46,
                                       relief="solid", bd=1)
        self.playlist_entry.insert(0, self.playlist)
        self.playlist_entry.pack(pady=4)
        self.music_var = tk.BooleanVar(value=self.music_auto)
        tk.Checkbutton(music_box,
                       text="Open Spotify when a focus session starts",
                       variable=self.music_var, font=SMALL_FONT,
                       bg=BG, fg=INK, activebackground=BG).pack(pady=4)
        tk.Label(self.setup_frame, text="made by " + MAKER + "  |  v" + VERSION,
                 font=SMALL_FONT, bg=BG, fg=MUTED).pack(side="bottom", pady=8)

    def _pick_time(self, value):
        self.time_entry.delete(0, tk.END)
        self.time_entry.insert(0, value)

    # -- screen switching ---------------------------------------------
    def show_timer(self):
        self.setup_frame.pack_forget()
        self.timer_frame.pack(fill="both", expand=True)
        self._refresh_display()

    def show_setup(self):
        self.pause()
        self.timer_frame.pack_forget()
        self.setup_frame.pack(fill="both", expand=True)
        self.time_entry.focus_set()
        self.time_entry.select_range(0, tk.END)

    # -- saving and restoring -----------------------------------------
    def _save_session(self):
        today = time.strftime("%Y-%m-%d")
        if today != self._today_date:
            self._today_date = today
            self.today_seconds = 0
        data = {
            "total": self.total,
            "end": self.end if self.running else None,
            "paused_remaining": self.paused_remaining,
            "running": self.running,
            "today_date": self._today_date,
            "today_seconds": self.today_seconds,
        }
        _save_json("session.json", data)

    def _restore_session(self):
        data = _load_json("session.json")
        if not data:
            return
        self.total = int(data.get("total") or 30)
        self.today_seconds = int(data.get("today_seconds") or 0)
        if data.get("today_date") != self._today_date:
            self.today_seconds = 0
        if data.get("running") and data.get("end"):
            remaining = float(data["end"]) - time.time()
            if remaining > 0:
                self.end = float(data["end"])
                self.running = True
                self.status_label.config(text="Welcome back, still focusing!")
                self._tick()
                return
            self._finish(silent=True)
            return
        paused = data.get("paused_remaining")
        if paused is not None:
            self.paused_remaining = int(paused)

    def _save_settings(self):
        self.settings = {"playlist": self.playlist,
                         "music_auto": self.music_auto}
        _save_json("settings.json", self.settings)

    # -- timer controls ------------------------------------------------
    def remaining_seconds(self):
        if self.running and self.end is not None:
            return max(0, int(self.end - time.time() + 0.999))
        if self.paused_remaining is not None:
            return self.paused_remaining
        return self.total

    def _refresh_display(self):
        remaining = self.remaining_seconds()
        self.time_label.config(text=format_time(remaining))
        fraction = remaining / self.total if self.total else 0
        self._draw_ring(fraction)
        self.start_button.config(text="Pause" if self.running else "Start")
        minutes = self.today_seconds // 60
        self.today_label.config(
            text="Focused today: {} min".format(minutes) if minutes else "")
        if self.tray_icon is not None:
            try:
                self.tray_icon.title = "focustimey - " + format_time(remaining)
            except Exception:
                pass

    def toggle(self):
        if self.running:
            self.pause()
        else:
            self.start()

    def start(self, total=None):
        if total is not None:
            self.total = total
        remaining = self.remaining_seconds()
        if remaining <= 0:
            remaining = self.total
        self.end = time.time() + remaining
        self.paused_remaining = None
        self.running = True
        self.finished = False
        self.break_button.pack_forget()
        self.status_label.config(text="Focus! You got this.")
        self._save_session()
        self._refresh_display()
        self._tick()
        if self.music_auto:
            self.open_playlist()

    def pause(self):
        if self.running:
            self.paused_remaining = self.remaining_seconds()
            self.end = None
        self.running = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self.status_label.config(text="Paused. Take a breath.")
        self._save_session()
        self._refresh_display()

    def reset(self):
        self.pause()
        self.paused_remaining = None
        self.status_label.config(text="Ready to focus?")
        self._save_session()
        self._refresh_display()

    def start_from_setup(self):
        total = parse_time(self.time_entry.get())
        if total is None:
            messagebox.showwarning(
                "focustimey",
                "That time doesn't look right.\nTry minutes:seconds, like 25:00.")
            return
        self.playlist = self.playlist_entry.get().strip() or DEFAULT_PLAYLIST
        self.music_auto = bool(self.music_var.get())
        self._save_settings()
        self.pause()
        self.paused_remaining = None
        self.show_timer()
        self.start(total=total)

    def take_break(self):
        self.paused_remaining = None
        self.show_timer()
        self.start(total=5 * 60)
        self.status_label.config(text="Break time. Stretch, drink water.")

    def _tick(self):
        if not self.running:
            return
        self._refresh_display()
        if self.remaining_seconds() <= 0:
            self._finish()
            return
        self._after_id = self.root.after(250, self._tick)

    def _finish(self, silent=False):
        self.running = False
        self.end = None
        self.paused_remaining = None
        self.today_seconds += self.total
        self.finished = True
        self.status_label.config(text="Time's up! Great focus.")
        self.break_button.pack(side="left", padx=6)
        self._save_session()
        self._refresh_display()
        if not silent:
            self._beep()
            self._notify("Time's up!", "Great focus. Take a break?")
            self.show_window()

    def _beep(self):
        if sys.platform.startswith("win"):
            try:
                import winsound
                for _ in range(3):
                    winsound.Beep(880, 400)
            except Exception:
                self.root.bell()
        else:
            self.root.bell()

    # -- spotify -------------------------------------------------------
    def open_playlist(self):
        url = (self.playlist or DEFAULT_PLAYLIST).strip()
        if url:
            webbrowser.open(url)

    # -- system tray ----------------------------------------------------
    def _notify(self, title, message):
        if self.tray_icon is not None:
            try:
                self.tray_icon.notify(message, title)
            except Exception:
                pass

    def _ensure_tray(self):
        if not TRAY_OK or self.tray_icon is not None:
            return False
        try:
            menu = pystray.Menu(
                pystray.MenuItem("Show focustimey", self.show_window),
                pystray.MenuItem("Quit", self.quit_app),
            )
            self.tray_icon = pystray.Icon("focustimey", make_tray_icon_image(),
                                          "focustimey", menu)
            self.tray_icon.run_detached()
            return True
        except Exception:
            self.tray_icon = None
            return False

    def show_window(self, icon=None, item=None):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def on_close(self):
        """Closing the window hides it to the tray so the timer keeps going."""
        self._save_session()
        if self._ensure_tray():
            self.root.withdraw()
        else:
            self.quit_app()

    def quit_app(self, icon=None, item=None):
        self._save_session()
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
            self.tray_icon = None
        try:
            self.root.destroy()
        except Exception:
            pass


def main():
    root = tk.Tk()
    FocusTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
