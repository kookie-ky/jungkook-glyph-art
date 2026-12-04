
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor
import math
import json

# ==========================================
# 1. PROJECT SETTINGS
# ==========================================

PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"

OUTPUT_DIR.mkdir(exist_ok=True)

PROJECT_FILE = PROJECT_DIR / "Jungkook.glyphforge.json"

with open(PROJECT_FILE, "r", encoding="utf-8") as file:
    project = json.load(file)

SOURCE = PROJECT_DIR / project["source"]["path"]

if not SOURCE.exists():
    raise FileNotFoundError(f"Missing image: {SOURCE}")

settings = project["variants"][0]["request"]

FOREGROUND = settings.get("foreground", "#e8fff7")
BACKGROUND = settings.get("background", "#07110f")

# ==========================================
# 2. 3D RENDER SETTINGS
# ==========================================

CANVAS_WIDTH = 900
CANVAS_HEIGHT = 700

COLUMNS = 90

FRAMES = 72
FRAME_DURATION = 50

DEPTH_STRENGTH = 0.75
ROTATION_TILT = 12

# Characters used to create the portrait
CHARACTERS = " .,:;irsXA253hMHGS#9B&@"

# ==========================================
# 3. LOAD IMAGE
# ==========================================

print("\nLoading Jungkook's portrait...")

original = Image.open(SOURCE).convert("L")

# Choose a font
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

font_box = font.getbbox("M")

CHAR_WIDTH = max(1, int(font.getlength("M")))
CHAR_HEIGHT = max(1, font_box[3] - font_box[1])

ROWS = max(
    2,
    round(
        COLUMNS
        * CHAR_WIDTH
        / CHAR_HEIGHT
        * original.height
        / original.width
    )
)

image = original.resize(
    (COLUMNS, ROWS),
    Image.Resampling.LANCZOS
)

print("Image dimensions:", original.size)
print("Glyph grid:", COLUMNS, "x", ROWS)

# ==========================================
# 4. CREATE 3D GLYPH POINTS
# ==========================================

print("\nBuilding the 3D glyph surface...")

pixels = image.load()

points = []

MODEL_WIDTH = 2.2
MODEL_HEIGHT = MODEL_WIDTH * ROWS * CHAR_HEIGHT / (
    COLUMNS * CHAR_WIDTH
)

for row in range(ROWS):
    for col in range(COLUMNS):

        brightness = pixels[col, row]

        if brightness < 18:
            continue

        # Position on the surface
        x = (
            col / (COLUMNS - 1) - 0.5
        ) * MODEL_WIDTH

        y = (
            0.5 - row / (ROWS - 1)
        ) * MODEL_HEIGHT

        # Estimate depth using image brightness
        z = (
            brightness / 255 - 0.5
        ) * DEPTH_STRENGTH

        # Select glyph according to brightness
        index = int(
            brightness / 255 * (len(CHARACTERS) - 1)
        )

        character = CHARACTERS[index]

        points.append((x, y, z, brightness, character))

print("3D glyph points:", len(points))

# ==========================================
# 5. SET UP CAMERA AND COLORS
# ==========================================

background_rgb = ImageColor.getrgb(BACKGROUND)
foreground_rgb = ImageColor.getrgb(FOREGROUND)

center_x = CANVAS_WIDTH // 2
center_y = CANVAS_HEIGHT // 2

camera_distance = 4.0
render_scale = 330

tilt = math.radians(ROTATION_TILT)

# ==========================================
# 6. RENDER ROTATING 3D GLYPHS
# ==========================================

print("\nRendering the rotating animation...")

animation_frames = []

for frame_number in range(FRAMES):

    angle = 2 * math.pi * frame_number / FRAMES

    cos_y = math.cos(angle)
    sin_y = math.sin(angle)

    cos_x = math.cos(tilt)
    sin_x = math.sin(tilt)

    canvas = Image.new(
        "RGB",
        (CANVAS_WIDTH, CANVAS_HEIGHT),
        background_rgb
    )

    draw = ImageDraw.Draw(canvas)

    projected_points = []

    for x, y, z, brightness, character in points:

        # Rotate around the vertical axis
        rotated_x = x * cos_y + z * sin_y

        rotated_z = -x * sin_y + z * cos_y

        # Slight camera tilt
        rotated_y = y * cos_x - rotated_z * sin_x

        final_z = y * sin_x + rotated_z * cos_x

        # Perspective projection
        denominator = camera_distance - final_z

        if denominator <= 0:
            continue

        perspective = camera_distance / denominator

        screen_x = (
            center_x + rotated_x * render_scale * perspective
        )

        screen_y = (
            center_y - rotated_y * render_scale * perspective
        )

        projected_points.append(
            (
                final_z,
                screen_x,
                screen_y,
                brightness,
                character
            )
        )

    # Draw distant points first
    projected_points.sort(key=lambda item: item[0])

    for depth, screen_x, screen_y, brightness, character in projected_points:

        if not (
            -20 < screen_x < CANVAS_WIDTH + 20
            and -20 < screen_y < CANVAS_HEIGHT + 20
        ):
            continue

        intensity = 0.35 + 0.65 * brightness / 255

        color = tuple(
            max(0, min(255, int(channel * intensity)))
            for channel in foreground_rgb
        )

        draw.text(
            (int(screen_x), int(screen_y)),
            character,
            font=font,
            fill=color,
            anchor="mm"
        )

    animation_frames.append(canvas)

    if frame_number % 12 == 0:
        print(
            f"Rendered frame {frame_number + 1}/{FRAMES}"
        )



print("\nSaving animation...")

gif_path = OUTPUT_DIR / "jungkook_3d.gif"

animation_frames[0].save(
    gif_path,
    save_all=True,
    append_images=animation_frames[1:],
    duration=FRAME_DURATION,
    loop=0,
    optimize=True
)

# Save a still image too
poster_path = OUTPUT_DIR / "jungkook_3d_poster.png"

animation_frames[0].save(poster_path)

print("\n ")
print("          YAYYYYYYY!!")
print("")

print("3D GIF:", gif_path)
print("Poster:", poster_path)

print("\nYour rotating glyph artwork is ready!")
