# 📚 초등 4학년 과학 교과서 코믹스 (2022 개정)

🌐 **라이브 디지털 서재 바로가기**: https://science-comics-g4.pages.dev

2022 개정 초등학교 4학년 과학 교육과정(전 34화 로드맵)을 **시네마틱 2D 극장판 웹툰 × 3D 넘기는 하드커버 전자책 × 라이브 AI 애니메이션 × 문해력 퀴즈**로 구현한 인터랙티브 디지털 서재 프로젝트입니다.

## ✨ 현재 공개된 에피소드 (1·2·3단원 전 12권 완결! · 라이브 AI 영상 49편!)
- **1단원. 자석의 이용 (전 4권 완결)**
  - EP01: 철만 쏙쏙! 보이지 않는 자석의 손 (라이브 AI 영상 5편)
  - EP02: 가장 센 힘은 끝부분! 자석의 극 비밀 (라이브 AI 영상 4편)
  - EP03: 밀고 당기는 마법! N극과 S극 대결 (라이브 AI 영상 4편)
  - EP04: 길을 잃었어! 나침반과 생활 속 자석 발명 (라이브 AI 영상 4편)
- **2단원. 물의 상태 변화 (전 4권 완결)**
  - EP05: 얼음·물·수증기! 물방울의 3단 변신 (라이브 AI 영상 4편)
  - EP06: 냉동실 페트병 폭발 사건! 얼 때와 녹을 때 (라이브 AI 영상 4편)
  - EP07: 사라진 웅덩이의 비밀! 증발 vs 끓음 (라이브 AI 영상 4편)
  - EP08: 무인도에서 물 만들기! 응결과 물의 소중함 (라이브 AI 영상 4편)
- **3단원. 땅의 변화 (전 4권 완결!)**
  - EP09: 강물이 조각한 지구! 침식·운반·퇴적 (라이브 AI 영상 4편)
  - EP10: 부글부글 마그마 대폭발! 화산과 화성암 (라이브 AI 영상 4편)
  - EP11: 땅이 흔들린다! 지진의 원리와 안전 대피 (라이브 AI 영상 4편)
  - EP12: 위험하지만 고마운 땅! 화산·지진과 공존하기 (라이브 AI 영상 4편)

## 🛠️ 프로젝트 구조
- `index.html` / `library.html`: 34권 통합 원목 디지털 서재 허브
- `episodes/<slug>/ebook/index.html`: 풀스크린 3D 책장 넘김 전자책 (페이지 효과음·라이브 영상·문해력 퀴즈)
- `episodes/<slug>/comic_out/*_print.html`: A4 교실 인쇄용 워크북
- `pipeline/`: Python 자동 식자(`render_comic.py`), 전자책 빌더(`build_ebook.py`), 서재 빌더(`build_library.py`), 웹 배포 빌더(`build_deploy.py`)
- `docs/curriculum_g4_sci.json`: 2022 개정 초4 과학 34화 커리큘럼 마스터 데이터
- `bible/`: Style-B 화풍 가이드 & 고정 캐릭터 바이블(하루·서윤·코미)

## 🚀 Cloudflare Pages 배포
```bash
python pipeline/build_deploy.py
npx wrangler pages deploy dist --project-name science-comics-g4
```
