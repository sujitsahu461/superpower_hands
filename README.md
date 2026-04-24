# ✨ Superpower Hands

Real-time hand gesture detection with cinematic visual superpower effects, built with Python, OpenCV, and MediaPipe.

---

## Gesture → Effect Map

| Gesture | Effect | Description |
|---|---|---|
| ✋ Open Palm | **Energy Aura** | Pulsing golden/cyan glow rings + rotating orbs + fingertip tendrils |
| ✊ Fist | **Fire Power** | Upward fire particle stream (white → orange → red) |
| ☝️ Pointing | **Laser Beam** | Glowing red laser from index fingertip to screen edge |
| ✌️ Peace | **Electric Sparks** | Recursive lightning arcs between fingers + radiating branches |

---

## Requirements

- Python 3.10 (Strictly required for MediaPipe legacy solutions on Windows)
- Webcam (built-in or USB)
- Works on Windows, macOS, Linux

---

## Installation

```bash
# 1 — Clone or download the project folder
cd superpower_hands

# 2 — (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate.bat       # Windows CMD
.venv\Scripts\Activate.ps1       # Windows PowerShell

# 3 — Install dependencies
pip install -r requirements.txt

# pygame is optional (sound effects only)
# Remove it from requirements.txt if you don't need sound
```

### Dependencies

```
opencv-python>=4.8.0
mediapipe>=0.10.0
numpy>=1.24.0
pygame>=2.5.0        # optional — sound effects
```

---

## How to Run

```bash
python main.py
```

The application opens a fullscreen window with your mirrored webcam feed.

---

## Keyboard Controls

| Key | Action |
|---|---|
| `Q` or `ESC` | Quit |
| `R` | Reset all effects |
| `C` | Toggle cinematic background darkening |

---

## Optional Sound Effects

Place WAV or OGG files in a `sounds/` folder next to `main.py`:

```
sounds/
  aura.wav     ← open palm sound
  fire.wav     ← fist sound
  laser.wav    ← pointing sound
  sparks.wav   ← peace sound
```

Royalty-free sound sources: [freesound.org](https://freesound.org) · [pixabay.com/sound-effects](https://pixabay.com/sound-effects)

---

## Project Structure

```
superpower_hands/
├── main.py                   # Entry point & main camera loop
├── requirements.txt
├── README.md
├── sounds/                   # (optional) WAV/OGG sound files
└── modules/
    ├── config.py             # All tunable constants (colours, speeds, counts)
    ├── hand_tracking.py      # MediaPipe Hands wrapper → structured hand dicts
    ├── gesture.py            # Rule-based gesture classifier + temporal smoothing
    ├── effects.py            # Visual effects engine (aura / fire / laser / sparks)
    ├── ui.py                 # HUD overlay (FPS, labels, guides)
    └── sound_manager.py      # Optional pygame audio
```

---

## Tuning the Effects

All parameters live in `modules/config.py`:

```python
# Make fire bigger / more particles
FIRE_SPAWN_RATE   = 25          # was 18
MAX_FIRE_PARTICLES = 800        # was 600

# Speed up aura pulse
AURA_PULSE_SPEED  = 6.0         # was 4.0

# Darken background more aggressively
BACKGROUND_DARKEN_FACTOR = 0.20  # 0 = black, 1 = original

# Faster spark flicker
SPARK_REFRESH_RATE = 1           # regenerate every frame
```

---

## Improving Realism

### Rendering quality
- **Additive blending** — fire and sparks use `cv2.add()` so overlapping particles brighten naturally, simulating light emission.
- **Gaussian blur** — every effect layer is blurred before compositing, giving soft organic glow instead of sharp pixel edges.
- **Layered lines** — the laser is drawn three times (wide+dim → narrow+bright) to mimic real lens glow.

### Suggestions for next-level realism

| Improvement | How |
|---|---|
| **OpenGL rendering** | Replace OpenCV drawing with PyOpenGL / ModernGL for GPU-accelerated particles and shader-based glow |
| **Per-finger effects** | Use individual fingertip landmarks to spawn spark branches from each finger separately |
| **Depth-aware scale** | Use MediaPipe's `z` coordinates to scale effect size as the hand moves closer/farther |
| **Hand segmentation** | Use `MediaPipe Selfie Segmentation` to mask the hand precisely instead of a convex hull |
| **Shader glow** | Implement a proper bloom post-process pass (downsample → blur → upsample → add) for physically-based glow |
| **Sound reactivity** | Drive particle count / glow intensity from a microphone amplitude signal |
| **Particle GPU** | Use `numpy` vectorised operations or `cupy` (CUDA) for 10 000+ fire particles at 60 fps |

---

## Troubleshooting

| Problem | Fix |
|---|---|
| Camera not found | Try changing `cv2.VideoCapture(0)` to `(1)` or `(2)` in `main.py` |
| Low FPS | Lower `FRAME_WIDTH / FRAME_HEIGHT` in `config.py`, or reduce `MAX_FIRE_PARTICLES` |
| Hand not detected | Improve lighting; keep hand 30–80 cm from camera |
| `mediapipe` install fails or lacks `solutions` | Use **Python 3.10** strictly. MediaPipe dropped legacy packages on Python 3.11+ |
| `pygame` errors | Sound is optional — set `SOUND_ENABLED = False` in `config.py` |
| Application Control Policy block on Windows | Run from a local `.venv` inside your project instead of global `AppData`, and remove `import matplotlib` from `mediapipe/tasks/python/vision/drawing_utils.py` if needed. |

---

## License

MIT — do whatever you want with it.
