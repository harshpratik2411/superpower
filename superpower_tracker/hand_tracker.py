"""
╔══════════════════════════════════════════════════════════════╗
║          ⚡ SUPERPOWER HAND GESTURE TRACKER ⚡               ║
║     Real-time hand tracking with neon rainbow effects        ║
╚══════════════════════════════════════════════════════════════╝
"""

import cv2
import mediapipe as mp
import numpy as np
import math
import time
import os
from collections import deque

# ─── Config ────────────────────────────────────────────────────
TRAIL_LENGTH    = 45
GLOW_ITERATIONS = 3
PARTICLE_COUNT  = 10
BEAM_WIDTH      = 2
FONT            = cv2.FONT_HERSHEY_SIMPLEX

# ─── Rainbow color palette (BGR) ───────────────────────────────
RAINBOW = [
    (255,   0, 128),
    (255,   0, 255),
    (128,   0, 255),
    (  0,  64, 255),
    (  0, 200, 255),
    (  0, 255, 128),
    (  0, 255,   0),
    (  0, 255, 200),
    ( 30, 215, 255),
    (  0, 128, 255),
    (  0,  64, 255),
]

FINGER_COLORS = [
    (255,  50, 180),
    (180,  50, 255),
    ( 50, 150, 255),
    ( 50, 255, 200),
    ( 50, 255,  80),
]

# ─── Mediapipe Tasks API setup ────────────────────────────────
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

TIPS     = [4, 8, 12, 16, 20]
KNUCKLES = [2, 5,  9, 13, 17]
# Hand connections based on mediapipe documentation
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),      # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),      # Index
    (0, 9), (9, 10), (10, 11), (11, 12), # Middle
    (0, 13), (13, 14), (14, 15), (15, 16), # Ring
    (0, 17), (17, 18), (18, 19), (19, 20), # Pinky
    (5, 9), (9, 13), (13, 17)            # Palm
]


# ─── Gesture Recognizer ────────────────────────────────────────
def get_gesture(lm, w, h):
    tips_pos  = [np.array([lm[t].x * w, lm[t].y * h]) for t in TIPS]
    knuck_pos = [np.array([lm[k].x * w, lm[k].y * h]) for k in KNUCKLES]
    wrist     = np.array([lm[0].x * w,  lm[0].y * h])

    extended = []
    for i, (tip, knuck) in enumerate(zip(TIPS, KNUCKLES)):
        if i == 0:
            extended.append(abs(lm[tip].x - lm[0].x) > abs(lm[knuck].x - lm[0].x))
        else:
            extended.append(lm[tip].y < lm[knuck].y)

    n_ext = sum(extended)
    hand_size = np.linalg.norm(tips_pos[0] - wrist) + 1e-5
    spreads   = [np.linalg.norm(tips_pos[i] - tips_pos[i+1]) for i in range(4)]
    spread_pct = min(int(np.mean(spreads) / hand_size * 180), 100)

    if n_ext == 5:
        return "Open Hand", spread_pct
    elif n_ext == 0:
        return "Fist", spread_pct
    elif extended[1] and not extended[2] and not extended[3] and not extended[4]:
        return "Point", spread_pct
    elif extended[1] and extended[2] and not extended[3] and not extended[4]:
        return "Peace", spread_pct
    elif extended[0] and extended[4] and not extended[1] and not extended[2] and not extended[3]:
        return "Rock On", spread_pct
    elif extended[0] and extended[1] and not extended[2] and not extended[3] and not extended[4]:
        return "Gun", spread_pct
    elif not extended[0] and extended[1] and extended[2] and extended[3] and extended[4]:
        return "Four Fingers", spread_pct
    elif extended[0] and not extended[1] and not extended[2] and not extended[3] and extended[4]:
        return "Shaka", spread_pct
    else:
        return f"{n_ext} Fingers", spread_pct


# ─── Glow effect ───────────────────────────────────────────────
def apply_glow(layer):
    glow = layer.copy()
    for _ in range(GLOW_ITERATIONS):
        glow = cv2.GaussianBlur(glow, (21, 21), 0)
    return cv2.addWeighted(layer, 1.0, glow, 0.7, 0)


# ─── Draw rainbow skeleton ─────────────────────────────────────
def draw_skeleton(overlay, lm, w, h):
    pts = [(int(l.x * w), int(l.y * h)) for l in lm]
    for conn in HAND_CONNECTIONS:
        a, b = conn
        t   = (a + b) / (2 * 21)
        idx = int(t * (len(RAINBOW) - 1))
        col = RAINBOW[idx]
        cv2.line(overlay, pts[a], pts[b], col, BEAM_WIDTH + 1, cv2.LINE_AA)
        cv2.line(overlay, pts[a], pts[b], (255, 255, 255), 1, cv2.LINE_AA)


# ─── Draw laser beams ──────────────────────────────────────────
def draw_lasers(overlay, lm, w, h, frame_count):
    wrist = (int(lm[0].x * w), int(lm[0].y * h))
    for i, tip_id in enumerate(TIPS):
        tip = (int(lm[tip_id].x * w), int(lm[tip_id].y * h))
        col = FINGER_COLORS[i]
        dx, dy = tip[0] - wrist[0], tip[1] - wrist[1]
        length = math.hypot(dx, dy) + 1e-5
        for seg in range(0, int(length), 12):
            t0 = seg / length
            t1 = min((seg + 7) / length, 1.0)
            if (seg // 12 + frame_count // 3) % 2 == 0:
                p0 = (int(wrist[0] + dx * t0), int(wrist[1] + dy * t0))
                p1 = (int(wrist[0] + dx * t1), int(wrist[1] + dy * t1))
                cv2.line(overlay, p0, p1, col, BEAM_WIDTH, cv2.LINE_AA)
        extend = 60
        ex = int(tip[0] + (dx / length) * extend)
        ey = int(tip[1] + (dy / length) * extend)
        cv2.line(overlay, tip, (ex, ey), col, 1, cv2.LINE_AA)


# ─── Particle System ───────────────────────────────────────────
class Particle:
    __slots__ = ['x', 'y', 'vx', 'vy', 'life', 'color', 'size']

    def __init__(self, x, y, color):
        angle     = np.random.uniform(0, 2 * math.pi)
        speed     = np.random.uniform(1.5, 5.5)
        self.x    = float(x)
        self.y    = float(y)
        self.vx   = math.cos(angle) * speed
        self.vy   = math.sin(angle) * speed
        self.life = np.random.uniform(0.5, 1.0)
        self.color = color
        self.size  = np.random.randint(2, 6)

    def update(self):
        self.x   += self.vx
        self.y   += self.vy
        self.vy  += 0.12
        self.life -= 0.04

    def draw(self, overlay):
        if self.life <= 0:
            return
        col = tuple(int(c * self.life) for c in self.color)
        cv2.circle(overlay, (int(self.x), int(self.y)), self.size, col, -1, cv2.LINE_AA)


# ─── Trail System ──────────────────────────────────────────────
class FingertipTrail:
    def __init__(self, color):
        self.pts   = deque(maxlen=TRAIL_LENGTH)
        self.color = color

    def add(self, pt):
        self.pts.append(pt)

    def draw(self, overlay):
        pts = list(self.pts)
        for i in range(1, len(pts)):
            alpha = i / len(pts)
            width = max(1, int(alpha * 5))
            col   = tuple(int(c * alpha) for c in self.color)
            cv2.line(overlay, pts[i - 1], pts[i], col, width, cv2.LINE_AA)


# ─── HUD ───────────────────────────────────────────────────────
def draw_hud(frame, hands_detected, gesture, spread, fps, frame_count):
    h, w = frame.shape[:2]

    # Panel background
    panel = frame.copy()
    cv2.rectangle(panel, (0, 0), (195, 125), (0, 0, 0), -1)
    cv2.addWeighted(panel, 0.4, frame, 0.6, 0, frame)

    pulse = int(abs(math.sin(frame_count * 0.05)) * 80 + 80)
    border_col = (0, pulse, 255)
    cv2.rectangle(frame, (0, 0), (195, 125), border_col, 1)

    cv2.putText(frame, f"HANDS : {hands_detected}", (10, 22), FONT, 0.5, (100, 255, 180), 1, cv2.LINE_AA)
    cv2.putText(frame, f"FPS   : {fps:.0f}",        (10, 42), FONT, 0.5, (100, 200, 255), 1, cv2.LINE_AA)
    cv2.putText(frame, f"GESTURE",                   (10, 65), FONT, 0.42, (140, 140, 140), 1, cv2.LINE_AA)

    g_col = (0, 255, 255) if hands_detected else (80, 80, 80)
    cv2.putText(frame, gesture,                      (10, 85), FONT, 0.55, g_col, 1, cv2.LINE_AA)
    cv2.putText(frame, f"SPREAD: {spread}%",         (10, 108), FONT, 0.42, (160, 160, 200), 1, cv2.LINE_AA)

    # FPS bar
    bar_w = min(int((fps / 60) * 130), 130)
    cv2.rectangle(frame, (w - 145, 8), (w - 10, 20), (20, 20, 20), -1)
    bar_col = (0, 255, 100) if fps > 30 else (0, 120, 255)
    cv2.rectangle(frame, (w - 145, 8), (w - 145 + bar_w, 20), bar_col, -1)
    cv2.putText(frame, "FPS", (w - 168, 18), FONT, 0.38, (180, 180, 180), 1, cv2.LINE_AA)

    # Title
    title_x = w // 2 - 95
    cv2.putText(frame, "SUPERPOWER", (title_x, 24), FONT, 0.6, (0, 180, 255), 1, cv2.LINE_AA)
    cv2.putText(frame, "HAND TRACKER", (title_x + 4, 42), FONT, 0.5, (100, 80, 255), 1, cv2.LINE_AA)

    # Controls hint bottom
    cv2.putText(frame, "Q=Quit  S=Screenshot  E=Effects", (8, h - 10), FONT, 0.38, (80, 80, 80), 1, cv2.LINE_AA)


# ─── Main ──────────────────────────────────────────────────────
def run_tracker():
    # Setup Mediapipe HandLandmarker
    script_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(script_dir, 'hand_landmarker.task')
    
    base_options = python.BaseOptions(model_asset_path=model_path)
    options = vision.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=2,
        min_hand_detection_confidence=0.7,
        min_hand_presence_confidence=0.6,
        running_mode=vision.RunningMode.IMAGE
    )
    detector = vision.HandLandmarker.create_from_options(options)

    # Try different backends and indices for macOS/Linux/Windows
    for index in [0, 1, 2]:
        for backend in [None, cv2.CAP_AVFOUNDATION, cv2.CAP_DSHOW, cv2.CAP_MSMF]:
            if backend is None:
                cap = cv2.VideoCapture(index)
            else:
                cap = cv2.VideoCapture(index, backend)
            
            if cap.isOpened():
                print(f"✅ Camera opened successfully on index {index} with backend {backend}")
                break
        if cap.isOpened():
            break
    
    if not cap.isOpened():
        print("❌ Error: Could not open camera. Please check your camera connection and permissions.")
        return
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS, 60)

    particles   = []
    trails      = [[FingertipTrail(FINGER_COLORS[f]) for f in range(5)] for _ in range(2)]
    frame_count = 0
    fps         = 0.0
    t_prev      = time.time()
    gesture     = "—"
    spread      = 0
    n_hands     = 0
    effects_on  = True

    print("\n⚡ SUPERPOWER HAND TRACKER — RUNNING")
    print("   Q = Quit  |  S = Screenshot  |  E = Toggle Effects\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame       = cv2.flip(frame, 1)
        h, w        = frame.shape[:2]
        frame_count += 1

        now    = time.time()
        fps    = 0.9 * fps + 0.1 / max(now - t_prev, 1e-5)
        t_prev = now

        rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        results = detector.detect(mp_image)
        n_hands = 0

        overlay  = np.zeros_like(frame, dtype=np.uint8)
        glow_lay = np.zeros_like(frame, dtype=np.uint8)

        if results.hand_landmarks:
            n_hands = len(results.hand_landmarks)
            for hi, hand_lm in enumerate(results.hand_landmarks):
                lm = hand_lm
                if hi == 0:
                    gesture, spread = get_gesture(lm, w, h)

                if effects_on:
                    draw_skeleton(glow_lay, lm, w, h)
                    draw_lasers(glow_lay, lm, w, h, frame_count)

                for fi, tip_id in enumerate(TIPS):
                    tx = int(lm[tip_id].x * w)
                    ty = int(lm[tip_id].y * h)
                    trails[hi][fi].add((tx, ty))
                    if effects_on:
                        trails[hi][fi].draw(overlay)
                        if frame_count % 2 == 0:
                            for _ in range(PARTICLE_COUNT):
                                particles.append(Particle(tx, ty, FINGER_COLORS[fi]))

                    col = FINGER_COLORS[fi]
                    cv2.circle(glow_lay, (tx, ty), 10, col, -1, cv2.LINE_AA)
                    cv2.circle(glow_lay, (tx, ty),  4, (255, 255, 255), -1, cv2.LINE_AA)

                px = int(lm[9].x * w)
                py = int(lm[9].y * h)
                t_col = RAINBOW[frame_count % len(RAINBOW)]
                cv2.circle(glow_lay, (px, py), 18, t_col, 2, cv2.LINE_AA)
                cv2.circle(glow_lay, (px, py),  6, (255, 255, 255), -1, cv2.LINE_AA)

        if effects_on:
            living = []
            for p in particles:
                p.update()
                if p.life > 0:
                    p.draw(overlay)
                    living.append(p)
            particles = living[-1000:]

            glowed = apply_glow(glow_lay)
            frame  = cv2.addWeighted(frame, 1.0, overlay, 0.85, 0)
            frame  = cv2.addWeighted(frame, 1.0, glowed,  0.90, 0)

        draw_hud(frame, n_hands, gesture, spread, fps, frame_count)

        cv2.imshow("⚡ Superpower Hand Tracker", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key == ord('s'):
            fname = f"screenshot_{int(time.time())}.png"
            cv2.imwrite(fname, frame)
            print(f"  📸 Screenshot saved: {fname}")
        elif key == ord('e'):
            effects_on = not effects_on
            print(f"  ✨ Effects: {'ON' if effects_on else 'OFF'}")

    cap.release()
    cv2.destroyAllWindows()
    hands_sol.close()
    print("\n👋 Tracker closed. Bye!\n")


if __name__ == "__main__":
    run_tracker()
