"""
ui.py — OpenCV-based UI renderer for the AI Virtual Keyboard.

Draws every visual element onto the webcam frame:
  • Virtual keyboard with hover/click highlighting
  • Typed-text bar
  • FPS counter
  • Hand detection status
  • Typing speed (CPM / WPM)
  • Cursor indicator
  • Click animations (expanding rings)
"""

from __future__ import annotations

import cv2
import numpy as np

import config
from keyboard import Button


class UIRenderer:
    """Renders the complete keyboard UI onto an OpenCV BGR frame."""

    def __init__(self):
        self._font = config.FONT_FACE       # cv2.FONT_HERSHEY_SIMPLEX
        self._font_scale = config.FONT_SCALE
        self._thickness = config.FONT_THICKNESS

    # ──────────────────────────────────────────────────────────────────────────
    # Semi-transparent overlay helpers
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _overlay_rect(
        frame: np.ndarray,
        x: int, y: int, w: int, h: int,
        color: tuple, alpha: float,
    ) -> None:
        """Draw a filled rectangle with transparency onto *frame* in-place."""
        overlay = frame.copy()
        cv2.rectangle(overlay, (x, y), (x + w, y + h), color, cv2.FILLED)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

    @staticmethod
    def _rounded_rect(
        frame: np.ndarray,
        x: int, y: int, w: int, h: int,
        color: tuple,
        radius: int = 10,
        filled: bool = True,
        thickness: int = 2,
    ) -> None:
        """Draw a rounded rectangle on *frame*."""
        # Clamp radius
        radius = min(radius, w // 2, h // 2)

        if filled:
            # Central rectangle
            cv2.rectangle(frame, (x + radius, y), (x + w - radius, y + h), color, cv2.FILLED)
            cv2.rectangle(frame, (x, y + radius), (x + w, y + h - radius), color, cv2.FILLED)
            # Four corner circles
            cv2.circle(frame, (x + radius, y + radius), radius, color, cv2.FILLED)
            cv2.circle(frame, (x + w - radius, y + radius), radius, color, cv2.FILLED)
            cv2.circle(frame, (x + radius, y + h - radius), radius, color, cv2.FILLED)
            cv2.circle(frame, (x + w - radius, y + h - radius), radius, color, cv2.FILLED)
        else:
            # Top
            cv2.line(frame, (x + radius, y), (x + w - radius, y), color, thickness)
            # Bottom
            cv2.line(frame, (x + radius, y + h), (x + w - radius, y + h), color, thickness)
            # Left
            cv2.line(frame, (x, y + radius), (x, y + h - radius), color, thickness)
            # Right
            cv2.line(frame, (x + w, y + radius), (x + w, y + h - radius), color, thickness)
            # Corners
            cv2.ellipse(frame, (x + radius, y + radius), (radius, radius), 180, 0, 90, color, thickness)
            cv2.ellipse(frame, (x + w - radius, y + radius), (radius, radius), 270, 0, 90, color, thickness)
            cv2.ellipse(frame, (x + radius, y + h - radius), (radius, radius), 90, 0, 90, color, thickness)
            cv2.ellipse(frame, (x + w - radius, y + h - radius), (radius, radius), 0, 0, 90, color, thickness)

    # ──────────────────────────────────────────────────────────────────────────
    # Keyboard
    # ──────────────────────────────────────────────────────────────────────────

    def draw_keyboard(
        self,
        frame: np.ndarray,
        buttons: list[Button],
        theme: dict,
    ) -> None:
        """Draw the full virtual keyboard onto *frame*."""
        alpha = theme.get("overlay_alpha", 0.55)

        # Draw a darkened background behind the entire keyboard area
        if buttons:
            x_min = min(b.x for b in buttons) - 15
            y_min = min(b.y for b in buttons) - 15
            x_max = max(b.x + b.w for b in buttons) + 15
            y_max = max(b.y + b.h for b in buttons) + 15
            self._overlay_rect(frame, x_min, y_min,
                               x_max - x_min, y_max - y_min,
                               (20, 20, 25), alpha * 0.6)

        for btn in buttons:
            self._draw_key(frame, btn, theme, alpha)

    def _draw_key(
        self,
        frame: np.ndarray,
        btn: Button,
        theme: dict,
        alpha: float,
    ) -> None:
        """Draw a single key with appropriate state coloring."""
        # Determine colors based on state
        if btn.is_clicked:
            bg = theme["key_click"]
            border = theme["key_click"]
            text_color = (255, 255, 255)
            a = min(1.0, alpha + 0.2)
        elif btn.is_hovered:
            bg = theme["key_hover"]
            border = theme["key_hover"]
            text_color = (255, 255, 255)
            a = min(1.0, alpha + 0.15)
        else:
            bg = theme["special_bg"] if btn.is_special else theme["key_bg"]
            border = theme["key_border"]
            text_color = theme["key_text"]
            a = alpha

        # Semi-transparent filled rounded rect
        overlay = frame.copy()
        self._rounded_rect(overlay, btn.x, btn.y, btn.w, btn.h, bg, radius=8, filled=True)
        cv2.addWeighted(overlay, a, frame, 1 - a, 0, frame)

        # Border
        self._rounded_rect(frame, btn.x, btn.y, btn.w, btn.h,
                           border, radius=8, filled=False, thickness=1)

        # Text centered
        font_scale = self._font_scale * 0.85 if btn.is_special else self._font_scale
        (tw, th), _ = cv2.getTextSize(btn.text, self._font, font_scale, self._thickness)
        tx = btn.x + (btn.w - tw) // 2
        ty = btn.y + (btn.h + th) // 2
        cv2.putText(frame, btn.text, (tx, ty), self._font,
                    font_scale, text_color, self._thickness, cv2.LINE_AA)

    # ──────────────────────────────────────────────────────────────────────────
    # Text Bar
    # ──────────────────────────────────────────────────────────────────────────

    def draw_text_bar(
        self,
        frame: np.ndarray,
        typed_text: str,
        theme: dict,
    ) -> None:
        """Draw a text input bar at the top of the frame."""
        h, w = frame.shape[:2]
        bar_h = 50
        bar_y = 10

        # Background
        self._overlay_rect(frame, 10, bar_y, w - 20, bar_h,
                           theme["text_bar_bg"], 0.75)

        # Border
        cv2.rectangle(frame, (10, bar_y), (w - 10, bar_y + bar_h),
                      theme["key_border"], 1)

        # Text (show last ~60 chars with a blinking cursor)
        display = typed_text[-60:] + "|"
        cv2.putText(frame, display, (20, bar_y + 33), self._font,
                    0.65, theme["text_bar_fg"], 1, cv2.LINE_AA)

        # Label
        cv2.putText(frame, "Typed:", (20, bar_y - 2), self._font,
                    0.4, theme["stats_color"], 1, cv2.LINE_AA)

    # ──────────────────────────────────────────────────────────────────────────
    # HUD Elements
    # ──────────────────────────────────────────────────────────────────────────

    def draw_fps(
        self,
        frame: np.ndarray,
        fps: float,
        theme: dict,
    ) -> None:
        """Draw the FPS counter in the top-right corner."""
        h, w = frame.shape[:2]
        text = f"FPS: {fps:.0f}"
        cv2.putText(frame, text, (w - 140, 30), self._font,
                    0.6, theme["fps_color"], 2, cv2.LINE_AA)

    def draw_hand_status(
        self,
        frame: np.ndarray,
        detected: bool,
        theme: dict,
    ) -> None:
        """Show hand detection status indicator."""
        h, w = frame.shape[:2]
        if detected:
            color = theme["status_ok"]
            text = "Hand Detected"
            # Green dot
            cv2.circle(frame, (w - 160, 52), 6, color, cv2.FILLED)
        else:
            color = theme["status_err"]
            text = "No Hand"
            # Red dot
            cv2.circle(frame, (w - 160, 52), 6, color, cv2.FILLED)

        cv2.putText(frame, text, (w - 148, 57), self._font,
                    0.5, color, 1, cv2.LINE_AA)

    def draw_typing_stats(
        self,
        frame: np.ndarray,
        cpm: float,
        wpm: float,
        theme: dict,
    ) -> None:
        """Display characters/min and words/min."""
        h, w = frame.shape[:2]
        text = f"CPM: {cpm:.0f}  |  WPM: {wpm:.0f}"
        cv2.putText(frame, text, (w - 250, 80), self._font,
                    0.5, theme["stats_color"], 1, cv2.LINE_AA)

    def draw_shift_caps_status(
        self,
        frame: np.ndarray,
        shift_on: bool,
        caps_on: bool,
        theme: dict,
    ) -> None:
        """Show SHIFT / CAPS status indicators."""
        h, w = frame.shape[:2]
        y_base = 105

        if shift_on:
            cv2.putText(frame, "SHIFT ON", (w - 140, y_base), self._font,
                        0.5, (100, 180, 255), 1, cv2.LINE_AA)
        if caps_on:
            offset = 25 if shift_on else 0
            cv2.putText(frame, "CAPS ON", (w - 140, y_base + offset), self._font,
                        0.5, (100, 255, 180), 1, cv2.LINE_AA)

    # ──────────────────────────────────────────────────────────────────────────
    # Cursor
    # ──────────────────────────────────────────────────────────────────────────

    def draw_cursor(
        self,
        frame: np.ndarray,
        x: int, y: int,
        theme: dict,
    ) -> None:
        """Draw a small glowing circle at the smoothed cursor position."""
        color = theme["cursor"]
        # Outer glow
        cv2.circle(frame, (x, y), 14, color, 1, cv2.LINE_AA)
        # Inner dot
        cv2.circle(frame, (x, y), 5, color, cv2.FILLED, cv2.LINE_AA)

    # ──────────────────────────────────────────────────────────────────────────
    # Click Animation
    # ──────────────────────────────────────────────────────────────────────────

    def draw_click_animations(
        self,
        frame: np.ndarray,
        animations: list[dict],
        theme: dict,
    ) -> None:
        """Draw expanding-ring animations from ClickAnimator.update()."""
        color = theme["key_click"]
        for anim in animations:
            radius = anim["radius"]
            progress = anim["progress"]
            # Fade out as ring expands
            alpha_factor = 1.0 - progress
            # Scale color intensity
            c = tuple(int(v * alpha_factor) for v in color)
            thickness = max(1, int(3 * alpha_factor))
            cv2.circle(frame, (anim["x"], anim["y"]), radius,
                       c, thickness, cv2.LINE_AA)

    # ──────────────────────────────────────────────────────────────────────────
    # Click sensitivity indicator
    # ──────────────────────────────────────────────────────────────────────────

    def draw_sensitivity(
        self,
        frame: np.ndarray,
        threshold: int,
        theme: dict,
    ) -> None:
        """Show current click sensitivity in the bottom-left."""
        h, w = frame.shape[:2]
        text = f"Click Dist: {threshold}px"
        cv2.putText(frame, text, (15, h - 15), self._font,
                    0.45, theme["stats_color"], 1, cv2.LINE_AA)

    def draw_theme_indicator(
        self,
        frame: np.ndarray,
        theme_name: str,
        theme: dict,
    ) -> None:
        """Show current theme name."""
        h, w = frame.shape[:2]
        text = f"Theme: {theme_name.capitalize()}  [T to toggle]"
        cv2.putText(frame, text, (15, h - 38), self._font,
                    0.4, theme["stats_color"], 1, cv2.LINE_AA)

    def draw_controls_help(
        self,
        frame: np.ndarray,
        theme: dict,
    ) -> None:
        """Show keyboard shortcut hints."""
        h, w = frame.shape[:2]
        lines = [
            "ESC: Quit  |  T: Theme  |  +/-: Sensitivity",
        ]
        for i, line in enumerate(lines):
            cv2.putText(frame, line, (15, h - 60 - i * 20), self._font,
                        0.38, theme["stats_color"], 1, cv2.LINE_AA)
