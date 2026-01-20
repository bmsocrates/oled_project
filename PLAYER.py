# -*- coding: utf-8 -*-

import time
import json
from PIL import Image
import board
import busio
from adafruit_ssd1306 import SSD1306_I2C
import RPi.GPIO as GPIO

# =========================
# CONFIG BUZZER
# =========================
BUZZER_PIN = 18  # GPIO PWM matriel

NOTES = {
    "C4": 262,
    "D4": 294,
    "E4": 330,
    "F4": 349,
    "G4": 392,
    "A4": 440,
    "B4": 494,
    "C5": 523,
    "La2d":233,
    "Sol3d":415,
    "Do4d":554,
    "Re4d":622,
    "Sol4d":830
}

# Mlodie base sur le TEMPS (secondes)
melody = [
    ("La2d", 0.4),
    ("Sol3d", 0.4),
    ("Do4d", 0.4),
    ("Re4d",0.4),
    ("Sol4d",0.6)
    
]

# =========================
# INIT GPIO / BUZZER
# =========================
GPIO.setmode(GPIO.BCM)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

pwm = GPIO.PWM(BUZZER_PIN, 440)
pwm.start(0)  # silence au dpart

# =========================
# CHARGER ANIMATION
# =========================
ANIM_FILE = "nerv60fps.json"

with open(ANIM_FILE, "r") as f:
    anim = json.load(f)

EDIT_W = anim["edit_w"]
EDIT_H = anim["edit_h"]
RENDER_SCALE = anim["render_scale"]
FPS = anim["fps"]
frames = anim["frames"]

OLED_W = EDIT_W * RENDER_SCALE
OLED_H = EDIT_H * RENDER_SCALE

frame_delay = 1.0 / FPS

# =========================
# INIT OLED
# =========================
i2c = busio.I2C(board.SCL, board.SDA)
oled = SSD1306_I2C(OLED_W, OLED_H, i2c)

# =========================
# LECTURE SYNCHRONISE
# =========================
start_time = time.monotonic()
note_index = 0
note_start_time = start_time
current_note = melody[0][0]

try:
    frame_index = 0

    while True:
        now = time.monotonic()

        # ---------- AFFICHAGE ANIMATION ----------
        frame = frames[frame_index]

        img = Image.new("1", (EDIT_W, EDIT_H))
        px = img.load()

        for y in range(EDIT_H):
            for x in range(EDIT_W):
                px[x, y] = 255 if frame[y][x] else 0

        oled_img = img.resize((OLED_W, OLED_H), Image.NEAREST)
        oled.image(oled_img)
        oled.show()

        frame_index = (frame_index + 1) % len(frames)

        # ---------- GESTION MUSIQUE (temps rel) ----------
        if note_index < len(melody):
            note, duration = melody[note_index]

            # Changer de note si dure coule
            if now - note_start_time >= duration:
                note_index += 1
                note_start_time = now

                if note_index < len(melody):
                    note, _ = melody[note_index]

                    if note == "P":
                        pwm.ChangeDutyCycle(0)
                    else:
                        pwm.ChangeFrequency(NOTES[note])
                        pwm.ChangeDutyCycle(50)
                else:
                    pwm.ChangeDutyCycle(0)
        else:
            pwm.ChangeDutyCycle(0)  # musique termine

        # ---------- TIMING ----------
        time.sleep(frame_delay)

except KeyboardInterrupt:
    print("Arrt demand par l'utilisateur")

finally:
    pwm.stop()
    GPIO.cleanup()
    oled.fill(0)
    oled.show()
