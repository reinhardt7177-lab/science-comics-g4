# 《초등 4학년 과학 교과서 코믹스》 마스터 플랜

- **대상 교육과정**: 2022 개정 초등학교 4학년 과학 (1학기 4단원 + 2학기 4단원 + 보완 1단원 = 총 34화)
- **핵심 제작 방식**:
  1. **NotebookLM**: 단원별 교과 자료 SSOT → 개념 검증 · 12컷 콘티/대사 · 권말 3문항 문해력 퀴즈(`episode.json`) 생성
  2. **Google Flow (`gflow-cli`)**: 고정 캐릭터 3인(`@Haru`, `@Seoyun`, `@Komi`) 기반 **Clean Art 만화 컷**(말풍선·텍스트 없음) 생성
  3. **로컬 자동 조판 (`pipeline/render_comic.py`)**: `episode.json` + Clean Art 컷 → **세로 웹툰 PNG + A4 인쇄용 학습만화 HTML/PDF** 자동 출력
  4. **영상 자동화 (`pipeline/build_movie_toml.py`)**: 동일 Clean Art 핵심 4~6컷 → `movie.toml` 생성 → `gflow movie run`으로 **30~45초 수업 도입·홍보 영상 MP4** 자동 렌더링

## 폴더 구조

```text
d:\교과서 코믹스\
├── docs/
│   ├── master_plan.md
│   └── curriculum_g4_sci.json
├── bible/
│   ├── style_guide.md
│   └── characters/
│       └── characters.json
├── episodes/
│   └── S1_U1_EP01_magnet/
│       ├── episode.json
│       ├── raw_panels/
│       ├── comic_out/
│       └── video_out/
└── pipeline/
    ├── render_comic.py
    ├── build_movie_toml.py
    └── prompts/
        └── episode_script_prompt.md
```
