from io import BytesIO
from math import cos, pi, sin
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

AVATAR_URL = "https://avatars.githubusercontent.com/u/363978777?v=4"
WIDTH = 1200
HEIGHT = 360
FRAMES = 32
DURATION_MS = 80


def load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont:
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf" if mono else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
        "/System/Library/Fonts/SFNS.ttf",
    ]
    for name in names:
        if Path(name).exists():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def mix(a: tuple[int, int, int], b: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def make_background() -> Image.Image:
    image = Image.new("RGB", (WIDTH, HEIGHT), "#07111f")
    draw = ImageDraw.Draw(image)
    left = (7, 17, 31)
    middle = (14, 34, 55)
    right = (25, 22, 49)
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        color = mix(left, middle, t * 2) if t < 0.5 else mix(middle, right, (t - 0.5) * 2)
        draw.line((0, y, WIDTH, y), fill=color)

    for x in range(0, WIDTH, 42):
        draw.line((x, 0, x, HEIGHT), fill=(80, 200, 210), width=1)
    for y in range(0, HEIGHT, 42):
        draw.line((0, y, WIDTH, y), fill=(80, 200, 210), width=1)

    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    glow = ImageDraw.Draw(overlay)
    glow.ellipse((760, -120, 1320, 420), fill=(45, 212, 191, 38))
    glow.ellipse((930, 20, 1250, 340), fill=(244, 114, 182, 22))
    overlay = overlay.filter(ImageFilter.GaussianBlur(28))
    return Image.alpha_composite(image.convert("RGBA"), overlay)


def download_avatar() -> Image.Image:
    request = Request(AVATAR_URL, headers={"User-Agent": "TusanWave-profile-builder"})
    with urlopen(request, timeout=30) as response:
        image = Image.open(BytesIO(response.read())).convert("RGBA")
    side = min(image.width, image.height)
    left = (image.width - side) // 2
    top = (image.height - side) // 2
    return image.crop((left, top, left + side, top + side)).resize((320, 320), Image.Resampling.LANCZOS)


def draw_frame(background: Image.Image, avatar: Image.Image, frame_index: int) -> Image.Image:
    phase = frame_index / FRAMES * 2 * pi
    canvas = background.copy()
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    title_font = load_font(66, mono=True)
    label_font = load_font(13, mono=True)
    body_font = load_font(18)
    small_font = load_font(11, mono=True)

    draw.rounded_rectangle((54, 52, 244, 84), radius=16, fill=(45, 212, 191, 24), outline=(94, 234, 212, 150), width=2)
    draw.ellipse((68, 63, 77, 72), fill=(94, 234, 212, 255))
    draw.text((88, 60), "ANDROID / MUSIC", font=label_font, fill=(210, 255, 247, 255))

    draw.text((52, 96), "TUSANWAVE", font=title_font, fill=(248, 250, 252, 255))
    draw.text((56, 178), "KOTLIN + JETPACK COMPOSE", font=label_font, fill=(249, 168, 212, 255))
    draw.text((56, 205), "Music apps, playback details, and late-night bug hunts.", font=body_font, fill=(190, 202, 220, 255))

    for index in range(12):
        bar_phase = phase * 1.8 + index * 0.62
        height = 12 + (sin(bar_phase) + 1) * 16
        x = 56 + index * 13
        y = 294
        draw.rounded_rectangle((x, y - height, x + 7, y), radius=3, fill=(94, 234, 212, 220))
    draw.text((224, 284), "PLAYING  city pop / synthwave", font=small_font, fill=(148, 163, 184, 255))
    canvas = Image.alpha_composite(canvas, overlay)

    center_x = 970
    bob = sin(phase) * 5
    scale = 1.0 + sin(phase * 1.3) * 0.008
    avatar_size = round(302 * scale)
    left = round(center_x - avatar_size / 2)
    top = round(29 + bob)
    portrait = avatar.resize((avatar_size, avatar_size), Image.Resampling.LANCZOS)
    mask = Image.new("L", portrait.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, portrait.width, portrait.height), fill=255)

    halo = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    halo_draw = ImageDraw.Draw(halo)
    halo_draw.ellipse((left - 22, top - 22, left + avatar_size + 22, top + avatar_size + 22), outline=(94, 234, 212, 115), width=3)
    halo_draw.ellipse((left - 38, top - 38, left + avatar_size + 38, top + avatar_size + 38), outline=(244, 114, 182, 65), width=2)
    halo = halo.filter(ImageFilter.GaussianBlur(2))
    canvas = Image.alpha_composite(canvas, halo)

    canvas.paste(portrait, (left, top), mask)
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((left, top, left + avatar_size, top + avatar_size), outline=(255, 255, 255, 175), width=2)

    shine = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shine_draw = ImageDraw.Draw(shine)
    shine_x = left + ((sin(phase * 0.8) + 1) / 2) * avatar_size
    shine_draw.line((shine_x - 28, top - 30, shine_x + 28, top + avatar_size + 30), fill=(255, 255, 255, 38), width=18)
    clipped = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    clipped.paste(shine.crop((left, top, left + avatar_size, top + avatar_size)), (left, top), mask)
    canvas = Image.alpha_composite(canvas, clipped)

    draw = ImageDraw.Draw(canvas)
    for index in range(9):
        petal_phase = phase + index * 0.71
        px = 730 + (index * 53 + sin(petal_phase) * 28) % 400
        py = 38 + ((index * 67 + frame_index * 5) % 270) + sin(petal_phase * 1.4) * 8
        radius = 3 + index % 3
        color = (249, 168, 212, 180) if index % 2 == 0 else (94, 234, 212, 160)
        draw.polygon([(px, py - radius), (px + radius, py), (px, py + radius), (px - radius, py)], fill=color)

    pulse = (sin(phase * 2) + 1) / 2
    draw.ellipse((1132 - 4 - pulse * 4, 48 - 4 - pulse * 4, 1132 + 4 + pulse * 4, 48 + 4 + pulse * 4), fill=(249, 168, 212, 220))
    draw.text((1144, 38), "MOTION", font=small_font, fill=(148, 163, 184, 210))

    return canvas.convert("RGB")


def main() -> None:
    avatar = download_avatar()
    background = make_background()
    frames = [draw_frame(background, avatar, index).convert("P", palette=Image.Palette.ADAPTIVE, colors=256) for index in range(FRAMES)]
    frames[0].save(
        ASSETS / "anime-hero.gif",
        save_all=True,
        append_images=frames[1:],
        duration=DURATION_MS,
        loop=0,
        optimize=False,
        disposal=2,
    )


if __name__ == "__main__":
    main()
