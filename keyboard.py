"""
keyboard.py — Virtual keyboard data model and hit-testing.

Defines ``Button`` (a single key) and ``VirtualKeyboard`` which builds
the full QWERTY layout, handles hover/click hit-testing, and manages
Shift / Caps Lock state transitions.
"""

from __future__ import annotations

import config


class Button:
    """A single virtual key with geometry, label, and visual state."""

    __slots__ = (
        "x", "y", "w", "h",
        "text", "key_code",
        "is_special", "is_hovered", "is_clicked",
    )

    def __init__(
        self,
        x: int, y: int,
        w: int, h: int,
        text: str,
        key_code: str,
        is_special: bool = False,
    ):
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.text = text          # display label
        self.key_code = key_code  # pyautogui key name or character
        self.is_special = is_special
        self.is_hovered = False
        self.is_clicked = False

    def contains(self, px: int, py: int) -> bool:
        """Return True if (px, py) is inside this key's bounding box."""
        return (self.x <= px <= self.x + self.w
                and self.y <= py <= self.y + self.h)

    @property
    def center(self) -> tuple[int, int]:
        return self.x + self.w // 2, self.y + self.h // 2

    def __repr__(self) -> str:
        return f"Button({self.text!r}, pos=({self.x},{self.y}))"


class VirtualKeyboard:
    """Full QWERTY virtual keyboard with layout, state, and hit-testing.

    Keyboard layout (5 rows):
        Row 0:  1  2  3  4  5  6  7  8  9  0
        Row 1:  Q  W  E  R  T  Y  U  I  O  P
        Row 2:   A  S  D  F  G  H  J  K  L
        Row 3:    Z  X  C  V  B  N  M
        Row 4:  SHIFT  CAPS  [  SPACE  ]  BKSP  ENTER
    """

    def __init__(self, frame_w: int, frame_h: int):
        self._frame_w = frame_w
        self._frame_h = frame_h

        # State
        self._shift_active = False
        self._caps_active = False
        self._theme_name: str = config.DEFAULT_THEME

        # Build buttons
        self._buttons: list[Button] = []
        self._build_layout()

    # ──────────────────────────────────────────────────────────────────────────
    # Layout builder
    # ──────────────────────────────────────────────────────────────────────────

    def _build_layout(self) -> None:
        """Create all Button objects positioned relative to the frame size."""
        self._buttons.clear()

        kw = config.KEY_WIDTH
        kh = config.KEY_HEIGHT
        gap = config.KEY_GAP

        # Vertical start
        start_y = int(self._frame_h * config.KEYBOARD_OFFSET_Y_RATIO)

        rows = config.KEYBOARD_ROWS  # list of lists of chars

        for row_idx, row_chars in enumerate(rows):
            row_width = len(row_chars) * kw + (len(row_chars) - 1) * gap
            start_x = (self._frame_w - row_width) // 2
            y = start_y + row_idx * (kh + gap)

            for col_idx, char in enumerate(row_chars):
                x = start_x + col_idx * (kw + gap)
                display = self._display_char(char)
                key_code = display.lower() if display.isalpha() else display
                self._buttons.append(
                    Button(x, y, kw, kh, display, key_code)
                )

        # Special-key row
        special_row_y = start_y + len(rows) * (kh + gap)
        self._build_special_row(special_row_y, kw, kh, gap)

    def _build_special_row(
        self, y: int, kw: int, kh: int, gap: int,
    ) -> None:
        """Add SHIFT, CAPS, SPACE, BKSP, ENTER to the bottom row."""
        specs = config.SPECIAL_KEYS
        # total width of special row
        total_w = sum(int(kw * mult) for _, _, mult in specs) + (len(specs) - 1) * gap
        start_x = (self._frame_w - total_w) // 2
        x = start_x

        for label, key_name, mult in specs:
            w = int(kw * mult)
            self._buttons.append(
                Button(x, y, w, kh, label, key_name, is_special=True)
            )
            x += w + gap

    # ──────────────────────────────────────────────────────────────────────────
    # Character display (Shift / Caps)
    # ──────────────────────────────────────────────────────────────────────────

    def _display_char(self, char: str) -> str:
        """Return the character as it should appear given Shift/Caps state."""
        if char.isalpha():
            if self._shift_active or self._caps_active:
                return char.upper()
            return char.upper()  # display is always uppercase on keys
        if self._shift_active and char in config.SHIFT_MAP:
            return config.SHIFT_MAP[char]
        return char

    def _actual_char(self, button: Button) -> str:
        """Return the character that should actually be typed."""
        text = button.text
        if button.is_special:
            return button.key_code  # "space", "backspace", etc.

        if text.isalpha():
            if self._shift_active or self._caps_active:
                return text.upper()
            else:
                return text.lower()
        # Number row with shift
        if self._shift_active and text in config.SHIFT_MAP.values():
            return text  # already the shifted symbol
        if self._shift_active:
            return config.SHIFT_MAP.get(text, text)
        return text

    # ──────────────────────────────────────────────────────────────────────────
    # Hit testing
    # ──────────────────────────────────────────────────────────────────────────

    def get_hovered_key(self, px: int, py: int) -> Button | None:
        """Return the key under (px, py), or None."""
        # Reset all hover states first
        for btn in self._buttons:
            btn.is_hovered = False
        for btn in self._buttons:
            if btn.contains(px, py):
                btn.is_hovered = True
                return btn
        return None

    def process_click(self, button: Button) -> dict:
        """Process a click on *button*. Returns action dict.

        Returns
        -------
        dict with keys:
            "type"  : "char" | "special"
            "key"   : str — the pyautogui key name or character to type
            "label" : str — display label for the text bar
        """
        if button.key_code == "shift":
            self._shift_active = not self._shift_active
            self._rebuild_display()
            return {"type": "special", "key": "shift",
                    "label": f"SHIFT {'ON' if self._shift_active else 'OFF'}"}

        if button.key_code == "capslock":
            self._caps_active = not self._caps_active
            self._rebuild_display()
            return {"type": "special", "key": "capslock",
                    "label": f"CAPS {'ON' if self._caps_active else 'OFF'}"}

        if button.key_code in ("space", "backspace", "enter"):
            result = {
                "type": "special",
                "key": button.key_code,
                "label": button.text,
            }
            # Auto-release shift after pressing a key (standard shift behavior)
            if self._shift_active:
                self._shift_active = False
                self._rebuild_display()
            return result

        # Regular character
        char = self._actual_char(button)
        result = {
            "type": "char",
            "key": char,
            "label": char,
        }
        # Auto-release shift after one character
        if self._shift_active:
            self._shift_active = False
            self._rebuild_display()
        return result

    def _rebuild_display(self) -> None:
        """Update display text of all non-special buttons after state change."""
        for btn in self._buttons:
            if btn.is_special:
                continue
            original = btn.key_code  # stored as lowercase letter or digit
            if original.isalpha():
                if self._shift_active or self._caps_active:
                    btn.text = original.upper()
                else:
                    btn.text = original.upper()  # keys always show uppercase
                # update the keycode for typing
            elif original.isdigit():
                if self._shift_active:
                    btn.text = config.SHIFT_MAP.get(original, original)
                else:
                    btn.text = original

    # ──────────────────────────────────────────────────────────────────────────
    # Properties
    # ──────────────────────────────────────────────────────────────────────────

    @property
    def buttons(self) -> list[Button]:
        return self._buttons

    @property
    def shift_active(self) -> bool:
        return self._shift_active

    @property
    def caps_active(self) -> bool:
        return self._caps_active

    @property
    def theme_name(self) -> str:
        return self._theme_name

    @theme_name.setter
    def theme_name(self, name: str) -> None:
        if name in config.THEMES:
            self._theme_name = name

    def toggle_theme(self) -> str:
        """Switch between dark ↔ light. Returns new theme name."""
        self._theme_name = "light" if self._theme_name == "dark" else "dark"
        return self._theme_name

    @property
    def theme(self) -> dict:
        """Return the current theme color dict."""
        return config.THEMES[self._theme_name]

    @property
    def keyboard_bounds(self) -> tuple[int, int, int, int]:
        """Return (x_min, y_min, x_max, y_max) bounding box of all keys."""
        if not self._buttons:
            return 0, 0, 0, 0
        x_min = min(b.x for b in self._buttons)
        y_min = min(b.y for b in self._buttons)
        x_max = max(b.x + b.w for b in self._buttons)
        y_max = max(b.y + b.h for b in self._buttons)
        return x_min, y_min, x_max, y_max
