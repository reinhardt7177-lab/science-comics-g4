"""Build the 34-Volume Interactive Hardcover Bookshelf Hub (`d:\\교과서 코믹스\\library.html`).

Scans `docs/curriculum_g4_sci.json` and `episodes/` to automatically link every
completed 3D flipbook e-book, A4 print book, and live video count onto a warm
wooden library bookshelf.

Usage:
  python pipeline/build_library.py
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


DOMAIN_COLORS: dict[str, tuple[str, str]] = {
    "운동과 에너지": ("#1f3a68", "#e8be66"),
    "물질": ("#15536b", "#7be0ff"),
    "지구와 우주": ("#3a2c60", "#f4b96a"),
    "생명": ("#1d5543", "#8de6be"),
    "과학과 사회": ("#5c3138", "#ffb38a"),
}


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    curriculum = json.loads((root_dir / "docs" / "curriculum_g4_sci.json").read_text(encoding="utf-8"))
    episodes_dir = root_dir / "episodes"

    total_eps = 0
    completed_eps = 0
    total_videos = 0

    seasons_html: list[str] = []
    for season in curriculum.get("seasons", []):
        units_html: list[str] = []
        for unit in season.get("units", []):
            bg_col, accent_col = DOMAIN_COLORS.get(unit["domain"], ("#1e2f52", "#e6be6a"))
            cards_html: list[str] = []
            for ep in unit.get("episodes", []):
                total_eps += 1
                slug = ep["slug"]
                ep_dir = episodes_dir / slug
                ebook_file = ep_dir / "ebook" / "index.html"
                cover_file = ep_dir / "ebook" / "assets" / "cover_art.png"
                print_file = ep_dir / "comic_out" / f"{slug}_print.html"
                vid_files = list((ep_dir / "video_out").glob("*.mp4")) if (ep_dir / "video_out").exists() else []
                vid_count = len(vid_files)
                total_videos += vid_count

                is_ready = ebook_file.exists()
                has_script = (ep_dir / "episode.json").exists()
                if is_ready:
                    completed_eps += 1

                ep_num = ep["id"].split("_")[-1]
                if is_ready:
                    href = f"episodes/{slug}/ebook/index.html"
                    cover_block = (
                        f'<div class="book-cover-img"><img src="episodes/{esc(slug)}/ebook/assets/cover_art.png" alt="{esc(ep["title"])}" /></div>'
                        if cover_file.exists()
                        else ""
                    )
                    vid_pill = f'<span class="vid-pill">🎬 라이브 컷 {vid_count}편</span>' if vid_count else ""
                    print_link = (
                        f'<button type="button" class="mini-link" onclick="event.preventDefault();event.stopPropagation();window.open(\'episodes/{esc(slug)}/comic_out/{esc(slug)}_print.html\',\'_blank\',\'noopener\')">🖨️ A4</button>'
                        if print_file.exists()
                        else ""
                    )
                    cards_html.append(
                        f"""
                        <a class="book-card ready" href="{esc(href)}" style="--spine:{bg_col}; --accent:{accent_col};">
                          <div class="book-spine-edge"></div>
                          <div class="book-top">
                            <span class="vol-pill">{esc(ep_num)}</span>
                            <span class="state-pill ready">읽기 가능</span>
                          </div>
                          {cover_block}
                          <div class="book-title">{esc(ep['title'])}</div>
                          <div class="book-bottom">
                            {vid_pill}
                            {print_link}
                          </div>
                        </a>
                        """
                    )
                else:
                    state_txt = "대본 준비됨" if has_script else "제작 예정"
                    state_cls = "draft" if has_script else "planned"
                    cards_html.append(
                        f"""
                        <div class="book-card {state_cls}" style="--spine:{bg_col}; --accent:{accent_col};">
                          <div class="book-spine-edge"></div>
                          <div class="book-top">
                            <span class="vol-pill">{esc(ep_num)}</span>
                            <span class="state-pill {state_cls}">{state_txt}</span>
                          </div>
                          <div class="book-placeholder">
                            <span>📖</span>
                            <small>{esc(unit['unit_title'])}</small>
                          </div>
                          <div class="book-title">{esc(ep['title'])}</div>
                        </div>
                        """
                    )

            units_html.append(
                f"""
                <section class="unit-shelf">
                  <div class="unit-header">
                    <span class="domain-chip" style="background:{bg_col}; border-color:{accent_col};">{esc(unit['domain'])}</span>
                    <h3>{esc(unit['unit_no'])}. {esc(unit['unit_title'])}</h3>
                  </div>
                  <div class="shelf-row">{"".join(cards_html)}</div>
                  <div class="wood-plank"></div>
                </section>
                """
            )

        seasons_html.append(
            f"""
            <div class="season-block">
              <div class="season-banner">
                <h2>SEASON {season['season']} · {esc(season['semester'])}</h2>
                <span>2022 개정 초등학교 4학년 과학</span>
              </div>
              {"".join(units_html)}
            </div>
            """
        )

    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>교과서 코믹스 34권 서재 | 초등 4학년 과학 탐험대</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@700&family=Jua&family=Noto+Sans+KR:wght@400;600;700;900&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; color: #f6ede0;
    font-family: "Noto Sans KR", "Malgun Gothic", sans-serif;
    background:
      radial-gradient(ellipse at 50% 0%, rgba(255, 224, 165, 0.14), transparent 55%),
      linear-gradient(180deg, #2b1e15 0%, #19110c 100%);
    min-height: 100vh;
  }}
  .hero {{
    max-width: 1280px; margin: 0 auto; padding: 34px 28px 22px;
    display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; flex-wrap: wrap;
    border-bottom: 1px solid rgba(230, 190, 106, 0.25);
  }}
  .hero-badge {{
    display: inline-block; font-family: "Jua", sans-serif;
    background: linear-gradient(135deg, #ffe08a, #d4a144); color: #1b130b;
    padding: 5px 14px; border-radius: 999px; font-size: 13.5px; margin-bottom: 10px;
  }}
  .hero h1 {{
    font-family: "Jua", sans-serif; font-weight: 400; margin: 0;
    font-size: clamp(28px, 3vw, 42px); color: #fffdf7;
  }}
  .hero p {{ margin: 6px 0 0; color: rgba(246, 237, 224, 0.78); font-size: 15px; }}
  .stats {{ display: flex; gap: 12px; flex-wrap: wrap; }}
  .stat-pill {{
    background: rgba(255, 248, 236, 0.08); border: 1px solid rgba(230, 190, 106, 0.35);
    border-radius: 14px; padding: 10px 16px; text-align: center; min-width: 112px;
  }}
  .stat-pill strong {{ display: block; font-family: "Jua", sans-serif; font-size: 24px; color: #ffe08a; }}
  .stat-pill span {{ font-size: 12px; color: rgba(246, 237, 224, 0.78); font-weight: 700; }}

  .container {{ max-width: 1280px; margin: 0 auto; padding: 26px 28px 60px; }}
  .season-block {{ margin-bottom: 44px; }}
  .season-banner {{
    display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 10px;
    margin-bottom: 20px; padding-bottom: 8px; border-bottom: 2px solid rgba(230, 190, 106, 0.38);
  }}
  .season-banner h2 {{ font-family: "Jua", sans-serif; font-weight: 400; margin: 0; font-size: 26px; color: #ffe08a; }}
  .season-banner span {{ font-size: 13px; color: rgba(246, 237, 224, 0.68); font-weight: 700; }}

  .unit-shelf {{ margin-bottom: 34px; }}
  .unit-header {{ display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }}
  .domain-chip {{
    font-size: 11.5px; font-weight: 800; padding: 4px 10px; border-radius: 999px;
    border: 1.5px solid; color: #fff;
  }}
  .unit-header h3 {{ margin: 0; font-size: 19px; font-weight: 900; color: #fff9ed; }}

  .shelf-row {{
    display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 18px;
    padding: 0 10px;
  }}
  .wood-plank {{
    height: 18px; margin-top: 12px; border-radius: 6px;
    background: linear-gradient(180deg, #6e4a2e 0%, #4d311c 55%, #2f1d10 100%);
    box-shadow: 0 12px 22px rgba(0,0,0,0.55), inset 0 2px 1px rgba(255,220,175,0.22);
  }}

  .book-card {{
    position: relative; display: flex; flex-direction: column; justify-content: space-between;
    min-height: 270px; padding: 14px 14px 14px 22px; border-radius: 6px 12px 12px 6px;
    background: linear-gradient(155deg, var(--spine), #111829);
    border: 1.5px solid rgba(230, 190, 106, 0.35);
    color: #fff; text-decoration: none;
    box-shadow: 0 12px 24px rgba(0,0,0,0.45);
    transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.22s ease, border-color 0.22s ease;
  }}
  .book-card.ready {{
    border: 2px solid #ffe08a; cursor: pointer;
    box-shadow: 0 14px 28px rgba(0,0,0,0.52), 0 0 22px rgba(255, 224, 138, 0.16);
  }}
  .book-card.ready:hover {{
    transform: translateY(-8px) scale(1.02);
    box-shadow: 0 22px 38px rgba(0,0,0,0.65), 0 0 30px rgba(255, 224, 138, 0.32);
  }}
  .book-card.planned {{ opacity: 0.62; }}
  .book-card.draft {{ opacity: 0.88; border-style: dashed; border-color: #9ed9fa; }}

  .book-spine-edge {{
    position: absolute; left: 0; top: 0; bottom: 0; width: 12px; border-radius: 6px 0 0 6px;
    background: linear-gradient(90deg, rgba(0,0,0,0.45), rgba(255,255,255,0.16), rgba(0,0,0,0.35));
  }}
  .book-top {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 10px; }}
  .vol-pill {{ font-weight: 900; font-size: 12px; color: var(--accent); letter-spacing: 0.06em; }}
  .state-pill {{ font-size: 10.5px; font-weight: 800; padding: 3px 8px; border-radius: 999px; background: rgba(255,255,255,0.12); }}
  .state-pill.ready {{ background: #ffe08a; color: #1b130b; }}
  .state-pill.draft {{ background: #38bdf8; color: #0c1f2c; }}

  .book-cover-img {{
    width: 100%; aspect-ratio: 4 / 3; border-radius: 8px; overflow: hidden;
    border: 2px solid rgba(255, 224, 138, 0.7); margin-bottom: 10px;
  }}
  .book-cover-img img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}

  .book-placeholder {{
    flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
    background: rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 10px;
    border: 1px dashed rgba(255,255,255,0.16); color: rgba(255,255,255,0.55); gap: 6px;
  }}
  .book-placeholder span {{ font-size: 28px; }}
  .book-title {{
    font-family: "Jua", "Noto Sans KR", sans-serif; font-weight: 400;
    font-size: 17px; line-height: 1.32; color: #fffef9;
  }}
  .book-bottom {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-top: 10px; }}
  .vid-pill {{
    font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 999px;
    background: rgba(16, 132, 181, 0.35); border: 1px solid #82dcff; color: #d8f4ff;
  }}
  .mini-link {{
    font-family: inherit; font-size: 11px; font-weight: 800; color: #ffe08a;
    border: 1px solid rgba(255,224,138,0.28); cursor: pointer;
    padding: 3px 8px; border-radius: 6px; background: rgba(255,255,255,0.1);
  }}
  .mini-link:hover {{ background: rgba(255,224,138,0.22); }}

  @media (max-width: 640px) {{
    .hero {{ padding: 20px 14px 16px; gap: 14px; }}
    .hero h1 {{ font-size: 24px; }}
    .hero p {{ font-size: 13px; }}
    .stats {{ width: 100%; display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
    .stat-pill {{ min-width: 0; padding: 8px 6px; }}
    .stat-pill strong {{ font-size: 18px; }}
    .stat-pill span {{ font-size: 10.5px; }}
    .container {{ padding: 18px 12px 44px; }}
    .shelf-row {{ grid-template-columns: 1fr; padding: 0 2px; gap: 14px; }}
    .book-title {{ font-size: 16px; }}
  }}
</style>
</head>
<body>
  <header class="hero">
    <div>
      <span class="hero-badge">2022 개정 초등 4학년 과학 · 대규모 인터랙티브 시리즈</span>
      <h1>📚 교과서 코믹스 34권 디지털 서재</h1>
      <p>책을 클릭하면 3D 양장 그림책 · 살아 움직이는 애니메이션 컷 · 인터랙티브 문해력 퀴즈가 바로 열립니다.</p>
    </div>
    <div class="stats">
      <div class="stat-pill"><strong>{completed_eps} / {total_eps}</strong><span>완성된 전자책</span></div>
      <div class="stat-pill"><strong>{total_videos}편</strong><span>살아 움직이는 컷</span></div>
      <div class="stat-pill"><strong>8+1단원</strong><span>4학년 전 범위</span></div>
    </div>
  </header>
  <main class="container">
    {"".join(seasons_html)}
  </main>
</body>
</html>
"""
    out = root_dir / "library.html"
    out.write_text(doc, encoding="utf-8")
    print(f"Built 34-volume Bookshelf Hub -> {out} ({completed_eps}/{total_eps} ready, {total_videos} videos)")


if __name__ == "__main__":
    main()
