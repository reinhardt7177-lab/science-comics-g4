"""Production Korean comic renderer for Textbook Comics (G4 Science).

Reads an episode's `episode.json` and `raw_panels/panel_XX.png` (or renders a clean
storyboard placeholder if the raw panel has not been generated yet) and outputs:
  1. `comic_out/panels/panel_XX.png` — individual typeset panels
  2. `comic_out/<slug>_webtoon.png`  — vertical scroll webtoon strip + ending quiz card
  3. `comic_out/<slug>_print.html`   — A4 print-ready graphic novel book + quiz worksheet

Usage:
  python pipeline/render_comic.py episodes/S1_U1_EP01_magnet/episode.json
"""

from __future__ import annotations

import argparse
import html
import json
import textwrap
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


INK_COLOR = (38, 28, 24, 255)
WHITE = (255, 255, 255, 255)
CREAM_BG = (252, 248, 238, 255)
CAPTION_BG = (255, 232, 118, 255)
KOMI_BG = (232, 250, 255, 255)
KOMI_OUTLINE = (18, 130, 178, 255)
SEOYUN_BG = (242, 253, 248, 255)
SFX_FILL = (255, 224, 51, 255)
SFX_ACCENT = (0, 198, 255, 255)

SPEAKER_STYLES: dict[str, dict[str, Any]] = {
    "하루": {"bg": WHITE, "outline": INK_COLOR, "tag_bg": (247, 194, 66, 255)},
    "서윤": {"bg": SEOYUN_BG, "outline": INK_COLOR, "tag_bg": (122, 207, 176, 255)},
    "코미": {"bg": KOMI_BG, "outline": KOMI_OUTLINE, "tag_bg": (96, 205, 245, 255)},
    "내레이션": {"bg": CAPTION_BG, "outline": INK_COLOR, "tag_bg": CAPTION_BG},
}


def load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont:
    fonts_dir = Path(r"C:\Windows\Fonts")
    for name in candidates:
        path = fonts_dir / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def sanitize_text(text: str) -> str:
    return text.replace("—", "~").replace("–", "-").replace("…", "...")


def wrap_korean(text: str, max_chars: int = 15) -> list[str]:
    text = sanitize_text(text)
    lines: list[str] = []
    for paragraph in text.split("\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        wrapped = textwrap.wrap(paragraph, width=max_chars, break_long_words=True)
        lines.extend(wrapped or [paragraph])
    return lines


def make_storyboard_placeholder(panel: dict[str, Any], size: tuple[int, int] = (1200, 900)) -> Image.Image:
    w, h = size
    img = Image.new("RGBA", (w, h), (242, 236, 223, 255))
    draw = ImageDraw.Draw(img)

    # Subtle grid
    for gx in range(0, w, 60):
        draw.line([(gx, 0), (gx, h)], fill=(226, 218, 202, 255), width=1)
    for gy in range(0, h, 60):
        draw.line([(0, gy), (w, gy)], fill=(226, 218, 202, 255), width=1)

    title_font = load_font(["H2HDRM.TTF", "malgunbd.ttf"], 34)
    body_font = load_font(["malgunbd.ttf", "H2GTRE.TTF"], 26)
    small_font = load_font(["malgun.ttf", "malgunbd.ttf"], 22)

    badge = f"PANEL {panel['panel_no']:02d}  |  {panel.get('shot_type', 'Medium Shot')}"
    if panel.get("video_scene"):
        badge += "  [VIDEO SCENE]"
    draw.rounded_rectangle([40, h - 255, w - 40, h - 40], radius=20, fill=(255, 255, 255, 220), outline=INK_COLOR, width=3)
    draw.text((70, h - 230), badge, font=title_font, fill=(180, 95, 20, 255))

    summary_lines = wrap_korean(panel.get("scene_summary_ko", ""), max_chars=42)
    cy = h - 175
    for line in summary_lines[:3]:
        draw.text((70, cy), line, font=body_font, fill=INK_COLOR)
        cy += 36

    chars = ", ".join(panel.get("characters", []))
    draw.text((70, h - 72), f"등장: {chars or '배경/소품'}", font=small_font, fill=(90, 80, 72, 255))
    return img


def draw_caption_box(
    base: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    scale: int = 2,
    align_right: bool = False,
) -> Image.Image:
    w, h = base.size
    overlay = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    lines = wrap_korean(text, max_chars=26)
    widths, heights = [], []
    for line in lines:
        tb = draw.textbbox((0, 0), line, font=font)
        widths.append(tb[2] - tb[0])
        heights.append(tb[3] - tb[1])
    line_gap = 8 * scale
    tw = max(widths) if widths else 0
    th = sum(heights) + line_gap * max(0, len(lines) - 1)

    pad_x, pad_y = 20 * scale, 12 * scale
    box_w = tw + pad_x * 2
    box_h = th + pad_y * 2
    x = (w - pos[0]) * scale - box_w if align_right else pos[0] * scale
    y = pos[1] * scale
    box = [x, y, x + box_w, y + box_h]
    sh = 5 * scale
    draw.rectangle([box[0] + sh, box[1] + sh, box[2] + sh, box[3] + sh], fill=INK_COLOR)
    draw.rectangle(box, fill=CAPTION_BG, outline=INK_COLOR, width=4 * scale)

    cy = y + pad_y - 2 * scale
    for line, lh in zip(lines, heights):
        draw.text((x + pad_x, cy), line, font=font, fill=INK_COLOR)
        cy += lh + line_gap

    return Image.alpha_composite(base, overlay.resize((w, h), Image.Resampling.LANCZOS))


def draw_speech_bubble(
    base: Image.Image,
    bubble: dict[str, Any],
    idx: int,
    total_bubbles: int,
    font: ImageFont.FreeTypeFont,
    tag_font: ImageFont.FreeTypeFont,
    scale: int = 2,
    top_offset_px: int = 0,
) -> Image.Image:
    w, h = base.size
    overlay = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    speaker = bubble.get("speaker", "하루")
    text = bubble.get("text", "")
    style = SPEAKER_STYLES.get(speaker, SPEAKER_STYLES["하루"])
    pos_hint = bubble.get("position") or ("top-left" if idx == 0 else "top-right")

    max_chars = 14 if total_bubbles >= 2 else 18
    lines = wrap_korean(text, max_chars=max_chars)
    widths, heights = [], []
    for line in lines:
        tb = draw.textbbox((0, 0), line, font=font)
        widths.append(tb[2] - tb[0])
        heights.append(tb[3] - tb[1])

    line_gap = 10 * scale
    text_w = max(widths) if widths else 120 * scale
    text_h = sum(heights) + line_gap * max(0, len(lines) - 1)
    pad_x = 30 * scale
    pad_y = 22 * scale
    bw = min(int(w * scale * (0.46 if total_bubbles >= 2 else 0.56)), max(text_w + pad_x * 2, int(w * scale * 0.28)))
    bh = text_h + pad_y * 2

    margin_x = int(w * scale * 0.032)
    margin_top = int(h * scale * 0.045) + top_offset_px * scale
    if pos_hint == "top-right":
        x1 = w * scale - margin_x - bw
        y1 = margin_top + (int(h * scale * 0.03) if total_bubbles >= 2 else 0)
    elif pos_hint == "top-center":
        x1 = (w * scale - bw) // 2
        y1 = margin_top
    elif pos_hint == "bottom-left":
        x1 = margin_x
        y1 = h * scale - int(h * scale * 0.05) - bh
    elif pos_hint == "bottom-right":
        x1 = w * scale - margin_x - bw
        y1 = h * scale - int(h * scale * 0.05) - bh
    else:  # top-left
        x1 = margin_x
        y1 = margin_top

    x2, y2 = x1 + bw, y1 + bh
    stroke = 4 * scale
    radius = 30 * scale if speaker != "내레이션" else 10 * scale

    # Drop shadow
    sh = 5 * scale
    draw.rounded_rectangle([x1 + sh, y1 + sh, x2 + sh, y2 + sh], radius=radius, fill=(38, 28, 24, 55))

    # Tail for character speech (not narration)
    tail_dir = bubble.get("tail", "down-right" if "left" in pos_hint else "down-left")
    if speaker != "내레이션" and tail_dir != "none":
        if tail_dir == "down-right":
            tail = [
                (x2 - int(bw * 0.28), y2 - 6 * scale),
                (x2 - int(bw * 0.06), y2 + int(h * scale * 0.075)),
                (x2 - int(bw * 0.14), y2 - 8 * scale),
            ]
        elif tail_dir == "down-left":
            tail = [
                (x1 + int(bw * 0.14), y2 - 8 * scale),
                (x1 + int(bw * 0.06), y2 + int(h * scale * 0.075)),
                (x1 + int(bw * 0.28), y2 - 6 * scale),
            ]
        elif tail_dir == "up-center":
            cx = (x1 + x2) // 2
            tail = [
                (cx - 18 * scale, y1 + 6 * scale),
                (cx, y1 - int(h * scale * 0.065)),
                (cx + 18 * scale, y1 + 6 * scale),
            ]
        else:
            cx = (x1 + x2) // 2
            tail = [
                (cx - 18 * scale, y2 - 6 * scale),
                (cx, y2 + int(h * scale * 0.07)),
                (cx + 18 * scale, y2 - 6 * scale),
            ]
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=style["bg"], outline=style["outline"], width=stroke)
        draw.polygon(tail, fill=style["bg"], outline=style["outline"])
        draw.line([tail[0], tail[1], tail[2]], fill=style["outline"], width=stroke)
        draw.rounded_rectangle(
            [x1 + stroke, y1 + stroke, x2 - stroke, y2 - stroke],
            radius=max(6 * scale, radius - stroke),
            fill=style["bg"],
        )
    else:
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=style["bg"], outline=style["outline"], width=stroke)

    # Small speaker badge pill on top-left corner of bubble
    if speaker != "내레이션":
        sb = draw.textbbox((0, 0), speaker, font=tag_font)
        sw, sh_t = sb[2] - sb[0], sb[3] - sb[1]
        tx1 = x1 + 18 * scale
        ty1 = y1 - sh_t // 2 - 8 * scale
        tx2 = tx1 + sw + 22 * scale
        ty2 = ty1 + sh_t + 12 * scale
        draw.rounded_rectangle([tx1, ty1, tx2, ty2], radius=12 * scale, fill=style["tag_bg"], outline=style["outline"], width=3 * scale)
        draw.text((tx1 + 11 * scale, ty1 + 4 * scale), speaker, font=tag_font, fill=INK_COLOR)

    # Multiline centered Korean text
    cy = (y1 + y2 - text_h) // 2 - 2 * scale
    for line, lw, lh in zip(lines, widths, heights):
        cx = (x1 + x2 - lw) // 2
        draw.text((cx, cy), line, font=font, fill=INK_COLOR)
        cy += lh + line_gap

    return Image.alpha_composite(base, overlay.resize((w, h), Image.Resampling.LANCZOS))


def draw_sfx(
    base: Image.Image,
    sfx: dict[str, Any],
    font: ImageFont.FreeTypeFont,
) -> Image.Image:
    w, h = base.size
    text = sfx.get("text", "")
    if not text:
        return base
    angle = float(sfx.get("angle", -12.0))
    layer = Image.new("RGBA", (540, 220), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    draw.text((40, 40), text, font=font, fill=SFX_ACCENT, stroke_width=13, stroke_fill=INK_COLOR)
    draw.text((34, 34), text, font=font, fill=SFX_FILL, stroke_width=7, stroke_fill=WHITE)
    draw.text((34, 34), text, font=font, fill=SFX_FILL, stroke_width=3, stroke_fill=INK_COLOR)
    rotated = layer.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    bbox = rotated.getbbox()
    if bbox:
        rotated = rotated.crop(bbox)

    pos_hint = sfx.get("position", "mid-left")
    if pos_hint == "mid-right":
        dest = (max(10, w - rotated.width - int(w * 0.04)), int(h * 0.44))
    elif pos_hint == "top-right":
        dest = (max(10, w - rotated.width - int(w * 0.05)), int(h * 0.14))
    elif pos_hint == "bottom-right":
        dest = (max(10, w - rotated.width - int(w * 0.05)), max(10, h - rotated.height - int(h * 0.08)))
    elif pos_hint == "bottom-left":
        dest = (int(w * 0.04), max(10, h - rotated.height - int(h * 0.06)))
    else:
        dest = (int(w * 0.04), int(h * 0.44))

    out = base.copy()
    out.alpha_composite(rotated, dest=dest)
    return out


def render_single_panel(panel: dict[str, Any], raw_path: Path, out_path: Path) -> Image.Image:
    if raw_path.exists():
        img = Image.open(raw_path).convert("RGBA")
    else:
        img = make_storyboard_placeholder(panel)

    w, h = img.size
    scale = 2
    bubble_font = load_font(["H2GTRE.TTF", "malgunbd.ttf"], int(h * 0.036 * scale))
    tag_font = load_font(["H2HDRM.TTF", "malgunbd.ttf"], int(h * 0.020 * scale))
    caption_font = load_font(["H2HDRM.TTF", "malgunbd.ttf"], int(h * 0.024 * scale))
    sfx_font = load_font(["H2HDRM.TTF", "malgunbd.ttf"], int(h * 0.082))

    cap_pos_hint = panel.get("caption_position", "top-left") if panel.get("caption") else None
    if panel.get("caption"):
        if cap_pos_hint == "bottom-left":
            img = draw_caption_box(img, (int(w * 0.03), int(h * 0.89)), panel["caption"], caption_font, scale=scale)
        elif cap_pos_hint == "bottom-right":
            img = draw_caption_box(img, (int(w * 0.03), int(h * 0.89)), panel["caption"], caption_font, scale=scale, align_right=True)
        elif cap_pos_hint == "top-right":
            img = draw_caption_box(img, (int(w * 0.03), int(h * 0.03)), panel["caption"], caption_font, scale=scale, align_right=True)
        else:
            img = draw_caption_box(img, (int(w * 0.03), int(h * 0.03)), panel["caption"], caption_font, scale=scale)

    bubbles = panel.get("bubbles", [])
    for idx, bubble in enumerate(bubbles):
        b_pos = bubble.get("position") or ("top-left" if idx == 0 else "top-right")
        # Auto-prevent bubble from overlapping a same-corner caption box
        offset = int(h * 0.095) if (cap_pos_hint and cap_pos_hint == b_pos and cap_pos_hint.startswith("top-")) else 0
        img = draw_speech_bubble(img, bubble, idx, len(bubbles), bubble_font, tag_font, scale=scale, top_offset_px=offset)

    if panel.get("sfx"):
        img = draw_sfx(img, panel["sfx"], sfx_font)

    # Outer frame
    border = ImageDraw.Draw(img)
    border.rectangle([4, 4, w - 5, h - 5], outline=INK_COLOR, width=8)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = img.convert("RGB")
    rgb.save(out_path, quality=95)
    return rgb


def build_webtoon_strip(episode: dict[str, Any], panel_imgs: list[Image.Image], out_path: Path) -> None:
    target_w = 1080
    pad_x = 40
    inner_w = target_w - pad_x * 2
    gap_y = 48

    resized = []
    for im in panel_imgs:
        new_h = int(im.height * (inner_w / im.width))
        resized.append(im.resize((inner_w, new_h), Image.Resampling.LANCZOS))

    header_h = 260
    footer_h = 680
    total_h = header_h + sum(im.height + gap_y for im in resized) + footer_h

    canvas = Image.new("RGB", (target_w, total_h), (252, 248, 238))
    draw = ImageDraw.Draw(canvas)

    h1_font = load_font(["H2HDRM.TTF", "malgunbd.ttf"], 44)
    h2_font = load_font(["H2GTRE.TTF", "malgunbd.ttf"], 28)
    body_font = load_font(["malgunbd.ttf", "H2GTRE.TTF"], 24)
    small_font = load_font(["malgun.ttf", "malgunbd.ttf"], 21)

    # Header banner
    draw.rectangle([0, 0, target_w, header_h - 24], fill=(38, 49, 77))
    draw.rounded_rectangle([pad_x, 34, 420, 82], radius=14, fill=(255, 214, 79))
    draw.text((pad_x + 20, 44), f"초4 과학 교과서 코믹스  |  {episode['episode_id']}", font=body_font, fill=(38, 28, 24))
    draw.text((pad_x, 106), episode["title"], font=h1_font, fill=(255, 255, 255))
    draw.text((pad_x, 174), f"2022 개정  {episode['unit_title']}  ·  {episode.get('subtitle', '')}", font=h2_font, fill=(178, 224, 248))

    cy = header_h
    for im in resized:
        canvas.paste(im, (pad_x, cy))
        cy += im.height + gap_y

    # Footer: Summary + Literacy Quiz Card
    draw.rounded_rectangle([pad_x, cy, target_w - pad_x, total_h - 40], radius=24, fill=(255, 255, 255), outline=(38, 28, 24), width=5)
    draw.rounded_rectangle([pad_x + 28, cy + 28, pad_x + 360, cy + 78], radius=14, fill=(255, 232, 118), outline=(38, 28, 24), width=3)
    draw.text((pad_x + 48, cy + 40), "오늘의 과학 핵심 쏙쏙 정리", font=body_font, fill=(38, 28, 24))

    ty = cy + 102
    for idx, pt in enumerate(episode.get("summary_points", [])[:3], start=1):
        for line in wrap_korean(f"{idx}. {pt}", max_chars=44):
            draw.text((pad_x + 36, ty), line, font=body_font, fill=(38, 28, 24))
            ty += 34
        ty += 6

    ty += 16
    draw.line([(pad_x + 32, ty), (target_w - pad_x - 32, ty)], fill=(220, 214, 200), width=3)
    ty += 22
    draw.text((pad_x + 36, ty), "문해력 확인 퀴즈 (정답은 인쇄용 워크지에!)", font=h2_font, fill=(18, 110, 160))
    ty += 46
    for q_idx, q in enumerate(episode.get("quiz", [])[:3], start=1):
        for line in wrap_korean(f"Q{q_idx}. {q['question']}", max_chars=46):
            draw.text((pad_x + 36, ty), line, font=small_font, fill=(45, 40, 36))
            ty += 30
        ty += 10

    canvas.save(out_path, quality=92)


def build_print_html(episode: dict[str, Any], panel_rel_paths: list[str], out_path: Path) -> None:
    pages = [panel_rel_paths[i : i + 4] for i in range(0, len(panel_rel_paths), 4)]
    esc = html.escape

    pages_html = []
    for p_idx, group in enumerate(pages, start=1):
        header_block = ""
        if p_idx == 1:
            header_block = f"""
            <div class="ep-banner">
              <div class="ep-badge">2022 개정 초등 4학년 과학 · {esc(episode['unit_title'])} · {esc(episode['episode_id'])}</div>
              <h1>{esc(episode['title'])}</h1>
              <p>{esc(episode.get('subtitle', ''))}</p>
            </div>
            """
        cards = "\n".join(
            f'<div class="panel-card"><img src="{esc(src)}" alt="panel" /></div>'
            for src in group
        )
        pages_html.append(
            f"""
            <section class="a4-page">
              {header_block}
              <div class="grid-2x2">{cards}</div>
              <div class="page-num">- {p_idx} -</div>
            </section>
            """
        )

    summary_items = "\n".join(f"<li>{esc(pt)}</li>" for pt in episode.get("summary_points", []))
    quiz_blocks = []
    answers = []
    for q_idx, q in enumerate(episode.get("quiz", []), start=1):
        opts = "\n".join(f"<li>{esc(opt)}</li>" for opt in q.get("options", []))
        quiz_blocks.append(
            f"""
            <div class="quiz-item">
              <div class="q-title">Q{q_idx}. {esc(q['question'])}</div>
              <ol class="q-opts">{opts}</ol>
            </div>
            """
        )
        answers.append(f"<li><strong>Q{q_idx} 정답:</strong> {esc(str(q['answer']))} — {esc(q['explanation'])}</li>")

    quiz_page = f"""
    <section class="a4-page worksheet-page">
      <div class="ws-header">
        <span>교과서 코믹스 부록</span>
        <h2>핵심 개념 쏙쏙 정리 &amp; 문해력 퀴즈</h2>
      </div>
      <div class="summary-box">
        <h3>오늘 배운 과학 핵심 3줄</h3>
        <ul>{summary_items}</ul>
      </div>
      <div class="quiz-box">
        <h3>문해력 확인 3문항</h3>
        {"".join(quiz_blocks)}
      </div>
      <div class="answer-box">
        <h4>선생님·정답 해설</h4>
        <ul>{"".join(answers)}</ul>
      </div>
      <div class="page-num">- {len(pages) + 1} -</div>
    </section>
    """

    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<title>{esc(episode['episode_id'])} - {esc(episode['title'])}</title>
<style>
  @page {{ size: A4 portrait; margin: 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 20px; background: #e8e3d8;
    font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; color: #261c18;
  }}
  .a4-page {{
    width: 210mm; min-height: 297mm; margin: 0 auto 20px; padding: 12mm;
    background: #fcf8ee; box-shadow: 0 8px 28px rgba(0,0,0,0.14);
    display: flex; flex-direction: column; justify-content: space-between;
    page-break-after: always;
  }}
  .ep-banner {{
    background: #26314d; color: #fff; border-radius: 14px; padding: 14px 20px; margin-bottom: 10mm;
  }}
  .ep-badge {{
    display: inline-block; background: #ffd64f; color: #261c18; font-weight: 800;
    font-size: 12px; padding: 4px 10px; border-radius: 8px; margin-bottom: 6px;
  }}
  .ep-banner h1 {{ margin: 4px 0; font-size: 22px; }}
  .ep-banner p {{ margin: 0; font-size: 13px; color: #cbe6fa; }}
  .grid-2x2 {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; flex: 1; align-content: start;
  }}
  .panel-card img {{ width: 100%; height: auto; display: block; border-radius: 4px; }}
  .page-num {{ text-align: center; font-weight: 700; font-size: 12px; color: #7a6f64; margin-top: 6mm; }}
  .ws-header {{ border-bottom: 3px solid #261c18; padding-bottom: 8px; margin-bottom: 14px; }}
  .ws-header span {{ background: #ffd64f; padding: 3px 10px; border-radius: 6px; font-weight: 800; font-size: 12px; }}
  .ws-header h2 {{ margin: 8px 0 0; font-size: 22px; }}
  .summary-box {{ background: #fff; border: 2px solid #261c18; border-radius: 12px; padding: 14px 18px; margin-bottom: 14px; }}
  .summary-box h3, .quiz-box h3 {{ margin: 0 0 8px; font-size: 16px; color: #126ea0; }}
  .summary-box ul {{ margin: 0; padding-left: 20px; line-height: 1.7; font-size: 14px; }}
  .quiz-box {{ background: #fff; border: 2px solid #261c18; border-radius: 12px; padding: 14px 18px; flex: 1; }}
  .quiz-item {{ margin-bottom: 14px; }}
  .q-title {{ font-weight: 800; font-size: 14px; margin-bottom: 6px; }}
  .q-opts {{ margin: 0; padding-left: 22px; font-size: 13px; line-height: 1.6; }}
  .answer-box {{ margin-top: 12px; background: #f2f8fc; border: 1px dashed #126ea0; border-radius: 10px; padding: 10px 14px; font-size: 12px; }}
  .answer-box h4 {{ margin: 0 0 6px; color: #126ea0; }}
  .answer-box ul {{ margin: 0; padding-left: 18px; line-height: 1.5; }}
  @media print {{
    body {{ background: #fff; padding: 0; }}
    .a4-page {{ margin: 0; box-shadow: none; }}
  }}
</style>
</head>
<body>
{"".join(pages_html)}
{quiz_page}
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Korean comic panels, webtoon PNG, and A4 print HTML.")
    parser.add_argument("episode_json", type=Path, help="Path to episode.json")
    args = parser.parse_args()

    ep_path = args.episode_json.resolve()
    ep_dir = ep_path.parent
    episode = json.loads(ep_path.read_text(encoding="utf-8"))

    raw_dir = ep_dir / "raw_panels"
    out_dir = ep_dir / "comic_out"
    panels_out_dir = out_dir / "panels"
    panels_out_dir.mkdir(parents=True, exist_ok=True)

    rendered_imgs: list[Image.Image] = []
    panel_rel_paths: list[str] = []
    for panel in episode["panels"]:
        pno = int(panel["panel_no"])
        raw_file = raw_dir / f"panel_{pno:02d}.png"
        out_file = panels_out_dir / f"panel_{pno:02d}.png"
        img = render_single_panel(panel, raw_file, out_file)
        rendered_imgs.append(img)
        panel_rel_paths.append(f"panels/panel_{pno:02d}.png")

    slug = episode["slug"]
    webtoon_path = out_dir / f"{slug}_webtoon.png"
    print_html_path = out_dir / f"{slug}_print.html"

    build_webtoon_strip(episode, rendered_imgs, webtoon_path)
    build_print_html(episode, panel_rel_paths, print_html_path)

    print(f"Rendered {len(rendered_imgs)} panels -> {panels_out_dir}")
    print(f"Webtoon PNG -> {webtoon_path}")
    print(f"Print A4 HTML -> {print_html_path}")


if __name__ == "__main__":
    main()
