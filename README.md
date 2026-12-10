# focustimey

A focus timer app. Set a time, watch the orange ring count down, stay focused.

Designed and published by **Teo (coolboy354059)** in Figma, built by Muse.

## Get the app (Windows)

Download **focustimey.exe** from the latest
[Release](../../releases/latest), double-click it, and it just runs.
No install needed.

## How it works

- **Timer screen**: a big orange ring counts down around the time left.
- **Set a time screen**: type a time like `25:00`, or tap a quick pick
  (`0:30`, `5:00`, `10:00`, `25:00`), then hit **Start focus**.
- **Start / Pause / Reset** buttons control the countdown.
- **It keeps working when closed**: closing the window hides it to the
  system tray and the timer keeps counting. If you quit the app or
  restart the PC, reopening it picks the timer up where it left off.
- **Focus music**: hit **Play focus music** to open a focus playlist in
  Spotify, or tick the box on the set-a-time screen to open it
  automatically when a session starts. You can paste any Spotify
  playlist link there.
- **When time runs out** it says "Time's up!", beeps, pops the window
  back up, and offers a 5 minute break. It also keeps track of how many
  minutes you focused today.

## Run from source

Needs Python 3 with tkinter (comes with normal Python on Windows).
Install the extras for the tray icon and focus music link:

```text
pip install -r requirements.txt
python focustimey.py
```

Without Pillow and pystray the app still works, it just quits instead
of hiding to the tray when closed.

## Build the exe yourself

The GitHub workflow in `.github/workflows/build-exe.yml` builds it on
Windows with PyInstaller on every push to `main`. Pushing a tag like
`v1.1.0` also publishes a Release with the exe attached.
