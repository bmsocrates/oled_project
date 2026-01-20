import json
import copy

INPUT_FILE = "compteuranim.json"
OUTPUT_FILE = "compteuranim128.json"

with open(INPUT_FILE, "r") as f:
    anim = json.load(f)

old_w = anim["edit_w"]
old_h = anim["edit_h"]

if old_w != 64 or old_h != 64:
    raise RuntimeError("Le fichier source n'est pas en 64x64")

frames_64 = anim["frames"]

NEW_W = 128
NEW_H = 64
X_OFFSET = (NEW_W - old_w) // 2  # 32

def empty_frame():
    return [[0 for _ in range(NEW_W)] for _ in range(NEW_H)]

new_frames = []

for frame in frames_64:
    nf = empty_frame()
    for y in range(old_h):
        for x in range(old_w):
            nf[y][x + X_OFFSET] = frame[y][x]
    new_frames.append(nf)

new_anim = {
    "edit_w": NEW_W,
    "edit_h": NEW_H,
    "render_scale": 1,   # plein cran natif
    "fps": anim.get("fps", 10),
    "frames": new_frames
}

with open(OUTPUT_FILE, "w") as f:
    json.dump(new_anim, f)

print("Conversion termine ?", OUTPUT_FILE)

