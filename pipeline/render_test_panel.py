"""Render Korean comic speech bubble, caption box, and SFX onto a Clean-Art panel."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


INK_COLOR = (42, 30, 23, 255)
WHITE = (255, 255, 255, 255)
CAPTION_BG = (255, 232, 118, 255)
SFX_FILL = (255, 224, 51, 255)
SFX_ACCENT = (0, 198, 255, 255)


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    fonts_dir = Path(r"C:\Windows\Fonts")
    for name in candidates:
        path = fonts_dir / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def draw_rounded_speech_bubble(
    base: Image.Image,
    bbox: tuple[int, int, int, int],
    tail_points: list[tuple[int, int]],
    text: str,
    font: ImageFont.FreeTypeFont,
    scale: int = 2,
) -> Image.Image:
    w, h = base.size
    overlay = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    x1, y1, x2, y2 = [c * scale for c in bbox]
    s_tail = [(px * scale, py * scale) for px, py in tail_points]
    stroke = 5 * scale

    # Drop shadow for crisp print comic feel
    shadow_offset = 6 * scale
    draw.rounded_rectangle(
        [x1 + shadow_offset, y1 + shadow_offset, x2 + shadow_offset, y2 + shadow_offset],
        radius=34 * scale,
        fill=(42, 30, 23, 55),
    )

    # Outline pass (bubble + tail)
    draw.rounded_rectangle(
        [x1, y1, x2, y2],
        radius=34 * scale,
        fill=WHITE,
        outline=INK_COLOR,
        width=stroke,
    )
    draw.polygon(s_tail, fill=WHITE, outline=INK_COLOR)
    # Re-stroke tail edges cleanly and mask interior seam
    draw.line([s_tail[0], s_tail[1], s_tail[2]], fill=INK_COLOR, width=stroke, joint="curve")
    draw.rounded_rectangle(
        [x1 + stroke, y1 + stroke, x2 - stroke, y2 - stroke],
        radius=30 * scale,
        fill=WHITE,
    )

    # Centered multiline Korean text
    lines = text.split("\n")
    line_heights = []
    line_widths = []
    for line in lines:
        lb = draw.textbbox((0, 0), line, font=font)
        line_widths.append(lb[2] - lb[0])
        line_heights.append(lb[3] - lb[1])
    line_gap = 12 * scale
    total_h = sum(line_heights) + line_gap * (len(lines) - 1)
    cy = (y1 + y2 - total_h) // 2 - 4 * scale
    for line, lw, lh in zip(lines, line_widths, line_heights):
        cx = (x1 + x2 - lw) // 2
        draw.text((cx, cy), line, font=font, fill=INK_COLOR)
        cy += lh + line_gap

    downsampled = overlay.resize((w, h), Image.Resampling.LANCZOS)
    return Image.alpha_composite(base, downsampled)


def draw_caption_box(
    base: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    scale: int = 2,
) -> Image.Image:
    w, h = base.size
    overlay = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    x, y = pos[0] * scale, pos[1] * scale
    tb = draw.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    pad_x, pad_y = 22 * scale, 13 * scale
    box = [x, y, x + tw + pad_x * 2, y + th + pad_y * 2]
    stroke = 4 * scale
    sh = 5 * scale

    draw.rectangle([box[0] + sh, box[1] + sh, box[2] + sh, box[3] + sh], fill=INK_COLOR)
    draw.rectangle(box, fill=CAPTION_BG, outline=INK_COLOR, width=stroke)
    draw.text((x + pad_x, y + pad_y - 3 * scale), text, font=font, fill=INK_COLOR)

    downsampled = overlay.resize((w, h), Image.Resampling.LANCZOS)
    return Image.alpha_composite(base, downsampled)


def draw_sfx(
    base: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    angle: float = -12.0,
) -> Image.Image:
    layer = Image.new("RGBA", (500, 220), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    # Outer dark ink + white rim + bright comic yellow fill
    draw.text((40, 40), text, font=font, fill=SFX_ACCENT, stroke_width=14, stroke_fill=INK_COLOR)
    draw.text((34, 34), text, font=font, fill=SFX_FILL, stroke_width=8, stroke_fill=WHITE)
    draw.text((34, 34), text, font=font, fill=SFX_FILL, stroke_width=3, stroke_fill=INK_COLOR)
    rotated = layer.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    out = base.copy()
    out.alpha_composite(rotated, dest=pos)
    return out


def main() -> None:
    src = Path(r"d:\교과서 코믹스\episodes\S1_U1_EP01_magnet\raw_panels\panel_01_test.png")
    dst = Path(r"d:\교과서 코믹스\episodes\S1_U1_EP01_magnet\comic_out\panel_01_korean_preview.png")

    img = Image.open(src).convert("RGBA")
    w, h = img.size

    scale = 2
    bubble_font = load_font(["H2GTRE.TTF", "malgunbd.ttf"], int(h * 0.040 * scale))
    caption_font = load_font(["H2HDRM.TTF", "malgunbd.ttf"], int(h * 0.026 * scale))
    sfx_font = load_font(["H2HDRM.TTF", "malgunbd.ttf"], int(h * 0.092))

    # 1. Top-left episode caption box inside the cream header strip
    img = draw_caption_box(
        img,
        pos=(int(w * 0.032), int(h * 0.036)),
        text="EP.01 자석의 이용  |  보이지 않는 손?",
        font=caption_font,
        scale=scale,
    )

    # 2. Speech bubble in upper-left/center cream header pointing toward Haru
    img = draw_rounded_speech_bubble(
        img,
        bbox=(int(w * 0.045), int(h * 0.132), int(w * 0.545), int(h * 0.295)),
        tail_points=[
            (int(w * 0.47), int(h * 0.275)),
            (int(w * 0.575), int(h * 0.395)),
            (int(w * 0.52), int(h * 0.245)),
        ],
        text="우와!! 안 닿았는데\n클립만 공중으로 촥 붙었어!",
        font=bubble_font,
        scale=scale,
    )

    # 3. Dynamic comic SFX near the levitating paperclips
    img = draw_sfx(
        img,
        pos=(int(w * 0.04), int(h * 0.47)),
        text="촥~!!",
        font=sfx_font,
        angle=-14.0,
    )

    # 4. Crisp comic panel outer border
    border_draw = ImageDraw.Draw(img)
    border_draw.rectangle([4, 4, w - 5, h - 5], outline=INK_COLOR, width=8)

    dst.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(dst, quality=95)
    print(f"Saved preview: {dst} ({w}x{h})")


if __name__ == "__main__":
    main()
