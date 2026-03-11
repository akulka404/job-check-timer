# Job Search Timer ⏰

A compact, always-on-top desktop widget that reminds you to search for jobs every 10 minutes.
Built with Python 3 and PyQt5, designed for macOS with a translucent "productivity lamp" aesthetic.

## Features

- **10-minute countdown** — circular gradient progress ring with centered timer digits
- **Start / Pause / Reset** controls
- **Minimize to edge** — collapses to a 56×56 pill on the nearest screen edge; click to expand
- **Lock position** (green dot) — prevents accidental dragging
- **Always-on-top toggle** (blue dot) — pin/unpin the widget above other windows
- **Draggable** — grab anywhere to reposition
- **Desktop notification + sound** when time's up (macOS native `osascript` + Glass.aiff)
- **Motivational quotes** — cycles through encouraging messages on each completion
- **Auto-expands on alert** — pops back open from minimized state when timer hits zero
- **Border pulse** — widget border pulses rose when timer completes until dismissed
- **No Dock / Cmd+Tab clutter** — uses Cocoa `NSApplicationActivationPolicyAccessory`
- **Compact form factor** — 240×310 expanded, 56×56 minimized

## Title Bar Controls

The title bar has four traffic-light dots (left to right):

| Dot     | Color         | Action                                      |
|---------|---------------|---------------------------------------------|
| Close   | Rose/red      | Quits the application                       |
| Minimize| Amber/yellow  | Collapses widget to a small circle on the screen edge |
| Lock    | Green         | Toggles drag lock (dims when locked)        |
| Pin     | Blue/indigo   | Toggles always-on-top (dims when unpinned)  |

## Quick Start

### Option A — macOS App Bundle (recommended, no Terminal window)

Build the `.app` once:

```bash
chmod +x build_app.sh
./build_app.sh
```

Then drag **Job Timer.app** to your Dock or Applications folder. Click to launch silently.

> If you move the project folder, re-run `./build_app.sh` to rebuild with updated paths.

### Option B — Run from Terminal

```bash
source venv/bin/activate
python3 timer.py
```

## First-Time Setup

```bash
# Create a virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Requires **Python 3.10+** and **macOS** (uses native notifications and Cocoa APIs).

## Project Structure

```
├── timer.py           # Main widget — all UI, timer logic, and rendering
├── launch_timer.py    # Bootstrap launcher for .app (bypasses venv activation)
├── build_app.sh       # Script to build/rebuild the macOS .app bundle
├── requirements.txt   # Python dependencies (PyQt5)
├── .gitignore         # Ignores venv/, .app bundle, caches
└── README.md          # This file
```

## How It Works

- **timer.py** — A frameless PyQt5 widget with custom `QPainter` rendering for the
  circular progress ring (conical gradient arc + radial glow). The window uses
  `Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint` and hides from Dock via the
  Cocoa Objective-C runtime (`ctypes`).

- **launch_timer.py** — A bootstrap script that manually adds the venv's
  `site-packages` to `sys.path` (avoiding `pyvenv.cfg` permission errors when
  launched from a sandboxed `.app` bundle), then executes `timer.py`.

- **build_app.sh** — Uses `osacompile` to create a native macOS `.app` bundle that
  runs an AppleScript `do shell script` command to launch Python detached. Clears
  quarantine attributes and ad-hoc codesigns the bundle.