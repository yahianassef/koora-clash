"""Draw the app icon and splash source images into app/assets/ (needs Pillow).

`npx capacitor-assets generate --assetPath app/assets` (run in CI) turns these into every
iOS/Android icon and splash size.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "app" / "assets"
BG_IN, BG_OUT = (20, 30, 54), (7, 11, 20)      # radial gradient, app colours (--bg2 → --bg)
LIME = (200, 255, 46)                           # --gold accent
INK = (11, 18, 0)


def background(size):
    img = Image.new("RGB", (size, size), BG_OUT)
    px = img.load()
    c = size / 2
    for y in range(size):
        for x in range(size):
            d = min(1.0, math.hypot(x - c, y - c) / (size * 0.72))
            px[x, y] = tuple(round(BG_IN[i] + (BG_OUT[i] - BG_IN[i]) * d) for i in range(3))
    return img


def polygon(cx, cy, r, rot, n=5):
    return [(cx + r * math.cos(rot + 2 * math.pi * k / n), cy + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def ball(diameter, ss=4):
    """A lime football with dark patches, drawn at ss× and downsampled for smooth edges."""
    D = diameter * ss
    R = D / 2
    img = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, D - 1, D - 1], fill=LIME + (255,))

    patches = Image.new("L", (D, D), 0)
    p = ImageDraw.Draw(patches)
    up = -math.pi / 2
    centre = polygon(R, R, R * 0.30, up)
    p.polygon(centre, fill=255)
    w = max(2, int(R * 0.055))
    for k in range(5):
        a = up + 2 * math.pi * k / 5
        vx, vy = R + R * 0.30 * math.cos(a), R + R * 0.30 * math.sin(a)
        ox, oy = R + R * 0.80 * math.cos(a), R + R * 0.80 * math.sin(a)
        p.line([(vx, vy), (ox, oy)], fill=255, width=w)
        # outer patch, pointing back at the centre, partly hidden past the rim
        p.polygon(polygon(ox + R * 0.14 * math.cos(a), oy + R * 0.14 * math.sin(a), R * 0.27, a + math.pi), fill=255)
        # seams between neighbouring outer patches
        b = a + 2 * math.pi / 5
        mid = a + math.pi / 5
        p.line([(R + R * 0.80 * math.cos(a), R + R * 0.80 * math.sin(a)),
                (R + R * 0.62 * math.cos(mid), R + R * 0.62 * math.sin(mid)),
                (R + R * 0.80 * math.cos(b), R + R * 0.80 * math.sin(b))], fill=255, width=w)
    rim = Image.new("L", (D, D), 0)
    ImageDraw.Draw(rim).ellipse([0, 0, D - 1, D - 1], fill=255)
    patches = Image.composite(patches, Image.new("L", (D, D), 0), rim)
    img.paste(Image.new("RGBA", (D, D), INK + (255,)), (0, 0), patches)
    return img.resize((diameter, diameter), Image.LANCZOS)


def glow(size, diameter):
    g = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size // 2
    r = int(diameter * 0.56)
    ImageDraw.Draw(g).ellipse([c - r, c - r, c + r, c + r], fill=LIME + (70,))
    return g.filter(ImageFilter.GaussianBlur(diameter * 0.09))


def centred(base, layer):
    x = (base.width - layer.width) // 2
    y = (base.height - layer.height) // 2
    base.alpha_composite(layer, (x, y))
    return base


def font(size):
    for name in ["impact.ttf", "Impact.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # Icon: full-bleed (iOS / legacy Android) and adaptive layers (Android 8+, safe zone = inner 66%)
    bg = background(1024).convert("RGBA")
    bg.save(OUT / "icon-background.png")
    icon = centred(centred(bg.copy(), glow(1024, 620)), ball(620))
    icon.convert("RGB").save(OUT / "icon-only.png")
    fg = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    centred(centred(fg, glow(1024, 520)), ball(520)).save(OUT / "icon-foreground.png")

    # Splash: ball + name on the app background
    splash = background(2732).convert("RGBA")
    centred(splash, glow(2732, 760))
    b = ball(760)
    splash.alpha_composite(b, ((2732 - 760) // 2, 2732 // 2 - 520))
    d = ImageDraw.Draw(splash)
    f = font(220)
    text = "KOORA CLASH"
    w = d.textlength(text, font=f)
    d.text(((2732 - w) / 2, 2732 // 2 + 330), text, font=f, fill=(244, 246, 251))
    splash = splash.convert("RGB")
    splash.save(OUT / "splash.png")
    splash.save(OUT / "splash-dark.png")
    print("OK  wrote", ", ".join(sorted(p.name for p in OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
