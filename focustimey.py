"""focustimey - a focus timer app.

Designed by Teo (coolboy354059) in Figma, built by Muse.
Two screens, just like the design:
  1. Timer screen: a big orange ring counts down around the time left.
  2. Set a time screen: type how long to focus, then start.

Runs on Windows as focustimey.exe (built with PyInstaller) or from
source with any Python 3 that has tkinter (no extra packages needed).
"""

import sys
import tkinter as tk
from tkinter import messagebox

# Colors from the Figma design.
BG = "#E9E9E9"          # light gray background
INK = "#111111"         # near-black text
ORANGE = "#F5820B"      # orange progress ring
ORANGE_DARK = "#D96E00"
RING_BG = "#FFFFFF"      # white circle behind the ring
BUTTON_GRAY = "#D9D9D9"
BUTTON_TEXT = "#111111"

TITLE_FONT = ("Segoe UI", 26, "bold")
HEADER_FONT = ("Segoe UI", 20, "bold")
TIME_FONT = ("Segoe UI", 52, "bold")
BODY_FONT = ("Segoe UI", 14)
SMALL_FONT = ("Segoe UI", 11)
ENTRY_FONT = ("Segoe UI", 28, "bold")
BUTTON_FONT = ("Segoe UI", 14, "bold")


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


class FocusTimer:
    """The focustimey window."""

    def __init__(self, root):
        self.root = root
        self.root.title("focustimey")
        self.root.configure(bg=BG)
        self.root.geometry("900x650")
        self.root.minsize(700, 550)

        self.total = 30          # total seconds for the current session
        self.remaining = 30      # seconds left right now
        self.running = False
        self._after_id = None

        header = tk.Label(root, text="focustimey", font=HEADER_FONT,
                          bg=BG, fg=INK, anchor="w")
        header.pack(fill="x", padx=24, pady=(16, 0))

        self.timer_frame = tk.Frame(root, bg=BG)
        self.setup_frame = tk.Frame(root, bg=BG)
        self._build_timer_screen()
        self._build_setup_screen()
        self.show_timer()

    # -- timer screen -------------------------------------------------
    def _build_timer_screen(self):
        self.canvas = tk.Canvas(self.timer_frame, width=380, height=380,
                                bg=BG, highlightthickness=0)
        self.canvas.pack(pady=(24, 8))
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

    def _draw_ring(self):
        """Draw the white circle and the orange ring for time remaining."""
        self.canvas.delete("all")
        self.canvas.create_oval(30, 30, 350, 350, fill=RING_BG, outline="")
        fraction = self.remaining / self.total if self.total else 0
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
                 bg=BG, fg=INK).pack(pady=(70, 8))
        tk.Label(self.setup_frame,
                 text="How long do you want to focus?",
                 font=BODY_FONT, bg=BG, fg=INK).pack(pady=(0, 24))

        self.time_entry = tk.Entry(self.setup_frame, font=ENTRY_FONT,
                                   justify="center", width=8, relief="solid",
                                   bd=2, highlightthickness=0)
        self.time_entry.insert(0, "0:30")
        self.time_entry.pack(pady=8)
        tk.Label(self.setup_frame, text="minutes:seconds, like 25:00",
                 font=SMALL_FONT, bg=BG, fg="#666666").pack(pady=(4, 20))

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
                  ).pack(pady=(24, 10))
        tk.Button(self.setup_frame, text="Back", font=BUTTON_FONT,
                  bg=BUTTON_GRAY, fg=BUTTON_TEXT, relief="flat",
                  padx=28, pady=10, command=self.show_timer).pack()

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

    # -- timer controls ------------------------------------------------
    def _refresh_display(self):
        self.time_label.config(text=format_time(self.remaining))
        self._draw_ring()
        self.start_button.config(text="Pause" if self.running else "Start")

    def toggle(self):
        if self.running:
            self.pause()
        else:
            self.start()

    def start(self):
        if self.remaining <= 0:
            self.remaining = self.total
        self.running = True
        self.status_label.config(text="Focus! You got this.")
        self._refresh_display()
        self._tick()

    def pause(self):
        self.running = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self.status_label.config(text="Paused. Take a breath.")
        self._refresh_display()

    def reset(self):
        self.pause()
        self.remaining = self.total
        self.status_label.config(text="Ready to focus?")
        self._refresh_display()

    def start_from_setup(self):
        total = parse_time(self.time_entry.get())
        if total is None:
            messagebox.showwarning(
                "focustimey",
                "That time doesn't look right.\nTry minutes:seconds, like 25:00.")
            return
        self.pause()
        self.total = total
        self.remaining = total
        self.show_timer()
        self.start()

    def _tick(self):
        if not self.running:
            return
        if self.remaining <= 0:
            self._finish()
            return
        self._after_id = self.root.after(1000, self._tick_one)

    def _tick_one(self):
        self._after_id = None
        if not self.running:
            return
        self.remaining -= 1
        self._refresh_display()
        if self.remaining <= 0:
            self._finish()
        else:
            self._tick()

    def _finish(self):
        self.running = False
        self.remaining = 0
        self.status_label.config(text="Time's up! Great focus.")
        self._refresh_display()
        self._beep()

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


def main():
    root = tk.Tk()
    FocusTimer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
