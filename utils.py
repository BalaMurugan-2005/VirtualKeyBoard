"""
utils.py — Utility classes and helpers for the AI Virtual Keyboard.

Provides:
  • FPSCounter        — rolling-window FPS measurement
  • TypingStats       — characters-per-minute / words-per-minute tracker
  • CursorSmoother    — moving-average jitter filter for (x, y) positions
  • ClickAnimator     — timestamp-driven expanding-ring click animations
  • Sound helpers     — generate synthetic click WAV & async playback via pygame
"""

import math
import os
import struct
import time
import wave
from collections import deque

import config

# ─── Sound System ─────────────────────────────────────────────────────────────

_sound_initialized = False
_click_sound = None


def generate_click_sound(path: str) -> None:
    """Generate a synthetic mechanical-click WAV file (~50 ms burst).

    Creates a short sine-wave pulse that ramps up quickly and decays,
    producing a crisp click. No external dependencies needed.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)

    sample_rate = 44100
    duration = 0.05  # 50 ms
    frequency = 1800  # Hz — slightly metallic tone
    num_samples = int(sample_rate * duration)
    max_amplitude = 28000  # 16-bit signed

    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        # Envelope: fast attack, exponential decay
        envelope = math.exp(-t * 80) * min(1.0, t * 500)
        value = int(max_amplitude * envelope * math.sin(2 * math.pi * frequency * t))
        # Add a secondary harmonic for richness
        value += int(max_amplitude * 0.3 * envelope * math.sin(2 * math.pi * frequency * 2.5 * t))
        value = max(-32768, min(32767, value))
        samples.append(value)

    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def init_sound(sound_path: str = None) -> None:
    """Initialize pygame mixer and load the click sound."""
    global _sound_initialized, _click_sound

    if not config.SOUND_ENABLED:
        return

    if sound_path is None:
        sound_path = config.CLICK_SOUND_PATH

    # Generate the click WAV if it doesn't exist
    if not os.path.exists(sound_path):
        generate_click_sound(sound_path)

    try:
        import pygame
        pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
        _click_sound = pygame.mixer.Sound(sound_path)
        _click_sound.set_volume(0.5)
        _sound_initialized = True
    except Exception as e:
        print(f"[utils] Sound init failed: {e}")
        _sound_initialized = False


def play_click_sound() -> None:
    """Play the click sound asynchronously (non-blocking)."""
    if _sound_initialized and _click_sound is not None:
        _click_sound.play()


# ─── FPS Counter ──────────────────────────────────────────────────────────────


class FPSCounter:
    """Measures frames-per-second using a rolling window of timestamps."""

    def __init__(self, window: int = 30):
        self._timestamps: deque = deque(maxlen=window)
        self._fps: float = 0.0

    def update(self) -> float:
        """Call once per frame. Returns the current FPS."""
        now = time.perf_counter()
        self._timestamps.append(now)
        if len(self._timestamps) >= 2:
            elapsed = self._timestamps[-1] - self._timestamps[0]
            if elapsed > 0:
                self._fps = (len(self._timestamps) - 1) / elapsed
        return self._fps

    @property
    def fps(self) -> float:
        return self._fps


# ─── Typing Stats ─────────────────────────────────────────────────────────────


class TypingStats:
    """Tracks characters typed and computes CPM / WPM in real time."""

    WORD_LENGTH = 5  # standard "word" = 5 characters

    def __init__(self):
        self._char_count: int = 0
        self._start_time: float = 0.0
        self._active: bool = False

    def record_char(self) -> None:
        """Call when a character (or space) is successfully typed."""
        if not self._active:
            self._start_time = time.perf_counter()
            self._active = True
        self._char_count += 1

    def reset(self) -> None:
        self._char_count = 0
        self._active = False

    @property
    def cpm(self) -> float:
        """Characters per minute."""
        if not self._active or self._char_count == 0:
            return 0.0
        elapsed = time.perf_counter() - self._start_time
        if elapsed <= 0:
            return 0.0
        return (self._char_count / elapsed) * 60

    @property
    def wpm(self) -> float:
        """Words per minute (1 word = 5 chars)."""
        return self.cpm / self.WORD_LENGTH


# ─── Cursor Smoother ──────────────────────────────────────────────────────────


class CursorSmoother:
    """Moving-average filter that smooths (x, y) positions to reduce jitter."""

    def __init__(self, window: int = None):
        if window is None:
            window = config.SMOOTHING_WINDOW
        self._window: int = window
        self._xs: deque = deque(maxlen=window)
        self._ys: deque = deque(maxlen=window)

    def update(self, x: int, y: int) -> tuple[int, int]:
        """Add a new raw position and return the smoothed position."""
        self._xs.append(x)
        self._ys.append(y)
        sx = int(sum(self._xs) / len(self._xs))
        sy = int(sum(self._ys) / len(self._ys))
        return sx, sy

    def reset(self) -> None:
        self._xs.clear()
        self._ys.clear()


# ─── Click Animator ───────────────────────────────────────────────────────────


class ClickAnimator:
    """Manages expanding-ring animations triggered by key clicks.

    Each animation is a dict with {x, y, start_time}.
    Call ``update()`` every frame to get a list of active animations
    with their progress (0.0 → 1.0).
    """

    def __init__(self, duration: float = None, max_radius: int = None):
        if duration is None:
            duration = config.CLICK_ANIM_DURATION
        if max_radius is None:
            max_radius = config.CLICK_ANIM_MAX_RADIUS
        self._duration = duration
        self._max_radius = max_radius
        self._anims: list[dict] = []

    def trigger(self, x: int, y: int) -> None:
        """Start a new click animation at (x, y)."""
        self._anims.append({"x": x, "y": y, "start": time.perf_counter()})

    def update(self) -> list[dict]:
        """Return list of active anims: [{x, y, progress, radius}].

        Removes expired animations automatically.
        """
        now = time.perf_counter()
        active = []
        for anim in self._anims:
            elapsed = now - anim["start"]
            if elapsed < self._duration:
                progress = elapsed / self._duration
                radius = int(self._max_radius * progress)
                active.append({
                    "x": anim["x"],
                    "y": anim["y"],
                    "progress": progress,
                    "radius": radius,
                })
        self._anims = [a for a in self._anims
                       if (now - a["start"]) < self._duration]
        return active
