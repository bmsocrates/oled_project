# -*- coding: utf-8 -*-

import time
import json
from PIL import Image
import board
import busio
from adafruit_ssd1306 import SSD1306_I2C
from gpiozero import Button

# =========================
# CONFIG
# =========================
BUTTON_PIN = 17
ANIM_FILE = "compteuranim.json"

# =========================
# CHARGER FRAMES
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

if OLED_W != 64 or OLED_H != 64:
    raise RuntimeError("Rsolution OLED invalide (doit tre 128x64)")

# =========================
# OLED
# =========================
i2c = busio.I2C(board.SCL, board.SDA)
oled = SSD1306_I2C(OLED_W, OLED_H, i2c)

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
# COMPTEUR
# =========================
counter = 0
show_frame(counter)

# Bouton gpiozero (pull-up interne + debounce)
button = Button(BUTTON_PIN, pull_up=True, bounce_time=0.2)

def on_press():
    global counter
    counter = (counter + 1) % MAX_FRAMES
    show_frame(counter)

button.when_pressed = on_press

# =========================
# BOUCLE PRINCIPALE
# =========================
try:
    while True:
        time.sleep(1)

except KeyboardInterrupt:
    print("Arrt utilisateur")

finally:
    oled.fill(0)
    oled.show()
