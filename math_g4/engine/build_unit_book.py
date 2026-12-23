"""Build a unified chapter-by-chapter Graphic Novel e-Book + Interactive Auto-Graded Assessment.

Reads an Engine v2 unit directory (e.g. `math_g4/engine/units/M1_U01_large_numbers/`)
containing `comics/ep01/page_*.jpg` .. `comics/ep06/page_*.jpg` and `assessment.json`,
and outputs a self-contained luxury HTML reader at `math_g4/books/<slug>/index.html`.

Usage:
  python math_g4/engine/build_unit_book.py M1_U01_large_numbers
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any


def esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


DEFAULT_ASSESSMENT: list[dict[str, Any]] = [
    {
        "id": 1, "part": "A", "type": "mc",
        "q": "1000이 10개 모인 수는 얼마인가요?",
        "options": ["100", "1000", "10000", "100000"],
        "answer": 2,
        "explain": "천 원짜리 10장을 교환기에서 바꾸면 초록색 만 원(10000) 지폐 1장이 됩니다. (1 뒤에 0이 4개)"
    },
    {
        "id": 2, "part": "A", "type": "mc",
        "q": "숫자 100000000(1억)에는 1 뒤에 0이 모두 몇 개 붙나요?",
        "options": ["6개", "7개", "8개", "12개"],
        "answer": 2,
        "explain": "1만은 0이 4개, 1억은 0이 8개, 1조는 0이 12개 붙습니다."
    },
    {
        "id": 3, "part": "A", "type": "mc",
        "q": "30408을 바르게 읽은 것은 어느 것인가요?",
        "options": ["삼만 영천사백영십팔", "삼만 사백팔", "삼만 사천팔", "삼십만 사백팔"],
        "answer": 1,
        "explain": "0이 있는 천의 자리와 십의 자리는 읽지 않고 건너뛰어 '삼만 사백팔'이라고 읽습니다."
    },
    {
        "id": 4, "part": "A", "type": "mc",
        "q": "1000억이 10개 모인 수를 바르게 쓴 것은?",
        "options": ["100000000", "10000000000", "1000000000000", "10000000000000"],
        "answer": 2,
        "explain": "1000억 × 10 = 1조! 1 뒤에 0이 정확히 12개(0000·0000·0000) 붙습니다."
    },
    {
        "id": 5, "part": "B", "type": "short",
        "q": "324567890을 오른쪽부터 네 자리씩 끊어 우리말로 읽어 보세요.",
        "placeholder": "예: 삼억 이천...",
        "accept": ["삼억이천사백오십육만칠천팔백구십", "3억2456만7890"],
        "answerText": "삼억 이천사백오십육만 칠천팔백구십",
        "explain": "오른쪽부터 4자리씩 끊으면 3(억) | 2456(만) | 7890(일)이 되어 한눈에 읽을 수 있어요!"
    },
    {
        "id": 6, "part": "B", "type": "short",
        "q": "규칙을 찾아 빈칸에 알맞은 수를 쓰세요.\n1억 2000만 → 2억 2000만 → [ ? ] → 4억 2000만",
        "placeholder": "예: 3억 ...",
        "accept": ["3억2000만", "삼억이천만", "320000000"],
        "answerText": "3억 2000만",
        "explain": "억의 자리 숫자만 1→2→3→4로 1씩 커지는 +1억 뛰어 세기입니다."
    },
    {
        "id": 7, "part": "B", "type": "pair_cmp",
        "q": "두 수의 크기를 비교해 알맞은 부등호를 고르세요.",
        "pairs": [
            {"left": "99999", "right": "123456", "answer": "<"},
            {"left": "485200", "right": "479900", "answer": ">"}
        ],
        "explain": "(1) 123456은 6자리, 99999는 5자리이므로 99999 < 123456. (2) 자리 수와 맨 앞(4)이 같으므로 만의 자리(8 > 7)로 비교해 485200 > 479900!"
    },
    {
        "id": 8, "part": "C", "type": "essay",
        "q": "하루가 54321을 보고 '5+4+3+2+1=15'라고 계산했어요. 하루가 잘못 생각한 이유를 쓰고, 54321을 자릿값의 합으로 나타내 보세요.",
        "model": "같은 숫자라도 놓인 자리에 따라 실제 값(자릿값)이 다릅니다. 5는 50000, 4는 4000, 3은 300, 2는 20, 1은 1이므로 다 더하면 50000 + 4000 + 300 + 20 + 1 = 54321입니다."
    },
    {
        "id": 9, "part": "C", "type": "essay",
        "q": "민지가 '3조 500억'을 35000000이라고 적었어요. 어디가 틀렸는지 설명하고 바르게 고쳐 보세요.",
        "model": "빈 네 자리 칸(만·일)과 억 칸 앞자리에 0을 채우지 않아 자릿수가 크게 줄었습니다. 조:3 | 억:0500 | 만:0000 | 일:0000이므로 바르게 쓰면 3050000000000입니다."
    }
]


def build_book(slug: str) -> None:
    root = Path(__file__).resolve().parent.parent.parent
    cfg = json.loads((root / "math_g4" / "engine" / "engine_config.json").read_text(encoding="utf-8"))
    unit_cfg = cfg["pilot_unit"]
    unit_dir = root / "math_g4" / "engine" / "units" / slug
    comics_dir = unit_dir / "comics"
    out_dir = root / "math_g4" / "books" / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    chapters: list[dict[str, Any]] = []
    pages: list[dict[str, Any]] = []
    global_idx = 0
    for ep in unit_cfg["episodes"]:
        ep_dir_name = ep["dir"]
        ep_path = comics_dir / ep_dir_name
        jpgs = sorted(ep_path.glob("page_*.jpg")) if ep_path.exists() else []
        if not jpgs:
            continue
        start_page = global_idx
        for local_idx, jpg in enumerate(jpgs, start=1):
            rel_img = f"../../engine/units/{slug}/comics/{ep_dir_name}/{jpg.name}"
            pages.append({
                "global": global_idx + 1,
                "ep": ep["ep"],
                "epTitle": ep["title"],
                "lessons": ep["lessons"],
                "local": local_idx,
                "epTotal": len(jpgs),
                "src": rel_img,
            })
            global_idx += 1
        chapters.append({
            "ep": ep["ep"],
            "title": ep["title"],
            "lessons": ep["lessons"],
            "startIdx": start_page,
            "count": len(jpgs),
            "thumb": pages[start_page]["src"],
        })

    if not pages:
        raise SystemExit(f"No episode pages found in {comics_dir}")

    # Copy canonical character portraits if needed via relative path
    char_paths = {
        "haru": "../../../bible/characters/haru_styleB.png",
        "seoyun": "../../../bible/characters/seoyun_styleB.png",
        "komi": "../../../bible/characters/komi_styleB.png",
    }

    payload = {
        "bookId": unit_cfg["id"],
        "slug": slug,
        "title": f"4-1 1단원. {unit_cfg['title']}",
        "subtitle": unit_cfg["subtitle"],
        "totalPages": len(pages),
        "chapters": chapters,
        "pages": pages,
        "assessment": DEFAULT_ASSESSMENT,
    }
    data_json = json.dumps(payload, ensure_ascii=False)

    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(payload['title'])} — {esc(payload['subtitle'])} | 무무 학습만화 단행본</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Gowun+Batang:wght@700&family=Jua&family=Noto+Sans+KR:wght@400;600;700;900&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; height: 100%; background: #140e0a; color: #f8efe2; font-family: "Noto Sans KR", "Malgun Gothic", sans-serif; }}
  .app {{ display: flex; flex-direction: column; min-height: 100vh; background: radial-gradient(ellipse at 50% 0%, rgba(255,224,138,0.12), transparent 55%), linear-gradient(180deg, #251a12 0%, #110c08 100%); }}
  .topbar {{
    position: sticky; top: 0; z-index: 50;
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    padding: 10px 18px; background: rgba(20, 14, 10, 0.94); backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(255,224,138,0.28);
  }}
  .tb-left, .tb-right {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
  .tb-title {{ font-family: "Jua", sans-serif; font-weight: 400; font-size: 18px; color: #ffe08a; }}
  .tb-sub {{ font-size: 12px; color: rgba(248,239,226,0.72); }}
  .btn {{
    font-family: inherit; font-size: 12.5px; font-weight: 800; text-decoration: none;
    padding: 7px 12px; border-radius: 999px; cursor: pointer;
    border: 1px solid rgba(255,224,138,0.38); background: rgba(255,248,236,0.08); color: #fffdf7;
  }}
  .btn:hover {{ background: rgba(255,224,138,0.2); }}
  .btn.gold {{ background: linear-gradient(135deg, #ffe08a, #d4a144); color: #1b130b; border-color: #ffe08a; }}
  .btn.green {{ background: linear-gradient(135deg, #86efac, #16a34a); color: #052e16; border-color: #86efac; }}

  /* 표지 & 목차 뷰 */
  .view {{ display: none; flex: 1; }}
  .view.active {{ display: flex; flex-direction: column; }}
  .cover-wrap {{ max-width: 1120px; width: 100%; margin: 0 auto; padding: 28px 20px 60px; }}
  .hero-card {{
    display: grid; grid-template-columns: 1.25fr 1fr; gap: 24px; align-items: center;
    padding: 26px; border-radius: 22px;
    background: linear-gradient(145deg, rgba(19,78,74,0.82), rgba(15,23,42,0.94));
    border: 2px solid rgba(255,224,138,0.65); box-shadow: 0 24px 50px rgba(0,0,0,0.55);
  }}
  .hero-card img.cover-img {{ width: 100%; aspect-ratio: 16/9; object-fit: cover; border-radius: 14px; border: 2px solid rgba(255,224,138,0.7); }}
  .hero-badge {{ display: inline-block; font-family: "Jua", sans-serif; font-size: 13px; padding: 5px 12px; border-radius: 999px; background: #ffe08a; color: #1b130b; margin-bottom: 10px; }}
  .hero-info h1 {{ font-family: "Jua", sans-serif; font-weight: 400; font-size: clamp(26px, 3vw, 36px); margin: 0 0 8px; line-height: 1.2; }}
  .hero-info p {{ margin: 0 0 14px; color: rgba(248,239,226,0.86); font-size: 14.5px; line-height: 1.5; }}
  .trio {{ display: flex; gap: 8px; margin-bottom: 16px; }}
  .trio img {{ width: 46px; height: 46px; border-radius: 50%; object-fit: cover; border: 2px solid #ffe08a; background: #fff; }}
  .hero-cta {{ display: flex; gap: 10px; flex-wrap: wrap; }}

  .toc-title {{ font-family: "Jua", sans-serif; font-weight: 400; font-size: 22px; color: #ffe08a; margin: 28px 0 14px; }}
  .toc-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; }}
  .ch-card {{
    text-align: left; font-family: inherit; cursor: pointer; color: #fff;
    background: linear-gradient(155deg, #1b2838, #101622);
    border: 1.5px solid rgba(255,224,138,0.35); border-radius: 14px; overflow: hidden;
    transition: transform 0.18s ease, border-color 0.18s ease;
  }}
  .ch-card:hover {{ transform: translateY(-4px); border-color: #ffe08a; }}
  .ch-card img {{ width: 100%; aspect-ratio: 16/9; object-fit: cover; display: block; }}
  .ch-body {{ padding: 12px 14px; }}
  .ch-meta {{ font-size: 11.5px; font-weight: 800; color: #86efac; margin-bottom: 4px; }}
  .ch-name {{ font-family: "Jua", sans-serif; font-weight: 400; font-size: 17px; line-height: 1.3; }}
  .ch-pages {{ font-size: 12px; color: rgba(248,239,226,0.7); margin-top: 4px; }}
  .ch-card.exam {{ border-color: rgba(134,239,172,0.7); background: linear-gradient(155deg, #134e4a, #0c2624); display: flex; flex-direction: column; justify-content: center; padding: 18px; min-height: 190px; }}

  /* 연속 리더 뷰 */
  .reader-stage {{
    position: relative; flex: 1; display: flex; align-items: center; justify-content: center;
    padding: 12px 54px; min-height: 0; touch-action: pan-y;
  }}
  .reader-stage img {{
    max-width: 100%; max-height: calc(100vh - 150px); border-radius: 12px;
    border: 2px solid rgba(255,224,138,0.42); box-shadow: 0 22px 60px rgba(0,0,0,0.75);
    background: #0b0907;
  }}
  .nav-arrow {{
    position: absolute; top: 50%; transform: translateY(-50%);
    width: 44px; height: 44px; border-radius: 50%;
    border: 1.5px solid rgba(255,224,138,0.5); background: rgba(20,14,10,0.86);
    color: #ffe08a; font-size: 26px; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
  }}
  .nav-arrow.prev {{ left: 8px; }}
  .nav-arrow.next {{ right: 8px; }}
  .nav-arrow:disabled {{ opacity: 0.25; cursor: not-allowed; }}
  .reader-bar {{
    padding: 10px 18px 14px; background: rgba(20,14,10,0.92);
    border-top: 1px solid rgba(255,224,138,0.22);
    display: flex; align-items: center; justify-content: center; gap: 12px; flex-wrap: wrap;
  }}
  .progress-wrap {{ flex: 1; max-width: 520px; min-width: 160px; display: flex; align-items: center; gap: 10px; }}
  .progress-wrap input[type=range] {{ flex: 1; accent-color: #ffe08a; }}
  .page-pill {{ font-size: 13px; font-weight: 800; color: #ffe08a; white-space: nowrap; }}
  .ep-pill {{ font-size: 12.5px; font-weight: 700; color: #86efac; background: rgba(22,163,74,0.22); border: 1px solid rgba(134,239,172,0.5); padding: 4px 10px; border-radius: 999px; }}

  /* 인터랙티브 평가 뷰 */
  .exam-wrap {{ max-width: 880px; width: 100%; margin: 0 auto; padding: 24px 18px 80px; }}
  .exam-head {{ text-align: center; margin-bottom: 24px; }}
  .exam-head h2 {{ font-family: "Jua", sans-serif; font-weight: 400; font-size: 30px; color: #ffe08a; margin: 0 0 6px; }}
  .score-box {{
    display: inline-flex; gap: 12px; align-items: center; padding: 10px 20px;
    border-radius: 999px; background: rgba(255,224,138,0.14); border: 1.5px solid #ffe08a;
    font-weight: 800; margin-top: 10px;
  }}
  .q-card {{
    background: rgba(30,24,19,0.92); border: 1.5px solid rgba(255,224,138,0.28);
    border-radius: 16px; padding: 18px 20px; margin-bottom: 16px;
  }}
  .q-card.correct {{ border-color: #4ade80; background: rgba(20,83,45,0.26); }}
  .q-card.wrong {{ border-color: #f87171; background: rgba(127,29,29,0.26); }}
  .q-part {{ font-size: 11px; font-weight: 800; color: #7dd3fc; letter-spacing: 0.04em; margin-bottom: 6px; }}
  .q-text {{ font-size: 16px; font-weight: 800; line-height: 1.48; white-space: pre-line; margin-bottom: 12px; }}
  .opts {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 8px; }}
  .opt-btn {{
    text-align: left; font-family: inherit; font-size: 14px; font-weight: 700;
    padding: 10px 14px; border-radius: 10px; cursor: pointer;
    border: 1.5px solid rgba(255,248,236,0.2); background: rgba(255,248,236,0.06); color: #fffdf7;
  }}
  .opt-btn:hover {{ border-color: #ffe08a; }}
  .opt-btn.picked {{ border-color: #ffe08a; background: rgba(255,224,138,0.22); }}
  .opt-btn.right {{ border-color: #4ade80; background: rgba(34,197,94,0.3); }}
  .opt-btn.bad {{ border-color: #f87171; background: rgba(239,68,68,0.28); }}
  .short-input, .essay-input {{
    width: 100%; font-family: inherit; font-size: 15px; padding: 10px 14px; border-radius: 10px;
    border: 1.5px solid rgba(255,224,138,0.35); background: #0f0b08; color: #fffdf7;
  }}
  .essay-input {{ min-height: 82px; resize: vertical; }}
  .cmp-row {{ display: flex; align-items: center; gap: 10px; margin-bottom: 8px; font-size: 16px; font-weight: 800; flex-wrap: wrap; }}
  .cmp-row select {{ font-size: 16px; font-weight: 900; padding: 6px 12px; border-radius: 8px; background: #0f0b08; color: #ffe08a; border: 1.5px solid #ffe08a; }}
  .feedback {{ display: none; margin-top: 12px; padding: 12px 14px; border-radius: 10px; background: rgba(15,23,42,0.85); border-left: 4px solid #ffe08a; font-size: 13.5px; line-height: 1.5; }}
  .feedback.show {{ display: block; }}

  @media (max-width: 720px) {{
    .hero-card {{ grid-template-columns: 1fr; padding: 18px; }}
    .reader-stage {{ padding: 8px 6px; }}
    .nav-arrow {{ width: 38px; height: 38px; font-size: 22px; }}
    .tb-title {{ font-size: 15.5px; }}
  }}
</style>
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="tb-left">
      <a class="btn" href="../../../index.html?grade=4&subject=math">← 무무 서재</a>
      <div>
        <div class="tb-title" id="tbTitle">{esc(payload['title'])}</div>
        <div class="tb-sub">{esc(payload['subtitle'])} · 총 {len(pages)}쪽 완간</div>
      </div>
    </div>
    <div class="tb-right">
      <button type="button" class="btn" onclick="showView('cover')">목차</button>
      <button type="button" class="btn gold" onclick="openReader(lastPageIdx)">이어 읽기</button>
      <button type="button" class="btn green" onclick="showView('exam')">단원 평가 (9문항)</button>
    </div>
  </header>

  <!-- 표지 & 목차 -->
  <section class="view active" id="viewCover">
    <div class="cover-wrap">
      <div class="hero-card">
        <img class="cover-img" src="{esc(pages[0]['src'])}" alt="표지" />
        <div class="hero-info">
          <span class="hero-badge">ENGINE v2 연재 단행본 · {len(chapters)}화 {len(pages)}쪽 + 단원 평가</span>
          <h1>{esc(payload['title'])}</h1>
          <p>{esc(payload['subtitle'])}<br/>무무 스타디움을 배경으로 1화부터 {len(chapters)}화까지 <strong>단 하나의 사건</strong>이 끊기지 않고 이어집니다. 하루가 성장해 마지막 황금 트로피를 지켜내는 여정을 따라가 보세요!</p>
          <div class="trio">
            <img src="{char_paths['haru']}" alt="하루" title="하루" />
            <img src="{char_paths['seoyun']}" alt="서윤" title="서윤" />
            <img src="{char_paths['komi']}" alt="코미" title="코미" />
          </div>
          <div class="hero-cta">
            <button type="button" class="btn gold" onclick="openReader(0)" style="padding:11px 22px;font-size:15px;">1쪽부터 읽기 ▶</button>
            <button type="button" class="btn green" onclick="showView('exam')" style="padding:11px 18px;font-size:15px;">단원 평가 풀기</button>
          </div>
        </div>
      </div>

      <h2 class="toc-title">📖 차시별 목차 ({len(pages)}쪽 연속 보기)</h2>
      <div class="toc-grid" id="tocGrid"></div>
    </div>
  </section>

  <!-- 72쪽 연속 리더 -->
  <section class="view" id="viewReader">
    <div class="reader-stage" id="readerStage">
      <button type="button" class="nav-arrow prev" id="prevBtn" onclick="step(-1)" aria-label="이전 쪽">‹</button>
      <img id="pageImg" src="" alt="만화 페이지" />
      <button type="button" class="nav-arrow next" id="nextBtn" onclick="step(1)" aria-label="다음 쪽">›</button>
    </div>
    <div class="reader-bar">
      <span class="ep-pill" id="epPill"></span>
      <div class="progress-wrap">
        <input type="range" id="pageSlider" min="1" max="{len(pages)}" value="1" oninput="openReader(Number(this.value) - 1)" />
        <span class="page-pill" id="pagePill"></span>
      </div>
      <button type="button" class="btn green" id="endExamBtn" style="display:none;" onclick="showView('exam')">완독! 단원 평가 풀기 ›</button>
    </div>
  </section>

  <!-- 단원 총괄 평가 (9문항) -->
  <section class="view" id="viewExam">
    <div class="exam-wrap">
      <div class="exam-head">
        <h2>📝 1단원 ‘큰 수’ 총괄 평가</h2>
        <p style="margin:0;color:rgba(248,239,226,0.8);">개념 확인 4문항 · 응용 3문항 · 서술형 오개념 탐정 2문항</p>
        <div class="score-box" id="scoreBox">아직 채점 전입니다</div>
      </div>
      <div id="examRoot"></div>
      <div style="display:flex;justify-content:center;gap:12px;margin-top:24px;flex-wrap:wrap;">
        <button type="button" class="btn gold" style="padding:12px 26px;font-size:15px;" onclick="gradeExam()">채점하기</button>
        <button type="button" class="btn" style="padding:12px 20px;font-size:15px;" onclick="resetExam()">다시 풀기</button>
        <button type="button" class="btn" style="padding:12px 20px;font-size:15px;" onclick="showView('cover')">목차로 돌아가기</button>
      </div>
    </div>
  </section>
</div>

<script>
  const BOOK = {data_json};
  const LS_KEY = 'mumu_comic_progress_' + BOOK.bookId;
  let curIdx = 0;
  let lastPageIdx = Math.min(BOOK.pages.length - 1, Math.max(0, Number(localStorage.getItem(LS_KEY) || 0)));
  const mcChoices = {{}};

  function showView(name) {{
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    document.getElementById(name === 'cover' ? 'viewCover' : name === 'reader' ? 'viewReader' : 'viewExam').classList.add('active');
    if (name === 'reader') renderPage();
    window.scrollTo(0, 0);
  }}

  function openReader(idx) {{
    curIdx = Math.max(0, Math.min(BOOK.pages.length - 1, idx));
    lastPageIdx = curIdx;
    localStorage.setItem(LS_KEY, String(curIdx));
    showView('reader');
  }}

  function renderPage() {{
    const p = BOOK.pages[curIdx];
    document.getElementById('pageImg').src = p.src;
    document.getElementById('epPill').textContent = `${{p.ep}}화 · ${{p.lessons}} (${{p.local}}/${{p.epTotal}})`;
    document.getElementById('pagePill').textContent = `${{p.global}} / ${{BOOK.totalPages}}쪽`;
    document.getElementById('pageSlider').value = p.global;
    document.getElementById('prevBtn').disabled = curIdx <= 0;
    document.getElementById('nextBtn').disabled = curIdx >= BOOK.pages.length - 1;
    document.getElementById('endExamBtn').style.display = curIdx === BOOK.pages.length - 1 ? 'inline-block' : 'none';
    if (curIdx + 1 < BOOK.pages.length) {{ const pre = new Image(); pre.src = BOOK.pages[curIdx + 1].src; }}
  }}

  function step(delta) {{ openReader(curIdx + delta); }}

  document.addEventListener('keydown', e => {{
    if (!document.getElementById('viewReader').classList.contains('active')) return;
    if (e.key === 'ArrowRight') step(1);
    else if (e.key === 'ArrowLeft') step(-1);
    else if (e.key === 'Escape') showView('cover');
  }});

  let sx = null;
  const st = document.getElementById('readerStage');
  st.addEventListener('touchstart', e => {{ sx = e.changedTouches[0].screenX; }}, {{ passive: true }});
  st.addEventListener('touchend', e => {{
    if (sx === null) return;
    const dx = e.changedTouches[0].screenX - sx;
    if (dx < -45) step(1); else if (dx > 45) step(-1);
    sx = null;
  }}, {{ passive: true }});

  // 목차 생성
  const toc = document.getElementById('tocGrid');
  toc.innerHTML = BOOK.chapters.map(ch => `
    <button type="button" class="ch-card" onclick="openReader(${{ch.startIdx}})">
      <img src="${{ch.thumb}}" alt="${{ch.title}}" loading="lazy" />
      <div class="ch-body">
        <div class="ch-meta">${{ch.ep}}화 · ${{ch.lessons}}</div>
        <div class="ch-name">${{ch.title}}</div>
        <div class="ch-pages">${{ch.startIdx + 1}}쪽 ~ ${{ch.startIdx + ch.count}}쪽 (${{ch.count}}쪽)</div>
      </div>
    </button>
  `).join('') + `
    <button type="button" class="ch-card exam" onclick="showView('exam')">
      <div class="ch-meta" style="font-size:13px;">권말 총괄 평가</div>
      <div class="ch-name" style="font-size:21px;margin:6px 0;">📝 단원 평가 9문항</div>
      <div class="ch-pages">객관식 4 · 단답 3 · 서술형 2<br/>즉시 채점 & 친절 해설!</div>
    </button>
  `;

  // 평가 문제 렌더링
  function norm(s) {{ return String(s || '').replace(/\\s+/g, '').replace(/,/g, '').trim(); }}

  function renderExam() {{
    const root = document.getElementById('examRoot');
    root.innerHTML = BOOK.assessment.map(q => {{
      const partLabel = q.part === 'A' ? 'PART A · 개념 확인' : q.part === 'B' ? 'PART B · 응용·문제 해결' : 'PART C · 서술형 오개념 탐정';
      let inner = '';
      if (q.type === 'mc') {{
        inner = `<div class="opts">${{q.options.map((opt, idx) =>
          `<button type="button" class="opt-btn" id="opt_${{q.id}}_${{idx}}" onclick="pickMc(${{q.id}}, ${{idx}})">${{['①','②','③','④'][idx]}} ${{opt}}</button>`
        ).join('')}}</div>`;
      }} else if (q.type === 'short') {{
        inner = `<input class="short-input" id="short_${{q.id}}" placeholder="${{q.placeholder || '정답을 입력하세요'}}" />`;
      }} else if (q.type === 'pair_cmp') {{
        inner = q.pairs.map((pair, idx) => `
          <div class="cmp-row">
            <span>(${{idx+1}}) ${{pair.left}}</span>
            <select id="cmp_${{q.id}}_${{idx}}"><option value="">○</option><option value=">">&gt;</option><option value="<">&lt;</option><option value="=">=</option></select>
            <span>${{pair.right}}</span>
          </div>
        `).join('');
      }} else if (q.type === 'essay') {{
        inner = `<textarea class="essay-input" id="essay_${{q.id}}" placeholder="생각을 자유롭게 적어 보세요!"></textarea>`;
      }}
      return `
        <div class="q-card" id="card_${{q.id}}">
          <div class="q-part">${{partLabel}} · ${{q.id}}번</div>
          <div class="q-text">${{q.q}}</div>
          ${{inner}}
          <div class="feedback" id="fb_${{q.id}}"></div>
        </div>
      `;
    }}).join('');
  }}

  function pickMc(qid, idx) {{
    mcChoices[qid] = idx;
    for (let i = 0; i < 4; i++) {{
      const el = document.getElementById(`opt_${{qid}}_${{i}}`);
      if (el) el.classList.toggle('picked', i === idx);
    }}
  }}

  function gradeExam() {{
    let right = 0, gradable = 0;
    BOOK.assessment.forEach(q => {{
      const card = document.getElementById(`card_${{q.id}}`);
      const fb = document.getElementById(`fb_${{q.id}}`);
      card.classList.remove('correct', 'wrong');
      if (q.type === 'mc') {{
        gradable++;
        const ok = mcChoices[q.id] === q.answer;
        if (ok) right++;
        card.classList.add(ok ? 'correct' : 'wrong');
        q.options.forEach((_, idx) => {{
          const el = document.getElementById(`opt_${{q.id}}_${{idx}}`);
          el.classList.remove('right', 'bad');
          if (idx === q.answer) el.classList.add('right');
          else if (idx === mcChoices[q.id]) el.classList.add('bad');
        }});
        fb.innerHTML = `<strong>${{ok ? '정답! 🎉' : '아쉬워요!'}}</strong> ${{q.explain}}`;
        fb.classList.add('show');
      }} else if (q.type === 'short') {{
        gradable++;
        const val = norm(document.getElementById(`short_${{q.id}}`).value);
        const ok = q.accept.some(a => norm(a) === val);
        if (ok) right++;
        card.classList.add(ok ? 'correct' : 'wrong');
        fb.innerHTML = `<strong>${{ok ? '정답! 🎉' : '정답: ' + q.answerText}}</strong><br/>${{q.explain}}`;
        fb.classList.add('show');
      }} else if (q.type === 'pair_cmp') {{
        gradable++;
        const ok = q.pairs.every((p, idx) => document.getElementById(`cmp_${{q.id}}_${{idx}}`).value === p.answer);
        if (ok) right++;
        card.classList.add(ok ? 'correct' : 'wrong');
        fb.innerHTML = `<strong>${{ok ? '모두 정답! 🎉' : '정답: (1) < , (2) >'}}</strong><br/>${{q.explain}}`;
        fb.classList.add('show');
      }} else if (q.type === 'essay') {{
        fb.innerHTML = `<strong>💡 모범 답안 (자가 확인):</strong> ${{q.model}}`;
        fb.classList.add('show');
      }}
    }});
    document.getElementById('scoreBox').textContent = `자동 채점: ${{right}} / ${{gradable}}문항 정답! (서술형 2문항 모범 답안 공개)`;
    window.scrollTo({{ top: 0, behavior: 'smooth' }});
  }}

  function resetExam() {{
    Object.keys(mcChoices).forEach(k => delete mcChoices[k]);
    renderExam();
    document.getElementById('scoreBox').textContent = '아직 채점 전입니다';
  }}

  renderExam();
  // URL 파라미터 ?view=exam or ?page=N 지원
  (function() {{
    const p = new URLSearchParams(window.location.search);
    if (p.get('view') === 'exam') showView('exam');
    else if (p.get('page')) openReader(Number(p.get('page')) - 1);
  }})();
</script>
</body>
</html>
"""
    out_file = out_dir / "index.html"
    out_file.write_text(doc, encoding="utf-8")
    print(f"Built unified unit book -> {out_file} ({len(chapters)} chapters, {len(pages)} pages, 9 assessment questions)")


if __name__ == "__main__":
    slug_arg = sys.argv[1] if len(sys.argv) > 1 else "M1_U01_large_numbers"
    build_book(slug_arg)
