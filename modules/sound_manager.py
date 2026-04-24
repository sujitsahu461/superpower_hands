# =============================================================================
# sound_manager.py — Optional sound effects via pygame.mixer
# =============================================================================
# Plays a looping sound when a new gesture is detected.
# Gracefully no-ops if pygame is not installed or sounds/ files are missing.
#
# To add sound files, place WAV/OGG files at:
#   sounds/aura.wav   (or .ogg)
#   sounds/fire.wav
#   sounds/laser.wav
#   sounds/sparks.wav
#
# Royalty-free sources: freesound.org, pixabay.com/sound-effects
# =============================================================================

import os


class SoundManager:
    """
    Manages per-gesture audio.

    On construction:
        • Attempts to import pygame and initialise pygame.mixer.
        • Loads sound files if they exist.

    If anything fails the manager silently disables itself so the rest
    of the system is unaffected.
    """

    SOUND_MAP = {
        'open_palm': ['sounds/aura.wav',   'sounds/aura.ogg'],
        'fist':      ['sounds/fire.wav',   'sounds/fire.ogg'],
        'pointing':  ['sounds/laser.wav',  'sounds/laser.ogg'],
        'peace':     ['sounds/sparks.wav', 'sounds/sparks.ogg'],
    }

    def __init__(self, enabled: bool = True):
        self._enabled  = enabled
        self._mixer    = None
        self._sounds: dict = {}
        self._channel  = None
        self._last_gesture: str = ''

        if not enabled:
            return

        try:
            import pygame
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            self._mixer = pygame.mixer
            self._load_sounds()
            print('[Sound] pygame mixer initialised.')
        except ImportError:
            print('[Sound] pygame not found — sound disabled.  '
                  'pip install pygame to enable.')
        except Exception as exc:
            print(f'[Sound] Initialisation failed: {exc}')

    # ── Internal ───────────────────────────────────────────────────────────────

    def _load_sounds(self) -> None:
        for gesture, paths in self.SOUND_MAP.items():
            for path in paths:
                if os.path.exists(path):
                    try:
                        self._sounds[gesture] = self._mixer.Sound(path)
                        break                   # stop at first found file
                    except Exception as exc:
                        print(f'[Sound] Could not load {path}: {exc}')

    # ── Public API ─────────────────────────────────────────────────────────────

    def play(self, gesture: str) -> None:
        """
        Start playing the sound for *gesture* if it has changed.
        The previous sound is faded out.  Loops continuously.
        """
        if not self._mixer or gesture == self._last_gesture or gesture == 'unknown':
            return

        self._last_gesture = gesture

        # Stop whatever is playing
        if self._channel and self._channel.get_busy():
            self._channel.fadeout(150)

        if gesture in self._sounds:
            try:
                self._channel = self._sounds[gesture].play(loops=-1, fade_ms=200)
            except Exception:
                pass

    def stop(self) -> None:
        """Stop all audio immediately."""
        if self._mixer:
            try:
                self._mixer.stop()
            except Exception:
                pass

    def cleanup(self) -> None:
        """Release pygame.mixer resources on exit."""
        self.stop()
        if self._mixer:
            try:
                self._mixer.quit()
            except Exception:
                pass
