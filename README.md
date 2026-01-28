# SenseiSpeech

Premium voice-to-text that rivals [Wispr Flow](https://wisprflow.ai/).

**Click. Speak. Type.**

## Features

- **JOATMOB Floating Button** - Branded button with visual states, always accessible
- **Global Hotkey** - `Ctrl+Shift+Space` from any application
- **Local Whisper** - Privacy-first transcription using pywhispercpp
- **Smart Cleanup** - Removes filler words ("um", "uh"), fixes contractions
- **Universal Typing** - Transcribed text typed into any active window

## Quick Start

```bash
cd C:\Dev\SenseiSpeech
uv sync
uv run python -m senseispeech.main
```

## Usage

1. Click the floating terracotta button (or press `Ctrl+Shift+Space`)
2. Speak naturally - button pulses while recording
3. Click again to stop - button shows spinning arc while transcribing
4. Text is automatically typed into your active window

## System Tray Menu

Right-click the tray icon:
- **Status** - Ready / Recording / Transcribing
- **Settings** - Configure Whisper model and hotkey
- **Quit** - Exit application

## Settings

| Setting | Options | Default |
|---------|---------|---------|
| Whisper Model | tiny.en (39MB), base.en (142MB), small.en (466MB), medium.en (1.5GB) | base.en |
| Hotkey | Any key combination | Ctrl+Shift+Space |

Larger models = more accurate but slower. `base.en` recommended.

## How It Compares to Wispr Flow

| Feature | SenseiSpeech | Wispr Flow |
|---------|--------------|------------|
| Voice-to-text | Yes | Yes |
| Filler removal | Yes | Yes |
| Correction handling | Yes | Yes |
| Works in any app | Yes | Yes |
| Local/Private | Yes | No (cloud) |
| Free | Yes | $8/month |
| Open source | Yes | No |

## Architecture

```
senseispeech/
├── main.py              # Application orchestration
├── voice.py             # Audio recording (sounddevice)
├── transcribe.py        # Whisper transcription (pywhispercpp)
├── cleanup.py           # Text cleanup and formatting
├── typer.py             # Clipboard-based typing to active window
├── ui.py                # System tray, toast notifications, settings dialog
└── components/
    └── joatmob_button.py    # JOATMOB branded floating button
```

## Tech Stack

- **PyQt6** - Desktop GUI framework
- **pywhispercpp** - Local Whisper (Python 3.12 compatible)
- **sounddevice** - Audio recording
- **keyboard** - Global hotkey registration
- **pyautogui/pyperclip** - Clipboard-based typing

## JOATMOB Brand

| Color | Hex | Usage |
|-------|-----|-------|
| Terracotta | #9A7066 | Primary accent, buttons |
| Charcoal | #3D3B38 | Text |
| Warm Linen | #F4F3EE | Backgrounds |
| Soft Stone | #A39E93 | Borders |
| Deep Charcoal | #2D2926 | Dark mode |

## Building Executable

Create a standalone Windows executable using PyInstaller:

```bash
# Install PyInstaller (one time)
pip install pyinstaller

# Build single .exe file (slower startup, single file distribution)
python package.py

# Or build folder bundle (faster startup, easier to debug)
python package.py --onedir
```

Output:
- Single file: `dist/SenseiSpeech.exe`
- Folder bundle: `dist/SenseiSpeech/SenseiSpeech.exe`

Notes:
- Whisper models are NOT bundled - they download on first run (~150MB for base.en)
- Models are stored in: `~/.senseispeech/models/`
- User data is stored in: `./user_data/`

## Requirements

- Python 3.11+
- Windows (macOS/Linux: not tested)
- Microphone

## License

Proprietary - JOATMOB / Jokemode
