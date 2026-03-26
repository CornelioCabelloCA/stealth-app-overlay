# Stealth App Overlay (Gemini Vision)

## What it is
This is a small **always-on-top** desktop overlay that uses **Google Gemini Vision** to look at your screen (via screenshot) and generate a helpful answer.

It runs as a **tray app** and supports global hotkeys:
- `Ctrl+Shift+Z` : Capture screenshot + ask Gemini
- `Ctrl+Shift+G` : Toggle Ghost Mode (click-through)
- `Alt+↑ / Alt+↓` : Scroll the active tab

## Stealth / “hide from browser” behavior
- **Ghost Mode (click-through)**: when enabled, the overlay window becomes non-interactive so clicks go to whatever is underneath (e.g. your browser).
- **Hotkeys are suppressed**: global hotkeys are registered with `keyboard.add_hotkey(..., suppress=True)` so the keystrokes don’t get forwarded into the active window (your browser won’t receive `Ctrl+Shift+Z`, etc.).
- **Windows display affinity**: the app uses `SetWindowDisplayAffinity` to reduce accidental capture/recording (best-effort; behavior depends on OS / capture method).

## How it works
The app has two modes:
- **Screenshot mode** (default): a **Brain → Body** pipeline
  - Brain identifies the problem/steps (without computing)
  - Body follows those steps and computes the final answer
- **Type a question mode**: a single Gemini call using your text question

For screenshots, it captures the screen, downscales it for speed, and uploads it as **JPEG** to the model.

## Features
- Always-on-top frameless overlay window
- Streaming responses (updates while the model generates)
- Math rendering via KaTeX
- Markdown rendering with code + syntax highlighting
- Optional context file (PDF / images / text)
- Fast global hotkeys

## Setup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Create `settings.json` from the example:
   - Copy `settings.example.json` to `settings.json`
   - Paste your Gemini API key

## Run
### From source (dev)
```bash
pythonw app.py
```

### Using the hotkeys
- Use `Ctrl+Shift+Z` to capture and answer from the current screen.
- The overlay will appear automatically and update with the model output.

## Notes / Privacy
- Your screenshots are sent to the configured Gemini model.
- Keep `settings.json` out of GitHub (the repo includes `settings.example.json`).

## License
MIT

