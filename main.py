#!/usr/bin/env python3
# =============================================================================
# main.py — Superpower Hands
# Real-time hand gesture detection with cinematic visual effects
# =============================================================================
#
# Controls:
#   Q / ESC  →  quit
#   R        →  reset all effects
#   C        →  toggle cinematic background darkening
#
# Gestures mapped to effects:
#   Open palm  →  Pulsing energy aura
#   Fist       →  Rising fire particles
#   Pointing   →  Glowing laser beam
#   Peace ✌️   →  Electric lightning sparks
# =============================================================================

import sys
import os
import time

import cv2

# Ensure the project root is in PYTHONPATH when running from a sub-directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.config          import Config
from modules.hand_tracking   import HandTracker
from modules.gesture         import GestureClassifier
from modules.effects         import EffectsRenderer
from modules.ui              import UIOverlay
from modules.sound_manager   import SoundManager


# =============================================================================
# Helpers
# =============================================================================

def open_camera(config: Config) -> cv2.VideoCapture:
    """Open the default webcam and apply preferred resolution / FPS."""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        # Try index 1 (external webcam on some machines)
        cap = cv2.VideoCapture(1)
    if not cap.isOpened():
        print('[ERROR] Could not open any webcam.  '
              'Check that the camera is connected and not in use.')
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS,          config.TARGET_FPS)
    return cap


def compute_fps(timestamps: list[float]) -> float:
    """Return FPS as frames in the last 1-second window."""
    now = time.time()
    timestamps.append(now)
    # Keep only the last second
    while timestamps and now - timestamps[0] > 1.0:
        timestamps.pop(0)
    return float(len(timestamps))


# =============================================================================
# Main loop
# =============================================================================

def main() -> None:
    print('=' * 60)
    print('  ✨  Superpower Hands  ✨')
    print('=' * 60)
    print('  Gestures:')
    print('    Open palm  → Energy Aura')
    print('    Fist       → Fire Power')
    print('    Pointing   → Laser Beam')
    print('    Peace ✌️   → Electric Sparks')
    print()
    print('  Controls: Q/ESC = Quit | R = Reset | C = Cinematic')
    print('=' * 60)

    # ── Initialise subsystems ──────────────────────────────────────────────
    config   = Config()
    cap      = open_camera(config)

    tracker  = HandTracker(
        max_hands            = config.MAX_HANDS,
        detection_confidence = config.DETECTION_CONFIDENCE,
        tracking_confidence  = config.TRACKING_CONFIDENCE,
    )

    # One GestureClassifier per possible hand slot for independent smoothing
    classifiers = [GestureClassifier(config.GESTURE_HISTORY_SIZE)
                   for _ in range(config.MAX_HANDS)]

    renderer = EffectsRenderer(config)
    ui       = UIOverlay(config)
    sound    = SoundManager(enabled=config.SOUND_ENABLED)

    fps_timestamps: list[float] = []
    prev_gestures:  list[str]   = []

    cv2.namedWindow('✨ Superpower Hands ✨', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('✨ Superpower Hands ✨', config.FRAME_WIDTH, config.FRAME_HEIGHT)

    # ── Frame loop ─────────────────────────────────────────────────────────
    while True:
        ret, frame = cap.read()
        if not ret:
            print('[WARN] Empty frame — retrying…')
            continue

        # Mirror the frame so it behaves like a selfie / mirror view
        frame = cv2.flip(frame, 1)

        # ── Hand detection ──────────────────────────────────────────────────
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        hands     = tracker.process(frame_rgb, frame)   # draws skeleton in-place

        # ── Cinematic background darkening ──────────────────────────────────
        if hands and config.CINEMATIC_MODE:
            renderer.apply_background_darken(frame, hands)

        # ── Per-frame effect update (physics, timers) ───────────────────────
        renderer.update()

        # ── Classify & render per hand ──────────────────────────────────────
        current_gestures: list[str] = []

        for hand_idx, hand in enumerate(hands):
            clf     = classifiers[hand_idx % config.MAX_HANDS]
            gesture = clf.classify(hand['landmarks'])
            current_gestures.append(gesture)

            # Trigger sound on gesture transition
            prev = prev_gestures[hand_idx] if hand_idx < len(prev_gestures) else ''
            if gesture != prev:
                sound.play(gesture)

            # Apply the visual superpower effect
            renderer.apply_effect(frame, hand, gesture)

        # ── Fade out fire if fist is gone ──────────────────────────────────
        if not any(g == 'fist' for g in current_gestures):
            renderer.fade_fire()

        prev_gestures = current_gestures

        # ── FPS ────────────────────────────────────────────────────────────
        fps = compute_fps(fps_timestamps)

        # ── HUD ────────────────────────────────────────────────────────────
        ui.draw(frame, fps, current_gestures, len(hands), config.CINEMATIC_MODE)

        # ── Display ────────────────────────────────────────────────────────
        cv2.imshow('✨ Superpower Hands ✨', frame)

        # ── Keyboard input ─────────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF

        if key in (ord('q'), 27):          # Q or ESC
            print('\n[INFO] Quitting…')
            break

        elif key == ord('r'):              # R – reset
            renderer.reset()
            for clf in classifiers:
                clf.reset()
            print('[INFO] Effects reset.')

        elif key == ord('c'):              # C – toggle cinematic
            config.CINEMATIC_MODE = not config.CINEMATIC_MODE
            state = 'ON' if config.CINEMATIC_MODE else 'OFF'
            print(f'[INFO] Cinematic mode {state}.')

    # ── Teardown ───────────────────────────────────────────────────────────
    tracker.close()
    cap.release()
    cv2.destroyAllWindows()
    sound.cleanup()
    print('[INFO] Session ended.')


# =============================================================================
if __name__ == '__main__':
    main()
