"""Real-time marketing asset rendering (flyers, postcards, brochures, squares).

Rendered with Pillow so it works without an external image model. The bundled
DejaVu fonts keep output identical on macOS and the Linux serverless runtime.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path(__file__).resolve().parents[3] / "infrastructure" / "assets" / "fonts"
FONT_REGULAR = FONT_DIR / "DejaVuSans.ttf"
FONT_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"

CANVAS_SIZES: dict[str, tuple[int, int]] = {
    "flyer": (1080, 1350),
    "postcard": (1200, 800),
    "brochure": (1240, 1754),
    "square": (1080, 1080),
}


def _font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REGULAR
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.load_default(size)


def _wrap(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in (text or "").splitlines() or [""]:
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if font.getlength(candidate) <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def _mix(hex_color: str, other: tuple[int, int, int], ratio: float) -> tuple[int, int, int]:
    value = (hex_color or "#4f46e5").lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    try:
        base = tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))
    except ValueError:
        base = (79, 70, 229)
    return tuple(int(base[i] + (other[i] - base[i]) * ratio) for i in range(3))  # type: ignore[return-value]


def render_asset(
    *,
    kind: str = "flyer",
    title: str,
    subtitle: str = "",
    body: str = "",
    contact: str = "",
    brand: str = "Novixa AI",
    accent: str = "#4f46e5",
) -> bytes:
    width, height = CANVAS_SIZES.get((kind or "").strip().lower(), CANVAS_SIZES["square"])
    image = Image.new("RGB", (width, height), accent)
    draw = ImageDraw.Draw(image)

    # Soft background shapes for depth.
    draw.ellipse(
        [width * 0.55, -height * 0.15, width * 1.25, height * 0.45],
        fill=_mix(accent, (255, 255, 255), 0.22),
    )
    draw.ellipse(
        [-width * 0.3, height * 0.7, width * 0.45, height * 1.3],
        fill=_mix(accent, (255, 255, 255), 0.12),
    )

    margin = int(min(width, height) * 0.06)
    pad = int(min(width, height) * 0.07)
    draw.rounded_rectangle(
        [margin, margin, width - margin, height - margin],
        radius=int(min(width, height) * 0.04),
        fill="#ffffff",
    )
    inner_left = margin + pad
    inner_right = width - margin - pad
    inner_width = inner_right - inner_left
    y = margin + pad

    brand_font = _font(max(18, int(width * 0.024)), bold=True)
    draw.text((inner_left, y), brand.upper(), font=brand_font, fill=_mix(accent, (0, 0, 0), 0.25))
    y += int(brand_font.size * 1.9)

    # Title shrinks until it fits the available height.
    title_size = int(width * 0.085)
    title_lines: list[str] = []
    title_font = _font(title_size, bold=True)
    for _ in range(8):
        title_font = _font(title_size, bold=True)
        title_lines = _wrap(title or "Your headline", title_font, inner_width)
        if len(title_lines) <= 4:
            break
        title_size = int(title_size * 0.88)
    for line in title_lines:
        draw.text((inner_left, y), line, font=title_font, fill="#0f172a")
        y += int(title_font.size * 1.18)
    y += int(title_font.size * 0.25)

    accent_bar = max(6, int(width * 0.008))
    draw.rounded_rectangle(
        [inner_left, y, inner_left + int(inner_width * 0.22), y + accent_bar],
        radius=accent_bar,
        fill=accent,
    )
    y += accent_bar + int(width * 0.025)

    if subtitle:
        sub_font = _font(max(20, int(width * 0.034)), bold=True)
        for line in _wrap(subtitle, sub_font, inner_width)[:4]:
            draw.text((inner_left, y), line, font=sub_font, fill=_mix(accent, (0, 0, 0), 0.15))
            y += int(sub_font.size * 1.3)
        y += int(width * 0.012)

    if body:
        body_font = _font(max(16, int(width * 0.026)))
        max_body_lines = max(
            2, int((height - margin - pad - y - width * 0.11) / (body_font.size * 1.35))
        )
        lines = _wrap(body, body_font, inner_width)
        if len(lines) > max_body_lines:
            last = lines[max_body_lines - 1]
            lines = [
                *lines[: max_body_lines - 1],
                last[: max(0, len(last) - 1)] + "…",
            ]
        for line in lines:
            draw.text((inner_left, y), line, font=body_font, fill="#334155")
            y += int(body_font.size * 1.35)

    if contact:
        contact_font = _font(max(14, int(width * 0.021)))
        footer_y = height - margin - pad - contact_font.size
        draw.text((inner_left, footer_y), contact, font=contact_font, fill="#475569")

    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
