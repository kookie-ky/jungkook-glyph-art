
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageFilter
import math
import random
import json

PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
PROJECT_FILE = PROJECT_DIR / "Jungkook.glyphforge.json"

with open(PROJECT_FILE, "r", encoding="utf-8") as file:
    project = json.load(file)

SOURCE = PROJECT_DIR / project["source"]["path"]

if not SOURCE.exists():
    raise FileNotFoundError(f"Image not found: {SOURCE}")

BACKGROUND = "#030817"
FOREGROUND = "#BFEAFF"
ACCENT = "#32BFFF"
PURPLE = "#7770FF"

bg = ImageColor.getrgb(BACKGROUND)
fg = ImageColor.getrgb(FOREGROUND)
blue = ImageColor.getrgb(ACCENT)
purple = ImageColor.getrgb(PURPLE)

WIDTH = 900
HEIGHT = 700
COLUMNS = 90
FRAMES = 72
FRAME_DURATION = 65
MODEL_DEPTH = 0.85
CAMERA_DISTANCE = 4.2
CHARACTERS = " .,:;irsXA253hMHGS#9B&@"

random.seed(12)

print("\nLoading Jungkook's portrait...")

original = Image.open(SOURCE).convert("L")

font_paths = [
    Path("C:/Windows/Fonts/consola.ttf"),
    Path("C:/Windows/Fonts/cour.ttf"),
    Path("C:/Windows/Fonts/lucon.ttf")
]

font = None

for path in font_paths:
    if path.exists():
        font = ImageFont.truetype(str(path), 11)
        break

if font is None:
    font = ImageFont.load_default()

char_width = max(1, int(font.getlength("M")))
font_box = font.getbbox("M")
char_height = max(1, font_box[3] - font_box[1])

rows = max(2, round(COLUMNS * char_width / char_height * original.height / original.width))

image = original.resize((COLUMNS, rows), Image.Resampling.LANCZOS)

print("Glyph grid:", COLUMNS, "x", rows)

print("\nBuilding 3D glyph model...")

pixels = image.load()
points = []

MODEL_WIDTH = 2.2
MODEL_HEIGHT = MODEL_WIDTH * rows * char_height / (COLUMNS * char_width)

for row in range(rows):
    for col in range(COLUMNS):
        brightness = pixels[col, row]

        if brightness < 18:
            continue

        x = (col / (COLUMNS - 1) - 0.5) * MODEL_WIDTH
        y = (0.5 - row / (rows - 1)) * MODEL_HEIGHT
        z = (brightness / 255 - 0.5) * MODEL_DEPTH
        index = int(brightness / 255 * (len(CHARACTERS) - 1))
        character = CHARACTERS[index]

        points.append((x, y, z, brightness, character))

print("Glyph points:", len(points))

print("\nPreparing background...")

background = Image.new("RGB", (WIDTH, HEIGHT), bg)
background_draw = ImageDraw.Draw(background)

for radius in range(420, 20, -12):
    intensity = 1 - radius / 450
    color = (int(4 + 8 * intensity), int(12 + 28 * intensity), int(32 + 65 * intensity))
    background_draw.ellipse((WIDTH // 2 - radius, HEIGHT // 2 - radius, WIDTH // 2 + radius, HEIGHT // 2 + radius), fill=color)

stars = []

for _ in range(150):
    stars.append((random.randint(0, WIDTH), random.randint(0, HEIGHT), random.randint(1, 3), random.random() * math.pi * 2))

CENTER_X = WIDTH // 2
CENTER_Y = HEIGHT // 2

def project_point(x, y, z, angle, tilt, scale):
    cos_y = math.cos(angle)
    sin_y = math.sin(angle)
    rotated_x = x * cos_y + z * sin_y
    rotated_z = -x * sin_y + z * cos_y
    cos_x = math.cos(tilt)
    sin_x = math.sin(tilt)
    rotated_y = y * cos_x - rotated_z * sin_x
    final_z = y * sin_x + rotated_z * cos_x
    denominator = CAMERA_DISTANCE - final_z

    if denominator <= 0:
        return None

    perspective = CAMERA_DISTANCE / denominator
    screen_x = CENTER_X + rotated_x * scale * perspective
    screen_y = CENTER_Y - rotated_y * scale * perspective

    return screen_x, screen_y, final_z

print("\nRendering cinematic 3D animation...")

frames = []

for frame_number in range(FRAMES):
    angle = 2 * math.pi * frame_number / FRAMES
    tilt = math.radians(12 + 5 * math.sin(angle * 2))
    zoom = 330 * (1 + 0.055 * math.sin(angle * 3))
    canvas = background.copy().convert("RGBA")

    particle_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    particle_draw = ImageDraw.Draw(particle_layer)

    for sx, sy, size, phase in stars:
        twinkle = (math.sin(angle * 3 + phase) + 1) / 2
        alpha = int(35 + twinkle * 170)
        particle_draw.ellipse((sx, sy, sx + size, sy + size), fill=(*blue, alpha))

    canvas = Image.alpha_composite(canvas, particle_layer)

    ring_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ring_draw = ImageDraw.Draw(ring_layer)

    for ring_radius, ring_color in [(1.55, (*blue, 115)), (1.75, (*purple, 75))]:
        ring_points = []

        for i in range(181):
            t = 2 * math.pi * i / 180
            rx = ring_radius * math.cos(t)
            rz = 0.45 * math.sin(t)
            projected = project_point(rx, 0, rz, angle, tilt, zoom)

            if projected:
                ring_points.append((projected[0], projected[1]))

        if len(ring_points) > 1:
            ring_draw.line(ring_points, fill=ring_color, width=2)

    ring_glow = ring_layer.filter(ImageFilter.GaussianBlur(7))
    canvas = Image.alpha_composite(canvas, ring_glow)
    canvas = Image.alpha_composite(canvas, ring_layer)

    glyph_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    glyph_draw = ImageDraw.Draw(glyph_layer)
    projected_points = []

    for x, y, z, brightness, character in points:
        projected = project_point(x, y, z, angle, tilt, zoom)

        if projected is None:
            continue

        screen_x, screen_y, depth = projected

        if -20 < screen_x < WIDTH + 20 and -20 < screen_y < HEIGHT + 20:
            projected_points.append((depth, screen_x, screen_y, brightness, character))

    projected_points.sort(key=lambda item: item[0])

    for depth, sx, sy, brightness, character in projected_points:
        intensity = 0.38 + 0.62 * brightness / 255
        color = tuple(min(255, int(channel * intensity)) for channel in fg)
        glyph_draw.text((int(sx), int(sy)), character, font=font, fill=(*color, 255), anchor="mm")

    glow = glyph_layer.filter(ImageFilter.GaussianBlur(10))
    canvas = Image.alpha_composite(canvas, glow)
    canvas = Image.alpha_composite(canvas, glyph_layer)

    beam_x = int((frame_number / FRAMES) * WIDTH)
    beam_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    beam_draw = ImageDraw.Draw(beam_layer)
    beam_draw.line((beam_x, 80, beam_x, HEIGHT - 80), fill=(*blue, 210), width=3)
    beam_glow = beam_layer.filter(ImageFilter.GaussianBlur(12))
    canvas = Image.alpha_composite(canvas, beam_glow)
    canvas = Image.alpha_composite(canvas, beam_layer)

    shock_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    shock_draw = ImageDraw.Draw(shock_layer)
    progress = (frame_number % 24) / 24
    shock_radius = 35 + progress * 420
    shock_alpha = int(190 * (1 - progress))

    shock_draw.ellipse((CENTER_X - shock_radius, CENTER_Y - shock_radius * 0.65, CENTER_X + shock_radius, CENTER_Y + shock_radius * 0.65), outline=(*blue, shock_alpha), width=3)

    shock_glow = shock_layer.filter(ImageFilter.GaussianBlur(8))
    canvas = Image.alpha_composite(canvas, shock_glow)
    canvas = Image.alpha_composite(canvas, shock_layer)

    frames.append(canvas.convert("RGB"))

    if frame_number % 12 == 0:
        print(f"Rendered {frame_number + 1}/{FRAMES}")

print("\nExporting GIF...")

gif_path = OUTPUT_DIR / "jungkook_3d.gif"

frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=FRAME_DURATION, loop=0, optimize=True)

poster_path = OUTPUT_DIR / "jungkook_3d_poster.png"
frames[0].save(poster_path)

print("\n================================")
print("       KYLA'S GLYPH ART HIHI")
print("================================")
print("Animation:", gif_path)
print("Poster:", poster_path)
print("\nSuccessfully rendered!")
