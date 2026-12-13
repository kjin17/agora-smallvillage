# 씨앗함 seedbox — Gemini 그림 (2026-12-13)

운영자 결정(12-13 12:10 「들머리 포함 모두 권장안으로」): 씨앗함 초안의 임시 그림(소문 나무 그림을 작게 + 크기·색으로 단계)을 걷고 장소 그림 하나 + 단계 그림 여섯(씨앗·싹·큰 싹·꽃 = 채택·쉼 = 보류·시듦 = 거절)을 새로 그린다.

- 도구: **Gemini 웹(전용 크롬)**, 장마다 새 대화(새 탭을 열고 생성 뒤 닫음). AI Studio API 키는 무료 등급이라 이미지 모델이 429(12-03·12-13 같음)
- 모델: Gemini 웹 앱 기본 이미지 생성(화면에 모델 이름이 안 나옴)
- 생성 4번(상자 a·b, 단계 시트 a·b), 다시 그림 0번. 셋 다 a 채택
- 참고 이미지 첨부 없이 places 공통 머리 문장으로 화풍을 맞춤
- 원본·잘라낸 칸·스크립트(gen_web·finish·finish_stages·fix_sparkle·캡처)는 리포 밖 보관(용량, 다른 places 처럼)

## 상자 — 공통 머리(초록 배경, PROMPTS.md places 와 같음)

> Create an image: one small building for a plaza game, drawn in EXACTLY this style: flat pastel cartoon illustration like a cozy mobile game prop, thin warm-brown outlines, isometric three-quarter top-down view, soft small drop shadow, cream / white marble / warm wood / terracotta roof tile palette. Only the one object, alone, centered, with wide margins. Solid pure green (#00FF00) background. No text, no letters, no numbers, no labels, no characters, no people. Do not use bright green on the object.

> The new object: a small village garden seed box: a low warm wooden planter box on four short legs, under a little terracotta tile roof held by two thin wooden posts; the front of the box has a narrow letter slot like a suggestion box with a small brass latch; on top of the box a long bed of brown soil with a neat row of three tiny blank wooden stake signs; on the right side a small wooden shelf holding a few blank cream paper seed packets; a small brass watering can and one terracotta flower pot at its feet. Keep it compact, no extra objects, no ground tiles, no plants with leaves.

- 결과(a): 기와 지붕 아래 나무 화단 상자, 흙 위 빈 팻말 셋, 앞면 놋쇠 투입구·걸쇠, 오른쪽 씨앗 봉투 선반, 발치 물뿌리개·화분. b 는 거의 같고 걸쇠가 작다

## 단계 시트 — 자홍 배경 머리

잎이 초록이라 초록 배경이면 cut_sheet 가 잎을 배경으로 뚫는다. 그래서 배경만 자홍으로 바꾸고 나머지 화풍 문장은 places 머리를 따랐다.

> Create an image: a sprite sheet for a plaza game, drawn in EXACTLY this style: flat pastel cartoon illustration like a cozy mobile game prop, thin warm-brown outlines, isometric three-quarter top-down view, soft small drop shadow, warm wood / terracotta / cream palette with soft muted leaf greens. Solid pure magenta (#FF00FF) background everywhere. No text, no letters, no numbers, no labels, no characters, no people. Do not use magenta or purple on the objects.

> Six separate small objects arranged in a neat grid of 3 columns and 2 rows, evenly spaced with wide empty magenta gaps between them, all the same size, same camera angle and same base. Every object is the same small round mound of brown soil with the same tiny blank wooden stake sign stuck in the back of the mound; only the plant changes. Top row left to right: (1) one small brown seed lying on the bare soil, no plant; (2) a tiny two-leaf sprout; (3) a taller young plant with five leaves and one closed pink bud. Bottom row left to right: (4) the plant in full bloom with soft pink and cream flowers; (5) a resting pale sprout, very light faded mint color, leaves folded up as if sleeping; (6) a wilted sprout drooping over with curled dry tan-brown leaves. No other objects, no ground tiles, no frames or dividing lines.

- 한 장에 여섯을 같이 그려 흙더미·팻말·시점이 맞는다. 칸 순서: 위 씨앗·싹·큰 싹, 아래 꽃·쉼·시듦
- a 채택: 쉼이 접힌 옅은 민트 꽃눈이라 「잠든 싹」으로 읽힌다. b 는 쉼이 고개 숙인 싹이라 시듦과 비슷해 보였다

## 처리

1. 상자: `python3 images/gemini/cut_sheet.py --min 0.02 raw/place_a.png cut 1 1 place_a` → 폭 280 → 초록 번짐 규칙 → 280×386
2. 단계: `python3 images/gemini/cut_sheet.py --magenta raw/stages_a.png cut 3 2 seed sprout grown bloom rest wilt`
3. 시듦 칸: 오른쪽 아래 Gemini 반짝이 표식이 흙더미 위에 겹쳐 5% 규칙으로 안 빠짐 → 그 자리(밝은 회분홍 854px, 둘레 2px 포함)만 둘레 흙 색으로 확산 채움 + 옅은 잡음
4. 여섯 장 흙더미 가운데·바닥을 맞춰 같은 틀 → 폭 240(미리 곱한 알파 LANCZOS) → 자홍 번짐 min(r,b) ≤ g+10 → 240×269 여섯 장
5. 검사: 네 귀퉁이 알파 0, 보이는 배경색 픽셀 0, 메타데이터 없음, 어두운·흰 바탕 합성 눈 확인

## 화면

- `web/plaza.js` `PLACES.seedbox.prop = ["places/seedbox.png", E+948, 500, 64]`, `sprout = [E+882, 480, 58]`(단계 흙더미, 카페 이름표 위)
- 자리 흙더미 = 열린 제안 가운데 좋아요가 가장 많은 것의 단계(없으면 최근 결정, 그것도 없으면 씨앗). 리플레이 중엔 씨앗
- 팝업 줄 그림 = 그 줄 단계 그림. 크기·색 CSS 꼴은 걷음
- 시험: `server/tests/seed_box/check.py`(그림 경로·읽힘·단계별 그림), `places/check`(흙더미도 틀·겹침)
