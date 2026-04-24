# =============================================================================
# config.py — Central configuration for Superpower Hands
# =============================================================================
# All tuneable constants live here so the rest of the code stays clean.
# BGR colour order is used throughout (OpenCV convention).
# =============================================================================


class Config:
    # ── Camera ──────────────────────────────────────────────────────────────
    FRAME_WIDTH  = 1280
    FRAME_HEIGHT = 720
    TARGET_FPS   = 30

    # ── MediaPipe ────────────────────────────────────────────────────────────
    MAX_HANDS             = 2
    DETECTION_CONFIDENCE  = 0.70
    TRACKING_CONFIDENCE   = 0.70

    # ── Cinematic background darkening ──────────────────────────────────────
    CINEMATIC_MODE          = True
    BACKGROUND_DARKEN_FACTOR = 0.35   # 0 = black, 1 = original

    # ── Gesture smoothing ───────────────────────────────────────────────────
    GESTURE_HISTORY_SIZE = 7   # frames to smooth over

    # ── AURA effect (open palm) ─────────────────────────────────────────────
    AURA_PULSE_SPEED    = 4.0     # radians per second
    AURA_RADIUS_MULT    = 0.65    # fraction of hand spread
    AURA_PULSE_AMOUNT   = 18      # pixels added by pulse
    AURA_CORE_COLOR     = (200, 255, 180)   # BGR: pale green-white core
    AURA_MID_COLOR      = (255, 220,  60)   # BGR: golden mid ring
    AURA_OUTER_COLOR    = ( 60, 160, 255)   # BGR: warm orange outer glow
    AURA_TENDRIL_COLOR  = (180, 255, 230)   # BGR: fingertip tendril
    AURA_ORB_COLOR      = (100, 255, 255)   # BGR: orbiting dots

    # ── FIRE effect (fist) ──────────────────────────────────────────────────
    FIRE_SPAWN_RATE      = 18        # particles per frame
    FIRE_LIFETIME_MIN    = 0.50
    FIRE_LIFETIME_MAX    = 1.60
    FIRE_SIZE_MIN        = 4
    FIRE_SIZE_MAX        = 14
    FIRE_SPEED_UP        = -130.0    # pixels/sec (negative = upward)
    FIRE_SPEED_SPREAD    = 45.0      # horizontal noise
    FIRE_GRAVITY         = -25.0     # upward drag (reduces vy)
    MAX_FIRE_PARTICLES   = 600

    # ── LASER effect (pointing) ─────────────────────────────────────────────
    LASER_CORE_COLOR  = (230, 240, 255)   # BGR: near-white core
    LASER_MID_COLOR   = ( 60, 100, 255)   # BGR: red-orange mid
    LASER_GLOW_COLOR  = (  0,  30, 180)   # BGR: deep red outer glow
    LASER_FLICKER_PTS = 6                 # bright dots along beam

    # ── SPARKS effect (peace) ───────────────────────────────────────────────
    SPARK_REFRESH_RATE  = 3        # frames between regeneration
    SPARK_BRANCHES_MIN  = 3
    SPARK_BRANCHES_MAX  = 7
    SPARK_BRANCH_DIST   = 90       # max pixel distance for a branch
    SPARK_DISPLACEMENT  = 28       # lightning midpoint displacement
    SPARK_MIN_SEG_LEN   = 7        # recursion stop length
    SPARK_ARC_COLOR     = (255, 240, 180)  # BGR: inter-finger main arc
    SPARK_BRANCH_COLOR  = (255, 180, 80)   # BGR: radiating branches
    SPARK_TIP_COLOR     = (200, 255, 255)  # BGR: glow at fingertips

    # ── Sound ────────────────────────────────────────────────────────────────
    SOUND_ENABLED = True

    # ── UI palette ───────────────────────────────────────────────────────────
    GESTURE_COLORS = {
        'open_palm': ( 80, 255, 200),
        'fist':      (  0, 120, 255),
        'pointing':  (  0,  60, 255),
        'peace':     (255, 200,  40),
        'unknown':   (140, 140, 140),
    }
    GESTURE_LABELS = {
        'open_palm': 'ENERGY AURA',
        'fist':      'FIRE POWER',
        'pointing':  'LASER BEAM',
        'peace':     'ELECTRIC SPARKS',
        'unknown':   'UNKNOWN',
    }
    GESTURE_ICONS = {
        'open_palm': '[*]',
        'fist':      '[#]',
        'pointing':  '[>]',
        'peace':     '[~]',
        'unknown':   '[?]',
    }
