# 🤖 AI Virtual Keyboard — Hand Gesture Typing

Type on a virtual QWERTY keyboard displayed on your screen using only **hand gestures** captured by your webcam. No physical keyboard needed!

![Python](https://img.shields.io/badge/Python-3.9+-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-orange)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🖐️ Hand Tracking | Real-time 21-landmark detection via MediaPipe |
| ⌨️ QWERTY Keyboard | Full keyboard with numbers, letters, and special keys |
| 👆 Hover Detection | Keys highlight when your index finger hovers over them |
| 🤏 Pinch Click | Thumb-index pinch gesture triggers key press |
| ⌨️ Real Typing | Keystrokes sent to any focused app (Notepad, VS Code, Chrome...) |
| ⬅️ Backspace | Delete characters |
| ⏎ Enter | Press Enter |
| ⇧ Shift | Toggle uppercase + symbols (auto-releases) |
| 🔠 Caps Lock | Toggle persistent caps |
| 📊 FPS Counter | Real-time frame rate display |
| 🖐️ Hand Status | Shows detection confidence |
| ⏱️ Typing Speed | Live CPM and WPM stats |
| 🎨 Dark/Light Theme | Toggle with `T` key |
| 🔊 Click Sound | Mechanical click sound effect |
| 🎯 Smooth Cursor | Moving-average jitter filter |
| 🎚️ Adjustable Sensitivity | `+`/`-` keys to tune click distance |
| 💫 Click Animations | Expanding ring on each key press |

---

## 🛠️ Installation

### Prerequisites
- Python 3.9+
- A webcam

### Setup

```bash
# Clone or navigate to the project directory
cd VirtualKeyboard

# Install dependencies
pip install -r requirements.txt
```

---

## 🚀 Usage

```bash
# Run with defaults (dark theme, webcam 0)
python main.py

# Light theme
python main.py --theme light

# Custom click sensitivity (lower = more sensitive)
python main.py --threshold 25

# Use a different webcam
python main.py --webcam 1

# Disable click sounds
python main.py --no-sound

# Custom resolution
python main.py --width 1920 --height 1080
```

### In-App Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `ESC` | Quit |
| `T` | Toggle dark/light theme |
| `+` / `=` | Increase click sensitivity (lower threshold) |
| `-` / `_` | Decrease click sensitivity (higher threshold) |

---

## 🎮 How to Type

1. **Run** the app → webcam opens with keyboard overlay
2. **Show your hand** in front of the camera
3. **Move your index finger** over a key → it highlights
4. **Pinch** your thumb and index finger together → key is pressed
5. Open Notepad / any text editor and watch the letters appear!

---

## 📁 Project Structure

```
VirtualKeyboard/
├── main.py            # Entry point — main loop
├── config.py          # Configuration constants & layouts
├── hand_tracking.py   # MediaPipe hand detection wrapper
├── keyboard.py        # Virtual keyboard model & hit-testing
├── ui.py              # OpenCV UI rendering
├── utils.py           # FPS, stats, sound, cursor smoother
├── assets/
│   └── click.wav      # Auto-generated click sound
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

---

## ⚙️ Configuration

Edit `config.py` to customize:

| Parameter | Default | Description |
|-----------|---------|-------------|
| `CLICK_THRESHOLD` | `30` | Pixel distance for click detection |
| `CLICK_COOLDOWN` | `0.40` | Seconds between clicks (debounce) |
| `SMOOTHING_WINDOW` | `5` | Cursor smoothing filter size |
| `HAND_DETECTION_CONFIDENCE` | `0.7` | MediaPipe detection confidence |
| `WEBCAM_WIDTH` / `HEIGHT` | `1280×720` | Capture resolution |
| `SOUND_ENABLED` | `True` | Enable/disable click sounds |
| `DEFAULT_THEME` | `dark` | Starting theme |

---

## 🔧 Troubleshooting

| Issue | Solution |
|-------|----------|
| Webcam not opening | Try `--webcam 1` or check camera permissions |
| Low FPS | Reduce resolution with `--width 640 --height 480` |
| Accidental clicks | Increase threshold: `--threshold 40` |
| Missed clicks | Decrease threshold: `--threshold 20` |
| No sound | Check `pygame` installation: `pip install pygame` |
| Import errors | Reinstall: `pip install -r requirements.txt` |

---

## 📄 License

This project is for educational purposes.
