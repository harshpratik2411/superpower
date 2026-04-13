# ⚡ SUPERPOWER HAND GESTURE TRACKER

Real-time hand tracking with neon rainbow laser effects, particle explosions, and gesture recognition.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the tracker
```bash
python hand_tracker.py
```

### 3. Open the launcher guide (optional)
Open `index.html` in your browser for the full visual guide.

---

## 🎮 Keyboard Controls

| Key | Action |
|-----|--------|
| `Q` | Quit |
| `S` | Save screenshot (saved to project folder) |
| `E` | Toggle visual effects on/off |

---

## 🤌 Recognized Gestures

| Gesture | Description |
|---------|-------------|
| Open Hand 🖐️ | All 5 fingers extended |
| Fist ✊ | All fingers closed |
| Point ☝️ | Index finger only |
| Peace ✌️ | Index + Middle |
| Rock On 🤘 | Index + Pinky |
| Shaka 🤙 | Thumb + Pinky |
| Gun 👆 | Thumb + Index |
| Four Fingers 🖖 | All except thumb |

---

## ✨ Visual Effects

- 🌈 **Rainbow skeleton** — 21 hand landmarks with rainbow-colored bones
- ⚡ **Laser beams** — animated dashed beams from palm to each fingertip
- 💫 **Neon glow** — multi-pass blur glow on all elements
- 🎇 **Particles** — 1000 live particles with gravity from fingertips
- 🌟 **Trails** — colored motion trails following each finger
- 🔵 **Palm ring** — animated pulsing ring at palm center

---

## 📦 Requirements

- Python 3.8+
- Webcam
- opencv-python
- mediapipe
- numpy

---

## 📁 Project Files

```
superpower_tracker/
├── hand_tracker.py     ← Main tracker (run this!)
├── index.html          ← Visual launcher guide
├── requirements.txt    ← Python dependencies
└── README.md           ← This file
```
