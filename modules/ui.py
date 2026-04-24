# =============================================================================
# ui.py — Heads-Up Display (HUD) overlay
# =============================================================================
# Draws all text and panel UI elements directly onto the live frame.
# Uses semi-transparent panels, drop-shadows, and colour-coded labels.
# =============================================================================

import cv2
import numpy as np
import time


class UIOverlay:
    """
    Renders the HUD onto a BGR frame in-place.

    Elements drawn:
        top-left     FPS counter (green / amber / red based on performance)
        top-centre   Current gesture label with colour coding
        top-right    Number of hands detected
        bottom-left  Keyboard controls legend
        bottom-right Gesture → effect cheat-sheet
        bottom-centre Session uptime timer
    """

    FONT_REG  = cv2.FONT_HERSHEY_SIMPLEX
    FONT_BOLD = cv2.FONT_HERSHEY_DUPLEX

    def __init__(self, config):
        self.cfg        = config
        self.start_time = time.time()

    # ── Internal drawing helpers ───────────────────────────────────────────────

    @staticmethod
    def _panel(frame: np.ndarray, x: int, y: int,
               w: int, h: int, alpha: float = 0.60,
               fill: tuple = (15, 15, 15),
               border: tuple = (80, 80, 80)) -> None:
        """Draw a semi-transparent filled rectangle with a 1px border."""
        roi     = frame[y:y+h, x:x+w]
        overlay = roi.copy()
        overlay[:] = fill
        cv2.addWeighted(overlay, alpha, roi, 1.0 - alpha, 0, roi)
        cv2.rectangle(frame, (x, y), (x+w-1, y+h-1), border, 1, cv2.LINE_AA)

    @staticmethod
    def _text(frame: np.ndarray, text: str, pos: tuple,
              font, scale: float, color: tuple, thickness: int = 1) -> None:
        """Draw anti-aliased text with a dark drop shadow for readability."""
        sx, sy = pos[0] + 2, pos[1] + 2
        cv2.putText(frame, text, (sx, sy), font, scale,
                    (0, 0, 0), thickness + 1, cv2.LINE_AA)
        cv2.putText(frame, text, pos,      font, scale,
                    color, thickness, cv2.LINE_AA)

    # ── Public draw method ─────────────────────────────────────────────────────

    def draw(self, frame: np.ndarray, fps: float,
             gestures: list[str], num_hands: int,
             cinematic: bool = True) -> None:
        """
        Draw the full HUD on *frame* in-place.

        Args:
            frame:      BGR frame to annotate.
            fps:        Current frames-per-second.
            gestures:   List of gesture strings (one per detected hand).
            num_hands:  Total number of detected hands.
            cinematic:  Whether cinematic mode is active.
        """
        h_f, w_f = frame.shape[:2]

        # ── FPS (top-left) ──────────────────────────────────────────────────
        fps_color = ((0, 255, 80) if fps >= 24 else
                     (0, 200, 255) if fps >= 15 else (0, 60, 255))
        self._panel(frame, 10, 10, 148, 36)
        self._text(frame, f'FPS: {fps:4.1f}',
                   (20, 34), self.FONT_BOLD, 0.65, fps_color, 2)

        # ── Gesture label (top-centre) ─────────────────────────────────────
        if gestures:
            primary = gestures[0]
            label   = self.cfg.GESTURE_LABELS.get(primary, 'UNKNOWN')
            icon    = self.cfg.GESTURE_ICONS.get(primary,  '[?]')
            color   = self.cfg.GESTURE_COLORS.get(primary, (200, 200, 200))
            display = f'{icon} {label}'

            (tw, th), _ = cv2.getTextSize(display, self.FONT_BOLD, 0.80, 2)
            tx = (w_f - tw) // 2
            self._panel(frame, tx - 14, 10, tw + 28, 44)
            self._text(frame, display, (tx, 38), self.FONT_BOLD, 0.80, color, 2)

            # Second hand label (if present)
            if num_hands > 1 and len(gestures) > 1:
                g2     = gestures[1]
                l2     = self.cfg.GESTURE_LABELS.get(g2, 'UNKNOWN')
                c2     = self.cfg.GESTURE_COLORS.get(g2, (180, 180, 180))
                sub    = f'Hand 2: {l2}'
                (sw, _), _ = cv2.getTextSize(sub, self.FONT_REG, 0.50, 1)
                self._text(frame, sub, ((w_f - sw) // 2, 62),
                           self.FONT_REG, 0.50, c2, 1)

        else:
            msg = 'SHOW YOUR HAND'
            (mw, _), _ = cv2.getTextSize(msg, self.FONT_BOLD, 0.85, 2)
            mx = (w_f - mw) // 2
            self._panel(frame, mx - 14, 10, mw + 28, 44)
            self._text(frame, msg, (mx, 38), self.FONT_BOLD, 0.85, (160, 160, 160), 2)

        # ── Hands counter (top-right) ──────────────────────────────────────
        if num_hands > 0:
            htxt = f'Hands: {num_hands}'
            (hw_, _), _ = cv2.getTextSize(htxt, self.FONT_REG, 0.60, 1)
            self._panel(frame, w_f - hw_ - 24, 10, hw_ + 16, 33)
            self._text(frame, htxt, (w_f - hw_ - 16, 31),
                       self.FONT_REG, 0.60, (200, 200, 200), 1)

        # ── Keyboard controls (bottom-left) ───────────────────────────────
        controls = [
            ('[Q] / ESC  Quit',          (160, 160, 160)),
            ('[R]        Reset effects',  (160, 160, 160)),
            ('[C]        Cinematic ' + ('ON' if cinematic else 'OFF'),
             (80, 255, 160) if cinematic else (100, 100, 100)),
        ]
        ctrl_h = len(controls) * 22 + 12
        self._panel(frame, 10, h_f - ctrl_h - 12, 210, ctrl_h)
        for i, (txt, col) in enumerate(controls):
            self._text(frame, txt, (18, h_f - ctrl_h + i * 22 + 8),
                       self.FONT_REG, 0.44, col, 1)

        # ── Gesture cheat-sheet (bottom-right) ────────────────────────────
        guide = [
            ('Open Palm', 'Energy Aura'),
            ('Fist',      'Fire Power'),
            ('Point',     'Laser Beam'),
            ('Peace',     'Elec. Sparks'),
        ]
        gw, gh = 218, len(guide) * 22 + 26
        gx = w_f - gw - 12
        gy = h_f - gh - 12
        self._panel(frame, gx, gy, gw, gh)
        self._text(frame, 'GESTURES', (gx + 10, gy + 18),
                   self.FONT_BOLD, 0.52, (220, 210, 100), 1)
        for i, (gname, ename) in enumerate(guide):
            self._text(frame, f'{gname:<10}-> {ename}',
                       (gx + 10, gy + 36 + i * 22),
                       self.FONT_REG, 0.42, (170, 170, 170), 1)

        # ── Session uptime (bottom-centre) ────────────────────────────────
        elapsed  = int(time.time() - self.start_time)
        uptime   = f'{elapsed // 60:02d}:{elapsed % 60:02d}'
        (uw, _), _ = cv2.getTextSize(uptime, self.FONT_REG, 0.50, 1)
        self._text(frame, uptime, ((w_f - uw) // 2, h_f - 10),
                   self.FONT_REG, 0.50, (120, 120, 120), 1)
