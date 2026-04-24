# =============================================================================
# effects.py — Superpower visual effects engine
# =============================================================================
# Each gesture maps to a distinct real-time effect rendered on top of the live
# camera feed using OpenCV drawing primitives, Gaussian blur for glow, and a
# lightweight particle system for fire.
#
#   open_palm  →  _draw_aura()    pulsing energy field + rotating orbs
#   fist       →  _draw_fire()    upward fire particle stream
#   pointing   →  _draw_laser()   glowing laser beam from index finger tip
#   peace      →  _draw_sparks()  recursive electric lightning arcs
#
# Background darkening (cinematic mode) is handled by apply_background_darken().
# =============================================================================

import cv2
import numpy as np
import math
import time
import random


# ── Particle ───────────────────────────────────────────────────────────────────

class Particle:
    """Single fire particle.  Uses __slots__ for memory efficiency."""

    __slots__ = ['x', 'y', 'vx', 'vy', 'lifetime', 'max_lifetime', 'size']

    def __init__(self, x: float, y: float, vx: float, vy: float,
                 lifetime: float, size: float):
        self.x           = x
        self.y           = y
        self.vx          = vx
        self.vy          = vy
        self.lifetime    = lifetime
        self.max_lifetime = lifetime
        self.size        = size


class ParticleSystem:
    """Manages a pool of Particle objects."""

    def __init__(self, max_particles: int = 600):
        self.max_particles = max_particles
        self.particles: list[Particle] = []

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    def add(self, p: Particle) -> None:
        if len(self.particles) < self.max_particles:
            self.particles.append(p)

    def update(self, dt: float, gravity_y: float = 0.0) -> None:
        """Step physics and prune dead particles."""
        alive = []
        for p in self.particles:
            p.lifetime -= dt
            if p.lifetime > 0:
                p.x  += p.vx * dt
                p.y  += p.vy * dt
                p.vy += gravity_y * dt   # upward drift for fire (gravity_y < 0)
                alive.append(p)
        self.particles = alive

    def evaporate(self, amount: int = 10) -> None:
        """Gradually shed oldest particles (used when gesture stops)."""
        if len(self.particles) > amount:
            self.particles = self.particles[amount:]
        else:
            self.particles.clear()

    def clear(self) -> None:
        self.particles.clear()

    @property
    def count(self) -> int:
        return len(self.particles)


# ── Lightning helper ────────────────────────────────────────────────────────────

def _lightning(start: tuple, end: tuple, displacement: float,
               min_length: float, segs: list) -> None:
    """
    Recursive midpoint-displacement algorithm that produces a jagged lightning
    segment list.  Appends (p1, p2) tuples into *segs* in place.
    """
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    dist = math.hypot(dx, dy)

    if dist < min_length:
        segs.append((start, end))
        return

    # Perpendicular unit vector
    perp_x = -dy / dist
    perp_y  =  dx / dist
    offset  = random.uniform(-displacement, displacement)

    mid = (
        int((start[0] + end[0]) / 2 + perp_x * offset),
        int((start[1] + end[1]) / 2 + perp_y * offset),
    )

    _lightning(start, mid, displacement * 0.60, min_length, segs)
    _lightning(mid,   end, displacement * 0.60, min_length, segs)


def make_lightning(start: tuple, end: tuple,
                   displacement: float = 28, min_length: float = 7) -> list:
    segs: list = []
    _lightning(start, end, displacement, min_length, segs)
    return segs


# ── Glow helper ─────────────────────────────────────────────────────────────────

def add_glow_circle(frame: np.ndarray, center: tuple, radius: int,
                    color: tuple, blur_ksize: int = 51, alpha: float = 0.8) -> None:
    """
    Draw a soft glowing disc by blurring a solid circle and additively blending.
    """
    overlay = np.zeros_like(frame, dtype=np.uint8)
    cv2.circle(overlay, center, radius, color, -1)
    overlay = cv2.GaussianBlur(overlay, (blur_ksize, blur_ksize), 0)
    frame[:] = cv2.addWeighted(frame, 1.0, overlay, alpha, 0)


# ── Main effects renderer ───────────────────────────────────────────────────────

class EffectsRenderer:
    """
    Stateful renderer — call update() once per frame, then apply_effect()
    for each detected hand.  State (particles, phase, spark cache) persists
    across frames so effects look continuous and smooth.
    """

    def __init__(self, config):
        self.cfg          = config
        self.fire_system  = ParticleSystem(max_particles=config.MAX_FIRE_PARTICLES)
        self.last_time    = time.time()
        self.dt           = 1 / 30.0           # safe default
        self.aura_phase   = 0.0
        self.frame_count  = 0
        # Spark state
        self._spark_segs: list  = []            # cached (p1, p2, is_main) tuples
        self._spark_tick: int   = 0

    # ── Frame-level update ─────────────────────────────────────────────────────

    def update(self) -> None:
        """
        Must be called ONCE per captured frame before any apply_effect() calls.
        Updates delta-time, animation phase, and particle physics.
        """
        now = time.time()
        self.dt = min(now - self.last_time, 0.10)   # cap at 100 ms
        self.last_time = now
        self.aura_phase += self.dt * self.cfg.AURA_PULSE_SPEED
        self.frame_count += 1
        self._spark_tick += 1
        # Update fire physics every frame (gravity upward = negative y)
        self.fire_system.update(self.dt, gravity_y=self.cfg.FIRE_GRAVITY)

    # ── Per-hand effect dispatcher ─────────────────────────────────────────────

    def apply_effect(self, frame: np.ndarray, hand: dict, gesture: str) -> None:
        """Dispatch to the correct effect based on *gesture*."""
        lm_px  = hand['landmarks_px']
        center = hand['center']

        if   gesture == 'open_palm': self._draw_aura(frame, lm_px, center)
        elif gesture == 'fist':      self._draw_fire(frame, center)
        elif gesture == 'pointing':  self._draw_laser(frame, lm_px)
        elif gesture == 'peace':     self._draw_sparks(frame, lm_px)

    # ── AURA (open palm) ───────────────────────────────────────────────────────

    def _draw_aura(self, frame: np.ndarray, lm_px: list, center: tuple) -> None:
        """
        Pulsing energy aura:
        •  Layered glowing circles that expand and contract with a sine pulse
        •  Energy tendrils extending beyond each fingertip
        •  Three rotating orbs that orbit the hand perimeter
        """
        cfg = self.cfg
        h, w = frame.shape[:2]

        # ── Compute current pulsed radius ──────────────────────────────────
        xs = [p[0] for p in lm_px]
        ys = [p[1] for p in lm_px]
        spread  = max(max(xs) - min(xs), max(ys) - min(ys), 1)
        r_base  = int(spread * cfg.AURA_RADIUS_MULT)
        r_pulse = int(math.sin(self.aura_phase) * cfg.AURA_PULSE_AMOUNT)
        radius  = r_base + r_pulse

        # ── Layered glow rings ─────────────────────────────────────────────
        # Build on a separate overlay so we can blur and blend cleanly
        glow_layer = np.zeros_like(frame, dtype=np.uint8)

        ring_specs = [
            (radius + 60, cfg.AURA_OUTER_COLOR,  2),
            (radius + 40, cfg.AURA_OUTER_COLOR,  4),
            (radius + 20, cfg.AURA_MID_COLOR,    6),
            (radius,      cfg.AURA_MID_COLOR,   -1),  # -1 = filled
        ]
        for rad, color, thick in ring_specs:
            if thick == -1:
                cv2.circle(glow_layer, center, rad, color, -1)
            else:
                cv2.circle(glow_layer, center, rad, color, thick)

        # Core bright spot
        cv2.circle(glow_layer, center, radius // 3, cfg.AURA_CORE_COLOR, -1)

        glow_blurred = cv2.GaussianBlur(glow_layer, (71, 71), 0)
        frame[:] = cv2.addWeighted(frame, 1.0, glow_blurred, 0.75, 0)

        # ── Fingertip tendrils ────────────────────────────────────────────
        fingertip_idxs = [4, 8, 12, 16, 20]
        tendril_len = 28 + int(r_pulse * 1.2)   # pulsing length

        for tip_idx in fingertip_idxs:
            tip = lm_px[tip_idx]
            dx  = tip[0] - center[0]
            dy  = tip[1] - center[1]
            dist = math.hypot(dx, dy)
            if dist < 1:
                continue
            nx, ny = dx / dist, dy / dist
            ext = (int(tip[0] + nx * tendril_len), int(tip[1] + ny * tendril_len))

            tendril_ov = np.zeros_like(frame, dtype=np.uint8)
            cv2.line(tendril_ov, tip, ext, cfg.AURA_TENDRIL_COLOR, 3)
            tendril_ov = cv2.GaussianBlur(tendril_ov, (11, 11), 0)
            frame[:] = cv2.addWeighted(frame, 1.0, tendril_ov, 0.9, 0)

            # Bright tip dot
            dot_r = 4 + max(0, int(r_pulse / 8))
            if 0 <= ext[0] < w and 0 <= ext[1] < h:
                cv2.circle(frame, ext, dot_r, (255, 255, 220), -1)

        # ── Orbiting energy orbs ───────────────────────────────────────────
        num_orbs  = 3
        orb_orbit = radius + 18
        for i in range(num_orbs):
            angle   = self.aura_phase + i * (2 * math.pi / num_orbs)
            orb_x   = int(center[0] + math.cos(angle) * orb_orbit)
            orb_y   = int(center[1] + math.sin(angle) * orb_orbit)
            if 0 <= orb_x < w and 0 <= orb_y < h:
                cv2.circle(frame, (orb_x, orb_y), 7,  cfg.AURA_ORB_COLOR, -1)
                cv2.circle(frame, (orb_x, orb_y), 12, cfg.AURA_ORB_COLOR,  2)

    # ── FIRE (fist) ────────────────────────────────────────────────────────────

    def _draw_fire(self, frame: np.ndarray, center: tuple) -> None:
        """
        Fire particle stream rising from the fist:
        •  Spawn particles each frame with upward velocity + horizontal noise
        •  Colour gradient white→yellow→orange→red as particle ages
        •  Additive blending makes overlapping particles brighten naturally
        """
        cfg = self.cfg
        h, w = frame.shape[:2]

        # ── Spawn new particles ────────────────────────────────────────────
        for _ in range(cfg.FIRE_SPAWN_RATE):
            px = center[0] + random.gauss(0, 22)
            py = center[1] + random.gauss(0, 10)
            vx = random.gauss(0, cfg.FIRE_SPEED_SPREAD)
            vy = random.gauss(cfg.FIRE_SPEED_UP, 25)
            lt = random.uniform(cfg.FIRE_LIFETIME_MIN, cfg.FIRE_LIFETIME_MAX)
            sz = random.uniform(cfg.FIRE_SIZE_MIN,     cfg.FIRE_SIZE_MAX)
            self.fire_system.add(Particle(px, py, vx, vy, lt, sz))

        # ── Draw particles onto an additive overlay ─────────────────────────
        fire_ov = np.zeros_like(frame, dtype=np.uint8)

        for p in self.fire_system.particles:
            age = 1.0 - (p.lifetime / p.max_lifetime)  # 0 = fresh, 1 = dying

            # Colour map:  white → yellow → orange → dark red
            if age < 0.20:
                color = (220, 230, 255)   # BGr: hot white
            elif age < 0.40:
                color = ( 80, 220, 255)   # yellow
            elif age < 0.65:
                color = ( 20, 110, 255)   # orange
            else:
                color = (  0,  35, 180)   # dark red

            size = max(1, int(p.size * (1.0 - age * 0.55)))
            px_i, py_i = int(p.x), int(p.y)
            if 0 <= px_i < w and 0 <= py_i < h:
                cv2.circle(fire_ov, (px_i, py_i), size, color, -1)

        # Blur for soft glow, then additive-blend onto frame
        fire_soft = cv2.GaussianBlur(fire_ov, (15, 15), 0)
        frame[:] = cv2.add(frame, fire_soft)

        # ── Bright core dots for freshest particles ────────────────────────
        for p in self.fire_system.particles:
            age = 1.0 - (p.lifetime / p.max_lifetime)
            if age < 0.25:
                px_i, py_i = int(p.x), int(p.y)
                if 0 <= px_i < w and 0 <= py_i < h:
                    cv2.circle(frame, (px_i, py_i),
                               max(1, int(p.size * 0.35)),
                               (220, 235, 255), -1)

    # ── LASER (pointing) ───────────────────────────────────────────────────────

    def _draw_laser(self, frame: np.ndarray, lm_px: list) -> None:
        """
        Glowing laser beam:
        •  Direction is wrist → index-tip, extended to screen edge
        •  Three layered lines (wide dim → thin bright) create the glow look
        •  Gaussian blur on the glow layers
        •  Sharp unblurred core drawn last
        •  Random bright dots along the beam simulate energy scatter
        """
        cfg = self.cfg
        h, w = frame.shape[:2]

        index_tip  = lm_px[8]   # INDEX_TIP
        wrist      = lm_px[0]   # WRIST

        dx = index_tip[0] - wrist[0]
        dy = index_tip[1] - wrist[1]
        dist = math.hypot(dx, dy)
        if dist < 1:
            return

        nx, ny = dx / dist, dy / dist
        beam_len = max(w, h) * 2                   # guaranteed to leave frame
        end = (int(index_tip[0] + nx * beam_len),
               int(index_tip[1] + ny * beam_len))

        # ── Glow layers (blurred overlay) ─────────────────────────────────
        laser_ov = np.zeros_like(frame, dtype=np.uint8)
        cv2.line(laser_ov, index_tip, end, cfg.LASER_GLOW_COLOR, 22)   # outer glow
        cv2.line(laser_ov, index_tip, end, cfg.LASER_MID_COLOR,  10)   # mid
        cv2.line(laser_ov, index_tip, end, cfg.LASER_CORE_COLOR,  4)   # near-core

        laser_soft = cv2.GaussianBlur(laser_ov, (23, 23), 0)
        frame[:] = cv2.add(frame, laser_soft)

        # ── Sharp white core ───────────────────────────────────────────────
        cv2.line(frame, index_tip, end, (255, 255, 255), 2)

        # ── Muzzle glow at fingertip ───────────────────────────────────────
        for radius, color, thick in [
            (20, cfg.LASER_GLOW_COLOR, -1),
            (13, cfg.LASER_MID_COLOR,  -1),
            ( 6, (255, 255, 255),      -1),
        ]:
            cv2.circle(frame, index_tip, radius, color, thick)

        # ── Energy scatter dots along the beam ────────────────────────────
        for _ in range(cfg.LASER_FLICKER_PTS):
            t   = random.uniform(0.0, 0.35)
            dot = (int(index_tip[0] + nx * beam_len * t),
                   int(index_tip[1] + ny * beam_len * t))
            if 0 <= dot[0] < w and 0 <= dot[1] < h:
                cv2.circle(frame, dot, random.randint(1, 3), (255, 255, 255), -1)

    # ── SPARKS (peace sign) ────────────────────────────────────────────────────

    def _draw_sparks(self, frame: np.ndarray, lm_px: list) -> None:
        """
        Electric sparks / lightning:
        •  Main arc: recursive lightning between index-tip and middle-tip
        •  Branch sparks: radiating lightning bolts from each fingertip
        •  Regenerated every SPARK_REFRESH_RATE frames for animated flicker
        •  Additive blend + blur makes them glow
        """
        cfg = self.cfg
        h, w = frame.shape[:2]

        index_tip  = lm_px[8]   # INDEX_TIP
        middle_tip = lm_px[12]  # MIDDLE_TIP
        palm       = lm_px[9]   # palm base reference

        # ── Regenerate lightning every N frames ────────────────────────────
        if self._spark_tick >= cfg.SPARK_REFRESH_RATE:
            self._spark_tick = 0
            self._spark_segs = []

            # Main arc between peace fingers
            main_segs = make_lightning(
                index_tip, middle_tip,
                displacement=cfg.SPARK_DISPLACEMENT,
                min_length=cfg.SPARK_MIN_SEG_LEN,
            )
            for s in main_segs:
                self._spark_segs.append((*s, 'main'))

            # Radiating branches from each fingertip + palm
            for origin in (index_tip, middle_tip, palm):
                n_bolts = random.randint(cfg.SPARK_BRANCHES_MIN, cfg.SPARK_BRANCHES_MAX)
                for _ in range(n_bolts):
                    angle = random.uniform(0, 2 * math.pi)
                    dist  = random.uniform(20, cfg.SPARK_BRANCH_DIST)
                    target = (
                        int(origin[0] + math.cos(angle) * dist),
                        int(origin[1] + math.sin(angle) * dist),
                    )
                    segs = make_lightning(
                        origin, target,
                        displacement=cfg.SPARK_DISPLACEMENT * 0.7,
                        min_length=cfg.SPARK_MIN_SEG_LEN,
                    )
                    for s in segs:
                        self._spark_segs.append((*s, 'branch'))

        # ── Draw cached segments ───────────────────────────────────────────
        spark_ov = np.zeros_like(frame, dtype=np.uint8)

        for p1, p2, kind in self._spark_segs:
            if kind == 'main':
                cv2.line(spark_ov, p1, p2, cfg.SPARK_ARC_COLOR,    2)
            else:
                cv2.line(spark_ov, p1, p2, cfg.SPARK_BRANCH_COLOR, 1)

        spark_soft = cv2.GaussianBlur(spark_ov, (9, 9), 0)
        frame[:] = cv2.add(frame, spark_soft)

        # Sharp white core on main arc
        for p1, p2, kind in self._spark_segs:
            if kind == 'main':
                cv2.line(frame, p1, p2, (255, 255, 255), 1)

        # ── Halo at each fingertip ─────────────────────────────────────────
        for tip in (index_tip, middle_tip):
            tip_glow = np.zeros_like(frame, dtype=np.uint8)
            cv2.circle(tip_glow, tip, 28, cfg.SPARK_TIP_COLOR, -1)
            tip_glow = cv2.GaussianBlur(tip_glow, (23, 23), 0)
            frame[:] = cv2.add(frame, tip_glow)
            cv2.circle(frame, tip, 5, (255, 255, 255), -1)

        # ── Random spark pixels for extra liveliness ───────────────────────
        for _ in range(4):
            origin = random.choice([index_tip, middle_tip])
            sx = origin[0] + random.randint(-50, 50)
            sy = origin[1] + random.randint(-50, 50)
            if 0 <= sx < w and 0 <= sy < h:
                cv2.circle(frame, (sx, sy), random.randint(1, 3), (255, 255, 200), -1)

    # ── Background darkening (cinematic mode) ──────────────────────────────────

    def apply_background_darken(self, frame: np.ndarray, hands: list) -> None:
        """
        Darken everything outside the hand regions to create a focused,
        cinematic look.  Uses a convex hull + feathered mask per hand.
        """
        h, w = frame.shape[:2]
        hand_mask = np.zeros((h, w), dtype=np.uint8)

        for hand in hands:
            lm_px  = hand['landmarks_px']
            center = hand['center']
            pts    = np.array(lm_px, dtype=np.int32)
            hull   = cv2.convexHull(pts)

            # Expand hull outward from centre for a comfortable halo
            expanded = []
            for pt in hull:
                px_h, py_h = pt[0]
                dx = px_h - center[0]
                dy = py_h - center[1]
                dist = max(math.hypot(dx, dy), 1.0)
                expanded.append([[
                    int(px_h + dx / dist * 45),
                    int(py_h + dy / dist * 45),
                ]])

            expanded_arr = np.array(expanded, dtype=np.int32)
            cv2.fillConvexPoly(hand_mask, expanded_arr, 255)

        # Feather the mask for a soft vignette transition
        hand_mask = cv2.GaussianBlur(hand_mask, (81, 81), 0)

        factor    = self.cfg.BACKGROUND_DARKEN_FACTOR
        dark_bgr  = (frame * factor).astype(np.uint8)
        mask_f    = hand_mask.astype(np.float32) / 255.0
        mask_3    = cv2.merge([mask_f, mask_f, mask_f])

        blended   = (frame.astype(np.float32) * mask_3 +
                     dark_bgr.astype(np.float32) * (1.0 - mask_3))
        frame[:] = np.clip(blended, 0, 255).astype(np.uint8)

    # ── Fire evaporation ───────────────────────────────────────────────────────

    def fade_fire(self) -> None:
        """Gradually drain fire particles when fist gesture is not detected."""
        self.fire_system.evaporate(amount=12)

    # ── Reset ──────────────────────────────────────────────────────────────────

    def reset(self) -> None:
        """Clear all transient effect state."""
        self.fire_system.clear()
        self._spark_segs = []
        self._spark_tick  = 0
        self.aura_phase   = 0.0
        self.frame_count  = 0
