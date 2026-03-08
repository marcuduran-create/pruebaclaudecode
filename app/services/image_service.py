"""
Image composition service — uses Pillow only (zero API tokens).
Pipeline:
  1. Open source image
  2. Resize/crop to platform spec
  3. Draw semi-transparent dark band at bottom
  4. Render short_text overlay (large, bold)
  5. Render CTA (smaller)
  6. Optional logo watermark (top-right)
  7. Save JPEG to assets/output/
"""
import textwrap
import uuid
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from app.config import BASE_DIR, OUTPUT_DIR

PLATFORM_SIZES = {
    "instagram": (1080, 1080),
    "facebook": (1200, 630),
}


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore


def _crop_center(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Resize then center-crop to exact target dimensions."""
    src_w, src_h = img.size
    src_ratio = src_w / src_h
    tgt_ratio = target_w / target_h

    if src_ratio > tgt_ratio:
        # Image wider than target: fit height, crop width
        new_h = target_h
        new_w = int(src_w * (target_h / src_h))
    else:
        new_w = target_w
        new_h = int(src_h * (target_w / src_w))

    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return img.crop((left, top, left + target_w, top + target_h))


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    for path in font_paths:
        try:
            return ImageFont.truetype(path, size)
        except (IOError, OSError):
            continue
    return ImageFont.load_default()


def compose_image(
    source_path: Path,
    short_text: str,
    cta: str,
    platform: str,
    brand: dict,
) -> Path:
    """
    Compose a branded social media image.
    Returns the path to the generated output file.
    """
    target_w, target_h = PLATFORM_SIZES.get(platform.lower(), PLATFORM_SIZES["instagram"])
    primary_rgb = _hex_to_rgb(brand.get("primary_color", "#1A73E8"))
    secondary_rgb = _hex_to_rgb(brand.get("secondary_color", "#FFFFFF"))

    # --- 1. Open and resize/crop source image ---
    img = Image.open(source_path).convert("RGB")
    img = _crop_center(img, target_w, target_h)

    draw = ImageDraw.Draw(img, "RGBA")

    # --- 2. Dark gradient band at the bottom (35% height) ---
    band_h = int(target_h * 0.38)
    band_top = target_h - band_h

    # Draw gradient from transparent to dark
    for y in range(band_h):
        alpha = int(200 * (y / band_h))  # 0 → 200 opacity
        draw.rectangle(
            [(0, band_top + y), (target_w, band_top + y + 1)],
            fill=(0, 0, 0, alpha),
        )

    # Add subtle brand color strip at very bottom (10px)
    draw.rectangle(
        [(0, target_h - 10), (target_w, target_h)],
        fill=(*primary_rgb, 230),
    )

    # --- 3. Short overlay text (large, centered) ---
    font_large = _load_font(int(target_h * 0.075))
    font_medium = _load_font(int(target_h * 0.038))
    font_small = _load_font(int(target_h * 0.030))

    text_x = target_w // 2
    text_y = band_top + int(band_h * 0.12)

    # Wrap short_text if needed
    wrapped = textwrap.fill(short_text, width=22)

    # Shadow
    draw.text((text_x + 2, text_y + 2), wrapped, font=font_large, fill=(0, 0, 0, 180), anchor="mt")
    # Main text
    draw.text((text_x, text_y), wrapped, font=font_large, fill=(*secondary_rgb, 255), anchor="mt")

    # --- 4. CTA text ---
    if cta:
        cta_y = target_h - int(band_h * 0.28)
        cta_wrapped = textwrap.fill(cta, width=45)
        draw.text((text_x + 1, cta_y + 1), cta_wrapped, font=font_small, fill=(0, 0, 0, 150), anchor="mt")
        draw.text((text_x, cta_y), cta_wrapped, font=font_small, fill=(*primary_rgb, 240), anchor="mt")

    # --- 5. Optional logo watermark (top-right) ---
    logo_path = BASE_DIR / brand.get("logo_path", "assets/logo.png")
    if logo_path.exists():
        try:
            logo = Image.open(logo_path).convert("RGBA")
            logo_max = int(target_w * 0.12)
            logo.thumbnail((logo_max, logo_max), Image.LANCZOS)
            margin = int(target_w * 0.02)
            lx = target_w - logo.width - margin
            ly = margin
            # Paste with alpha mask
            img.paste(logo, (lx, ly), logo)
        except Exception:
            pass

    # --- 6. Save output ---
    out_name = f"{uuid.uuid4().hex}.jpg"
    out_path = OUTPUT_DIR / out_name
    img.save(out_path, "JPEG", quality=90, optimize=True)
    return out_path
