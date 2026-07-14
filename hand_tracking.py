"""
hand_tracking.py — MediaPipe hand detection wrapper.

Encapsulates all hand landmark detection logic using the legacy
``mp.solutions.hands`` API. Provides clean methods to:
  • Detect hands in a BGR frame
  • Extract finger-tip positions (index, thumb)
  • Compute distances for click detection
  • Draw landmarks for debug visualisation
"""

import math
from collections import deque

import cv2
import mediapipe as mp
import numpy as np

import config


class HandTracker:
    """Wraps MediaPipe Hands for single-hand landmark detection."""

    # MediaPipe landmark indices
    INDEX_TIP = 8
    THUMB_TIP = 4
    MIDDLE_TIP = 12

    def __init__(
        self,
        max_hands: int = None,
        detection_confidence: float = None,
        tracking_confidence: float = None,
    ):
        if max_hands is None:
            max_hands = config.MAX_HANDS
        if detection_confidence is None:
            detection_confidence = config.HAND_DETECTION_CONFIDENCE
        if tracking_confidence is None:
            tracking_confidence = config.HAND_TRACKING_CONFIDENCE

        self._mp_hands = mp.solutions.hands
        self._mp_draw = mp.solutions.drawing_utils
        self._mp_styles = mp.solutions.drawing_styles

        self._hands = self._mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )

        self._last_landmarks = None
        self._detected = False

    # ──────────────────────────────────────────────────────────────────────────
    # Core detection
    # ──────────────────────────────────────────────────────────────────────────

    def detect(self, frame: np.ndarray):
        """Process a BGR frame and return (landmarks_list, detected_bool).

        ``landmarks_list`` is a list of ``NormalizedLandmark`` objects (21 items)
        for the first detected hand, or ``None`` if no hand found.
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False          # perf hint for MediaPipe
        results = self._hands.process(rgb)
        rgb.flags.writeable = True

        if results.multi_hand_landmarks:
            self._last_landmarks = results.multi_hand_landmarks[0]
            self._detected = True
        else:
            self._last_landmarks = None
            self._detected = False

        return self._last_landmarks, self._detected

    # ──────────────────────────────────────────────────────────────────────────
    # Landmark extraction helpers (return pixel coordinates)
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def _landmark_px(landmark, w: int, h: int) -> tuple[int, int]:
        """Convert a normalised landmark to pixel coordinates."""
        return int(landmark.x * w), int(landmark.y * h)

    def get_index_tip(self, landmarks, w: int, h: int) -> tuple[int, int]:
        """Return (x, y) pixel position of the index finger tip."""
        return self._landmark_px(landmarks.landmark[self.INDEX_TIP], w, h)

    def get_thumb_tip(self, landmarks, w: int, h: int) -> tuple[int, int]:
        """Return (x, y) pixel position of the thumb tip."""
        return self._landmark_px(landmarks.landmark[self.THUMB_TIP], w, h)

    # ──────────────────────────────────────────────────────────────────────────
    # Distance / click
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    def get_distance(p1: tuple[int, int], p2: tuple[int, int]) -> float:
        """Euclidean distance between two (x, y) points."""
        return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

    def is_clicking(
        self,
        landmarks,
        w: int,
        h: int,
        threshold: float = None,
    ) -> bool:
        """Return True if thumb and index finger tips are closer than *threshold* px."""
        if threshold is None:
            threshold = config.CLICK_THRESHOLD
        idx = self.get_index_tip(landmarks, w, h)
        thb = self.get_thumb_tip(landmarks, w, h)
        return self.get_distance(idx, thb) < threshold

    def get_pinch_center(
        self, landmarks, w: int, h: int,
    ) -> tuple[int, int]:
        """Return the midpoint between thumb and index tips."""
        ix, iy = self.get_index_tip(landmarks, w, h)
        tx, ty = self.get_thumb_tip(landmarks, w, h)
        return (ix + tx) // 2, (iy + ty) // 2

    # ──────────────────────────────────────────────────────────────────────────
    # Drawing
    # ──────────────────────────────────────────────────────────────────────────

    def draw_landmarks(self, frame: np.ndarray, landmarks) -> None:
        """Draw the 21-point hand skeleton on *frame*."""
        if landmarks is None:
            return
        self._mp_draw.draw_landmarks(
            frame,
            landmarks,
            self._mp_hands.HAND_CONNECTIONS,
            self._mp_styles.get_default_hand_landmarks_style(),
            self._mp_styles.get_default_hand_connections_style(),
        )

    # ──────────────────────────────────────────────────────────────────────────
    # Properties / cleanup
    # ──────────────────────────────────────────────────────────────────────────

    @property
    def detected(self) -> bool:
        return self._detected

    def close(self) -> None:
        """Release MediaPipe resources."""
        self._hands.close()
