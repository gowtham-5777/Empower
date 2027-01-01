"""Run with Pillow and Arial installed. Generate all icons from BrandLogo paths."""

from pathlib import Path
import re
from PIL import Image, ImageDraw, ImageFont, ImageColor

root = Path(__file__).parent
out = root / "public"
paths = re.findall(
    r' d="([^"]+)"', (root / "src/components/common/BrandLogo.jsx").read_text(encoding="utf-8")
)
navy = "#161B33"
(
    out / "favicon.svg"
).write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
<linearGradient id="p" x2="0" y2="100%"><stop stop-color="#818CF8"/><stop offset="1" stop-color="#34D399"/></linearGradient>
<rect width="100" height="100" rx="22" fill="{navy}"/>
<g transform="translate(11 11) scale(.78)"><path fill="#F8FAFC" d="{paths[0]}"/><path fill="url(#p)" d="{paths[1]}"/></g></svg>""")


def polygon(path, scale):
    points = []
    for cmd, args in re.findall(r"([MLVQ])([.0-9 ]+)", path):
        values = list(map(float, args.split()))
        if cmd == "Q":
            a = points[-1]
            for i in range(1, 21):
                t = i / 20
                points.append(
                    tuple(
                        (1 - t) ** 2 * a[k]
                        + 2 * t * (1 - t) * values[k]
                        + t * t * values[k + 2]
                        for k in range(2)
                    )
                )
        else:
            points.append((points[-1][0], values[0]) if cmd == "V" else values)
    return [(x * scale, y * scale) for x, y in points]


def mark(size):
    n = size * 4
    image = Image.new("RGB", (n, n), navy)
    ImageDraw.Draw(image).polygon(polygon(paths[0], n / 100), "#F8FAFC")
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).polygon(polygon(paths[1], n / 100), 255)
    colors = [ImageColor.getrgb(c) for c in ("#818CF8", "#34D399")]
    for y in range(n):
        t = min(1, max(0, (y / n - 0.05) / 0.9))
        image.paste(
            tuple(round(a + (b - a) * t) for a, b in zip(*colors)),
            (0, y, n, y + 1),
            mask.crop((0, y, n, y + 1)),
        )
    return image.resize((size, size), Image.Resampling.LANCZOS)


icon = Image.new("RGB", (180, 180), navy)
icon.paste(mark(140), (20, 20))
icon.save(out / "apple-touch-icon.png")
card = Image.new("RGB", (1200, 630), navy)
card.paste(mark(240), (480, 80))
draw = ImageDraw.Draw(card)
font = ImageFont.truetype("arialbd.ttf", 96)
x = (1200 - font.getlength("EMPOWER.")) / 2
draw.text((x, 330), "EMPOWER", "white", font)
draw.text((x + font.getlength("EMPOWER"), 330), ".", "#10B981", font)
draw.text(
    (600, 490),
    "Hyperlocal Gig & Temporary Work Marketplace · 5 Indian Cities",
    "#CBD5FF",
    ImageFont.truetype("arial.ttf", 34),
    anchor="mm",
)
card.save(out / "og-card.png")
