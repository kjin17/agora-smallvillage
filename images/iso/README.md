# 입체 무대의 자리표와 그림 묶기

렌더한 장면(배경)과 입체 캐릭터 조각을 관전 화면이 쓰는 꼴로 바꾼다. 규칙은 [docs/design/motion-and-map.md](../../docs/design/motion-and-map.md) 6절.

- `layout/*.json` 렌더 배치(단위 m)의 사본, `layout/seats.json` 은 `seats.py` 가 만든다
- `mask/*.png` 물건마다 보이는 부분(값 12 = 1번 물건). 배치가 바뀌면 같은 카메라로 다시 떠야 한다
- `python3 images/iso/seats.py [--view 배경폴더 그림폴더]` 설 자리 셈. `--view` 는 자리를 배경에 겹쳐 그린 확인 그림
- `python3 images/iso/build.py --bg <배경> --cut <조각> [더할 조각 …] [--sprout <새싹>] [--final]` webp 로 묶고 `web/plaza.js` 의 `<iso-map>` 줄을 채운다. 눈덩이를 미는 네 칸(`roll_<캐릭터>_0~3`, 조각마다 `hand`)과 공(`ball_0~3`)도 같은 폴더 꼴로 받는다. 캐릭터 칸은 폭·높이·발 자리만 이어 적고(`pack`) 화면이 풀어 쓴다
- `python3 images/iso/build.py --vendor <상인 조각>` 노점 상인(`geo.VENDORS`)과 자리표만 새로 넣는다. 배경과 이웃 그림은 그대로 둔다. 상인을 옮기거나 다른 갈래의 지도 줄과 합친 뒤엔 `seats.py` → 이것
- `python3 images/iso/build.py --umb <우산 조각> [더할 …]` 비 오는 날 우산 든 모습(`standumb_<캐릭터>`, `walkumbf_`·`walkumbb_<캐릭터>_0~3`)만. `web/plaza.js` 의 `<iso-umb>` 줄을 채우고 지도 줄은 안 건드린다
- `python3 images/iso/build.py --seats` `seats.py` 로 다시 셈한 자리표만 지도 줄에 넣는다. 그림은 안 건드린다
- `python3 images/iso/build.py --snack <물건 조각>` 빵 가게 간식 셋(`iso/snack/`). 지도 줄은 안 건드린다

그림은 AI 로 만들거나(캐릭터) 3D 장면을 렌더한 것(배경)이다. 결과는 `images/gemini/iso/` 에 있고 서버가 `/img/iso/` 로 낸다.
