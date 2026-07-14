"""
main.py — Entry point for the AI Virtual Keyboard.

Orchestrates webcam capture, hand tracking, keyboard interaction,
keystroke simulation, and UI rendering in a real-time main loop.

Usage:
    python main.py
    python main.py --theme light
    python main.py --threshold 25
    python main.py --webcam 1

Keyboard shortcuts (while running):
    ESC       — Quit
    T         — Toggle dark/light theme
    +  / =    — Increase click sensitivity (lower threshold)
    -  / _    — Decrease click sensitivity (higher threshold)
"""

from __future__ import annotations

import argparse
import sys
import time

import cv2
import numpy as np
import pyautogui

import config
from hand_tracking import HandTracker
from keyboard import VirtualKeyboard
from ui import UIRenderer
from utils import (
    ClickAnimator,
    CursorSmoother,
    FPSCounter,
    TypingStats,
    init_sound,
    play_click_sound,
)

# Disable PyAutoGUI's pause between actions for responsiveness
pyautogui.PAUSE = 0.0
# Keep the fail-safe (move mouse to corner to abort)
pyautogui.FAILSAFE = True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AI Virtual Keyboard — type using hand gestures",
    )
    parser.add_argument(
        "--webcam", type=int, default=config.WEBCAM_ID,
        help=f"Webcam device index (default: {config.WEBCAM_ID})",
    )
    parser.add_argument(
        "--theme", type=str, default=config.DEFAULT_THEME,
        choices=["dark", "light"],
        help=f"Color theme (default: {config.DEFAULT_THEME})",
    )
    parser.add_argument(
        "--threshold", type=int, default=config.CLICK_THRESHOLD,
        help=f"Click distance threshold in px (default: {config.CLICK_THRESHOLD})",
    )
    parser.add_argument(
        "--width", type=int, default=config.WEBCAM_WIDTH,
        help=f"Webcam width (default: {config.WEBCAM_WIDTH})",
    )
    parser.add_argument(
        "--height", type=int, default=config.WEBCAM_HEIGHT,
        help=f"Webcam height (default: {config.WEBCAM_HEIGHT})",
    )
    parser.add_argument(
        "--no-sound", action="store_true",
        help="Disable click sounds",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # ── Configuration overrides ───────────────────────────────────────────
    click_threshold = args.threshold
    if args.no_sound:
        config.SOUND_ENABLED = False

    # ── Initialize subsystems ─────────────────────────────────────────────
    print("[main] Initializing hand tracker...")
    tracker = HandTracker()

    print("[main] Initializing sound system...")
    init_sound()

    print("[main] Opening webcam...")
    cap = cv2.VideoCapture(args.webcam)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)

    if not cap.isOpened():
        print(f"[ERROR] Cannot open webcam {args.webcam}")
        sys.exit(1)

    # Read one frame to get actual dimensions
    ret, frame = cap.read()
    if not ret:
        print("[ERROR] Cannot read from webcam")
        cap.release()
        sys.exit(1)
    frame_h, frame_w = frame.shape[:2]
    print(f"[main] Webcam resolution: {frame_w}x{frame_h}")

    # ── Build keyboard and UI ─────────────────────────────────────────────
    keyboard = VirtualKeyboard(frame_w, frame_h)
    keyboard.theme_name = args.theme

    renderer = UIRenderer()
    smoother = CursorSmoother()
    fps_counter = FPSCounter()
    typing_stats = TypingStats()
    click_animator = ClickAnimator()

    # ── State ─────────────────────────────────────────────────────────────
    typed_text = ""
    last_click_time = 0.0
    window_name = "AI Virtual Keyboard"

    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, frame_w, frame_h)

    print("[main] Running... Press ESC to quit.")
    print("[main] Shortcuts: T=theme, +/-=sensitivity")

    # ── Main Loop ─────────────────────────────────────────────────────────
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[WARN] Frame read failed, retrying...")
                continue

            # Mirror the frame for natural interaction
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]

            # Update FPS
            fps = fps_counter.update()

            # ── Hand Detection ────────────────────────────────────────────
            landmarks, detected = tracker.detect(frame)

            hovered_key = None
            cursor_x, cursor_y = 0, 0

            if detected and landmarks is not None:
                # Draw hand skeleton (subtle)
                tracker.draw_landmarks(frame, landmarks)

                # Get smoothed cursor position (index finger tip)
                raw_x, raw_y = tracker.get_index_tip(landmarks, w, h)
                cursor_x, cursor_y = smoother.update(raw_x, raw_y)

                # Hit-test: which key is the cursor over?
                hovered_key = keyboard.get_hovered_key(cursor_x, cursor_y)

                # ── Click Detection ───────────────────────────────────────
                now = time.perf_counter()
                clicking = tracker.is_clicking(landmarks, w, h, click_threshold)

                if (clicking
                        and hovered_key is not None
                        and (now - last_click_time) >= config.CLICK_COOLDOWN):

                    last_click_time = now
                    hovered_key.is_clicked = True

                    # Process the key action
                    action = keyboard.process_click(hovered_key)

                    # Simulate the keystroke
                    if action["type"] == "char":
                        char = action["key"]
                        try:
                            pyautogui.write(char, interval=0.0)
                        except Exception:
                            pyautogui.press(char)
                        typed_text += char
                        typing_stats.record_char()

                    elif action["type"] == "special":
                        key = action["key"]
                        if key == "space":
                            pyautogui.press("space")
                            typed_text += " "
                            typing_stats.record_char()
                        elif key == "backspace":
                            pyautogui.press("backspace")
                            typed_text = typed_text[:-1] if typed_text else ""
                        elif key == "enter":
                            pyautogui.press("enter")
                            typed_text += "\n"
                            typing_stats.record_char()
                        # shift / capslock are handled in keyboard.process_click

                    # Sound + animation
                    play_click_sound()
                    bx, by = hovered_key.center
                    click_animator.trigger(bx, by)

            else:
                # No hand detected — reset hover states
                for btn in keyboard.buttons:
                    btn.is_hovered = False
                smoother.reset()

            # ── Drawing ───────────────────────────────────────────────────
            theme = keyboard.theme

            # Keyboard overlay
            renderer.draw_keyboard(frame, keyboard.buttons, theme)

            # Text bar
            renderer.draw_text_bar(frame, typed_text, theme)

            # Cursor
            if detected:
                renderer.draw_cursor(frame, cursor_x, cursor_y, theme)

            # Click animations
            anims = click_animator.update()
            if anims:
                renderer.draw_click_animations(frame, anims, theme)

            # HUD
            renderer.draw_fps(frame, fps, theme)
            renderer.draw_hand_status(frame, detected, theme)
            renderer.draw_typing_stats(frame, typing_stats.cpm,
                                       typing_stats.wpm, theme)
            renderer.draw_shift_caps_status(frame, keyboard.shift_active,
                                            keyboard.caps_active, theme)
            renderer.draw_sensitivity(frame, click_threshold, theme)
            renderer.draw_theme_indicator(frame, keyboard.theme_name, theme)
            renderer.draw_controls_help(frame, theme)

            # Reset click visual state after drawing
            for btn in keyboard.buttons:
                btn.is_clicked = False

            # ── Display ───────────────────────────────────────────────────
            cv2.imshow(window_name, frame)

            # ── Keyboard Shortcuts ────────────────────────────────────────
            key = cv2.waitKey(1) & 0xFF

            if key == 27:  # ESC
                print("[main] ESC pressed — exiting.")
                break
            elif key == ord("t") or key == ord("T"):
                new_theme = keyboard.toggle_theme()
                print(f"[main] Theme switched to: {new_theme}")
            elif key in (ord("+"), ord("=")):
                click_threshold = max(10, click_threshold - 5)
                print(f"[main] Click threshold: {click_threshold}px")
            elif key in (ord("-"), ord("_")):
                click_threshold = min(80, click_threshold + 5)
                print(f"[main] Click threshold: {click_threshold}px")

    except KeyboardInterrupt:
        print("\n[main] Interrupted.")

    finally:
        # ── Cleanup ───────────────────────────────────────────────────────
        print("[main] Cleaning up...")
        cap.release()
        tracker.close()
        cv2.destroyAllWindows()
        try:
            import pygame
            pygame.mixer.quit()
        except Exception:
            pass

    print("[main] Done.")


if __name__ == "__main__":
    main()
