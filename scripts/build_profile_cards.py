#!/usr/bin/env python3
"""Build picture cards for mac-dev-setup and tps.sh from local source images."""

from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "cards"
FONT_REG = "/usr/share/fonts/truetype/macos/Inter-Regular.ttf"
FONT_MED = "/usr/share/fonts/truetype/macos/Inter-Medium.ttf"
FONT_SEMI = "/usr/share/fonts/truetype/macos/Inter-SemiBold.ttf"

CARDS = [
    {
        "slug": "macsetup",
        "source": Path("/tmp/og/macsetup.png"),
        "title": "mac-dev-setup",
        "platform": "Mac",
        "lines": [
            "Set up, back up and restore a development Mac.",
            "Eighteen phases, with a dry run.",
        ],
        "alt": "mac-dev-setup. Set up, back up and restore a development Mac. Picture: a dry run filling a new Mac.",
        "crop": (0.00, 0.00, 1.00, 1.00),
    },
    {
        "slug": "tps",
        "source": Path("/tmp/og/tps.png"),
        "title": "tps.sh",
        "platform": "Mac",
        "lines": [
            "Local models against the Claude API:",
            "speed, quality and cost.",
        ],
        "alt": "tps.sh. Local models against the Claude API: speed, quality and cost. Picture: seven models writing at measured speeds.",
        "crop": (0.00, 0.00, 1.00, 1.00),
    },
]

THEMES = {
    "light": {
        "bg": (255, 255, 255),
        "stroke": (213, 218, 225),
        "title": (20, 24, 29),
        "muted": (84, 93, 104),
        "pic_bg": (245, 247, 250),
    },
    "dark": {
        "bg": (16, 21, 28),
        "stroke": (44, 54, 67),
        "title": (238, 241, 245),
        "muted": (162, 173, 186),
        "pic_bg": (18, 24, 32),
    },
}

SIZES = {
    "big": {"w": 412, "h": 345, "pic_h": 253, "title": 17, "body": 13, "pad": 16},
    "small": {"w": 280, "h": 282, "pic_h": 170, "title": 15, "body": 12, "pad": 14},
}


def fit_contain(im: Image.Image, box: tuple[float, float, float, float], size: tuple[int, int], bg: tuple[int, int, int]) -> Image.Image:
    w, h = im.size
    l, t, r, b = box
    cropped = im.crop((int(l * w), int(t * h), int(r * w), int(b * h))).convert("RGB")
    tw, th = size
    scale = min(tw / cropped.width, th / cropped.height)
    nw, nh = max(1, int(cropped.width * scale)), max(1, int(cropped.height * scale))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", size, bg)
    canvas.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
    return canvas


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def render_card(card: dict, size_name: str, theme_name: str) -> Image.Image:
    spec = SIZES[size_name]
    theme = THEMES[theme_name]
    scale = 2
    w, h = spec["w"] * scale, spec["h"] * scale
    pad = 4 * scale
    pic_h = spec["pic_h"] * scale
    radius = 10 * scale

    canvas = Image.new("RGB", (w, h), theme["bg"])
    draw = ImageDraw.Draw(canvas)

    pic_w = w - pad * 2
    picture = fit_contain(Image.open(card["source"]), card["crop"], (pic_w, pic_h), theme["pic_bg"])
    canvas.paste(picture, (pad, pad))

    # Caption
    title_font = ImageFont.truetype(FONT_SEMI, spec["title"] * scale)
    body_font = ImageFont.truetype(FONT_REG, spec["body"] * scale)
    plat_font = ImageFont.truetype(FONT_MED, (spec["body"] - 1) * scale)
    x = spec["pad"] * scale
    y = (spec["pic_h"] + 18) * scale
    draw.text((x, y), card["title"], font=title_font, fill=theme["title"])
    plat = card["platform"]
    pw = draw.textlength(plat, font=plat_font)
    draw.text((w - spec["pad"] * scale - pw, y + 2 * scale), plat, font=plat_font, fill=theme["muted"])
    y += 22 * scale
    for line in card["lines"]:
        draw.text((x, y), line, font=body_font, fill=theme["muted"])
        y += 18 * scale

    # Frame
    framed = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    framed.paste(canvas, (0, 0))
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rounded_rectangle((1, 1, w - 2, h - 2), radius=radius, outline=theme["stroke"] + (255,), width=scale)
    framed = Image.alpha_composite(framed, overlay)
    mask = rounded_mask((w, h), radius)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(framed, (0, 0))
    out.putalpha(mask)
    return out.resize((spec["w"], spec["h"]), Image.Resampling.LANCZOS)


def write_svg(path: Path, image: Image.Image, alt: str) -> None:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="WEBP", quality=86, method=6)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    w, h = image.size
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{alt}">\n'
        f"<title>{alt}</title>\n"
        f'<image width="{w}" height="{h}" href="data:image/webp;base64,{b64}"/>\n'
        f"</svg>\n"
    )
    path.write_text(svg)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [c["source"] for c in CARDS if not c["source"].exists()]
    if missing:
        raise SystemExit(f"Missing source images: {missing}")
    for card in CARDS:
        for size_name in SIZES:
            for theme_name in THEMES:
                image = render_card(card, size_name, theme_name)
                dest = OUT / f"{card['slug']}-{size_name}-{theme_name}.svg"
                write_svg(dest, image, card["alt"])
                preview = Path("/tmp/cards") / f"{card['slug']}-{size_name}-{theme_name}.png"
                preview.parent.mkdir(parents=True, exist_ok=True)
                image.save(preview)
                print(dest)


if __name__ == "__main__":
    main()
