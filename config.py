"""
config.py — Central configuration for the AI Virtual Keyboard.

All tunable parameters, keyboard layouts, color themes, and key mappings
are defined here so every other module can import from a single source.
"""

import os

# ──────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CLICK_SOUND_PATH = os.path.join(ASSETS_DIR, "click.wav")

# ──────────────────────────────────────────────
# Webcam
# ──────────────────────────────────────────────
WEBCAM_ID = 0
WEBCAM_WIDTH = 1280
WEBCAM_HEIGHT = 720

# ──────────────────────────────────────────────
# MediaPipe Hand Detection
# ──────────────────────────────────────────────
MAX_HANDS = 1
HAND_DETECTION_CONFIDENCE = 0.7
HAND_TRACKING_CONFIDENCE = 0.5

# ──────────────────────────────────────────────
# Click / Gesture
# ──────────────────────────────────────────────
CLICK_THRESHOLD = 30          # px distance between thumb & index to trigger click
CLICK_COOLDOWN = 0.40         # seconds between consecutive clicks (debounce)
SMOOTHING_WINDOW = 5          # moving-average window for cursor position

# ──────────────────────────────────────────────
# Keyboard Layout Geometry
# ──────────────────────────────────────────────
KEY_WIDTH = 65
KEY_HEIGHT = 60
KEY_GAP = 8                   # gap between keys
KEYBOARD_PADDING_TOP = 20     # space above the keyboard block
KEYBOARD_OFFSET_Y_RATIO = 0.38  # keyboard starts at this fraction of frame height

# ──────────────────────────────────────────────
# Font
# ──────────────────────────────────────────────
FONT_FACE = 0                 # cv2.FONT_HERSHEY_SIMPLEX
FONT_SCALE = 0.6
FONT_THICKNESS = 2

# ──────────────────────────────────────────────
# Performance
# ──────────────────────────────────────────────
FPS_TARGET = 60

# ──────────────────────────────────────────────
# Sound
# ──────────────────────────────────────────────
SOUND_ENABLED = True

# ──────────────────────────────────────────────
# Default Theme
# ──────────────────────────────────────────────
DEFAULT_THEME = "dark"

# ──────────────────────────────────────────────
# Keyboard Rows — characters only (special keys handled separately)
# ──────────────────────────────────────────────
KEYS_ROW_NUMBERS = list("1234567890")
KEYS_ROW_1 = list("QWERTYUIOP")
KEYS_ROW_2 = list("ASDFGHJKL")
KEYS_ROW_3 = list("ZXCVBNM")

KEYBOARD_ROWS = [
    KEYS_ROW_NUMBERS,
    KEYS_ROW_1,
    KEYS_ROW_2,
    KEYS_ROW_3,
]

# Special keys on the bottom row (label, pyautogui key name, width multiplier)
SPECIAL_KEYS = [
    ("SHIFT", "shift", 1.6),
    ("CAPS", "capslock", 1.4),
    ("SPACE", "space", 4.5),
    ("BKSP", "backspace", 1.6),
    ("ENTER", "enter", 1.6),
]

# ──────────────────────────────────────────────
# Shift Mappings  (number row → shifted symbols)
# ──────────────────────────────────────────────
SHIFT_MAP = {
    "1": "!", "2": "@", "3": "#", "4": "$", "5": "%",
    "6": "^", "7": "&", "8": "*", "9": "(", "0": ")",
}

# ──────────────────────────────────────────────
# Color Themes  (BGR format for OpenCV)
# ──────────────────────────────────────────────
THEMES = {
    "dark": {
        "key_bg":        (50,  50,  55),
        "key_border":    (70,  70,  80),
        "key_text":      (220, 220, 220),
        "key_hover":     (180, 120, 60),    # warm blue-orange accent
        "key_click":     (80,  200, 100),   # green flash
        "special_bg":    (60,  50,  70),
        "text_bar_bg":   (35,  35,  40),
        "text_bar_fg":   (200, 200, 200),
        "cursor":        (0,   180, 255),   # orange cursor
        "status_ok":     (0,   200, 100),
        "status_err":    (60,  60,  220),
        "fps_color":     (0,   220, 220),
        "stats_color":   (200, 180, 100),
        "overlay_alpha": 0.55,
    },
    "light": {
        "key_bg":        (230, 230, 235),
        "key_border":    (180, 180, 190),
        "key_text":      (40,  40,  40),
        "key_hover":     (255, 180, 100),
        "key_click":     (100, 220, 120),
        "special_bg":    (210, 210, 220),
        "text_bar_bg":   (245, 245, 248),
        "text_bar_fg":   (30,  30,  30),
        "cursor":        (255, 140, 0),
        "status_ok":     (0,   180, 80),
        "status_err":    (0,   0,   200),
        "fps_color":     (180, 100, 0),
        "stats_color":   (120, 100, 40),
        "overlay_alpha": 0.70,
    },
}

# ──────────────────────────────────────────────
# Click Animation
# ──────────────────────────────────────────────
CLICK_ANIM_DURATION = 0.25    # seconds for the expanding-ring animation
CLICK_ANIM_MAX_RADIUS = 30   # max radius of the ring
