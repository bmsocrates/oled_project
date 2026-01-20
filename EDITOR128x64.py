# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import simpledialog, filedialog, messagebox
import json, copy
from PIL import Image, ImageDraw
import board, busio
from adafruit_ssd1306 import SSD1306_I2C

# ==================================================
# CHOIX DU PROJET (PIXEL-ART)
# ==================================================
q = tk.Tk()
q.withdraw()

EDIT_W = simpledialog.askinteger("Largeur dition", "Largeur (ex: 32, 64) :", minvalue=1, maxvalue=128) or 32
EDIT_H = simpledialog.askinteger("Hauteur dition", "Hauteur (ex: 16, 32) :", minvalue=1, maxvalue=64) or 16
RENDER_SCALE = simpledialog.askinteger("chelle OLED", "1 pixel diteur = NxN pixels OLED :", minvalue=1, maxvalue=16) or 4
FPS_DEFAULT = simpledialog.askinteger("FPS", "FPS animation :", minvalue=1, maxvalue=60) or 10
ERASER_SIZE = 1   # taille par dfaut (1x1)
q.destroy()

OLED_W = EDIT_W * RENDER_SCALE
OLED_H = EDIT_H * RENDER_SCALE

# ==================================================
# OLED
# ==================================================
i2c = busio.I2C(board.SCL, board.SDA)
oled = SSD1306_I2C(OLED_W, OLED_H, i2c)

# ==================================================
# DONNES
# ==================================================
def new_frame():
    return [[0 for _ in range(EDIT_W)] for _ in range(EDIT_H)]

frames = [new_frame()]
current = 0
fps = FPS_DEFAULT

selection = None      # [x1, y1, x2, y2]
clipboard = None      # pixels copis

# ==================================================
# TKINTER
# ==================================================
CELL = 12
root = tk.Tk()
root.title("OLED Pixel Animation Editor")

canvas = tk.Canvas(root, width=EDIT_W * CELL, height=EDIT_H * CELL, bg="black")
canvas.grid(row=0, column=0, columnspan=12)

info = tk.Label(root, text="")
info.grid(row=4, column=0, columnspan=12)

# ==================================================
# AFFICHAGE
# ==================================================
def draw_grid():
    for x in range(0, EDIT_W * CELL, CELL):
        canvas.create_line(x, 0, x, EDIT_H * CELL, fill="#222")
    for y in range(0, EDIT_H * CELL, CELL):
        canvas.create_line(0, y, EDIT_W * CELL, y, fill="#222")

def draw_center():
    cx = (EDIT_W // 2) * CELL
    cy = (EDIT_H // 2) * CELL
    canvas.create_line(cx - CELL, cy, cx + CELL, cy, fill="red")
    canvas.create_line(cx, cy - CELL, cx, cy + CELL, fill="red")

def draw_selection():
    if not selection:
        return
    x1, y1, x2, y2 = selection
    x1, x2 = sorted((x1, x2))
    y1, y2 = sorted((y1, y2))
    canvas.create_rectangle(
        x1 * CELL, y1 * CELL,
        (x2 + 1) * CELL, (y2 + 1) * CELL,
        outline="yellow", width=2
    )

def redraw():
    canvas.delete("all")

    img = Image.new("1", (EDIT_W, EDIT_H))
    draw = ImageDraw.Draw(img)

    for y in range(EDIT_H):
        for x in range(EDIT_W):
            if frames[current][y][x]:
                canvas.create_rectangle(
                    x * CELL, y * CELL,
                    x * CELL + CELL, y * CELL + CELL,
                    fill="white", outline=""
                )
                draw.point((x, y), fill=255)

    draw_grid()
    draw_center()
    draw_selection()

    oled_img = img.resize((OLED_W, OLED_H), Image.NEAREST)
    oled.image(oled_img,)
    oled.show()

    info.config(text=f"Frame {current+1}/{len(frames)} | FPS {fps}")

# ==================================================
# DESSIN / SLECTION
# ==================================================
def draw_pixel(e):
    x, y = e.x // CELL, e.y // CELL
    if 0 <= x < EDIT_W and 0 <= y < EDIT_H:
        frames[current][y][x] = 1
        redraw()

def erase_pixel(e):
    x = e.x // CELL
    y = e.y // CELL

    half = ERASER_SIZE // 2

    for dy in range(-half, half + 1):
        for dx in range(-half, half + 1):
            tx = x + dx
            ty = y + dy
            if 0 <= tx < EDIT_W and 0 <= ty < EDIT_H:
                frames[current][ty][tx] = 0

    redraw()

def start_selection(e):
    global selection
    selection = [e.x // CELL, e.y // CELL, e.x // CELL, e.y // CELL]
    redraw()

def update_selection(e):
    if selection:
        selection[2] = e.x // CELL
        selection[3] = e.y // CELL
        redraw()

canvas.bind("<Button-1>", draw_pixel)
canvas.bind("<B1-Motion>", draw_pixel)
canvas.bind("<Button-2>", erase_pixel)
canvas.bind("<B2-Motion>", erase_pixel)
canvas.bind("<Button-3>", start_selection)
canvas.bind("<B3-Motion>", update_selection)
# ==================================================
# FRAMES
# ==================================================
def next_frame():
    global current
    if current < len(frames) - 1:
        current += 1
        redraw()

def prev_frame():
    global current
    if current > 0:
        current -= 1
        redraw()

def add_frame():
    global current
    frames.append(new_frame())
    current = len(frames) - 1
    redraw()

def duplicate_frame():
    global current
    frames.insert(current + 1, copy.deepcopy(frames[current]))
    current += 1
    redraw()

def delete_frame():
    global current
    if len(frames) <= 1:
        return
    if not messagebox.askyesno("Supprimer", "Supprimer cette frame ?"):
        return
    frames.pop(current)
    if current >= len(frames):
        current = len(frames) - 1
    redraw()

# ==================================================
# COPIER / COLLER
# ==================================================
def copy_selection():
    global clipboard
    if not selection:
        return
    x1, y1, x2, y2 = selection
    x1, x2 = sorted((x1, x2))
    y1, y2 = sorted((y1, y2))
    clipboard = []
    for y in range(y1, y2 + 1):
        clipboard.append(frames[current][y][x1:x2 + 1].copy())

def paste_to_next_frame():
    global current
    if clipboard is None or selection is None:
        return
    if current == len(frames) - 1:
        duplicate_frame()
    target = frames[current + 1]

    x1, y1, _, _ = selection
    for dy, row in enumerate(clipboard):
        for dx, val in enumerate(row):
            tx = x1 + dx
            ty = y1 + dy
            if 0 <= tx < EDIT_W and 0 <= ty < EDIT_H:
                target[ty][tx] = val

    current += 1
    redraw()
def paste_to_prev_frame():
    global current

    if clipboard is None or selection is None:
        return

    # s'assurer qu'il y a une frame prcdente
    if current == 0:
        frames.insert(0, new_frame())
        current = 1  # la frame courante se dcale

    target = frames[current - 1]

    x1, y1, _, _ = selection

    for dy, row in enumerate(clipboard):
        for dx, val in enumerate(row):
            tx = x1 + dx
            ty = y1 + dy
            if 0 <= tx < EDIT_W and 0 <= ty < EDIT_H:
                target[ty][tx] = val

    current -= 1
    redraw()
# ==================================================
# FICHIERS
# ==================================================
def save_anim():
    name = simpledialog.askstring("Sauvegarde", "Nom du fichier (sans .json) :")
    if not name:
        return
    data = {
        "edit_w": EDIT_W,
        "edit_h": EDIT_H,
        "render_scale": RENDER_SCALE,
        "fps": fps,
        "frames": frames
    }
    with open(f"{name}.json", "w") as f:
        json.dump(data, f)

def load_anim():
    global frames, current, fps
    path = filedialog.askopenfilename(filetypes=[("Animation JSON", "*.json")])
    if not path:
        return
    with open(path) as f:
        data = json.load(f)
    frames = data["frames"]
    fps = data.get("fps", fps)
    fps_slider.set(fps)
    current = 0
    redraw()

# ==================================================
# FPS
# ==================================================
def set_fps(v):
    global fps
    fps = int(float(v))
    redraw()

fps_slider = tk.Scale(root, from_=1, to=60, orient="horizontal", label="FPS", command=set_fps)
fps_slider.set(fps)
fps_slider.grid(row=3, column=0, columnspan=12)
def set_eraser_size(v):
    global ERASER_SIZE
    ERASER_SIZE = int(float(v))

eraser_slider = tk.Scale(
    root,
    from_=1,
    to=9,          # tailles impaires recommandes
    orient="horizontal",
    label="Taille gomme",
    command=set_eraser_size
)
eraser_slider.set(1)
eraser_slider.grid(row=5, column=0, columnspan=12)

# ==================================================
# BOUTONS
# ==================================================
tk.Button(root, text="<", command=prev_frame).grid(row=1, column=0)
tk.Button(root, text=">", command=next_frame).grid(row=1, column=1)
tk.Button(root, text="+ Frame", command=add_frame).grid(row=1, column=2)
tk.Button(root, text=" Dupliquer", command=duplicate_frame).grid(row=1, column=3)
tk.Button(root, text=" Supprimer", command=delete_frame).grid(row=1, column=4)
tk.Button(root, text=" Copier", command=copy_selection).grid(row=1, column=5)
tk.Button(root, text="< Coller", command=paste_to_prev_frame).grid(row=1, column=6)
tk.Button(root, text=" Coller >", command=paste_to_next_frame).grid(row=1, column=7)
tk.Button(root, text=" Charger", command=load_anim).grid(row=1, column=8)
tk.Button(root, text=" Sauvegarder", command=save_anim).grid(row=1, column=9)

redraw()
root.mainloop()

