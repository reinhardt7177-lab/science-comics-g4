# 《교과서 코믹스》 비주얼 & 스토리 스타일 바이블

## 1. 핵심 화풍 (Art Direction — 스타일 B: 시네마틱 2D 극장판 웹툰)
- **장르**: 고예산 2D 극장판 애니메이션 스틸컷 × 최상위 시네마틱 K-웹툰 (Studio Ghibli meets Makoto Shinkai sunlit atmosphere & modern sleek Korean manhwa character design)
- **비율 & 선화**: 세련된 5등신 소년/소녀 만화 비율, 캐릭터는 깔끔하고 섬세한 2D 애니 다크브라운 선화(ultra-clean refined 2D anime lineart), 배경은 따뜻한 과슈/수채 감성의 회화적 터치(painterly gouache sunlit background with cinematic depth of field)
- **빛 & 색감**: 머리카락과 어깨 윤곽선을 감싸는 따뜻한 오후 햇살 림라이트(golden sunlit rim light), 공기 중 빛 입자(floating dust motes), 과학 원리 이펙트는 반투명 발광 리본/입자(luminous translucent energy ribbons)
- **풀블리드 구도 규칙**: 화면 상단에 인위적인 흰 띠나 수평 경계선 **절대 금지** (`seamless full-bleed edge-to-edge cinematic framing, NO horizontal band, NO split frame, NO faded top strip`). 대신 화면 상단 1/3에 자연스러운 하늘·교실 벽면 등 여유로운 공간이 오도록 카메라를 배치.
- **금지 키워드 (AI 슬롭 방지)**: `NO 3D plastic CGI, NO Pixar style, NO glossy rubber skin, NO photorealism, NO text, NO letters, NO speech bubbles, NO horizontal band, NO watermark`

## 2. Clean-Art 절대 규칙 (대규모 자동화 핵심)
> Flow 이미지 생성 프롬프트에 **항상 아래 규칙을 포함**합니다.

- **텍스트·말풍선 완전 금지**: `NO speech bubbles, NO text, NO letters, NO Korean or English captions, NO sound effects text, NO watermarks, NO comic panel borders.`
- **말풍선 안전 여백(Negative Space)**: 인물 머리 위 상단 22~28% 영역에 깨끗한 배경 여백을 남겨, `render_comic.py`가 한글 말풍선을 올려도 얼굴이 가려지지 않게 설계합니다.
- **표준 컷 비율**:
  - 본편 만화 컷 기본: `4:3` (출판형 A4 페이지 2열 배치 & 웹툰 세로 스크롤 모두에 최적화)
  - 강조 와이드/영상 직결 핵심 컷: `16:9` (웹툰 와이드 컷 + 교실 영상 16:9 첫 프레임 동시 활용)

## 3. 과학 시각화 규칙
- 보이지 않는 과학 개념(자기장, 열의 이동, 수증기 분자, 미생물)은 **빛나는 반투명 에너지 선·귀여운 미세 입자 이펙트**로 직관적으로 시각화하되, 교과서 과학 원리에 어긋나지 않게 표현합니다.

## 4. 스토리 구조 (12컷 표준 에피소드 리듬)
- **도입 (컷 1~2)**: 일상 속 호기심·사건 발생 (하루의 엉뚱한 실수 또는 질문)
- **포털 진입 (컷 3)**: 코미가 교과서 포털을 열어 과학 탐험 모드 발동
- **탐구·실험 1 (컷 4~6)**: 첫 번째 오개념 깨기 + 핵심 개념 관찰 (서윤의 꼼꼼한 비교)
- **탐구·실험 2 (컷 7~9)**: 심화 원리 시각화 (코미의 과학 스캔/확대 연출)
- **클라이맥스 해결 (컷 10~11)**: 배운 과학 원리로 일상 문제 해결!
- **마무리 & 다음 화 예고 (컷 12)**: 핵심 한 줄 정리 + 권말 문해력 3문항 퀴즈 페이지 연결

## 5. 영상 자동화(Omni 1.2 / Veo 3.1) 모션 규칙
- 12컷 중 가장 역동적인 **4~6컷**을 영상 씬으로 선정합니다.
- 모션 프롬프트는 **2D 애니메이션 톤 유지(`smooth 2D Korean anime style motion, consistent character design`)**, 카메라 움직임 1가지(예: slow zoom-in, gentle pan), 과학 이펙트 움직임 1가지만 간결하게 지시합니다.

## 6. AI 슬롭 방지 5대 검수 기준 (QA Gates)
1. **대본 Gate 1**: "우와 신기해! 과학은 정말 재미있어!" 같은 뻔한 AI 감탄사·교훈조 대사 금지. 실제 초4 오개념과 일상 사건·티키타카 기반으로 작성 후 사람 검수 필수.
2. **구도 다양성**: 동일한 정면 미디엄 샷 2컷 연속 금지. 클로즈업·과장 리액션·소품 포커스·과학 원리 단면도·와이드 샷을 교차 배치.
3. **작화 Gate 2**: 캐릭터 1명 + 테스트 1컷으로 화풍 확정 후에만 본편 진행. 손가락·소품·비율 어색한 컷은 해당 컷만 개별 재생성(Cherry-pick).
4. **한글/타이포 품질**: AI 이미지 내 텍스트 생성 완전 금지. 전용 만화 폰트 + 꼬리 말풍선 + 효과음으로 로컬 렌더러 조판.
5. **하이브리드 모션 코믹**: 전 컷 무리한 AI 영상화 금지. 핵심 원리·액션 4~5컷만 Flow I2V 적용하고, 대화 컷은 깔끔한 모션 코믹(팬/줌+말풍선)으로 조합.



## 6. 다채로운 장소 & 카메라 구도 연출 법칙 (EP07부터 영구 적용)
- **같은 배경·정면 책상 구도 연속 반복 절대 금지!**
- 한 에피소드(12컷) 안에 **최소 5~7곳 이상의 서로 다른 공간**(운동장, 옥상 빨래터, 바닷가 염전, 조리실, 공원 벤치, 집 거실, 수중/미시 판타지 포털, 하늘 전망대, 과학실 하이앵글 등)을 넘나들며 아이들이 페이지를 넘길 때마다 시각적 재미를 느끼게 연출한다.
- 매 컷 카메라 앵글(로우앵글 와이드, 하이앵글 탑뷰, 익스트림 클로즈업, 대각선 오버더숄더, 역동적 점프/쭈그림 포즈)을 의도적으로 변화시킨다.
- Flow 이미지 프롬프트 작성 시 반드시 `"COMPLETELY NEW LOCATION, CAMERA ANGLE, AND DYNAMIC POSE — DO NOT reuse the classroom background or desk layout from the reference image! Only keep character faces, hairstyles, and outfits."`를 명시한다.
