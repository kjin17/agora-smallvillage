# 들머리 doorway — Gemini 시안 3장 (2026-12-13, **v2 채택** 12-13 12:10)

- 12-03 Pillow 임시 그림(AI 생성 아님)을 Gemini 그림으로 바꿀 시안. 운영자가 권장안 **v2**(꽃 아치 문 + 인사 이젤)를 골라 `images/gemini/places/doorway.png` 가 됐다
- 도구: **Gemini 웹(전용 크롬)**, 장마다 새 대화. AI Studio API 키는 이미지 모델 6개 모두 HTTP 429 `free_tier ... limit: 0`(결제 없는 무료 등급, 12-03 과 같음). Antigravity CLI 는 계정 확인 요구로 막힘
- 모델: Gemini 웹 앱 기본 이미지 생성(웹이라 모델 이름은 화면에 안 나옴). 생성 3번, 다시 그림 0번
- 참고 이미지 첨부 없이 places 공통 머리(PROMPTS.md 「places/」)를 그대로 썼다
- 원본·잘라낸 시안·스크립트: 리포 밖 보관(용량, 다른 places 처럼). raw 1024×1024·1024×1024·864×1152

## 공통 머리

> Create an image: one small building for a plaza game, drawn in EXACTLY this style: flat pastel cartoon illustration like a cozy mobile game prop, thin warm-brown outlines, isometric three-quarter top-down view, soft small drop shadow, cream / white marble / warm wood / terracotta roof tile palette. Only the one object, alone, centered, with wide margins. Solid pure green (#00FF00) background. No text, no letters, no numbers, no labels, no characters, no people. Do not use bright green on the object.

## v1 — 지붕 달린 이름 카드 게시대 (PROMPTS.md 에 적어 둔 프롬프트를 거의 그대로)

> The new object: a small trailhead welcome post at the entrance of a market street: a low wooden gate-like frame of two warm wooden posts with a little terracotta tile roof on top; under the roof a wooden board pinned with several small blank cream paper name cards in a neat column (newest on top, tied with a small pink ribbon), each card with a tiny blank speech-bubble shaped paper tag beside it; a small brass lantern hanging from one post, a short row of white marble stepping stones leading up to it, and one small terracotta potted plant by the foot. Keep it compact and tall, no extra objects, no ground tiles.

- 결과 240×413. 디딤돌은 떨어진 작은 조각이라 cut_sheet 의 5% 규칙에 빠졌다

## v2 — 꽃 아치 문 + 인사 이젤

> The new object: a small freestanding white marble doorway (an open round-topped arch frame just big enough to walk through, no walls around it) with a little terracotta tile cap on top and a small brass bell hanging inside the arch; a pastel flower garland of soft pink and cream blossoms along the arch; beside the arch on the right, a short wooden easel-like greeting board pinned with a few blank cream name cards and small blank speech-bubble paper notes; a woven welcome mat in front of the opening and two small terracotta flower pots at the feet. Keep it compact, no extra objects, no ground tiles, no wall or colonnade.

- 결과 240×309. 가로로 넓어 화면 폭 88 로 대 봄(지금 70)

## v3 — 이정표 + 이름표 걸이

> The new object: a cozy village newcomer signpost: one sturdy warm wooden post topped by a tiny terracotta tile roof with a small brass lantern, with two blank wooden arrow-shaped direction boards pointing left and right (no writing on them); below the arrows, a small wooden rack with a row of hooks from which hang several blank cream paper name tags on strings, one tag newer and brighter with a small pink ribbon, and next to each tag a tiny blank speech-bubble paper note; at the foot a small wooden crate holding a few rolled blank welcome letters and one small terracotta potted plant, on a round white marble base stone. Keep it compact and tall, no extra objects, no ground tiles.

- 결과 240×496. 키가 커서 화면 폭 64 로 대 봄

## 처리 (places 와 같은 규칙)

`python3 images/gemini/cut_sheet.py raw/vN.png cut 1 1 vN` → `finish.py`: 폭 240, 미리 곱한 알파(RGBa)로 LANCZOS, 반투명 테두리 초록 번짐 g ≤ max(r,b)+10. 검사: 네 귀퉁이 알파 0, 보이는 픽셀 중 배경 판정식(g>90 · g−max(r,b)>60) 0, 메타데이터 청크 없음. Gemini 반짝이 표식은 5% 규칙으로 빠짐

## 화면 대 보기

정적 서버(README 「로컬 실행」 모양, 시험 데이터) `?mode=now&district=west&follow=0&motion=0&weather=off`, 1280 폭 헤드리스 Chrome. 캡처(before·v1·v2·v3, 확대 포함)는 리포 밖 운영 노트

- v1·v3 은 키가 커서 지붕이 「들머리」 이름표(at y 574)에 가린다. 채택하면 at 을 위로 30~40 올리거나 폭을 줄여야 한다
- v2 는 이름표 아래에 들어가고 바닥 장식(매트·화분)이 있어 「입구」로 읽힌다

## 채택 (12-13)

1. `doorway_v2.png`(240×309) → `images/gemini/places/doorway.png`
2. `web/plaza.js` PLACES.doorway prop 폭 70 → 88. 발끝(WD+100, 704)·이름표(WD+100, 574)는 그대로 — 그림 꼭대기가 이름표 아래에 들어간다(`places/check`·`doorway/check` 로 잼)
3. PROMPTS.md 「들머리」 절을 v2 프롬프트로 고침. 후보 폴더는 리포 밖
