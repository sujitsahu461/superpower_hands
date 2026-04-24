# =============================================================================
# hand_tracking.py — MediaPipe hand detection & landmark extraction
# =============================================================================
# Wraps MediaPipe Hands into a clean interface that returns structured dicts
# one per detected hand, ready for gesture classification and effect rendering.
# =============================================================================

import cv2
import mediapipe as mp
import numpy as np
import math


class HandTracker:
    """
    Detects hands in an RGB frame and returns structured data per hand.

    Returned dict keys:
        landmarks      – raw NormalizedLandmarkList (MediaPipe object, 0-1 coords)
        landmarks_px   – list of (x, y) tuples in pixel space
        bbox           – (x_min, y_min, width, height) bounding box with padding
        center         – (x, y) palm centre (landmark #9, middle-finger MCP)
        handedness     – 'Left' or 'Right'
    """

    # Landmark indices for quick reference by the rest of the system
    WRIST            = 0
    THUMB_TIP        = 4
    INDEX_TIP        = 8
    MIDDLE_TIP       = 12
    RING_TIP         = 16
    PINKY_TIP        = 20

    def __init__(self,
                 max_hands: int = 2,
                 detection_confidence: float = 0.70,
                 tracking_confidence: float  = 0.70):

        self._mp_hands = mp.solutions.hands
        self._draw     = mp.solutions.drawing_utils
        self._styles   = mp.solutions.drawing_styles

        self._hands = self._mp_hands.Hands(
            static_image_mode       = False,
            max_num_hands           = max_hands,
            min_detection_confidence = detection_confidence,
            min_tracking_confidence  = tracking_confidence,
        )

    # ── Public API ────────────────────────────────────────────────────────────

    def process(self, frame_rgb: np.ndarray, frame_bgr: np.ndarray) -> list[dict]:
        """
        Run hand detection on *frame_rgb*, draw skeleton on *frame_bgr* in-place.

        Args:
            frame_rgb:  BGR frame flipped to RGB (MediaPipe input).
            frame_bgr:  Original BGR frame used for drawing and output.

        Returns:
            List of hand-data dicts (one per detected hand, empty list if none).
        """
        results = self._hands.process(frame_rgb)
        hands_data: list[dict] = []

        if not results.multi_hand_landmarks:
            return hands_data

        h, w = frame_bgr.shape[:2]

        for hand_lm, handedness_info in zip(
            results.multi_hand_landmarks,
            results.multi_handedness,
        ):
            # ── Convert to pixel coordinates ──────────────────────────────
            lm_px = [
                (int(lm.x * w), int(lm.y * h))
                for lm in hand_lm.landmark
            ]

            # ── Bounding box (padded) ─────────────────────────────────────
            xs = [p[0] for p in lm_px]
            ys = [p[1] for p in lm_px]
            pad = 24
            x_min = max(0,     min(xs) - pad)
            y_min = max(0,     min(ys) - pad)
            x_max = min(w - 1, max(xs) + pad)
            y_max = min(h - 1, max(ys) + pad)
            bbox = (x_min, y_min, x_max - x_min, y_max - y_min)

            # ── Palm centre (landmark 9 sits at the middle-finger MCP,
            #    a stable palm reference point) ───────────────────────────
            center = lm_px[9]

            hands_data.append({
                'landmarks'   : hand_lm.landmark,   # raw mediapipe landmarks
                'landmarks_px': lm_px,
                'bbox'        : bbox,
                'center'      : center,
                'handedness'  : handedness_info.classification[0].label,
            })

            # ── Draw skeleton (subtle, semi-transparent) ──────────────────
            self._draw.draw_landmarks(
                frame_bgr,
                hand_lm,
                self._mp_hands.HAND_CONNECTIONS,
                self._styles.get_default_hand_landmarks_style(),
                self._styles.get_default_hand_connections_style(),
            )

        return hands_data

    def close(self) -> None:
        """Release MediaPipe internal resources."""
        self._hands.close()
