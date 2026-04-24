# =============================================================================
# gesture.py — Rule-based hand gesture classifier
# =============================================================================
# Uses MediaPipe landmark positions to determine which gesture is shown.
# A short history buffer smooths rapid label changes (prevents flicker).
#
# Landmark reference (MediaPipe numbering):
#
#   0  WRIST
#   1–4   THUMB  (CMC → MCP → IP → TIP)
#   5–8   INDEX  (MCP → PIP → DIP → TIP)
#   9–12  MIDDLE (MCP → PIP → DIP → TIP)
#  13–16  RING   (MCP → PIP → DIP → TIP)
#  17–20  PINKY  (MCP → PIP → DIP → TIP)
# =============================================================================

from collections import Counter


# ── Landmark indices ───────────────────────────────────────────────────────────
WRIST = 0

THUMB_CMC, THUMB_MCP, THUMB_IP, THUMB_TIP           = 1, 2, 3, 4
INDEX_MCP,  INDEX_PIP,  INDEX_DIP,  INDEX_TIP        = 5, 6, 7, 8
MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP       = 9, 10, 11, 12
RING_MCP,   RING_PIP,   RING_DIP,   RING_TIP         = 13, 14, 15, 16
PINKY_MCP,  PINKY_PIP,  PINKY_DIP,  PINKY_TIP        = 17, 18, 19, 20


class GestureClassifier:
    """
    Classifies a single hand's gesture from MediaPipe landmarks.

    Recognised gestures
    -------------------
    open_palm  – 3 or more non-thumb fingers extended
    fist       – all fingers curled (0 extended)
    pointing   – only index finger extended
    peace      – index + middle extended, ring + pinky curled
    unknown    – anything else

    Each classifier instance maintains its own smoothing history so two
    hands can be classified independently.
    """

    GESTURES = ('open_palm', 'fist', 'pointing', 'peace', 'unknown')

    def __init__(self, history_size: int = 7):
        self._history: list[str] = []
        self._history_size = history_size

    # ── Private helpers ────────────────────────────────────────────────────────

    @staticmethod
    def _finger_up(lm, tip: int, pip: int) -> bool:
        """
        A finger is 'up' when its tip is higher on the screen than its PIP joint.
        In image space, *smaller y → higher on screen*, so tip.y < pip.y = extended.
        """
        return lm[tip].y < lm[pip].y

    @staticmethod
    def _thumb_open(lm) -> bool:
        """
        Thumb open check: the tip is farther laterally from the wrist than the MCP.
        Works after horizontal mirroring (selfie view).
        """
        wrist = lm[WRIST]
        mcp   = lm[THUMB_MCP]
        tip   = lm[THUMB_TIP]
        return abs(tip.x - wrist.x) > abs(mcp.x - wrist.x) + 0.02

    def _raw_classify(self, landmarks) -> str:
        """Single-frame classification without smoothing."""
        lm = landmarks

        index  = self._finger_up(lm, INDEX_TIP,  INDEX_PIP)
        middle = self._finger_up(lm, MIDDLE_TIP, MIDDLE_PIP)
        ring   = self._finger_up(lm, RING_TIP,   RING_PIP)
        pinky  = self._finger_up(lm, PINKY_TIP,  PINKY_PIP)

        up_count = sum([index, middle, ring, pinky])

        if up_count == 0:
            return 'fist'
        if index and not middle and not ring and not pinky:
            return 'pointing'
        if index and middle and not ring and not pinky:
            return 'peace'
        if up_count >= 3:
            return 'open_palm'
        return 'unknown'

    # ── Public API ─────────────────────────────────────────────────────────────

    def classify(self, landmarks) -> str:
        """
        Classify gesture and return a smoothed label.

        Args:
            landmarks: MediaPipe NormalizedLandmarkList (.landmark list)

        Returns:
            Gesture string: one of GESTURES.
        """
        raw = self._raw_classify(landmarks)

        self._history.append(raw)
        if len(self._history) > self._history_size:
            self._history.pop(0)

        # Majority vote over the recent history window
        return Counter(self._history).most_common(1)[0][0]

    def reset(self) -> None:
        """Clear smoothing history."""
        self._history.clear()
