"""Build a luxury full-screen 3D Hardcover Page-Flipping E-Book for Textbook Comics.

Generates a 100% offline-capable interactive hardcover graphic novel at:
  episodes/<slug>/ebook/index.html

Upgraded Luxury Book Edition:
  - Full-viewport responsive hardcover sizing (~90% screen height, zero wasted margins)
  - Authentic Korean editorial typography (Gowun Batang + Jua + Noto Sans KR + local fallbacks)
  - Real-book tactile details: linen hardcover grain, gold foil corner ornaments,
    crimson silk bookmark ribbon, curved-page spine shading, paper stack edges, Web Audio flip sound
  - Page 2: Rich editorial inside cover + learning goals + 3-step visual story preview strip
  - Page 3: High-res auto-cropped character portraits (Haru, Seoyun, Komi) with tags & quotes
  - Pages 4-9: Full-bleed aspect-locked 4:3 panels (2 per page, zero awkward sidebars!)
  - Exact video-to-panel regex matching + Living Comic subtitle overlay during inline MP4 playback
  - Pages 10-11: Large classroom-readable summary + interactive clickable quiz with stamp
  - Page 12: Back cover with EP02 preview + 34-episode full series Bookshelf Drawer

Usage:
  python pipeline/build_ebook.py episodes/S1_U1_EP01_magnet/episode.json
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from pathlib import Path
from typing import Any

from PIL import Image


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def find_video_for_panel(video_dir: Path, panel_no: int) -> Path | None:
    """Strictly match panel video filenames (e.g., panel03 or panel_03) without false positives like ep01."""
    if not video_dir.exists():
        return None
    regex = re.compile(rf"(?:^|[_\-])panel_?0?{panel_no}(?:[_\-\.]|$)", re.IGNORECASE)
    for mp4 in sorted(video_dir.glob("*.mp4")):
        if regex.search(mp4.name):
            return mp4
    return None


def crop_character_portrait(src_path: Path, dst_path: Path) -> None:
    """Crop the crisp full-body character figure from the left half of a 16:9 turnaround sheet."""
    img = Image.open(src_path).convert("RGB")
    w, h = img.size
    # Left 46% holds the full-body hero pose with clean warm cream margins
    crop_box = (int(w * 0.05), int(h * 0.02), int(w * 0.45), int(h * 0.98))
    cropped = img.crop(crop_box)
    cropped.save(dst_path, quality=95)


def find_next_episode(curriculum: dict[str, Any], current_id: str) -> dict[str, Any] | None:
    flat: list[dict[str, Any]] = []
    for season in curriculum.get("seasons", []):
        for unit in season.get("units", []):
            for ep in unit.get("episodes", []):
                flat.append({**ep, "unit_title": unit["unit_title"], "semester": season["semester"]})
    for idx, ep in enumerate(flat):
        if ep["id"] == current_id and idx + 1 < len(flat):
            return flat[idx + 1]
    return None


CHAR_EXTRAS: dict[str, dict[str, Any]] = {
    "haru": {
        "tags": ["#호기심MAX", "#행동파", "#오개념담당"],
        "quote": "“일단 직접 해보면 알지! 어, 왜 안 붙어?!”",
        "accent": "#e09f24",
        "bg": "#fff9eb",
    },
    "seoyun": {
        "tags": ["#관찰천재", "#실험노트", "#논리왕"],
        "quote": "“잠깐! 반짝인다고 다 철은 아니야, 비교해 보자!”",
        "accent": "#289270",
        "bg": "#eefbf5",
    },
    "komi": {
        "tags": ["#교과서AI", "#홀로그램스캔", "#원리요정"],
        "quote": "“삐빅! 눈에 안 보이는 과학 원리, 바로 스캔해 줄게!”",
        "accent": "#1387b8",
        "bg": "#edf9ff",
    },
}


def render_panel_slot(
    panel: dict[str, Any],
    img_rel: str,
    video_rel: str | None,
) -> str:
    pno = int(panel["panel_no"])
    summary = esc(panel.get("scene_summary_ko", ""))
    first_bubble = panel.get("bubbles", [{}])[0] if panel.get("bubbles") else {}
    live_line = esc(first_bubble.get("text", ""))
    live_speaker = esc(first_bubble.get("speaker", ""))

    video_html = ""
    live_badge = ""
    live_caption = ""
    if video_rel:
        live_badge = f"""
        <button class="live-toggle-btn" data-panel="{pno}" onclick="toggleLiveVideo(event, {pno})" title="살아 움직이는 애니메이션 컷 재생">
          <span class="live-dot"></span>
          <span class="live-label">🎬 움직여 보기</span>
        </button>
        """
        video_html = f"""
        <video class="panel-video" id="panel-video-{pno}" src="{esc(video_rel)}" loop muted playsinline preload="metadata"></video>
        """
        if live_line:
            live_caption = f"""
            <div class="live-caption-bar">
              <span class="live-speaker">{live_speaker}</span>
              <span>{live_line}</span>
            </div>
            """

    return f"""
    <div class="comic-slot" id="comic-slot-{pno}">
      <div class="panel-frame">
        <img class="panel-img" src="{esc(img_rel)}" alt="컷 {pno:02d}" loading="eager" />
        {video_html}
        {live_caption}
        <span class="panel-num-chip">#{pno:02d}</span>
        {live_badge}
        <button class="zoom-btn" onclick="openLightbox(event, '{esc(img_rel)}', '컷 {pno:02d}', '{summary}', '{esc(video_rel or '')}')" title="크게 보기">🔍</button>
      </div>
    </div>
    """


def render_mobile_panel_card(panel: dict[str, Any], img_rel: str, video_rel: str | None) -> str:
    pno = panel["panel_no"]
    summary = esc(panel.get("scene_summary_ko", ""))
    live_btn = ""
    video_html = ""
    if video_rel:
        live_btn = (
            f'<button type="button" class="m-live-btn" onclick="toggleMobileVideo(event, {pno})">'
            f'<span class="live-dot"></span>'
            f'<span class="m-live-label" id="m-live-label-{pno}">🎬 움직여 보기</span>'
            f'</button>'
        )
        video_html = (
            f'<video class="m-panel-video" id="m-panel-video-{pno}" src="{esc(video_rel)}" '
            f'loop muted playsinline preload="metadata"></video>'
        )
    return f"""
    <article class="m-panel-card" id="m-panel-card-{pno}">
      <div class="m-panel-media" id="m-panel-media-{pno}">
        <img src="{esc(img_rel)}" alt="컷 {pno:02d}" loading="lazy" onclick="openLightbox(event, '{esc(img_rel)}', '컷 {pno:02d}', '{summary}', '{esc(video_rel or '')}')" />
        {video_html}
      </div>
      <div class="m-panel-bar">
        <span class="m-panel-num">#{pno:02d}</span>
        <div class="m-panel-actions">
          {live_btn}
          <button type="button" class="m-zoom-btn" onclick="openLightbox(event, '{esc(img_rel)}', '컷 {pno:02d}', '{summary}', '{esc(video_rel or '')}')">🔍 확대</button>
        </div>
      </div>
    </article>
    """


def build_html(
    episode: dict[str, Any],
    curriculum: dict[str, Any],
    panel_assets: list[dict[str, Any]],
    char_assets: list[dict[str, str]],
    cover_img_rel: str,
    teaser_imgs: list[tuple[str, str]],
    summary_panel_img_rel: str,
    print_html_rel: str,
) -> str:
    ep_id = episode["episode_id"]
    ep_num_label = ep_id.split("_")[-1]
    live_count = sum(1 for item in panel_assets if item.get("video_rel"))
    live_panel_nums = ", ".join(f"{item['panel']['panel_no']}컷" for item in panel_assets if item.get("video_rel"))
    stamp_text = episode.get("stamp_text") or f"🏆 3문항 모두 정답! {episode['unit_title']} ({ep_num_label}) 박사 인증 완료!"
    next_ep = find_next_episode(curriculum, ep_id)
    next_title = next_ep["title"] if next_ep else "다음 탐험을 준비 중입니다"
    next_unit = next_ep["unit_title"] if next_ep else episode["unit_title"]
    next_id = next_ep["id"].split("_")[-1] if next_ep else "NEXT"

    # Page 2: Learning Goals
    goals_html = "".join(
        f"""
        <li>
          <span class="goal-num">{idx}</span>
          <span>{esc(c)}</span>
        </li>
        """
        for idx, c in enumerate(episode.get("key_concepts", []), start=1)
    )

    # Page 2: 3-step visual story preview strip
    teaser_html = "".join(
        f"""
        <div class="teaser-tile">
          <img src="{esc(src)}" alt="{esc(lbl)}" />
          <span>{esc(lbl)}</span>
        </div>
        """
        for lbl, src in teaser_imgs
    )

    # Page 3: Upgraded Character Cards with cropped portraits, tags, quotes
    char_cards_html = ""
    for ch in char_assets:
        extra = CHAR_EXTRAS.get(ch["id"], {"tags": [], "quote": "", "accent": "#1d2b49", "bg": "#fffdf8"})
        tags_html = "".join(f'<span class="char-tag">{esc(t)}</span>' for t in extra["tags"])
        char_cards_html += f"""
        <div class="char-card" style="--char-accent:{extra['accent']}; --char-bg:{extra['bg']};">
          <div class="char-portrait"><img src="{esc(ch['img_rel'])}" alt="{esc(ch['korean_name'])}" /></div>
          <div class="char-info">
            <div class="char-name-row">
              <strong>{esc(ch['korean_name'])}</strong>
              <span class="char-role-pill">{esc(ch['role'])}</span>
            </div>
            <div class="char-tags">{tags_html}</div>
            <p class="char-desc">{esc(ch['personality'])}</p>
            <div class="char-quote">{esc(extra['quote'])}</div>
          </div>
        </div>
        """

    # Comic pages: 6 pages x 2 panels = 12 panels
    comic_pages: list[str] = []
    for p_idx in range(0, len(panel_assets), 2):
        pair = panel_assets[p_idx : p_idx + 2]
        slots = "".join(render_panel_slot(item["panel"], item["img_rel"], item["video_rel"]) for item in pair)
        page_num = 4 + (p_idx // 2)
        comic_pages.append(
            f"""
            <div class="page-inner comic-page">
              <div class="running-header">
                <span class="rh-unit">{esc(episode['unit_title'])}</span>
                <span class="rh-title">{esc(episode['title'])}</span>
              </div>
              <div class="two-panel-stack">{slots}</div>
              <div class="page-folio">— {page_num} —</div>
            </div>
            """
        )

    # Page 10: Summary cards
    summary_cards_html = "".join(
        f"""
        <div class="summary-card">
          <div class="summary-idx">0{idx}</div>
          <p>{esc(pt)}</p>
        </div>
        """
        for idx, pt in enumerate(episode.get("summary_points", []), start=1)
    )

    # Page 11: Rich Literacy Stepper Quiz (Big Font, Context Snippet, Detailed Explanation, Zero Void)
    quiz_data_js = json.dumps(episode.get("quiz", []), ensure_ascii=False)
    quiz_tabs_html = "".join(
        f'<button class="q-tab{" active" if q_idx == 0 else ""}" id="qtab-{q_idx}" onclick="selectQuiz({q_idx}, event)">Q{q_idx + 1} <span class="qtab-mark" id="qmark-{q_idx}">·</span></button>'
        for q_idx in range(len(episode.get("quiz", [])))
    )
    quiz_items_html = []
    for q_idx, q in enumerate(episode.get("quiz", [])):
        opts_html = "".join(
            f'<button class="quiz-opt" data-q="{q_idx}" data-opt="{o_idx}" onclick="answerQuiz(event, {q_idx}, {o_idx})"><span class="opt-num">{o_idx + 1}</span><span>{esc(opt)}</span></button>'
            for o_idx, opt in enumerate(q.get("options", []))
        )
        ctx_text = q.get("context") or f"만화에서 하루·서윤·코미가 직접 실험한 '{episode['title']}' 장면을 떠올리며 가장 알맞은 답을 골라 보세요."
        next_q_btn = (
            f'<button class="next-q-btn" id="next-q-{q_idx}" onclick="selectQuiz({q_idx + 1}, event)">다음 문제 (Q{q_idx + 2}) →</button>'
            if q_idx + 1 < len(episode.get("quiz", []))
            else ""
        )
        quiz_items_html.append(
            f"""
            <div class="quiz-card{" active" if q_idx == 0 else ""}" id="quiz-card-{q_idx}">
              <div class="quiz-top-group">
                <div class="quiz-q"><span class="q-badge">Q{q_idx + 1} / {len(episode.get("quiz", []))}</span> {esc(q['question'])}</div>
                <div class="quiz-context"><strong>📖 만화 속 상황 떠올리기</strong><br/>{esc(ctx_text)}</div>
              </div>
              <div class="quiz-opts">{opts_html}</div>
              <div class="quiz-feedback-wrap">
                <div class="quiz-feedback idle" id="quiz-fb-{q_idx}">
                  <strong>🤖 코미의 상세 과학 해설</strong><br/>
                  위 4개 보기 중 정답을 콕 눌러 보세요! 선택하면 왜 정답인지 자세한 과학 원리 해설이 바로 열립니다.
                </div>
                {next_q_btn}
              </div>
            </div>
            """
        )
    quiz_html = "".join(quiz_items_html)

    # Bookshelf drawer items
    shelf_sections_html = []
    for season in curriculum.get("seasons", []):
        units_html = []
        for unit in season.get("units", []):
            eps_html = []
            for ep in unit.get("episodes", []):
                is_current = ep["id"] == ep_id
                status = ep.get("status", "planned")
                badge = "읽는 중" if is_current else ("완성" if status == "completed" else "예정")
                cls = "shelf-ep current" if is_current else ("shelf-ep ready" if status == "completed" else "shelf-ep planned")
                if status == "completed" and not is_current:
                    eps_html.append(
                        f"""
                        <a class="{cls}" href="../../{esc(ep['slug'])}/ebook/index.html" style="text-decoration:none;">
                          <span class="shelf-ep-id">{esc(ep['id'].split('_')[-1])}</span>
                          <span class="shelf-ep-title">{esc(ep['title'])}</span>
                          <span class="shelf-ep-badge">{badge} →</span>
                        </a>
                        """
                    )
                else:
                    eps_html.append(
                        f"""
                        <div class="{cls}">
                          <span class="shelf-ep-id">{esc(ep['id'].split('_')[-1])}</span>
                          <span class="shelf-ep-title">{esc(ep['title'])}</span>
                          <span class="shelf-ep-badge">{badge}</span>
                        </div>
                        """
                    )
            units_html.append(
                f"""
                <div class="shelf-unit">
                  <div class="shelf-unit-title">{esc(unit['unit_no'])}. {esc(unit['unit_title'])} <em>({esc(unit['domain'])})</em></div>
                  <div class="shelf-ep-list">{"".join(eps_html)}</div>
                </div>
                """
            )
        shelf_sections_html.append(
            f"""
            <div class="shelf-season">
              <h4>시즌 {season['season']} · {esc(season['semester'])}</h4>
              {"".join(units_html)}
            </div>
            """
        )

    komi_thumb = next((c["img_rel"] for c in char_assets if c["id"] == "komi"), "")

    # Dedicated portrait-mobile single-column reader cards (zero cropped speech bubbles!)
    mobile_panels_html = "".join(
        render_mobile_panel_card(item["panel"], item["img_rel"], item["video_rel"])
        for item in panel_assets
    )
    mobile_summary_html = "".join(
        f'<div class="m-summary-item"><span class="summary-idx">0{idx}</span><p>{esc(pt)}</p></div>'
        for idx, pt in enumerate(episode.get("summary_points", []), start=1)
    )
    mobile_quiz_html = "".join(
        f"""
        <div class="m-quiz-card" id="m-quiz-card-{q_idx}">
          <div class="m-quiz-q"><span class="q-badge">Q{q_idx + 1}</span> {esc(q['question'])}</div>
          <div class="m-quiz-opts">
            {''.join(f'<button type="button" class="quiz-opt m-quiz-opt" data-q="{q_idx}" data-opt="{o_idx}" onclick="answerMobileQuiz(event, {q_idx}, {o_idx})"><span class="opt-num">{o_idx + 1}</span><span>{esc(opt)}</span></button>' for o_idx, opt in enumerate(q.get('options', [])))}
          </div>
          <div class="quiz-feedback idle" id="m-quiz-fb-{q_idx}">위 보기 중 정답을 눌러 보세요!</div>
        </div>
        """
        for q_idx, q in enumerate(episode.get("quiz", []))
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(ep_num_label)} {esc(episode['title'])} | 무무 학습만화 서재</title>
<meta name="description" content="{esc(episode.get('unit_title', ''))} · {esc(episode.get('subtitle', episode['title']))}" />
<meta name="theme-color" content="#2b1e15" />
<link rel="canonical" href="https://comics.mumuworld.com/episodes/{esc(episode['slug'])}/ebook/" />
<meta property="og:type" content="book" />
<meta property="og:site_name" content="무무 학습만화 서재" />
<meta property="og:locale" content="ko_KR" />
<meta property="og:url" content="https://comics.mumuworld.com/episodes/{esc(episode['slug'])}/ebook/" />
<meta property="og:title" content="{esc(ep_num_label)} {esc(episode['title'])}" />
<meta property="og:description" content="{esc(episode.get('unit_title', ''))} · {esc(episode.get('subtitle', '3D 넘기는 전자책과 문해력 퀴즈로 재미있게 배우는 과학!'))}" />
<meta property="og:image" content="https://comics.mumuworld.com/episodes/{esc(episode['slug'])}/ebook/assets/cover_art.png" />
<meta property="og:image:alt" content="{esc(ep_num_label)} {esc(episode['title'])} 표지" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(ep_num_label)} {esc(episode['title'])}" />
<meta name="twitter:description" content="{esc(episode.get('unit_title', ''))} · {esc(episode.get('subtitle', ''))}" />
<meta name="twitter:image" content="https://comics.mumuworld.com/episodes/{esc(episode['slug'])}/ebook/assets/cover_art.png" />
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@700&family=Jua&family=Noto+Sans+KR:wght@400;600;700;900&display=swap" rel="stylesheet">
<style>
  :root {{
    --desk-bg-1: #e4ecf8;
    --desk-bg-2: #eef3fb;
    --cover-navy-1: #1e3a6d;
    --cover-navy-2: #122449;
    --gold: #eab95c;
    --gold-bright: #ffe08a;
    --paper: #fffdf8;
    --ink: #1e293b;
    --ink-soft: #475569;
    --accent-cyan: #0284c7;
    --accent-indigo: #5b5bd6;
    --ribbon: #e11d48;
    /* Full-screen grand digital textbook sizing */
    --page-h: calc(100vh - 108px);
    --page-h: calc(100dvh - 108px);
    --page-w: min(calc((100vw - 140px) / 2), calc(var(--page-h) * 0.84));
  }}

  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden;
    font-family: "Noto Sans KR", "Pretendard", "Malgun Gothic", "Apple SD Gothic Neo", sans-serif;
    color: var(--ink);
    word-break: keep-all;
    overflow-wrap: break-word;
    background:
      radial-gradient(ellipse at 50% 18%, rgba(255, 255, 255, 0.94) 0%, transparent 58%),
      radial-gradient(ellipse at 15% 85%, rgba(191, 219, 254, 0.35) 0%, transparent 48%),
      radial-gradient(ellipse at 85% 80%, rgba(221, 214, 254, 0.32) 0%, transparent 48%),
      linear-gradient(180deg, #dde6f5 0%, #eff4fc 52%, #e2ebf7 100%);
    user-select: none;
  }}

  /* Slim frosted-white textbook topbar (matching AI Interactive Digital Textbook reference) */
  .topbar {{
    position: fixed; top: 0; left: 0; right: 0; height: 50px; z-index: 200;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 20px;
    background: rgba(255, 255, 255, 0.78);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid rgba(30, 58, 138, 0.08);
    color: #1e293b;
    box-shadow: 0 2px 14px rgba(30, 58, 108, 0.06);
  }}
  .brand-pill {{
    display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 13.5px;
    min-width: 0; overflow: hidden; color: #1e293b;
  }}
  .brand-title-text {{
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }}
  .brand-emblem {{
    font-family: "Jua", "Noto Sans KR", sans-serif;
    background: linear-gradient(135deg, #6366f1, #4f46e5);
    color: #ffffff; padding: 3px 11px; border-radius: 8px; font-size: 12.5px; letter-spacing: 0.03em;
    box-shadow: 0 2px 8px rgba(79, 70, 229, 0.28);
    white-space: nowrap; flex-shrink: 0;
  }}
  .top-actions {{ display: flex; align-items: center; gap: 7px; flex-shrink: 0; }}
  .tool-btn {{
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(30, 58, 138, 0.14);
    color: #334155; padding: 6px 12px; border-radius: 999px;
    font-size: 12px; font-weight: 700; cursor: pointer;
    box-shadow: 0 1px 4px rgba(30, 41, 59, 0.06);
    transition: all 0.16s ease;
    text-decoration: none; display: inline-flex; align-items: center; gap: 5px;
    white-space: nowrap; flex-shrink: 0;
  }}
  .tool-btn:hover {{
    background: #eef2ff; border-color: rgba(79, 70, 229, 0.42); color: #3730a3; transform: translateY(-1px);
  }}
  .tool-btn.active {{
    background: linear-gradient(135deg, #fde68a, #fbbf24); color: #451a03; border-color: #f59e0b;
  }}
  .topbar-hint {{
    font-size: 11.5px; font-weight: 700; color: #64748b; margin-left: 6px; white-space: nowrap;
  }}

  /* Full-Screen Book Stage */
  .stage {{
    position: relative; width: 100%; height: 100%;
    display: flex; align-items: center; justify-content: center;
    padding: 56px 76px 58px;
    perspective: 2800px;
  }}

  /* Graceful floating side arrows (matching reference) */
  .side-nav-btn {{
    position: fixed; top: 50%; transform: translateY(-50%); z-index: 190;
    width: 46px; height: 46px; border-radius: 14px;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(30, 58, 138, 0.12);
    color: #4f46e5; font-size: 22px; font-weight: 900; line-height: 1;
    display: flex; align-items: center; justify-content: center;
    cursor: pointer; backdrop-filter: blur(10px);
    box-shadow: 0 8px 24px rgba(30, 58, 108, 0.12);
    transition: all 0.18s ease;
  }}
  .side-nav-btn.prev {{ left: 20px; }}
  .side-nav-btn.next {{ right: 20px; }}
  .side-nav-btn:hover:not(:disabled) {{
    background: #eef2ff; border-color: rgba(79, 70, 229, 0.45); transform: translateY(-50%) scale(1.06);
  }}
  .side-nav-btn:disabled {{ opacity: 0.35; cursor: not-allowed; color: #94a3b8; }}

  .book-wrapper {{
    position: relative;
    width: calc(var(--page-w) * 2);
    height: var(--page-h);
    transition: transform 0.72s cubic-bezier(0.22, 1, 0.36, 1);
    transform-style: preserve-3d;
  }}
  .book-wrapper.closed-front {{ transform: translateX(calc(var(--page-w) * -0.5)); }}
  .book-wrapper.closed-back {{ transform: translateX(calc(var(--page-w) * 0.5)); }}

  /* Soft daylight grounded textbook shadow */
  .book-shadow {{
    position: absolute; inset: 14px 4px -20px 4px;
    background: radial-gradient(ellipse at center, rgba(30, 58, 108, 0.24) 0%, rgba(30, 58, 108, 0.10) 60%, transparent 82%);
    filter: blur(20px); pointer-events: none; z-index: 0;
    transition: all 0.65s ease;
  }}
  .book-wrapper.closed-front .book-shadow {{ left: 50%; right: 0; }}
  .book-wrapper.closed-back .book-shadow {{ left: 0; right: 50%; }}

  /* Crisp modern hardcover boards & stacked paper edges */
  .hardcover-board {{
    position: absolute; top: -6px; bottom: -6px; width: calc(var(--page-w) + 8px);
    background:
      linear-gradient(145deg, #274880, #162a52);
    border: 1.5px solid rgba(255, 255, 255, 0.35);
    box-shadow: 0 22px 48px rgba(30, 58, 108, 0.22);
    pointer-events: none; transition: opacity 0.45s ease;
  }}
  .hardcover-board.left {{ left: -8px; border-radius: 14px 2px 2px 14px; }}
  .hardcover-board.right {{ right: -8px; border-radius: 2px 14px 14px 2px; }}
  .book-wrapper.closed-front .hardcover-board.left {{ opacity: 0; }}
  .book-wrapper.closed-back .hardcover-board.right {{ opacity: 0; }}

  .paper-stack {{
    position: absolute; top: 3px; bottom: 3px; width: 10px; pointer-events: none; z-index: 1;
    background: repeating-linear-gradient(90deg, #e2e8f0 0px, #cbd5e1 1.5px, #f8fafc 3px);
    transition: opacity 0.4s ease;
  }}
  .paper-stack.left {{ left: -3px; border-radius: 4px 0 0 4px; }}
  .paper-stack.right {{ right: -3px; border-radius: 0 4px 4px 0; }}
  .book-wrapper.closed-front .paper-stack.left {{ opacity: 0; }}
  .book-wrapper.closed-back .paper-stack.right {{ opacity: 0; }}

  /* Crimson Silk Bookmark Ribbon peeking at the spine */
  .bookmark-ribbon {{
    position: absolute; top: -6px; left: calc(50% - 10px); width: 20px; height: 56px;
    z-index: 95; pointer-events: none;
    background: linear-gradient(90deg, #8e1925 0%, #cf3241 48%, #8f1a26 100%);
    clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 78%, 0 100%);
    filter: drop-shadow(0 4px 6px rgba(0,0,0,0.42));
    transition: opacity 0.4s ease;
  }}
  .book-wrapper.closed-front .bookmark-ribbon,
  .book-wrapper.closed-back .bookmark-ribbon {{ opacity: 0; }}

  /* 3D Flipping Sheets */
  .sheet {{
    position: absolute; top: 0; left: 50%;
    width: 50%; height: 100%;
    transform-origin: left center;
    transform-style: preserve-3d;
    transition: transform 0.84s cubic-bezier(0.32, 0.08, 0.18, 1);
    cursor: pointer;
  }}
  .sheet.flipped {{ transform: rotateY(-180deg); }}

  /* Realistic curved-page illumination */
  .face {{
    position: absolute; inset: 0;
    backface-visibility: hidden;
    -webkit-backface-visibility: hidden;
    overflow: hidden;
    background-color: var(--paper);
    background-image:
      radial-gradient(rgba(110, 82, 48, 0.032) 1px, transparent 0);
    background-size: 18px 18px;
  }}
  .face.front {{
    border-radius: 2px 10px 10px 2px;
    box-shadow:
      inset 26px 0 34px -20px rgba(38, 24, 12, 0.36),
      inset 4px 0 6px -2px rgba(20, 12, 6, 0.2),
      2px 0 6px rgba(0,0,0,0.12);
  }}
  .face.back {{
    transform: rotateY(180deg);
    border-radius: 10px 2px 2px 10px;
    box-shadow:
      inset -26px 0 34px -20px rgba(38, 24, 12, 0.36),
      inset -4px 0 6px -2px rgba(20, 12, 6, 0.2),
      -2px 0 6px rgba(0,0,0,0.12);
  }}

  /* Tactile page corner curl hint */
  .face.front::after {{
    content: ""; position: absolute; right: 0; bottom: 0; width: 32px; height: 32px;
    background: linear-gradient(135deg, transparent 50%, rgba(120, 92, 54, 0.15) 55%, rgba(255,255,255,0.48) 100%);
    pointer-events: none; transition: width 0.2s, height 0.2s;
  }}
  .sheet:not(.flipped):hover .face.front::after {{ width: 46px; height: 46px; }}

  /* Luxury Hardcover Front & Back */
  .cover-face {{
    background:
      repeating-linear-gradient(45deg, rgba(255,255,255,0.025) 0px, rgba(255,255,255,0.025) 1px, transparent 1px, transparent 4px),
      linear-gradient(155deg, #243860 0%, #15213c 55%, #0e1629 100%) !important;
    color: #fff;
    border: 2px solid rgba(230, 190, 106, 0.62);
    box-shadow: inset 18px 0 28px rgba(0,0,0,0.48), inset -2px 0 0 rgba(255,224,138,0.4) !important;
  }}
  .cover-face.front::after {{ display: none; }}
  .cover-inner {{
    position: relative; height: 100%; padding: 26px 28px 22px 36px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .cover-spine-ridge {{
    position: absolute; top: 0; bottom: 0; left: 16px; width: 5px;
    background: linear-gradient(90deg, rgba(0,0,0,0.5), rgba(255,255,255,0.16), rgba(0,0,0,0.34));
  }}
  .cover-border-frame {{
    position: absolute; inset: 13px 13px 13px 27px;
    border: 1.5px solid rgba(230, 190, 106, 0.48); border-radius: 6px; pointer-events: none;
  }}
  .gold-corner {{
    position: absolute; width: 22px; height: 22px; pointer-events: none;
    border: 3px solid var(--gold);
  }}
  .gold-corner.tr {{ top: 10px; right: 10px; border-left: none; border-bottom: none; border-radius: 0 5px 0 0; }}
  .gold-corner.br {{ bottom: 10px; right: 10px; border-left: none; border-top: none; border-radius: 0 0 5px 0; }}

  .cover-top-row {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
  .cover-series-tag {{
    font-family: "Jua", "Noto Sans KR", sans-serif;
    background: linear-gradient(135deg, var(--gold-bright), var(--gold));
    color: #1b130c; font-size: 13.5px; padding: 5px 14px; border-radius: 999px;
    box-shadow: 0 3px 10px rgba(0,0,0,0.3);
  }}
  .cover-vol-tag {{
    color: var(--gold-bright); font-weight: 900; font-size: 13px; letter-spacing: 0.1em;
    border: 1.5px solid rgba(255, 224, 138, 0.55); padding: 4px 12px; border-radius: 999px;
  }}
  .cover-title-block {{ margin-top: 8px; }}
  .cover-kicker {{ font-size: 14px; color: #9ed9fa; font-weight: 700; margin-bottom: 5px; }}
  .cover-title {{
    font-family: "Jua", "Noto Sans KR", sans-serif;
    margin: 0; font-size: clamp(28px, 2.7vw, 38px); line-height: 1.18; font-weight: 400;
    color: #fffef9; text-shadow: 0 4px 14px rgba(0,0,0,0.48);
  }}
  .cover-sub {{
    margin: 8px 0 0; font-size: 14.5px; color: rgba(244, 236, 222, 0.88); line-height: 1.42; font-weight: 500;
  }}
  .cover-art-frame {{
    position: relative; margin: 14px 0; flex: 1; min-height: 0;
    border-radius: 12px; overflow: hidden;
    border: 2.5px solid var(--gold);
    box-shadow: 0 14px 30px rgba(0,0,0,0.48);
  }}
  .cover-art-frame img {{ width: 100%; height: 100%; object-fit: contain; background: #141926; display: block; }}
  .cover-live-ribbon {{
    position: absolute; left: 12px; bottom: 12px;
    background: rgba(14, 24, 44, 0.88); color: var(--gold-bright);
    border: 1px solid rgba(255, 224, 138, 0.6);
    padding: 6px 13px; border-radius: 999px; font-size: 12.5px; font-weight: 800;
    backdrop-filter: blur(6px);
  }}
  .cover-footer {{
    display: flex; justify-content: space-between; align-items: center;
    font-size: 12.5px; color: rgba(230, 190, 106, 0.92); font-weight: 700;
    border-top: 1px solid rgba(230, 190, 106, 0.3); padding-top: 10px;
  }}
  .open-cta {{
    background: rgba(255, 224, 138, 0.18); border: 1.5px solid var(--gold);
    color: var(--gold-bright); padding: 5px 12px; border-radius: 999px; font-size: 12.5px; font-weight: 800;
    animation: pulseSoft 2.2s infinite;
  }}
  @keyframes pulseSoft {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.04); }} }}

  /* Interior Page Common Layout */
  .page-inner {{
    height: 100%; padding: 16px 24px 12px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .running-header {{
    display: flex; justify-content: space-between; align-items: center;
    font-size: 12px; font-weight: 700; color: #7a6b5e;
    border-bottom: 1.5px solid rgba(38, 28, 24, 0.14);
    padding-bottom: 6px; margin-bottom: 10px; flex-shrink: 0;
  }}
  .rh-unit {{ color: #1d2b49; font-weight: 900; }}
  .page-folio {{
    text-align: center; font-size: 12px; font-weight: 700; color: #8c7b69;
    margin-top: 6px; font-family: "Gowun Batang", Georgia, serif; flex-shrink: 0;
  }}

  /* Page 2: Rich Editorial Inside Cover (ZERO wasted whitespace) */
  .inside-body {{
    flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; min-height: 0;
  }}
  .inside-title-box {{
    text-align: center; padding: 12px 14px 14px;
    background: linear-gradient(180deg, rgba(29,43,73,0.05), rgba(29,43,73,0.0));
    border-top: 2px solid #1d2b49; border-bottom: 2px double rgba(29, 43, 73, 0.28);
  }}
  .inside-badge {{
    display: inline-block; background: #1d2b49; color: var(--gold-bright);
    font-size: 12px; font-weight: 800; padding: 4px 13px; border-radius: 999px; margin-bottom: 8px;
  }}
  .inside-title-box h2 {{
    font-family: "Jua", "Noto Sans KR", sans-serif; font-weight: 400;
    margin: 4px 0; font-size: clamp(24px, 2.1vw, 31px); line-height: 1.24; color: #1a2744;
  }}
  .inside-title-box p {{
    font-family: "Gowun Batang", serif;
    margin: 6px 0 0; font-size: 14.5px; color: var(--ink-soft); font-weight: 700;
  }}

  .goals-card {{
    background: #fffefb; border: 1.5px solid rgba(29, 43, 73, 0.2);
    border-left: 5px solid #d99b26;
    border-radius: 12px; padding: 14px 16px;
    box-shadow: 0 5px 16px rgba(45, 30, 16, 0.06);
  }}
  .goals-card h3 {{
    font-family: "Jua", "Noto Sans KR", sans-serif; font-weight: 400;
    margin: 0 0 10px; font-size: 17px; color: #1d2b49;
  }}
  .goals-list {{
    list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 9px;
    font-size: 14.5px; line-height: 1.48; font-weight: 600;
  }}
  .goals-list li {{ display: flex; gap: 10px; align-items: flex-start; }}
  .goal-num {{
    width: 22px; height: 22px; border-radius: 7px; background: #1d2b49; color: var(--gold-bright);
    font-size: 12px; font-weight: 900; flex-shrink: 0;
    display: inline-flex; align-items: center; justify-content: center; margin-top: 1px;
  }}

  /* 3-Step Visual Story Teaser Strip */
  .teaser-block {{
    background: #f6efe0; border: 1.5px solid rgba(38, 28, 24, 0.12);
    border-radius: 12px; padding: 10px 12px;
  }}
  .teaser-head {{
    font-size: 12.5px; font-weight: 900; color: #6e5324; margin-bottom: 8px;
    display: flex; justify-content: space-between; align-items: center;
  }}
  .teaser-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
  .teaser-tile {{
    background: #fff; border-radius: 8px; overflow: hidden;
    border: 1.5px solid rgba(38, 28, 24, 0.16);
  }}
  .teaser-tile img {{ width: 100%; aspect-ratio: 16 / 9; object-fit: contain; background: #141926; display: block; }}
  .teaser-tile span {{
    display: block; text-align: center; font-size: 11.5px; font-weight: 800;
    padding: 4px 4px; color: #1d2b49; background: #fffdf7;
  }}

  .guide-tip-box {{
    background: linear-gradient(135deg, #e7f6fd, #f4fbff);
    border: 1.5px dashed rgba(16, 132, 181, 0.45);
    border-radius: 12px; padding: 11px 14px; font-size: 13px; line-height: 1.55; color: #164963;
  }}
  .guide-tip-box strong {{ color: #0c6a94; }}

  /* Page 3: Character Bible — Full Height & Big Cropped Portraits */
  .section-heading {{
    font-family: "Jua", "Noto Sans KR", sans-serif; font-weight: 400;
    margin: 0 0 10px; font-size: clamp(20px, 1.8vw, 25px); color: #1d2b49;
    display: flex; align-items: center; gap: 8px; flex-shrink: 0;
  }}
  .char-list {{
    flex: 1; min-height: 0;
    display: grid; grid-template-rows: repeat(3, 1fr); gap: 12px;
  }}
  .char-card {{
    display: flex; gap: 14px; align-items: stretch;
    background: var(--char-bg);
    border: 2px solid rgba(38, 28, 24, 0.14);
    border-left: 6px solid var(--char-accent);
    border-radius: 14px; padding: 10px 14px;
    box-shadow: 0 5px 14px rgba(45, 30, 16, 0.06);
    min-height: 0;
  }}
  .char-portrait {{
    width: 112px; border-radius: 10px; overflow: hidden; flex-shrink: 0;
    border: 2px solid rgba(38, 28, 24, 0.16); background: #fcf6e6;
    display: flex; align-items: center; justify-content: center;
  }}
  .char-portrait img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  .char-info {{
    flex: 1; min-width: 0;
    display: flex; flex-direction: column; justify-content: center; gap: 5px;
  }}
  .char-name-row {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .char-name-row strong {{
    font-family: "Jua", "Noto Sans KR", sans-serif; font-weight: 400;
    font-size: 21px; color: #1d2b49;
  }}
  .char-role-pill {{
    font-size: 11.5px; font-weight: 800; padding: 3px 9px; border-radius: 999px;
    background: var(--char-accent); color: #fff;
  }}
  .char-tags {{ display: flex; gap: 5px; flex-wrap: wrap; }}
  .char-tag {{
    font-size: 11px; font-weight: 800; color: var(--char-accent);
    background: #fff; border: 1px solid rgba(38, 28, 24, 0.12);
    padding: 2px 7px; border-radius: 6px;
  }}
  .char-desc {{ margin: 0; font-size: 13px; line-height: 1.44; color: var(--ink); font-weight: 500; }}
  .char-quote {{
    font-family: "Gowun Batang", serif;
    font-size: 12.5px; font-weight: 700; color: #4c3f34;
    background: rgba(255,255,255,0.75); padding: 4px 9px; border-radius: 8px;
  }}

  /* Comic Pages (Pages 4-9): Full-Width 16:9 Panels, ZERO Cropping! */
  .comic-page {{ padding: 12px 16px 10px; }}
  .two-panel-stack {{
    flex: 1; min-height: 0;
    display: flex; flex-direction: column; justify-content: center; align-items: center;
    gap: 10px;
  }}
  .comic-slot {{
    flex: 1; min-height: 0; width: 100%;
    display: flex; align-items: center; justify-content: center;
  }}
  .panel-frame {{
    position: relative;
    width: 100%; height: auto;
    max-width: 100%; max-height: 100%;
    aspect-ratio: 16 / 9;
    border-radius: 8px; overflow: hidden;
    background: #141926;
    box-shadow: 0 5px 14px rgba(38, 28, 24, 0.22);
  }}
  .panel-img {{
    width: 100%; height: 100%; object-fit: contain; display: block;
  }}
  .panel-video {{
    position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain;
    display: none; background: #000; z-index: 4;
  }}
  .panel-frame.playing .panel-video {{ display: block; }}

  /* Living Comic Speech Caption during video playback */
  .live-caption-bar {{
    position: absolute; top: 10px; left: 10px; right: 10px; z-index: 6;
    display: none; align-items: center; gap: 8px;
    background: rgba(255, 253, 246, 0.92); color: #241a15;
    border: 2px solid #241a15; border-radius: 14px;
    padding: 6px 12px; font-size: 13px; font-weight: 800;
    box-shadow: 0 4px 12px rgba(0,0,0,0.28);
  }}
  .panel-frame.playing .live-caption-bar {{ display: flex; }}
  .live-speaker {{
    background: #ffd64f; color: #241a15; padding: 2px 8px; border-radius: 999px;
    font-size: 11.5px; font-weight: 900; flex-shrink: 0; border: 1.5px solid #241a15;
  }}

  .panel-num-chip {{
    position: absolute; left: 10px; bottom: 10px; z-index: 7;
    background: rgba(24, 34, 58, 0.84); color: #fff; font-size: 11.5px; font-weight: 800;
    padding: 3px 8px; border-radius: 6px; pointer-events: none;
  }}
  .zoom-btn {{
    position: absolute; right: 10px; bottom: 10px; z-index: 7;
    background: rgba(255, 252, 245, 0.92); border: 1.5px solid rgba(38, 28, 24, 0.35);
    border-radius: 8px; width: 32px; height: 32px; cursor: pointer;
    display: flex; align-items: center; justify-content: center; font-size: 14px;
    transition: transform 0.15s ease, background 0.15s ease;
    box-shadow: 0 2px 8px rgba(0,0,0,0.2);
    flex-shrink: 0; white-space: nowrap;
  }}
  .zoom-btn:hover {{ transform: scale(1.1); background: #fff; }}

  .live-toggle-btn {{
    position: absolute; right: 48px; bottom: 10px; z-index: 8;
    background: linear-gradient(135deg, #0d89bd, #125891);
    color: #fff; border: 1.5px solid #a9ecff;
    border-radius: 999px; padding: 6px 13px; font-size: 12.5px; font-weight: 800;
    cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
    box-shadow: 0 4px 14px rgba(13, 137, 189, 0.5);
    transition: transform 0.16s ease, filter 0.16s ease;
    white-space: nowrap; flex-shrink: 0; line-height: 1.1;
  }}
  .live-toggle-btn:hover {{ transform: translateY(-1px) scale(1.04); filter: brightness(1.08); }}
  .live-dot {{
    width: 8px; height: 8px; border-radius: 50%; background: #ffef6b;
    box-shadow: 0 0 8px #ffef6b; animation: blinkDot 1.3s infinite;
  }}
  @keyframes blinkDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}

  /* Page 10: Visual Science Summary — Uncropped 4:3 Art + Right Side Card */
  .summary-body {{
    flex: 1; min-height: 0;
    display: flex; flex-direction: column; justify-content: space-between; gap: 12px;
  }}
  .summary-hero-row {{
    display: grid; grid-template-columns: auto 1fr; gap: 12px; align-items: stretch; flex-shrink: 0;
  }}
  .summary-art {{
    height: 205px; aspect-ratio: 16 / 9; border-radius: 12px; overflow: hidden;
    border: 2px solid rgba(29, 43, 73, 0.32); background: #141926;
    box-shadow: 0 6px 16px rgba(38, 28, 24, 0.14); position: relative;
  }}
  .summary-art img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
  .summary-side-card {{
    display: flex; flex-direction: column; justify-content: space-between; gap: 8px;
    background: linear-gradient(145deg, #e8f7ff, #f7fcff);
    border: 1.5px solid rgba(16, 132, 181, 0.38); border-radius: 12px;
    padding: 12px 13px; color: #12445d; min-width: 0;
  }}
  .summary-side-head {{
    display: flex; align-items: center; gap: 8px;
  }}
  .komi-mini {{
    width: 42px; height: 42px; border-radius: 10px; object-fit: contain;
    background: #fff; border: 1.5px solid rgba(16, 132, 181, 0.35); flex-shrink: 0;
  }}
  .summary-side-head strong {{ font-family: "Jua", sans-serif; font-weight: 400; font-size: 16px; color: #1d2b49; }}
  .summary-side-text {{ margin: 0; font-size: 12.6px; line-height: 1.52; font-weight: 600; color: #164963; }}
  .summary-unit-pill {{
    display: inline-block; align-self: flex-start;
    background: #1d2b49; color: var(--gold-bright);
    font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 999px;
  }}

  .summary-stack {{ display: flex; flex-direction: column; gap: 10px; flex: 1; justify-content: center; }}
  .summary-card {{
    display: flex; gap: 13px; align-items: center;
    background: #fffefb; border: 1.5px solid rgba(29, 43, 73, 0.18);
    border-left: 5px solid #1d2b49;
    border-radius: 13px; padding: 13px 15px;
    box-shadow: 0 4px 12px rgba(45, 30, 16, 0.05);
  }}
  .summary-idx {{
    font-family: "Jua", sans-serif;
    background: #1d2b49; color: var(--gold-bright); font-size: 17px;
    width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
  }}
  .summary-card p {{ margin: 0; font-size: 14.5px; line-height: 1.52; font-weight: 700; color: #241a15; }}

  /* Page 11: Unified Compact Bar + Big 2x2 Options + Full Unclipped Explanation */
  .quiz-header-bar {{
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    background: linear-gradient(135deg, #1d2b49, #293e6b); color: #fff;
    border-radius: 12px; padding: 7px 12px; margin-bottom: 10px; flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(29, 43, 73, 0.22);
  }}
  .quiz-tabs {{ display: flex; gap: 6px; }}
  .q-tab {{
    background: rgba(255, 255, 255, 0.14); border: 1.5px solid rgba(255, 255, 255, 0.22);
    border-radius: 8px; padding: 5px 12px; font-size: 13px; font-weight: 900; color: #e2e8f0;
    cursor: pointer; transition: all 0.16s ease;
    display: inline-flex; align-items: center; gap: 5px;
  }}
  .q-tab:hover {{ background: rgba(255, 224, 138, 0.28); color: #fff; }}
  .q-tab.active {{
    background: var(--gold-bright); color: #1b130b; border-color: var(--gold-bright);
  }}
  .q-tab.solved:not(.active) {{ border-color: #4ade80; color: #bbf7d0; }}
  .qtab-mark {{ font-size: 11.5px; }}
  .quiz-score-right {{ display: flex; align-items: center; gap: 8px; }}
  .quiz-score-label {{ font-size: 12.5px; font-weight: 800; color: #dbeafe; }}
  .quiz-stars {{ display: flex; gap: 4px; font-size: 17px; }}
  .quiz-star {{ opacity: 0.28; transition: all 0.25s ease; display: inline-block; }}
  .quiz-star.lit {{ opacity: 1; transform: scale(1.18); filter: drop-shadow(0 0 6px #ffd97d); }}

  .quiz-wrap {{
    display: flex; flex-direction: column;
    flex: 1; min-height: 0; overflow: hidden;
  }}
  .quiz-card {{
    display: none; flex-direction: column; justify-content: space-between; gap: 10px;
    background: #fffefb; border: 2px solid rgba(29, 43, 73, 0.2);
    border-radius: 15px; padding: 15px 16px; height: 100%;
    box-shadow: 0 6px 18px rgba(45, 30, 16, 0.06);
  }}
  .quiz-card.active {{ display: flex; }}
  .quiz-top-group {{ display: flex; flex-direction: column; gap: 8px; }}
  .quiz-q {{
    font-family: "Jua", "Noto Sans KR", sans-serif; font-weight: 400;
    font-size: clamp(18px, 1.45vw, 21px); line-height: 1.38; color: #182542;
  }}
  .q-badge {{
    display: inline-block; font-family: "Noto Sans KR", sans-serif; font-weight: 900;
    background: #1d2b49; color: var(--gold-bright);
    font-size: 11.5px; padding: 2px 8px; border-radius: 7px; margin-right: 6px; vertical-align: 2px;
  }}
  .quiz-context {{
    background: #f6f0e2; border-left: 4px solid #d99b26; border-radius: 9px;
    padding: 8px 12px; font-size: 13px; line-height: 1.48; color: #473b31; font-weight: 600;
  }}
  .quiz-context strong {{ color: #8c5c0c; font-size: 12px; }}
  .quiz-opts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
  .quiz-opt {{
    display: flex; align-items: center; gap: 9px; text-align: left;
    background: #f8f2e4; border: 1.5px solid rgba(38, 28, 24, 0.18);
    border-radius: 11px; padding: 10px 12px; font-size: 14px; font-weight: 700; line-height: 1.38;
    color: var(--ink); cursor: pointer; transition: all 0.15s ease;
  }}
  .quiz-opt:hover {{ background: #fff0b8; border-color: #d69d2c; transform: translateY(-1px); }}
  .quiz-opt .opt-num {{
    width: 24px; height: 24px; border-radius: 50%; background: #1d2b49; color: #fff;
    font-size: 12px; font-weight: 900; flex-shrink: 0;
    display: inline-flex; align-items: center; justify-content: center;
  }}
  .quiz-opt.correct {{ background: #dcfce7; border-color: #16a34a; color: #14532d; }}
  .quiz-opt.wrong {{ background: #fee2e2; border-color: #dc2626; color: #7f1d1d; }}
  .quiz-feedback-wrap {{ display: flex; flex-direction: column; gap: 7px; }}
  .quiz-feedback {{
    font-size: 13.4px; line-height: 1.52; display: block;
    padding: 10px 12px; border-radius: 11px; font-weight: 600;
  }}
  .quiz-feedback.idle {{ background: #f2f8fc; color: #2b546c; border: 1.5px dashed rgba(16, 132, 181, 0.4); }}
  .quiz-feedback.ok {{ background: #ecfdf5; color: #065f46; border: 1.5px solid #4ade80; }}
  .quiz-feedback.no {{ background: #fef2f2; color: #991b1b; border: 1.5px solid #f87171; }}
  .next-q-btn {{
    display: none; align-self: flex-end;
    background: #1d2b49; color: var(--gold-bright); border: none; border-radius: 999px;
    padding: 7px 16px; font-size: 13px; font-weight: 800; cursor: pointer;
    box-shadow: 0 3px 10px rgba(29, 43, 73, 0.25);
  }}
  .next-q-btn.show {{ display: inline-flex; }}
  .stamp-banner {{
    text-align: center; padding: 10px 14px; border-radius: 13px; margin-top: 10px; flex-shrink: 0;
    background: #f5efe1; border: 2px dashed rgba(140, 114, 72, 0.45);
    color: #7c6950; font-size: 13px; font-weight: 800; transition: all 0.28s ease;
  }}
  .stamp-banner.show {{
    background: linear-gradient(135deg, #fff3b0, #ffd97d);
    border: 2px solid #b45309; color: #78350f; font-family: "Jua", sans-serif; font-size: 17px;
    box-shadow: 0 5px 16px rgba(180, 83, 9, 0.22); transform: scale(1.02);
  }}

  /* Back Cover (Page 12) */
  .back-cover-inner {{
    position: relative; height: 100%; padding: 30px 32px 24px 26px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .next-ep-card {{
    background: rgba(255, 248, 234, 0.08);
    border: 1.5px solid rgba(230, 190, 106, 0.55);
    border-radius: 16px; padding: 22px;
  }}
  .next-ep-card .next-label {{
    display: inline-block; background: var(--gold); color: #1b140d;
    font-size: 12px; font-weight: 900; padding: 4px 12px; border-radius: 999px; margin-bottom: 12px;
  }}
  .next-ep-card h3 {{
    font-family: "Jua", "Noto Sans KR", sans-serif; font-weight: 400;
    margin: 0 0 8px; font-size: 25px; color: #fff; line-height: 1.3;
  }}
  .next-ep-card p {{ margin: 0; font-size: 14px; color: rgba(244, 236, 222, 0.85); line-height: 1.5; }}
  .back-actions {{ display: flex; gap: 10px; flex-wrap: wrap; margin-top: 18px; }}
  .back-btn {{
    background: linear-gradient(135deg, var(--gold-bright), var(--gold));
    color: #1c140d; border: none; border-radius: 10px; padding: 10px 16px;
    font-size: 13.5px; font-weight: 900; cursor: pointer; text-decoration: none;
  }}
  .back-btn.secondary {{
    background: rgba(255, 255, 255, 0.12); color: #fff;
    border: 1px solid rgba(230, 190, 106, 0.45);
  }}
  .colophon {{
    font-size: 12.5px; color: rgba(230, 190, 106, 0.82); line-height: 1.7;
    border-top: 1px solid rgba(230, 190, 106, 0.3); padding-top: 14px;
  }}

  /* Slim Frosted-White Bottom Navigation Pill Dock (matching reference) */
  .bottombar {{
    position: fixed; bottom: 10px; left: 50%; transform: translateX(-50%); z-index: 200;
    display: flex; align-items: center; gap: 10px;
    background: rgba(255, 255, 255, 0.90);
    border: 1px solid rgba(30, 58, 138, 0.12);
    padding: 6px 14px; border-radius: 999px;
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    color: #334155;
    box-shadow: 0 10px 30px rgba(30, 58, 108, 0.14), 0 2px 6px rgba(30, 41, 59, 0.06);
  }}
  .nav-btn {{
    background: #f1f5f9; color: #334155;
    border: 1px solid rgba(30, 58, 138, 0.12);
    padding: 5px 12px; border-radius: 999px; font-size: 12px; font-weight: 800;
    cursor: pointer; transition: all 0.15s ease;
    white-space: nowrap; flex-shrink: 0;
  }}
  .nav-btn:hover:not(:disabled) {{ background: #eef2ff; color: #3730a3; border-color: rgba(79, 70, 229, 0.35); }}
  .nav-btn:disabled {{ opacity: 0.38; cursor: not-allowed; color: #94a3b8; }}
  .spread-dots {{ display: flex; gap: 4px; align-items: center; }}
  .dot {{
    height: 28px; padding: 0 10px; border-radius: 999px; border: none;
    background: transparent; color: #475569; font-size: 12px; font-weight: 800;
    cursor: pointer; transition: all 0.18s ease; white-space: nowrap;
  }}
  .dot:hover {{ background: #f1f5f9; color: #1e293b; }}
  .dot.active {{
    background: linear-gradient(135deg, #6366f1, #4f46e5);
    color: #ffffff;
    box-shadow: 0 2px 8px rgba(79, 70, 229, 0.32);
  }}
  .page-indicator {{ font-size: 12px; font-weight: 800; color: #4f46e5; min-width: 96px; text-align: center; }}
  @media (max-width: 900px) {{
    .side-nav-btn, .topbar-hint {{ display: none !important; }}
    .stage {{ padding: 54px 12px 58px; }}
  }}

  /* Lightbox Zoom Modal */
  .modal-backdrop {{
    position: fixed; inset: 0; z-index: 500; display: none;
    background: rgba(10, 7, 5, 0.9); backdrop-filter: blur(8px);
    align-items: center; justify-content: center; padding: 20px;
  }}
  .modal-backdrop.open {{ display: flex; }}
  .lightbox-box {{
    position: relative; max-width: 94vw; max-height: 92vh;
    background: #1c1612; border: 2px solid var(--gold); border-radius: 16px;
    padding: 14px; display: flex; flex-direction: column; gap: 10px; color: #f6ede0;
    box-shadow: 0 24px 60px rgba(0,0,0,0.68);
  }}
  .lightbox-media {{ max-width: 88vw; max-height: 76vh; border-radius: 10px; display: block; object-fit: contain; }}
  .lightbox-bar {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; font-size: 13.5px; }}
  .close-x {{
    background: rgba(255,255,255,0.14); color: #fff; border: 1px solid rgba(255,255,255,0.3);
    border-radius: 8px; padding: 5px 12px; font-weight: 800; cursor: pointer;
  }}

  /* 34-Episode Series Bookshelf Drawer */
  .drawer {{
    position: fixed; top: 0; right: -430px; width: min(410px, 92vw); height: 100%; z-index: 400;
    background: #1a1410; color: #f5ecdf; border-left: 2px solid rgba(230, 190, 106, 0.45);
    box-shadow: -16px 0 40px rgba(0,0,0,0.55); transition: right 0.32s cubic-bezier(0.22, 1, 0.36, 1);
    display: flex; flex-direction: column;
  }}
  .drawer.open {{ right: 0; }}
  .drawer-head {{
    padding: 16px 18px; border-bottom: 1px solid rgba(230, 190, 106, 0.25);
    display: flex; justify-content: space-between; align-items: center;
  }}
  .drawer-head h3 {{ margin: 0; font-size: 17px; color: var(--gold-bright); font-family: "Jua", sans-serif; font-weight: 400; }}
  .drawer-body {{ padding: 14px 18px 24px; overflow-y: auto; flex: 1; }}
  .shelf-season h4 {{
    margin: 14px 0 8px; font-size: 13.5px; color: var(--gold-bright);
    border-bottom: 1px solid rgba(230, 190, 106, 0.25); padding-bottom: 4px;
  }}
  .shelf-unit {{ margin-bottom: 12px; }}
  .shelf-unit-title {{ font-size: 13px; font-weight: 800; color: #d6c8b6; margin-bottom: 5px; }}
  .shelf-unit-title em {{ font-style: normal; color: #8cbcd6; font-weight: 600; font-size: 11.5px; }}
  .shelf-ep-list {{ display: flex; flex-direction: column; gap: 4px; }}
  .shelf-ep {{
    display: flex; align-items: center; gap: 8px; padding: 6px 10px; border-radius: 8px;
    background: rgba(255,255,255,0.04); font-size: 12.2px;
  }}
  .shelf-ep.current {{ background: rgba(230, 190, 106, 0.22); border: 1px solid var(--gold); }}
  .shelf-ep.ready {{ background: rgba(47, 153, 119, 0.2); }}
  .shelf-ep-id {{ font-weight: 900; color: var(--gold); min-width: 38px; }}
  .shelf-ep-title {{ flex: 1; color: #f6ede0; }}
  .shelf-ep-badge {{
    font-size: 10.5px; font-weight: 800; padding: 2px 8px; border-radius: 999px;
    background: rgba(255,255,255,0.12); color: #e2d8c8;
  }}
  .shelf-ep.current .shelf-ep-badge {{ background: var(--gold); color: #1b140d; }}

  /* Portrait Mobile Vertical Comic Reader (hidden on desktop/landscape) */
  .mobile-reader {{ display: none; }}

  @media (max-width: 900px) {{
    .char-portrait {{ width: 78px; }}
    .quiz-opts {{ grid-template-columns: 1fr; }}
  }}

  /* Landscape Phone Optimization: ultra-slim chrome + crisp non-overlapping controls */
  @media (max-height: 540px) and (orientation: landscape) {{
    :root {{
      --page-h: calc(100dvh - 76px);
      --page-w: min(calc((100vw - 24px) / 2), calc(var(--page-h) * 0.88));
    }}
    .topbar {{ height: 34px; padding: 0 10px; background: rgba(14, 9, 6, 0.9); }}
    .brand-pill {{ gap: 6px; font-size: 11.5px; }}
    .brand-emblem {{ font-size: 11px; padding: 2px 8px; }}
    .tool-btn {{ padding: 3px 8px; font-size: 11px; border-radius: 7px; }}
    .tool-btn .btn-txt {{ display: none; }}
    .stage {{ padding: 36px 10px 38px; }}
    .page-inner {{ padding: 7px 10px 5px; }}
    .running-header {{
      font-size: 9px; padding-bottom: 3px; margin-bottom: 4px;
      white-space: nowrap; overflow: hidden; gap: 6px;
    }}
    .rh-title {{ overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .comic-page .two-panel-stack {{ gap: 4px; }}
    .panel-frame {{ width: auto; height: 100%; max-width: 100%; aspect-ratio: 16 / 9; }}
    .panel-img, .panel-video {{ object-fit: contain; }}
    .panel-num-chip {{ left: 4px; bottom: 4px; font-size: 9px; padding: 1px 5px; }}
    .zoom-btn {{ right: 4px; bottom: 4px; width: 22px; height: 22px; font-size: 11px; border-radius: 6px; }}
    .live-toggle-btn {{
      right: 30px; bottom: 4px; padding: 2px 7px; height: 22px;
      font-size: 9.5px; gap: 4px; border-width: 1px;
    }}
    .live-dot {{ width: 5px; height: 5px; }}
    .page-folio {{ font-size: 8.5px; margin-top: 2px; }}
    .bottombar {{
      bottom: 3px; padding: 3px 10px; gap: 8px; max-width: calc(100vw - 16px);
    }}
    .nav-btn {{ padding: 3px 9px; font-size: 11px; }}
    .page-indicator {{ font-size: 10.5px; min-width: auto; white-space: nowrap; }}
    .spread-dots {{ gap: 4px; }}
    .dot {{ width: 6px; height: 6px; }}
    .dot.active {{ width: 15px; }}
  }}

  /* Portrait Phone Optimization: switch to full-width uncropped webtoon reader */
  @media (max-width: 720px) and (orientation: portrait), (max-width: 540px) {{
    html, body {{
      height: auto; min-height: 100%; overflow-y: auto; overflow-x: hidden;
      -webkit-overflow-scrolling: touch; user-select: auto;
    }}
    .topbar {{
      position: sticky; height: 44px; padding: 0 10px;
      background: rgba(18, 12, 8, 0.94); backdrop-filter: blur(10px);
      border-bottom: 1px solid rgba(230, 190, 106, 0.25);
    }}
    .brand-pill {{ gap: 6px; font-size: 12px; }}
    .brand-emblem {{ font-size: 11.5px; padding: 3px 8px; }}
    .brand-title-text {{ font-size: 12px; }}
    .top-actions {{ gap: 5px; }}
    .tool-btn {{ padding: 5px 8px; font-size: 12px; border-radius: 8px; }}
    .tool-btn .btn-txt {{ display: none; }}
    .stage, .bottombar {{ display: none !important; }}

    .mobile-reader {{
      display: flex; flex-direction: column; gap: 16px;
      max-width: 600px; margin: 0 auto; padding: 14px 12px 44px;
    }}
    .m-cover-card {{
      background: linear-gradient(155deg, var(--cover-navy-1), var(--cover-navy-2));
      border: 2px solid var(--gold); border-radius: 16px; padding: 16px; color: #fff;
      box-shadow: 0 12px 26px rgba(0,0,0,0.45);
    }}
    .m-cover-card .cover-title {{ font-size: 23px; margin: 6px 0 4px; color: #fff; }}
    .m-cover-card .cover-sub {{ font-size: 13px; color: rgba(255,248,234,0.85); margin: 0 0 12px; line-height: 1.45; }}
    .m-cover-img {{
      width: 100%; aspect-ratio: 16 / 9; border-radius: 12px; overflow: hidden;
      border: 2px solid rgba(255,224,138,0.75); background: #141926;
    }}
    .m-cover-img img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
    .m-card {{
      background: var(--paper); color: var(--ink); border-radius: 14px;
      padding: 15px 14px; border: 1.5px solid rgba(230,190,106,0.45);
      box-shadow: 0 8px 20px rgba(0,0,0,0.28);
    }}
    .m-card h3 {{
      font-family: "Jua", sans-serif; font-weight: 400; font-size: 18px;
      margin: 0 0 10px; color: #1d2b49;
    }}
    .m-panel-card {{
      background: var(--paper); border-radius: 14px; overflow: hidden;
      border: 1.5px solid rgba(230,190,106,0.5);
      box-shadow: 0 10px 24px rgba(0,0,0,0.34);
    }}
    .m-panel-media {{
      position: relative; width: 100%; aspect-ratio: 16 / 9; background: #141926;
    }}
    .m-panel-media img {{ width: 100%; height: 100%; object-fit: contain; display: block; }}
    .m-panel-video {{
      position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain;
      display: none; background: #000;
    }}
    .m-panel-media.playing .m-panel-video {{ display: block; }}
    .m-panel-bar {{
      display: flex; justify-content: space-between; align-items: center; gap: 8px;
      padding: 8px 10px; background: #f3ecdc; border-top: 1px solid rgba(38,28,24,0.12);
    }}
    .m-panel-num {{
      background: #1d2b49; color: #ffe08a; font-size: 12px; font-weight: 900;
      padding: 3px 9px; border-radius: 6px;
    }}
    .m-panel-actions {{ display: flex; gap: 6px; align-items: center; }}
    .m-live-btn {{
      background: linear-gradient(135deg, #0d89bd, #125891);
      color: #fff; border: 1.5px solid #82dcff; border-radius: 999px;
      padding: 5px 12px; font-size: 12.5px; font-weight: 800; cursor: pointer;
      display: inline-flex; align-items: center; gap: 5px; white-space: nowrap;
    }}
    .m-zoom-btn {{
      background: #fff; color: #1d2b49; border: 1.5px solid rgba(29,43,73,0.28);
      border-radius: 8px; padding: 5px 10px; font-size: 12px; font-weight: 800;
      cursor: pointer; white-space: nowrap;
    }}
    .m-summary-img {{
      width: 100%; aspect-ratio: 16 / 9; border-radius: 10px; overflow: hidden;
      border: 1.5px solid rgba(29,43,73,0.25); margin-bottom: 10px; background: #141926;
    }}
    .m-summary-img img {{ width: 100%; height: 100%; object-fit: contain; background: #1d1612; display: block; }}
    .m-summary-item {{
      display: flex; gap: 10px; align-items: center; padding: 9px 10px;
      background: #fffefb; border-radius: 10px; border-left: 4px solid #1d2b49;
      margin-bottom: 8px;
    }}
    .m-summary-item p {{ margin: 0; font-size: 14px; line-height: 1.48; font-weight: 700; }}
    .m-quiz-card {{
      background: #fffefb; border: 1.5px solid rgba(29,43,73,0.18); border-radius: 12px;
      padding: 12px; margin-bottom: 12px; display: flex; flex-direction: column; gap: 8px;
    }}
    .m-quiz-q {{ font-family: "Jua", sans-serif; font-size: 16.5px; line-height: 1.4; color: #182542; }}
    .m-quiz-opts {{ display: flex; flex-direction: column; gap: 7px; }}
    .m-quiz-opt {{ width: 100%; padding: 10px; font-size: 13.5px; }}
    .m-char-list {{ display: flex; flex-direction: column; gap: 8px; }}
    .m-char-list .char-card {{ padding: 10px; }}
    .m-char-list .char-portrait {{ width: 64px; height: 74px; }}
    .m-footer-actions {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }}
    .m-footer-actions .back-btn {{ flex: 1; text-align: center; font-size: 13px; padding: 10px 12px; }}
  }}
</style>
</head>
<body>

<header class="topbar">
  <div class="brand-pill">
    <span class="brand-emblem">교과서 코믹스</span>
    <span class="brand-title-text">{esc(ep_num_label)} {esc(episode['title'])}</span>
  </div>
  <div class="top-actions">
    <button class="tool-btn active" id="sound-btn" onclick="toggleSound()" title="책장 소리">🔊<span class="btn-txt"> 책장 소리 ON</span></button>
    <button class="tool-btn" onclick="toggleDrawer()" title="34화 책장">📚<span class="btn-txt"> 34화 책장</span></button>
    <a class="tool-btn" href="{esc(print_html_rel)}" target="_blank" title="A4 인쇄본">🖨️<span class="btn-txt"> A4 인쇄본</span></a>
    <button class="tool-btn" onclick="toggleFullscreen()" title="전체화면">⛶<span class="btn-txt"> 전체화면</span></button>
    <span class="topbar-hint">← → 방향키로 넘기기</span>
  </div>
</header>

<button type="button" class="side-nav-btn prev" id="side-prev-btn" onclick="prevPage()" aria-label="이전 페이지">‹</button>
<button type="button" class="side-nav-btn next" id="side-next-btn" onclick="nextPage()" aria-label="다음 페이지">›</button>

<main class="stage" id="stage">
  <div class="book-wrapper closed-front" id="book">
    <div class="book-shadow"></div>
    <div class="hardcover-board left"></div>
    <div class="hardcover-board right"></div>
    <div class="paper-stack left"></div>
    <div class="paper-stack right"></div>
    <div class="bookmark-ribbon"></div>

    <!-- SHEET 0: Front Cover (P1) / Inside Cover & Goals (P2) -->
    <div class="sheet" data-sheet="0">
      <div class="face front cover-face">
        <div class="cover-spine-ridge"></div>
        <div class="cover-border-frame"></div>
        <div class="gold-corner tr"></div>
        <div class="gold-corner br"></div>
        <div class="cover-inner">
          <div>
            <div class="cover-top-row">
              <span class="cover-series-tag">2022 개정 초등 4학년 과학</span>
              <span class="cover-vol-tag">{esc(ep_num_label)}</span>
            </div>
            <div class="cover-title-block">
              <div class="cover-kicker">{esc(episode['unit_title'])}</div>
              <h1 class="cover-title">{esc(episode['title'])}</h1>
              <p class="cover-sub">{esc(episode.get('subtitle', ''))}</p>
            </div>
          </div>
          <div class="cover-art-frame">
            <img src="{esc(cover_img_rel)}" alt="표지 일러스트" />
            <div class="cover-live-ribbon">🎬 살아 움직이는 컷 · 인터랙티브 퀴즈 수록</div>
          </div>
          <div class="cover-footer">
            <span>교과서 코믹스 · 과학 탐험대 양장판</span>
            <span class="open-cta">클릭해서 책 펼치기 →</span>
          </div>
        </div>
      </div>
      <div class="face back">
        <div class="page-inner">
          <div class="running-header">
            <span class="rh-unit">교과서 코믹스</span>
            <span>{esc(episode['grade'])}</span>
          </div>
          <div class="inside-body">
            <div class="inside-title-box">
              <div class="inside-badge">{esc(ep_num_label)} · {esc(episode['unit_title'])}</div>
              <h2>{esc(episode['title'])}</h2>
              <p>{esc(episode.get('subtitle', ''))}</p>
            </div>
            <div class="goals-card">
              <h3>🎯 이번 화에서 꼭 알아야 할 과학 핵심</h3>
              <ul class="goals-list">{goals_html}</ul>
            </div>
            <div class="teaser-block">
              <div class="teaser-head">
                <span>🗺️ 오늘의 탐험 미리보기</span>
                <span>총 {len(panel_assets)}컷 · 🎬 라이브 컷 {live_count}편</span>
              </div>
              <div class="teaser-grid">{teaser_html}</div>
            </div>
            <div class="guide-tip-box">
              <strong>💡 전자책 200% 즐기는 법</strong> · 페이지 클릭 / <strong>← →</strong> 키로 넘기기 · <strong>{esc(live_panel_nums)} 🎬 움직여 보기</strong>로 애니메이션 재생 · <strong>🔍</strong> 클릭으로 크게 보기
            </div>
          </div>
          <div class="page-folio">— 2 —</div>
        </div>
      </div>
    </div>

    <!-- SHEET 1: Character Bible (P3) / Comic Panels 01-02 (P4) -->
    <div class="sheet" data-sheet="1">
      <div class="face front">
        <div class="page-inner">
          <div class="running-header">
            <span class="rh-unit">등장인물 도감</span>
            <span>과학 탐험대 3인방</span>
          </div>
          <h3 class="section-heading">✨ 과학 탐험대를 소개합니다!</h3>
          <div class="char-list">{char_cards_html}</div>
          <div class="page-folio">— 3 —</div>
        </div>
      </div>
      <div class="face back">{comic_pages[0]}</div>
    </div>

    <!-- SHEET 2: Comic Panels 03-04 (P5, Panel 03 Live Video!) / Comic Panels 05-06 (P6) -->
    <div class="sheet" data-sheet="2">
      <div class="face front">{comic_pages[1]}</div>
      <div class="face back">{comic_pages[2]}</div>
    </div>

    <!-- SHEET 3: Comic Panels 07-08 (P7) / Comic Panels 09-10 (P8) -->
    <div class="sheet" data-sheet="3">
      <div class="face front">{comic_pages[3]}</div>
      <div class="face back">{comic_pages[4]}</div>
    </div>

    <!-- SHEET 4: Comic Panels 11-12 (P9) / Komi Summary (P10) -->
    <div class="sheet" data-sheet="4">
      <div class="face front">{comic_pages[5]}</div>
      <div class="face back">
        <div class="page-inner">
          <div class="running-header">
            <span class="rh-unit">권말 핵심 정리</span>
            <span>{esc(episode['unit_title'])}</span>
          </div>
          <h3 class="section-heading">🤖 코미의 과학 핵심 쏙쏙 3줄 정리</h3>
          <div class="summary-body">
            <div class="summary-hero-row">
              <div class="summary-art">
                <img src="{esc(summary_panel_img_rel)}" alt="핵심 과학 원리 도감" />
              </div>
              <div class="summary-side-card">
                <span class="summary-unit-pill">🔬 오늘의 원리 도감</span>
                <div class="summary-side-head">
                  <img class="komi-mini" src="{esc(komi_thumb)}" alt="코미" />
                  <strong>코미의 한마디</strong>
                </div>
                <p class="summary-side-text">
                  그림과 아래 3줄 정리를 한 번 훑어본 뒤, 오른쪽 <strong>문해력 퀴즈 3문항</strong>을 풀고 <strong>황금 인증 도장</strong>을 받아 보세요!
                </p>
              </div>
            </div>
            <div class="summary-stack">{summary_cards_html}</div>
          </div>
          <div class="page-folio">— 10 —</div>
        </div>
      </div>
    </div>

    <!-- SHEET 5: Interactive Quiz (P11) / Back Cover (P12) -->
    <div class="sheet" data-sheet="5">
      <div class="face front">
        <div class="page-inner">
          <div class="running-header">
            <span class="rh-unit">인터랙티브 확인 평가</span>
            <span>문해력 3문항 퀴즈</span>
          </div>
          <h3 class="section-heading">📝 콕콕 눌러 푸는 문해력 퀴즈</h3>
          <div class="quiz-header-bar">
            <div class="quiz-tabs">{quiz_tabs_html}</div>
            <div class="quiz-score-right">
              <span class="quiz-score-label" id="quiz-score-text">0 / 3</span>
              <div class="quiz-stars">
                <span class="quiz-star" id="qstar-0">⭐</span>
                <span class="quiz-star" id="qstar-1">⭐</span>
                <span class="quiz-star" id="qstar-2">⭐</span>
              </div>
            </div>
          </div>
          <div class="quiz-wrap">{quiz_html}</div>
          <div class="stamp-banner" id="quiz-stamp" data-done="{esc(stamp_text)}">⬜ 3문항을 모두 맞히면 과학 탐험대 인증 도장이 쾅! 찍혀요</div>
          <div class="page-folio">— 11 —</div>
        </div>
      </div>
      <div class="face back cover-face">
        <div class="cover-border-frame" style="inset:13px 27px 13px 13px;"></div>
        <div class="back-cover-inner">
          <div class="cover-top-row">
            <span class="cover-series-tag">THE END · {esc(ep_num_label)} 완독!</span>
            <span class="cover-vol-tag">NEXT EPISODE</span>
          </div>
          <div class="next-ep-card">
            <span class="next-label">다음 화 예고 · {esc(next_id)}</span>
            <h3>{esc(next_title)}</h3>
            <p>{esc(next_unit)} — 하루·서윤·코미의 다음 과학 탐험이 계속됩니다!</p>
            <div class="back-actions">
              <button class="back-btn" onclick="goToSheet(event, 0)">📖 표지부터 다시 읽기</button>
              <button class="back-btn secondary" onclick="toggleDrawer(event)">📚 전체 34화 책장 보기</button>
            </div>
          </div>
          <div class="colophon">
            <strong>교과서 코믹스: 초등 4학년 과학 탐험대</strong><br/>
            2022 개정 교육과정 연계 인터랙티브 양장 전자책<br/>
            NotebookLM 교과 검증 · Google Flow 시네마틱 2D 작화 &amp; 애니메이션
          </div>
        </div>
      </div>
    </div>
  </div>
</main>

<!-- Dedicated Portrait Mobile Vertical Comic Reader -->
<section class="mobile-reader" aria-label="모바일 세로 읽기 전자책">
  <div class="m-cover-card">
    <div class="cover-top-row">
      <span class="cover-series-tag">{esc(episode['unit_title'])}</span>
      <span class="cover-vol-tag">{esc(ep_num_label)}</span>
    </div>
    <h1 class="cover-title">{esc(episode['title'])}</h1>
    <p class="cover-sub">{esc(episode.get('subtitle', ''))}</p>
    <div class="m-cover-img"><img src="{esc(cover_img_rel)}" alt="표지 일러스트" /></div>
  </div>

  <div class="m-card">
    <h3>🎯 이번 화 과학 핵심</h3>
    <ul class="goals-list">{goals_html}</ul>
  </div>

  <div class="m-card">
    <h3>✨ 과학 탐험대 3인방</h3>
    <div class="m-char-list">{char_cards_html}</div>
  </div>

  {mobile_panels_html}

  <div class="m-card">
    <h3>🤖 코미의 핵심 3줄 정리</h3>
    <div class="m-summary-img"><img src="{esc(summary_panel_img_rel)}" alt="핵심 과학 원리" /></div>
    {mobile_summary_html}
  </div>

  <div class="m-card">
    <h3>📝 콕콕 눌러 푸는 문해력 퀴즈</h3>
    {mobile_quiz_html}
    <div class="stamp-banner" id="m-quiz-stamp" data-done="{esc(stamp_text)}">⬜ 3문항을 모두 맞히면 인증 도장이 쾅! 찍혀요</div>
  </div>

  <div class="m-cover-card">
    <span class="next-label">다음 화 예고 · {esc(next_id)}</span>
    <h3 style="margin:6px 0 4px;font-family:'Jua',sans-serif;font-weight:400;font-size:20px;">{esc(next_title)}</h3>
    <p style="margin:0;font-size:13px;color:rgba(244,236,222,0.85);">{esc(next_unit)}</p>
    <div class="m-footer-actions">
      <button type="button" class="back-btn" onclick="window.scrollTo({{top:0,behavior:'smooth'}})">↑ 맨 위로</button>
      <button type="button" class="back-btn secondary" onclick="toggleDrawer(event)">📚 34화 책장</button>
      <a class="back-btn secondary" href="../../../library.html">🏛️ 서재 홈</a>
    </div>
  </div>
</section>

<nav class="bottombar">
  <button class="nav-btn" id="prev-btn" onclick="prevPage()">← 이전</button>
  <div class="spread-dots" id="spread-dots"></div>
  <span class="page-indicator" id="page-indicator">앞표지 (1/12)</span>
  <button class="nav-btn" id="next-btn" onclick="nextPage()">다음 →</button>
</nav>

<!-- Lightbox Zoom Modal -->
<div class="modal-backdrop" id="lightbox" onclick="closeLightbox(event)">
  <div class="lightbox-box" onclick="event.stopPropagation()">
    <div id="lightbox-content"></div>
    <div class="lightbox-bar">
      <span id="lightbox-caption"></span>
      <button class="close-x" onclick="closeLightbox()">닫기 ✕</button>
    </div>
  </div>
</div>

<!-- 34-Episode Series Bookshelf Drawer -->
<aside class="drawer" id="drawer">
  <div class="drawer-head">
    <h3>📚 초4 과학 34화 전체 책장</h3>
    <div style="display:flex;gap:6px;">
      <a class="tool-btn" href="../../../library.html">🏛️ 서재 홈</a>
      <button class="close-x" onclick="toggleDrawer()">닫기 ✕</button>
    </div>
  </div>
  <div class="drawer-body">
    {"".join(shelf_sections_html)}
  </div>
</aside>

<script>
  const TOTAL_SHEETS = 6;
  const QUIZ_DATA = {quiz_data_js};
  const SPREAD_LABELS = [
    "앞표지 (1/12)",
    "속표지 · 캐릭터 (2-3)",
    "본편 1~4컷 (4-5)",
    "본편 5~8컷 (6-7)",
    "본편 9~12컷 (8-9)",
    "정리 · 퀴즈 (10-11)",
    "뒷표지 (12/12)"
  ];

  let currentSheet = 0;
  let soundEnabled = true;
  let audioCtx = null;
  const solvedSet = new Set();

  const bookEl = document.getElementById("book");
  const sheets = Array.from(document.querySelectorAll(".sheet"));
  const prevBtn = document.getElementById("prev-btn");
  const nextBtn = document.getElementById("next-btn");
  const sidePrevBtn = document.getElementById("side-prev-btn");
  const sideNextBtn = document.getElementById("side-next-btn");
  const indicatorEl = document.getElementById("page-indicator");
  const dotsWrap = document.getElementById("spread-dots");
  const DOT_LABELS = ["표지", "목차", "1~4컷", "5~8컷", "9~12컷", "정리·퀴즈", "마침"];

  for (let i = 0; i <= TOTAL_SHEETS; i++) {{
    const btn = document.createElement("button");
    btn.className = "dot";
    btn.textContent = DOT_LABELS[i] || String(i);
    btn.title = SPREAD_LABELS[i];
    btn.onclick = (e) => goToSheet(e, i);
    dotsWrap.appendChild(btn);
  }}
  const dots = Array.from(dotsWrap.querySelectorAll(".dot"));

  function playPaperSound() {{
    if (!soundEnabled) return;
    try {{
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (!audioCtx) audioCtx = new AudioContext();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const duration = 0.24;
      const bufferSize = Math.floor(audioCtx.sampleRate * duration);
      const buffer = audioCtx.createBuffer(1, bufferSize, audioCtx.sampleRate);
      const data = buffer.getChannelData(0);
      for (let i = 0; i < bufferSize; i++) {{
        const env = Math.sin((i / bufferSize) * Math.PI);
        data[i] = (Math.random() * 2 - 1) * env * 0.16;
      }}
      const noise = audioCtx.createBufferSource();
      noise.buffer = buffer;
      const filter = audioCtx.createBiquadFilter();
      filter.type = "bandpass";
      filter.frequency.setValueAtTime(1450, audioCtx.currentTime);
      filter.frequency.exponentialRampToValueAtTime(620, audioCtx.currentTime + duration);
      filter.Q.value = 1.4;
      noise.connect(filter);
      filter.connect(audioCtx.destination);
      noise.start();
    }} catch (_) {{}}
  }}

  function playChime(isCorrect) {{
    if (!soundEnabled) return;
    try {{
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (!audioCtx) audioCtx = new AudioContext();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = isCorrect ? "triangle" : "sine";
      const now = audioCtx.currentTime;
      if (isCorrect) {{
        osc.frequency.setValueAtTime(523.25, now);
        osc.frequency.setValueAtTime(659.25, now + 0.08);
        osc.frequency.setValueAtTime(783.99, now + 0.16);
      }} else {{
        osc.frequency.setValueAtTime(240, now);
        osc.frequency.setValueAtTime(195, now + 0.1);
      }}
      gain.gain.setValueAtTime(0.12, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.34);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(now);
      osc.stop(now + 0.35);
    }} catch (_) {{}}
  }}

  function pauseAllInlineVideos() {{
    document.querySelectorAll(".panel-frame.playing").forEach((frame) => {{
      const vid = frame.querySelector("video");
      if (vid) vid.pause();
      frame.classList.remove("playing");
      const label = frame.querySelector(".live-label");
      if (label) label.textContent = "🎬 움직여 보기";
    }});
    document.querySelectorAll(".m-panel-media.playing").forEach((media) => {{
      const vid = media.querySelector("video");
      if (vid) vid.pause();
      media.classList.remove("playing");
      const pno = media.id.replace("m-panel-media-", "");
      const label = document.getElementById("m-live-label-" + pno);
      if (label) label.textContent = "🎬 움직여 보기";
    }});
  }}

  function toggleMobileVideo(e, panelNo) {{
    e.stopPropagation();
    const media = document.getElementById("m-panel-media-" + panelNo);
    const video = document.getElementById("m-panel-video-" + panelNo);
    const label = document.getElementById("m-live-label-" + panelNo);
    if (!video || !media) return;
    if (media.classList.contains("playing")) {{
      video.pause();
      media.classList.remove("playing");
      if (label) label.textContent = "🎬 움직여 보기";
    }} else {{
      pauseAllInlineVideos();
      media.classList.add("playing");
      video.currentTime = 0;
      video.play();
      if (label) label.textContent = "🖼️ 만화로 보기";
    }}
  }}

  function answerMobileQuiz(e, qIdx, optIdx) {{
    e.stopPropagation();
    const q = QUIZ_DATA[qIdx];
    const ansMatch = String(q.answer).match(/(\\d+)/);
    const correctIndex = ansMatch ? parseInt(ansMatch[1], 10) - 1 : 0;
    const isCorrect = optIdx === correctIndex;
    const card = document.getElementById("m-quiz-card-" + qIdx);
    card.querySelectorAll(".m-quiz-opt").forEach((btn, i) => {{
      btn.classList.remove("correct", "wrong");
      if (i === correctIndex && isCorrect) btn.classList.add("correct");
      if (i === optIdx && !isCorrect) btn.classList.add("wrong");
    }});
    const fb = document.getElementById("m-quiz-fb-" + qIdx);
    fb.className = "quiz-feedback " + (isCorrect ? "ok" : "no");
    fb.innerHTML = isCorrect
      ? "<strong>⭕ 정답입니다!</strong><br/>" + q.explanation
      : "<strong>❌ 아쉬워요!</strong> 다시 한 번 골라 볼까요?";
    playChime(isCorrect);
    if (isCorrect) {{
      solvedSet.add(qIdx);
      if (solvedSet.size >= QUIZ_DATA.length) {{
        const stamp = document.getElementById("m-quiz-stamp");
        if (stamp) {{
          stamp.classList.add("show");
          stamp.textContent = stamp.dataset.done;
        }}
      }}
    }}
  }}

  function updateBook() {{
    pauseAllInlineVideos();
    bookEl.classList.toggle("closed-front", currentSheet === 0);
    bookEl.classList.toggle("closed-back", currentSheet === TOTAL_SHEETS);

    sheets.forEach((sheet, idx) => {{
      const flipped = idx < currentSheet;
      sheet.classList.toggle("flipped", flipped);
      sheet.style.zIndex = flipped ? (10 + idx) : (TOTAL_SHEETS - idx + 10);
    }});

    prevBtn.disabled = currentSheet === 0;
    nextBtn.disabled = currentSheet === TOTAL_SHEETS;
    if (sidePrevBtn) sidePrevBtn.disabled = currentSheet === 0;
    if (sideNextBtn) sideNextBtn.disabled = currentSheet === TOTAL_SHEETS;
    indicatorEl.textContent = SPREAD_LABELS[currentSheet];
    dots.forEach((d, idx) => d.classList.toggle("active", idx === currentSheet));
  }}

  function nextPage() {{
    if (currentSheet < TOTAL_SHEETS) {{
      currentSheet++;
      playPaperSound();
      updateBook();
    }}
  }}

  function prevPage() {{
    if (currentSheet > 0) {{
      currentSheet--;
      playPaperSound();
      updateBook();
    }}
  }}

  function goToSheet(e, target) {{
    if (e) e.stopPropagation();
    if (target !== currentSheet && target >= 0 && target <= TOTAL_SHEETS) {{
      currentSheet = target;
      playPaperSound();
      updateBook();
    }}
  }}

  sheets.forEach((sheet, idx) => {{
    sheet.addEventListener("click", (e) => {{
      if (e.target.closest("button, a, video, .quiz-opt")) return;
      if (idx < currentSheet) prevPage();
      else nextPage();
    }});
  }});

  document.addEventListener("keydown", (e) => {{
    if (document.getElementById("lightbox").classList.contains("open")) {{
      if (e.key === "Escape") closeLightbox();
      return;
    }}
    if (e.key === "ArrowRight" || e.key === " ") {{ e.preventDefault(); nextPage(); }}
    if (e.key === "ArrowLeft") {{ e.preventDefault(); prevPage(); }}
  }});

  let touchStartX = null;
  document.getElementById("stage").addEventListener("touchstart", (e) => {{
    touchStartX = e.changedTouches[0].clientX;
  }}, {{ passive: true }});
  document.getElementById("stage").addEventListener("touchend", (e) => {{
    if (touchStartX === null) return;
    const dx = e.changedTouches[0].clientX - touchStartX;
    if (dx < -45) nextPage();
    if (dx > 45) prevPage();
    touchStartX = null;
  }}, {{ passive: true }});

  function toggleLiveVideo(e, panelNo) {{
    e.stopPropagation();
    const slot = document.getElementById("comic-slot-" + panelNo);
    const frame = slot.querySelector(".panel-frame");
    const video = document.getElementById("panel-video-" + panelNo);
    const label = frame.querySelector(".live-label");
    if (!video) return;
    if (frame.classList.contains("playing")) {{
      video.pause();
      frame.classList.remove("playing");
      label.textContent = "🎬 움직여 보기";
    }} else {{
      frame.classList.add("playing");
      video.currentTime = 0;
      video.play();
      label.textContent = "🖼️ 만화로 보기";
    }}
  }}

  function selectQuiz(qIdx, e) {{
    if (e) e.stopPropagation();
    document.querySelectorAll(".quiz-card").forEach((el, i) => el.classList.toggle("active", i === qIdx));
    document.querySelectorAll(".q-tab").forEach((el, i) => el.classList.toggle("active", i === qIdx));
  }}

  function answerQuiz(e, qIdx, optIdx) {{
    e.stopPropagation();
    const q = QUIZ_DATA[qIdx];
    const ansMatch = String(q.answer).match(/(\\d+)/);
    const correctIndex = ansMatch ? parseInt(ansMatch[1], 10) - 1 : 0;
    const isCorrect = optIdx === correctIndex;

    const card = document.getElementById("quiz-card-" + qIdx);
    const opts = card.querySelectorAll(".quiz-opt");
    opts.forEach((btn, i) => {{
      btn.classList.remove("correct", "wrong");
      if (i === correctIndex && isCorrect) btn.classList.add("correct");
      if (i === optIdx && !isCorrect) btn.classList.add("wrong");
    }});

    const fb = document.getElementById("quiz-fb-" + qIdx);
    fb.className = "quiz-feedback " + (isCorrect ? "ok" : "no");
    fb.innerHTML = isCorrect
      ? "<strong>⭕ 정답입니다! — 코미의 상세 과학 해설</strong><br/>" + q.explanation
      : "<strong>❌ 아쉬워요! 다시 한 번 골라 볼까요?</strong><br/>힌트: 위 [만화 속 상황 떠올리기]와 왼쪽 10페이지 3줄 정리를 다시 살펴보면 답이 쏙 보입니다!";

    playChime(isCorrect);
    if (isCorrect) {{
      solvedSet.add(qIdx);
      const star = document.getElementById("qstar-" + qIdx);
      if (star) star.classList.add("lit");
      const tab = document.getElementById("qtab-" + qIdx);
      if (tab) tab.classList.add("solved");
      const mark = document.getElementById("qmark-" + qIdx);
      if (mark) mark.textContent = "⭕";
      const nextBtn = document.getElementById("next-q-" + qIdx);
      if (nextBtn) nextBtn.classList.add("show");
      const scoreEl = document.getElementById("quiz-score-text");
      if (scoreEl) scoreEl.textContent = solvedSet.size + " / " + QUIZ_DATA.length;
      if (solvedSet.size === QUIZ_DATA.length) {{
        const stamp = document.getElementById("quiz-stamp");
        stamp.textContent = stamp.dataset.done;
        stamp.classList.add("show");
      }}
    }}
  }}

  function openLightbox(e, imgSrc, title, summary, videoSrc) {{
    e.stopPropagation();
    const content = document.getElementById("lightbox-content");
    if (videoSrc) {{
      content.innerHTML = `
        <div style="display:flex;gap:8px;margin-bottom:8px;">
          <button class="tool-btn active" onclick="switchLightboxMedia('img', '${{imgSrc}}')">🖼️ 고화질 만화 컷</button>
          <button class="tool-btn" onclick="switchLightboxMedia('vid', '${{videoSrc}}')">🎬 Flow 애니메이션 영상</button>
        </div>
        <div id="lb-media-host"><img class="lightbox-media" src="${{imgSrc}}" alt="${{title}}" /></div>
      `;
    }} else {{
      content.innerHTML = `<div id="lb-media-host"><img class="lightbox-media" src="${{imgSrc}}" alt="${{title}}" /></div>`;
    }}
    document.getElementById("lightbox-caption").textContent = title + " — " + summary;
    document.getElementById("lightbox").classList.add("open");
  }}

  function switchLightboxMedia(kind, src) {{
    const host = document.getElementById("lb-media-host");
    if (kind === "vid") {{
      host.innerHTML = `<video class="lightbox-media" src="${{src}}" controls autoplay loop playsinline></video>`;
    }} else {{
      host.innerHTML = `<img class="lightbox-media" src="${{src}}" />`;
    }}
  }}

  function closeLightbox() {{
    document.getElementById("lightbox-content").innerHTML = "";
    document.getElementById("lightbox").classList.remove("open");
  }}

  function toggleSound() {{
    soundEnabled = !soundEnabled;
    const btn = document.getElementById("sound-btn");
    btn.classList.toggle("active", soundEnabled);
    btn.textContent = soundEnabled ? "🔊 책장 소리 ON" : "🔇 책장 소리 OFF";
  }}

  function toggleDrawer(e) {{
    if (e) e.stopPropagation();
    document.getElementById("drawer").classList.toggle("open");
  }}

  function toggleFullscreen() {{
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
    else document.exitFullscreen?.();
  }}

  updateBook();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build luxury full-screen 3D hardcover flipbook e-book.")
    parser.add_argument("episode_json", type=Path, help="Path to episode.json")
    args = parser.parse_args()

    ep_path = args.episode_json.resolve()
    ep_dir = ep_path.parent
    root_dir = ep_dir.parent.parent

    episode = json.loads(ep_path.read_text(encoding="utf-8"))
    curriculum = json.loads((root_dir / "docs" / "curriculum_g4_sci.json").read_text(encoding="utf-8"))
    characters_cfg = json.loads((root_dir / "bible" / "characters" / "characters.json").read_text(encoding="utf-8"))

    ebook_dir = ep_dir / "ebook"
    assets_dir = ebook_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Smart-crop high-res character portraits for Page 3
    char_assets: list[dict[str, str]] = []
    for ch in characters_cfg.get("characters", []):
        ref_str = ch.get("reference_image")
        rel_path = ""
        if ref_str and Path(ref_str).exists():
            dst = assets_dir / f"char_{ch['id']}_portrait.png"
            crop_character_portrait(Path(ref_str), dst)
            rel_path = f"assets/{dst.name}"
        char_assets.append(
            {
                "id": ch["id"],
                "korean_name": ch["korean_name"],
                "role": ch["role"],
                "personality": ch["personality"],
                "img_rel": rel_path,
            }
        )

    panels_src_dir = ep_dir / "comic_out" / "panels"
    raw_src_dir = ep_dir / "raw_panels"
    video_src_dir = ep_dir / "video_out"

    panel_assets: list[dict[str, Any]] = []
    for panel in episode["panels"]:
        pno = int(panel["panel_no"])
        src_img = panels_src_dir / f"panel_{pno:02d}.png"
        dst_img = assets_dir / f"panel_{pno:02d}.png"
        shutil.copy2(src_img, dst_img)

        vid_file = find_video_for_panel(video_src_dir, pno)
        vid_rel: str | None = None
        if vid_file:
            dst_vid = assets_dir / vid_file.name
            shutil.copy2(vid_file, dst_vid)
            vid_rel = f"assets/{dst_vid.name}"

        panel_assets.append(
            {
                "panel": panel,
                "img_rel": f"assets/{dst_img.name}",
                "video_rel": vid_rel,
            }
        )

    # Copy 3 clean raw teaser thumbnails for Page 2 story map (Panels 01, 05, 10)
    teaser_specs = [
        ("1. 사건 발생", raw_src_dir / "panel_01.png", "teaser_01.png"),
        ("2. 원리 스캔", raw_src_dir / "panel_05.png", "teaser_02.png"),
        ("3. 미션 해결!", raw_src_dir / "panel_10.png", "teaser_03.png"),
    ]
    teaser_imgs: list[tuple[str, str]] = []
    for lbl, src_t, dst_name in teaser_specs:
        if src_t.exists():
            dst_t = assets_dir / dst_name
            shutil.copy2(src_t, dst_t)
            teaser_imgs.append((lbl, f"assets/{dst_name}"))

    # Cover art: prefer episode's cover_panel, else Panel 04
    cover_pno = int(episode.get("cover_panel", 4))
    cover_src = raw_src_dir / f"panel_{cover_pno:02d}.png"
    if not cover_src.exists():
        cover_src = raw_src_dir / "panel_04.png"
    if not cover_src.exists():
        cover_src = panels_src_dir / "panel_01.png"
    cover_dst = assets_dir / "cover_art.png"
    shutil.copy2(cover_src, cover_dst)

    # Summary hero art: prefer episode's summary_panel, else Panel 11 / 05
    sum_pno = int(episode.get("summary_panel", 11 if (raw_src_dir / "panel_11.png").exists() else 5))
    sum_src = raw_src_dir / f"panel_{sum_pno:02d}.png"
    if not sum_src.exists():
        sum_src = raw_src_dir / "panel_05.png"
    sum_dst = assets_dir / "summary_hero.png"
    shutil.copy2(sum_src, sum_dst)

    print_html_rel = f"../comic_out/{episode['slug']}_print.html"

    html_out = build_html(
        episode=episode,
        curriculum=curriculum,
        panel_assets=panel_assets,
        char_assets=char_assets,
        cover_img_rel="assets/cover_art.png",
        teaser_imgs=teaser_imgs,
        summary_panel_img_rel="assets/summary_hero.png",
        print_html_rel=print_html_rel,
    )

    out_file = ebook_dir / "index.html"
    out_file.write_text(html_out, encoding="utf-8")
    print(f"Built luxury full-screen 3D hardcover e-book -> {out_file}")


if __name__ == "__main__":
    main()
