# focustimey

A focus timer app. Set a time, watch the orange ring count down, stay focused.

Designed by **Teo (coolboy354059)** in Figma, built by Muse.

## Get the app (Windows)

Download **focustimey.exe** from the latest
[Release](../../releases/latest), double-click it, and it just runs.
No install needed.

## How it works

- **Timer screen**: a big orange ring counts down around the time left.
- **Set a time screen**: type a time like `25:00`, or tap a quick pick
  (`0:30`, `5:00`, `10:00`, `25:00`), then hit **Start focus**.
- **Start / Pause / Reset** buttons control the countdown.
- When time runs out it says "Time's up!" and beeps.

## Run from source

Needs Python 3 with tkinter (comes with normal Python on Windows).
No extra packages needed.

```text
python focustimey.py
```

## Build the exe yourself

The GitHub workflow in `.github/workflows/build-exe.yml` builds it on
Windows with PyInstaller on every push to `main`. Pushing a tag like
`v1.0.0` also publishes a Release with the exe attached.
