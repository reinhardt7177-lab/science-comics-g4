"""Build the Mumu Learning Comics Library Hub (`d:\\교과서 코믹스\\library.html` & `index.html`).

Unifies all grade & subject bookshelves into a single warm wooden hardcover library:
- 4학년 · 과학 (34-volume interactive 3D flipbook e-books + live AI video cuts + A4 print)
- 4학년 · 수학 (12-volume NotebookLM Studio Comics, 72 full-color pages + built-in reader + PDF)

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
    "수학 1학기": ("#134e4a", "#ffe08a"),
    "수학 2학기": ("#1e3a5f", "#7dd3fc"),
}


def build_science_shelf(root_dir: Path, curriculum: dict[str, Any]) -> tuple[str, int, int, int]:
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

                is_ready = ebook_file.exists()
                has_script = (ep_dir / "episode.json").exists()
                if is_ready:
                    completed_eps += 1
                    total_videos += vid_count

                ep_num = ep["id"].split("_")[-1]
                search_key = f"4학년 과학 {season['semester']} {unit['unit_title']} {unit['domain']} {ep['id']} {ep['title']}".lower()
                if is_ready:
                    href = f"episodes/{slug}/ebook/index.html"
                    cover_block = (
                        f'<div class="book-cover-img"><img src="episodes/{esc(slug)}/ebook/assets/cover_art.png" alt="{esc(ep["title"])}" loading="lazy" /></div>'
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
                        <a class="book-card ready" href="{esc(href)}" data-grade="4" data-subject="science" data-search="{esc(search_key)}" style="--spine:{bg_col}; --accent:{accent_col};">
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
                        <div class="book-card {state_cls}" data-grade="4" data-subject="science" data-search="{esc(search_key)}" style="--spine:{bg_col}; --accent:{accent_col};">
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
                <section class="unit-shelf" data-grade="4" data-subject="science">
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
            <div class="season-block" data-grade="4" data-subject="science">
              <div class="season-banner">
                <h2>🔬 4학년 · {esc(season['semester'])} 과학</h2>
                <span>3D 양장 전자책 + AI 영상 · 2022 개정 초등학교 4학년 과학</span>
              </div>
              {"".join(units_html)}
            </div>
            """
        )

    return "".join(seasons_html), completed_eps, total_eps, total_videos


def build_math_shelf(root_dir: Path) -> tuple[str, int, int, list[dict[str, Any]]]:
    math_dir = root_dir / "math_g4"
    curriculum_path = math_dir / "docs" / "curriculum_g4_math.json"
    meta_path = math_dir / "docs" / "notebooklm_sources.json"
    if not curriculum_path.exists():
        return "", 0, 0, []

    curriculum = json.loads(curriculum_path.read_text(encoding="utf-8"))
    meta_units: dict[str, dict[str, Any]] = {}
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for u in meta.get("units", []):
            meta_units[u["id"]] = u

    total_books = 0
    completed_books = 0
    reader_books: list[dict[str, Any]] = []
    seasons_html: list[str] = []

    for season in curriculum.get("seasons", []):
        s_num = season["season"]
        sem = season["semester"]
        domain_label = f"수학 {s_num}학기"
        bg_col, accent_col = DOMAIN_COLORS[domain_label]
        cards_html: list[str] = []

        for idx, unit in enumerate(season.get("units", []), start=1):
            total_books += 1
            uid = unit["id"]
            slug = unit["slug"]
            m = meta_units.get(uid, {})
            comic_dir = math_dir / "comics" / slug
            pages = sorted(comic_dir.glob("page_*.jpg")) if comic_dir.exists() else []
            page_count = len(pages)
            pdf_file = comic_dir / f"{slug}.pdf"
            is_ready = page_count > 0
            if is_ready:
                completed_books += 1

            comic_title = m.get("comic_title") or unit["title"]
            qa_status = m.get("status", "completed")
            qa_is_pass = qa_status == "completed_qa_pass"
            qa_badge = "QA 통과" if qa_is_pass else ("수정 반영" if qa_status == "completed_revised" else "완간")
            unit_label = f"{s_num}학기 {idx}단원"
            search_key = f"4학년 수학 {sem} {unit_label} {unit['title']} {comic_title} {unit.get('summary', '')} {uid}".lower()

            v2_book_file = math_dir / "books" / slug / "index.html"
            v2_ep_pages = sorted((math_dir / "engine" / "units" / slug / "comics").glob("ep*/page_*.jpg")) if (math_dir / "engine" / "units" / slug / "comics").exists() else []
            if v2_book_file.exists() and v2_ep_pages:
                v2_count = len(v2_ep_pages)
                v2_thumb = f"math_g4/engine/units/{slug}/comics/ep01/page_01.jpg"
                v2_href = f"math_g4/books/{slug}/index.html"
                v2_exam_href = f"math_g4/books/{slug}/index.html?view=exam"
                cards_html.append(
                    f"""
                    <a class="book-card ready" href="{esc(v2_href)}" data-grade="4" data-subject="math" data-search="{esc(search_key)} 단행본 70쪽 연재 평가 황금트로피" style="--spine:#0f5132; --accent:#ffe08a;">
                      <div class="book-spine-edge"></div>
                      <div class="book-top">
                        <span class="vol-pill">4-{s_num} · {idx:02d} ★ v2</span>
                        <span class="state-pill ready">연재 단행본</span>
                      </div>
                      <div class="book-cover-img"><img src="{esc(v2_thumb)}" alt="{esc(unit['title'])}" loading="lazy" /></div>
                      <div class="book-title">{idx}. {esc(unit['title'])}</div>
                      <div class="book-sub">사라진 황금 트로피와 54,321번째 관중의 비밀</div>
                      <div class="book-bottom">
                        <span class="vid-pill math-pill">📚 6화 {v2_count}쪽</span>
                        <button type="button" class="mini-link" onclick="event.preventDefault();event.stopPropagation();window.location.href='{esc(v2_exam_href)}'">📝 평가</button>
                      </div>
                    </a>
                    """
                )
            elif is_ready:
                page_urls = [f"math_g4/comics/{slug}/{p.name}" for p in pages]
                pdf_url = f"math_g4/comics/{slug}/{slug}.pdf" if pdf_file.exists() else ""
                reader_books.append(
                    {
                        "id": uid,
                        "mumuId": unit.get("mumu_id", ""),
                        "grade": "4학년",
                        "semester": sem,
                        "unitNo": f"{idx:02d}",
                        "title": unit["title"],
                        "comicTitle": comic_title,
                        "summary": unit.get("summary", ""),
                        "pages": page_urls,
                        "pdfUrl": pdf_url,
                        "qaBadge": qa_badge,
                    }
                )
                pdf_btn = (
                    f'<button type="button" class="mini-link" onclick="event.preventDefault();event.stopPropagation();window.open(\'{esc(pdf_url)}\',\'_blank\',\'noopener\')">🖨️ PDF</button>'
                    if pdf_url
                    else ""
                )
                cards_html.append(
                    f"""
                    <button type="button" class="book-card ready math-card" onclick="openMathReader('{esc(uid)}')" data-grade="4" data-subject="math" data-search="{esc(search_key)}" style="--spine:{bg_col}; --accent:{accent_col};">
                      <div class="book-spine-edge"></div>
                      <div class="book-top">
                        <span class="vol-pill">4-{s_num} · {idx:02d}</span>
                        <span class="state-pill math-ready">{esc(qa_badge)}</span>
                      </div>
                      <div class="book-cover-img math-cover"><img src="math_g4/comics/{esc(slug)}/page_01.jpg" alt="{esc(unit['title'])}" loading="lazy" /></div>
                      <div class="book-title">{idx}. {esc(unit['title'])}</div>
                      <div class="book-sub">{esc(comic_title)}</div>
                      <div class="book-bottom">
                        <span class="vid-pill math-pill">📘 {page_count}페이지</span>
                        {pdf_btn}
                      </div>
                    </button>
                    """
                )

        seasons_html.append(
            f"""
            <div class="season-block" data-grade="4" data-subject="math">
              <div class="season-banner math-banner">
                <h2>🔢 4학년 · {esc(sem)} 수학</h2>
                <span>NotebookLM Studio 코믹스 · 하루·서윤·코미 풀컬러 6p · PDF 지원</span>
              </div>
              <section class="unit-shelf" data-grade="4" data-subject="math">
                <div class="unit-header">
                  <span class="domain-chip" style="background:{bg_col}; border-color:{accent_col};">NotebookLM 코믹스</span>
                  <h3>{esc(sem)} 전 단원 (6권)</h3>
                </div>
                <div class="shelf-row math-row">{"".join(cards_html)}</div>
                <div class="wood-plank"></div>
              </section>
            </div>
            """
        )

    return "".join(seasons_html), completed_books, total_books, reader_books


def main() -> None:
    root_dir = Path(__file__).resolve().parent.parent
    sci_curriculum = json.loads((root_dir / "docs" / "curriculum_g4_sci.json").read_text(encoding="utf-8"))

    sci_html, sci_done, sci_total, sci_videos = build_science_shelf(root_dir, sci_curriculum)
    math_html, math_done, math_total, reader_books = build_math_shelf(root_dir)

    total_done = sci_done + math_done
    total_all = sci_total + math_total
    reader_json = json.dumps(reader_books, ensure_ascii=False)

    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>무무 학습만화 서재 | 학년·과목별 교과서 코믹스</title>
<meta property="og:title" content="무무 학습만화 서재 | 학년·과목별 교과서 코믹스" />
<meta property="og:description" content="2022 개정 초등 4학년 과학 34권(3D 전자책·AI 영상) & 수학 12권(NotebookLM 코믹스)을 학년·과목 책장에서 바로 만나보세요." />
<meta property="og:image" content="https://comics.mumuworld.com/og-cover.webp" />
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
    max-width: 1280px; margin: 0 auto; padding: 34px 28px 20px;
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
    font-size: clamp(28px, 3.2vw, 44px); color: #fffdf7;
  }}
  .hero p {{ margin: 6px 0 0; color: rgba(246, 237, 224, 0.8); font-size: 15px; line-height: 1.45; }}
  .stats {{ display: flex; gap: 12px; flex-wrap: wrap; }}
  .stat-pill {{
    background: rgba(255, 248, 236, 0.08); border: 1px solid rgba(230, 190, 106, 0.35);
    border-radius: 14px; padding: 10px 16px; text-align: center; min-width: 112px;
  }}
  .stat-pill strong {{ display: block; font-family: "Jua", sans-serif; font-size: 24px; color: #ffe08a; }}
  .stat-pill span {{ font-size: 12px; color: rgba(246, 237, 224, 0.78); font-weight: 700; }}

  /* 학년 · 과목 책장 내비게이션 바 */
  .shelf-nav-wrap {{
    position: sticky; top: 0; z-index: 40;
    background: rgba(27, 19, 13, 0.92);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(230, 190, 106, 0.28);
  }}
  .shelf-nav {{
    max-width: 1280px; margin: 0 auto; padding: 12px 28px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }}
  .filter-groups {{ display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }}
  .filter-group {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
  .group-label {{
    font-size: 11.5px; font-weight: 800; color: rgba(255, 224, 138, 0.85);
    letter-spacing: 0.04em; margin-right: 2px;
  }}
  .chip {{
    font-family: inherit; font-size: 13px; font-weight: 800;
    padding: 7px 14px; border-radius: 999px; cursor: pointer;
    border: 1.5px solid rgba(230, 190, 106, 0.35);
    background: rgba(255, 248, 236, 0.06); color: #f6ede0;
    transition: all 0.16s ease;
  }}
  .chip:hover {{ border-color: #ffe08a; background: rgba(255, 224, 138, 0.14); }}
  .chip.active {{
    background: linear-gradient(135deg, #ffe08a, #d4a144);
    color: #1b130b; border-color: #ffe08a;
  }}
  .chip.sci.active {{
    background: linear-gradient(135deg, #7be0ff, #1d7ca6);
    color: #062130; border-color: #8ce4ff;
  }}
  .chip.math.active {{
    background: linear-gradient(135deg, #86efac, #16a34a);
    color: #052e16; border-color: #86efac;
  }}
  .search-box {{
    display: flex; align-items: center; gap: 8px;
    background: rgba(255, 248, 236, 0.08);
    border: 1.5px solid rgba(230, 190, 106, 0.35);
    border-radius: 999px; padding: 6px 14px; min-width: 220px;
  }}
  .search-box input {{
    width: 100%; background: transparent; border: none; outline: none;
    color: #fffdf7; font-family: inherit; font-size: 13.5px;
  }}
  .search-box input::placeholder {{ color: rgba(246, 237, 224, 0.55); }}

  /* 학년·과목 바로가기 책장 카드 */
  .shelf-directory {{
    max-width: 1280px; margin: 22px auto 0; padding: 0 28px;
    display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 16px;
  }}
  .dir-card {{
    text-align: left; font-family: inherit; cursor: pointer;
    display: flex; align-items: center; justify-content: space-between; gap: 14px;
    padding: 16px 20px; border-radius: 16px;
    border: 1.5px solid rgba(230, 190, 106, 0.38);
    background: linear-gradient(135deg, rgba(255,248,236,0.08), rgba(20,14,10,0.45));
    color: #fffdf7; transition: transform 0.18s ease, border-color 0.18s ease;
  }}
  .dir-card:hover {{ transform: translateY(-3px); border-color: #ffe08a; }}
  .dir-card.sci {{ background: linear-gradient(135deg, rgba(31,58,104,0.85), rgba(17,24,41,0.92)); border-color: rgba(123,224,255,0.45); }}
  .dir-card.math {{ background: linear-gradient(135deg, rgba(19,78,74,0.85), rgba(12,35,34,0.92)); border-color: rgba(134,239,172,0.45); }}
  .dir-card.soon {{ opacity: 0.58; cursor: default; }}
  .dir-card.soon:hover {{ transform: none; }}
  .dir-icon {{ font-size: 32px; line-height: 1; }}
  .dir-text strong {{ display: block; font-family: "Jua", sans-serif; font-weight: 400; font-size: 20px; }}
  .dir-text small {{ color: rgba(246,237,224,0.78); font-size: 12.5px; }}
  .dir-count {{ font-family: "Jua", sans-serif; font-size: 18px; color: #ffe08a; white-space: nowrap; }}

  .container {{ max-width: 1280px; margin: 0 auto; padding: 26px 28px 64px; }}
  .empty-state {{
    display: none; text-align: center; padding: 56px 20px;
    border: 1.5px dashed rgba(230,190,106,0.35); border-radius: 18px; color: rgba(246,237,224,0.8);
  }}
  .season-block {{ margin-bottom: 46px; }}
  .season-banner {{
    display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 10px;
    margin-bottom: 20px; padding-bottom: 8px; border-bottom: 2px solid rgba(230, 190, 106, 0.38);
  }}
  .season-banner.math-banner {{ border-bottom-color: rgba(134, 239, 172, 0.48); }}
  .season-banner h2 {{ font-family: "Jua", sans-serif; font-weight: 400; margin: 0; font-size: 26px; color: #ffe08a; }}
  .season-banner.math-banner h2 {{ color: #a7f3d0; }}
  .season-banner span {{ font-size: 13px; color: rgba(246, 237, 224, 0.72); font-weight: 700; }}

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
  .shelf-row.math-row {{ grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }}
  .wood-plank {{
    height: 18px; margin-top: 12px; border-radius: 6px;
    background: linear-gradient(180deg, #6e4a2e 0%, #4d311c 55%, #2f1d10 100%);
    box-shadow: 0 12px 22px rgba(0,0,0,0.55), inset 0 2px 1px rgba(255,220,175,0.22);
  }}

  .book-card {{
    position: relative; display: flex; flex-direction: column; justify-content: space-between;
    text-align: left; font-family: inherit;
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
  .book-card.ready.math-card {{
    border-color: rgba(134, 239, 172, 0.8);
    box-shadow: 0 14px 28px rgba(0,0,0,0.52), 0 0 22px rgba(134, 239, 172, 0.14);
  }}
  .book-card.ready:hover {{
    transform: translateY(-8px) scale(1.02);
    box-shadow: 0 22px 38px rgba(0,0,0,0.65), 0 0 30px rgba(255, 224, 138, 0.32);
  }}
  .book-card.ready.math-card:hover {{
    box-shadow: 0 22px 38px rgba(0,0,0,0.65), 0 0 30px rgba(134, 239, 172, 0.28);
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
  .state-pill.math-ready {{ background: #86efac; color: #052e16; }}
  .state-pill.draft {{ background: #38bdf8; color: #0c1f2c; }}

  .book-cover-img {{
    width: 100%; aspect-ratio: 4 / 3; border-radius: 8px; overflow: hidden;
    border: 2px solid rgba(255, 224, 138, 0.7); margin-bottom: 10px;
  }}
  .book-cover-img.math-cover {{ aspect-ratio: 16 / 9; border-color: rgba(134, 239, 172, 0.72); }}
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
  .book-sub {{
    font-size: 12.5px; color: rgba(246, 237, 224, 0.76); margin-top: 4px; line-height: 1.35;
  }}
  .book-bottom {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-top: 10px; }}
  .vid-pill {{
    font-size: 11px; font-weight: 800; padding: 3px 9px; border-radius: 999px;
    background: rgba(16, 132, 181, 0.35); border: 1px solid #82dcff; color: #d8f4ff;
  }}
  .vid-pill.math-pill {{
    background: rgba(22, 163, 74, 0.28); border-color: #86efac; color: #dcfce7;
  }}
  .mini-link {{
    font-family: inherit; font-size: 11px; font-weight: 800; color: #ffe08a;
    border: 1px solid rgba(255,224,138,0.28); cursor: pointer;
    padding: 3px 8px; border-radius: 6px; background: rgba(255,255,255,0.1);
  }}
  .mini-link:hover {{ background: rgba(255,224,138,0.22); }}

  /* 풀스크린 수학 코믹 뷰어 모달 */
  .reader-modal {{
    position: fixed; inset: 0; z-index: 120;
    background: rgba(15, 10, 7, 0.96);
    display: none; flex-direction: column; padding: 14px 18px 18px;
  }}
  .reader-modal.open {{ display: flex; }}
  .reader-top {{
    max-width: 1360px; width: 100%; margin: 0 auto 10px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  }}
  .reader-title-wrap strong {{
    display: block; font-family: "Jua", sans-serif; font-weight: 400; font-size: 20px; color: #ffe08a;
  }}
  .reader-title-wrap span {{ font-size: 12.5px; color: rgba(246,237,224,0.78); }}
  .reader-actions {{ display: flex; gap: 8px; align-items: center; }}
  .r-btn {{
    font-family: inherit; font-size: 13px; font-weight: 800;
    padding: 8px 14px; border-radius: 10px; cursor: pointer; text-decoration: none;
    border: 1px solid rgba(255,224,138,0.35); background: rgba(255,248,236,0.1); color: #fffdf7;
  }}
  .r-btn.primary {{ background: linear-gradient(135deg, #ffe08a, #d4a144); color: #1b130b; border-color: #ffe08a; }}
  .reader-stage {{
    position: relative; flex: 1; min-height: 0; width: 100%; max-width: 1360px; margin: 0 auto;
    display: flex; align-items: center; justify-content: center; touch-action: pan-y;
  }}
  .reader-stage img {{
    max-width: 100%; max-height: 76vh; border-radius: 12px;
    box-shadow: 0 22px 60px rgba(0,0,0,0.72); border: 2px solid rgba(255,224,138,0.38);
  }}
  .r-nav {{
    position: absolute; top: 50%; transform: translateY(-50%);
    width: 48px; height: 48px; border-radius: 50%;
    border: 1.5px solid rgba(255,224,138,0.5); background: rgba(25,17,12,0.82);
    color: #ffe08a; font-size: 26px; cursor: pointer; display: flex; align-items: center; justify-content: center;
  }}
  .r-nav.prev {{ left: 8px; }}
  .r-nav.next {{ right: 8px; }}
  .r-nav:disabled {{ opacity: 0.3; cursor: not-allowed; }}
  .reader-foot {{
    margin: 10px auto 0; max-width: 1360px; width: 100%;
    display: flex; align-items: center; justify-content: center; gap: 10px; flex-wrap: wrap;
  }}
  .dot-btn {{
    width: 30px; height: 30px; border-radius: 50%; border: 1px solid rgba(255,224,138,0.35);
    background: rgba(255,248,236,0.08); color: #f6ede0; font-weight: 800; font-size: 12px; cursor: pointer;
  }}
  .dot-btn.active {{ background: #ffe08a; color: #1b130b; border-color: #ffe08a; }}
  .pager-label {{ font-size: 13px; font-weight: 700; color: rgba(246,237,224,0.82); margin-left: 6px; }}

  .hidden {{ display: none !important; }}

  @media (max-width: 640px) {{
    .hero {{ padding: 20px 14px 16px; gap: 14px; }}
    .hero h1 {{ font-size: 24px; }}
    .hero p {{ font-size: 13px; }}
    .stats {{ width: 100%; display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }}
    .stat-pill {{ min-width: 0; padding: 8px 6px; }}
    .stat-pill strong {{ font-size: 18px; }}
    .stat-pill span {{ font-size: 10.5px; }}
    .shelf-nav {{ padding: 10px 14px; gap: 8px; }}
    .search-box {{ width: 100%; min-width: 0; }}
    .shelf-directory {{ padding: 0 14px; margin-top: 14px; gap: 10px; }}
    .dir-card {{ padding: 12px 14px; }}
    .container {{ padding: 18px 12px 44px; }}
    .shelf-row, .shelf-row.math-row {{ grid-template-columns: 1fr; padding: 0 2px; gap: 14px; }}
    .book-title {{ font-size: 16px; }}
    .r-nav {{ width: 38px; height: 38px; font-size: 22px; }}
  }}
</style>
</head>
<body>
  <header class="hero">
    <div>
      <span class="hero-badge">2022 개정 초등 교과서 코믹스 · 학년·과목 통합 디지털 서재</span>
      <h1>📚 무무 학습만화 서재</h1>
      <p>학년과 과목 책장을 골라 3D 양장 그림책 · 살아 움직이는 애니메이션 컷 · NotebookLM 풀컬러 학습만화를 바로 열어보세요.</p>
    </div>
    <div class="stats">
      <div class="stat-pill"><strong>{total_done} / {total_all}</strong><span>완성된 학습만화</span></div>
      <div class="stat-pill"><strong>{sci_videos}편</strong><span>살아 움직이는 컷</span></div>
      <div class="stat-pill"><strong>4학년</strong><span>과학 · 수학 수록</span></div>
    </div>
  </header>

  <nav class="shelf-nav-wrap" aria-label="학년 및 과목 책장 필터">
    <div class="shelf-nav">
      <div class="filter-groups">
        <div class="filter-group" id="gradeFilters">
          <span class="group-label">학년</span>
          <button type="button" class="chip active" data-grade-btn="all" onclick="setGrade('all')">전체</button>
          <button type="button" class="chip" data-grade-btn="4" onclick="setGrade('4')">4학년</button>
        </div>
        <div class="filter-group" id="subjectFilters">
          <span class="group-label">과목</span>
          <button type="button" class="chip active" data-subject-btn="all" onclick="setSubject('all')">전체</button>
          <button type="button" class="chip sci" data-subject-btn="science" onclick="setSubject('science')">🔬 과학 ({sci_done}/{sci_total})</button>
          <button type="button" class="chip math" data-subject-btn="math" onclick="setSubject('math')">🔢 수학 ({math_done}/{math_total})</button>
        </div>
      </div>
      <label class="search-box">
        <span>🔎</span>
        <input type="search" id="searchInput" placeholder="단원명·제목 검색 (예: 자석, 큰 수, 분수)" oninput="applyFilters()" />
      </label>
    </div>
  </nav>

  <section class="shelf-directory" aria-label="학년·과목 책장 바로가기">
    <button type="button" class="dir-card sci" onclick="jumpShelf('4', 'science')">
      <span class="dir-icon">🔬</span>
      <div class="dir-text">
        <strong>4학년 · 과학 책장</strong>
        <small>3D 양장 전자책 · AI 라이브 영상 · 문해력 퀴즈</small>
      </div>
      <span class="dir-count">{sci_done}/{sci_total}권</span>
    </button>
    <button type="button" class="dir-card math" onclick="jumpShelf('4', 'math')">
      <span class="dir-icon">🔢</span>
      <div class="dir-text">
        <strong>4학년 · 수학 책장</strong>
        <small>NotebookLM 풀컬러 코믹스 · 72p 완간 · PDF</small>
      </div>
      <span class="dir-count">{math_done}/{math_total}권</span>
    </button>
  </section>

  <main class="container" id="shelfRoot">
    <div class="empty-state" id="emptyState">
      <p style="font-size:18px;font-weight:800;margin:0 0 8px;">조건에 맞는 학습만화가 없어요.</p>
      <p style="margin:0 0 14px;">학년·과목 필터나 검색어를 초기화해 보세요.</p>
      <button type="button" class="chip active" onclick="resetFilters()">전체 책장 보기</button>
    </div>
    {math_html}
    {sci_html}
  </main>

  <!-- 풀스크린 수학 코믹 뷰어 -->
  <div class="reader-modal" id="mathModal" role="dialog" aria-modal="true" aria-labelledby="readerTitle">
    <div class="reader-top">
      <div class="reader-title-wrap">
        <strong id="readerTitle"></strong>
        <span id="readerSub"></span>
      </div>
      <div class="reader-actions">
        <a id="readerPdf" class="r-btn" target="_blank" rel="noopener">🖨️ PDF 열기</a>
        <button type="button" class="r-btn primary" onclick="closeMathReader()">닫기 (Esc)</button>
      </div>
    </div>
    <div class="reader-stage" id="readerStage">
      <button type="button" class="r-nav prev" id="prevBtn" onclick="stepMath(-1)" aria-label="이전 페이지">‹</button>
      <img id="readerImg" src="" alt="수학 학습만화 페이지" />
      <button type="button" class="r-nav next" id="nextBtn" onclick="stepMath(1)" aria-label="다음 페이지">›</button>
    </div>
    <div class="reader-foot" id="readerFoot"></div>
  </div>

<script>
  const MATH_BOOKS = {reader_json};
  let curGrade = 'all';
  let curSubject = 'all';
  let curBook = null;
  let curPage = 0;

  function syncUrl() {{
    const params = new URLSearchParams(window.location.search);
    if (curGrade === 'all') params.delete('grade'); else params.set('grade', curGrade);
    if (curSubject === 'all') params.delete('subject'); else params.set('subject', curSubject);
    if (!curBook) params.delete('book'); else params.set('book', curBook.id);
    const qs = params.toString();
    const nextUrl = qs ? `${{window.location.pathname}}?${{qs}}` : window.location.pathname;
    window.history.replaceState(null, '', nextUrl);
  }}

  function setGrade(g) {{
    curGrade = g;
    document.querySelectorAll('[data-grade-btn]').forEach(btn => {{
      btn.classList.toggle('active', btn.dataset.gradeBtn === g);
    }});
    applyFilters();
    syncUrl();
  }}

  function setSubject(s) {{
    curSubject = s;
    document.querySelectorAll('[data-subject-btn]').forEach(btn => {{
      btn.classList.toggle('active', btn.dataset.subjectBtn === s);
    }});
    applyFilters();
    syncUrl();
  }}

  function jumpShelf(g, s) {{
    curGrade = g;
    curSubject = s;
    document.querySelectorAll('[data-grade-btn]').forEach(btn => btn.classList.toggle('active', btn.dataset.gradeBtn === g));
    document.querySelectorAll('[data-subject-btn]').forEach(btn => btn.classList.toggle('active', btn.dataset.subjectBtn === s));
    applyFilters();
    syncUrl();
    document.getElementById('shelfRoot').scrollIntoView({{ behavior: 'smooth', block: 'start' }});
  }}

  function resetFilters() {{
    document.getElementById('searchInput').value = '';
    setGrade('all');
    setSubject('all');
  }}

  function applyFilters() {{
    const q = (document.getElementById('searchInput').value || '').trim().toLowerCase();
    let visibleCards = 0;

    document.querySelectorAll('.book-card').forEach(card => {{
      const matchGrade = curGrade === 'all' || card.dataset.grade === curGrade;
      const matchSubject = curSubject === 'all' || card.dataset.subject === curSubject;
      const matchQuery = !q || (card.dataset.search || '').includes(q);
      const show = matchGrade && matchSubject && matchQuery;
      card.classList.toggle('hidden', !show);
      if (show) visibleCards++;
    }});

    document.querySelectorAll('.unit-shelf').forEach(unit => {{
      const hasVisible = !!unit.querySelector('.book-card:not(.hidden)');
      unit.classList.toggle('hidden', !hasVisible);
    }});

    document.querySelectorAll('.season-block').forEach(season => {{
      const hasVisible = !!season.querySelector('.unit-shelf:not(.hidden)');
      season.classList.toggle('hidden', !hasVisible);
    }});

    document.getElementById('emptyState').style.display = visibleCards === 0 ? 'block' : 'none';
  }}

  function openMathReader(bookIdOrSlug) {{
    const found = MATH_BOOKS.find(b => b.id === bookIdOrSlug || b.mumuId === bookIdOrSlug);
    if (!found) return;
    curBook = found;
    curPage = 0;
    document.getElementById('readerTitle').textContent = `${{found.grade}} ${{found.semester}} · ${{parseInt(found.unitNo, 10)}}단원 ${{found.title}}`;
    document.getElementById('readerSub').textContent = `${{found.comicTitle}} (${{found.qaBadge}})`;
    const pdfEl = document.getElementById('readerPdf');
    if (found.pdfUrl) {{
      pdfEl.href = found.pdfUrl;
      pdfEl.style.display = 'inline-block';
    }} else {{
      pdfEl.style.display = 'none';
    }}
    updateMathPage();
    document.getElementById('mathModal').classList.add('open');
    document.body.style.overflow = 'hidden';
    syncUrl();
  }}

  function updateMathPage() {{
    if (!curBook) return;
    const total = curBook.pages.length;
    document.getElementById('readerImg').src = curBook.pages[curPage];
    document.getElementById('prevBtn').disabled = curPage <= 0;
    document.getElementById('nextBtn').disabled = curPage >= total - 1;
    // 다음 페이지 미리 불러오기
    if (curPage + 1 < total) {{
      const pre = new Image();
      pre.src = curBook.pages[curPage + 1];
    }}
    const dots = curBook.pages.map((_, idx) =>
      `<button type="button" class="dot-btn ${{idx === curPage ? 'active' : ''}}" onclick="goMathPage(${{idx}})">${{idx + 1}}</button>`
    ).join('');
    document.getElementById('readerFoot').innerHTML = `${{dots}}<span class="pager-label">${{curPage + 1}} / ${{total}} 페이지 (←/→ 키 · 스와이프)</span>`;
  }}

  function goMathPage(idx) {{
    if (!curBook) return;
    curPage = Math.max(0, Math.min(curBook.pages.length - 1, idx));
    updateMathPage();
  }}

  function stepMath(delta) {{ goMathPage(curPage + delta); }}

  function closeMathReader() {{
    document.getElementById('mathModal').classList.remove('open');
    document.body.style.overflow = '';
    curBook = null;
    syncUrl();
  }}

  document.addEventListener('keydown', e => {{
    if (!document.getElementById('mathModal').classList.contains('open')) return;
    if (e.key === 'ArrowRight') stepMath(1);
    else if (e.key === 'ArrowLeft') stepMath(-1);
    else if (e.key === 'Escape') closeMathReader();
  }});

  // 모바일 터치 스와이프 지원
  let touchStartX = null;
  const stage = document.getElementById('readerStage');
  stage.addEventListener('touchstart', e => {{ touchStartX = e.changedTouches[0].screenX; }}, {{ passive: true }});
  stage.addEventListener('touchend', e => {{
    if (touchStartX === null) return;
    const dx = e.changedTouches[0].screenX - touchStartX;
    if (dx < -45) stepMath(1);
    else if (dx > 45) stepMath(-1);
    touchStartX = null;
  }}, {{ passive: true }});

  // URL 파라미터 자동 적용 (무무클래스 딥링크)
  (function initFromUrl() {{
    const p = new URLSearchParams(window.location.search);
    const g = p.get('grade');
    const s = p.get('subject');
    const b = p.get('book');
    if (g) curGrade = g;
    if (s) curSubject = s;
    document.querySelectorAll('[data-grade-btn]').forEach(btn => btn.classList.toggle('active', btn.dataset.gradeBtn === curGrade));
    document.querySelectorAll('[data-subject-btn]').forEach(btn => btn.classList.toggle('active', btn.dataset.subjectBtn === curSubject));
    applyFilters();
    if (b) openMathReader(b);
  }})();
</script>
</body>
</html>
"""
    out = root_dir / "library.html"
    out.write_text(doc, encoding="utf-8")
    (root_dir / "index.html").write_text(doc, encoding="utf-8")
    print(
        f"Built Mumu Learning Comics Library -> {out} & index.html "
        f"(과학 {sci_done}/{sci_total}권 · 영상 {sci_videos}편 | 수학 {math_done}/{math_total}권)"
    )


if __name__ == "__main__":
    main()
