# -*- coding: utf-8 -*-

import time
import json
from PIL import Image
import board
import busio
from adafruit_ssd1306 import SSD1306_I2C
import RPi.GPIO as GPIO

# =========================
# CONFIG
# =========================
BUTTON_PIN = 17          # GPIO du bouton
ANIM_FILE = "compteuranim.json"

# =========================
# CHARGER LES FRAMES
# =========================
with open(ANIM_FILE, "r") as f:
    anim = json.load(f)

EDIT_W = anim["edit_w"]
EDIT_H = anim["edit_h"]
SCALE = anim["render_scale"]
frames = anim["frames"]

MAX_FRAMES = len(frames)

OLED_W = EDIT_W * SCALE
OLED_H = EDIT_H * SCALE

# Scurit rsolution OLED
if OLED_W != 64 or OLED_H != 64:
    raise RuntimeError("Rsolution OLED invalide (doit tre 128x64)")

# =========================
# INIT OLED
# =========================
i2c = busio.I2C(board.SCL, board.SDA)
oled = SSD1306_I2C(OLED_W, OLED_H, i2c)

# =========================
# GPIO
# =========================
GPIO.setmode(GPIO.BCM)
GPIO.setup(BUTTON_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

# IMPORTANT : supprimer toute interruption existante
try:
    GPIO.remove_event_detect(BUTTON_PIN)
except RuntimeError:
    pass

# =========================
# AFFICHAGE FRAME
# =========================
def show_frame(index):
    frame = frames[index]

    img = Image.new("1", (EDIT_W, EDIT_H))
    px = img.load()

    for y in range(EDIT_H):
        for x in range(EDIT_W):
            px[x, y] = 255 if frame[y][x] else 0

    oled_img = img.resize((OLED_W, OLED_H), Image.NEAREST)
    oled.image(oled_img)
    oled.show()
# =========================
# LOGIQUE COMPTEUR
# =========================
counter = 0
show_frame(counter)

def button_callback(channel):
    global counter
    counter = (counter + 1) % MAX_FRAMES
    show_frame(counter)

# AJOUT INTERRUPTION (anti-rebond matriel)
GPIO.add_event_detect(
    BUTTON_PIN,
    GPIO.FALLING,
    callback=button_callback,
    bouncetime=200
)

# =========================
# BOUCLE PRINCIPALE
# =========================
try:
    while True:
        time.sleep(1)   # tout est gr par interruption

except KeyboardInterrupt:
    print("Arrt utilisateur")

finally:
    GPIO.remove_event_detect(BUTTON_PIN)
    GPIO.cleanup()
    oled.fill(0)
    oled.show()
