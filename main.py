
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import json
import math
import random
import imageio.v2 as imageio
import numpy as np

ROOT = Path(__file__).parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

with open(ROOT / "Jungkook.glyphforge.json", encoding="utf-8") as f:
    project = json.load(f)

portrait_path = ROOT / project["source"]["path"]

if not portrait_path.exists():
    raise FileNotFoundError(f"Portrait not found: {portrait_path}")

portrait = Image.open(portrait_path).convert("L")

W, H = 720, 900
FPS = 24
SECONDS = 10.9
TOTAL = int(FPS * SECONDS)

VIDEO_PATH = OUT / "jungkook_jellyfish.mp4"
POSTER_PATH = OUT / "jungkook_jellyfish_poster.png"

random.seed(19)

BG = (3, 11, 27)
DEEP_BLUE = (12, 38, 72)
CYAN = (105, 220, 255)
ICE = (220, 246, 255)
LAVENDER = (195, 155, 255)
PINK = (239, 160, 220)
WHITE = (255, 250, 255)

font_paths = [
    Path("C:/Windows/Fonts/consola.ttf"),
    Path("C:/Windows/Fonts/cour.ttf"),
    Path("C:/Windows/Fonts/lucon.ttf")
]

font = None

for p in font_paths:
    if p.exists():
        font = ImageFont.truetype(str(p), 13)
        break

if font is None:
    font = ImageFont.load_default()

small_font = ImageFont.truetype(str(font_paths[0]), 9) if font_paths[0].exists() else ImageFont.load_default()


# ---------------- PORTRAIT GLYPHS ----------------

portrait = portrait.resize((38, 30), Image.Resampling.LANCZOS)
portrait_pixels = portrait.load()

portrait_glyphs = []

for row in range(30):
    for col in range(38):
        u = col / 37 * 2 - 1
        v = row / 29 * 2 - 1

        if u * u + v * v > 0.94:
            continue

        brightness = portrait_pixels[col, row]

        if brightness < 18:
            continue

        x = u * 1.12
        y = -v * 0.68
        z = 0.48 * math.sqrt(max(0, 1 - u * u)) * math.sqrt(max(0, 1 - v * v))

        letter = "J" if brightness < 135 else "K"

        portrait_glyphs.append(
            (x, y, z, brightness, letter)
        )

background = Image.new("RGB", (W, H), BG)
bd = ImageDraw.Draw(background)

for radius in range(520, 10, -8):
    amount = 1 - radius / 530
    color = (int(3 + amount * 4), int(11 + amount * 24), int(27 + amount * 53))
    bd.ellipse((W//2-radius, 390-radius, W//2+radius, 390+radius), fill=color)

particles = [
    (random.uniform(0, W), random.uniform(0, H), random.uniform(0.6, 2.0), random.uniform(0, math.tau), random.uniform(5, 22))
    for _ in range(220)
]

def project(x, y, z, cx, cy, scale, rotation, tilt):
    ca, sa = math.cos(rotation), math.sin(rotation)
    rx = x * ca + z * sa
    rz = -x * sa + z * ca
    ct, st = math.cos(tilt), math.sin(tilt)
    ry = y * ct - rz * st
    rz = y * st + rz * ct
    perspective = 3.8 / max(1.2, 3.8 - rz)
    sx = cx + rx * scale * perspective
    sy = cy - ry * scale * perspective

    return sx, sy, rz

def composite_glow(canvas, layer, blur=9, strength=1.0):
    glow = layer.filter(ImageFilter.GaussianBlur(blur))

    if strength != 1:
        glow = glow.point(lambda p: int(min(255, p * strength)))

    canvas = Image.alpha_composite(canvas, glow)

    return Image.alpha_composite(canvas, layer)



def draw_jellyfish(canvas, t, cx, cy, size, seed, portrait_mode=False):
    pulse = 1 + 0.055 * math.sin(t * 2.2 + seed)
    drift_x = 9 * math.sin(t * 0.65 + seed)
    drift_y = 13 * math.sin(t * 0.9 + seed * 0.4)
    cx += drift_x
    cy += drift_y
    rotation = 0.24 * math.sin(t * 0.75 + seed)
    tilt = 0.12 * math.sin(t * 0.9 + seed)
    scale = size * pulse

    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    line_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glyph_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    gd = ImageDraw.Draw(glow_layer)
    ld = ImageDraw.Draw(line_layer)
    td = ImageDraw.Draw(glyph_layer)

    for theta in [0.22, 0.43, 0.65, 0.88, 1.10, 1.32, 1.48]:
        pts = []
        for j in range(101):
            phi = math.tau * j / 100
            x = math.sin(theta) * math.cos(phi)
            y = math.cos(theta)
            z = math.sin(theta) * math.sin(phi)
            sx, sy, depth = project(x, y, z, cx, cy, scale, rotation, tilt)
            pts.append((sx, sy))
        ld.line(pts, fill=(*CYAN, 95), width=1)

    for k in range(16):
        phi = math.tau * k / 16
        pts = []
        for j in range(45):
            theta = 0.04 + (j / 44) * 1.50
            x = math.sin(theta) * math.cos(phi)
            y = math.cos(theta)
            z = math.sin(theta) * math.sin(phi)
            sx, sy, depth = project(x, y, z, cx, cy, scale, rotation, tilt)
            pts.append((sx, sy))
        ld.line(pts, fill=(*ICE, 80), width=1)

    rim = []
    for j in range(121):
        phi = math.tau * j / 120
        sx, sy, _ = project(math.cos(phi), 0, math.sin(phi), cx, cy, scale, rotation, tilt)
        rim.append((sx, sy))
    ld.line(rim, fill=(*ICE, 190), width=2)

    if portrait_mode:
        sorted_glyphs = []
        for x, y, z, brightness, letter in portrait_glyphs:
            sx, sy, depth = project(x, y, z, cx, cy, scale, rotation, tilt)
            sorted_glyphs.append((depth, sx, sy, brightness, letter))

        sorted_glyphs.sort(key=lambda item: item[0])

        glyph_size = max(5, int(9 * size / 95))

        if font_paths[0].exists():
            portrait_font = ImageFont.truetype(str(font_paths[0]), glyph_size)
        else:
            portrait_font = small_font

        for depth, sx, sy, brightness, letter in sorted_glyphs:
            light = 0.42 + 0.58 * brightness / 255
            color = tuple(int(c * light) for c in ICE)
            td.text((int(sx), int(sy)), letter, font=portrait_font, fill=(*color, 225), anchor="mm")

    tentacle_count = 13 if portrait_mode else 9

    for strand in range(tentacle_count):
        anchor = math.tau * strand / tentacle_count
        phase = seed * 0.7 + strand * 0.83
        pts = []

        for j in range(52):
            q = j / 51
            sway = (0.13 * math.sin(t * 1.5 + phase + q * 4) + 0.07 * math.sin(t * 0.8 + q * 8 + phase)) * q
            x = math.cos(anchor) * (0.82 + q * 0.13) + sway
            z = math.sin(anchor) * (0.82 + q * 0.13)
            y = -0.08 - q * (1.25 + 0.12 * math.sin(t + phase))
            sx, sy, _ = project(x, y, z, cx, cy, scale, rotation, tilt)
            pts.append((sx, sy))

        color = LAVENDER if strand % 3 == 0 else PINK
        ld.line(pts, fill=(*color, 125), width=2)

        for j in range(4, 52, 7):
            x, y = pts[j]
            letter = "J" if (j + strand) % 2 else "K"
            alpha = int(150 * (1 - j / 65))
            td.text((int(x), int(y)), letter, font=small_font, fill=(*ICE, alpha), anchor="mm")

    for j in range(9):
        phi = j * math.tau / 9
        sx, sy, _ = project(0.94 * math.cos(phi), 0.1, 0.94 * math.sin(phi), cx, cy, scale, rotation, tilt)
        gd.ellipse((sx-3, sy-3, sx+3, sy+3), fill=(*WHITE, 180))

    canvas = composite_glow(canvas, glow_layer, 15)
    canvas = composite_glow(canvas, line_layer, 8)
    canvas = composite_glow(canvas, glyph_layer, 11)

    return canvas

print("Rendering the underwater world...")
print(f"{TOTAL} frames at {FPS} FPS")

writer = imageio.get_writer(
    str(VIDEO_PATH),
    fps=FPS,
    codec="libx264",
    quality=8,
    pixelformat="yuv420p",
    macro_block_size=16
)

poster = None

try:
    for frame in range(TOTAL):
        t = frame / FPS
        canvas = background.copy().convert("RGBA")

        rays = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rays)

        for i in range(5):
            x = 80 + i * 145 + 25 * math.sin(t * 0.3 + i)
            rd.line(
                (x, 0, x + 90, H),
                fill=(75, 160, 255, 17),
                width=30
            )

        rays = rays.filter(ImageFilter.GaussianBlur(24))
        canvas = Image.alpha_composite(canvas, rays)

        particle_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        pd = ImageDraw.Draw(particle_layer)

        for x, y, size, phase, speed in particles:
            yy = (y - t * speed) % H
            xx = x + 8 * math.sin(t * 0.5 + phase)
            alpha = int(
                45 + 75 * (
                    0.5 + 0.5 * math.sin(t * 1.2 + phase)
                )
            )
            pd.ellipse(
                (xx, yy, xx + size * 2, yy + size * 2),
                fill=(*ICE, alpha)
            )

        canvas = composite_glow(canvas, particle_layer, 5)

        emergence = min(1, max(0, (t - 0.2) / 1.8))

        if emergence > 0:
            canvas = draw_jellyfish(
                canvas, t, W // 2, 330, 190, 5,
                portrait_mode=True
            )

        swarm_start = 4.2
        swarm_amount = min(
            1, max(0, (t - swarm_start) / 2.2)
        )

        swarm = [
            (115, 235, 95, 12),
            (600, 300, 90, 18),
            (555, 560, 78, 27),
            (155, 590, 76, 31),
            (355, 135, 68, 42)
        ]

        for sx, sy, size, seed in swarm:
            if swarm_amount > 0:
                canvas = draw_jellyfish(
                    canvas,
                    t,
                    sx,
                    sy,
                    size * swarm_amount,
                    seed,
                    portrait_mode=True
                )

        transform = min(1, max(0, (t - 8.5) / 2.0))

        if transform > 0:
            orb_layer = Image.new(
                "RGBA", (W, H), (0, 0, 0, 0)
            )
            od = ImageDraw.Draw(orb_layer)
            orb_cx = W // 2 + 210 * transform
            orb_cy = 390 - 45 * math.sin(t)
            orb_r = 95 + 20 * math.sin(t * 1.5)

            for lat in range(-60, 61, 20):
                lat_r = math.radians(lat)
                pts = []

                for j in range(101):
                    a = math.tau * j / 100
                    x = orb_cx + orb_r * math.cos(lat_r) * math.cos(a)
                    y = orb_cy + orb_r * math.sin(lat_r)
                    pts.append((x, y))

                od.line(
                    pts,
                    fill=(*CYAN, int(150 * transform)),
                    width=1
                )

            for meridian in range(12):
                a = meridian * math.pi / 12
                pts = []

                for j in range(101):
                    v = -math.pi / 2 + math.pi * j / 100
                    x = orb_cx + orb_r * math.cos(v) * math.cos(a)
                    y = orb_cy + orb_r * math.sin(v)
                    pts.append((x, y))

                od.line(
                    pts,
                    fill=(*ICE, int(130 * transform)),
                    width=1
                )

            canvas = composite_glow(canvas, orb_layer, 10)

        frame_image = canvas.convert("RGB")

        if frame == int(TOTAL * 0.25):
            poster = frame_image.copy()

        writer.append_data(np.asarray(frame_image))

        if frame % 24 == 0:
            print(f"Rendered {frame + 1}/{TOTAL}")

finally:
    writer.close()


if poster is None:
    poster = Image.open(VIDEO_PATH)

poster.save(POSTER_PATH)

print("\n======================================")
print(" KYLA — BIOLUMINESCENT JELLYFISH")
print("======================================")
print("Video:", VIDEO_PATH)
print("Poster:", POSTER_PATH)
print("Rendering complete!")
