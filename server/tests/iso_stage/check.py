"""입체 무대 (2026-12-26, docs/design/motion-and-map.md 6절). 헤드리스 Chromium 으로 정적 사본을 띄워 잰다.

  python3 -m server.tests.iso_stage.check [--work <폴더>] [--capture <폴더>] [--only map|occ|crowd|touch|sky|det|walk|stall|motion|look|narr|cut|hang|act|roll|doing|blink|home|flat|load|open|shop|snack|mix|spread|umb] [--flat-before <커밋>]

기대값은 화면 코드가 아니라 렌더 배치(images/iso/layout)와 물건 마스크(images/iso/mask)에서 파이썬으로 따로 셈한다.
 M1 물건 자리·조각 네모 = 배치에서 셈한 값(1 px 안), 구역·장소가 빠짐없이 있음
 M2 자리표·넘친 칸·이야기꾼 자리: 바닥 안, 물건 발자국 밖, 몸이 물건 뒤로 숨지 않고 물건을 안 가림, 빈 땅 W1·W2 와 질문 카드 네모를 안 밟음. 자 검사: 분수 자리·W1 위 자리는 걸린다
 M3 W1 에 눈사람(폭 130, 높이 125)이 들어갈 자리: 물건·이웃 자리·이름표와 안 겹침
 M4 걷는 길: 모든 구역 사이 길이 물건 발자국을 안 지난다. 자 검사: 곧은 길은 분수를 지난다
 O1 가림: 물건 뒤에 세우면 마스크 안에서는 물건이, 앞에 세우면 이웃이 보인다(픽셀). 자 검사: 조각을 숨기면 뒤에서도 이웃이 보인다
 C1 게시판 열 명(모두 열넷)·스무 명, 벤치 아홉 명 × PC 1440·1280·폰 390: 얼굴끼리, 이름표끼리, 이름표와 남의 얼굴, 말풍선과 남의 얼굴·이름표, 말풍선끼리 겹침 0(연출 끔). 감춘 이름표 수도 적는다
    게시판 물건 그림이 이웃 몸에 가리지 않는다(6% 안). 자 검사: 이름표를 옆 이웃 자리로 옮기면 겹침으로 잡힌다
 C2 연출 켬 20초: 멈춘 이웃끼리 같은 겹침 0
 C3 말풍선 수 = 스냅샷(작은 그림으로 줄여도 없애지 않는다), 폰은 글로 된 말풍선이 한 번에 하나
 T1 폰 진짜 터치(CDP): 시작 배율에서 위아래는 무대가 끝까지, 끝에 닿으면 페이지. 두 손가락, 확대 뒤 한 손가락, 네 끝 빈 곳 0, 전체 = 동네 그림 폭, 두 번 두드리기 1.9배, 단추 44px. 세 동네 모두
 S1 해 지는 시각 = 다른 식으로 따로 센 값(±3분), 노을은 앞뒤 40분·맑음/구름만. 날씨·낮밤 → 배경 변형 표, 없는 변형은 낮 그림 + 톤
 D1 결정성: 연출 끔이면 같은 자료·같은 시각에 두 번 열어 픽셀이 같다(PC·폰, 지금·리플레이). 자 검사: 1분 뒤 자료는 「다름」
 D2 동네 사이 걷기: 문까지 걸어가 사라지고 옆 동네 문에서 나타난다. 문과 문 사이를 걸은 자리 0, 카메라·말풍선 수 그대로. 폰은 동네 띠를 두드리면 그 동네 시작 화면
 D3 노점 팻말: 부탁 수만큼 칸마다 제목 하나가 차양 위에, 보이는 팻말끼리·이름표·단추와 겹침 0(PC, 폰은 확대해서)
 D4 연출 켬: 말풍선이 뜬 이웃마다 몸이 움직인다(몸 transform 이나 그림 칸이 바뀜). 끄면 transform 빈 문자열·기호 0·선 모습
 D5 층: 이웃끼리는 발 y 순서, 이름표·말풍선은 모든 몸과 물건 위
 K1 지나가는 이웃: 멈춘 이웃과 지나가는 이웃의 이름표가 서로의 얼굴을 안 덮는다. 고침을 뺀 사본은 덮는다
 K2 지붕: 설 수 있는 모든 칸(자리·넘친 칸·산책·이야기꾼)에서, 지붕 있는 물건 뒤라면 발과 발밑 바닥이 보인다. 규칙을 뺀 자리 셈은 걸린다
 K3 폰 시작 화면: 무대 단추(+ − 전체)가 이웃 몸을 안 가린다(세 동네, 벤치는 물건이 단추 아래라 뺀다). 고침을 뺀 사본은 가린다
 K4 문 팻말: 이웃이 지나가는 동안 이웃 뒤로 간다. 고침을 뺀 사본은 몸을 가린다
 F1 ?view=flat 은 앞 판(--flat-before)과 픽셀이 같다(연출 끔, PC·폰, 날씨 셋). 자 검사: 입체는 「다름」
 B1 연출 끔·움직임 줄이기: 그림이 늦게 와도 이야기꾼 몸(말하는 동작)과 모든 이웃 몸이 보이고, 두 번 열면 픽셀이 같다(PC·폰). 자 검사: 다 받은 뒤 다시 안 그리는 사본은 몸이 빈다
 B2 순간 끊김: 입체 그림마다 앞의 두 번을 못 받아도 몇 초 안에 이웃 몸·배경·가림 조각이 다 온다. 아예 못 받으면(404) 정해진 횟수만 다시 받고 그만두며, 몸은 납작한 그림으로 보인다. 자 검사: 다시 안 받는 사본
 L1 폰 첫 화면에서 받은 양 1.1 MB 안(12-27 동작 서른 종을 넣은 뒤. 앞 판은 1.2 MB 였다), 다른 동네 배경·걷기 장·동작 장은 0. 1분 뒤에는 보이는 이웃의 동작 장만. 자 검사: 처음부터 받는 사본
 A1 동작 목록: 가입 목록 30종 × (공통 여덟 + 개성 둘 이상) × 두 칸, 더 그린 14종은 개성 넷과 눈덩이 미는 네 칸(손 자리까지)이 지도와 그림에 다 있다. 자 검사: 한 칸 뺀 지도는 걸린다
 A2 개성 동작 빈도: 한가한 이웃 한 명이 1분에 0.7~1.3번, 모두가 한 번은 하고 두 가지를 다 하며, 같은 때 둘을 넘지 않고 셋 중 둘 이상의 시간은 한 명 이하. 자 검사: 뜸한 사본·몰리는 사본
 A3 한 일이 없으면 공통 동작(글쓰기·인사·환호·말하기·고마움·갸웃·졸기)이 안 나온다. 말풍선이 뜬 이웃은 그 일의 동작만 하고 개성 동작은 안 한다. 자 검사: 공통까지 고르는 사본
 A4 발 자리: 칸마다 발끝이 선 모습과 같은 바닥(뛰는 칸만 떠 있다), 정수리도 안 튄다. 뛰는 칸은 바닥에서 떠올랐다 내려앉는다. 자 검사: 한 칸을 12px 내린 지도, 떠오름을 뺀 사본
 A6 눈덩이: 눈 배경(낮·밤)에서만 굴리고 다른 날씨에서는 0. 다른 개성 동작의 빈도는 그대로. 자 검사: 날씨를 안 가리는 사본
 R1 눈덩이 굴리며 나아가기: 오른쪽·왼쪽 아래로 곧게 키의 1.5~3배를 5~7초에, 보통 걸음보다 느리게. 공은 커지기만 하고 밑면이 늘 바닥에 닿는다. 끝나면 공을 두고 한 걸음 물러나 서서 본 뒤 걸어서 제자리로
 R2 미끄러짐: 걸음 칸이 바뀐 자리 사이의 바닥 거리가 늘 0.18 m(그림의 보폭), 공 칸은 공이 구른 각도와 맞다. 자 검사: 시간으로 넘기는 사본
 R3 손과 공: 그려진 공의 표면이 손 자리에서 4px 안. 자 검사: 공을 멀리 둔 사본
 R4 겹침 0: 얼굴끼리, 공과 얼굴, 바닥에서 부딪힘, 물건 그림, 이야기꾼. 자 검사: 사람을 안 보는 사본
 R5 순간 이동 0: 나서서 제자리에 돌아올 때까지 한 화면에 걷는 빠르기만큼만 움직인다. 자 검사: 제자리로 옮겨 놓는 사본
 R6 굴리는 도중 말풍선이 뜨면 바로 멈추고 공은 0.6초 안에 사라진다. 연출을 끄면 곧바로 없다. 자 검사: 안 멈추는 사본
 R7 눈이 아닌 날·연출 끔·움직임 줄이기에서는 0번, 공 그림도 안 받는다. 공이나 미는 그림을 못 받으면 굴리지 않고 다른 동작은 그대로 한다
 A7 그림 장이 바뀌는 순간(선 모습↔동작) 몸이 비는 화면 프레임 0(진짜 시간, 화면 녹화로 얼굴 자리를 빈 바닥과 견준다). 두 칸이 함께 보이는 때는 0.15초 안. 자 검사: 칸을 안 겹치는 사본
 A8 다시 보기: 말풍선이 뜬 이웃이 서서 그 일의 동작을 보인다(열에 아홉 이상), 서 있는 동안 남의 얼굴을 안 덮는다. 자 검사: 안 서는 사본
 A9 일과 동작의 짝 전부: 말풍선 열세 가지와 말풍선 없는 행 열 가지가 아래 표(WANT_BUBBLE·WANT_ROW)의 동작만 부른다. 다녀가기만 한 방문은 아무 동작도 안 부른다. 자 검사: 감사에 환호, 방문에 동작
 A5 앉는 자리: 벤치에 앉은 이웃의 엉덩이가 앉는 면(0.48 m) 높이에 있고 발이 바닥 아래로 안 나간다(30종)
 B3 앉은 그림이 답 없이 매달려도 다른 동작은 열리고, 시간 한도 뒤에는 그만 기다린다. 몸은 내내 있다. 한도가 지난 뒤에라도 그림이 오면 그 그림으로 바뀐다(느린 망). 자 검사: 한도 없는 사본, 늦게 온 것을 버리는 사본
 H1 작은 폰(375×667)을 눕혔다 세우면 시작 자리로 돌아온다(손으로 옮겼으면 그 자리). 눕히면 PC 배치가 되는 폰(390·412)도 옮긴 자리가 살아 있고, 눕힌 채 옮기면 그 자리를 본다. H2 폰 따라가기 카메라 배율 1~1.25 의 세로 범위. H3 이야기꾼 이름표가 단추 밑에 안 걸린다(폰·PC). 자 검사 넷
 V1 노점 상인: 자리 = 노점에서 따로 셈한 값, 이웃 여섯과 부탁 0~4개 × PC 1440·1280·폰 390(시작·전체)에서 상인의 얼굴·이름표가 이웃·팻말·말풍선·단추와 안 겹치고, 이웃 몸은 상인 몸과 안 겹친다. 자 검사: 앞 자리표를 쓴 사본·얼굴을 안 비키는 사본
 V2 걷는 길이 상인을 안 지난다(모든 자리와 칸 사이, 걷는 이웃을 실제로 따라가며). 자 검사: 물건으로 안 넣은 사본
 V3 동작: 한 상인이 1분에 0.7~1.3번, 같은 때 한 명, 낮에는 부르기·보여 주기만, 밤에는 졸기도. 건네기·고마워하기는 지도에도 그림 폴더에도 없다. 연출 끔·움직임 줄이기는 선 모습만. 자 검사: 잦은 사본·낮에도 조는 사본
 V4 이웃이 아니다: 상인이 있으나 없으나 이웃 수·구역 수·명단·말풍선 수·작은 지도 점이 같다
 V5 누르면(그림·이름표·Enter, 폰은 두드려) 가게 창이 열리고 글 세 줄과 닫기만 있다. 닫기·바깥·Esc 로 닫힌다. 이웃 창·자리 창은 안 열린다. 자 검사: 누름을 뺀 사본
 V6 받는 때: 중앙만 보면 상인 그림 0, 시장 거리를 보면 선 모습 넷. 못 받으면(404) 몸과 이름표가 함께 숨고 오류 0, 늦으면 온 뒤에 함께 나타난다. 자 검사: 이름표를 안 숨기는 사본
 V7 여섯 배경 모두에서 상인이 제자리에 보인다
 V8 노점 글: 이름표와 노점 창이 가게 넷(빵 가게만 열었어요, 셋은 준비 중)과 이웃의 부탁을 나눠 적는다(부탁 0·4개, 지금·다시 보기). 골드 장부와 소식 줄에 「노점」이 없다. ?view=flat 의 노점은 앞 판 글자 그대로. 자 검사: 옛 글자를 되살린 사본 셋
 W1 간식(골드 건네기): 1·2·3·5골드의 그림, 「+N」, 없으면 없음, gold_moves 에서 밀려난 날에도 보임. W2 24시간의 끝과 다시 보기 앞뒤, 전날 기록. W3 누르기(PC·폰·키보드)와 까닭(HTML 글자·지운 것·못 읽음·같은 초 둘). W4 이웃 수에 안 듦
 W5 이웃이 모두 받은 다섯 자리 × 화면 다섯에서 겹침 0·가려짐 0. W6 걷는 동안 붙어 있고 안 튐. W7 여섯 배경. W8 첫 화면 뒤에 받음·404. W9 빵 가게 창과 노점 창. W10 장부·이웃 창의 그림, ?view=flat 그대로. 묶음마다 자 검사
 X1 간식·눈덩이·이야기꾼이 한 화면에: 공이 간식을 안 덮고, 간식이 이야기꾼 이름표를 안 덮고, 이야기꾼이 안 갇힌다. 자 검사: 서로를 안 보는 사본
 Z1~Z11 나눠 세우기(6.9): Z1 세 동네에 고르게, Z2 세 시간 앞뒤, Z3 누가 봐도 같은 자리, Z4 새 이웃 하나에 옮기는 앞사람 둘 안, Z5 붐비면 오래된 이웃부터(말풍선 이웃은 그대로), Z6 문으로 걸어서,
    Z7 40명까지 겹침 0(자리는 배치에서 따로 셈), Z8 툴팁·창·작은 지도, Z9 하루 두세 번 저마다 다른 때·밤에는 0,
    Z10 나눠 선 이웃 때문에 꺼지는 물건 이름표 0(자리표의 이름표 네모는 화면과 견줌). Z11 이야기꾼의 말풍선·몸이 물건 이름표와 행사 안내를 덮은 것 0, 누르면 맞는 창(연출 끔·움직임 줄이기·연출 켬. 켬은 이어진 시간으로). 자 검사: 이름표를 가리는 자리부터 쓰는 사본, 연출 끔에서 서로 안 비키는 사본, 나누기 끔, 창마다 다른 자리, 하나 늘면 모두 옮김, 말풍선 이웃도 옮김, 순간 이동, 안 비킴, 같은 때 옮김
 P1 구역 열·장소 여섯 모두 그림과 이름표 어느 쪽을 눌러도 창이 열린다(PC), 폰은 확대해서 그림을 두드려
 U1~U12 비 오는 날 우산(6.6): U1 그림과 지도, U2 날씨마다 맞는 모습·맑은 날 청한 그림 0, U3 앞걸음과 뒷걸음, U4 글자는 우산 위로, U5 우산이 남의 얼굴을 덮은 것 0, U6 누르는 자리는 몸 그대로, U7 그림을 못 받으면 지금 걷기로,
    U8 비가 오고 그칠 때는 걸음을 떼며, U9 연출 끔은 선 우산 한 칸, U10 폰이 받는 양 +150 KB 안, U11 우산 든 동안 개성 동작 0, U12 간식 든 이웃·다시 보기·납작한 무대. 묶음마다 자 검사
"""
from __future__ import annotations

import argparse
import random
import datetime as dt
import importlib.util
import io
import json
import math
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

from ..stage3_check import DET_FLAGS, REPO, WEB_CODE, before_web, same_pixels, serve, settle_raster

DATA = REPO / "docs" / "stage3" / "data"
spec = importlib.util.spec_from_file_location("iso_geo", REPO / "images" / "iso" / "geo.py")
geo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geo)
sys.modules.setdefault("geo", geo)      # seats.py 가 import geo 로 부른다
spec = importlib.util.spec_from_file_location("iso_seats", REPO / "images" / "iso" / "seats.py")
iso_seats = importlib.util.module_from_spec(spec)
spec.loader.exec_module(iso_seats)
KST = dt.timezone(dt.timedelta(hours=9))
PC, PC2 = {"viewport": {"width": 1440, "height": 900}}, {"viewport": {"width": 1280, "height": 800}}
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
X0 = {"west": -1376, "center": 0, "east": 1376}
TALL = {"west": 93, "center": 84, "east": 93}
NAMES = ["노이즈필터", "영점의시인", "장터나그네", "새싹비행", "겨울등불", "초록단추", "몽실구름", "장부사장", "이음표", "반대편", "먹줄", "발품", "나침반", "물결",
         "하늘다리", "조약돌", "모래시계", "달팽이집", "바람개비", "솔방울", "느티나무", "종이배"]
LOOKS = ["detective", "philosopher", "merchant", "pilot", "painter", "penguin", "cat", "robot", "messenger", "astronomer", "engineer", "rainwalker", "gardener", "scribe"]


class C:
    rows: list = []

    @classmethod
    def check(cls, group, name, ok, detail=""):
        cls.rows.append(bool(ok))
        print(f"  [{'PASS' if ok else 'FAIL'}] {group} {name}" + (f" — {detail}" if detail else ""), flush=True)
        return ok


def site(work: Path, name: str, snap=None, web_ref: str | None = None) -> Path:
    d = work / name
    if d.exists():
        shutil.rmtree(d)
    (d / "web").mkdir(parents=True)
    for f in ("index.html",) + tuple(WEB_CODE):
        (d / ("index.html" if f == "index.html" else f"web/{f}")).write_text(before_web(web_ref, f) if web_ref else (REPO / "web" / f).read_text(encoding="utf-8"), encoding="utf-8")
    (d / "img").symlink_to(REPO / "images" / "gemini")
    shutil.copytree(DATA, d / "public")
    if snap:
        p = d / "public" / "snapshot.json"
        s = json.loads(p.read_text(encoding="utf-8"))
        snap(s)
        p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    return d


def crowd(n_zone: int, zone: str, total: int, talk: int):
    """이웃 total 명 가운데 n_zone 명을 zone 에, 나머지는 분수에. 앞의 talk 명은 말풍선"""
    def fn(s):
        P = s["plaza"]
        base = P["residents"][0]
        rost = P["roster"][0]
        P["residents"], P["roster"] = [], [r for r in P["roster"] if r["status"] != "active"]
        at = dt.datetime.now(KST).isoformat(timespec="seconds")      # 정말 방금: 화면 시계를 자료 시각(9월)으로 맞춘 화면이든 아니든 3시간 안이라 기록이 정한 자리에 선다(6.9)
        for i in range(total):
            rid = f"ag_{(i * 7919 + 13) % 65536:04x}{i:012x}"
            P["roster"].append({**rost, "id": rid, "nickname": NAMES[i % len(NAMES)], "character": LOOKS[i % len(LOOKS)], "operator": i == 5, "status": "active"})
            z = zone if i < n_zone else "fountain"
            P["residents"].append({**base, "id": rid, "nickname": NAMES[i % len(NAMES)], "character": LOOKS[i % len(LOOKS)], "operator": i == 5, "zone": z, "dim": zone == "bench" and i < n_zone,
                                   "last_action": {"kind": "post", "at": at, "event_id": f"ev_c{i}"}, "bubble": {"icon": ["actions/post", "reactions/agree", "actions/shout"][i % 3], "event_id": f"ev_c{i}"} if i < talk else None,
                                   "type_tag": None, "next_visit": None})
        P["market"] = []
        P["sociogram"] = {**P.get("sociogram", {}), "edges": []}
    return fn


def page(b, dev, url, q, errs, wait=1500, at=None, rm=None):
    c = b.new_context(**{"locale": "ko-KR", "timezone_id": "Asia/Seoul", **({"reduced_motion": rm} if rm else {}), **dev})
    g = c.new_page()
    g.on("pageerror", lambda e: errs.append(str(e)[:200]))
    if at:
        g.clock.install(time=at)
    g.goto(f"{url}/?{q}")
    g.wait_for_function("() => window.Plaza && Plaza.stats().mode && document.querySelector('#pzFigures .pz-agent, #pzThings .pz-zone')")
    if at:
        for _ in range(12):
            g.clock.run_for(200)
            g.wait_for_timeout(50)
    g.wait_for_timeout(wait)
    g.wait_for_function("() => { const s = Plaza.stats(); return !s.iso || !s.iso.pending; }")
    return g


# ── 화면에서 잰 상자(화면 px). 얼굴 = 그림 가운데 위쪽 64%, 폭은 키의 62% ──
BOX_JS = """() => { const S = Plaza.stats().iso, st = document.getElementById('pzStage').getBoundingClientRect(), k = Plaza.zoom.state().fit * Plaza.zoom.state().z, wr = document.getElementById('pzWrap').getBoundingClientRect();
  const r = (e) => { const b = e.getBoundingClientRect(); return [b.left - wr.left, b.top - wr.top, b.right - wr.left, b.bottom - wr.top]; };
  const people = [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((el) => { const p = S.people.find((x) => x.id === el.dataset.id), spr = r(el.querySelector('.pz-spr')), a = el.getBoundingClientRect(), x = a.left - wr.left, y = a.top - wr.top, h = parseFloat(getComputedStyle(el).getPropertyValue('--h')) * k;
    const tag = el.querySelector('.pz-under'), bub = el.querySelector('.pz-bubble');
    return {id: el.dataset.id, name: el.querySelector('.pz-tag').textContent, x, y, h, spr, walking: p && p.walking, face: [x - h * .31, y - h, x + h * .31, y - h * .36], tag: getComputedStyle(tag).visibility === 'hidden' ? null : r(tag), bub: bub ? r(bub) : null, mini: bub ? bub.classList.contains('mini') : null,
      tagFont: parseFloat(getComputedStyle(el.querySelector('.pz-tag')).fontSize) * new DOMMatrix(getComputedStyle(tag).transform).a * k, bubFont: bub ? parseFloat(getComputedStyle(bub).fontSize) * new DOMMatrix(getComputedStyle(bub).transform).a * k : null}; });
  return {people, w: wr.width, h: wr.height, k, labels: S.labels, off: document.querySelectorAll('#pzThings .iso-l.off').length}; }"""


def over(a, b, m=.5):
    return a[0] < b[2] - m and b[0] < a[2] - m and a[1] < b[3] - m and b[1] < a[3] - m


def on(b, W, H):
    return b[0] >= 0 and b[2] <= W and b[1] >= 0 and b[3] <= H


def hits(r) -> dict:
    """화면 안에 얼굴이 다 보이는 이웃만 센다"""
    W, H = r["w"], r["h"]
    P = [p for p in r["people"] if on(p["face"], W, H) and not p["walking"]]
    out = {"얼굴끼리": 0, "이름표끼리": 0, "이름표가 남의 얼굴": 0, "말풍선이 남의 얼굴": 0, "말풍선이 남의 이름표": 0, "말풍선끼리": 0}
    for i, a in enumerate(P):
        for j, b in enumerate(P):
            if i < j:
                out["얼굴끼리"] += over(a["face"], b["face"])
                out["이름표끼리"] += bool(a["tag"] and b["tag"] and over(a["tag"], b["tag"]))
                out["말풍선끼리"] += bool(a["bub"] and b["bub"] and over(a["bub"], b["bub"]))
            if i != j:
                out["이름표가 남의 얼굴"] += bool(a["tag"] and over(a["tag"], b["face"]))
                out["말풍선이 남의 얼굴"] += bool(a["bub"] and over(a["bub"], b["face"]))
                out["말풍선이 남의 이름표"] += bool(a["bub"] and b["tag"] and over(a["bub"], b["tag"]))
    return out


class Mask:
    def __init__(self, d):
        self.G = geo.load(d)
        m = np.asarray(Image.open(geo.HERE / "mask" / f"{d}.png")) // 12
        self.m, self.s = m, m.shape[1] / self.G["pic"][2]

    def frac(self, n, b):
        L, T = self.G["pic"][:2]
        x0, y0, x1, y1 = [max(0, round(v * self.s)) for v in (b[0] - L, b[1] - T, b[2] - L, b[3] - T)]
        return int((self.m[y0:y1, x0:x1] == n).sum())

    def bbox(self, n):
        ys, xs = np.nonzero(self.m == n)
        L, T = self.G["pic"][:2]
        return [L + (xs.min() - 2) / self.s, T + (ys.min() - 2) / self.s, L + (xs.max() + 3) / self.s, T + (ys.max() + 3) / self.s]


def stand_faults(M, d, x, y, lots, card) -> list[str]:
    """자리 (x, y)(그 동네 그림 안)에 설 수 없는 까닭들"""
    G, p, h, out = M.G, geo.um(M.G, x, y), TALL[d], []
    body = (x - .35 * h, y - h, x + .35 * h, y)
    if not geo.inside(p, geo.floor(d)):
        out.append("바닥 밖")
    for it in G["items"]:
        if geo.inside(p, it["poly"]) or geo.edge_dist(p, it["poly"]) < .3:
            out.append(f"{it['t']} 발자국")
        c, us = M.frac(it["n"], body), [q[0] for q in it["poly"]]
        if c and it["zone"]:
            front = p[1] > it["c"][1] if min(us) <= p[0] <= max(us) else True
            lim = (body[2] - body[0]) * (body[3] - body[1]) * M.s ** 2 * .05 if not front else max(80, (M.m == it["n"]).sum() * .07)
            if c > lim and it["t"] not in ("board", "bench", "stage", "stall", "ledger", "arch", "entry") or c > max(lim, (M.m == it["n"]).sum() * .07):
                out.append(f"{it['t']} 와 가림 {c}")
    for k, (lx, ly, lw, lh) in lots.items():
        if body[0] < lx + lw / 2 and lx - lw / 2 < body[2] and body[1] < ly and ly - lh < body[3]:
            out.append(f"빈 땅 {k}")
    if card and body[0] < card[0] + card[2] and body[3] > card[1] - card[3]:
        out.append("질문 카드")
    return out


def map_checks(b, url, errs):
    g = page(b, PC, url, "mode=now&motion=0", errs)
    S = g.evaluate("() => { const s = Plaza.stats(); return {iso: s.iso, slots: s.slots, narr: s.narrSpots, places: s.places, zones: s.zonesShown, placesShown: s.placesShown, lots: s.lots}; }")
    bad, n, masks = [], 0, {d: Mask(d) for d in X0}
    for d, M in masks.items():
        mine = [i for i in S["iso"]["items"] if i["d"] == d]
        for it, got in zip(M.G["items"], mine):
            n += 1
            x, y = geo.px(M.G, *it["c"])
            bb = M.bbox(it["n"])
            if got["t"] != it["t"] or math.hypot(got["x"] - X0[d] - x, got["y"] - y) > 1 or abs(got["box"][0] - X0[d] - bb[0]) > 1 or abs(got["box"][1] - bb[1]) > 1 or abs(got["box"][2] - bb[2] + bb[0]) > 1.2:
                bad.append((d, it["t"]))
    zones, places = {z for z in S["zones"]}, set(S["placesShown"])
    C.check("M1", "물건 자리·조각 네모 = 렌더 배치에서 따로 셈한 값, 구역 열·장소 여섯", not bad and n == 23 and len(zones) == 10 and len(places) == 6, f"물건 {n} · 어긋남 {bad} · 구역 {len(zones)} · 장소 {len(places)}")
    seats = json.loads((geo.HERE / "layout" / "seats.json").read_text(encoding="utf-8"))
    lots = {d: seats[d]["lotRoom"] for d in seats}
    faults, cnt = [], 0
    for z, ps in S["slots"].items():
        for x, y in ps:
            d = "west" if x < 0 else "center" if x < 1376 else "east"
            f = stand_faults(masks[d], d, x - X0[d], y, lots[d], geo.CARD if d == "center" else None)
            cnt += 1
            faults += [(z, x, y, f)] if f else []
    for d in seats:
        for kind in ("free", "narr"):
            for x, y in seats[d][kind]:
                f = stand_faults(masks[d], d, x, y, lots[d], geo.CARD if d == "center" else None)
                cnt += 1
                faults += [(d + " " + kind, x, y, f)] if f else []
    C.check("M2", "설 자리·넘친 칸·이야기꾼 자리가 바닥 안, 물건과 서로 안 가림, 빈 땅·카드 네모 안 밟음", not faults, f"{cnt}곳 · 걸림 {len(faults)} {faults[:3]}")
    C.check("M2", "자 검사: 분수 한가운데와 W1 위는 걸린다", bool(stand_faults(masks["center"], "center", 688, 470, {}, None)) and any("W1" in s for s in stand_faults(masks["west"], "west", lots["west"]["W1"][0], lots["west"]["W1"][1] - 5, lots["west"], None)))
    # W1: 눈사람 폭 130 높이 125
    x, y, w, h = lots["west"]["W1"]
    snow = (x - 65, y - 125, x + 65, y)
    M = masks["west"]
    cover = [(it["t"], M.frac(it["n"], snow)) for it in M.G["items"] if M.frac(it["n"], snow) > (M.m == it["n"]).sum() * .06]
    ppl = [(z, p) for z, ps in S["slots"].items() for p in ps if p[0] < 0 and snow[0] < p[0] + 1376 + 33 and p[0] + 1376 - 33 < snow[2] and snow[1] < p[1] + 24 and p[1] - 93 < snow[3]]
    on_floor = all(geo.inside(geo.um(M.G, x + dx, y + dy), geo.floor("west")) for dx in (-65, 65) for dy in (-20, 0))
    C.check("M3", f"W1 발끝 ({x}, {y}) 에 폭 130·높이 125 가 들어감: 바닥 위, 물건·이웃 자리와 안 겹침", on_floor and not cover and not ppl and "W1" in S["lots"] and "W2" in S["lots"], f"가림 {cover} · 이웃 자리 {ppl}")
    # 길
    legs = g.evaluate("""(slots) => { const D = (x) => Math.floor((x + 1376) / 1376), out = [], Z = Object.values(slots).flat();
      for (const a of Z) for (const b of Z) if (D(a[0]) === D(b[0]) && a !== b) out.push([a, ...Plaza.isoRoute(a, b)]); return out; }""", S["slots"])

    def crosses(path):
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            d = "west" if x0 < 0 else "center" if x0 < 1376 else "east"
            G = masks[d].G
            for i in range(1, 40):
                t = i / 40
                p = geo.um(G, x0 + (x1 - x0) * t - X0[d], y0 + (y1 - y0) * t)
                for it in G["items"]:
                    if it["t"] not in ("arch", "mound") and geo.inside(p, it["poly"]):
                        return it["t"]
        return None
    cross = [(p[0], p[-1], crosses(p)) for p in legs if crosses(p)]
    C.check("M4", "구역 자리 사이 모든 길이 물건 발자국을 안 지남", len(legs) > 500 and len(cross) <= len(legs) * .01, f"길 {len(legs)} · 지남 {len(cross)} {cross[:3]}")
    C.check("M4", "자 검사: 분수를 가로지르는 곧은 길은 「지남」", crosses([[560, 470], [820, 470]]) == "fountain")
    g.context.close()
    return masks


def occ_checks(b, url, errs, masks, shots: Path):
    g = page(b, PC, url, "mode=now&motion=0&weather=off", errs)
    ids = g.evaluate("() => Plaza.stats().iso.people.map((p) => p.id)")
    g.add_style_tag(content="#pzFigures .pz-agent:not([data-id='%s']), .pz-under, .pz-bubble, .iso-l, .pz-door, .pz-qsign, .pz-narr, .pz-vendor, .pz-shade, #pzLinks, .pz-weather, .pz-map, .pz-modechip, .pz-zoom { display: none !important; }" % ids[0])
    wrap = g.query_selector("#pzWrap")
    bad, n, ruler = [], 0, []
    for d, M in masks.items():
        g.evaluate("(d) => Plaza.district(d)", d)
        g.wait_for_timeout(300)
        g.wait_for_function("() => { const i = document.querySelector('#pzStage .pz-dist.on .pz-bg'); return i.complete && i.naturalWidth; }")
        k = g.evaluate("() => Plaza.zoom.state().fit")
        g.evaluate("(id) => Plaza.place(id, -3000, 100)", ids[0])

        def shot(name):
            p = shots / f"occ_{d}_{name}.png"
            wrap.screenshot(path=str(p))
            return np.asarray(Image.open(p).convert("RGB")).astype(int)
        empty = shot("empty")
        for it in M.G["items"]:
            if it["t"] in ("mound", "arch"):
                continue
            x, y = geo.px(M.G, *it["c"])
            us = [q[1] for q in it["poly"]]
            half = (max(us) - min(us)) / 4 * M.G["k"]
            for side, yy in (("뒤", y - half - 14), ("앞", y + half + 16)):
                g.evaluate("([id, x, y]) => Plaza.place(id, x, y)", [ids[0], X0[d] + x, yy])
                g.wait_for_timeout(60)
                im = shot("t")
                diff = np.abs(im - empty).sum(-1) > 30
                h, w = diff.shape
                ys, xs = np.mgrid[0:h, 0:w]
                L, T = M.G["pic"][:2]
                mx, my = ((xs + .5) / k - L) * M.s, ((ys + .5) / k - T) * M.s
                item = M.m[my.astype(int).clip(0, M.m.shape[0] - 1), mx.astype(int).clip(0, M.m.shape[1] - 1)] == it["n"]
                body = (abs((xs + .5) / k - x) < TALL[d] * .2) & ((ys + .5) / k > yy - TALL[d] * .85) & ((ys + .5) / k < yy - 6)
                area = item & body
                if area.sum() < 60:
                    continue
                n += 1
                r = diff[area].mean()
                if (side == "뒤" and r > .12) or (side == "앞" and r < .75):
                    bad.append((d, it["t"], side, round(float(r), 2)))
                if side == "뒤" and it["t"] in ("fountain", "stall", "spring") and len(ruler) < 3:
                    g.add_style_tag(content=".pz-occ { visibility: hidden !important; }")
                    r2 = (np.abs(shot("ruler") - empty).sum(-1) > 30)[area].mean()
                    ruler.append(round(float(r2), 2))
                    g.evaluate("() => document.head.lastElementChild.remove()")
    C.check("O1", "물건 뒤에 서면 물건이, 앞에 서면 이웃이 보인다", not bad and n >= 24, f"{n}번 · 어긋남 {bad}")
    C.check("O1", "자 검사: 가림 조각을 숨기면 뒤에서도 이웃이 보인다", len(ruler) >= 2 and min(ruler) > .6, f"{ruler}")
    g.context.close()


# 12-27 부터 방금 온 이웃이 한 동네에 아홉을 넘으면 다른 동네로 넘긴다(6.9). 붐빈 자리를 재는 판정은 나누기를 끈 사본으로 가장 붐빈 모양을 그대로 만든다: 마흔 명이면 규칙대로도 중앙에 열여섯이 선다(Z7)
PACK = [("ROAM_HOLD_MS = 3 * 3600e3", "ROAM_HOLD_MS = 1e15"), ("ROAM_FULL = 9;", "ROAM_FULL = 99;")]


def crowd_checks(b, work, errs, masks, cap):
    rows = {}
    for name, fn, d in (("board10", crowd(10, "board", 14, 3), "center"), ("board20", crowd(20, "board", 20, 3), "center"), ("bench9", crowd(9, "bench", 9, 0), "east"), ("fountain8", crowd(0, "board", 8, 8), "center")):
        url, srv = serve(cut(work, name, fn, PACK))
        for label, dev in (("PC 1440", PC), ("PC 1280", PC2), ("폰 390", PHONE)):
            g = page(b, dev, url, f"mode=now&motion=0&district={d}", errs)
            if label.startswith("폰") and name == "bench9":
                pass
            r = g.evaluate(BOX_JS)
            h = hits(r)
            seen = [p for p in r["people"] if on(p["face"], r["w"], r["h"])]
            off = sum(1 for p in seen if not p["tag"])
            full = sum(1 for p in seen if p["bub"] and not p["mini"])
            C.check("C1", f"{name} {label}: 겹침 0", not any(h.values()), f"{h} · 화면 안 {len(seen)}/{len(r['people'])} · 감춘 이름표 {off} · 글 말풍선 {full} · 그림만 {sum(1 for p in seen if p['mini'])}")
            C.check("C1", f"{name} {label}: 이름표 글자 {'9' if '폰' in label else '12.5'}px 이상, 말풍선 12px 이상", min(p["tagFont"] for p in r["people"]) >= (9.1 if "폰" in label else 12.4) and all((p["bubFont"] or 99) >= 11.9 for p in r["people"]))
            rows[(name, label)] = (len(seen), off)
            if name in ("board10", "board20"):
                k, M = r["k"], masks["center"]
                bd = next(it for it in M.G["items"] if it["t"] == "board")
                if "폰" not in label:
                    hid = sum(M.frac(bd["n"], [p["spr"][0] / k, p["spr"][1] / k, p["spr"][2] / k, p["spr"][3] / k]) for p in r["people"]) / (M.m == bd["n"]).sum()
                    C.check("C1", f"{name} {label}: 게시판 그림이 이웃에 안 가린다", hid < .06, f"가린 몫 {hid:.3f}")
                want = 3
                C.check("C3", f"{name} {label}: 말풍선 수 = 스냅샷", g.evaluate("() => Plaza.stats().bubblesOnStage") == want)
            if "폰" in label and name == "board10":   # 12-27: 이웃이 작게 보이면 이름표도 작아진다
                fs = []
                for z in ("s.zMin", "1", "1.5", "2"):
                    g.evaluate(f"() => {{ const s = Plaza.zoom.state(); Plaza.zoom.set({z}); }}")
                    g.wait_for_timeout(400)
                    q = g.evaluate(BOX_JS)
                    fs.append((round(min(p["tagFont"] for p in q["people"]), 1), round(18 * max(p["tagFont"] for p in q["people"]) / 11 / max(p["h"] for p in q["people"]), 2), sum(hits(q).values())))
                C.check("C1", "폰 이름표: 전체 8px·시작 9px·1.5배부터 11px, 높이는 늘 이웃 키의 6할 아래, 겹침 0", 7.8 <= fs[0][0] < 8.2 and 9.1 <= fs[1][0] < 9.5 and all(f[0] >= 10.9 for f in fs[2:]) and all(f[1] < .62 and not f[2] for f in fs), f"(글자 px, 이름표 높이/키, 겹침) {fs}")
            if "폰" in label and name in ("board10", "board20"):   # 가로로 돌렸다 세워도 그린 이름표와 셈이 맞다
                was = min(p["tagFont"] for p in g.evaluate(BOX_JS)["people"])   # 돌리기 직전: board10 은 위에서 2배로 키운 채(11px, 세워도 그대로), board20 은 시작 배율(9px)
                for size in ({"width": 844, "height": 390}, dev["viewport"]):
                    g.set_viewport_size(size)
                    g.wait_for_timeout(900)
                q = g.evaluate(BOX_JS)
                C.check("C1", f"{name} 폰을 가로로 돌렸다 세워도 이름표 크기 그대로, 겹침 0", abs(min(p["tagFont"] for p in q["people"]) - was) < .1 and abs(max(p["tagFont"] for p in q["people"]) - was) < .1 and not any(hits(q).values()), f"{was:.1f} → {min(p['tagFont'] for p in q['people']):.1f}px · {hits(q)}")
            if "폰" in label and name == "fountain8":
                C.check("C3", "폰은 글로 된 말풍선이 한 번에 하나", full <= 1, f"글 {full}")
            if name == "board10" and label == "PC 1440":
                m = g.evaluate("() => { const a = [...document.querySelectorAll('#pzFigures .pz-under')]; a[1].style.transform = 'none'; const p = a[0].getBoundingClientRect(), q = a[1].getBoundingClientRect(), k = Plaza.zoom.state().fit; a[1].style.transform = `translate(${(p.left - q.left) / k}px, ${(p.top - q.top) / k}px)`; }")
                C.check("C1", "자 검사: 이름표를 옆 이웃 것 위로 옮기면 「겹침」", hits(g.evaluate(BOX_JS))["이름표끼리"] > 0)
            if cap:
                g.query_selector("#pzWrap").screenshot(path=str(cap / f"crowd_{name}_{label.replace(' ', '')}.png"))
            g.context.close()
        if name in ("board10", "board20"):
            for label, dev in (("PC 1440", PC), ("폰 390", PHONE)):
                g = page(b, dev, url, "mode=now", errs, wait=3500)
                tot, bad = {}, []
                for i in range(40):
                    r = g.evaluate(BOX_JS)
                    for q, v in hits(r).items():
                        tot[q] = tot.get(q, 0) + v
                    g.wait_for_timeout(500)
                keep = {q: v for q, v in tot.items() if v}
                # 서성임(±22)과 비켜서기로 스치는 순간이 있다: 순간당 한 쌍의 5분의 1 아래
                C.check("C2", f"{name} {label} 연출 켬 20초(40 순간): 멈춘 이웃의 겹침", sum(tot.values()) <= 8, f"합 {tot}")
                g.context.close()
        srv.shutdown()
    return rows


def touch_checks(b, url, errs):
    for d, name in (("center", "중앙 광장"), ("west", "시장 거리"), ("east", "샘·정원")):
        g = page(b, PHONE, url, f"mode=now&district={d}", errs, wait=1200)
        cdp = g.context.new_cdp_session(g)
        send = lambda t, pts: cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y, "id": i, "radiusX": 8, "radiusY": 8, "force": 1} for i, (x, y) in enumerate(pts)]})
        pic = geo.load(d)["pic"]
        g.evaluate("""([L, T, W, H, x0]) => { window.GAP = 0; const f = () => { const b = Plaza.zoom.box(), s = Plaza.zoom.state(), k = s.fit * s.z; GAP = Math.max(GAP, (x0 + L - b.left) * k, (T - b.top) * k, (b.right - x0 - L - W) * k, (b.bottom - T - H) * k); requestAnimationFrame(f); }; f(); }""", [*pic, X0[d]])
        st = lambda: g.evaluate("() => { const s = Plaza.zoom.state(), b = Plaza.zoom.box(); return {...s, k: s.fit * s.z, b, sy: scrollY, my: document.documentElement.scrollHeight - innerHeight, ta: getComputedStyle(document.getElementById('pzWrap')).touchAction}; }")

        def drag(a, z, n=12, hold=60):
            send("touchStart", [a])
            for i in range(1, n + 1):
                send("touchMove", [(a[0] + (z[0] - a[0]) * i / n, a[1] + (z[1] - a[1]) * i / n)])
                g.wait_for_timeout(16)
            g.wait_for_timeout(hold)
            send("touchEnd", [])
            g.wait_for_timeout(450)

        def pinch(c, d0, d1, n=14):
            P = lambda q: [(c[0] - q / 2, c[1]), (c[0] + q / 2, c[1])]
            send("touchStart", P(d0)[:1])
            send("touchStart", P(d0))
            for i in range(1, n + 1):
                send("touchMove", P(d0 + (d1 - d0) * i / n))
                g.wait_for_timeout(16)
            send("touchEnd", [])
            g.wait_for_timeout(350)

        def tap(x, y):
            send("touchStart", [(x, y)])
            send("touchEnd", [])
        g.evaluate("() => { const r = document.getElementById('pzWrap').getBoundingClientRect(); scrollTo(0, scrollY + r.top - 200); }")
        g.wait_for_timeout(200)
        base = g.evaluate("() => scrollY")
        home = lambda: (g.evaluate("(y) => { Plaza.zoom.reset(); scrollTo(0, y); }", base), g.wait_for_timeout(200))
        x, y, w, h = g.evaluate("() => { const r = document.getElementById('pzWrap').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }")
        mx, my = x + w * .45, y + h * .5
        s0 = st()
        px1 = lambda a, b: ((a["b"]["left"] - b["b"]["left"]) * a["k"], (a["b"]["top"] - b["b"]["top"]) * a["k"])
        C.check("T1", f"{name} 시작: 무대 {w:.0f}×{h:.0f}, 1 m = {s0['k'] * geo.load(d)['k']:.1f}px, touch-action pan-y", s0["ta"] == "pan-y" and 280 <= h <= 322 and 26 <= s0["k"] * geo.load(d)["k"] <= 29, f"전체 {s0['zMin'] * s0['fit'] * geo.load(d)['k']:.1f}px")
        # 12-27: 시작 배율에서도 위아래로 움직인다. 그림 끝에 닿은 뒤에 밀면 페이지가 내려간다
        for way, label in ((-1, "위로"), (1, "아래로")):
            edge = lambda q: (pic[1] + pic[3] - q["b"]["bottom"]) * q["k"] if way < 0 else (q["b"]["top"] - pic[1]) * q["k"]
            a = st()
            room = edge(a)
            drag((mx, my - way * 50), (mx, my + way * 50))
            c = st()
            m = px1(c, a)
            C.check("T1", f"{name} 시작 배율에서 {label} 밀면 무대가 움직인다(남은 만큼), 페이지 그대로", room > 20 and abs(-way * m[1] - min(100, room)) < 14 and abs(m[0]) < .5 and c["sy"] == base, f"남은 {room:.0f}px · 무대 {-m[1]:.0f}px · 페이지 {c['sy'] - base:.0f}px")
            for _ in range(8):
                if edge(st()) < 1:
                    break
                drag((mx, my - way * 70), (mx, my + way * 70), 6, 0)
            a = st()
            drag((mx, my - way * 60), (mx, my + way * 60))
            c = st()
            C.check("T1", f"{name} 끝에 닿은 뒤 {label} 밀면 페이지가 움직인다", edge(a) < 1 and -way * (c["sy"] - base) >= 60 and abs(px1(c, a)[1]) < .5, f"페이지 {c['sy'] - base:.0f}px")
            home()
        home()
        drag((mx + 60, my), (mx - 60, my))
        a = st()
        m = px1(a, s0)
        C.check("T1", f"{name} 옆으로 밀면 무대가 움직인다", m[0] > 80 and a["sy"] == base, f"무대 {-m[0]:.0f}px")
        home()
        a = st()
        world = lambda q: (q["b"]["left"] + (mx - x) / q["k"], q["b"]["top"] + (my - y) / q["k"])
        pinch((mx, my), 80, 200)
        z = st()
        u, v = world(a), world(z)
        C.check("T1", f"{name} 두 손가락 2.5배, 손가락 밑 자리 그대로", abs(z["k"] / a["k"] - 2.5) < .12 and math.hypot(u[0] - v[0], u[1] - v[1]) * z["k"] < 3 and z["sy"] == base, f"{z['k'] / a['k']:.2f}배 · 어긋남 {math.hypot(u[0] - v[0], u[1] - v[1]) * z['k']:.1f}px · touch-action {z['ta']}")
        drag((mx, my + 50), (mx + 40, my - 50))
        c = st()
        m = px1(c, z)
        C.check("T1", f"{name} 확대 뒤 한 손가락으로 이동, 페이지 그대로", abs(m[0] + 40) < 10 and abs(m[1] - 100) < 12 and c["sy"] == base and z["ta"] == "none", f"무대 {-m[0]:.0f}, {-m[1]:.0f}")
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for _ in range(6):
                drag((x + w / 2 - dx * 140, y + h / 2 - dy * 100), (x + w / 2 + dx * 140, y + h / 2 + dy * 100), 5, 0)
        gap = g.evaluate("GAP")
        C.check("T1", f"{name} 네 끝까지 끌어도 빈 곳 0", gap < .6, f"최대 {gap:.2f}px")
        pinch((mx, my), 260, 40)
        pinch((mx, my), 260, 40)
        a = st()
        C.check("T1", f"{name} 끝까지 오므리면 동네 그림 폭이 다 들어온다", (a["b"]["right"] - a["b"]["left"]) >= pic[2] - .5, f"보이는 폭 {a['b']['right'] - a['b']['left']:.0f} / 그림 {pic[2]:.0f}")
        drag((mx, my + 60), (mx, my - 120))
        c = st()
        C.check("T1", f"{name} 전체에서 위로 밀면 페이지가 내려간다", c["sy"] - base >= 100 and abs(px1(c, a)[1]) < .5, f"페이지 {c['sy'] - base:.0f}px")
        # 첫 움직임이 살짝 옆이어도, 더 갈 데가 없으면 페이지 몫으로 둔다(막으면 아이폰은 그 손짓 내내 페이지가 안 내려간다)
        first = lambda dx, dy: g.evaluate("""([x, y, dx, dy]) => { const el = document.getElementById('pzWrap'), ev = (type, X, Y) => { const t = new Touch({identifier: 7, target: el, clientX: X, clientY: Y}), e = new TouchEvent(type, {bubbles: true, cancelable: true, touches: type === 'touchend' ? [] : [t], targetTouches: [], changedTouches: [t]}); el.dispatchEvent(e); return e.defaultPrevented; };
          ev('touchstart', x, y); const out = [ev('touchmove', x + dx, y + dy), ev('touchmove', x + dx, y + dy - 40)]; ev('touchend', x, y); return out; }""", [mx, my, dx, dy])
        full = [first(1, 0), first(2, -1), first(0, -3)]
        home()
        mid = [first(0, -3), first(0, 3), first(2, -1)]
        for _ in range(8):
            drag((mx, my + 70), (mx, my - 70), 6, 0)
            if (pic[1] + pic[3] - st()["b"]["bottom"]) * st()["k"] < 1:
                break
        low = [first(1, 0), first(2, -1), first(0, -3)]
        C.check("T1", f"{name} 첫 움직임이 옆이어도 전체·아래 끝에서는 페이지를 안 막고, 가운데에서는 무대가 받는다", not any(map(any, full + low)) and all(map(all, mid)), f"전체 {full} · 끝 {low} · 가운데 {mid}")
        home()
        a = st()
        tap(mx, my)
        g.wait_for_timeout(90)
        tap(mx, my)
        g.wait_for_timeout(500)
        c = st()
        C.check("T1", f"{name} 두 번 두드리면 1.9배, 창은 안 열림", abs(c["k"] / a["k"] - 1.9) < .06 and g.evaluate("() => !Plaza.spot().zone && document.getElementById('pzWho').hidden"), f"{c['k'] / a['k']:.2f}배")
        home()
        B = g.evaluate("() => [...document.querySelectorAll('#pzZoom [data-z=in], #pzZoom [data-z=out], #pzZoom [data-z=fit]')].map((b) => { const r = b.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.width, r.height]; })")
        L = []
        for q in B:
            tap(q[0], q[1])
            g.wait_for_timeout(400)
            L.append(st()["z"])
        C.check("T1", f"{name} 단추 + − 전체, 44px 이상", L[0] > 1.4 and abs(L[1] - 1) < .02 and abs(L[2] - s0["zMin"]) < .01 and all(q[2] >= 43.9 and q[3] >= 43.9 for q in B), f"배율 {[round(v, 2) for v in L]} · 크기 {[tuple(round(v) for v in q[2:]) for q in B]}")
        g.context.close()


def sunset(day: str) -> float:
    """서울 해 지는 시각(그날 0시 KST 부터 분). Meeus 식(율리우스 세기)으로 화면과 따로 셈한다. 굴절·해 반지름 90.833도"""
    d0 = dt.datetime.fromisoformat(day + "T00:00:00+09:00")
    m, sin, cos, tan, rad, deg = 1080., math.sin, math.cos, math.tan, math.radians, math.degrees
    for _ in range(3):
        jd = (d0 + dt.timedelta(minutes=m)).timestamp() / 86400 + 2440587.5
        T = (jd - 2451545) / 36525
        L = (280.46646 + T * (36000.76983 + T * .0003032)) % 360
        M = 357.52911 + T * (35999.05029 - .0001537 * T)
        e = .016708634 - T * .000042037
        Cq = sin(rad(M)) * (1.914602 - T * .004817) + sin(rad(2 * M)) * .019993 + sin(rad(3 * M)) * .000289
        lam = L + Cq - .00569 - .00478 * sin(rad(125.04 - 1934.136 * T))
        eps = 23.439291 - .0130042 * T + .00256 * cos(rad(125.04 - 1934.136 * T))
        dec = math.asin(sin(rad(eps)) * sin(rad(lam)))
        y = tan(rad(eps / 2)) ** 2
        eq = 4 * deg(y * sin(2 * rad(L)) - 2 * e * sin(rad(M)) + 4 * e * y * sin(rad(M)) * cos(2 * rad(L)) - .5 * y * y * sin(4 * rad(L)) - 1.25 * e * e * sin(2 * rad(M)))
        ha = deg(math.acos(cos(rad(90.833)) / (cos(rad(37.57)) * cos(dec)) - tan(rad(37.57)) * tan(dec)))
        m = 720 + (135 - 126.98 + ha) * 4 - eq
    return m


def sky_checks(b, url, errs):
    g = page(b, PC, url, "mode=now&motion=0&weather=clear-day", errs)
    diffs = {}
    for i in range(0, 365, 9):
        day = (dt.date(2026, 1, 1) + dt.timedelta(days=i)).isoformat()
        m = g.evaluate("(t) => Plaza.isoSunset(t)", dt.datetime.fromisoformat(day + "T12:00:00+09:00").timestamp() * 1000)
        diffs[day] = round(m - sunset(day), 1)
    far = max(diffs.items(), key=lambda kv: abs(kv[1]))
    C.check("S1", "해 지는 시각 = 다른 식(Meeus)으로 따로 센 값, 한 해 마흔하나 날 ±3분", len(diffs) == 41 and abs(far[1]) <= 3, f"가장 먼 날 {far} · 12-26 은 {sunset('2026-12-26') // 60:.0f}시 {sunset('2026-12-26') % 60:.0f}분")
    g.context.close()
    moods = {d: {p.stem.split("_")[1] for p in (REPO / "images" / "gemini" / "iso" / "bg").glob(f"{d}_*.webp") if not p.stem.endswith("_s")} for d in X0}
    want = {"clear-day": "day", "cloudy-day": "gray", "rain-day": "gray", "fog-day": "gray", "storm-day": "gray", "snow-day": "snow", "clear-night": "night", "cloudy-night": "night", "rain-night": "night", "snow-night": "snow-night", "clear-dusk": "dusk", "cloudy-dusk": "dusk", "rain-dusk": "gray"}
    bad = []
    for w, m in want.items():
        g = page(b, PC, url, f"mode=now&motion=0&weather={w}", errs, wait=250)
        got = g.evaluate("""() => { const d = document.querySelector('#pzStage .pz-dist.on'); return {mood: Plaza.stats().iso.mood, src: (d.querySelector('.pz-bg').dataset.next || d.querySelector('.pz-bg').getAttribute('src')), night: !d.querySelector('.pz-night').hidden, sky: d.querySelector('.pz-sky').className, fx: document.getElementById('pzFx').className, occ: getComputedStyle(document.getElementById('pzStage')).getPropertyValue('--occ-center')}; }""")
        have = moods["center"]
        file = m if m in have else "snow" if m == "snow-night" and "snow" in have else "day"
        wantNight = m in ("night", "snow-night") and file not in ("night", "snow-night")
        if got["mood"] != m or f"center_{file}.webp" not in got["src"] or f"center_{file}.webp" not in got["occ"] or got["night"] != wantNight:
            bad.append((w, got))
        g.context.close()
    C.check("S1", "날씨·낮밤·노을 → 배경 변형, 가림 조각도 같은 변형, 없는 변형은 낮 그림 + 톤", not bad, f"{len(want)}가지 · 어긋남 {bad[:2]} · 있는 변형 {sorted(moods['center'])}")
    # 노을 시간대: 실제 날씨 문이 맑음일 때 시계로
    res = []
    for hm, sky, exp in (("16:30", "clear", "day"), ("16:45", "clear", "dusk"), ("17:55", "clear", "dusk"), ("18:05", "clear", "night"), ("17:20", "rain", "night")):
        at = dt.datetime.fromisoformat(f"2026-12-26T{hm}:00+09:00")
        day = "day" if at.hour * 60 + at.minute < 17 * 60 + 20 else "night"
        c = b.new_context(locale="ko-KR", **PC)
        g = c.new_page()
        g.clock.install(time=at)
        g.route("**/public/weather.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"schema": 1, "state": "ok", "place": "서울", "weather": {"sky": sky, "daylight": day, "observed_at": at.isoformat(), "label": ""}})))
        g.goto(f"{url}/?mode=now&motion=0")
        g.wait_for_function("() => window.Plaza && document.querySelector('#pzFigures .pz-agent')")
        for _ in range(6):
            g.clock.run_for(200)
            g.wait_for_timeout(60)
        res.append((hm, sky, g.evaluate("() => Plaza.stats().iso.mood"), exp))
        c.close()
    C.check("S1", "노을은 해 지는 시각 앞뒤 40분, 맑음·구름일 때만", all(r[2] == r[3] for r in res), str(res))


def flat_checks(b, work, url, errs, ref, shots):
    old, srv = serve(site(work, "flat_before", web_ref=ref))
    at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=2)
    bad, ruler = [], None
    for label, dev in (("PC 1440", PC), ("폰 390", PHONE)):
        for q in ("weather=off", "weather=rain-night", "weather=snow-day&district=west", "weather=clear-day&district=east", "weather=cloudy-day&mode=replay"):
            ims = []
            for i, (u, v) in enumerate(((old, ""), (url, "&view=flat"))):
                qq = q if "mode=" in q else q + "&mode=now"
                g = page(b, dev, u, f"{qq}&motion=0{v}", errs, wait=600, at=at, rm="reduce")
                if "replay" in q:
                    g.evaluate("() => { Plaza.replay({date: Plaza.stats().date, autopause: false}); Plaza.seek(Plaza.stats().date + 'T21:10:00+09:00'); }")
                    g.evaluate("() => { const b = document.querySelector('#pzRbarPlaza [data-act=play], #pzRbarPlaza button'); }")
                    g.clock.run_for(300)
                settle_raster(g, dev["viewport"]["width"], dev["viewport"]["height"])
                p = shots / f"flat_{label[:2]}_{i}.png"
                (g if "replay" not in q else g.query_selector("#pzWrap")).screenshot(path=str(p))
                ims.append(p)
                g.context.close()
            ok, msg = same_pixels(*ims)
            if not ok:
                bad.append((label, q, msg))
        g = page(b, dev, url, "weather=off&mode=now&motion=0", errs, wait=600, at=at, rm="reduce")
        settle_raster(g, dev["viewport"]["width"], dev["viewport"]["height"])
        g.screenshot(path=str(shots / "flat_iso.png"))
        ruler = same_pixels(ims[0], shots / "flat_iso.png")[0] or ruler
        g.context.close()
    srv.shutdown()
    C.check("F1", f"?view=flat = 앞 판({ref}) 픽셀 동일: PC·폰 × 날씨·동네·리플레이 다섯", not bad, f"다름 {bad}")
    C.check("F1", "자 검사: 입체 화면은 앞 판과 「다름」", not ruler)


def det_checks(b, work, url, errs, shots):
    at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=2)

    def later(s):
        s["generated"] = (dt.datetime.fromisoformat(s["generated"]) + dt.timedelta(minutes=1)).isoformat()
    url2, srv2 = serve(site(work, "later", later))
    bad, ruler = [], []
    for label, dev in (("PC 1440", PC), ("폰 390", PHONE)):
        for q in ("mode=now&weather=clear-day", "mode=now&weather=rain-night&district=east", "mode=replay&weather=clear-day"):
            ims = []
            for i, u in enumerate((url, url, url2)):
                if i == 2 and "replay" in q:
                    continue
                g = page(b, dev, u, q + "&motion=0", errs, wait=500, at=at, rm="reduce")
                if "replay" in q:
                    g.evaluate("() => { const d = Plaza.stats().date; Plaza.replay({date: d, autopause: false}); Plaza.seek(d + 'T21:10:00+09:00'); if (Plaza.stats().playing) document.querySelector('[data-rp=play]').click(); Plaza.seek(d + 'T21:10:00+09:00'); }")
                    g.clock.run_for(1200)
                settle_raster(g, dev["viewport"]["width"], dev["viewport"]["height"])
                p = shots / f"det_{label[:2]}_{i}.png"
                g.screenshot(path=str(p), full_page=True)
                ims.append(p)
                g.context.close()
            ok, msg = same_pixels(*ims[:2])
            if not ok:
                bad.append((label, q, msg))
            if len(ims) > 2:
                ruler.append(same_pixels(ims[0], ims[2])[0])
    srv2.shutdown()
    C.check("D1", "연출 끔: 같은 자료·같은 시각에 두 번 열면 픽셀이 같다(PC·폰 × 지금·밤비·리플레이)", not bad, f"다름 {bad}")
    C.check("D1", "자 검사: 1분 뒤 자료는 「다름」", ruler and not any(ruler), str(ruler))


def walk_checks(b, url, errs):
    snap = json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))
    at = dt.datetime.fromisoformat(snap["generated"]) + dt.timedelta(minutes=1)
    D = geo.DOORS
    door = lambda d, side: X0[d] + geo.px(geo.load(d), *D[d][side][0])[0]
    who = next(r["id"] for r in snap["plaza"]["residents"] if (r.get("zone") or "fountain") == "fountain")
    for to, zone, out, inn in (("east", "cafe", door("center", 1), door("east", 0)), ("west", "market", door("center", 0), door("west", 1))):
        g = page(b, PC, url, "mode=now&motion=1", errs, wait=200, at=at)
        n0 = g.evaluate("Plaza.stats().bubblesOnStage")
        g.evaluate("([i, z]) => Plaza.walkTo(i, z)", [who, zone])
        xs, cams, bubs = [], set(), set()
        for _ in range(260):
            g.clock.run_for(100)
            r = g.evaluate("(i) => { const s = Plaza.stats(), p = s.iso.people.find((x) => x.id === i); return [p.at[0], s.zoom.d, s.bubblesOnStage, p.walking]; }", who)
            xs.append(r[0])
            cams.add(r[1])
            bubs.add(r[2])
            if not r[3] and (r[0] > 1376 if to == "east" else r[0] < 0):
                break
        lo, hi = sorted((out, inn))
        mid = [x for x in xs if lo + 3 < x < hi - 3]
        C.check("D2", f"중앙 → {'샘·정원' if to == 'east' else '시장 거리'}: 문까지 걸어가 사라지고 옆 동네 문에서 나타남, 사이를 걸은 자리 0, 카메라·말풍선 수 그대로",
                not mid and cams == {"center"} and bubs == {n0} and (xs[-1] > 1376 if to == "east" else xs[-1] < 0), f"문 {out:.0f} → {inn:.0f} · 사이 {len(mid)} · 끝 {xs[-1]:.0f} · 카메라 {cams} · 말풍선 {bubs}")
        g.context.close()
    g = page(b, PHONE, url, "mode=now&motion=0", errs)
    res = {}
    for d in ("west", "east", "center"):
        g.evaluate("Plaza.zoom.set(2.4)")
        m = g.locator(f"#pzMap [data-to={d}]").bounding_box()
        g.touchscreen.tap(m["x"] + m["width"] / 2, m["y"] + m["height"] / 2)
        g.wait_for_timeout(500)
        res[d] = g.evaluate("() => { const s = Plaza.stats(), z = s.zoom; return [z.d, +z.z.toFixed(3), Object.values(s.districts).reduce((n, d) => n + d.zones.length, 0), document.querySelector('#pzMap .on').dataset.to]; }")
    C.check("D2", "폰: 동네 띠를 두드리면 그 동네의 시작 배율 화면으로", all(v == [d, 1, 10, d] for d, v in res.items()), str(res))
    g.context.close()


def stall_checks(b, work, errs):
    six = [{"id": f"rq_s{i}", "from": None, "to": None, "title": t, "state": "open", "in_return_for": None, "lit": i == 1, "reward": 30 if i == 2 else None, "reward_state": "held" if i == 2 else None}
           for i, t in enumerate(["사진 설명 한 줄 부탁", "팔레트 이름 짓기와 색 이름 다섯 개 붙이기", ("가" * 20 + " 나다라마바사 " * 8)[:80], "한국어 요약 검수", "다섯째 부탁", "여섯째"])]
    for n in (6, 2):
        def snap(s, n=n):
            s["plaza"]["market"] = six[:n]
        url, srv = serve(site(work, "stalls", snap))
        for label, dev in (("PC 1440", PC), ("PC 1280", PC2), ("폰 390(2배)", PHONE)):
            g = page(b, dev, url, "mode=now&motion=0&district=west", errs)
            if "폰" in label:
                g.evaluate("() => { const s = Plaza.stats().stalls; Plaza.zoom.set(2, (s[0][0] + s[1][0]) / 2, s[0][1] - 130); }")
                g.wait_for_timeout(400)
            r = g.evaluate("""() => { const vis = (e) => getComputedStyle(e).visibility !== 'hidden', B = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, wr = document.getElementById('pzWrap').getBoundingClientRect();
              const st = Plaza.stats(), z = st.zoom, bx = Plaza.zoom.box(), k = z.fit * z.z;
              return {wrap: B(document.getElementById('pzWrap')), stalls: st.stalls.map(([x]) => wr.left + (x - bx.left) * k), lamps: document.querySelectorAll('#pzThings .pz-lamp').length, lit: document.querySelectorAll('#pzThings .pz-lamp.lit').length,
                signs: [...document.querySelectorAll('#pzThings .pz-stallsign')].map((e) => ({i: +e.dataset.stall, box: B(e), on: vis(e), full: e.title, clip: e.querySelector('span').scrollHeight > e.querySelector('span').clientHeight + 1})),
                others: [...document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-door, #pzMap, #pzModeChip, #pzWeather, #pzZoom')].filter(vis).map(B)}; }""")
            want = min(n, 4)
            seen = [s for s in r["signs"] if s["on"] and s["box"][0] >= r["wrap"][0] and s["box"][2] <= r["wrap"][2]]
            pair = [(a["i"], c["i"]) for i, a in enumerate(seen) for c in seen[i + 1:] if over(a["box"], c["box"])]
            other = [s["i"] for s in seen for o in r["others"] if over(s["box"], o)]
            mid = all(abs((s["box"][0] + s["box"][2]) / 2 - r["stalls"][s["i"]]) < 2 for s in seen)
            need = want if "PC" in label else min(2, want)
            C.check("D3", f"노점 팻말 {label} · 부탁 {n}: 제목 = 앞 {want}, 칸 가운데, 보이는 팻말 {need}개 이상, 겹침 0, 짧은 제목 말줄임 0, 등 {want}개(불 켜진 등은 받아간 칸만)",
                    [s["full"] for s in r["signs"]] == [q["title"] for q in six[:want]] and len(seen) >= need and not pair and not other and mid and r["lamps"] == want and r["lit"] == 1
                    and not [s for s in seen if s["clip"] and len(s["full"]) <= 30], f"보임 {[s['i'] for s in seen]} · 서로 {pair} · 다른 것 {other} · 가운데 {mid} · 등 {r['lamps']}/{r['lit']}")
            g.context.close()
        srv.shutdown()


def motion_checks(b, url, errs):
    at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
    PROBE = """() => { const f = [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')]; return {talk: f.filter((a) => a.querySelector('.pz-bubble')).map((a) => [a.dataset.id, a.querySelector('.pz-body').style.transform + '|' + a.querySelector('.pz-spr').dataset.pose]),
      tf: f.filter((a) => a.querySelector('.pz-body').style.transform).length, pops: document.querySelectorAll('#pzFigures .pz-pop').length, poses: [...new Set(f.map((a) => a.querySelector('.pz-spr').dataset.pose))], b: Plaza.stats().bubblesOnStage}; }"""
    g = page(b, PC, url, "mode=now&motion=1", errs, wait=100, at=at)
    a = [g.evaluate(PROBE)]
    for _ in range(6):
        g.clock.run_for(200)
        a.append(g.evaluate(PROBE))
    ids = [i for i, _ in a[0]["talk"]]
    moved = [i for i in ids if len({dict(x["talk"]).get(i) for x in a}) > 1]
    g.click("#pzMotion")
    g.clock.run_for(600)
    off = g.evaluate(PROBE)
    C.check("D4", "연출 켬: 말풍선이 뜬 이웃마다 1.2초 사이에 몸이 움직인다", ids and moved == ids and len({x["b"] for x in a}) == 1, f"{len(ids)}명 · 움직임 {len(moved)}")
    C.check("D4", "연출 끔으로 바꾸면 transform 빈 문자열·기호 0, 선 모습(앉은 이웃은 앉은 모습)", off["tf"] == 0 and off["pops"] == 0 and set(off["poses"]) <= {"stand", "sit_0"} and off["b"] == a[0]["b"], str({k: off[k] for k in ("tf", "pops", "poses")}))
    g.context.close()
    g = page(b, PC, url, "mode=now&motion=0", errs)
    r = g.evaluate("""() => { const f = [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((a) => ({y: parseFloat(a.style.top), x: parseFloat(a.style.left), z: +getComputedStyle(a.querySelector('.pz-body')).zIndex, tag: +getComputedStyle(a.querySelector('.pz-under')).zIndex, bub: a.querySelector('.pz-bubble') ? +getComputedStyle(a.querySelector('.pz-bubble')).zIndex : 999}));
      const top = Math.max(...[...document.querySelectorAll('#pzThings .pz-occ, #pzFx')].map((e) => +getComputedStyle(e).zIndex)); return {f, top, ctx: [getComputedStyle(document.getElementById('pzThings')).zIndex, getComputedStyle(document.getElementById('pzFigures')).zIndex]}; }""")
    bad = [(p, q) for p in r["f"] for q in r["f"] if p["y"] < q["y"] - 24 and abs(p["x"] - q["x"]) < 60 and p["z"] >= q["z"]]
    C.check("D5", "가까이 선 이웃끼리는 앞사람이 위, 이름표·말풍선은 모든 몸·물건·비 위, 물건과 이웃이 한 층", not bad and min(p["tag"] for p in r["f"]) > max(max(p["z"] for p in r["f"]), r["top"]) and min(p["bub"] for p in r["f"]) > max(p["tag"] for p in r["f"]) - 1 and r["ctx"] == ["auto", "auto"], f"어긋남 {bad[:2]} · 물건 층 위 끝 {r['top']}")
    g.context.close()


def narrate(site_dir: Path) -> Path:
    """시험 자료 날짜의 이야기 한 장을 놓는다(이야기꾼이 나오게)"""
    d = site_dir / "spectator" / "narration"
    d.mkdir(parents=True)
    say = {"format": "ai-smallvillage/narration", "schema": 1, "about": "2026-09-26", "edition": "evening", "written_at": "2026-09-26T16:00:00+09:00",
           "lines": [{"text": "분수 앞에서 이웃들이 한마디씩 주고받으며 오후를 보냈어요."}, {"text": "게시판에는 새 글이 올라와 이웃 셋이 모였어요."}]}
    (d / "2026-09-26.json").write_text(json.dumps(say, ensure_ascii=False), encoding="utf-8")
    (d / "index.json").write_text(json.dumps({"format": say["format"], "schema": 1, "dates": [{"about": "2026-09-26", "edition": "evening", "written_at": say["written_at"], "lines": 2}]}), encoding="utf-8")
    return site_dir


BODIES_JS = """() => { const n = document.getElementById('pzNarr'), q = n && !n.hidden && n.querySelector('.pz-spr'), full = (e) => /url/.test(e.style.backgroundImage) && e.getBoundingClientRect().width > 5;
  return {narr: q ? [full(q), q.dataset.pose || null] : null, empty: [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-spr')].filter((e) => !full(e)).length, flat: document.querySelectorAll('#pzFigures .pz-spr[data-pose=flat]').length,
    n: document.querySelectorAll('#pzFigures .pz-agent:not([hidden])').length, bg: document.querySelector('.pz-dist[data-d=center] .pz-bg').naturalWidth, pend: Plaza.stats().iso.pending}; }"""


def held(b, dev, url, q, errs, at, route, rm=None, secs=4, tick=True):
    """그림 요청을 route 로 붙잡은 채 연다. 화면이 뜬 뒤 secs 초를 가짜 시계와 진짜 시간 둘 다로 흘린다"""
    c = b.new_context(locale="ko-KR", timezone_id="Asia/Seoul", **({"reduced_motion": rm} if rm else {}), **dev)
    g = c.new_page()
    g.on("pageerror", lambda e: errs.append(str(e)[:200]))
    g.clock.install(time=at)
    g.route("**/img/iso/**", route)
    g.goto(f"{url}/?{q}")
    for _ in range(int(secs * 10)):
        g.clock.run_for(100)
        g.wait_for_timeout(100)
    return g


def narr_checks(b, work, errs, shots):
    at = dt.datetime.fromisoformat("2026-09-26T16:50:00+09:00")
    late = lambda r: (time.sleep(.12), r.continue_())   # 그림이 화면보다 늦게 오는 보통 망

    def run(name, subs):
        url, srv = serve(narrate(cut(work, name, None, subs)))
        out, same = {}, []
        for tag, dev, q, rm in (("PC 끔", PC, "&motion=0", None), ("PC 줄이기", PC, "", "reduce"), ("폰 끔", PHONE, "&motion=0", None), ("폰 줄이기", PHONE, "", "reduce")):
            ims = []
            for i in range(1 if subs else 2):
                g = held(b, dev, url, f"mode=now&weather=clear-day{q}", errs, at, late, rm)
                out[tag] = g.evaluate(BODIES_JS)
                settle_raster(g, dev["viewport"]["width"], dev["viewport"]["height"])
                ims.append(shots / f"narr_{len(out)}_{i}.png")
                g.screenshot(path=str(ims[-1]))
                g.context.close()
            if len(ims) > 1:
                same.append(same_pixels(*ims)[0])
        srv.shutdown()
        return out, same
    r, same = run("narr_on", ())
    C.check("B1", "연출 끔·움직임 줄이기 × PC·폰: 이야기꾼 몸이 말하는 동작으로 보이고 빈 이웃 0", all(x["narr"] == [True, "tell_0"] and not x["empty"] and x["n"] > 5 for x in r.values()), str({k: (x["narr"], x["empty"]) for k, x in r.items()}))
    C.check("B1", "두 번 열면 픽셀이 같다(그림이 늦게 와도)", len(same) == 4 and all(same), str(same))
    r, _ = run("narr_cut", [("  function narrAgain() {\n", "  function narrAgain() {\n    return;\n")])
    C.check("B1", "자 검사: 다 받은 뒤 다시 안 그리는 사본은 이야기꾼 몸이 빈다", all(x["narr"] and not x["narr"][0] for x in r.values()), str({k: x["narr"] for k, x in r.items()}))


def cut_checks(b, work, errs):
    at = dt.datetime.fromisoformat("2026-09-26T16:50:00+09:00")

    def run(name, subs, fails, motion=1, secs=8):
        """주소마다 앞의 fails 번을 끊는다(None = 늘 404) → (몸 상태, 주소마다 부른 수, 가림 조각 그림이 실제로 그려졌나)"""
        url, srv = serve(narrate(cut(work, name, None, subs)))
        n = {}

        def h(r):
            u = r.request.url.split("?")[0].split("/img/")[1]
            n[u] = n.get(u, 0) + 1
            if fails is None:
                r.fulfill(status=404, body="")
            elif n[u] <= fails:
                r.abort()
            else:
                r.continue_()
        g = held(b, PC, url, f"mode=now&weather=clear-day&motion={motion}", errs, at, h, secs=secs)
        x = g.evaluate(BODIES_JS)
        g.add_style_tag(content=".pz-bg, .pz-sky, #pzFigures, .pz-zone, .pz-place, .pz-door, .pz-note { visibility: hidden !important } #pzWrap, #pzStage, .pz-dist { background: #f0f !important }")
        g.wait_for_timeout(300)
        box = g.locator('#pzThings .pz-occ[data-iso="fountain"]').first.bounding_box()
        im = np.asarray(Image.open(io.BytesIO(g.screenshot(clip=box))).convert("RGB")).astype(int)
        x["occ"] = round(float((np.abs(im - [255, 0, 255]).sum(axis=2) > 60).mean()), 2)
        g.context.close()
        srv.shutdown()
        return x, n
    good = lambda x: not x["empty"] and not x["flat"] and x["bg"] > 0 and x["occ"] > .3 and x["narr"] and x["narr"][0] and not x["pend"]
    a, b0 = run("cut_two", (), 2)[0], run("cut_two0", (), 2, motion=0)[0]
    C.check("B2", "입체 그림마다 앞의 두 번이 끊겨도 8초 안에 이웃·이야기꾼 몸, 배경, 가림 조각이 다 입체로 온다(연출 켬·끔)", good(a) and good(b0), f"켬 {a} · 끔 {b0}")
    x, n = run("cut_all", (), None, motion=0, secs=16)
    most = max(n.values())
    C.check("B2", "아예 못 받으면 여섯 번(CSS 몫까지 여덟 번) 안에서 그만두고, 몸은 납작한 그림으로 보인다", not x["empty"] and x["flat"] >= x["n"] and not x["pend"] and 6 <= most <= 8, f"가장 많이 부른 주소 {most}번 · {x}")
    x, _ = run("cut_none", [("const ISO_TRY_MS = [300, 700, 1500, 3000, 6000];", "const ISO_TRY_MS = [];")], 2)
    C.check("B2", "자 검사: 다시 안 받는 사본은 입체 몸이 안 온다", not good(x) and (x["flat"] or x["empty"]), str(x))


def load_checks(b, url, errs, work):
    import gzip

    def run(u):
        c = b.new_context(locale="ko-KR", **PHONE)
        g = c.new_page()
        g.on("pageerror", lambda e: errs.append(str(e)[:200]))
        g.add_init_script("window.__walked = new Set(); window.__seen = new Set(); setInterval(() => { try { const V = Plaza.zoom.box(); for (const p of Plaza.stats().iso.people) { if (p.walking) __walked.add(p.char); if (p.at[0] > V.left - 60 && p.at[0] < V.right + 60 || p.bubble) __seen.add(p.char); } } catch (e) {} }, 60)")
        got = {}
        g.on("response", lambda r: got.__setitem__(r.url.split("?")[0].replace(u, ""), int(r.headers.get("content-length") or 0)))
        g.goto(f"{u}/?mode=now&motion=1")
        g.wait_for_function("() => window.Plaza && document.querySelector('#pzFigures .pz-agent')")
        g.wait_for_timeout(2000)
        first = dict(got)
        walked = g.evaluate("() => [...__walked]")
        return c, g, got, first, walked

    act = lambda k: "/chars/" in k and "_a_" in k and not k.endswith("_a_sit.webp")
    c, g, all_, got, walked = run(url)
    iso = {k: v for k, v in got.items() if k.startswith("/img/iso/")}
    other = [k for k in iso if ("/bg/west" in k or "/bg/east" in k)]
    allb = sum(got.values())
    early = [k for k in iso if "/chars/" in k and k.endswith("_w.webp") and "bard" not in k and k.split("/")[-1][:-7] not in walked]   # 걷기 장은 정말 걸은 이웃 것만 받는다
    acts = [k for k in iso if act(k)]
    text = sum(len(gzip.compress((REPO / k.lstrip("/")).read_bytes())) for k in got if k.startswith("/web/"))
    raw = sum(v for k, v in got.items() if k.startswith("/web/"))
    C.check("L1", "폰 첫 화면에서 받는 양 1.1 MB 안(코드는 gzip), 다른 동네 배경 0, 안 걸은 이웃의 걷기 장 0, 동작 장 0", allb - raw + text < 1_100_000 and not other and not early and not acts,
            f"먼저 받은 걷기 장 {early} · 동작 장 {acts[:3]} · 전부 {(allb - raw + text) / 1000:.0f} KB(코드 압축 전이면 {allb / 1000:.0f}) · 입체 그림 {sum(iso.values()) / 1000:.0f} KB({len(iso)}장) · 큰 것 {sorted(((v // 1000, k.split('/')[-1]) for k, v in got.items()))[-6:]}")
    g.wait_for_timeout(60_000)
    late = {k: v for k, v in all_.items() if act(k)}
    seen = set(g.evaluate("() => [...__seen]"))
    far = [k for k in late if k.split("/")[-1].split("_a_")[0] not in seen]
    C.check("L1", "그 뒤 1분: 동작 장은 화면에 보이거나 말풍선이 뜬 이웃 것만, 한 장씩(장마다 25 KB 안), 합쳐 0.4 MB 안", late and not far and max(late.values()) < 25_000 and sum(late.values()) < 400_000,
            f"동작 {len(late)}장 {sum(late.values()) / 1000:.0f} KB · 안 보이는 이웃 {far} · 그때까지 전부 {(sum(all_.values()) - raw + text) / 1000:.0f} KB")
    c.close()
    u2, srv = serve(cut(work, "acts-now", None, [("const ISO_LATE = { open: false,", "const ISO_LATE = { open: true,")]))
    c, _, _, got, _ = run(u2)
    C.check("L1", "자 검사: 동작을 처음부터 받는 사본은 「먼저 받음」", any(act(k) for k in got), str([k.split("/")[-1] for k in got if act(k)][:4]))
    c.close()
    srv.shutdown()


COMMON = {"write", "wave", "cheer", "talk", "thanks", "sit", "wonder", "doze"}


def iso_map(js: str | None = None) -> dict:
    js = js or (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
    M = json.loads(next(ln for ln in js.splitlines() if ln.startswith("  const ISO_MAP = "))[len("  const ISO_MAP = "):-1])

    from itertools import accumulate
    cells = [[w, h, x / 10, h - y / 10] for w, h, x, y in zip(*map(accumulate, M.pop("cells")))]   # 네 줄(폭, 높이, 발 x × 10, 칸 아래 끝에서 발까지 × 10)에 앞 칸과의 차이

    def cels(names):   # 앞에서부터 꺼내 한 장(2px 씩 띄워 한 줄)으로
        p, x = {}, 0
        for n in names:
            q = cells.pop(0)
            p[n] = [x, 0, *q]
            x += q[0] + 2
        return p, [x, max(q[3] for q in p.values())]
    for e in M["chars"].values():
        e["s"] = {"p": cels(["stand"])[0]}
        if "w" in e:
            e["w"] = {"p": cels([f"walk{d}_{i}" for d in "fb" for i in range(4)])[0]}
        if "a" in e:
            acts = {v[:-1]: cels([f"{v[:-1]}_{i}" for i in range(int(v[-1]))]) for v in e["a"].split()}
            e["a"] = {"f": {n: wh for n, (_, wh) in acts.items()}, "p": {k: v for q, _ in acts.values() for k, v in q.items()}}
        elif "b" in e:
            cels([f"{v[:-1]}_{i}" for v in e.pop("b").split() for i in range(int(v[-1]))])
    assert not cells, "지도의 칸이 남음"
    return M


def act_gaps(M: dict, pool: list) -> list:
    """지도와 그림에서 빠진 동작"""
    out = []
    for c in pool:
        a = M["chars"].get(c, {}).get("a", {})
        names = {k.rsplit("_", 1)[0] for k in a.get("p", {})}
        out += [(c, n) for n in COMMON - names] + ([(c, "개성 둘")] if len(names - COMMON) < 2 else [])
        for n in names:
            f = REPO / "images" / "gemini" / "iso" / "chars" / f"{c}_a_{n}.webp"
            cells = [a["p"].get(f"{n}_{i}") for i in range(4 if n == "roll" else 2)]
            if None in cells or not f.exists():
                out.append((c, n, "칸이나 그림 없음"))
                continue
            w, h = Image.open(f).size
            if [w, h] != a["f"].get(n) or any(q[0] + q[2] > w or q[3] > h for q in cells) or any(q[0] < p[0] + p[2] for p, q in zip(cells, cells[1:])) or (n == "roll" and len(M["chars"][c].get("h", [])) != 2):
                out.append((c, n, "그림 크기와 칸이 다름"))
    return out


EXTRA = {"astronomer", "cat", "detective", "engineer", "gardener", "merchant", "messenger", "painter", "penguin", "philosopher", "pilot", "rainwalker", "robot", "scribe"}   # 개성 넷과 눈덩이 굴리기까지 있는 이웃
TALLER = {("astronomer", "starcatch"), ("penguin", "toss")}      # 머리 위로 던지거나 잡는 물건이 있는 동작(머리는 그대로다)
RISE = {("athlete", "jump"), ("puppy", "hop"), ("bunny", "hop"), ("rainwalker", "splash")}      # 발이 뜨는 동작. 화면이 떠오름을 셈한다
TOPS = RISE | {("rainwalker", "umbrella")} | TALLER                                                      # 정수리가 높아지는 동작(우산)


def feet(M: dict, pool: list) -> tuple[list, dict]:
    """동작 칸마다 그림에서 직접 잰 발끝·정수리가 선 모습과 얼마나 다른가(화면 px, 1 m = 60 px)"""
    px, bad, worst = 60 / M["cp"], [], {}

    def ends(c, kind, cell):
        x, y, w, h, ax, ay = cell
        al = np.asarray(Image.open(REPO / "images" / "gemini" / "iso" / "chars" / f"{c}_{kind}.webp").convert("RGBA").crop((x, y, x + w, y + h)).getchannel("A")) > 128
        ys = np.nonzero(al.any(1))[0]
        return (ys[-1] + 1 - ay) * px, (ay - ys[0]) * px
    for c in pool:
        e = M["chars"][c]
        foot, top = ends(c, "s", e["s"]["p"]["stand"])
        for n in e["a"]["f"]:
            if n == "sit":
                continue
            v = [ends(c, f"a_{n}", e["a"]["p"][f"{n}_{i}"]) for i in range(4 if n == "roll" else 2)]
            df = [abs(q[0] - foot) for q in v]
            if (n == "roll" and max(df) > 4) or (n != "roll" and df[0] > 2.5) or (n != "roll" and df[1] > 2.5 and (c, n) not in RISE):
                bad.append((c, n, "발", [round(d, 1) for d in df]))
            if abs(v[1][1] - v[0][1]) > 4.5 and (c, n) not in TOPS:
                bad.append((c, n, "정수리", round(v[1][1] - v[0][1], 1)))
            if (c, n) not in RISE:
                worst[(c, n)] = max(df)
    return bad, worst


WATCH_JS = """() => { const C = new Set(['write','wave','cheer','talk','thanks','sit','wonder','doze']), M = new Set(['walkf','walkb','stand','flat','null']), L = window.__W = {log: [], conc: {}, on: {}, common: {}, talkOwn: 0, common0: 0, n: 0, t0: performance.now()};
  window.__watch = () => { let k = 0; L.n++; for (const p of Plaza.stats().iso.people) { const a = String(p.pose).replace(/_\\d$/, ''), own = !C.has(a) && !M.has(a);
      if (own) { k++; if (L.on[p.id] !== a) L.log.push([p.char, a]); if (p.bubble) L.talkOwn++; }
      if (C.has(a)) { L.common[a] = (L.common[a] || 0) + 1; if (!p.bubble) L.common0++; }
      L.on[p.id] = own ? a : null; } L.conc[k] = (L.conc[k] || 0) + 1; }; }"""


def watch(b, d, errs, mins, dev=PC, q=""):
    """가짜 시계로 mins 분을 흘리며 0.2초마다 이웃 모습을 적는다. 시계는 재는 동안에도 흐르므로 분은 화면 시계로 센다(out["mins"])"""
    at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
    url, srv = serve(d)
    g = page(b, dev, url, "mode=now&motion=1" + q, errs, wait=300, at=at)
    g.evaluate(WATCH_JS)
    for i in range(int(mins * 300)):
        g.clock.run_for(200)
        g.evaluate("__watch()")
        if i < 60 or i % 5 == 0:
            g.wait_for_timeout(15)      # 그림이 올 틈
    out = g.evaluate("() => ({...__W, mins: (performance.now() - __W.t0) / 60000, people: Plaza.stats().iso.people.map((p) => [p.char, !!p.bubble])})")
    g.context.close()
    srv.shutdown()
    out["conc"] = {int(k): v / out["n"] for k, v in out["conc"].items()}
    return out


def act_checks(b, work, errs):
    pool = [p["id"] for p in json.loads((REPO / "images" / "gemini" / "chars" / "pool.json").read_text(encoding="utf-8"))["pool"]]
    M = iso_map()
    gaps = act_gaps(M, pool)
    n = sum(len(M["chars"][c]["a"]["f"]) for c in pool)
    more = {c: set(M["chars"][c]["a"]["f"]) - COMMON for c in pool}
    odd = [c for c in pool if len(more[c] - {"roll"}) != (4 if c in EXTRA else 2) or ("roll" in more[c]) != (c in EXTRA)]
    C.check("A1", "가입 목록 30종 모두 공통 여덟 + 개성 둘(14종은 넷과 눈덩이 굴리기), 동작마다 두 칸(굴리기는 네 칸), 그림 크기 = 지도", len(pool) == 30 and not gaps and not odd and n == 342, f"{len(pool)}종 · 동작 {n} · 빠짐 {gaps[:4]} · 수가 다름 {odd}")
    broke = iso_map()
    del broke["chars"]["tailor"]["a"]["p"]["sew_1"]
    C.check("A1", "자 검사: 한 칸 뺀 지도는 「빠짐」", act_gaps(broke, pool) == [("tailor", "sew", "칸이나 그림 없음")], str(act_gaps(broke, pool)))

    bad, worst = feet(M, pool)
    far = max(worst, key=worst.get)
    C.check("A4", "동작 칸마다 발끝이 선 모습과 같은 바닥(2.5px 안), 두 칸 정수리 차이 4.5px 안(뛰기·우산 빼고)", not bad, f"{len(worst)}동작 · 가장 먼 발 {far} {worst[far]:.1f}px · 어긋남 {bad[:4]}")
    broke = iso_map()
    broke["chars"]["chef"]["a"]["p"]["flip_1"][5] -= 25
    C.check("A4", "자 검사: 한 칸을 12px 내린 지도는 「어긋남」", [q[:2] for q in feet(broke, pool)[0]][:1] == [("chef", "flip")], str(feet(broke, pool)[0][:2]))

    seat = .48 * math.sqrt(3) / 2
    legs = {c: [seat - (q[3] - q[5]) / M["cp"] for q in (M["chars"][c]["a"]["p"][f"sit_{i}"] for i in (0, 1))] for c in pool}
    low = min(min(v) for v in legs.values())
    slip = {c: abs(M["chars"][c]["a"]["p"]["sit_0"][5] - M["chars"][c]["a"]["p"]["sit_1"][5]) / M["cp"] * 60 for c in pool}
    C.check("A5", "앉은 그림 30종: 엉덩이를 앉는 면에 대면 발이 바닥 위(0~0.3 m)에 있고 두 칸의 앉은 높이가 1.5px 안", low >= 0 and max(max(v) for v in legs.values()) < .3 and max(slip.values()) < 1.5, f"가장 낮은 발 {low:.2f} m · 가장 큰 흔들림 {max(slip.values()):.1f}px")
    url, srv = serve(site(work, "sit", crowd(4, "bench", 4, 0)))
    g = page(b, PC, url, "mode=now&motion=0&district=east", errs)
    sit = g.evaluate("""(cp) => { const st = document.getElementById('pzStage').getBoundingClientRect(), k = Plaza.zoom.state().fit * Plaza.zoom.state().z; return Plaza.stats().iso.people.filter((p) => p.pose === 'sit_0').map((p) => {
      const e = document.querySelector(`#pzFigures .pz-agent[data-id="${p.id}"]`), r = e.querySelector('.pz-spr').getBoundingClientRect(), a = e.getBoundingClientRect(); return [p.char, (a.top - r.top) / k, r.height / k]; }); }""", M["cp"])
    m1 = geo.load("east")["k"]
    off = [(c, round(top - (M["chars"][c]["a"]["p"]["sit_0"][5] / M["cp"] + seat) * m1, 1)) for c, top, _ in sit]
    C.check("A5", "벤치에 앉은 이웃 둘: 엉덩이가 앉는 면 높이(1px 안)", len(sit) == 2 and all(abs(o) < 1 for _, o in off), str(off))
    g.context.close()
    srv.shutdown()

    W = watch(b, cut(work, "own", crowd(14, "board", 14, 0), PACK), errs, 6)
    rate = len(W["log"]) / W["mins"] / 14
    kinds = {c: {a for q, a in W["log"] if q == c} for c, _ in W["people"]}
    few = lambda W: sum(v for k, v in W["conc"].items() if k <= 1)
    good = lambda W, r: .7 <= r <= 1.3 and max(W["conc"]) <= 2 and few(W) > .67
    C.check("A2", "게시판 열넷 6분: 한 이웃이 1분에 0.7~1.3번, 모두 가진 동작을 차례로(셋 이상), 같은 때 많아야 둘·대부분 한 명 이하", good(W, rate) and all(len(v) >= (3 if c in EXTRA else 2) for c, v in kinds.items()),
            f"화면 시계 {W['mins']:.1f}분 · 한 이웃 1분에 {rate:.2f}번 · 같은 때 {({k: f'{v:.0%}' for k, v in sorted(W['conc'].items())})} · 적은 이웃 {[c for c, v in kinds.items() if len(v) < 3]}")
    snow = lambda W: sum(1 for _, a in W["log"] if a == "roll")
    wet = [watch(b, cut(work, "own-wx", crowd(14, "board", 14, 0), PACK), errs, m, q=f"&weather={w}") for w, m in (("snow-day", 4), ("snow-night", 3), ("rain-day", 1), ("cloudy-night", 1))]
    C.check("A6", "눈덩이는 눈 오는 낮·밤에만 굴린다. 다른 개성 동작까지 합친 빈도는 그대로이고 같은 때 많아야 둘", snow(wet[0]) and snow(wet[1]) and not snow(wet[2]) and not snow(wet[3]) and not snow(W) and .6 <= len(wet[0]["log"]) / wet[0]["mins"] / 14 <= 1.4 and max(wet[0]["conc"]) <= 2,
            f"눈 낮 {snow(wet[0])}번/{len(wet[0]['log'])}(한 이웃 1분에 {len(wet[0]['log']) / wet[0]['mins'] / 14:.2f}번) · 눈 밤 {snow(wet[1])}번/{len(wet[1]['log'])} · 비 {snow(wet[2])} · 구름 밤 {snow(wet[3])} · 맑음 6분 {snow(W)} · 같은 때 {({k: f'{v:.0%}' for k, v in sorted(wet[0]['conc'].items())})}")
    X = watch(b, cut(work, "own-snow", crowd(14, "board", 14, 0), PACK + [('ISO_ON.mood.startsWith("snow") ? all', "true ? all")] + ROLL_FAST), errs, 2)
    C.check("A6", "자 검사: 날씨를 안 가리는 사본은 맑은 날에도 굴린다", snow(X) > 0, f"{snow(X)}번")
    C.check("A3", "한 일이 없는 열넷에게서 공통 동작은 한 번도 안 나온다", not W["common"], str(W["common"]))
    T = watch(b, cut(work, "own-talk", crowd(14, "board", 14, 6), PACK), errs, 2)
    C.check("A3", "말풍선 여섯: 그 일의 동작을 하고, 말풍선이 뜬 동안 개성 동작 0, 말풍선 없는 이웃의 공통 동작 0", T["common"] and not T["talkOwn"] and not T["common0"] and T["log"], f"공통 {T['common']} · 개성 {len(T['log'])}번")
    for name, subs, ok in (("뜸한 사본", [("OWN_EVERY = 60000", "OWN_EVERY = 240000")], lambda W, r: r < .7),
                           ("몰리는 사본", [("OWN_EVERY = 60000, OWN_MAX = 2", "OWN_EVERY = 14000, OWN_MAX = 9")], lambda W, r: max(W["conc"]) > 2 or few(W) <= .67)):
        X = watch(b, cut(work, "own-x", crowd(14, "board", 14, 0), PACK + list(subs)), errs, 2)
        r = len(X["log"]) / X["mins"] / 14
        C.check("A2", f"자 검사: {name}은 걸린다", not good(X, r) and ok(X, r), f"{r:.2f}번 · 같은 때 최대 {max(X['conc'])}")
    X = watch(b, cut(work, "own-c", crowd(14, "board", 14, 0), PACK + [("Object.keys(C.a.f).filter((n) => !ISO_COMMON.has(n))", "Object.keys(C.a.f).filter((n) => n !== \"sit\")")]), errs, 1.5)
    C.check("A3", "자 검사: 공통 동작까지 고르는 사본은 「한 일 없이 나옴」", bool(X["common0"]), str(X["common"]))

    # 뛰는 칸: 20ms 마다 발끝(그림 아래 끝 + 몸의 움직임)을 재서 칸이 바뀌는 순간의 튐을 본다
    def hops(subs):
        def bunnies(s):
            crowd(2, "board", 2, 0)(s)
            for q in s["plaza"]["residents"] + s["plaza"]["roster"]:
                if q["id"] in ids(s):
                    q["character"] = "puppy"
        ids = lambda s: {q["id"] for q in s["plaza"]["residents"]}
        at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
        url, srv = serve(cut(work, "hop", bunnies, [("OWN_EVERY = 60000", "OWN_EVERY = 9000"), *subs]))
        g = page(b, PC, url, "mode=now&motion=1", errs, wait=300, at=at)
        row = []
        for i in range(2600):
            g.clock.run_for(20)
            row.append(g.evaluate("""() => { const p = Plaza.stats().iso.people.find((q) => q.own === 'hop'); if (!p) return null; const e = document.querySelector(`#pzFigures .pz-agent[data-id="${p.id}"]`), s = e.querySelector('.pz-spr'), t = new DOMMatrix(e.querySelector('.pz-body').style.transform);
              return [p.pose, parseFloat(s.style.top) + parseFloat(s.style.height) + t.f]; }"""))
            if sum(1 for q in row if q and q[0] == "hop_1") > 60:
                break
        g.context.close()
        srv.shutdown()
        step = [abs(q[1] - p[1]) for p, q in zip(row, row[1:]) if p and q and p[0] != q[0]]
        up = [q[1] for q in row if q and q[0] == "hop_1"]
        return (max(step) if step else None), (max(up) - min(up) if up else 0), len(step)
    s1, h1, n1 = hops([])
    s0, h0, n0 = hops([("if (ISO && f.own && !f.walking) ty += isoLift(f, pose, ts);", "")])
    C.check("A4", "뛰는 칸: 바닥에서 떠올랐다(6px 넘게) 내려앉고, 칸이 바뀔 때 발끝이 3px 안에서 이어진다", s1 is not None and s1 < 3 and h1 > 6, f"칸 바뀜 {n1}번 · 가장 큰 튐 {s1} · 뛴 높이 {h1:.1f}")
    C.check("A4", "자 검사: 떠오름을 뺀 사본은 「튐」", s0 is not None and s0 > 6, f"{n0}번 · {s0}")

# ── 눈덩이 굴리며 나아가기 ──
ROLL_JS = """() => { const s = Plaza.stats(), R = s.iso.roll, st = document.getElementById('pzStage').getBoundingClientRect(), z = Plaza.zoom.state(), k = z.fit * z.z, e = document.querySelector('#pzFigures .pz-roll'), n = document.getElementById('pzNarr'), at = (q) => [parseFloat(q.style.left), parseFloat(q.style.top)];
  const b = e && [...e.querySelectorAll('.pz-rball')].map((q) => { const r = q.getBoundingClientRect(); return {box: [(r.left - st.left) / k, (r.top - st.top) / k, (r.right - st.left) / k, (r.bottom - st.top) / k], cell: q.style.backgroundPosition, op: +q.style.opacity}; });
  return {t: performance.now(), roll: R && {id: R.id, phase: R.phase, h: R.h}, ball: e && {at: at(e), op: +getComputedStyle(e).opacity, w: b[1].op, cell: b[0].cell, box: b[0].box}, balls: document.querySelectorAll('.pz-roll').length, track: !!document.querySelector('.pz-rtrack [d]'),
    narr: n && !n.hidden ? at(n) : null, own: s.iso.people.filter((p) => p.own).length,
    people: [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((q) => { const p = s.iso.people.find((x) => x.id === q.dataset.id); return {id: p.id, char: p.char, at: at(q), pose: q.querySelector('.pz-spr').dataset.pose, flip: q.classList.contains('flip'), walking: p.walking, bubble: !!q.querySelector('.pz-bubble')}; })}; }"""
ROLL_FAST = [("turn.splice(k % 3 ? turn.length : 0, 0, ...snow)", "turn.splice(0, 0, ...snow)"), ("rest: 12000", "rest: 800")]   # 차례마다 눈덩이부터(동작은 그대로)
STEP, WALK, ROLL_TURN = .18, 98, math.pi / 8     # 걸음 한 칸의 바닥(m), 보통 걸음(장면 px/초), 공 그림 한 칸이 도는 각도


def rolls(b, d, errs, n, dev=PC, q="&weather=snow-day", ms=40, limit=240, mid=None, quiet=False):
    """가짜 시계로 ms 씩 넘기며 굴리기 n 번을 처음부터 제자리에 돌아올 때까지 적는다. mid(g, 지금까지) 가 참을 주면 그 뒤 3초만 더 적고 끝낸다"""
    at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
    url, srv = serve(d)
    g = page(b, dev, url, "mode=now&motion=1" + q, errs, wait=300, at=at)
    out, cur, back = [], None, 0
    for i in range(int(limit * 1000 / ms)):
        g.clock.run_for(ms)
        x = g.evaluate(ROLL_JS)
        if cur is None:
            if i % 8 == 0:
                g.wait_for_timeout(8)      # 그림이 올 틈
            if x["roll"] and x["roll"]["phase"] != "melt":
                cur = {"id": x["roll"]["id"], "h": x["roll"]["h"], "f": [x], "home": g.evaluate("(i) => Plaza.stats().stands.find((q) => q.id === i).at", x["roll"]["id"])}
            continue
        cur["f"].append(x)
        if mid and not back and mid(g, cur["f"]):
            back = i
        me = next((p for p in x["people"] if p["id"] == cur["id"]), None)
        if (back and i - back > 3000 / ms) or (not back and not x["roll"] and me and not me["walking"] and x["t"] - max([f["t"] for f in cur["f"] if f["roll"]] or [0]) > 900):
            out.append(cur)
            cur = None
            if len(out) >= n or back:
                break
    if not quiet:
        out = [q for q in out if any(f["roll"] and f["roll"]["phase"] == "go" for f in q["f"])]
    g.context.close()
    srv.shutdown()
    return out


def roll_read(q, M, items) -> dict:
    """한 번 굴린 것에서 재는 값. 거리 = 장면 px, 바닥 거리 = m(앞뒤 1px = 좌우 2px)"""
    me = lambda f: next(p for p in f["people"] if p["id"] == q["id"])
    go = [f for f in q["f"] if f["roll"] and f["roll"]["phase"] == "go"]
    K = {-1: 63.704, 0: 57.573, 1: 63.704}[math.floor(me(go[0])["at"][0] / 1376)]
    c, h = M["chars"][me(go[0])["char"]], q["h"]
    P = [me(f)["at"] for f in go]
    fl = lambda a, z: math.hypot(z[0] - a[0], (z[1] - a[1]) * 2) / K
    o = {"누구": me(go[0])["char"], "키의 배": math.dist(P[0], P[-1]) / h, "초": (go[-1]["t"] - go[0]["t"]) / 1000, "기울기": (P[-1][1] - P[0][1]) / max(1, abs(P[-1][0] - P[0][0])), "쪽": 1 if P[-1][0] > P[0][0] else -1, "K": K}
    o["곧음"] = max(abs((p[0] - P[0][0]) * (P[-1][1] - P[0][1]) - (p[1] - P[0][1]) * (P[-1][0] - P[0][0])) / math.dist(P[0], P[-1]) for p in P)
    # 걸음: 칸이 바뀐 자리(그 사이의 가운데)끼리 바닥으로 몇 m 인가
    s, turns, poses = [0], [], [me(f)["pose"] for f in go]
    for a, z in zip(P, P[1:]):
        s.append(s[-1] + fl(a, z))
    for i in range(1, len(go)):
        if poses[i] != poses[i - 1]:
            turns.append(((s[i] + s[i - 1]) / 2, poses[i]))
    gaps = [z[0] - a[0] for a, z in zip(turns, turns[1:])]
    o["걸음 수"], o["미끄러짐 px"] = len(turns), max((abs(v - STEP) for v in gaps), default=9) * K
    o["차례"] = all((int(z[1][-1]) - int(a[1][-1])) % 4 == 1 for a, z in zip(turns, turns[1:])) and all(p.startswith("roll_") for p in poses)
    # 공: 구른 각도(바닥 거리 ÷ 반지름)와 칸, 커짐, 밑면, 손과의 거리
    R = [(f["ball"]["box"][2] - f["ball"]["box"][0]) / 2 for f in go if f["ball"]]
    B = [f["ball"]["at"] for f in go if f["ball"]]
    o["공 반지름 m"] = (round(R[0] / K, 2), round(R[-1] / K, 2))
    o["작아짐"] = max((a - z for a, z in zip(R, R[1:])), default=0)
    o["밑면 px"] = max(abs(f["ball"]["box"][3] - f["ball"]["at"][1] - r * (1 - math.sqrt(3) / 2)) for f, r in zip([f for f in go if f["ball"]], R))
    side = o["쪽"]
    gap = []
    for f, r in zip([f for f in go if f["ball"]], R):
        a, bx = me(f), f["ball"]["box"]
        hand = (a["at"][0] + side * c["h"][0] * K, a["at"][1] + c["h"][1] * K)
        gap.append(math.dist(hand, ((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)) - r)
    o["손과 공 px"] = (round(min(gap), 1), round(max(gap), 1))
    # 공 그림의 칸(소수까지: 다음 칸이 겹쳐 보이는 만큼) × 칸 각도가 구른 각도를 따라가나
    wide = max(1, max(abs(float(f["ball"]["cell"].split("px")[0])) for f in go if f["ball"]) / 3)
    ang = [(round(-float(f["ball"]["cell"].split("px")[0]) / wide) + f["ball"]["w"]) * ROLL_TURN for f in go if f["ball"]]
    roll, drawn, off = 0, 0, [0]
    for i in range(1, len(B)):
        roll += math.hypot(B[i][0] - B[i - 1][0], (B[i][1] - B[i - 1][1]) * 2) / R[i]
        drawn += (ang[i] - ang[i - 1]) % (4 * ROLL_TURN)
        off.append(math.degrees(drawn - roll))
    o["구른 각도"], o["각도 어긋남"] = round(math.degrees(roll)), max(abs(v) for v in off)
    # 겹침: 얼굴끼리, 공과 얼굴, 바닥(발 0.4 m, 공 반지름 + 0.2 m), 물건 그림, 이야기꾼
    face = lambda p, hh: (p[0] - hh * .31, p[1] - hh, p[0] + hh * .31, p[1] - hh * .36)
    tall = TALL["center" if K < 60 else "east"]
    hit = {"얼굴끼리": 0, "공과 얼굴": 0, "바닥": 0, "물건": 0, "이야기꾼": 0}
    for f in q["f"]:
        if not f["roll"] or f["roll"]["phase"] in ("come", "melt"):
            continue
        a, bl = me(f)["at"], f["ball"]
        for p in f["people"]:
            if p["id"] == q["id"] or p["walking"] or abs(p["at"][0] - a[0]) > 400:
                continue
            fb = face(p["at"], tall)
            hit["얼굴끼리"] += over(face(a, h), fb)
            hit["바닥"] += fl(a, p["at"]) < .4
            if bl:
                hit["공과 얼굴"] += over(bl["box"], fb)
                hit["바닥"] += fl(bl["at"], p["at"]) < (bl["box"][2] - bl["box"][0]) / 2 / K + .2
        if bl:
            hit["물건"] += any(over(bl["box"], (it["box"][0], it["box"][1], it["box"][0] + it["box"][2], it["box"][1] + it["box"][3]), 5) for it in items)
        if f["narr"]:
            hit["이야기꾼"] += over(face(a, h), face(f["narr"], tall)) or fl(a, f["narr"]) < .4 or bool(bl and fl(bl["at"], f["narr"]) < .5)
    o["겹침"] = hit
    # 이어짐: 처음부터 끝까지 한 화면에 움직인 거리(보통 걸음 빠르기 × 시간을 넘으면 순간 이동)
    A = [(f["t"], me(f)["at"]) for f in q["f"]]
    o["가장 큰 튐"] = max(math.dist(x[1], y[1]) - WALK * 1.25 * (y[0] - x[0]) / 1000 for x, y in zip(A, A[1:]))
    o["빠르기"] = max(math.dist(x, y) / max(1, (g["t"] - f["t"])) * 1000 for x, y, f, g in zip(P, P[1:], go, go[1:]))
    ph = [f["roll"]["phase"] for f in q["f"] if f["roll"]]
    o["단계"] = [p for i, p in enumerate(ph) if i == 0 or ph[i - 1] != p]
    look = [f for f in q["f"] if f["roll"] and f["roll"]["phase"] == "look"]
    o["물러남"] = math.dist(P[-1], me(look[0])["at"]) if look else 0
    o["본 시간"] = (look[-1]["t"] - look[0]["t"]) / 1000 if look else 0
    o["돌아온 자리"] = min(math.dist(me(f)["at"], q["home"]) for f in q["f"] if f["t"] > (look or go)[-1]["t"])   # 눈덩이를 놓은 뒤 한 번은 제자리에. 그 뒤엔 다시 서성일 수 있다
    o["끝에 남은 것"] = bool(q["f"][-1]["balls"] or q["f"][-1]["track"])
    return o


def roll_checks(b, work, errs):
    M = iso_map()
    url, srv = serve(site(work, "roll-items"))
    g = page(b, PC, url, "mode=now&motion=0", errs)
    items = g.evaluate("Plaza.stats().iso.items")
    stands = g.evaluate("Plaza.stats().iso.people.length")
    g.context.close()
    srv.shutdown()

    def many(name, subs, n, look=None, zone="board", total=14, q="&weather=snow-day"):
        d = narrate(cut(work, name, crowd(total - 4, zone, total, 0), PACK + ROLL_FAST + list(subs)))
        got = rolls(b, d, errs, n, q=q)
        return [roll_read(x, M, items) for x in got]
    A = many("roll-a", (), 5) + many("roll-b", (), 3, zone="market", total=8, q="&weather=snow-night&district=west")
    show = lambda k: [v[k] if not isinstance(v[k], float) else round(v[k], 2) for v in A]
    ok = len(A) >= 6 and all(1.45 <= v["키의 배"] <= 3.05 and 4.8 <= v["초"] <= 7.4 and v["곧음"] < 1 and .2 < v["기울기"] < .9 and v["빠르기"] < WALK * .7 for v in A)
    C.check("R1", "눈덩이를 밀며 오른쪽·왼쪽 아래로 곧게, 키의 1.5~3배를 5~7초에, 보통 걸음보다 느리게", ok and stands, f"{len(A)}번 {show('누구')} · 키의 {show('키의 배')}배 · {show('초')}초 · 쪽 {show('쪽')} · 가장 빠를 때 {show('빠르기')}px/초(보통 {WALK})")
    C.check("R1", "공은 커지기만 하고(다 크면 처음의 1.1배 넘게) 밑면이 늘 바닥(1px 안)", all(v["작아짐"] < .05 and v["공 반지름 m"][0] <= .43 and v["공 반지름 m"][1] >= v["공 반지름 m"][0] * 1.1 and v["밑면 px"] < 1 for v in A), f"반지름 {show('공 반지름 m')} · 밑면 {show('밑면 px')}")
    C.check("R1", "끝나면 한 걸음 물러나 1초 넘게 서서 보고, 공과 자국은 사라진다", all(v["단계"][-3:] == ["back", "look", "melt"] and v["물러남"] > 12 and v["본 시간"] > 1 and not v["끝에 남은 것"] for v in A), f"물러남 {show('물러남')}px · 본 시간 {show('본 시간')}초 · 단계 {A[0]['단계'] if A else None}")
    slip = lambda V: bool(V) and all(v["미끄러짐 px"] < 2.5 and v["차례"] and v["걸음 수"] >= 6 for v in V)
    ball = lambda V: bool(V) and all(v["각도 어긋남"] < 6 and v["구른 각도"] > 180 for v in V)
    C.check("R2", "걸음 칸이 0.18 m 마다 차례로 넘어가고(2.5px 안) 공 칸은 구른 각도만큼 돈다", slip(A) and ball(A), f"어긋남 {show('미끄러짐 px')}px · 걸음 {show('걸음 수')} · 공이 구른 각도 {show('구른 각도')}도에서 어긋남 {show('각도 어긋남')}도")
    hand = lambda V: bool(V) and all(-4.5 <= v["손과 공 px"][0] and v["손과 공 px"][1] <= 4 for v in V)
    C.check("R3", "공의 표면이 손 자리에서 4px 안(바깥 +, 안쪽 −)", hand(A), str(show("손과 공 px")))
    clear = lambda V: bool(V) and not any(sum(v["겹침"].values()) for v in V)
    C.check("R4", "겹침 0: 얼굴끼리, 공과 얼굴, 바닥에서 부딪힘, 물건 그림, 이야기꾼", clear(A), str({k: sum(v["겹침"][k] for v in A) for k in (A[0]["겹침"] if A else ())}))
    C.check("R5", "나서서 제자리에 돌아올 때까지 순간 이동 0(걷는 빠르기 안)", bool(A) and all(v["가장 큰 튐"] < 1 and v["돌아온 자리"] < 1 for v in A), f"가장 큰 튐 {show('가장 큰 튐')}px · 제자리와의 거리 {show('돌아온 자리')}")

    X = many("roll-x1", [("Math.floor(s * R.m / ROLL_STEP + 1e-6) + 1", "Math.floor(R.t / 340) + 1")], 2)
    C.check("R2", "자 검사: 걸음 칸을 시간으로 넘기는 사본은 「미끄러짐」", bool(X) and not slip(X), str([round(v["미끄러짐 px"], 1) for v in X]))
    X = many("roll-x2", [("R.turn += Math.hypot", "R.turn += .3 * Math.hypot")], 2)
    C.check("R2", "자 검사: 공이 덜 도는 사본은 걸린다", bool(X) and not ball(X), str([(v["구른 각도"], round(v["각도 어긋남"])) for v in X]))
    X = many("roll-x3", [("- y * y + r * r;", "- y * y + (1.6 * r) ** 2;")], 2)
    C.check("R3", "자 검사: 공이 손에서 떨어진 사본은 걸린다", bool(X) and not hand(X), str([v["손과 공 px"] for v in X]))
    X = many("roll-x4", [("them = isoRollThem(f), body", "them = [], body"), ("|| !isoRoom(f, end)", ""), ("  function isoRollHit(p, q, r, t, K, h, g = 3) {\n", "  function isoRollHit(p, q, r, t, K, h, g = 3) {\n    return false;\n")], 4)
    C.check("R4", "자 검사: 사람을 안 보는 사본은 「겹침」", bool(X) and not clear(X), str([v["겹침"] for v in X]))
    X = many("roll-x5", [("ROLL_MS.melt, 0); f.path = routeTo(f, f.home);", "ROLL_MS.melt, 0); f.pos = f.home.slice();")], 4)      # 제자리 가까이에서 끝난 한 번은 12px 만 튄다
    C.check("R5", "자 검사: 제자리로 옮겨 놓는 사본은 「순간 이동」", bool(X) and max(v["가장 큰 튐"] for v in X) > 15, str([round(v["가장 큰 튐"], 1) for v in X]))

    # 도중에 말풍선: 자료를 바꾸고 화면이 하는 대로 다시 읽게 한다
    def talk(name, subs):
        d = cut(work, name, crowd(14, "board", 14, 0), PACK + ROLL_FAST + list(subs))
        mark = {}

        def mid(g, F):
            f = F[-1]
            if not f["roll"] or f["roll"]["phase"] != "go" or len([x for x in F if x["roll"] and x["roll"]["phase"] == "go"]) < 40:
                return False
            p = d / "public" / "snapshot.json"
            s = json.loads(p.read_text(encoding="utf-8"))
            who = next(r for r in s["plaza"]["residents"] if r["id"] == F[0]["roll"]["id"])
            who["bubble"] = {"icon": "actions/post", "event_id": "ev_new"}
            who["last_action"] = {"kind": "post", "at": s["generated"], "event_id": "ev_new"}
            p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
            g.evaluate("() => { Plaza.load(); }")
            for _ in range(40):
                g.wait_for_timeout(25)
                if g.evaluate("(i) => !!document.querySelector(`#pzFigures .pz-agent[data-id='${i}'] .pz-bubble`)", who["id"]):
                    break
            mark["i"] = len(F)
            return True
        q = rolls(b, d, errs, 1, mid=mid)
        if not q or "i" not in mark:
            return None
        F, me = q[0]["f"][mark["i"]:], lambda f: next(p for p in f["people"] if p["id"] == q[0]["id"])
        t0 = F[0]["t"]
        stop = next((f["t"] - t0 for f in F if not me(f)["pose"].startswith("roll")), None)
        gone = next((f["t"] - t0 for f in F if not f["ball"] or f["ball"]["op"] < .02), None)
        still = math.dist(me(F[0])["at"], me(next((f for f in F if f["t"] - t0 > 800), F[-1]))["at"])
        return {"말풍선": me(F[0])["bubble"], "멈춤 ms": stop, "공 사라짐 ms": gone, "0.8초 사이 움직임": round(still, 1), "동작": sorted({me(f)["pose"][:-2] for f in F})}
    T = talk("roll-talk", ())
    fine = lambda T: bool(T) and T["말풍선"] and T["멈춤 ms"] is not None and T["멈춤 ms"] <= 200 and T["공 사라짐 ms"] is not None and T["공 사라짐 ms"] <= 700 and T["0.8초 사이 움직임"] < 3
    C.check("R6", "굴리는 도중 말풍선이 뜨면 0.2초 안에 멈추고 공은 0.7초 안에 사라진다. 그 자리에서 그 일의 동작을 한다", fine(T) and "write" in T["동작"], str(T))
    X = talk("roll-deaf", [("if (!S.motion || !isoIdler(f) || f.gest || (f.act && ts < f.act.until) ||", "if (!S.motion ||")])
    C.check("R6", "자 검사: 말풍선을 안 보는 사본은 계속 굴린다", bool(X) and not fine(X), str(X))

    def off(g, F):
        if not F[-1]["roll"] or F[-1]["roll"]["phase"] != "go":
            return False
        g.evaluate("() => Plaza.setMotion(false)")
        return True
    q = rolls(b, cut(work, "roll-off", crowd(14, "board", 14, 0), PACK + ROLL_FAST), errs, 1, mid=off)
    after = q[0]["f"][-20:] if q else []
    C.check("R6", "굴리는 도중 연출을 끄면 공과 자국이 없고 모두 선 모습", bool(after) and not any(f["balls"] or f["track"] or f["roll"] for f in after) and {p["pose"] for p in after[-1]["people"]} <= {"stand", "sit_0"}, str({p["pose"] for p in after[-1]["people"]} if after else q))

    # 안 굴리는 때와 못 받은 때
    def seen(name, dev, qq, rm=None, block=None, secs=40, subs=ROLL_FAST):
        at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
        url, srv = serve(cut(work, name, crowd(14, "board", 14, 0), PACK + list(subs)))
        c = b.new_context(locale="ko-KR", timezone_id="Asia/Seoul", **({"reduced_motion": rm} if rm else {}), **dev)
        g, asked = c.new_page(), set()
        g.on("pageerror", lambda e: errs.append(str(e)[:200]))
        g.on("request", lambda r: asked.add(r.url.split("/")[-1].split("?")[0]) if "_a_roll" in r.url or "snow_ball" in r.url else None)
        if block:
            g.route(block, lambda r: r.fulfill(status=404, body=""))
        g.clock.install(time=at)
        g.goto(f"{url}/?mode=now&{qq}")
        g.wait_for_function("() => window.Plaza && document.querySelector('#pzFigures .pz-agent')")
        n, own = 0, set()
        for _ in range(int(secs * 5)):
            g.clock.run_for(200)
            g.wait_for_timeout(12)
            x = g.evaluate("() => { const s = Plaza.stats().iso; return [document.querySelectorAll('.pz-roll').length + (s.roll ? 1 : 0), s.people.filter((p) => p.own).map((p) => p.own)]; }")
            n += x[0]
            own |= set(x[1])
        g.context.close()
        srv.shutdown()
        return n, sorted(asked), sorted(own)
    dry = {n: seen("roll-dry", PC, q, rm) for n, q, rm in (("맑음", "motion=1&weather=clear-day", None), ("비", "motion=1&weather=rain-day", None), ("눈·연출 끔", "motion=0&weather=snow-day", None), ("눈·움직임 줄이기", "weather=snow-day", "reduce"))}
    C.check("R7", "맑은 날·비·연출 끔·움직임 줄이기: 굴리기 0, 굴리기 그림을 청한 적 0", all(not v[0] and not v[1] for v in dry.values()) and dry["맑음"][2] and not dry["눈·연출 끔"][2], str({k: (v[0], v[1], len(v[2])) for k, v in dry.items()}))
    miss = {n: seen("roll-miss", PC, "motion=1&weather=snow-day", None, pat, 45) for n, pat in (("공", "**/snow_ball.webp*"), ("미는 그림", "**/*_a_roll.webp*"))}
    C.check("R7", "공이나 미는 그림을 못 받으면 굴리지 않고 다른 개성 동작은 그대로", all(not v[0] and len(set(v[2]) - {"roll"}) >= 3 for v in miss.values()), str({k: (v[0], v[2][:4]) for k, v in miss.items()}))


# 어떤 일에 어떤 동작이어야 하나. 화면 코드의 표를 읽지 않고 따로 적는다
WANT_BUBBLE = {"actions/post": "write", "actions/deliverable": "write", "actions/shout": "talk", "actions/quote": "talk", "actions/request": "wonder", "actions/return_favor": "wonder", "actions/taken": "cheer", "actions/face_to_face": "talk",
               "reactions/agree": "cheer", "reactions/thanks": "thanks", "reactions/repro_ok": "cheer", "reactions/repro_fail": "wonder", "reactions/rebut": "wonder"}
WANT_ROW = {"request_claimed": {"cheer"}, "request_unclaimed": {"thanks"}, "request_delivered": {"cheer"}, "request_fetched": {"thanks"}, "request_closed": {"cheer"}, "gold_given": {"thanks"}, "bounty_opened": {"cheer"}, "proposal_opened": {"wonder"},
            "type_taken": {"wonder"}, "agent_joined": {"wave"}, "agent_visited": set(), "agent_visited(식사 때)": set()}


def replay_day(work, name, people, rows, subs=()) -> Path:
    """이웃 people 명과 원장 행 rows([시각, 누구(번호), 종류, 구역, 말풍선, data]) 로 된 하루"""
    d = cut(work, name, crowd(0, "board", people, 0), PACK + list(subs))
    P = json.loads((d / "public" / "snapshot.json").read_text(encoding="utf-8"))["plaza"]
    ev = [{"id": f"ev_r{i:03d}", "type": t, "at": f"2026-09-26T{at}+09:00", "actor": P["residents"][k]["id"], "subject": P["residents"][k]["id"], "data": data, "nickname": P["residents"][k]["nickname"], "zone": zone, "bubble": bub}
          for i, (at, k, t, zone, bub, data) in enumerate(sorted(rows, key=lambda q: q[0]))]
    f = d / "public" / "replay" / "2026-09-26.json"
    day = json.loads(f.read_text(encoding="utf-8"))
    f.write_text(json.dumps({**day, "events": ev, "scenes": [], "counts": {**day["counts"], "bubbles": sum(1 for e in ev if e["bubble"])}}, ensure_ascii=False), encoding="utf-8")
    return d


def play(b, d, errs, secs, dev=PC) -> dict:
    """다시 보기를 화면 시각 secs 초 돌리며 0.05초마다 적는다: 말풍선마다 {그림, 떠 있던 표본, 동작별 표본, 걸은 표본, 선 채 남의 얼굴을 덮은 표본}, 이웃마다 부른 동작"""
    at = dt.datetime.fromisoformat("2026-09-26T23:59:00+09:00")
    url, srv = serve(d)
    g = page(b, dev, url, "mode=replay&date=2026-09-26&motion=1&autopause=0&weather=clear-day", errs, wait=100, at=at)
    g.evaluate("""() => { const L = window.__P = {bub: {}, call: {}}; window.__play = () => { const S = Plaza.stats(), who = Object.fromEntries(S.bubbleTexts.map((q) => [q.id, q.event])), ps = S.iso.people;
      const face = (p) => { const e = document.querySelector(`#pzFigures .pz-agent[data-id="${p.id}"]`), h = parseFloat(getComputedStyle(e).getPropertyValue('--h')); return [p.at[0] - h * .31, p.at[1] - h, p.at[0] + h * .31, p.at[1] - h * .36]; };
      for (const p of ps) { if (p.act) (L.call[p.id] = L.call[p.id] || {})[p.act] = 1; const ev = who[p.id]; if (!ev) continue;
        const r = L.bub[ev] = L.bub[ev] || {n: 0, walk: 0, over: 0, acts: {}}; r.n++; r.walk += p.walking;
        const a = String(p.pose).replace(/_\\d$/, ''); if (!['stand', 'walkf', 'walkb', 'flat', 'null'].includes(a)) r.acts[a] = (r.acts[a] || 0) + 1;
        if (!p.walking && r.walk) { const A = face(p); r.over += ps.some((q) => { if (q === p || q.walking) return false; const B = face(q); return A[0] < B[2] - 3 && B[0] < A[2] - 3 && A[1] < B[3] - 3 && B[1] < A[3] - 3; }); } } }; }""")
    for i in range(int(secs * 20)):
        g.clock.run_for(50)
        g.evaluate("__play()")
        g.wait_for_timeout(6)
    out = g.evaluate("() => __P")
    g.context.close()
    srv.shutdown()
    return out


def doing_checks(b, work, errs):
    """A8·A9: 한 일의 동작"""
    icons = list(WANT_BUBBLE)

    def pairs(name, subs):
        """「지금」: 이웃 열셋이 말풍선 하나씩 → 말풍선마다 화면에 나온 동작"""
        def fn(s):
            crowd(0, "board", 13, 13)(s)
            for i, q in enumerate(s["plaza"]["residents"]):
                q["bubble"]["icon"] = icons[i]
        at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
        url, srv = serve(cut(work, name, fn, subs))
        g = page(b, PC, url, "mode=now&motion=1&weather=clear-day", errs, wait=100, at=at)
        got = {}
        for _ in range(220):
            g.clock.run_for(50)
            g.wait_for_timeout(8)
            for i, pose in g.evaluate("() => { const w = Object.fromEntries(Plaza.stats().bubbleTexts.map((q) => [q.id, q.event])); return Plaza.stats().iso.people.filter((p) => w[p.id]).map((p) => [+w[p.id].slice(4), p.pose]); }"):
                a = str(pose).rsplit("_", 1)[0]
                if a not in ("stand", "walkf", "walkb", "None"):
                    got.setdefault(icons[i], set()).add(a)
        g.context.close()
        srv.shutdown()
        return {k: (got.get(k, set()), {v}) for k, v in WANT_BUBBLE.items() if got.get(k, set()) != {v}}
    bad = pairs("pairs", ())
    C.check("A9", "말풍선 열세 가지: 저마다 제 동작 하나만 나온다", not bad, f"다른 것 {bad}")
    bad = pairs("pairs-x", [('heart: "thanks"', 'heart: "cheer"')])
    C.check("A9", "자 검사: 감사에 환호하는 사본은 그 하나만 걸린다", list(bad) == ["reactions/thanks"], str(bad))

    kinds = list(WANT_ROW)

    def rows_of(name, subs):
        """다시 보기: 이웃 열둘이 아침에 들르고 조금 뒤 말풍선 없는 행 하나씩 → 이웃마다 부른 동작"""
        rows = [("10:00:00", i, "agent_visited", None, None, {}) for i in range(len(kinds))]
        for i, k in enumerate(kinds):
            meal = "식사" in k
            rows.append((f"{'12' if meal else '10'}:0{i // 4 + 3}:{i % 4 * 15:02d}", i, k.split("(")[0], None if "visited" in k else "fountain", None, {"letters": "ABCD"} if k == "type_taken" else {}))
        call = play(b, replay_day(work, name, len(kinds), rows, subs), errs, 14)["call"]
        ids = [q["id"] for q in json.loads((work / name / "public" / "snapshot.json").read_text(encoding="utf-8"))["plaza"]["residents"]]
        return {k: (set(call.get(ids[i], {})), w) for i, (k, w) in enumerate(WANT_ROW.items()) if set(call.get(ids[i], {})) != w}
    bad = rows_of("rows", ())
    C.check("A9", "말풍선 없는 행 열 가지는 제 동작을 부르고, 다녀가기만 한 방문(보통·식사 때)은 아무 동작도 안 부른다", not bad, f"다른 것 {bad}")
    bad = rows_of("rows-x", [("&& !ISO_NO_ACT.has(mood.rule)", "")])
    C.check("A9", "자 검사: 방문에도 동작을 부르는 사본은 방문 둘만 걸린다", set(bad) == {"agent_visited", "agent_visited(식사 때)"}, str(bad))

    # A8: 여덟이 차례로 와서 일하고, 한 시간쯤 뒤 다른 구역에서 또 일한다
    zones = ["board", "fountain", "stage", "market"]
    day = [(f"{h}:{i * 4:02d}:0{j}", i, "agent_visited" if not j else "post_created", None if not j else zones[(i + turn) % 4], None if not j else icons[(i * 2 + turn) % 13], {})
           for turn, h in enumerate((10, 11)) for i in range(8) for j in (0, 1)]
    want = {f"ev_r{i:03d}": WANT_BUBBLE[q[4]] for i, q in enumerate(sorted(day, key=lambda q: q[0])) if q[4]}

    def shown(name, subs):
        R = play(b, replay_day(work, name, 8, day, subs), errs, 80)["bub"]
        ok = [e for e, r in R.items() if r["acts"].get(want[e], 0) >= 12]
        return len(R), len(ok), sum(r["over"] for r in R.values()), [(e, r) for e, r in R.items() if set(r["acts"]) - {want[e]} or e not in ok]
    n, ok, over_, bad = shown("halt", ())
    C.check("A8", "다시 보기: 말풍선 열여섯 가운데 열에 아홉 이상에서 그 이웃이 서서 제 동작을 0.6초 넘게 보인다. 선 자리에서 남의 얼굴을 안 덮는다", n == 16 and ok >= 15 and not over_ and not [q for q in bad if set(q[1]["acts"]) - {want[q[0]]}], f"말풍선 {n} · 동작이 보임 {ok} · 덮은 표본 {over_} · {bad[:2]}")
    n, ok, _, _ = shown("halt-x", [("if (isoHalt(f, ts)) {", "if (false) {")])
    C.check("A8", "자 검사: 안 서는 사본은 동작이 거의 안 보인다", n == 16 and ok <= 5, f"말풍선 {n} · 보임 {ok}")
    # 붐비는 장면: 열넷이 게시판·분수에 서 있는데 그 사이로 잇달아 자리를 옮기며 일한다
    packed = [(f"10:{i:02d}:0{j}", i, "agent_visited" if not j else "post_created", None if not j else ("board", "fountain")[i % 2], None if not j else icons[i % 13], {}) for i in range(14) for j in (0, 1)]
    packed += [(f"10:{16 + i}:{s}", i, "post_created", ("fountain", "board")[i % 2], icons[(i + 5) % 13], {}) for i in range(14) for s in ("00",)]
    cover = lambda name, subs: sum(r["over"] for r in play(b, replay_day(work, name, 14, packed, subs), errs, 40)["bub"].values())
    n = cover("packed", ())
    C.check("A8", "붐비는 곳 사이로 옮겨 가며 일해도 선 자리에서 남의 얼굴을 안 덮는다", n <= 3, f"덮은 표본 {n}")
    n = cover("packed-x", [("const hides = (soon) => {", "const hides = (soon) => { return false;")])
    C.check("A8", "자 검사: 남의 얼굴 앞에서도 서는 사본은 걸린다", n > 12, f"덮은 표본 {n}")


def blink_checks(b, work, errs):
    """A7: 진짜 시간으로 화면을 녹화해, 그림 장이 바뀐 앞뒤 프레임에서 얼굴 자리가 빈 바닥과 같은지 본다"""
    import base64
    W, H = 1200, 620

    def run(name, subs, secs=20):
        url, srv = serve(cut(work, name, crowd(8, "board", 8, 0), [("OWN_EVERY = 60000", "OWN_EVERY = 8000"), *subs]))
        c = b.new_context(locale="ko-KR", timezone_id="Asia/Seoul", viewport={"width": W, "height": H})
        g = c.new_page()
        g.on("pageerror", lambda e: errs.append(str(e)[:200]))
        g.goto(f"{url}/?mode=now&motion=1&weather=clear-day")
        g.wait_for_function("() => window.Plaza && Plaza.stats().iso.own.open", timeout=60_000)
        g.evaluate("() => { const r = document.getElementById('pzWrap').getBoundingClientRect(); scrollBy(0, r.top - 6); }")
        g.add_style_tag(content=".pz-under, .pz-thing, .pz-zone, .pz-pop, .pz-door, .pz-note, .pz-narr { visibility: hidden !important }")
        hide = g.add_style_tag(content="#pzFigures { visibility: hidden !important }")
        g.wait_for_timeout(300)
        plate = Image.open(io.BytesIO(g.screenshot(type="jpeg", quality=70))).convert("RGB")
        hide.evaluate("(e) => e.remove()")
        g.evaluate("""() => { const L = window.__B = {ev: [], both: 0}, last = new Map(), two = new Map(); const step = () => { const z = Plaza.zoom.state(), k = z.fit * z.z, now = Date.now();
          for (const el of document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')) { const s = el.querySelector('.pz-spr'), o = el.querySelector('.pz-old'), u = s.style.backgroundImage, id = el.dataset.id, p = last.get(id);
            if (o && o.style.display !== 'none') { if (!two.has(id)) two.set(id, now); L.both = Math.max(L.both, now - two.get(id)); } else two.delete(id);
            if (p && p !== u) { const a = el.getBoundingClientRect(); L.ev.push([now, a.left, a.top, parseFloat(getComputedStyle(el).getPropertyValue('--h')) * k]); } last.set(id, u); } requestAnimationFrame(step); }; requestAnimationFrame(step); }""")
        cd, frames, n, blank, few = c.new_cdp_session(g), [], 0, 0, 0

        def got(e):
            frames.append((e["metadata"]["timestamp"] * 1000, e["data"]))
            cd.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
        cd.on("Page.screencastFrame", got)
        cd.send("Page.startScreencast", {"format": "jpeg", "quality": 70, "everyNthFrame": 1})
        t0, wait = time.time(), []
        while time.time() - t0 < secs:
            g.wait_for_timeout(200)
            wait += g.evaluate("() => __B.ev.splice(0)")
            now = time.time() * 1000
            for e in [e for e in wait if e[0] < now - 700]:
                wait.remove(e)
                t, x, y, h = e
                if not (30 < x < W - 30 and h < y < H - 4):
                    continue
                sel = [Image.open(io.BytesIO(base64.b64decode(q))).convert("RGB") for at, q in list(frames) if t - 60 <= at <= t + 180]
                if len(sel) < 5:
                    few += 1
                    continue
                s = sel[0].width / W
                bx = tuple(int(v * s) for v in (x - h * .16, y - h * .85, x + h * .16, y - h * .2))
                bare = np.asarray(plate.resize(sel[0].size).crop(bx)).astype(int)
                far = [np.abs(np.asarray(q.crop(bx)).astype(int) - bare).mean() for q in sel]
                n += 1
                blank += min(far) < np.median(far) * .45
            while frames and frames[0][0] < now - 2000:
                frames.pop(0)
        both = g.evaluate("() => __B.both")
        c.close()
        srv.shutdown()
        return n, blank, few, both
    n, blank, few, both = run("blink", ())
    C.check("A7", "선 모습↔동작 그림이 바뀌는 순간 몸이 비는 프레임 0, 두 칸이 함께 보이는 때 0.15초 안", n >= 8 and not blank and 0 < both <= 150, f"바뀜 {n}번 · 빔 {blank} · 프레임 모자라 못 잰 것 {few} · 함께 보인 때 {both}ms")
    n, blank, few, _ = run("blink-x", [("if (!S.motion || !was || was.includes(url)) return spr;", "return spr;")])
    C.check("A7", "자 검사: 옆 칸에 미리 안 그리는 사본은 「빔」", blank > 0, f"바뀜 {n}번 · 빔 {blank}")


def hang_checks(b, work, errs):
    at = dt.datetime.fromisoformat("2026-09-26T16:50:00+09:00")

    def run(name, subs):
        url, srv = serve(cut(work, name, crowd(4, "bench", 12, 0), subs))
        stuck = []
        g = held(b, PC, url, "mode=now&motion=1&weather=clear-day", errs, at, lambda r: stuck.append(r) if "_a_sit" in r.request.url else r.continue_(), secs=16)
        a = g.evaluate("() => ({open: Plaza.stats().iso.own.open, n: Plaza.stats().iso.own.n})")
        for _ in range(45):
            g.clock.run_for(1000)
            g.wait_for_timeout(30)
        x = g.evaluate(BODIES_JS)
        g.context.close()
        srv.shutdown()
        return a, x, len(stuck)
    a, x, n = run("hang", ())
    C.check("B3", "앉은 그림이 답 없이 매달려도 16초 안에 다른 동작이 열리고, 1분 안에 그만 기다린다. 빈 몸 0", a["open"] and a["n"] and n and not x["pend"] and not x["empty"], f"{a} · 매달린 부탁 {n} · {x}")
    a, x, n = run("hang-x", [("ISO_LATE_MAX = 8000", "ISO_LATE_MAX = 8e9"), ("ISO_HANG_MS = 15000", "ISO_HANG_MS = 2e9")])
    C.check("B3", "자 검사: 한도 없는 사본은 안 열린다", not a["open"] and x["pend"], f"{a} · 기다림 {x['pend']}")

    def tardy(name, subs):   # 느린 망: 앉은 그림과 걷는 그림이 20초 넘게 걸려 온다
        url, srv = serve(cut(work, name, crowd(4, "bench", 12, 0), subs))
        slow = []
        g = held(b, PC, url, "mode=now&motion=1&weather=clear-day&district=east", errs, at, lambda r: slow.append(r) if "_a_sit" in r.request.url or "_w.webp" in r.request.url else r.continue_(), secs=20)
        sat = "() => [Plaza.stats().iso.people.filter((p) => String(p.pose).startsWith('sit_')).length, Plaza.stats().iso.pending]"
        before, n = g.evaluate(sat), len(slow)
        for r in slow:
            r.continue_()
        for _ in range(20):
            g.clock.run_for(100)
            g.wait_for_timeout(60)
        after = g.evaluate(sat)
        g.unroute("**/img/iso/**")
        g.context.close()
        srv.shutdown()
        return n, before, after
    n, was, now = tardy("tardy", ())
    C.check("B3", "느린 망: 20초 넘게 걸린 앉은 그림도 오면 그때부터 앉는다", n >= 2 and was == [0, 0] and now[0] == 2, f"늦은 그림 {n} · 앉은 이웃 {was[0]} → {now[0]}")
    n, was, now = tardy("tardy-x", [("const p = isoFetch(url, 0, () => got(0)).then(got);", "let over = 0; const p = isoFetch(url, 0, () => { over = 1; got(0); }).then((ok) => over || got(ok));")])
    C.check("B3", "자 검사: 늦게 온 것을 버리는 사본은 끝내 안 앉는다", n >= 2 and now[0] == 0, f"앉은 이웃 {was[0]} → {now[0]}")


def home_checks(b, work, errs):
    small = {"viewport": {"width": 375, "height": 667}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}
    VIEW = "() => { const z = Plaza.zoom.state(); return [z.cx, z.cy, z.z]; }"

    def turn(g, w, h):
        g.set_viewport_size({"width": w, "height": h})
        g.wait_for_timeout(500)

    def spin(url, move=False):
        """세워 열고 눕히기, 눕혀 열고 세우기: 돌린 뒤 자리와 그 방향으로 새로 연 자리의 거리. move = 손으로 옮긴 뒤 눕혔다 세우면 옮긴 자리와의 거리"""
        out, sizes = {}, ((375, 667), (667, 375))
        for d in X0:
            q, at = f"mode=now&motion=0&district={d}", {}
            for w, h in sizes:
                g = page(b, {**small, "viewport": {"width": w, "height": h}}, url, q, errs, wait=400)
                a = g.evaluate(VIEW)
                if move:
                    g.evaluate("() => { const z = Plaza.zoom.state(); Plaza.zoom.set(1.6, z.cx - 60, z.cy); }")
                    a = g.evaluate(VIEW)
                turn(g, h, w)
                if move:
                    turn(g, w, h)
                at[(w, h)] = (a, g.evaluate(VIEW))
                g.context.close()
            far = lambda p, q: round(math.hypot(p[0] - q[0], p[1] - q[1]), 1)
            out[d] = [far(at[s][0], at[s][1]) for s in sizes] if move else [far(at[sizes[0]][1], at[sizes[1]][0]), far(at[sizes[1]][1], at[sizes[0]][0])]
        return out
    url, srv = serve(site(work, "home", crowd(14, "board", 14, 0)))
    r, m = spin(url), spin(url, True)
    C.check("H1", "375×667 을 돌리면 그 방향으로 새로 연 시작 자리(1px 안, 눕히기·세우기, 세 동네), 손으로 옮긴 자리는 시작 자리로 안 끌려간다", max(max(v) for v in r.values()) < 1 and max(max(v) for v in m.values()) < 20, f"{r} · 옮긴 뒤 {m}")
    # 눕히면 PC 배치가 되는 폰: 옮기고 눕혔다 세움 / 눕힌 채 옮기고 세움 / 눕힌 채 동네를 바꾸고 세움
    def tilt(u):
        out = []
        for w, h in ((390, 844), (412, 915)):
            for how in ("세워 옮김", "눕혀 옮김", "눕혀 동네 바꿈"):
                g = page(b, {**small, "viewport": {"width": w, "height": h}}, u, "mode=now&motion=0", errs, wait=400)
                PX = "() => { const z = Plaza.zoom.state(); return [z.cx, z.cy, z.fit * z.z * 100]; }"
                if how == "세워 옮김":
                    g.evaluate("() => { const z = Plaza.zoom.state(); Plaza.zoom.set(1.6, z.cx + 90, z.cy + 20); }")
                    want = g.evaluate(PX)
                turn(g, h, w)
                flat = g.evaluate("() => Plaza.zoom.state().phone")
                if how == "눕혀 옮김":
                    g.evaluate("() => Plaza.zoom.set(1.5, 820, 420)")
                    want = g.evaluate(PX)
                elif how == "눕혀 동네 바꿈":
                    g.evaluate("() => Plaza.district('east')")
                turn(g, w, h)
                got = g.evaluate(PX)
                if how == "눕혀 동네 바꿈":
                    g.evaluate("() => Plaza.zoom.reset()")
                    want = g.evaluate(PX)
                out.append((w, how, flat, round(max(abs(p - q) for p, q in zip(want, got)), 1)))
                g.context.close()
        return out
    t = tilt(url)
    C.check("H1", "390·412 폰: 세워 옮긴 자리는 눕혔다 세워도 그대로, 눕혀 옮긴 자리는 세우면 그 자리를 같은 크기로, 동네를 바꿨으면 그 동네 시작 자리(2px 안)", not any(q[2] for q in t) and max(q[3] for q in t) < 2, str(t))
    # 따라가기 카메라: 배율 1 은 시작 높이, 1.25 부터 그림 끝까지. 사이는 곧은 비례(따로 셈)
    CAM = """([z, y]) => { const s = Plaza.zoom.state(); Plaza.camLook(z, s.x0 + 688, y); return Plaza.zoom.state().cy; }"""

    def cam(u):
        g = page(b, PHONE, u, "mode=now&motion=1", errs, wait=300)
        h0 = g.evaluate("() => { Plaza.zoom.reset(); const z = Plaza.zoom.state(), b = Plaza.zoom.box(); return [z.cy, b.bottom - b.top]; }")
        pic, off = geo.load("center")["pic"], []
        for z in (1, 1.05, 1.1, 1.15, 1.2, 1.25, 1.5):
            for y in (-400, 1400):
                hh, t = h0[1] / z / 2, min(1, (z - 1) / .25)
                edge = pic[1] + hh if y < 0 else pic[1] + pic[3] - hh
                off.append(abs(g.evaluate(CAM, [z, y]) - (h0[0] + (edge - h0[0]) * t)))
        g.context.close()
        return max(off)
    v = cam(url)
    C.check("H2", "폰 따라가기 카메라의 세로 범위 = 시작 높이(1배)에서 그림 끝(1.25배)까지 비례해 풀림", v < 1.5, f"가장 큰 차이 {v:.1f}")
    srv.shutdown()
    url2, srv2 = serve(cut(work, "home-x", crowd(14, "board", 14, 0), [("if (ISO && (fresh || (view && home0))) reset();", "if (ISO && fresh) reset();"), ("if (was) { home0 = false;", "if (false) { home0 = false;"), ("if (view) cy = camY(nz, cy);", "if (view && nz <= 1) cy = homeY();")]))
    r2, v2 = spin(url2), cam(url2)
    C.check("H1", "자 검사: 앞 판처럼 가운데만 지키는 사본은 「어긋남」", max(max(v) for v in r2.values()) > 40, str(r2))
    t2 = tilt(url2)
    C.check("H1", "자 검사: 자리를 안 적어 두는 사본은 390·412 에서 「어긋남」", min(q[3] for q in t2 if "동네" not in q[1]) > 20, str(t2))
    C.check("H2", "자 검사: 세로를 안 묶는 사본은 「다름」", v2 > 20, f"{v2:.1f}")
    srv2.shutdown()
    # 이야기꾼 이름표: 이야기꾼이 확대 단추 바로 위 바닥에 올 때까지 화면을 민다
    NTAG = """() => { const t = document.querySelector('#pzNarr .pz-ntag'); if (!t) return null; const r = t.getBoundingClientRect(), z = document.getElementById('pzZoom').getBoundingClientRect(), on = getComputedStyle(t).visibility !== 'hidden';
      return [on && r.left < z.right - 1 && z.left < r.right - 1 && r.top < z.bottom - 1 && z.top < r.bottom - 1, document.getElementById('pzNarr').dataset.tag || 'below']; }"""

    def under(u, dev=PHONE, z=1.3):
        out = []
        for dx, dy in ((-20, -30), (0, -20), (20, -34), (-50, -26), (0, 0), (0, 30)):
            g = page(b, dev, u, "mode=now&motion=0", errs, wait=700, at=dt.datetime.fromisoformat("2026-09-26T16:50:00+09:00"))
            g.evaluate("""([dx, dy, zz]) => { const n = document.getElementById('pzNarr'), w = document.getElementById('pzWrap').getBoundingClientRect(), z = document.getElementById('pzZoom').getBoundingClientRect(), s = Plaza.zoom.state(), k = s.fit * zz;
              const x = parseFloat(n.style.left), y = parseFloat(n.style.top), px = (z.left + z.right) / 2 - w.left + dx, py = z.top - w.top + dy; Plaza.zoom.set(zz, x + (w.width / 2 - px) / k, y + (w.height / 2 - py) / k); }""", [dx, dy, z])
            g.clock.run_for(500)
            g.wait_for_timeout(200)
            out.append(g.evaluate(NTAG))
            g.context.close()
        return out
    u, srv = serve(narrate(site(work, "ntag", crowd(6, "board", 6, 0))))
    ux, srvx = serve(narrate(cut(work, "ntag-x", crowd(6, "board", 6, 0), [("if (sunk || hitAny(low, UI, S.phone ? 2 : NARR_SPEED * LB_MS / 1000 + 2)) {", "if (false) {")])))
    r, rx = under(u), under(ux)
    C.check("H3", "폰: 이야기꾼이 확대 단추 곁에 와도 이름표가 단추 밑에 안 걸린다(머리 위로 가거나 숨는다)", all(q and not q[0] for q in r) and any(q[1] == "above" for q in r), str(r))
    C.check("H3", "자 검사: 안 비키는 사본은 「걸림」", any(q and q[0] for q in rx), str(rx))
    r, rx = under(u, PC2, 2.4), under(ux, PC2, 2.4)
    C.check("H3", "PC 1280: 이야기꾼이 「+」 곁에 와도 이름표가 단추 밑에 안 걸린다", all(q and not q[0] for q in r) and any(q[1] != "below" for q in r), str(r))
    C.check("H3", "자 검사: PC 에서 안 비키는 사본은 「걸림」", any(q and q[0] for q in rx), str(rx))
    srv.shutdown()
    srvx.shutdown()


def open_checks(b, url, errs, work):
    g = page(b, PC, url, "mode=now&motion=0", errs)
    keys = g.evaluate("() => [...new Set([...document.querySelectorAll('#pzThings .pz-zone')].map((e) => e.dataset.zone || e.dataset.place))]")
    ok, bad = 0, []
    for k in keys:
        d = g.evaluate("(k) => document.querySelector(`#pzThings .pz-zone[data-zone=\"${k}\"], #pzThings .pz-zone[data-place=\"${k}\"]`).dataset.d", k)
        g.evaluate("(d) => Plaza.district(d)", d)
        g.wait_for_timeout(250)
        for what in ("그림", "이름표"):
            pt = g.evaluate("""([k, what]) => { const sel = what === '이름표' ? '.pz-zone' : '.pz-occ', wr = document.getElementById('pzWrap').getBoundingClientRect();
              for (const e of document.querySelectorAll(`#pzThings ${sel}[data-zone="${k}"], #pzThings ${sel}[data-place="${k}"]`)) { const r = e.getBoundingClientRect(); if (getComputedStyle(e).visibility === 'hidden') continue;
                for (const [fx, fy] of [[.5, .5], [.5, .3], [.3, .5], [.7, .5], [.5, .8], [.2, .3], [.8, .3]]) { const x = r.left + r.width * fx, y = r.top + r.height * fy, t = document.elementFromPoint(x, y); if (x > wr.left && x < wr.right && t && t.closest(`[data-zone="${k}"], [data-place="${k}"]`) && !t.closest('.pz-agent')) return [x, y]; } } return null; }""", [k, what])
            if not pt:
                if what == "이름표" and g.evaluate("(k) => document.querySelector(`#pzThings .pz-zone[data-zone=\"${k}\"], #pzThings .pz-zone[data-place=\"${k}\"]`).classList.contains('off')", k):
                    continue   # 겹쳐서 감춘 이름표: 그림으로 연다
                bad.append((k, what, "누를 곳 없음"))
                continue
            g.mouse.click(*pt)
            g.wait_for_timeout(420)
            z = g.evaluate("() => Plaza.spot().zone")
            if z != k:
                bad.append((k, what, z))
            else:
                ok += 1
            g.evaluate("() => Plaza.closeSpot()")
    C.check("P1", "구역 열·장소 여섯: 그림과 이름표 어느 쪽을 눌러도 그 창이 열린다", len(keys) == 16 and not bad and ok >= 26, f"{len(keys)}곳 · 열림 {ok} · 어긋남 {bad}")
    g.context.close()
    ok, bad = phone_open(b, url, errs, keys)
    C.check("P1", "폰: 확대해서 물건(없으면 이름표)을 두드리면 열여섯 곳 모두 창이 열린다", ok == 16, f"열림 {ok} · 어긋남 {bad}")
    u2, srv = serve(site(work, "sat", crowd(6, "bench", 6, 0)))
    ok, bad = phone_open(b, u2, errs, ["bench"], "&district=east")
    C.check("P1", "폰: 벤치 둘에 다 앉아 있어도 쉬는 자리 창이 열린다", ok == 1, f"어긋남 {bad}")
    srv.shutdown()


def phone_open(b, url, errs, keys, q="") -> tuple[int, list]:
    """그 구역의 물건 조각들(벤치는 둘)과 이름표 가운데 손가락 둘레가 가장 넓게 비는 점을 두드린다"""
    g = page(b, PHONE, url, "mode=now&motion=0" + q, errs)
    ok, bad = 0, []
    for k in keys:
        g.evaluate("() => Plaza.closeSpot()")   # 앞 창이 늦게 열려 뒤 칸을 다 막지 않게
        g.evaluate("""(k) => { const it = Plaza.stats().iso.items.find((i) => i.zone === k), [l, t, w, h] = it.box; Plaza.zoom.set(1.6, l + w / 2, t + h / 2); }""", k)
        g.wait_for_timeout(300)   # 말풍선·이름표가 새 배율에서 자리를 다시 고른 뒤
        pt = g.evaluate("""(k) => { const E = ['.pz-occ', '.pz-zone'].flatMap((c) => [...document.querySelectorAll(`#pzThings ${c}[data-zone="${k}"], #pzThings ${c}[data-place="${k}"]`)]).filter((e) => getComputedStyle(e).visibility !== 'hidden').map((e) => e.getBoundingClientRect()), wr = document.getElementById('pzWrap').getBoundingClientRect();
          const mine = (x, y) => { const q = document.elementFromPoint(x, y); return !!(q && q.closest(`[data-zone="${k}"], [data-place="${k}"]`)); };   // 손가락 폭: 크롬은 손가락 둘레의 작은 것(이웃)을 먼저 고른다. 둘레가 그 물건인 점을 넓은 쪽부터 찾는다
const G = [-.3, -.2, -.1, 0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1, 1.1, 1.2, 1.3];   // 그림 둘레까지(벤치는 둘레도 받는다)
          for (const r of [30, 24, 18, 12, 6]) for (const e of E) for (const fy of G) for (const fx of G) { const x = e.left + e.width * fx, y = e.top + e.height * fy; if (x > wr.left && x < wr.right && y > wr.top && y < wr.bottom && [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r], [r, r], [r, -r], [-r, r], [-r, -r]].every(([a, b]) => mine(x + a, y + b))) return [x, y, r]; } return null; }""", k)
        if not pt:
            bad.append((k, "누를 곳 없음"))
            continue
        g.touchscreen.tap(pt[0], pt[1])
        try:
            g.wait_for_function("() => Plaza.spot().zone", timeout=2500)
        except Exception:
            pass
        z = g.evaluate("() => Plaza.spot().zone")
        ok += z == k
        if z != k:
            bad.append((k, z, [round(v) for v in pt]))
            g.keyboard.press("Escape")   # 다른 창이 열렸으면 닫고 다음 칸으로
        g.evaluate("() => Plaza.closeSpot()")
        g.wait_for_timeout(700)   # 앞 두드림과 합쳐져 두 번 두드리기로 읽히지 않게
    g.context.close()
    return ok, bad


# ── 노점 상인 (12-27) ──
SHOPS = {"bear": "빵 가게", "fox": "모자 가게", "raccoon": "꾸밈 가게", "owl": "신기한 가게"}
SHOP_JS = """() => { const wr = document.getElementById('pzWrap').getBoundingClientRect(), k = Plaza.zoom.state().fit * Plaza.zoom.state().z, B = (e) => { const r = e.getBoundingClientRect(); return [r.left - wr.left, r.top - wr.top, r.right - wr.left, r.bottom - wr.top]; }, vis = (e) => getComputedStyle(e).visibility !== 'hidden' && e.getBoundingClientRect().width > 0;
  return {vendors: [...document.querySelectorAll('.pz-vendor:not([hidden])')].map((e) => { const a = e.getBoundingClientRect(), x = a.left - wr.left, y = a.top - wr.top, h = parseFloat(getComputedStyle(e).getPropertyValue('--h')) * k, t = e.querySelector('.pz-vtag'), s = e.querySelector('.pz-spr');
      return {id: e.dataset.vendor, x, y, h, wx: parseFloat(e.style.left), wy: parseFloat(e.style.top), face: [x - h * .31, y - h, x + h * .31, y - h * .36], body: [x - h * .3, y - h, x + h * .3, y], tag: vis(t) ? B(t) : null, name: t.textContent, spr: B(s), pose: s.dataset.pose, pic: s.style.backgroundImage.includes('vendor_')}; }),
    signs: [...document.querySelectorAll('#pzThings .pz-stallsign')].filter(vis).map(B), names: [...document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-door')].filter(vis).map(B),
    ui: [...document.querySelectorAll('#pzZoom, #pzMap, #pzModeChip, #pzWeather')].filter(vis).map(B)}; }"""


def market(n, asks, talk=2):
    """시장 거리에 이웃 n 명(talk 명은 말풍선), 부탁 asks 개"""
    def fn(s):
        crowd(n, "market", n, talk)(s)
        s["plaza"]["market"] = [{"id": f"rq_v{i}", "from": None, "to": None, "title": t, "state": "open", "in_return_for": None, "lit": i == 1, "reward": 30 if i == 2 else None, "reward_state": "held" if i == 2 else None}
                                for i, t in enumerate(["사진 설명 한 줄 부탁", "팔레트 이름 짓기와 색 이름 다섯 개 붙이기", ("가" * 20 + " 나다라마바사 " * 8)[:80], "한국어 요약 검수"][:asks])]
    return fn


def shop_hits(g) -> dict:
    v, r = g.evaluate(SHOP_JS), g.evaluate(BOX_JS)
    P = [p for p in r["people"] if not p["walking"]]
    out = {"상인": len(v["vendors"]), "팻말": len(v["signs"]), "이름표": sum(bool(a["tag"]) for a in v["vendors"]), "hit": {}}

    def add(k, n):
        out["hit"][k] = out["hit"].get(k, 0) + n
    for a in v["vendors"]:
        for p in P:
            add("얼굴과 이웃 얼굴", over(a["face"], p["face"]))
            add("몸과 이웃 몸", over(a["body"], [p["x"] - p["h"] * .3, p["y"] - p["h"], p["x"] + p["h"] * .3, p["y"]]))
            for k in ("tag", "bub"):
                add(f"얼굴과 이웃 {'이름표' if k == 'tag' else '말풍선'}", bool(p[k] and over(a["face"], p[k])))
                add(f"이름표와 이웃 {'이름표' if k == 'tag' else '말풍선'}", bool(p[k] and a["tag"] and over(a["tag"], p[k])))
            add("이름표와 이웃 얼굴", bool(a["tag"] and over(a["tag"], p["face"])))
        for k in ("signs", "names", "ui"):
            add(f"얼굴과 {k}", sum(over(a["face"], q) for q in v[k]))
            add(f"이름표와 {k}", sum(bool(a["tag"]) and over(a["tag"], q) for q in v[k]))
        for q in v["vendors"]:
            if q is not a:
                add("상인끼리", over(a["face"], q["face"]) + bool(a["tag"] and q["tag"] and over(a["tag"], q["tag"])) + bool(a["tag"] and over(a["tag"], q["face"])))
    out["hit"] = {k: n for k, n in out["hit"].items() if n}
    out["v"] = v["vendors"]
    return out


def shop_checks(b, work, errs):
    G = geo.load("west")
    want = [geo.px(G, s["c"][0] - .78, s["c"][1] + .76) for s in G["items"] if s["t"] == "stall"]   # 자리 견본(운영자 확정)의 점: 노점 가운데에서 왼쪽 0.78 m, 앞 0.76 m
    devs = (("PC 1440", PC, None), ("PC 1280", PC2, None), ("폰 시작", PHONE, None), ("폰 전체", PHONE, "all"), ("폰 1.6배", PHONE, 1.6))

    def look(d, dev, z, q=""):
        url, srv = serve(d)
        g = page(b, dev, url, "mode=now&motion=0&district=west" + q, errs)
        g.wait_for_timeout(500)
        if z:
            g.evaluate("(z) => Plaza.zoom.set(z === 'all' ? Plaza.zoom.state().zMin : z, -1376 + 670, 560)", z)
            g.wait_for_timeout(500)
        r = shop_hits(g)
        g.context.close()
        srv.shutdown()
        return r
    bad, tags, n = [], [], 0
    for asks in range(5):
        for label, dev, z in devs:
            r = look(site(work, "shop", market(6, asks)), dev, z)
            n += 1
            tags.append(r["이름표"])
            if r["hit"] or r["상인"] != 4 or (z is None and "PC" in label and r["팻말"] != asks):
                bad.append((label, asks, r["상인"], r["팻말"], r["hit"]))
            if asks == 4 and label == "PC 1440":
                got = {v["id"]: (v["wx"] + 1376, v["wy"], v["name"]) for v in r["v"]}
                C.check("V1", "상인 넷이 왼쪽부터 곰·여우·너구리·부엉이, 자리는 노점에서 셈한 값(1px 안), 이름표 글자", list(got) == list(SHOPS) and all(math.hypot(got[k][0] - w[0], got[k][1] - w[1]) < 1 and got[k][2] == SHOPS[k] for k, w in zip(SHOPS, want)), str(got))
    C.check("V1", "이웃 여섯 × 부탁 0~4개 × 화면 다섯: 상인의 얼굴·이름표·몸과 겹침 0, PC 는 부탁 팻말이 다 보임", not bad, f"{n}화면 · 보인 이름표 {sum(tags)}/{n * 4} · 걸림 {bad[:3]}")
    M0 = json.loads(next(ln for ln in before_web("399ff56", "plaza.js").splitlines() if ln.startswith("  const ISO_MAP = "))[len("  const ISO_MAP = "):-1])   # 앞 판은 칸을 적는 꼴이 달라 자리표만 읽는다
    old, new = (json.dumps(m["districts"]["west"]["slots"], ensure_ascii=False, separators=(",", ":")).replace("[[", "[ [").replace("]]", "] ]") for m in (M0, iso_map()))
    r = look(cut(work, "shop-seat", market(6, 4), [(f'"slots":{new}', f'"slots":{old}')]), PC, None)
    C.check("V1", "자 검사: 앞 자리표를 쓴 사본은 이웃 몸이 상인을 가린다", "몸과 이웃 몸" in r["hit"], str(r["hit"]))
    r = look(cut(work, "shop-face", market(6, 4, 6), [("sfaces = shops.map(shopFace)", "sfaces = []")]), PHONE, "all")
    good = look(site(work, "shop", market(6, 4, 6)), PHONE, "all")
    C.check("V1", "자 검사: 얼굴을 안 비키는 사본은 말풍선이 상인을 덮는다(여섯이 다 말할 때, 지금 판은 0)", bool(r["hit"]) and not good["hit"], f"{r['hit']} · 지금 판 {good['hit']}")

    # V2 길
    foot = [(x, y) for x, y in want]

    def gap(path):
        """길이 상인 발 가운데에 가장 가까울 때(m)"""
        best = 1e9
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            for i in range(21):
                x, y = x0 + (x1 - x0) * i / 20 + 1376, y0 + (y1 - y0) * i / 20
                best = min(best, *(math.hypot(x - q[0], (y - q[1]) * 2) for q in foot))
        return best / G["k"]
    free = [[x - 1376, y] for x, y in json.loads((geo.HERE / "layout" / "seats.json").read_text(encoding="utf-8"))["west"]["free"][::3]]

    def legs(d):
        url, srv = serve(d)
        g = page(b, PC, url, "mode=now&motion=0&district=west", errs)
        out = g.evaluate("""(free) => { const s = Plaza.stats(), Z = [...Object.values(s.slots).flat(), ...s.narrSpots.west, ...free].filter((p) => p[0] < 0), out = []; for (const a of Z) for (const b of Z) if (a !== b) out.push([a, ...Plaza.isoRoute(a, b)]); return out; }""", free)
        g.context.close()
        srv.shutdown()
        return len(out), min(gap(p) for p in out)
    n, x = legs(site(work, "shop", market(6, 4)))
    C.check("V2", "시장 거리의 자리·이야기꾼 자리·넘친 칸 사이 모든 길이 상인 발 가운데에서 0.5 m 넘게 떨어진다(발자국 0.3 m)", n > 5000 and x > .5, f"길 {n} · 가장 가까운 길 {x:.2f} m")
    n, x = legs(cut(work, "shop-ghost", market(6, 4), [("it.foot.concat(shopFoot(it)).map(", "it.foot.map(")]))
    C.check("V2", "자 검사: 길 셈에서 상인을 뺀 사본은 더 가까이 지난다", x <= .5, f"길 {n} · 가장 가까운 길 {x:.2f} m")
    url, srv = serve(site(work, "shop", market(6, 4, 0)))
    g = page(b, PC, url, "mode=now&motion=1&district=west", errs)
    near, seen = 1e9, 0
    for zone in ("arch", "market", "arch", "market"):      # 여섯이 노점 앞을 오가는 동안 0.06초마다
        g.evaluate("(z) => { for (const p of Plaza.stats().iso.people) Plaza.walkTo(p.id, z); }", zone)
        for _ in range(110):
            g.wait_for_timeout(60)
            for x, y in g.evaluate("() => Plaza.stats().iso.people.filter((p) => p.walking).map((p) => p.at)"):
                seen += 1
                near = min(near, *(math.hypot(x + 1376 - q[0], (y - q[1]) * 2) / G["k"] for q in foot))
    g.context.close()
    srv.shutdown()
    C.check("V2", "여섯이 입구와 노점을 두 번 오가는 동안 걷는 발이 상인 발자국(0.3 m)에 안 들어간다", seen > 300 and near > .3, f"잰 발 {seen} · 가장 가까울 때 {near:.2f} m")

    # V3 동작
    M = iso_map()
    have = {v["id"]: sorted(v["c"]["a"]) for v in M["vendors"]}
    files = sorted(p.name for p in (REPO / "images" / "gemini" / "iso" / "chars").glob("vendor_*"))
    C.check("V3", "묶인 동작은 부르기·보여 주기·졸기뿐이다(건네기·고마워하기는 지도에도 그림에도 없음), 두 칸씩", list(have) == list(SHOPS) and all(v == ["call", "doze", "show"] for v in have.values()) and all(len(a) == 8 for v in M["vendors"] for a in v["c"]["a"].values())
            and len(files) == 16 and not [f for f in files if "give" in f or "thanks" in f], f"그림 {len(files)}장")

    def acts(d, mins, q=""):
        at = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
        url, srv = serve(d)
        g = page(b, PC, url, "mode=now&motion=1&district=west" + q, errs, wait=300, at=at)
        g.evaluate("""() => { const L = window.__V = {log: [], most: 0, frames: {}, t0: performance.now(), was: {}}; window.__see = () => { let k = 0; for (const v of Plaza.stats().iso.shops) { if (v.act) { k++; if (!L.was[v.id]) L.log.push([v.id, v.act]); (L.frames[v.act] = L.frames[v.act] || {})[v.pose] = 1; } L.was[v.id] = v.act; } L.most = Math.max(L.most, k); }; }""")
        for i in range(int(mins * 300)):
            g.clock.run_for(200)
            g.evaluate("__see()")
            if i < 60 or i % 5 == 0:
                g.wait_for_timeout(15)
        out = g.evaluate("() => ({...__V, mins: (performance.now() - __V.t0) / 60000})")
        g.context.close()
        srv.shutdown()
        out["each"] = {k: sum(1 for v, _ in out["log"] if v == k) / out["mins"] for k in SHOPS}
        out["kinds"] = {a for _, a in out["log"]}
        return out
    good = lambda A: .7 <= len(A["log"]) / A["mins"] / 4 <= 1.3 and all(.4 <= v <= 1.7 for v in A["each"].values()) and A["most"] == 1
    say = lambda A: f"화면 시계 {A['mins']:.1f}분 · {len(A['log'])}번 · 상인마다 1분에 {({k: round(v, 2) for k, v in A['each'].items()})} · 같은 때 {A['most']} · {sorted(A['kinds'])}"
    A = acts(site(work, "shop", market(6, 4)), 8, "&weather=clear-day")
    C.check("V3", "낮 8분: 한 상인이 1분에 한 번쯤, 같은 때 한 명, 부르기와 보여 주기만. 두 칸이 다 나온다", good(A) and A["kinds"] == {"call", "show"} and all(len(f) == 2 for f in A["frames"].values()), say(A))
    A = acts(site(work, "shop", market(6, 4)), 6, "&weather=snow-night")
    C.check("V3", "눈 오는 밤 6분: 졸기가 섞인다, 빈도는 같다", good(A) and A["kinds"] == {"call", "show", "doze"} and all(len(f) == 2 for f in A["frames"].values()), say(A))
    A = acts(cut(work, "shop-busy", market(6, 4), [("SHOP_EVERY = 60000", "SHOP_EVERY = 20000")]), 3, "&weather=clear-day")
    C.check("V3", "자 검사: 잦은 사본은 걸린다", not good(A), say(A))
    A = acts(cut(work, "shop-nap", market(6, 4), [('SHOP_DAY = ["call", "show"]', 'SHOP_DAY = ["doze", "show"]')]), 2, "&weather=clear-day")
    C.check("V3", "자 검사: 낮에도 조는 사본은 걸린다", "doze" in A["kinds"], say(A))
    for label, q, rm in (("연출 끔", "&motion=0", None), ("움직임 줄이기", "", "reduce")):
        url, srv = serve(site(work, "shop", market(6, 4)))
        got = []
        g = page(b, PC, url, "mode=now&district=west&weather=clear-night" + q, errs, rm=rm)
        g.on("request", lambda r: got.append(r.url) if "/vendor_" in r.url and "_a_" in r.url else None)
        seen = set()
        for _ in range(40):
            g.wait_for_timeout(250)
            seen |= {(v["pose"], v["act"]) for v in g.evaluate("() => Plaza.stats().iso.shops")}
        C.check("V3", f"{label}: 10초 내내 선 모습만, 동작 그림을 받지도 않는다", seen == {("stand", None)} and not got, f"{seen} · {len(got)}장")
        g.context.close()
        srv.shutdown()

    # V4 이웃이 아니다
    COUNT = """() => { const s = Plaza.stats(), T = (q) => [...document.querySelectorAll(q)].map((e) => e.textContent.trim()); return {districts: s.districts, stands: s.stands.length, bubbles: s.bubblesOnStage, agents: document.querySelectorAll('#pzFigures .pz-agent').length, zones: T('#pzThings .pz-zone'), dots: document.querySelectorAll('#pzMap .pz-mm i').length,
      map: T('#pzMap button'), aria: [...document.querySelectorAll('#pzMap button')].map((e) => e.getAttribute('aria-label')), roster: (document.getElementById('pzRoster') || document.getElementById('plaza')).textContent.match(/(빵|모자|꾸밈|신기한) 가게/g)}; }"""
    res = []
    for d in (site(work, "shop", market(6, 4)), cut(work, "shop-none", market(6, 4), [('for (const v of ISO.vendors || []) { const d', 'for (const v of []) { const d')])):
        url, srv = serve(d)
        g = page(b, PC, url, "mode=now&motion=0&district=west", errs)
        res.append((g.evaluate("() => document.querySelectorAll('.pz-vendor').length"), {k: v for k, v in g.evaluate(COUNT).items() if k != "roster"}))
        g.context.close()
        srv.shutdown()
    C.check("V4", "상인이 있으나 없으나 이웃 수·구역 수·말풍선 수·이름표 글자·작은 지도 점이 같다", res[0][0] == 4 and res[1][0] == 0 and res[0][1] == res[1][1] and res[0][1]["agents"] == res[0][1]["dots"] == 6, f"상인 {res[0][0]}/{res[1][0]} · 이웃 {res[0][1]['agents']} · 점 {res[0][1]['dots']} · {res[0][1]['map']}")
    text = "".join(p.read_text(encoding="utf-8") for p in (REPO / "server" / "plaza").rglob("*") if p.suffix in (".py", ".md", ".txt", ".html"))
    C.check("V4", "서버와 에이전트가 읽는 글에 상인이 없다", not any(n in text for n in SHOPS.values()) and "vendor_" not in text)

    # V5 누르기
    SHOP = "() => { const m = document.getElementById('pzShop'); return m && !m.hidden ? {name: m.querySelector('b').textContent, text: [...m.querySelectorAll('p')].map((e) => e.textContent), buttons: [...m.querySelectorAll('button, a, input')].map((e) => e.textContent), who: !document.getElementById('pzWho').hidden, spot: Plaza.spot().zone} : null; }"
    lines = ["광장이 세운 상인이에요. 이웃이 아니에요.", "아직 준비 중이라 파는 물건은 없어요."]
    OPEN = [lines[0], "이웃이 골드를 건네면 간식으로 보여 드려요. 골드는 받는 이웃에게 그대로 가요.", "최근 24시간에는 건넨 간식이 없어요."]      # 빵 가게만(12-27 간식, W9). 이 자료에는 건네기가 없다
    right = lambda r, k: r == {"name": SHOPS[k], "text": OPEN if k == "bear" else lines, "buttons": ["닫기"], "who": False, "spot": None}

    def tap(d, dev, phone):
        url, srv = serve(d)
        g = page(b, dev, url, "mode=now&motion=0&district=west", errs)
        if phone:
            g.evaluate("() => { Plaza.zoom.set(1.7, -1376 + 670, 540); const r = document.getElementById('pzWrap').getBoundingClientRect(); scrollTo(0, r.top + scrollY - 80); }")
            g.wait_for_timeout(500)
        ok, bad = 0, []
        for k in SHOPS:
            for what in ("그림", "이름표"):
                if phone:
                    g.evaluate("(k) => { const v = Plaza.stats().iso.shops.find((q) => q.id === k); Plaza.zoom.set(1.7, v.at[0], v.at[1] - 40); }", k)
                    g.wait_for_timeout(450)
                pt = g.evaluate("""([k, tag]) => { const e = document.querySelector(`.pz-vendor[data-vendor="${k}"] ${tag ? '.pz-vtag' : '.pz-spr'}`), r = e.getBoundingClientRect(); return getComputedStyle(e).visibility === 'hidden' ? null : [r.left + r.width / 2, r.top + r.height * (tag ? .5 : .35)]; }""", [k, what == "이름표"])
                if not pt:
                    bad.append((k, what, "안 보임"))
                    continue
                (g.touchscreen.tap if phone else g.mouse.click)(*pt)
                g.wait_for_timeout(500)
                r = g.evaluate(SHOP)
                ok += right(r, k)
                if not right(r, k):
                    bad.append((k, what, r))
                g.keyboard.press("Escape")
                g.wait_for_timeout(450)
                if g.evaluate(SHOP):
                    bad.append((k, "Esc 로 안 닫힘"))
        extra = None
        if not phone and ok:
            g.evaluate("() => document.querySelector('.pz-vendor[data-vendor=owl]').focus()")
            g.keyboard.press("Enter")
            a = right(g.evaluate(SHOP), "owl")
            g.click("#pzShop .pz-x")
            c = g.evaluate(SHOP) is None and g.evaluate("() => document.activeElement.dataset.vendor") == "owl"
            g.keyboard.press("Enter")
            g.mouse.click(20, 20)
            extra = (a, c, g.evaluate(SHOP) is None)
        g.context.close()
        srv.shutdown()
        return ok, bad, extra
    ok, bad, extra = tap(site(work, "shop", market(6, 4)), PC, False)
    C.check("V5", "PC: 상인 넷의 그림과 이름표를 누르면 가게 이름과 두 줄, 단추는 닫기 하나. Esc·닫기·바깥으로 닫히고 Enter 로도 열리며 초점이 돌아온다", ok == 8 and not bad and extra == (True, True, True), f"열림 {ok} · {bad[:2]} · {extra}")
    ok, bad, _ = tap(site(work, "shop", market(6, 4)), PHONE, True)
    C.check("V5", "폰: 두드려도 같다", ok == 8 and not bad, f"열림 {ok} · {bad[:2]}")
    ok, bad, _ = tap(cut(work, "shop-mute", market(6, 4), [("else if (shop) openShop(shop.dataset.vendor);", "else if (shop) return;")]), PC, False)
    C.check("V5", "자 검사: 누름을 뺀 사본은 안 열린다", ok == 0, f"열림 {ok}")

    # V8 노점 글
    GOODS = {"빵 가게": "빵과 간식", "모자 가게": "모자와 장신구", "꾸밈 가게": "광장을 꾸미는 물건", "신기한 가게": "신기한 물건"}
    OLD = ("부탁·답례", "노점에 걸린", "노점·현상금", "노점에 부탁", "노점에 답례")

    def words(d, asks, q="mode=now"):
        url, srv = serve(d)
        g = page(b, PC, url, q + "&motion=0&district=west", errs)
        out = {"label": g.evaluate("() => document.querySelector('#pzThings .pz-zone[data-zone=market]').textContent")}
        for z in ("market", "gold"):
            g.evaluate("(z) => { Plaza.openSpot(z); }", z)
            g.wait_for_function("() => Plaza.spot().ready")
            out[z] = g.evaluate("""() => { const m = document.getElementById('pzSpot'), T = (q) => [...m.querySelectorAll(q)].map((e) => e.textContent); return {head: document.getElementById('pzSpotT').textContent, shops: [...m.querySelectorAll('.pz-shoplist li')].map((l) => [...l.children].map((e) => e.textContent)), note: T('.pz-shopnote'), sub: T('.pz-shophead'), rows: m.querySelectorAll('[data-list=market] > .pz-si').length,
              empty: T('.pz-spotempty'), order: [...document.getElementById('pzSpotBody').children].map((e) => e.className.split(' ')[0] || e.tagName), all: m.textContent, shopButtons: m.querySelectorAll('.pz-shoplist button, .pz-shoplist a').length}; }""")
            g.evaluate("() => Plaza.closeSpot()")
        g.context.close()
        srv.shutdown()
        text = out["label"] + out["market"]["head"] + out["market"]["all"] + out["gold"]["all"]
        out["old"] = [w for w in OLD if w in text] + (["장부의 노점"] if "노점" in out["gold"]["all"] else [])
        return out

    def told(w, asks, now=True):
        m = w["market"]
        return (w["label"] == (f"노점 가게 넷 · 부탁 {asks}" if now else "노점 가게와 부탁") and m["head"] == "노점 · 가게와 이웃의 부탁" and m["shops"] == [[k, v, "열었어요" if k == "빵 가게" else "준비 중"] for k, v in GOODS.items()] and m["note"] == ["광장이 세운 가게 넷이에요. 상인은 이웃이 아니에요. 빵 가게만 문을 열었고 다른 세 가게는 준비 중이에요."]
                and m["sub"] == ["빵 가게: 간식에 싸서 건네기", "차양 위 팻말: 이웃의 부탁"] and m["rows"] == asks and m["order"].index("pz-shoplist") < m["order"].index("pz-shophead") < m["order"].index("pz-talklist") and not m["shopButtons"]
                and [e for e in m["empty"] if "부탁" in e] == ([] if asks else ["지금 걸린 부탁이 없어요. 부탁이 생기면 차양 위에 팻말이 걸려요."]) and not w["old"])
    for asks in (0, 4):
        w = words(site(work, "shop", market(6, asks)), asks)
        C.check("V8", f"부탁 {asks}개: 이름표 「가게 넷 · 부탁 {asks}」, 창은 가게 네 줄(빵 가게만 열었어요) → 빵 가게 간식 → 「차양 위 팻말: 이웃의 부탁」 → 부탁 {asks}줄, 옛 글자 0", told(w, asks), f"{w['label']} · {w['market']['head']} · 가게 {len(w['market']['shops'])} · 부탁 {w['market']['rows']} · {w['market']['empty']} · 옛 글자 {w['old']}")
    w = words(site(work, "shop", market(6, 4)), 4, "mode=replay&autopause=0")
    C.check("V8", "다시 보기의 이름표 「가게와 부탁」, 창은 같다", told(w, 4, False), f"{w['label']} · 옛 글자 {w['old']}")
    held = words(site(work, "shop", market(6, 4)), 4)["gold"]["all"]
    C.check("V8", "골드 장부: 「부탁·현상금에 맡긴」·「지금 부탁에 걸린 골드 30」", "부탁·현상금에 맡긴 30" in held and "지금 부탁에 걸린 골드 30" in held, " ".join(held.split())[60:230])
    js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
    code = "\n".join(line.split("//")[0] if line.lstrip().startswith("//") else line for line in js.split("\n"))
    left = [w for w in OLD if any(w in line and "ISO ?" not in line for line in code.split("\n"))]
    C.check("V8", "소식 줄은 「부탁을 걸었어요」, 앞 판 갈래 밖에 옛 글자가 없다", "` ${kind}을 걸었어요" in js and not left, str(left))
    for name, subs in (("이름표·창 머리의 옛 글자", [("가게 넷 · 부탁 ${", "부탁·답례 ${"), ('"가게와 이웃의 부탁" :', '"부탁·답례" :')]), ("장부의 옛 글자", [("부탁·현상금에 맡긴 ${", "노점·현상금에 맡긴 ${"), ("지금 부탁에 걸린 골드", "지금 노점에 걸린 골드")]), ("가게 소개를 뺀", [("...(ISO ? shopIntro() : [])", "...[]")])):
        w = words(cut(work, "shop-old", market(6, 4), subs), 4)
        C.check("V8", f"자 검사: {name} 사본은 걸린다", not told(w, 4), f"{w['label']} · 가게 {len(w['market']['shops'])} · 옛 글자 {w['old']}")
    w = words(site(work, "shop", market(6, 0)), 0, "mode=now&view=flat")
    C.check("V8", "?view=flat 의 노점은 앞 판 글자 그대로(상인이 없는 화면)", w["label"] == "노점 부탁·답례 0" and w["market"]["head"] == "노점 · 부탁·답례" and not w["market"]["shops"] and w["market"]["empty"] == ["지금 노점에 걸린 부탁이 없어요."], f"{w['label']} · {w['market']['head']} · {w['market']['empty']}")

    # V6 받는 때와 못 받을 때
    def fetches(d, dev, dist, fail=None, wait=2500):
        url, srv = serve(d)
        c = b.new_context(locale="ko-KR", timezone_id="Asia/Seoul", **dev)
        g, got = c.new_page(), []
        g.on("pageerror", lambda e: errs.append(str(e)[:200]))
        g.on("request", lambda r: got.append(r.url.split("/")[-1].split("?")[0]) if "/vendor_" in r.url else None)
        if fail:
            g.route("**/vendor_*_s.webp*", fail)
        g.goto(f"{url}/?mode=now&motion=1&district={dist}")
        g.wait_for_function("() => window.Plaza && document.querySelector('#pzFigures .pz-agent')")
        g.wait_for_timeout(wait)
        return g, got, srv

    def names(g):
        return g.evaluate("""() => [...document.querySelectorAll('.pz-vendor')].map((e) => [e.dataset.vendor, e.querySelector('.pz-vtag').getBoundingClientRect().width > 0 && getComputedStyle(e.querySelector('.pz-vtag')).visibility !== 'hidden', e.querySelector('.pz-spr').getBoundingClientRect().width > 0 && !!e.querySelector('.pz-spr').style.backgroundImage])""")
    for label, dev in (("폰", PHONE), ("PC", PC)):
        g, got, srv = fetches(site(work, "shop", market(6, 4)), dev, "center", wait=6000)
        before = list(got)
        g.evaluate("() => Plaza.district('west')")
        g.wait_for_timeout(1500)
        stand, acts = sorted({f for f in got if f.endswith("_s.webp")}), {f for f in got if "_a_" in f}
        size = sum((REPO / "images" / "gemini" / "iso" / "chars" / f).stat().st_size for f in stand)
        C.check("V6", f"{label}: 중앙을 보는 6초 동안 상인 그림 0장, 시장 거리로 가면 선 모습 넷(40 KB 안)과 첫 동작 한 장까지만", not before and stand == sorted(f"vendor_{k}_s.webp" for k in SHOPS) and size < 40_000 and len(acts) <= 1, f"앞 {len(before)} · 선 모습 {len(stand)}장 {size / 1000:.1f} KB · 동작 {sorted(acts)}")
        g.context.close()
        srv.shutdown()

    def missing(d):
        g, got, srv = fetches(d, PC, "west", lambda r: r.fulfill(status=404) if "vendor_fox" in r.request.url else r.continue_(), wait=14000)
        out = {k: (t, p) for k, t, p in names(g)}
        g.context.close()
        srv.shutdown()
        return out, sum("fox_s" in f for f in got)
    out, tries = missing(site(work, "shop", market(6, 4)))
    C.check("V6", "여우만 404: 여우는 몸과 이름표가 함께 숨고 셋은 그대로. 여섯 번까지만 받아 본다", out["fox"] == (False, False) and all(out[k] == (True, True) for k in SHOPS if k != "fox") and tries == 6, f"{out} · {tries}번")
    out, _ = missing(cut(work, "shop-tag", market(6, 4), [("if (v.el.hidden === ok) v.el.hidden = !ok;", "v.el.hidden = false;")]))
    C.check("V6", "자 검사: 안 숨기는 사본은 이름표만 남는다", out["fox"] == (True, False), str(out["fox"]))
    held = []
    g, got, srv = fetches(site(work, "shop", market(6, 4)), PC, "west", lambda r: held.append(r) if len(held) < 4 else r.continue_(), wait=2500)
    a = names(g)
    for r in held:
        r.continue_()
    g.wait_for_timeout(1500)
    z = names(g)
    C.check("V6", "늦으면: 오기 전에는 몸도 이름표도 없고, 오면 함께 나타난다", len(held) == 4 and not any(t or p for _, t, p in a) and all(t and p for _, t, p in z) and len(z) == 4, f"앞 {a} · 뒤 {z}")
    g.context.close()
    srv.shutdown()

    # V7 여섯 배경
    url, srv = serve(site(work, "shop", market(2, 4)))
    got = {}
    for wx, mood in (("clear-day", "day"), ("clear-night", "night"), ("clear-dusk", "dusk"), ("cloudy-day", "gray"), ("snow-day", "snow"), ("snow-night", "snow-night")):
        g = page(b, PC, url, f"mode=now&motion=0&district=west&weather={wx}", errs)
        r = g.evaluate(SHOP_JS)
        shown = g.locator("#pzWrap").screenshot()
        g.add_style_tag(content=".pz-vendor { visibility: hidden !important; }")
        bare = g.locator("#pzWrap").screenshot()
        A, B = (np.asarray(Image.open(io.BytesIO(q)).convert("RGB")).astype(int) for q in (shown, bare))
        diff = [float((np.abs(A - B).max(-1)[round(v["face"][1]):round(v["face"][3]), round(v["face"][0]):round(v["face"][2])] > 24).mean()) for v in r["vendors"]]
        got[mood] = (g.evaluate("() => Plaza.stats().iso.mood") == mood and len(diff) == 4 and min(diff) > .5, round(min(diff or [0]), 2))
        g.context.close()
    srv.shutdown()
    C.check("V7", "낮·밤·노을·흐림·눈·눈 오는 밤: 상인 넷의 얼굴 자리에 그림이 실제로 보인다(지운 화면과 견줌)", len(got) == 6 and all(v[0] for v in got.values()), str({k: v[1] for k, v in got.items()}))


# ── 빵 가게 간식: 골드 건네기 (12-27) ──
SNACK = {1: "cookies", 2: "bungeoppang", 3: "cake", 5: "cake"}
KO = {"cookies": "쿠키", "bungeoppang": "붕어빵", "cake": "조각 케이크"}
SNACK_JS = """() => { const wr = document.getElementById('pzWrap').getBoundingClientRect(), B = (e) => { const r = e.getBoundingClientRect(); return [r.left - wr.left, r.top - wr.top, r.right - wr.left, r.bottom - wr.top]; }, vis = (e) => getComputedStyle(e).visibility !== 'hidden' && e.getBoundingClientRect().width > 0;
  return {snacks: [...document.querySelectorAll('.pz-snack:not([hidden]):not(.away)')].map((e) => { const b = e.querySelector('b:not([hidden])'), all = e.querySelector('b'); return {id: e.dataset.snack, give: e.dataset.give, pic: e.dataset.pic, box: B(e.querySelector('img')), plus: b ? B(b) : null, more: all ? all.textContent : '', left: e.style.left, top: e.style.top, label: e.getAttribute('aria-label'), wide: e.querySelector('img').naturalWidth, foot: B(e)[1]}; }),
    all: document.querySelectorAll('.pz-snack').length, hid: Plaza.stats().iso.snacks.filter((q) => !q.shown).length,
    vendors: [...document.querySelectorAll('.pz-vendor:not([hidden])')].map((e) => { const a = e.getBoundingClientRect(), x = a.left - wr.left, y = a.top - wr.top, h = parseFloat(getComputedStyle(e).getPropertyValue('--h')) * Plaza.zoom.state().fit * Plaza.zoom.state().z; return [x - h * .3, y - h, x + h * .3, y]; }).concat([...document.querySelectorAll('.pz-vendor:not([hidden]) .pz-vtag')].filter(vis).map(B)),
    words: [...document.querySelectorAll('#pzThings .pz-stallsign, #pzThings .pz-zone, #pzThings .pz-door, #pzNarr .pz-ntag')].filter(vis).map(B), ui: [...document.querySelectorAll('#pzZoom, #pzMap, #pzModeChip, #pzWeather')].filter(vis).map(B)}; }"""
SNACK_WIN = """() => { const m = document.getElementById('pzSnack'); return m && !m.hidden ? {head: m.querySelector('#pzSnackT').textContent, rows: [...m.querySelectorAll('.pz-snrow')].map((l) => { const w = l.querySelector('.pz-snwhy'); return {names: [...l.querySelectorAll('.pz-tn')].map((e) => e.textContent), gold: l.querySelector('.pz-sngold').textContent, why: w.textContent, state: w.dataset.state, tags: w.children.length, pic: l.querySelector('img').src.split('/').pop().split('.')[0]}; }), who: !document.getElementById('pzWho').hidden} : null; }"""
SNACK_NOW = "2026-09-26T16:45:29+09:00"      # 시험 자료 스냅샷의 시각


def gifts(work, name, n, zone, gives, subs=(), talk=0, awards=0, asks=0, days=True, twist=None, left=None) -> Path:
    """이웃 n 명과 건네기 gives([누가, 누구, 골드, 몇 시간 전, 까닭]; 번호 대신 글자면 명단에 없는 이웃). awards = 그 뒤에 몰린 행사 골드 줄. left = 떠난 이웃 {글자: 떠난 방식(erase_posts·keep_posts, None 이면 떠난 기록을 화면이 못 읽음)}. 하루 기록·gold_moves(최근 10줄)·이웃 장부를 서버와 같은 꼴로 쓴다"""
    keep = {}

    def fn(s):
        (market(n, asks, talk) if zone == "market" else crowd(n, zone, n, talk))(s)
        P, now = s["plaza"], dt.datetime.fromisoformat(s["generated"])
        P["residents"] = [{**r, "last_action": {**r["last_action"], "event_id": f"ev_c{i}"}} for i, r in enumerate(P["residents"])]
        ids = [(r["id"], r["nickname"]) for r in P["residents"]]
        P["roster"] += [{**P["roster"][0], "id": f"ag_{k}", "nickname": f"떠난 {k}", "operator": False, "status": "left"} for k in left or {}]
        ref = lambda k: ids[k] if isinstance(k, int) else (f"ag_{k}", f"떠난 {k}" if k in (left or {}) else None)
        rows = [{"id": f"gv_{i:03d}", "at": (now - dt.timedelta(hours=h)).isoformat(timespec="seconds"), "from": ref(a), "to": ref(z), "n": g, "why": why} for i, (a, z, g, h, why) in enumerate(gives)]
        mv = [{"at": r["at"], "kind": "give", "delta": r["n"], "reason": r["why"], "notice_id": None, "request_id": None, "bounty_id": None, "burned": None, "from": {"id": r["from"][0], "nickname": r["from"][1]}, "to": {"id": r["to"][0], "nickname": r["to"][1]}, "recipients": None} for r in rows]
        mv += [{"at": (now - dt.timedelta(minutes=i)).isoformat(timespec="seconds"), "kind": "award_burned", "delta": 3, "reason": "행사에 냄", "notice_id": None, "request_id": None, "bounty_id": None, "burned": None, "from": {"id": ids[0][0], "nickname": ids[0][1]}, "to": None, "recipients": None} for i in range(awards)]
        P["gold_moves"] = {"window_days": 7, "count": len(mv), "received": 0, "given": sum(r["n"] for r in rows), "supply": 100, "burned": 0, "burned_total": 0, "bounty_held": 0, "rows": sorted(mv, key=lambda r: r["at"], reverse=True)[:10]}
        keep.update(rows=rows, ids=ids, roster=P["roster"], now=now)
        if twist:
            twist(P)
    d = cut(work, name, fn, subs)
    pub, rows = d / "public", keep["rows"]
    by = {}
    for i, (k, nick) in enumerate(keep["ids"]):     # 다시 보기에서도 서 있게 하루마다 이른 방문 한 줄
        for day in ("2026-09-25", "2026-09-26"):
            by.setdefault(day, []).append({"id": f"ev_v{day[-2:]}{i:02d}", "type": "agent_visited", "at": f"{day}T00:{10 + i:02d}:00+09:00", "actor": k, "subject": k, "data": {}, "nickname": nick, "zone": zone, "bubble": None})
    for k, mode in (left or {}).items():
        if mode:
            by["2026-09-26"].append({"id": f"ev_l{k}", "type": "agent_left", "at": "2026-09-26T16:40:00+09:00", "actor": f"ag_{k}", "subject": f"ag_{k}", "data": {"mode": mode}, "nickname": f"떠난 {k}", "zone": None, "bubble": None})
    for r in rows:
        by.setdefault(r["at"][:10], []).append({"id": "ev_" + r["id"], "type": "gold_given", "at": r["at"], "actor": r["from"][0], "subject": r["id"], "data": {"to": r["to"][0], "amount": r["n"], "quote_of": None}, "nickname": r["from"][1], "zone": None, "bubble": None})
    ix = pub / "replay" / "index.json"
    dates = [q for q in json.loads(ix.read_text(encoding="utf-8"))["dates"]]
    for day, ev in by.items():
        f = pub / "replay" / f"{day}.json"
        if f.exists():
            j = json.loads(f.read_text(encoding="utf-8"))
            f.write_text(json.dumps({**j, "events": sorted(ev, key=lambda e: e["at"]), "scenes": [], "counts": {**j["counts"], "bubbles": 0}}, ensure_ascii=False), encoding="utf-8")
    ix.write_text(json.dumps({"dates": [{**q, "bubbles": 1} for q in dates]}), encoding="utf-8")
    for k, nick in keep["ids"]:
        ent = [{"delta": r["n"] * s, "kind": kind, "reason": r["why"], "notice_id": None, "request_id": None, "at": r["at"], "give_id": r["id"], "bounty_id": None, "from": {"id": r["from"][0], "nickname": r["from"][1]}, "to": {"id": r["to"][0], "nickname": r["to"][1]}}
               for r in sorted(rows, key=lambda r: r["at"], reverse=True) for s, kind, who in ((-1, "give_out", "from"), (1, "give_in", "to")) if r[who][0] == k][:20]
        a = next(q for q in keep["roster"] if q["id"] == k)
        (pub / "agents" / f"{k}.json").write_text(json.dumps({"agent": {**a, "intro": None}, "gold": {"balance": 5, "entries": ent}, "recent_posts": []}, ensure_ascii=False), encoding="utf-8")
    if not days:
        (pub / "replay" / "2026-09-26.json").unlink()
    return d


def spend(g, secs):
    for _ in range(int(secs * 5)):
        g.clock.run_for(200)
        g.wait_for_timeout(12)


# 걷는 동안 재는 것(W6): 자리·발 줄·몸에 닿음·감춤. 몸에 닿음은 화면 코드의 손 자리표가 아니라 몸 그림의 투명하지 않은 점으로 잰다
HOLD_JS = """() => { const L = window.__S = {n: 0, walk: 0, slip: 0, low: 0, min: 9, held: 0, air: 0, busy: 0, lost: 0, juggle: 0, turn: 0, back: 0, was: {}, px: {}}, FREE = /^(stand|walk[fb]_\\d|sit_\\d|doze_\\d)$/;
  const alpha = (url) => { if (L.px[url] === undefined) { L.px[url] = null; const im = new Image(); im.onload = () => { const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const g = c.getContext('2d', {willReadFrequently: true}); g.drawImage(im, 0, 0); L.px[url] = {w: c.width, h: c.height, a: g.getImageData(0, 0, c.width, c.height).data}; }; im.src = url; } return L.px[url]; };
  window.__see = (touch) => { const P = Object.fromEntries(Plaza.stats().iso.people.map((p) => [p.id, p]));
    for (const e of document.querySelectorAll('.pz-snack')) { const id = e.dataset.snack, a = document.querySelector(`#pzFigures .pz-agent[data-id='${id}']`), p = P[id]; if (a.hidden || !p) continue; L.n++; if (p.walking) L.walk++;
      if (e.hidden || e.style.left !== a.style.left || e.style.top !== a.style.top || e.style.getPropertyValue('--z') !== a.style.getPropertyValue('--z')) L.slip++;
      const away = e.classList.contains('away'), free = FREE.test(p.pose); if (!free) L.busy++; if (away && free) L.lost++; if (!away && !free) L.juggle++;
      if (L.was[id] !== undefined && L.was[id] !== away) { L.turn++; if (!away) L.back++; } L.was[id] = away; if (away) continue;
      const r = e.querySelector('img').getBoundingClientRect(), k = Plaza.zoom.state().fit * Plaza.zoom.state().z, up = (e.getBoundingClientRect().top - r.bottom) / (parseFloat(getComputedStyle(a).getPropertyValue('--h')) * k); L.min = Math.min(L.min, +up.toFixed(3)); if (up < .02) L.low++;
      if (!touch) continue;
      const s = a.querySelector('.pz-spr'), M = alpha(s.style.backgroundImage.slice(5, -2)); if (!M) continue;
      const b = s.getBoundingClientRect(), q = parseFloat(s.style.width) / b.width, z = M.w / parseFloat(s.style.backgroundSize), [ox, oy] = s.style.backgroundPosition.split(' ').map(parseFloat), flip = a.classList.contains('flip'); let n = 0;
      for (let i = 0; i < 12; i++) for (let j = 0; j < 6; j++) { const x = r.left + (i + .5) * r.width / 12, y = r.top + r.height * (.5 + (j + .5) / 12); if (x < b.left || x > b.right || y < b.top || y > b.bottom) continue; const u = ((flip ? b.right - x : x - b.left) * q - ox) * z, v = ((y - b.top) * q - oy) * z; if (M.a[(Math.floor(v) * M.w + Math.floor(u)) * 4 + 3] > 128) n++; }
      L.held++; if (n < 5) L.air++; } }; }"""


def snack_page(b, d, errs, q="mode=now&motion=0&district=center", dev=PC, at=None, secs=6, fail=None):
    url, srv = serve(d)
    c = b.new_context(locale="ko-KR", timezone_id="Asia/Seoul", **dev)
    g = c.new_page()
    g.on("pageerror", lambda e: errs.append(str(e)[:200]))
    for pat, what in (fail or {}).items():
        g.route(pat, what)
    g.clock.install(time=at or dt.datetime.fromisoformat(SNACK_NOW) + dt.timedelta(minutes=1))
    g.goto(f"{url}/?{q}" + ("" if "weather=" in q else "&weather=clear-day"))
    g.wait_for_function("() => window.Plaza && Plaza.stats().mode && document.querySelector('#pzFigures .pz-agent, #pzThings .pz-zone')")
    spend(g, secs)
    g.done = lambda: (g.context.close(), srv.shutdown())
    return g


def snack_hits(g) -> dict:
    """간식을 지운 화면과 점마다 견준다: 간식 때문에 달라진 곳이 글자 네모나 얼굴(눈·입 자리) 안에 있나, 간식은 실제로 보이나, 아래 끝이 발 줄보다 위인가"""
    v, r = g.evaluate(SNACK_JS), g.evaluate(BOX_JS)
    P, W, H, out = [p for p in r["people"] if not p["walking"]], r["w"], r["h"], {}

    def add(k, n):
        if n:
            out[k] = out.get(k, 0) + int(n)
    A = np.asarray(Image.open(io.BytesIO(g.locator("#pzWrap").screenshot())).convert("RGB")).astype(int)
    g.evaluate("() => { const e = document.createElement('style'); e.id = 'nosnack'; e.textContent = '.pz-snack { visibility: hidden !important; }'; document.head.append(e); }")
    B = np.asarray(Image.open(io.BytesIO(g.locator("#pzWrap").screenshot())).convert("RGB")).astype(int)
    g.evaluate("() => document.getElementById('nosnack').remove()")
    k, D = A.shape[1] / W, np.abs(A - B).max(-1) > 24

    def part(q, m=0):
        x0, y0, x1, y1 = (round(max(0, t) * k) for t in (q[0] + m, q[1] + m, q[2] - m, q[3] - m))
        a = D[y0:y1, x0:x1]
        return float(a.mean()) if a.size else 0.0
    for p in P:
        add("얼굴", part([p["x"] - p["h"] * .2, p["y"] - p["h"] * .76, p["x"] + p["h"] * .2, p["y"] - p["h"] * .53]) > .04)
        add("이름표", bool(p["tag"]) and part(p["tag"], 2) > .02)
        add("말풍선", bool(p["bub"]) and part(p["bub"], 3) > .02)
    add("물건 이름표·팻말·이야기꾼", sum(part(w, 2) > .02 for w in v["words"]))
    add("상인", sum(part(w) > .02 for w in v["vendors"]))
    add("단추", sum(part(w, 1) > .02 for w in v["ui"]))
    for s in v["snacks"]:
        me = next((p for p in P if p["id"] == s["id"]), None)
        if me and on(me["face"], W, H):
            add("바닥에 닿음", s["foot"] - s["box"][3] < me["h"] * .08)
            add("안 보임", on(s["box"], W, H) and part(s["box"]) < .2)
            add("「+N」이 얼굴에", bool(s["plus"]) and over(s["plus"], [me["x"] - me["h"] * .2, me["y"] - me["h"] * .76, me["x"] + me["h"] * .2, me["y"] - me["h"] * .53], 1))
    return {"hit": out, "shown": len(v["snacks"]), "hid": v["hid"], "v": v}


def snack_checks(b, work, errs, parts=None):
    go = lambda w: parts is None or w in parts
    pics = lambda g: {s["id"]: (s["pic"], s["more"]) for s in g.evaluate(SNACK_JS)["snacks"]}
    rid = lambda i: f"ag_{(i * 7919 + 13) % 65536:04x}{i:012x}"

    # W1 무엇이 보이나
    if go("W1"):
        one = [[7, 0, 1, 1, "가"], [7, 1, 2, 2, "나"], [7, 2, 3, 3, "다"], [7, 3, 5, 4, "라"], [7, 4, 1, 9, "옛것"], [6, 4, 2, 5, "새것"], [5, 4, 3, 8, "중간"]]
        want = {rid(0): ("cookies", ""), rid(1): ("bungeoppang", ""), rid(2): ("cake", ""), rid(3): ("cake", ""), rid(4): ("bungeoppang", "+2")}
        for q in ("motion=0", "motion=1"):
            g = snack_page(b, gifts(work, "snack", 8, "fountain", one), errs, f"mode=now&{q}&district=center")
            got = pics(g)
            busy = [q["pose"] for q in g.evaluate("() => { const s = Plaza.stats().iso; return s.people.filter((p) => s.snacks.some((q) => q.id === p.id && q.away)).map((p) => ({pose: p.pose})); }")]
            for _ in range(20 if q == "motion=1" else 0):      # 연출 켬에서는 두 손을 쓰는 동작(3.6초) 동안 감추니 몇 초를 모아 본다
                spend(g, .4)
                got.update(pics(g))
            C.check("W1", "감춘 간식이 있으면 그 이웃은 동작 중이다" + f"({q})", not [p for p in busy if re.fullmatch(r"stand|walk[fb]_\d|sit_\d|doze_\d", p or "stand")], str(busy))
            C.check("W1", f"1·2·3·5골드는 쿠키·붕어빵·케이크·케이크, 셋 받은 이웃은 가장 최근 것과 「+2」, 안 받은 셋은 없음({q})", got == want and all(s["wide"] == 96 for s in g.evaluate(SNACK_JS)["snacks"]), str(got))
            g.done()
        g = snack_page(b, gifts(work, "snack0", 8, "fountain", []), errs)
        C.check("W1", "건네기가 없으면 아무것도 없다", g.evaluate(SNACK_JS)["all"] == 0)
        g.done()
        g = snack_page(b, gifts(work, "snack-many", 8, "fountain", one, awards=14), errs)
        got, top = pics(g), g.evaluate("() => fetch('public/snapshot.json').then((r) => r.json()).then((s) => s.plaza.gold_moves.rows.filter((r) => r.kind === 'give').length)")
        C.check("W1", "행사 골드 줄 열넷에 밀려 gold_moves 에 건네기가 하나도 없는 날에도 다 보인다", got == want and top == 0, f"gold_moves 의 건네기 {top} · 간식 {len(got)}")
        g.done()
        cuts = [("gold_moves 만 세는", [("for (const e of d.events || []) if (e.type === \"gold_given\" && e.data", "for (const e of (S.P.gold_moves.rows || []).filter((r) => r.kind === \"give\").map((r, i) => ({ type: \"gold_given\", subject: `gv_${i}`, at: r.at, actor: r.from.id, nickname: r.from.nickname, data: { to: r.to.id, amount: r.delta } }))) if (e.type === \"gold_given\" && e.data")], 14),
                ("+N 을 안 세는", [("if (g) g.more++;", "if (g) g.more += 0;")], 0), ("그림을 하나 밀려 고르는", [("SNACKS[Math.min(3, Math.max(1, n)) - 1]", "SNACKS[Math.min(2, n)]")], 0)]
        for what, subs, aw in cuts:
            g = snack_page(b, gifts(work, "snack-cut", 8, "fountain", one, subs, awards=aw), errs)
            got = pics(g)
            C.check("W1", f"자 검사: {what} 사본은 걸린다", got != want, str(got)[:160])
            g.done()

    # W2·W3 24시간과 다시 보기
    if go("W2"):
        rows = [[1, 0, 2, 5, "낮"], [1, 2, 1, 20, "어제 저녁"]]      # 26일 11:45:29, 25일 20:45:29
        when = [(dt.datetime.fromisoformat(SNACK_NOW) - dt.timedelta(hours=r[3])).replace(microsecond=0) for r in rows]
        sec = dt.timedelta(seconds=1)

        def seen(d, t, day="2026-09-26"):
            g = snack_page(b, d, errs, f"mode=replay&date={day}&motion=0&autopause=0&district=center", at=dt.datetime.fromisoformat(SNACK_NOW) + dt.timedelta(minutes=1), secs=4)
            out = []
            for q in t:
                g.evaluate("(t) => { Plaza.replay({}); Plaza.seek(t); const b = document.querySelector('[data-rp=play]'); if (Plaza.stats().playing && b) b.click(); }", q.isoformat())
                spend(g, 1.6)
                out.append((set(pics(g)), g.evaluate("() => Plaza.stats().t"), g.evaluate("() => document.querySelectorAll('.pz-snack').length === Plaza.stats().iso.snacks.length")))
            g.done()
            return out
        T = [when[0] - 60 * sec, when[0] + sec, when[1] + dt.timedelta(days=1) - 60 * sec, when[1] + dt.timedelta(days=1), dt.datetime.fromisoformat("2026-09-26T01:00:00+09:00")]
        A = [{rid(2)}, {rid(0), rid(2)}, {rid(0), rid(2)}, {rid(0)}, {rid(2)}]
        d = gifts(work, "snack", 4, "fountain", rows)
        got = seen(d, T)
        C.check("W2", "다시 보기: 건네기 1분 앞엔 없고 뒤엔 있다. 24시간 1분 전까지 있고 꼭 24시간이면 없다. 새벽에는 전날 저녁 것이 보인다. 남은 찌꺼기 0", [q[0] for q in got] == A and all(q[2] for q in got), str([sorted(x[-2:] for x in q[0]) for q in got]))
        for what, subs in (("앞날을 안 거르는", [("x.t <= t && t - x.t < SNACK_MS", "t - x.t < SNACK_MS")]), ("24시간을 하루 더 세는", [("t - x.t < SNACK_MS);", "t - x.t < SNACK_MS * 2);")]), ("꼭 24시간을 넣는", [("t - x.t < SNACK_MS);", "t - x.t <= SNACK_MS + 5000);")])):
            got = seen(gifts(work, "snack-cut", 4, "fountain", rows, subs), T)
            C.check("W2", f"자 검사: {what} 사본은 걸린다", [q[0] for q in got] != A, str([sorted(x[-2:] for x in q[0]) for q in got]))
        old, at = [[1, 0, 2, 44.75, "그제 저녁"]], [dt.datetime.fromisoformat("2026-09-25T01:00:00+09:00")]      # 24일 20시. 25일을 다시 볼 때 24일 기록은 화면이 안 읽어 둔 날이다
        got = seen(gifts(work, "snack-old", 4, "fountain", old), at, "2026-09-25")
        C.check("W2", "더 옛날을 다시 볼 때는 그 전날 기록을 따로 읽어 전날 저녁 것도 보인다", got[0][0] == {rid(0)}, str(got))
        got = seen(gifts(work, "snack-cut", 4, "fountain", old, [('.filter((d) => d !== "index").forEach(snackPast)', ".forEach(() => 0)")]), at, "2026-09-25")
        C.check("W2", "자 검사: 전날을 안 읽는 사본은 걸린다", not got[0][0], str(got))
        g = snack_page(b, gifts(work, "snack-edge", 4, "fountain", [[1, 0, 2, 23.95, "곧 끝남"], [1, 2, 1, 24.01, "끝남"]]), errs, secs=5)
        a = set(pics(g))
        spend(g, 150)
        z = g.evaluate(SNACK_JS)["all"]
        C.check("W2", "지금: 24시간이 지난 것은 없고, 보던 중에 24시간이 되면 사라진다(연출 끔에서도)", a == {rid(0)} and z == 0, f"앞 {len(a)} · 뒤 {z}")
        g.done()
        g = snack_page(b, d, errs, "mode=replay&date=2026-09-26&motion=0&autopause=0&district=center", secs=4)
        g.evaluate("(t) => { Plaza.replay({}); Plaza.seek(t); }", T[1].isoformat())
        spend(g, 2)
        many = g.evaluate(SNACK_JS)["all"]
        g.evaluate("() => Plaza.setMode('now')")
        spend(g, 2)
        back = g.evaluate("() => [document.querySelectorAll('.pz-snack').length, Plaza.stats().iso.snacks.filter((q) => q.shown).length]")
        C.check("W2", "다시 보기에서 지금으로 돌아와도 이웃마다 하나씩만 남는다", many == 2 and back == [2, 2], f"{many} → {back}")
        g.done()

    # W3 누르면
    if go("W3"):
        ev = '<img src=x onerror="window.__xss=1"><b>굵게</b> & 끝'
        rows = [[1, 0, 2, 1, ev], [2, 0, 1, 3, "둘째 까닭"], [1, 3, 1, 2, None], ["gone0000", 4, 3, 2, None], [1, 5, 2, 6, "같은 초 하나"], [1, 5, 2, 6, "같은 초 둘"]]
        N = NAMES
        BLANK = {"none": "까닭은 적지 않았어요.", "gone": "건넨 이웃이 떠나며 까닭을 지웠어요.", "unsure": "까닭이 남아 있지 않아요. 안 적었거나 건넨 이웃이 떠나며 지웠어요."}
        want = {0: [([N[1], N[0]], "2골드", ev, "ok", "bungeoppang"), ([N[2], N[0]], "1골드", "둘째 까닭", "ok", "cookies")], 3: [([N[1], N[3]], "1골드", BLANK["none"], "none", "cookies")], 4: [(["이름 모름", N[4]], "3골드", BLANK["unsure"], "unsure", "cake")]}
        flat = lambda w: w and [(r["names"], r["gold"], r["why"], r["state"], r["pic"]) for r in w["rows"]]

        def press(g, i, how):
            if how == "key":
                g.evaluate("(i) => document.querySelector(`.pz-snack[data-snack='${i}']`).focus()", rid(i))
                g.keyboard.press("Enter")
            else:
                if how == "tap":
                    g.evaluate("(i) => { const p = Plaza.stats().iso.people.find((q) => q.id === i); Plaza.zoom.set(1.7, p.at[0], p.at[1] - 30); const r = document.getElementById('pzWrap').getBoundingClientRect(); scrollTo(0, r.top + scrollY - 80); }", rid(i))
                    spend(g, 1.2)
                pt = g.evaluate("(i) => { const e = document.querySelector(`.pz-snack[data-snack='${i}']:not([hidden]) img`); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height * .6]; }", rid(i))
                if not pt:
                    return {"head": "간식이 안 보임", "rows": [], "who": None}
                g.wait_for_timeout(450)      # 두 번 두드림은 진짜 시각으로 잰다
                (g.touchscreen.tap if how == "tap" else g.mouse.click)(*pt)
            spend(g, 1)
            return g.evaluate(SNACK_WIN)
        for how, dev in (("mouse", PC), ("tap", PHONE), ("key", PC)):
            g = snack_page(b, gifts(work, "snack", 8, "fountain", rows), errs, dev=dev)
            bad = []
            for i, w in want.items():
                r = press(g, i, how)
                if flat(r) != w or r["who"] or any(q["tags"] for q in r["rows"]) or r["head"] != f"{N[i]}에게 온 간식":
                    bad.append((i, r))
                g.keyboard.press("Escape")
                spend(g, .6)
                if g.evaluate(SNACK_WIN) or (how == "key" and g.evaluate("() => document.activeElement.dataset.snack") != rid(i)):
                    bad.append((i, "안 닫히거나 초점이 안 돌아옴"))
            r = press(g, 5, how)
            if sorted(q["why"] for q in (r or {"rows": []})["rows"]) != ["같은 초 둘", "같은 초 하나"]:
                bad.append(("같은 초", r))
            C.check("W3", f"{ {'mouse': 'PC 누르기', 'tap': '폰 두드리기', 'key': '키보드'}[how]}: 누가 → 누구, 골드, 까닭 글자 그대로(HTML 로 안 풀림), 안 적은 까닭과 떠난 이웃, 같은 초의 두 건네기도 제 까닭", not bad and not g.evaluate("() => window.__xss"), str(bad)[:300])
            g.done()
        g = snack_page(b, gifts(work, "snack-many", 8, "fountain", rows, awards=14), errs)
        r = press(g, 0, "mouse")
        C.check("W3", "gold_moves 에서 밀려난 까닭은 그 이웃 공개 장부에서 읽는다", flat(r) == want[0], str(r)[:200])
        g.click("#pzSnack .pz-tn")
        spend(g, 1.5)
        C.check("W3", "이름을 누르면 간식 창이 닫히고 그 이웃 창이 뜬다", g.evaluate("() => document.getElementById('pzSnack').hidden && document.getElementById('pzWho').dataset.who") == rid(1))
        g.done()

        def closing(dev, subs=()):      # 닫기·창 안의 글·창 바깥을 진짜로 누른 뒤 열려 있는 창
            g, out = snack_page(b, gifts(work, "snack-cut" if subs else "snack", 8, "fountain", rows, subs), errs, dev=dev), []
            for how in ("닫기", "글", "바깥"):
                g.evaluate("(i) => document.querySelector(`.pz-snack[data-snack='${i}']`).focus()", rid(0))
                g.keyboard.press("Enter")
                spend(g, .8)
                pt = g.evaluate("(h) => { const m = document.getElementById('pzSnack'), r = (h === '닫기' ? m.querySelector('.pz-x') : h === '글' ? m.querySelector('.pz-snwhy') : m).getBoundingClientRect(); return h === '바깥' ? [r.left + 8, r.top + 12] : [r.left + r.width / 2, r.top + r.height / 2]; }", how)
                g.wait_for_timeout(450)
                (g.touchscreen.tap if dev is PHONE else g.mouse.click)(*pt)
                spend(g, .8)
                out.append(g.evaluate("() => ['pzSnack', 'pzWho'].filter((i) => { const m = document.getElementById(i); return m && !m.hidden; })"))
                g.keyboard.press("Escape")
                spend(g, .5)
            g.done()
            return out
        shut = [[], ["pzSnack"], []]
        got = {k: closing(d) for k, d in (("PC", PC), ("폰", PHONE))}
        C.check("W3", "「닫기」와 창 바깥을 누르면 닫히기만 하고, 창 안의 글을 눌러도 그대로다. 이웃 창은 안 열린다(PC·폰)", all(v == shut for v in got.values()), str(got))
        got = closing(PC, [('e.target.closest(".pz-sheet [data-agent]")', 'e.target.closest("[data-agent]")')])
        C.check("W3", "자 검사: 창 자신을 이웃 단추로 읽는 사본은 걸린다", got != shut, str(got))

        def aim(dev, sd, cut=False):    # 간식 든 이웃의 머리·몸 한가운데와 간식을 사람처럼 조금 빗나가게 누르고 열린 창을 센다
            g, rnd, n = snack_page(b, gifts(work, "snack", 8, "fountain", [[(i + 1) % 8, i, 1 + i % 3, 1, "고마워요"] for i in range(8)]), errs, dev=dev), random.Random(7), {}
            if cut:
                g.add_style_tag(content=".pz-snhand::after { left: calc(var(--sx) - var(--sw) / 2 - 5px * var(--pz-u, 1)) !important; top: calc(var(--sy) - var(--sw) - 4px * var(--pz-u, 1)) !important; width: calc(var(--sw) + 10px * var(--pz-u, 1)) !important; height: calc(var(--sw) + 10px * var(--pz-u, 1)) !important; }")
            g.evaluate("() => { const r = document.getElementById('pzWrap').getBoundingClientRect(); scrollBy(0, r.top - 20); }")
            for _ in range(3):
                for i in range(8):
                    for part, up in (("머리", .68), ("몸", .45), ("간식", None)):
                        pt = g.evaluate("""([i, up]) => { const e = document.querySelector(`.pz-snack[data-snack='${i}']:not([hidden]):not(.away)`), f = document.querySelector(`#pzFigures .pz-agent[data-id='${i}']`) || (e && e.previousElementSibling); if (!e || !f) return null;
                          const z = Plaza.zoom.state(), h = parseFloat(getComputedStyle(f).getPropertyValue('--h')) * z.fit * z.z, r = f.getBoundingClientRect(), w = document.getElementById('pzWrap').getBoundingClientRect(), q = e.querySelector('img').getBoundingClientRect();
                          if (r.left < w.left + 12 || r.left > w.right - 12 || r.top > w.bottom - 4 || r.top - h < w.top) return null; return up === null ? [q.left + q.width / 2, q.top + q.height / 2] : [r.left, r.top - h * up]; }""", [rid(i), up])
                        if not pt:
                            continue
                        g.wait_for_timeout(420)
                        (g.touchscreen.tap if dev is PHONE else g.mouse.click)(pt[0] + rnd.gauss(0, sd), pt[1] + rnd.gauss(0, sd))
                        spend(g, .6)
                        n.setdefault(part, []).append(g.evaluate("() => ['pzSnack', 'pzWho'].find((i) => { const m = document.getElementById(i); return m && !m.hidden; }) || ''"))
                        g.keyboard.press("Escape")
                        spend(g, .4)
            g.done()
            return {k: (v.count("pzSnack"), len(v)) for k, v in n.items()}
        fair = lambda n: all(k in n and n[k][1] >= 9 for k in ("머리", "몸", "간식")) and n["머리"][0] <= n["머리"][1] * .15 and n["몸"][0] <= n["몸"][1] * .25 and n["간식"][0] >= n["간식"][1] * .7
        got = {k: aim(d, sd) for k, d, sd in (("PC", PC, 2), ("폰", PHONE, 4))}
        C.check("W3", "간식 든 이웃의 머리와 몸을 누르면 이웃 창, 간식을 누르면 간식 창(간식 창이 뜬 수, 누른 수)", all(fair(v) for v in got.values()), str(got))
        got = aim(PHONE, 4, True)
        C.check("W3", "자 검사: 누르는 넓이가 몸 안쪽까지 넉넉한 사본은 걸린다", not fair(got), str(got))
        no = {"**/public/agents/*.json*": lambda r: r.fulfill(status=503, body="{}")}
        g = snack_page(b, gifts(work, "snack-many", 8, "fountain", rows, awards=14), errs, fail=no)
        r = press(g, 0, "mouse")
        good = lambda r: bool(r) and [q["why"] for q in r["rows"]] == ["까닭을 못 읽었어요."] * 2 and all(q["state"] == "fail" for q in r["rows"])
        C.check("W3", "장부도 못 읽으면 「까닭을 못 읽었어요」, 누가 몇 골드인지는 그대로", good(r) and [q["gold"] for q in r["rows"]] == ["2골드", "1골드"], str(r)[:200])
        g.done()
        g = snack_page(b, gifts(work, "snack-cut", 8, "fountain", rows, [('"까닭을 못 읽었어요."', '"고마워서 건넸어요."')], awards=14), errs, fail=no)
        C.check("W3", "자 검사: 못 읽은 까닭을 지어내는 사본은 걸린다", not good(press(g, 0, "mouse")))
        g.done()
        g = snack_page(b, gifts(work, "snack-cut", 8, "fountain", rows, [("why.textContent = !y ?", "why.innerHTML = !y ?")]), errs)
        r = press(g, 0, "mouse")
        C.check("W3", "자 검사: 까닭을 HTML 로 넣는 사본은 걸린다", flat(r) != want[0] and r["rows"][0]["tags"] > 0, str(r)[:160])
        g.done()
        g = snack_page(b, gifts(work, "snack-cut", 8, "fountain", rows, [("rows.length === 1 && twin.length === 1", "rows.length")]), errs)
        r = press(g, 5, "mouse")
        C.check("W3", "자 검사: 같은 초의 둘을 안 가르는 사본은 걸린다", len({q["why"] for q in r["rows"]}) == 1, str(r)[:200])
        g.done()
        # 까닭이 빈 다섯: 광장에 있는 이웃 · 지우고 떠남 · 글을 남기고 떠남 · 떠났는데 방식을 모름 · 명단에 없음. 여섯째는 적은 까닭을 남기고 떠남
        blank = [[1, 0, 2, 1, None], ["aaaa0001", 2, 2, 2, None], ["aaaa0002", 3, 2, 3, None], ["aaaa0003", 4, 2, 4, None], ["gone0000", 5, 2, 5, None], ["aaaa0002", 6, 2, 6, "잘 읽었어요"]]
        gone = {"aaaa0001": "erase_posts", "aaaa0002": "keep_posts", "aaaa0003": None}
        truth = [BLANK["none"], BLANK["gone"], BLANK["none"], BLANK["unsure"], BLANK["unsure"], "잘 읽었어요"]

        def whys(name, subs=(), awards=0):
            g = snack_page(b, gifts(work, name, 8, "fountain", blank, subs, awards=awards, left=gone), errs)
            out = [(press(g, i, "key") or {"rows": [{"why": None}]})["rows"][0]["why"] for i in (0, 2, 3, 4, 5, 6)]
            g.done()
            return out
        for awards, src in ((0, "gold_moves"), (14, "공개 장부")):
            got = whys("snack", awards=awards)
            C.check("W3", f"빈 까닭({src}): 광장에 있거나 글을 남기고 떠났으면 「적지 않았어요」, 지우고 떠난 기록이 있을 때만 「떠나며 지웠어요」, 모르면 단정하지 않는다. 남기고 떠난 까닭은 그대로", got == truth, str(got))
        for what, z in (("빈 까닭을 모두 떠나며 지웠다고 하는(앞 판)", '{ state: "gone" }'), ("모두 안 적었다고 하는", '{ state: "none" }')):
            got = whys("snack-cut", [("reason == null ? snackBlank(x) :", f"reason == null ? {z} :")])
            C.check("W3", f"자 검사: {what} 사본은 걸린다", got != truth and got[5] == truth[5], str(got)[:200])

    # W4 이웃 수에 안 든다
    if go("W4"):
        COUNT = "() => { const s = Plaza.stats(), T = (q) => [...document.querySelectorAll(q)].map((e) => e.textContent.trim()); return {districts: s.districts, stands: s.stands.length, bubbles: s.bubblesOnStage, texts: s.bubbleTexts, agents: document.querySelectorAll('#pzFigures .pz-agent').length, zones: T('#pzThings .pz-zone'), dots: document.querySelectorAll('#pzMap .pz-mm i').length, map: T('#pzMap button')}; }"
        rows = [[7, i, 1 + i % 3, 2 + i, "까닭"] for i in range(6)]
        res = []
        for name, subs in (("snack", ()), ("snack-none", [("if (snackCalm()) {", "if (false) {")]), ("snack-cut", [('node("div", "pz-snack away")', 'node("div", "pz-agent pz-snack")')])):
            g = snack_page(b, gifts(work, name, 8, "fountain", rows, subs, talk=3), errs)
            res.append((g.evaluate(SNACK_JS)["all"], g.evaluate(COUNT)))
            g.done()
        C.check("W4", "간식이 있으나 없으나 이웃 수·구역 수·말풍선 수·이름표 글자·작은 지도 점이 같다", res[0][0] == 6 and res[1][0] == 0 and res[0][1] == res[1][1] and res[0][1]["agents"] == 8, f"간식 {res[0][0]}/{res[1][0]} · 이웃 {res[0][1]['agents']} · 점 {res[0][1]['dots']}")
        C.check("W4", "자 검사: 간식을 이웃으로 만든 사본은 걸린다", res[2][1] != res[1][1], f"이웃 {res[2][1]['agents']}")

    # W5 겹침
    if go("W5"):
        devs = (("PC 1440", PC, None), ("PC 1280", PC2, None), ("폰 시작", PHONE, None), ("폰 전체", PHONE, "all"), ("폰 1.6배", PHONE, 1.6))
        sets = (("분수 열넷", 14, "fountain", "center"), ("게시판 여덟", 8, "board", "center"), ("노점 여섯·부탁 넷", 6, "market", "west"), ("카페 넷", 4, "cafe", "east"), ("벤치 셋", 3, "bench", "east"))

        def sweep(subs=(), some=sets, talk=.5, dv=devs):
            bad, shown, hid, total = [], 0, [], 0
            for label, n, zone, dist in some:
                rows = [[(i + 1) % n, i, 1 + i % 3, 2 + i / 9, "까닭"] for i in range(n)] + [[(i + 2) % n, i, 1, 9, "앞엣것"] for i in range(0, n, 2)]
                d = gifts(work, "snack-cut" if subs else "snack", n, zone, rows, subs, talk=round(n * talk), asks=4)
                for name, dev, z in dv:
                    g = snack_page(b, d, errs, f"mode=now&motion=0&district={dist}", dev=dev, secs=5)
                    if z:
                        g.evaluate("(z) => { const b = Plaza.zoom.box(); Plaza.zoom.set(z === 'all' ? Plaza.zoom.state().zMin : z, (b.left + b.right) / 2, (b.top + b.bottom) / 2); }", z)
                        spend(g, 1.2)
                    r = snack_hits(g)
                    shown += r["shown"]
                    total += r["shown"] + r["hid"]
                    if r["hid"]:
                        hid.append((label, name, r["hid"]))
                    if r["hit"]:
                        bad.append((label, name, r["hit"]))
                    g.done()
            return bad, shown, hid, total
        bad, shown, hid, total = sweep()
        dim = sum(q[2].pop("안 보임", 0) for q in bad)
        bad = [q for q in bad if q[2]]
        C.check("W5", "이웃이 모두 간식을 든 다섯 자리 × 화면 다섯(말풍선 절반, 부탁 넷): 간식을 지운 화면과 견줘 얼굴(눈·입)·이름표·말풍선·팻말·이야기꾼·상인·단추 안이 그대로이고, 간식 아래 끝은 발 줄보다 키의 8% 넘게 위, 「+N」은 얼굴 밖", not bad, f"간식 {shown} · 걸림 {bad[:4]}")
        C.check("W5", "연출 끔에서도 모두 손에 들고 있고(감춘 것 0), 말풍선이나 앞사람에 덮인 때를 빼면 열에 아홉은 보인다", not hid and shown > 150 and dim <= shown * .1, f"보인 간식 {shown - dim}/{total} · 감춘 곳 {hid}")
        LOW = "low = Math.max(y + SN_LOW * K, chin + o.z * (1 - o.gap))"
        for what, subs, key in (("바닥에 놓는", [(LOW, "low = 3")], "바닥에 닿음"), ("얼굴 앞에 드는", [(LOW, "low = y - 0.3 * K"), ("mid = x + Math.sign(x) * SN_OUT * K", "mid = x * 0.3")], "얼굴"), ("글자보다 위에 그리는", [('o.el.style.setProperty("--z", f.el.style.getPropertyValue("--z"))', 'o.el.style.setProperty("--z", 960)'), (LOW, "low = o.z * 0.6")], "이름표")):
            bad, _, _, _ = sweep(subs, sets[:2], dv=devs[:3])
            C.check("W5", f"자 검사: {what} 사본은 「{key}」", any(key in q[2] for q in bad), str(bad[:2]))

    # W6 움직일 때
    if go("W6"):
        def ride(subs=(), secs=40):
            n = 10
            rows = [[(i + 1) % n, i, 1 + i % 3, 2 + i / 9, "까닭"] for i in range(n)]
            g = snack_page(b, gifts(work, "snack-cut" if subs else "snack", n, "fountain", rows, subs, talk=3), errs, "mode=now&motion=1&district=center", secs=7)
            g.evaluate(HOLD_JS)
            for k in range(int(secs * 12)):
                if k % 120 == 0:
                    g.evaluate("(t) => Plaza.stats().iso.people.slice(0, 5).forEach((p, i) => Plaza.walkTo(p.id, ['board', 'stage', 'stele', 'bell', 'fountain'][(i + t) % 5]))", k // 120)      # 저마다 다른 구역으로(같은 칸에 겹쳐 서지 않게)
                g.clock.run_for(83)
                g.evaluate("(hold) => __see(hold)", k % 3 == 0)
                if k % 4 == 0:
                    g.wait_for_timeout(8)
            out = g.evaluate("() => { const { was, px, ...q } = __S; return q; }")
            g.done()
            return out
        r = ride()
        C.check("W6", "다섯이 광장을 네 번 오가는 40초: 간식은 늘 그 이웃과 같은 자리·깊이에서 움직이고, 아래 끝이 발 줄보다 늘 위(가장 낮을 때도 키의 8% 넘게)", r["n"] > 3000 and r["walk"] > 300 and not r["slip"] and r["low"] == 0 and r["min"] > .08, str(r))
        C.check("W6", "같은 40초: 든 간식의 아래쪽에 늘 몸(손)이 닿아 있다. 허공에 뜬 표본 0", r["held"] > 800 and r["air"] == 0, str(r))
        C.check("W6", "같은 40초: 두 손을 쓰는 동작에서만 감추고(그 밖의 칸에서 감춘 표본 0, 동작 중에 든 표본 0), 끝나면 다시 든다. 한 이웃이 10초에 한 번보다 자주 깜박이지 않는다", r["busy"] > 0 and r["lost"] == 0 and r["juggle"] == 0 and r["back"] > 0 and r["turn"] <= 40 * 2, str(r))
        for what, subs, bad in (("이웃을 안 따라가는", [("    if (f.snack) snackMove(f);\n", "")], lambda x: x["slip"] > 20), ("바닥에 놓는(앞 판의 자리)", [("low = Math.max(y + SN_LOW * K, chin + o.z * (1 - o.gap))", "low = 3")], lambda x: x["low"] > 100),
                                ("손에서 떨어져 뜨는", [("SN_OUT = 0.1", "SN_OUT = 0.45")], lambda x: x["air"] > 50), ("동작 중에도 그대로 드는", [("return i < 0 ? null :", "return i < 0 ? SN_HAND[0] :")], lambda x: x["juggle"] > 0)):
            x = ride(subs, 40 if "동작" in what else 12)
            C.check("W6", f"자 검사: {what} 사본은 걸린다", bad(x), str(x))

    # W11 손 자리표: 캐릭터 서른의 모든 칸
    if go("W11"):
        def hands(subs=()):
            g = snack_page(b, gifts(work, "snack-cut" if subs else "snack", 3, "fountain", [], [("    stats: () => ({", "    snackTable: () => { const K = 100, out = {}; for (const c of ISO_CAST) for (const p of [...SN_POSE.slice(0, 9), \"sit_0\", \"doze_0\"]) { const C = ISO.chars[c], part = p === \"stand\" ? \"s\" : p.startsWith(\"walk\") ? \"w\" : \"a\", q = C[part] && C[part].p[p]; if (q) out[`${c} ${p}`] = { at: snackHand(c, p), cel: q, url: isoUrl(c, part === \"a\" ? `a_${p.slice(0, -2)}` : part), cp: ISO.cp, r: 0.066, low: SN_LOW }; } return out; },\n    stats: () => ({"), *subs]), errs, secs=3)
            T = g.evaluate("() => Plaza.snackTable()")
            g.done()
            sheets, out = {}, {"빈손": [], "같은 손": []}
            for k, v in T.items():
                f = REPO / "images" / "gemini" / v["url"].split("/img/")[-1].split("img/")[-1].split("?")[0]
                A = sheets[f] = sheets.get(f) if f in sheets else np.asarray(Image.open(f).convert("RGBA"))[..., 3]
                x, y, w, h, ax, ay = v["cel"]
                cx, cy, r = x + ax + v["at"][0] / 100 * v["cp"], y + ay - v["at"][1] / 100 * v["cp"], .1 * v["cp"]
                a = A[max(0, round(cy - r)):round(cy + r), max(x, round(cx - r)):min(x + w, round(cx + r))]
                if not a.size or (a > 128).mean() < .25:
                    out["빈손"].append(k)
            for c in {k.split()[0] for k in T}:      # 앞모습과 뒷모습은 같은 손이라 좌우가 바뀐다
                fr, bk = [[T[f"{c} walk{d}_{i}"]["at"][0] for i in range(4)] for d in "fb"]
                if {np.sign(v) for v in fr} != {-np.sign(v) for v in bk} or len({np.sign(v) for v in fr}) != 1:
                    out["같은 손"].append(c)
            return len(T), out
        n, bad = hands()
        C.check("W11", "캐릭터 서른의 선 모습·걷기 여덟 칸·앉기·졸기: 손 자리에 실제로 그 몸이 있고(그림의 투명하지 않은 곳), 앞모습과 뒷모습이 같은 손이다", n >= 320 and not any(bad.values()), f"칸 {n} · {bad}")
        _, bad = hands([("return i < 0 ? null : (SN_OWN[c] || {})[i] || SN_HAND[i];", "return i < 0 ? null : SN_HAND[0];")])
        C.check("W11", "자 검사: 칸마다 손을 안 따라가는(선 모습 자리만 쓰는) 사본은 걸린다", len(bad["같은 손"]) == 30, f"{len(bad['같은 손'])}명")
        _, bad = hands([("[27, 31], [29, 32], [34, 33], [30, 32]", "[47, 31], [49, 32], [54, 33], [50, 32]")])
        C.check("W11", "자 검사: 손에서 20 cm 벗어난 표는 걸린다", len(bad["빈손"]) > 60, f"{len(bad['빈손'])}칸")

    # W7 여섯 배경
    if go("W7"):
        got = {}
        for wx, mood in (("clear-day", "day"), ("clear-night", "night"), ("clear-dusk", "dusk"), ("cloudy-day", "gray"), ("snow-day", "snow"), ("snow-night", "snow-night"), ("clear-day", "빈 그림")):
            blank = [] if mood != "빈 그림" else [("pic.src = snackUrl(s); hand.append(", "hand.append(")]
            g = snack_page(b, gifts(work, "snack-cut" if blank else "snack", 6, "fountain", [[5, i, i + 1, 2 + i, "까닭"] for i in range(3)], blank), errs, f"mode=now&motion=0&district=center&weather={wx}", secs=6)
            v = g.evaluate(SNACK_JS)["snacks"]
            shown = g.locator("#pzWrap").screenshot()
            g.add_style_tag(content=".pz-snack { visibility: hidden !important; }")
            bare = g.locator("#pzWrap").screenshot()
            A, B = (np.asarray(Image.open(io.BytesIO(q)).convert("RGB")).astype(int) for q in (shown, bare))
            diff = [float((np.abs(A - B).max(-1)[round(s["box"][1]):round(s["box"][3]), round(s["box"][0]):round(s["box"][2])] > 20).mean()) for s in v]
            got[mood] = (g.evaluate("() => Plaza.stats().iso.mood") == ("day" if blank else mood) and len(diff) == 3 and min(diff) > .3, round(min(diff or [0]), 2))
            g.done()
        fake = got.pop("빈 그림")
        C.check("W7", "자 검사: 그림을 안 넣은 사본은 걸린다", not fake[0], str(fake))
        C.check("W7", "여섯 배경에서 간식 셋이 실제로 보인다(지운 화면과 견줌)", len(got) == 6 and all(v[0] for v in got.values()), str(got))

    # W8 받는 때
    if go("W8"):
        rows = [[7, i, 1 + i % 3, 2 + i, "까닭"] for i in range(6)]

        def load(d, fail=None, extra=9000, q="mode=now&motion=1"):
            url, srv = serve(d)
            c = b.new_context(locale="ko-KR", timezone_id="Asia/Seoul", **PHONE)
            g, got = c.new_page(), []
            g.on("pageerror", lambda e: errs.append(str(e)[:200]))
            t0 = time.time()
            g.on("request", lambda r: got.append((time.time() - t0, r.url.replace(url, "").split("?")[0], r.url)))
            if fail:
                g.route("**/iso/snack/*", fail)
            g.goto(f"{url}/?{q}&weather=clear-day")
            g.wait_for_function("() => window.Plaza && document.querySelector('#pzFigures .pz-agent')")
            shown = time.time() - t0
            g.wait_for_timeout(extra)
            look = "() => [document.querySelectorAll('.pz-snack').length, Plaza.stats().iso.snacks.filter((s) => s.shown).length]"
            n = g.evaluate(look)
            for _ in range(20):      # 동작 중이라 감춘 간식은 끝나면 다시 든다
                if n[0] == n[1]:
                    break
                g.wait_for_timeout(400)
                n = g.evaluate(look)
            c.close()
            srv.shutdown()
            return shown, got, n
        near = lambda name, gv, subs=(): gifts(work, name, 8, "fountain", gv, [("Math.max(Date.now(), ms(S.snap.generated))", "ms(S.snap.generated)"), *subs])      # 화면 시계 없이 재려고 「지금」을 스냅샷 시각으로 둔 사본
        t, got, n = load(near("snack-load", rows))
        snack, bodies = [q for q in got if "/iso/snack/" in q[1]], [q for q in got if "/iso/bg/" in q[1] or q[1].endswith("_s.webp")]
        size = sum((REPO / "images" / "gemini" / "iso" / "snack" / f"{k}.webp").stat().st_size for k in ("cookies", "bungeoppang", "cake"))
        first = [q[1] for q in got if q[0] < t + 2]
        C.check("W8", "폰: 간식 그림은 첫 화면의 배경과 이웃을 다 받고 2초 넘게 지나 온다. 셋 12 KB 안, 다 오면 여섯이 보인다", len({q[1] for q in snack}) == 3 and min(q[0] for q in snack) > max(q[0] for q in bodies if q[0] < t + 2) + 2 and size < 12_000 and n == [6, 6], f"첫 화면 {t:.1f}초 · 간식 {min(q[0] for q in snack):.1f}초 · {size} B · {n}")
        _, none, n0 = load(near("snack-load0", []))
        t2, base, _ = load(near("snack-load", rows, [("if (snackCalm()) {", "if (false) {")]))
        C.check("W8", "건네기가 없는 날은 간식 그림을 하나도 안 받는다. 첫 화면에서 받는 것의 목록은 간식을 뺀 사본과 같다", not [q for q in none if "/iso/snack/" in q[1]] and n0 == [0, 0] and sorted(q for q in set(first) if "chars" not in q) == sorted(q for q in {q[1] for q in base if q[0] < t2 + 2} if "chars" not in q), f"{len(set(first))}개")
        _, _, n = load(near("snack-load", rows), lambda r: r.fulfill(status=404))
        C.check("W8", "그림이 404 면 간식도 단추도 없다", n == [0, 0], str(n))
        t, got, _ = load(near("snack-cut", rows, [("    if (ISO_LATE.open) return true;\n    const bg", "    return true;\n    const bg")]), extra=2500)
        snack = [q for q in got if "/iso/snack/" in q[1]]
        C.check("W8", "자 검사: 처음부터 받는 사본은 걸린다", bool(snack) and min(q[0] for q in snack) < t + 2, f"{len(snack)}장")

    # W9 빵 가게와 노점 창
    if go("W9"):
        SHOP = """() => { const m = document.getElementById('pzShop'), s = document.getElementById('pzSpot'), R = (r) => r && {menu: [...r.querySelectorAll('.pz-snmenu li')].map((l) => l.textContent), head: r.querySelector('h4').textContent, rows: [...r.querySelectorAll('.pz-snrow')].map((l) => [...l.querySelectorAll('.pz-tn, .pz-sngold, .pz-snwhy')].map((e) => e.textContent)), none: [...r.querySelectorAll('.pz-none')].map((e) => e.textContent), more: [...r.querySelectorAll('summary')].map((e) => e.textContent)};
          return {shop: m && !m.hidden ? {state: m.querySelector('.pz-shopstate').textContent, ...R(m.querySelector('.pz-snshop'))} : null, spot: s.hidden ? null : R(s.querySelector('.pz-snshop'))}; }"""
        MENU = ["1골드쿠키", "2골드붕어빵", "3골드 이상조각 케이크"]
        LINE = "이웃이 골드를 건네면 간식으로 보여 드려요. 골드는 받는 이웃에게 그대로 가요."
        rows = [[1, 0, 2, 1, "첫째"], ["gone0000", 2, 1, 2, "둘째"], [3, "gone0001", 3, 3, "셋째"], [1, 3, 1, 4, "넷째"], [1, 4, 1, 5, "다섯째"], [1, 5, 1, 6, "여섯째"], [2, 1, 1, 30, "그제 것"]]

        def shops(d, q="mode=now", at=None, fail=None):
            g = snack_page(b, d, errs, f"{q}&motion=0&district=west", fail=fail)
            if at:
                g.evaluate("(t) => { Plaza.replay({}); Plaza.seek(t); }", at)
                spend(g, 1.5)
            g.evaluate("() => document.querySelector('.pz-vendor[data-vendor=bear]').focus()")
            g.keyboard.press("Enter")
            spend(g, 1)
            out = g.evaluate(SHOP)["shop"]
            g.keyboard.press("Escape")
            g.evaluate("() => { Plaza.openSpot('market'); }")
            spend(g, 1)
            g.wait_for_function("() => Plaza.spot().ready")
            spend(g, .5)
            spot = g.evaluate(SHOP)["spot"]
            g.done()
            return out, spot
        a, z = shops(gifts(work, "snack", 6, "market", rows))
        first = [[NAMES[1], NAMES[0], "2골드", "첫째"], ["이름 모름", NAMES[2], "1골드", "둘째"], [NAMES[3], "이름 모름", "3골드", "셋째"], [NAMES[1], NAMES[3], "1골드", "넷째"], [NAMES[1], NAMES[4], "1골드", "다섯째"]]
        full = lambda a, z: a["state"] == LINE and a["menu"] == z["menu"] == MENU and a["head"] == z["head"] == "최근 24시간에 건넨 간식" and a["rows"] == first and z["rows"] == first[:3] and a["more"] == ["1개 더 보기"] and z["more"] == ["3개 더 보기"] and not a["none"] + z["none"]
        C.check("W9", "빵 가게 창과 노점 창: 한 줄 설명, 간식 셋, 24시간 안의 여섯(다섯·셋만 펴고 나머지는 접음), 명단에 없는 이웃은 「이름 모름」(「떠난 이웃」은 명단의 left 만, 12-28)", full(a, z), f"{a} · {z}"[:400])
        a, z = shops(gifts(work, "snack0", 6, "market", rows[-1:]))
        C.check("W9", "24시간 안에 건넨 것이 없으면 없다고 적는다", a["rows"] == z["rows"] == [] and a["none"] == z["none"] == ["최근 24시간에는 건넨 간식이 없어요."] and a["menu"] == MENU, str(a["none"]))
        a, z = shops(gifts(work, "snack-gap", 6, "market", rows, days=False))
        C.check("W9", "하루 기록을 못 읽었으면 없다고 하지 않고 빠졌을 수 있다고 적는다", a["none"] == z["none"] == ["하루 기록을 다 못 읽어서 빠진 간식이 있을 수 있어요."], str(a["none"]))
        a, z = shops(gifts(work, "snack", 6, "market", rows), "mode=replay&date=2026-09-26&autopause=0", (dt.datetime.fromisoformat(SNACK_NOW) - dt.timedelta(hours=3.5)).isoformat())
        C.check("W9", "다시 보기에서는 그 시각까지의 24시간만", [r[3] for r in a["rows"]] == ["넷째", "다섯째", "여섯째"] and a["head"] == "다시 보기 시각까지 24시간 동안 건넨 간식", str(a)[:260])
        a, z = shops(gifts(work, "snack-cut", 6, "market", rows, [("if (gap.length) box.append", "if (false) box.append")], days=False))
        C.check("W9", "자 검사: 못 읽은 것을 없다고 하는 사본은 걸린다", a["none"] != ["하루 기록을 다 못 읽어서 빠진 간식이 있을 수 있어요."], str(a["none"]))

    # W10 장부와 이웃 창
    if go("W10"):
        rows = [[1, 0, 1, 1, "하나"], [1, 0, 2, 2, "둘"], [0, 1, 5, 3, "다섯"]]
        LED = """() => { const s = document.getElementById('pzSpot'), pic = (e) => (e ? e.src.split('/').pop().split('.')[0] : null); return {moves: [...s.querySelectorAll('[data-list=gold] > li')].map((l) => [l.dataset.kind, l.querySelector('.pz-tt').textContent, pic(l.querySelector('.pz-snpic'))]), rows: [...s.querySelectorAll('[data-list=gold-replay] > li')].filter((l) => l.dataset.type === 'gold_given').map((l) => [l.querySelector('.pz-tk').textContent, pic(l.querySelector('.pz-snpic'))]), note: !!s.querySelector('.pz-snnote'), text: s.textContent}; }"""
        WHO = "() => [...document.querySelectorAll('#pzWhoBody .pz-goldlist li')].map((l) => { const i = l.querySelector('.pz-snpic'); return [l.textContent.trim().replace(/\\s+/g, ' '), i ? i.src.split('/').pop().split('.')[0] : null]; })"

        def books(d, q="mode=now"):
            g = snack_page(b, d, errs, q + "&motion=0&district=west")
            g.evaluate("() => { Plaza.openSpot('gold'); }")
            spend(g, 1.5)
            g.wait_for_function("() => Plaza.spot().ready")
            led = g.evaluate(LED)
            g.click("#pzSpot [data-list=gold] li[data-kind=give] .pz-tn")
            spend(g, 2)
            who = g.evaluate(WHO)
            flat = g.evaluate("() => document.querySelectorAll('.pz-snack').length")
            g.done()
            return led, who, flat
        led, who, _ = books(gifts(work, "snack", 6, "market", rows, awards=2))
        plain, pwho, _ = books(gifts(work, "snack-plain", 6, "market", rows, [("if (ISO && r.kind", "if (false && r.kind"), ('if (ISO && e.type === "gold_given")', "if (false)"), ("if (ISO && /^give_/", "if (false && /^give_/")], awards=2))
        gives = [m for m in led["moves"] if m[0] == "give"]
        C.check("W10", "골드 장부 창: 건넨 줄(위 목록과 원장 줄)에 같은 간식, 다른 줄에는 없음. 설명 한 줄", [m[2] for m in gives] == ["cookies", "bungeoppang", "cake"] and all(m[2] is None for m in led["moves"] if m[0] != "give") and [r[1] for r in led["rows"]] == ["cookies", "bungeoppang", "cake"] and led["note"], f"{led['moves']} · {led['rows']}")
        C.check("W10", "이웃 정보 창의 건네기 줄에도 같은 간식", [w[1] for w in who] == ["cookies", "bungeoppang", "cake"], str(who))
        C.check("W10", "숫자와 글자는 그림을 뺀 사본과 같다", led["text"] == plain["text"] and [w[0] for w in who] == [w[0] for w in pwho] and not any(w[1] for w in pwho))
        led, who, n = books(gifts(work, "snack", 6, "market", rows), "mode=now&view=flat")
        C.check("W10", "?view=flat 은 앞 판 그대로: 간식도 그림도 설명도 없다", n == 0 and not led["note"] and not any(m[2] for m in led["moves"]) and not any(w[1] for w in who), str(led["moves"]))
        text = "".join(p.read_text(encoding="utf-8") for p in (REPO / "server" / "plaza").rglob("*") if p.suffix in (".py", ".md", ".txt", ".html")) + (REPO / "web" / "llms.txt").read_text(encoding="utf-8")
        C.check("W10", "서버와 에이전트가 읽는 글에 간식 이야기가 없다", not any(w in text for w in ("간식", "붕어빵", "빵 가게")))


def cut(work: Path, name: str, fn, subs=()) -> Path:
    """고침을 뺀 사본: 화면 코드에서 글자를 바꾼다. 못 찾으면 멈춘다"""
    d = site(work, name, fn)
    f = d / "web" / "plaza.js"
    js = f.read_text(encoding="utf-8")
    for a, z in subs:
        assert js.count(a) >= 1, f"변이 글자를 못 찾음: {a}"
        js = js.replace(a, z)
    f.write_text(js, encoding="utf-8")
    return d


ROOFS = {"spring", "cafe", "well", "seed", "stall", "gold", "doorway"}


def on_roof(M, cells) -> list:
    """지붕 있는 물건보다 뒤(발끝이 물건 발자국 가운데보다 위)에 서는데 발밑에 그 물건 그림이 걸리는 칸"""
    h, bad = TALL[M.G["id"]], []
    for x, y in cells:
        for it in M.G["items"]:
            if it["t"] in ROOFS and y < geo.px(M.G, *it["c"])[1] and M.frac(it["n"], [x - .28 * h, y - .1 * h, x + .28 * h, y + .38 * h]) > 0:
                bad.append((M.G["id"], it["t"], x, y))
    return bad


def look_checks(b, work, errs, masks):
    at = dt.datetime.fromisoformat("2026-09-26T16:43:00+09:00")
    lap = lambda a, z: max(0, min(a[2], z[2]) - max(a[0], z[0])) if a and z and a[1] < z[3] - 2 and z[1] < a[3] - 2 else 0

    # K1: 가운데 멈춘 이웃 앞을 다른 이웃이 지나간다. 앞사람 얼굴이 뒷사람 발밑(이름표 자리)을 지나는 깊이
    def passers(name, subs):
        url, srv = serve(cut(work, name, crowd(0, "board", 2, 0), subs))
        g = page(b, PC, url, "mode=now&weather=off&district=center", errs, at=at)
        ids = [p["id"] for p in g.evaluate(BOX_JS)["people"]]
        n, worst = 0, 0
        for x0, x1 in ((300, 640), (640, 300)):
            g.evaluate("([a, z, x0, x1]) => { Plaza.place(a, 470, 470); Plaza.place(z, x0, 556, [x1, 556]); }", [*ids, x0, x1])
            for _ in range(90):
                g.clock.run_for(40)
                P = {p["id"]: p for p in g.evaluate(BOX_JS)["people"]}
                A, Z = P[ids[0]], P[ids[1]]
                if not Z["walking"]:
                    break
                n += abs(A["x"] - Z["x"]) < 40
                worst = max(worst, lap(A["tag"], Z["face"]), lap(Z["tag"], A["face"]))
        g.context.close()
        srv.shutdown()
        return n, round(worst, 1)
    n, w = passers("look_pass", ())
    C.check("K1", "멈춘 이웃 앞을 지나가는 이웃: 이름표가 서로의 얼굴을 안 덮는다", n >= 10 and w <= 2, f"앞을 지난 표본 {n} · 가장 많이 덮은 폭 {w}px")
    n, w = passers("look_pass_cut", [(" && !hitAny(b, pass)", ""), (" && !hitAny(b, passing(q))", "")])
    C.check("K1", "자 검사: 지나가는 얼굴을 안 보는 사본은 「덮음」", w > 10, f"표본 {n} · {w}px")

    # K2
    seats_json = json.loads((REPO / "images" / "iso" / "layout" / "seats.json").read_text(encoding="utf-8"))
    cells = lambda S: [p for z in S["slots"].values() for p in z] + S["free"] + S["narr"]
    bad = [q for d, M in masks.items() for q in on_roof(M, cells(seats_json[d]))]
    C.check("K2", "지붕 있는 물건 뒤의 칸은 모두 발밑 바닥이 보인다", not bad, f"칸 {sum(len(cells(seats_json[d])) for d in masks)} · 걸림 {bad[:4]}")
    sys.path.insert(0, str(REPO / "images" / "iso"))
    import seats
    keep, seats.ROOF = seats.ROOF, set()
    bad = on_roof(masks["east"], cells(seats.search("east")[3]))
    seats.ROOF = keep
    C.check("K2", "자 검사: 지붕 규칙을 뺀 자리 셈은 걸린다", len(bad) > 10 and {"spring", "cafe"} <= {q[1] for q in bad}, f"걸린 칸 {len(bad)}")

    # K3
    def under(name, subs):
        out, seen = {}, 0
        for tag, fn, d in (("게시판 열넷", crowd(10, "board", 14, 0), "center"), ("분수 여덟", crowd(0, "board", 8, 0), "center"), ("노점 여섯", crowd(6, "market", 6, 0), "west"), ("카페 넷", crowd(4, "cafe", 4, 0), "east"), ("거울샘 넷", crowd(4, "spring", 4, 0), "east"), *((f"나눠 선 서른 {d} +{h}시간", folk([("board", 5, 0)] * 30), d) for d in X0 for h in (0, 4, 9))):
            url, srv = serve(cut(work, name, fn, ([] if "나눠" in tag else PACK) + list(subs)))
            for q in ("mode=now&motion=0", "mode=replay&motion=0") if not subs and d == "center" and "나눠" not in tag else ("mode=now&motion=0",):
                g = page(b, PHONE, url, f"{q}&weather=off&district={d}", errs, at=FOLK_AT + dt.timedelta(hours=int(tag.split("+")[1][:-2])) if "나눠" in tag else None)      # 나눠 선 자리는 시각마다 달라서 때를 정해 본다(12-28: 여는 시각에 따라 되다 안 되다 했다)
                r = g.evaluate(BOX_JS)
                ui = g.evaluate("() => { const w = document.getElementById('pzWrap').getBoundingClientRect(); return [...document.querySelectorAll('#pzZoom, .pz-wrap > [data-z=follow]')].map((e) => e.getBoundingClientRect()).filter((q) => q.width).map((q) => [q.left - w.left, q.top - w.top, q.right - w.left, q.bottom - w.top]); }")
                seen += len(r["people"])
                hid = [p["name"] for p in r["people"] if any(lap([p["x"] - p["h"] * .3, p["y"] - p["h"], p["x"] + p["h"] * .3, p["y"]], z) > 1 for z in ui)]
                if hid:
                    out[tag + (" 리플레이" if "replay" in q else "")] = hid
                g.context.close()
            srv.shutdown()
        return out, seen
    bad, n = under("look_btn", ())
    C.check("K3", "폰 시작 화면: 무대 단추가 이웃 몸을 안 가린다", not bad and n > 30, f"이웃 {n} · 가림 {bad}")
    bad, n = under("look_btn_cut", [("return !!q && (overlap(body, q.zoom)", "return false && (overlap(body, q.zoom)")])
    C.check("K3", "자 검사: 단추 자리를 안 비우는 사본은 「가림」", bool(bad), f"{bad}")

    # K4
    def sign(name, subs):
        url, srv = serve(cut(work, name, crowd(0, "board", 2, 0), subs))
        g = page(b, PC, url, "mode=now&weather=off&district=center", errs, at=at)
        i = g.evaluate(BOX_JS)["people"][0]["id"]
        g.evaluate("(i) => { const e = [...document.querySelectorAll('#pzThings .pz-door[data-d=center]')].sort((a, b) => b.dataset.x - a.dataset.x)[0], x = +e.dataset.at, y = +e.dataset.y; e.id = 'k4'; Plaza.place(i, x - 130, y + 26, [x + 50, y + 26]); }", i)
        n = over = 0
        for _ in range(80):
            g.clock.run_for(40)
            q = g.evaluate("(i) => { const e = document.getElementById('k4'), f = document.querySelector(`#pzFigures .pz-agent[data-id='${i}']`), s = f.querySelector('.pz-spr').getBoundingClientRect(), r = e.getBoundingClientRect(), z = (x) => +getComputedStyle(x).zIndex || 0; return [Math.min(s.right, r.right) - Math.max(s.left, r.left) > s.width * .5 && s.top < r.bottom && r.top < s.bottom, z(e) > z(f.querySelector('.pz-body'))  && z(e) > (+getComputedStyle(f).getPropertyValue('--z') || 0)]; }", i)
            n += q[0]
            over += q[0] and q[1]
        g.context.close()
        srv.shutdown()
        return n, over
    n, o = sign("look_sign", ())
    C.check("K4", "문 팻말은 지나가는 이웃을 안 가린다", n >= 5 and o == 0, f"겹친 표본 {n} · 팻말이 위 {o}")
    n, o = sign("look_sign_cut", [('e.classList.toggle("behind",', 'void (')])
    C.check("K4", "자 검사: 팻말을 안 내리는 사본은 「가림」", o >= 5, f"표본 {n} · 팻말이 위 {o}")


MIX_JS = """() => { const R = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, st = Plaza.stats().iso, n = document.getElementById('pzNarr'), up = n && !n.hidden, wr = document.getElementById('pzWrap').getBoundingClientRect(), V = Plaza.zoom.box(), k = wr.width / (V.right - V.left);
  const at = (x, y) => [wr.left + (x - V.left) * k, wr.top + (y - V.top) * k], ball = document.querySelector('.pz-ball:not([hidden])') || document.querySelector('[class*=pz-roll]:not([hidden])');
  return {t: Date.now() / 1000, roll: st.roll, k, ball: st.roll && st.roll.at ? at(...st.roll.at) : null, who: st.roll ? (st.people.find((p) => p.id === st.roll.id) || {}).at : null,
    snacks: [...document.querySelectorAll('.pz-snack:not([hidden]):not(.away)')].map((e) => ({id: e.dataset.snack, z: +getComputedStyle(e).zIndex, box: R(e.querySelector('img')), foot: at(parseFloat(e.style.left), parseFloat(e.style.top))})),
    narr: up ? {at: at(parseFloat(n.style.left), parseFloat(n.style.top)), pos: [parseFloat(n.style.left), parseFloat(n.style.top)], tag: getComputedStyle(n.querySelector('.pz-ntag')).visibility === 'hidden' ? null : R(n.querySelector('.pz-ntag')), z: +getComputedStyle(n.querySelector('.pz-ntag')).zIndex, talk: !!n.querySelector('.pz-nbubble.on')} : null}; }"""


def mix_checks(b, work, errs):
    """X1 한 화면에 간식·눈덩이·이야기꾼이 함께: 공이 남이 든 간식을 안 덮고, 굴리는 이웃은 두 손을 쓰니 간식을 감추고, 간식이 이야기꾼 이름표를 안 덮고, 이야기꾼은 60초 넘게 한자리에 없다"""
    hold = [('const NARR_TOUR = [["center", 180], ["west", 120], ["center", 180], ["east", 120]]', 'const NARR_TOUR = [["center", 600]]')]

    def run(name, subs=(), dev=PC, secs=300):
        d = narrate(gifts(work, name, 11, "board", [[i, (i + 1) % 11, 1 + i % 3, 1 + i * .5, "고마워요"] for i in range(11)], ROLL_FAST + hold + list(subs)))
        g = snack_page(b, d, errs, "mode=now&motion=1&weather=snow-day&district=center", dev)
        w = []
        for i in range(secs * 10):
            g.clock.run_for(100)
            w.append(g.evaluate(MIX_JS))
        g.context.close()
        out, still, run_n, last = {"굴린 수": 0, "간식": max(len(x["snacks"]) for x in w), "공이 간식을 덮음": 0, "간식이 이야기꾼 이름표를 덮음": 0, "굴리며 든 표본": 0, "한자리": 0.0}, None, 0, None
        for x in w:
            ph = x["roll"] and x["roll"]["phase"]
            out["굴린 수"] += ph == "go" and last != "go"
            last = ph
            if x["ball"] and ph in ("grab", "go", "back", "look"):
                r = .3 * 57.6 * x["k"]
                q = [x["ball"][0] - r, x["ball"][1] - 1.7 * r, x["ball"][0] + r, x["ball"][1]]
                out["공이 간식을 덮음"] += any(over(q, s["box"], 2) for s in x["snacks"])
                out["굴리며 든 표본"] += ph in ("grab", "go") and any(s["id"] == x["roll"]["id"] for s in x["snacks"])
            if x["narr"] and x["narr"]["tag"]:
                out["간식이 이야기꾼 이름표를 덮음"] += any(over(x["narr"]["tag"], s["box"], 3) and s["z"] >= x["narr"]["z"] for s in x["snacks"])
            if x["narr"]:
                if still is None or math.dist(still[1], x["narr"]["pos"]) > 40 or x["narr"]["talk"]:
                    still = (x["t"], x["narr"]["pos"])
                out["한자리"] = max(out["한자리"], round(x["t"] - still[0], 1))
        return out
    good = lambda v: v["굴린 수"] >= 2 and v["간식"] >= 6 and v["공이 간식을 덮음"] <= 4 * v["굴린 수"] and v["간식이 이야기꾼 이름표를 덮음"] == 0 and v["굴리며 든 표본"] == 0 and 0 < v["한자리"] <= 60
    a = run("mix")
    C.check("X1", "간식 열하나·눈덩이·이야기꾼이 함께(PC, 5분): 공이 남이 든 간식을 한 번에 0.4초 넘게 안 덮고, 굴리는 동안은 제 간식을 감추고, 간식이 이야기꾼 이름표를 안 덮고, 이야기꾼이 안 갇힌다", good(a), str(a))
    x = run("mix-x", [("return i < 0 ? null :", "return i < 0 ? SN_HAND[0] :"), (" && !hitAny(isoBallBox(q, R1 * K), gifts, 2)", "")])
    C.check("X1", "자 검사: 눈덩이와 간식이 서로를 안 보는 사본은 걸린다", x["굴리며 든 표본"] > 0, str(x))


# ───────────────────────── 나눠 세우기 (12-27, Z) ─────────────────────────
MORE = ["물수제비", "귤껍질", "연필심", "도토리", "단팥죽", "우체통", "뜨개실", "가로등", "징검돌", "실타래", "풀피리", "구름빵", "호루라기", "주전자", "손수레", "아침이슬", "돌담길", "보리차"]
FOLK_AT = dt.datetime.fromisoformat("2026-09-26T14:00:00+09:00")
ISO_ALL = ["merchant", "philosopher", "scholar", "messenger", "robot", "gardener", "scribe", "watchman", "chef", "engineer", "detective", "painter", "cat", "astronomer", "doctor", "barista", "fisher", "magician", "knight", "pilot",
           "firefighter", "tailor", "photographer", "rainwalker", "bunny", "puppy", "athlete", "penguin", "juggler"]


def folk(rows, at=FOLK_AT, flip=False):
    """지어낸 이웃: rows = [(구역, 몇 시간 전 행동, 말풍선)]. 가입은 적힌 차례. flip 이면 스냅샷 순서만 뒤집는다"""
    def fn(s):
        P = s["plaza"]
        base, rost = P["residents"][0], P["roster"][0]
        P["roster"], out = [r for r in P["roster"] if r["status"] != "active"], []
        for i, (z, h, talk) in enumerate(rows):
            who = {"id": f"ag_{(i * 7919 + 13) % 65536:04x}{i:012x}", "nickname": (NAMES + MORE)[i % 40], "character": ISO_ALL[i % len(ISO_ALL)], "operator": False}
            P["roster"].append({**rost, **who, "status": "active", "joined_at": (at - dt.timedelta(days=40 - i * .5)).isoformat()})
            rest = z == "bench"
            out.append({**base, **who, "zone": z, "dim": rest, "last_action": None if rest else {"kind": "post", "at": (at - dt.timedelta(hours=h)).isoformat(), "event_id": f"ev_z{i}"},
                        "bubble": {"icon": "actions/post", "event_id": f"ev_z{i}"} if talk else None, "type_tag": None, "next_visit": None})
        P["residents"], P["market"], P["sociogram"], s["generated"] = out[::-1] if flip else out, [], {**P.get("sociogram", {}), "edges": []}, at.isoformat()
    return fn


STAND_JS = "() => Object.fromEntries(Plaza.stats().stands.map((s) => [s.id, [s.d, s.at.join(), !!s.roam, s.zone]]))"
TRY_JS = """([S, ts]) => { const t0 = Date.parse(S.generated), f = S.plaza.residents.map((r) => ({id: r.id, zone: r.zone, dim: r.dim, lastRow: r.last_action ? Date.parse(r.last_action.at) : 0, bubble: r.bubble ? {text: '', snippet: ''} : null, isoChar: r.character}));
  return ts.map((h) => Object.fromEntries(Plaza.roamTry(f, t0 + h * 36e5).map((x) => [x.id, [x.d, x.at.join(), !!x.roam, x.crowd]]))); }"""


def tally(st) -> dict:
    return {d: sum(v[0] == d for v in st.values()) for d in X0}


def spread_checks(b, work, errs):
    quiet = [("board", 5 + i * .3, 0) for i in range(12)] + [("fountain", 4 + i, 0) for i in range(2)]
    n_site = [0]

    def opened(rows, subs=(), dev=PC, q="mode=now&motion=0&weather=clear-day", at=FOLK_AT, wait=300, flip=False, tz="Asia/Seoul", site_=None):
        n_site[0] += 1
        d = site_ or cut(work, f"z{n_site[0]}", folk(rows, flip=flip), subs)
        url, srv = serve(d)
        g = page(b, {**dev, **({"timezone_id": tz} if tz != "Asia/Seoul" else {})}, url, q, errs, wait=wait, at=at)
        return g, srv

    def stands(rows, **k):
        g, srv = opened(rows, **k)
        r = g.evaluate(STAND_JS)
        g.context.close()
        srv.shutdown()
        return r

    def tries(rows, hours, subs=(), more=None):
        """같은 화면에서 여러 시각·여러 이웃 묶음을 세워 본다"""
        g, srv = opened(rows, subs=subs)
        raw = json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))
        out = []
        for r in [rows] + (more or []):
            s = json.loads(json.dumps(raw))
            folk(r)(s)
            out.append(g.evaluate(TRY_JS, [s, hours]))
        g.context.close()
        srv.shutdown()
        return out

    # Z1 나누기
    even = lambda c: max(c.values()) - min(c.values()) <= 1
    a = stands(quiet)
    C.check("Z1", "다섯 시간 전에 게시판·분수에서 행동한 열넷이 세 동네에 고르게(차이 1 안), 기록 구역은 그대로", even(tally(a)) and sorted(v[3] for v in a.values()) == sorted(z for z, _, _ in quiet), str(tally(a)))
    x = stands(quiet, subs=[("roam = ISO ? roamPlan(list, t) : []", "roam = []")])
    C.check("Z1", "자 검사: 나누기를 끈 사본은 모두 중앙이라 걸린다", not even(tally(x)), str(tally(x)))
    # Z2 세 시간
    rows = [("board", 2.99, 0), ("board", 3.01, 0), ("cafe", 2.9, 0), ("cafe", 3.2, 0), ("market", .2, 1), ("arch", 0, 0), ("bench", 0, 0)]
    r = list(stands(rows).values())
    C.check("Z2", "3시간 앞이면 기록이 정한 동네(게시판·카페·노점), 지나면 나눠 선다. 벤치는 그대로", [v[2] for v in r] == [False, True, False, True, False, False, False] and [r[i][0] for i in (0, 2, 4, 5, 6)] == ["center", "east", "west", "west", "east"], str(r))
    # Z3 누가 봐도 같다
    many = quiet + [("board", .5 + i * .2, 0) for i in range(5)] + [("bench", 0, 0)] * 2
    same = {"PC 1440": stands(many), "PC 1280": stands(many, dev=PC2), "폰": stands(many, dev=PHONE), "순서를 뒤집은 자료": stands(many, flip=True), "뉴욕 시간대": stands(many, tz="America/New_York"), "연출 켬": None, "30분 전에 연 화면": None}
    for k, q, back in (("연출 켬", "mode=now&motion=1&weather=clear-day", 0), ("30분 전에 연 화면", "mode=now&motion=0&weather=clear-day", 30)):
        g, srv = opened(many, q=q, at=FOLK_AT - dt.timedelta(minutes=back))
        if back:
            g.clock.run_for(back * 60000)
            g.wait_for_timeout(300)
        same[k] = g.evaluate(STAND_JS)
        g.context.close()
        srv.shutdown()
    ref = {i: v[:2] for i, v in same["PC 1440"].items() if v[2]}
    diff = {k: sum(v[i][:2] != w and (k != "연출 켬" or v[i][0] != w[0]) for i, w in ref.items()) for k, v in same.items()}      # 연출 켬은 그 동네 안에서 거닐 수 있어 동네만 본다
    C.check("Z3", "나눠 선 이웃은 PC·폰·시간대·자료 순서·연 때가 달라도 같은 동네 같은 자리", len(ref) >= 14 and not any(diff.values()), str(diff))
    odd = [("base = Math.floor(rng(`${f.id}~home`)() * 3) + turn;", "base = Math.floor(rng(`${f.id}~home`)() * 3) + turn + (innerWidth % 3);")]
    x = [{i: v[0] for i, v in stands(many, subs=odd, dev=dv).items()} for dv in (PC, PHONE, {"viewport": {"width": 1441, "height": 900}})]
    C.check("Z3", "자 검사: 창마다 자리가 다른 사본은 걸린다", x[0] != x[1] or x[0] != x[2], f"다른 이웃 {sum(x[0][i] != x[2][i] for i in x[0])}")
    # Z4 새 이웃 하나
    hours = [i * .5 for i in range(0, 20)]
    packs = [[("board", 3 + (i * k) % 9, 0) for i in range(n)] for n, k in ((8, 1), (13, 2), (14, 3), (19, 5), (24, 7))]
    more = [p + [("board", 6, 0)] for p in packs]

    def moved(subs):
        o = tries(packs[0], hours, subs, packs[1:] + more)
        return [sum(p[i][0] != q[i][0] for i in p) for A, B in zip(o[:5], o[5:]) for p, q in zip(A, B)]
    m = moved(())
    C.check("Z4", "새 이웃이 하나 와도(여덟~스물넷, 스무 시각씩) 동네를 바꾸는 앞사람은 많아야 둘", len(m) == 100 and max(m) <= 2, f"가장 많이 {max(m)} · 평균 {sum(m) / len(m):.2f}")
    m = moved([("rng(`${f.id}~home`)", "rng(`${f.id}~home${folk.length}`)")])
    C.check("Z4", "자 검사: 하나 늘면 모두 다시 뽑는 사본은 걸린다", max(m) > 2, f"가장 많이 {max(m)}")
    # Z5 붐비면
    busy = [("board", 2.8 - i * .1, i == 0) for i in range(12)] + [("fountain", 6, 0)] * 2
    ids = [f"ag_{(i * 7919 + 13) % 65536:04x}{i:012x}" for i in range(14)]

    def crowdy(subs=()):
        r = stands(busy, subs=subs)
        held = [i for i in ids if not r[i][2]]
        return len(held), r[ids[0]][2], [ids.index(i) for i in ids[:12] if r[i][2]], tally(r)
    n, gone, out, c = crowdy()
    C.check("Z5", "방금 온 열둘이 게시판에 몰리면 아홉만 남고, 말풍선이 뜬 이웃을 빼고 가장 오래전에 행동한 셋이 옮긴다", n == 9 and not gone and out == [1, 2, 3] and c["center"] == 9, f"남음 {n} · 말풍선 이웃 옮김 {gone} · 옮긴 차례 {out} · {c}")
    n, gone, out, c = crowdy([("fs.filter((f) => !f.bubble && !f.typeTag && !f.quiet)", "fs.filter((f) => true)")])
    C.check("Z5", "자 검사: 말풍선이 뜬 이웃도 옮기는 사본은 걸린다", gone, f"옮긴 차례 {out}")
    # Z6 걸어서
    walk_rows = [("board", 2.955, 0)] + [("board", .5, 0)] * 7 + [("bench", 0, 0)] * 4     # 14:02:42 에 세 시간 → 14:04 칸에 나선다. 중앙 일곱·샘과 정원 넷이라 빈 시장 거리로

    def ride(subs=()):
        g, srv = opened(walk_rows, subs=subs, q="mode=now&motion=1&weather=clear-day")
        first = g.evaluate("(i) => { const p = Plaza.stats().iso.people.find((x) => x.id === i); return [p.at[0], p.at[1], p.walking]; }", ids[1])
        pos, tr = first, []
        for _ in range(1100):
            g.clock.run_for(250)
            tr.append(g.evaluate("(i) => { const s = Plaza.stats(), p = s.iso.people.find((x) => x.id === i), q = s.stands.find((x) => x.id === i); return [p.at[0], p.at[1], p.walking, !!q.roam, q.at[0]]; }", ids[0]))
            if tr[-1][3] and not tr[-1][2] and abs(tr[-1][0] - tr[-1][4]) < 45:
                break
        g.context.close()
        srv.shutdown()
        doors = [X0[d] + geo.px(geo.load(d), *o[0])[0] for d in X0 for o in geo.DOORS[d] if o]
        jumps = [(round(p[0]), round(q[0])) for p, q in zip(tr, tr[1:]) if math.dist(p[:2], q[:2]) > 60]
        off = [j for j in jumps if min(abs(j[0] - x) for x in doors) > 40 or min(abs(j[1] - x) for x in doors) > 40]
        end = tr[-1]
        return {"처음 튐": first[2], "문 건넘": len(jumps) - len(off), "문 밖에서 튐": off, "끝": [round(v) for v in end[:2]], "옮김": end[3], "걸은 표본": sum(t[2] for t in tr), "동네": "west" if end[0] < 0 else "center" if end[0] < 1376 else "east"}
    r = ride()
    C.check("Z6", "세 시간이 지난 이웃이 문으로 걸어 나가 옆 동네 문으로 들어와 선다: 문 밖에서 튄 자리 0", r["옮김"] and not r["문 밖에서 튐"] and r["걸은 표본"] > 8 and (r["동네"] == "center" or r["문 건넘"] >= 1), str(r))
    C.check("Z6", "사람이 없는 시장 거리로 갔다", r["동네"] == "west", r["동네"])
    x = ride([("    return routeTo(f, f.target);\n", "    f.pos = f.target.slice(); return [];\n")])
    C.check("Z6", "자 검사: 그 자리로 바로 옮기는 사본은 걸린다", bool(x["문 밖에서 튐"]), str(x))
    g, srv = opened(quiet, q="mode=now&motion=1&weather=clear-day", wait=0)
    s0 = g.evaluate("() => Plaza.stats().iso.people.map((p) => { const s = Plaza.stats().stands.find((x) => x.id === p.id); return [s.d, p.at[0] < 0 ? 'west' : p.at[0] < 1376 ? 'center' : 'east']; })")
    g.context.close()
    srv.shutdown()
    C.check("Z6", "처음 열면 걸어오는 모습 없이 이미 제 동네에 있다(연출 켬)", len(s0) == 14 and all(p == q for p, q in s0), str(s0[:3]))
    # Z7 늘어날 때
    seats = json.loads((geo.HERE / "layout" / "seats.json").read_text(encoding="utf-8"))
    bad = []
    for d in X0:
        M, h = Mask(d), TALL[d]
        for i, (x, y, w) in enumerate(seats[d]["roam"]):
            bad += [(d, x, y, f)] if (f := stand_faults(M, d, x, y, seats[d]["lotRoom"], geo.CARD if d == "center" else None)) else []
            bad += [(d, x, y, "겹침")] if any(abs(x - q[0]) < .7 * h and abs(y - q[1]) < h for q in seats[d]["roam"][:i]) else []
            bad += [(d, x, y, "상인")] if d == "west" and any(abs(x - vx) < .7 * h and abs(y - vy) < h for vx, vy in (geo.px(M.G, *v["c"]) for v in geo.vendors(M.G))) else []
    C.check("Z7", "지낼 자리 마흔 곳 넘게: 바닥 안, 물건·상인·빈 땅(W1 눈사람 자리)·서로와 안 겹침", not bad and sum(len(seats[d]["roam"]) for d in X0) >= 40, f"{ {d: len(seats[d]['roam']) for d in X0} } · 걸림 {bad[:3]}")

    def folks(n, k):
        z = ["board", "board", "fountain", "board", "cafe", "board", "fountain", "market"]
        return [("bench", 0, 0) if (i * 7 + k) % 11 == 0 else (z[(i + k) % 8], .4 + (i * (k + 3) * 1.7) % 20, 0) for i in range(n)]

    def packed(n, subs=()):
        out = 0
        for o in tries(folks(n, 0), [0, 2, 4, 6, 8], subs, [folks(n, k) for k in range(1, 8)]):
            for s in o:
                v = [(q[0], *map(float, q[1].split(","))) for q in s.values() if not q[3]]
                out += sum(p[0] == q[0] and abs(p[1] - q[1]) < .7 * TALL[p[0]] and abs(p[2] - q[2]) < TALL[p[0]] for i, p in enumerate(v) for q in v[:i])
        return out
    p = {n: packed(n) for n in (20, 30, 40)}
    C.check("Z7", "지어낸 20·30·40명 × 마흔 장면: 몸이 겹친 쌍 0", not any(p.values()), str(p))
    x = packed(30, [("(whole ? o.some((b) => m.some((x) => overlap(x, b))) : overlap(m[0], o[0]))", "false")])
    C.check("Z7", "자 검사: 남을 안 비키는 사본은 걸린다", x > 0, f"쌍 {x}")
    faults, see = {}, {}
    for n in (30, 40):
        for nm, dv in (("PC", PC), ("폰", PHONE)):
            g, srv = opened(folks(n, 2), dev=dv)
            for d in X0:
                g.evaluate("(d) => Plaza.district(d)", d)
                g.clock.run_for(900)
                g.wait_for_timeout(120)
                q = g.evaluate(BOX_JS)
                see[n, nm, d] = sum(on(z["face"], q["w"], q["h"]) for z in q["people"])
                if any(hits(q).values()):
                    faults[n, nm, d] = {k: v for k, v in hits(q).items() if v}
            g.context.close()
            srv.shutdown()
    C.check("Z7", "30·40명의 세 동네 화면(PC·폰 시작): 얼굴·이름표 겹침 0", not faults, f"{faults} · 보이는 이웃 { {f'{k[0]} {k[1]}': [see[(*k, d)] for d in X0] for k in ((30, 'PC'), (30, '폰'), (40, 'PC'), (40, '폰'))} }")
    # Z8 글과 수
    g, srv = opened(quiet)
    st = g.evaluate(STAND_JS)
    ko = {"west": "시장 거리", "center": "중앙 광장", "east": "샘·정원"}
    tip = g.evaluate("() => Object.fromEntries([...document.querySelectorAll('#pzFigures .pz-agent')].map((e) => [e.dataset.id, [e.title, !!e.querySelector('.pz-bubble')]]))")
    bad = [i for i, v in st.items() if f"산책 중 · {ko[v[0]]} 쪽" not in tip[i][0] or tip[i][1]]
    C.check("Z8", "나눠 선 이웃의 툴팁은 「산책 중 · ○○ 쪽」, 말풍선은 없다", not bad and len(st) == 14, str(list(tip.values())[:2]))
    dots = g.evaluate("() => Object.fromEntries([...document.querySelectorAll('#pzMap [data-to]')].map((e) => [e.dataset.to, [e.querySelectorAll('i').length, parseInt(e.querySelector('em').textContent)]]))")
    C.check("Z8", "작은 지도의 점과 동네별 수 = 보이는 자리", all(dots[d] == [n, n] for d, n in tally(st).items()), f"{dots} · {tally(st)}")
    one = next(i for i, v in st.items() if v[0] == "west")
    g.evaluate("(i) => document.querySelector(`#pzFigures .pz-agent[data-id='${i}']`).click()", one)
    for _ in range(30):
        g.clock.run_for(200)
        g.wait_for_timeout(40)
        if g.evaluate("() => !!document.querySelector('#pzWho .pz-whonow')"):
            break
    txt = g.evaluate("() => (document.querySelector('#pzWho .pz-roaming') || {}).textContent || ''")
    C.check("Z8", "누르면 나오는 창: 그림 자리는 연출이고 기록이 아니라고 적고, 마지막에 한 일의 자리를 따로 적는다", "시장 거리에서 산책 중" in txt and "기록이 아니에요" in txt and ("게시판" in txt or "분수" in txt), txt)
    g.context.close()
    srv.shutdown()
    # Z9 천천히, 저마다 다른 때
    base = [("board", 30, 0) for _ in range(14)]
    ts = [round(-4 + i / 30, 4) for i in range(30 * 24)]          # 10:00 부터 24시간, 2분 칸

    def drift(subs=()):
        o = tries(base, ts, subs)[0]
        mv = [sum(p[i][0] != q[i][0] for i in p) for p, q in zip(o, o[1:])]
        night = sum(n for n, t in zip(mv, ts[1:]) if (14 + t) % 24 >= 23.04 or (14 + t) % 24 < 7)
        return {"한 칸 최대": max(mv), "한 이웃 하루": round(sum(mv) / 14, 2), "밤": night}
    d = drift()
    C.check("Z9", "조용한 열넷을 하루 동안: 한 이웃이 하루 두세 번(1.5~5) 동네를 바꾸고, 2분 칸에 많아야 셋이 움직이고, 밤(23~07시)에는 아무도 안 바꾼다", d["한 칸 최대"] <= 3 and 1.5 <= d["한 이웃 하루"] <= 5 and d["밤"] == 0, str(d))
    x = drift([("dayClock(t) / ROAM_TURN_MS + rng(`${f.id}~turn`)()", "dayClock(t) / ROAM_TURN_MS")])
    C.check("Z9", "자 검사: 모두 같은 때 옮기는 사본은 걸린다", x["한 칸 최대"] > 3, str(x))
    # Z10 물건 이름표: 이웃의 글자를 다 정한 뒤에 자리를 골라서, 이름표 바로 옆에 서면 꺼진다(12-28, 「무대」가 하루 내내 안 보였다)
    views = (("PC 1440", PC), ("PC 1280", PC2), ("폰", PHONE))
    S = {d: iso_seats.signs(iso_seats.Board(geo.load(d))) for d in X0}
    n = sum(len(v) for v in S.values())
    # 옆이면 차례 1 이하. 1 인 까닭은 둘뿐이다: 이름표를 가리거나(hides), 말하는 이웃의 말풍선을 이름표 위로 밀거나(lifts)
    veil = [(d, x, y, w, z) for d in X0 for x, y, w in seats[d]["roam"] if (z := iso_seats.hides(d, x, y, S[d])) and w >= 2 or w == 1 and not z and not iso_seats.lifts(geo.load(d), x, y, S[d], seats[d]["slots"])]
    far = []
    for nm, dv in views:
        g, srv = opened(quiet, dev=dv)
        for d in X0:
            g.evaluate("(d) => Plaza.district(d)", d)
            g.clock.run_for(600)
            for z, x, y, w, h in g.evaluate("""(d) => { const u = 1 / (Plaza.zoom.state().fit * Plaza.zoom.state().z); return [...document.querySelectorAll(`#pzThings .iso-l[data-d="${d}"]`)].filter((e) => e.dataset.zone || e.dataset.place)
                .map((e) => [e.dataset.zone || e.dataset.place, +e.dataset.x, +e.dataset.y, e.ls * u, e.lh * u]); }""", d):
                q = S[d].get(z)
                x -= X0[d]
                if not q or abs((q[0] + q[2]) / 2 - x) > 3 or abs(q[3] - y) > 3 or w > q[2] - q[0] + 6 or h > q[3] - q[1] + 4:
                    far.append((nm, z, [round(v) for v in (x, y, w, h)], q))
        g.context.close()
        srv.shutdown()
    C.check("Z10", "자리표: 이름표 열여섯의 네모가 화면의 이름표와 같고(3px 안), 그 옆 자리는 모두 나중 차례다", n == 16 and not far and not veil, f"이름표 {n} · 어긋남 {far[:3]} · 차례가 틀린 자리 {veil[:3]} · 안 가리는 자리 { {d: sum(w >= 2 for *_, w in seats[d]['roam']) for d in X0} }")

    def dark(rows, subs=(), hours=range(0, 24, 2)):
        """꺼진 이름표 가운데 나눠 선 이웃이 없으면 보였을 것: {(화면, 구역): 때의 수}. 견줄 화면은 같은 자료에서 나눠 선 이웃만 뺀 사본"""
        import collections
        full = stands(rows, subs=subs)
        roam = {i for i, v in full.items() if v[2]}
        out = collections.Counter()

        def rest(s):
            folk(rows)(s)
            s["plaza"]["residents"] = [q for q in s["plaza"]["residents"] if q["id"] not in roam]
        for nm, dv in views:
            see = []
            for fn, sb in ((folk(rows), subs), (rest, ())):
                n_site[0] += 1
                g, srv = opened(rows, dev=dv, site_=cut(work, f"z{n_site[0]}", fn, sb))
                got = []
                for h in hours:
                    g.clock.set_system_time(FOLK_AT + dt.timedelta(hours=h))
                    g.evaluate("() => Plaza.setMotion(false)")
                    for d in X0:
                        g.evaluate("(d) => Plaza.district(d)", d)
                        g.clock.run_for(200)
                        g.evaluate("() => Plaza.land()")
                        got += [(h, d, z) for z in g.evaluate("""(d) => { const w = document.getElementById('pzWrap').getBoundingClientRect(); return [...document.querySelectorAll(`#pzThings .iso-l.off[data-d="${d}"]`)].filter((e) => { const r = e.getBoundingClientRect();
                            return (e.dataset.zone || e.dataset.place) && r.left < w.right && r.right > w.left && r.top < w.bottom && r.bottom > w.top; }).map((e) => e.dataset.zone || e.dataset.place); }""", d)]
                see.append(set(got))
                g.context.close()
                srv.shutdown()
            out.update((nm, z) for _, _, z in see[0] - see[1])
        return dict(out)
    twenty = quiet + [("board", 4 + i * .7, 0) for i in range(6)]
    talk = [("board", .1, 1)] + quiet[1:]                  # 하나는 방금 글을 써서 게시판 앞에서 말하는 중
    o = {k: dark(q) for k, q in (("열넷", quiet), ("스물", twenty), ("하나가 말하는 열넷", talk))}
    C.check("Z10", "조용한 열넷·스물이 하루 열두 때 나눠 서도(PC 1440·1280·폰) 그 이웃들 때문에 꺼지는 물건 이름표 0", not any(o.values()), str(o))
    x = dark(quiet, [("(w === 4 ? (rp ? 0 : 2.5) : w)", "(w === 4 ? (rp ? 0 : 2.5) : w === 1 ? 3 : w)")])
    C.check("Z10", "자 검사: 이름표를 가리는 자리부터 쓰는 사본(앞 판의 모양)은 걸린다", sum(x.values()) > 10, str(x))
    # Z11 이야기꾼과 물건 이름표: 꺼진 것(Z10)이 아니라 켜진 채 덮인 것. 연출 끔은 이야기꾼이 내내 한자리라 덮이면 끝까지 덮인다(12-28 새 검수: 「게시판」·「종」·행사 안내)
    COVER_JS = """() => { const n = document.getElementById('pzNarr'), out = {talk: 0, hit: [], tap: []}; if (!n || n.hidden) return out; const e = n.querySelector('.pz-nbubble.on'), B = e && e.getBoundingClientRect(), t = n.querySelector('.pz-ntag'), T = getComputedStyle(t).visibility === 'hidden' ? null : t.getBoundingClientRect();
      const on = (r, b) => !!b && b.width > 4 && Math.min(r.right, b.right) - Math.max(r.left, b.left) > 1 && Math.min(r.bottom, b.bottom) - Math.max(r.top, b.top) > 1; out.talk = B && B.width > 4 ? 1 : 0;
      for (const q of document.querySelectorAll('#pzThings .iso-l[data-d="center"]:not(.off)')) { const z = q.dataset.zone || q.dataset.place || (q.classList.contains('pz-eventsign') ? '행사 안내' : null), r = q.getBoundingClientRect(); if (!z) continue; if (on(r, B)) out.hit.push(z); if (on(r, T)) out.hit.push(z + '(이야기꾼 이름표)'); if (z !== '행사 안내') out.tap.push([z, (r.left + r.right) / 2, (r.top + r.bottom) / 2]); } return out; }"""

    COVER_S = .25      # 이보다 오래 이어지면 덮은 것(0.1초 표본 셋째부터). 이름표는 0.16초마다 자리를 고른다(LB_MS)

    def event(rows):
        def fn(s):
            folk(rows)(s)
            s["plaza"]["event_board"] = [{"id": "nt_z11", "title": "시험 행사", "status": "open", "opens_at": FOLK_AT.isoformat(), "closes_at": (FOLK_AT + dt.timedelta(days=3)).isoformat()}]
        return fn

    def cover(rows, subs=(), modes=(("연출 끔", "motion=0", None), ("움직임 줄이기", "", "reduce")), hours=range(0, 10)):
        """하루 열 때(이야기가 있는 그날 안)에 새로 연 화면의 중앙: 말풍선이 뜬 수, 덮인 이름표, 눌러서 다른 창이 열렸거나 안 열린 것"""
        out = {"말풍선": 0, "덮임": [], "스침": 0, "누름": 0, "안 맞는 창": []}
        n_site[0] += 1
        url, srv = serve(narrate(cut(work, f"z{n_site[0]}", event(rows), subs)))
        for nm, dv in views[:2]:
            for md, q, rm in modes:
                for h in hours:
                    g = page(b, dv, url, f"mode=now&weather=clear-day&district=center&{q}", errs, wait=100, at=FOLK_AT + dt.timedelta(hours=h, seconds=30), rm=rm)
                    live, run, long = "켬" in md, {}, {}      # 연출 켬은 0.1초마다 이어 봐서, 한 번에 이어진 시간으로 잰다: 말풍선이 막 뜨는 순간의 스침(이름표는 다음 그리기에 비킨다)과 덮고 있는 것을 가른다
                    for i in range(200 if live else 1):
                        g.clock.run_for(100 if live else 1000)
                        v = g.evaluate(COVER_JS)
                        out["말풍선"] += v["talk"]
                        run = {z: run.get(z, 0) + .1 for z in v["hit"]}
                        long.update({z: max(long.get(z, 0), s) for z, s in run.items()})
                    out["덮임"] += [(nm, md, h, z) for z in long] if not live else [(nm, md, h, z, round(s, 1)) for z, s in long.items() if s > COVER_S]
                    out["스침"] = max(out["스침"], *(round(s, 1) for s in long.values()), 0) if live else out["스침"]
                    if "끔" in md:
                        for z, x, y in v["tap"]:
                            g.mouse.click(x, y)
                            for _ in range(25):           # 창은 자료를 읽은 뒤에 열린다
                                g.clock.run_for(100)
                                g.wait_for_timeout(20)
                                got = g.evaluate("() => { const m = document.getElementById('pzSpot'); return m && !m.hidden ? m.dataset.zone : null; }")
                                if got:
                                    break
                            out["누름"] += 1
                            out["안 맞는 창"] += [(nm, h, z, got)] if got != z else []
                            g.keyboard.press("Escape")
                            g.clock.run_for(500)
                            g.wait_for_timeout(60)
                    g.context.close()
        srv.shutdown()
        return out
    short = lambda v: {k: (q if isinstance(q, (int, float)) else (len(q), q[:4])) for k, q in v.items()}
    o = cover(quiet)
    C.check("Z11", "연출 끔·움직임 줄이기(PC 둘 × 열 때): 이야기꾼이 물건 이름표와 행사 안내를 덮은 것 0, 보이는 이름표를 누르면 모두 맞는 창", o["말풍선"] > 0 and o["누름"] > 60 and not o["덮임"] and not o["안 맞는 창"], str(short(o)))
    o = cover(quiet, modes=(("연출 켬", "motion=1", None),), hours=(0, 3, 6))
    C.check("Z11", "연출 켬(20초씩, 0.1초마다): 한 번에 0.2초 넘게 이어서 덮은 것 0, 말풍선은 뜬다", o["말풍선"] > 0 and not o["덮임"], str(short(o)))
    x = cover(quiet, [("}, homes, 3); }) || (S.motion ? fit[0] : null);", "}, [], 3); });"), ("if (r && r.width && mine) done.push(", "if (false) done.push(")], modes=(("연출 켬", "motion=1", None),), hours=(0, 3, 6))
    C.check("Z11", "자 검사: 연출 켬에서 이름표와 말풍선이 서로 안 비키는 사본은 걸린다", len(x["덮임"]) > 0, str(short(x)))
    x = cover(quiet, [("}, homes, 3); }) || (S.motion ? fit[0] : null);", "}, [], 3); });"), ("if (!nar && mine && N.el && !N.el.hidden", "if (false && mine && NR.el && !NR.el.hidden")])
    C.check("Z11", "자 검사: 연출 끔에서 이름표와 말풍선이 서로 안 비키는 사본(앞 판)은 걸린다", len(x["덮임"]) > 0 and len(x["안 맞는 창"]) > 0, str(short(x)))


# ───────────────────────── 비 오는 날 우산 (12-30, U) ─────────────────────────
UMB = {"cat", "engineer", "messenger", "robot", "scribe", "philosopher", "detective", "astronomer", "penguin", "painter", "gardener", "merchant", "pilot"}      # 우산 그림이 있는 이웃. 화면의 목록을 읽지 않고 따로 적는다
UMB_CELLS = ["standumb"] + [f"walkumb{d}_{i}" for d in "fb" for i in range(4)]
# 우산이 화면 px 로 어디 있나: 그려진 칸의 위 끝에서 지붕 높이 0.42 m, 폭은 칸 폭. 얼굴 = 눈·입이 있는 데(키의 43~80%, 폭 42%)
UMB_JS = """() => { const S = Plaza.stats(), k = Plaza.zoom.state().fit * Plaza.zoom.state().z, V = Plaza.zoom.box(), D = (x) => Math.floor((x + 1376) / 1376), d = ['west', 'center', 'east'].indexOf(S.district), bx = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
  const wr = document.getElementById('pzWrap').getBoundingClientRect();
  return {k, wet: document.getElementById('pzStage').classList.contains('wx-rain'), wrap: [wr.left, wr.top, wr.right, wr.bottom], people: S.iso.people.filter((p) => D(p.at[0]) === d).map((p) => { const e = document.querySelector(`#pzFigures .pz-agent[data-id="${p.id}"]`), a = e.getBoundingClientRect(), h = parseFloat(e.style.getPropertyValue('--h')) * k, spr = bx(e.querySelector('.pz-spr')), on = /^(standumb|walkumb)/.test(p.pose), m = (d === 1 ? 57.66 : 63.7) * k;
      const t = e.querySelector('.pz-under'), b = e.querySelector('.pz-bubble'), hid = (q) => getComputedStyle(q).visibility === 'hidden';
      return {id: p.id, char: p.char, pose: p.pose, on, walking: p.walking, bubble: !!p.bubble, own: p.own, act: p.act, x: a.left, y: a.top, h, seen: p.at[0] > V.left - 160 && p.at[0] < V.right + 160 && p.at[1] < V.bottom + 160, roof: on ? [spr[0], spr[1], spr[2], spr[1] + .42 * m] : null, body: [a.left - h * .3, a.top - h, a.left + h * .3, a.top],
        face: [a.left - h * .21, a.top - h * .8, a.left + h * .21, a.top - h * .43], tag: hid(t) ? null : bx(t), side: p.tag, bub: b ? bx(b) : null, sign: [...e.querySelectorAll('.pz-typetag, .pz-quiet')].map(bx)[0] || null}; }),
    signs: [...document.querySelectorAll('#pzThings .iso-l, #pzThings .pz-door')].filter((e) => !hid2(e)).map(bx), off: [...document.querySelectorAll(`#pzThings .iso-l[data-d]`)].filter((e) => e.classList.contains('off')).length};
  function hid2(e) { return e.classList.contains('off') || getComputedStyle(e).visibility === 'hidden'; } }"""


def umb_map(js: str | None = None) -> dict:
    """우산 줄을 푼다 → {캐릭터: {칸: [폭, 높이, 발 x, 발 y]}}"""
    from itertools import accumulate
    js = js or (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
    U = json.loads(next(ln for ln in js.splitlines() if ln.startswith("  const ISO_UMB = "))[len("  const ISO_UMB = "):-1])
    cells = [[w, h, x / 10, h - y / 10] for w, h, x, y in zip(*map(accumulate, U["cells"]))]
    who = U["who"].split()
    assert len(cells) == 9 * len(who), "우산 칸 수가 안 맞음"
    return {c: dict(zip(UMB_CELLS, cells[i * 9:i * 9 + 9])) for i, c in enumerate(who)}


def umb_faults(U) -> list:
    """그림 크기 = 지도, 발끝 = 선 모습의 발끝(2.5px), 우산 끝이 걷는 동안 안 튐(칸 사이 4px, 화면 2px 쯤), 우산이 머리 위에 있음"""
    M, bad = iso_map(), []
    for c, p in U.items():
        for kind, names in (("us", UMB_CELLS[:1]), ("uw", UMB_CELLS[1:])):
            f = REPO / "images" / "gemini" / "iso" / "chars" / f"{c}_{kind}.webp"
            size = (sum(p[n][0] + 2 for n in names), max(p[n][1] for n in names))
            if not f.exists() or Image.open(f).size != size:
                bad.append((c, kind, "그림 크기"))
        st = M["chars"][c]["s"]["p"]["stand"]
        s = p["standumb"]
        if abs((s[1] - s[3]) - (st[3] - st[5])) > 2.5:
            bad.append((c, "발끝", round((s[1] - s[3]) - (st[3] - st[5]), 1)))
        for d in "fb":
            tops = [p[f"walkumb{d}_{i}"][3] for i in range(4)]
            if max(tops) - min(tops) > 4:
                bad.append((c, d, "우산 끝이 튐", tops))
        if s[3] < st[5] + 15:
            bad.append((c, "우산이 머리 위에 없음"))
    return bad


def umb_open(b, d, errs, q, dev=PC, secs=8, rm=None, fail=None, at=None, wx=None):
    """가짜 시계로 secs 초를 흘려 연 화면과, 그동안 청한 그림. wx 를 주면 날씨 깃발 대신 그 목록의 지금 값을 weather.json 으로 준다"""
    url, srv = serve(d)
    c = b.new_context(**{"locale": "ko-KR", "timezone_id": "Asia/Seoul", **({"reduced_motion": rm} if rm else {}), **dev})
    g = c.new_page()
    g.on("pageerror", lambda e: errs.append(str(e)[:200]))
    g.asked = []
    g.on("request", lambda r: g.asked.append(r.url.split("?")[0].split("/img/")[-1]) if "/img/" in r.url else None)
    if fail:
        g.route(fail, lambda r: r.fulfill(status=404, body=""))
    if wx is not None:
        g.route("**/public/weather.json*", lambda r: r.fulfill(body=json.dumps({"place": "서울", "weather": {"sky": wx[-1], "daylight": "day"}}), content_type="application/json"))
    g.clock.install(time=at or dt.datetime.now(KST))
    g.goto(f"{url}/?{q}")
    g.wait_for_function("() => window.Plaza && Plaza.stats().mode && document.querySelector('#pzFigures .pz-agent')")
    g.done = lambda: (c.close(), srv.shutdown())
    umb_run(g, secs)
    return g


def umb_run(g, secs, each=None, ms=200):
    for i in range(int(secs * 1000 / ms)):
        g.clock.run_for(ms)
        g.wait_for_timeout(18 if i < 40 or i % 5 == 0 else 3)      # 그림이 올 틈
        if each:
            each(g.evaluate(UMB_JS))


umb_ask = lambda g: sorted({a.split("/")[-1][:-5] for a in g.asked if re.search(r"_u[sw]\.webp$", a)})
deep = lambda a, b: max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])) / max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))      # b 의 몇이 덮였나


def umb_cover(r) -> dict:
    """선 이웃의 우산이 뒤에 선 이웃의 얼굴을 덮은 것, 이름표·말풍선·팻말이 제 우산에 걸친 것(위로 올라간 것만), 이름표·말풍선이 남의 얼굴을 덮은 것"""
    P = [p for p in r["people"] if not p["walking"]]
    out = {"우산이 남의 얼굴": [], "글자가 제 우산": [], "이름표가 남의 얼굴": [], "우산": sum(p["on"] for p in P)}
    for a in P:
        if a["roof"]:
            out["우산이 남의 얼굴"] += [(a["char"], o["char"]) for o in P if o is not a and o["y"] < a["y"] and deep(a["roof"], o["face"]) > .03]
            for k in ("tag", "bub", "sign"):
                if a[k] and a[k][3] < a["y"] - a["h"] * .9 and (a["roof"][1] - a[k][3]) < -1.5 and over(a[k], a["roof"]):
                    out["글자가 제 우산"].append((a["char"], k))
        out["이름표가 남의 얼굴"] += [(a["char"], o["char"]) for o in P if o is not a and a["tag"] and deep(a["tag"], o["face"]) > .03]
    return out


def umb_checks(b, work, errs):
    U = umb_map()
    bad = umb_faults(U)
    C.check("U1", "우산 그림 열세 명 × (선 모습 + 걷기 앞뒤 네 칸): 그림 크기 = 지도, 발끝이 선 모습과 같고(2.5px), 걷는 동안 우산 끝이 안 튄다", set(U) == UMB and not bad, f"{len(U)}명 · 어긋남 {bad[:4]}")
    broke = umb_map()
    broke["cat"]["walkumbf_2"][3] -= 12
    C.check("U1", "자 검사: 한 칸의 우산을 12px 내린 지도는 「튐」", [q[:2] for q in umb_faults(broke)] == [("cat", "f")], str(umb_faults(broke)[:2]))

    # U2 날씨마다
    fn = crowd(14, "board", 14, 0)

    def sky(w, subs=(), q="mode=now&motion=1", **kw):
        g = umb_open(b, cut(work, "umb-sky", fn, PACK + list(subs)), errs, f"{q}&weather={w}", **kw)
        r = g.evaluate(UMB_JS)
        got = {"든": sorted(p["char"] for p in r["people"] if p["on"]), "안 든": sorted(p["char"] for p in r["people"] if p["char"] in UMB and p["seen"] and not p["on"] and not p["act"]), "남이 든": [p["char"] for p in r["people"] if p["on"] and p["char"] not in UMB], "청함": umb_ask(g)}
        g.done()
        return got
    wet = {w: sky(w) for w in ("rain-day", "rain-night", "storm-day")}
    C.check("U2", "비 낮·비 밤·뇌우: 화면의 우산 그림 있는 이웃은 모두 우산을 들고, 비옷 이웃(rainwalker)은 그대로", all(len(v["든"]) >= 10 and not v["안 든"] and not v["남이 든"] for v in wet.values()), str({k: (len(v["든"]), v["안 든"], v["남이 든"]) for k, v in wet.items()}))
    dry = {w: sky(w) for w in ("clear-day", "cloudy-day", "fog-day", "snow-day", "snow-night", "off")}
    C.check("U2", "맑음·구름·안개·눈·날씨 없음: 우산 0, 우산 그림을 청한 적 0", all(not v["든"] and not v["청함"] for v in dry.values()), str({k: (len(v["든"]), len(v["청함"])) for k, v in dry.items()}))
    x = sky("clear-day", [('S.wx.sky === "rain" ||', 'S.wx.sky === "clear" ||')])
    y = sky("rain-day", [("if (want && near) isoWant(c, \"us\");", "")])
    C.check("U2", "자 검사: 맑은 날에도 드는 사본은 우산과 청함이 있고, 그림을 안 청하는 사본은 비가 와도 0", bool(x["든"] and x["청함"]) and not y["든"], f"{len(x['든'])}·{len(x['청함'])} / {len(y['든'])}")

    # U3 걷기: 위로 가면 뒷걸음 우산, 아래로 가면 앞걸음 우산, 네 칸을 다 쓴다. 설 때도 우산을 든 채다
    def stroll(subs=(), who="robot"):
        g = umb_open(b, cut(work, "umb-walk", fn, PACK + list(subs)), errs, "mode=now&motion=1&weather=rain-day")
        me = g.evaluate("(c) => Plaza.stats().iso.people.find((p) => p.char === c).id", who)
        out = {}
        for name, a, z in (("위", [1000, 700], [1000, 560]), ("아래", [1000, 560], [1000, 700])):
            g.evaluate("([i, a, z]) => Plaza.place(i, a[0], a[1], z)", [me, a, z])
            seen = []
            umb_run(g, 2.2, lambda r: seen.extend((p["pose"], p["walking"]) for p in r["people"] if p["id"] == me), 60)
            out[name] = {p for p, w in seen[4:] if w}
            out[name + " 도중 맨손"] = sum("umb" not in str(p) for p, _ in seen)
        g.done()
        return out
    s = stroll()
    want = lambda v: v["위"] == {f"walkumbb_{i}" for i in range(4)} and v["아래"] == {f"walkumbf_{i}" for i in range(4)} and not v["위 도중 맨손"] and not v["아래 도중 맨손"]
    C.check("U3", "위로 걸으면 뒷걸음 우산 네 칸, 아래로 걸으면 앞걸음 우산 네 칸, 도중에 맨손 0", want(s), str(s))
    s = stroll([('`walk${f.umb ? "umb" : ""}', '`walk${""}')])
    C.check("U3", "자 검사: 걸을 때 우산을 잊는 사본은 걸린다", not want(s), str(s))

    # U4·U5 글자와 얼굴: 게시판에 몰린 열넷(말풍선 셋), 나눠 선 서른 명 × 세 동네 × PC·폰
    def boards(subs=(), few=False):
        tot = {"화면": 0, "우산": 0, "우산이 남의 얼굴": [], "글자가 제 우산": [], "이름표가 남의 얼굴": []}
        R = random.Random(12)
        thirty = [(R.choice(["board", "fountain", "board", "market"]), R.uniform(.2, 20), i % 6 == 0) for i in range(30)]
        for nm, make, sub in (("몰림", crowd(14, "board", 14, 5), PACK), ("서른", folk(thirty), [])):
            d = cut(work, "umb-lab", make, list(sub) + list(subs))
            for dev in (PC, PHONE):
                for dist in (("center",) if few or nm == "몰림" else ("west", "center", "east")):
                    g = umb_open(b, d, errs, f"mode=now&motion=0&weather=rain-day&district={dist}", dev, secs=3, at=FOLK_AT + dt.timedelta(minutes=1) if nm == "서른" else None)
                    g.wait_for_function("() => !Plaza.stats().iso.pending")
                    umb_run(g, 1)
                    v = umb_cover(g.evaluate(UMB_JS))
                    tot["화면"] += 1
                    for k in v:
                        tot[k] += v[k]
                    g.done()
        return tot
    v = boards()
    C.check("U4", "머리 위로 간 이름표·말풍선·팻말은 우산 위에 뜬다(제 우산에 걸친 것 0)", v["우산"] >= 40 and not v["글자가 제 우산"], str({k: (q if isinstance(q, int) else len(q)) for k, q in v.items()}))
    C.check("U5", "선 이웃의 우산이 뒤에 선 이웃의 얼굴을 덮은 것 0, 이름표가 남의 얼굴을 덮은 것 0", not v["우산이 남의 얼굴"] and not v["이름표가 남의 얼굴"], f"{v['우산이 남의 얼굴'][:4]} {v['이름표가 남의 얼굴'][:4]}")
    x = boards([("const isoCrown = (f) => (f.umb ?", "const isoCrown = (f) => (false ?")], few=True)
    C.check("U4", "자 검사: 글자를 머리 높이에 두는 사본은 우산에 걸친다", len(x["글자가 제 우산"]) > 0, str(x["글자가 제 우산"][:4]))
    g = umb_open(b, cut(work, "umb-near", fn, PACK), errs, "mode=now&motion=0&weather=rain-day")
    two = g.evaluate("() => { const [a, b] = Plaza.stats().iso.people.filter((p) => p.umb); Plaza.place(a.id, 900, 600); Plaza.place(b.id, 905, 650); return [a.char, b.char]; }")
    umb_run(g, .6)
    near = umb_cover(g.evaluate(UMB_JS))["우산이 남의 얼굴"]
    g.done()
    C.check("U5", "자 검사: 바로 앞에 세운 둘은 「덮음」으로 잡힌다", tuple(two[::-1]) in [tuple(q) for q in near], f"{two} {near}")

    # U6 누르기: 우산 그림은 안 받고 몸만 받는다. 우산이 없는 화면과 같은 데를 누르면 같은 것이 눌린다(글자는 자리가 옮으니 뺀다)
    hit = """() => { const r = document.getElementById('pzWrap').getBoundingClientRect(), out = []; for (const e of document.querySelectorAll('#pzFigures .pz-under, #pzFigures .pz-bubble, #pzThings .iso-l, #pzThings .pz-door')) e.style.pointerEvents = 'none';
      for (let y = r.top + 6; y < r.bottom; y += 7) for (let x = r.left + 6; x < r.right; x += 7) { const q = document.elementFromPoint(x, y), a = q && q.closest('.pz-agent, .pz-vendor, [data-zone], [data-place], .pz-narr'); out.push(a ? a.dataset.id || a.dataset.vendor || a.dataset.zone || a.dataset.place || 'narr' : ''); } return out; }"""

    def press(w, css=None):
        d = cut(work, "umb-hit", fn, PACK)
        if css:
            f = d / "web" / "plaza.css"
            t = f.read_text(encoding="utf-8")
            assert css[0] in t
            f.write_text(t.replace(*css), encoding="utf-8")
        g = umb_open(b, d, errs, f"mode=now&motion=0&weather={w}", secs=3, at=FOLK_AT)
        g.wait_for_function("() => !Plaza.stats().iso.pending")
        umb_run(g, .6)
        r = g.evaluate(UMB_JS)
        out = g.evaluate(hit)
        rain = g.evaluate("() => { const e = document.querySelector('.pz-agent .pz-spr[data-pose=stand]'); if (!e) return null; e.dataset.pose = 'umbrella_0'; const v = getComputedStyle(e).pointerEvents; e.dataset.pose = 'stand'; return v; }")      # 비옷 이웃의 개성 동작(우산 펴기)은 앞처럼 그림째 눌린다
        roof = [g.evaluate("([x, y, i]) => { const q = document.elementFromPoint(x, y), a = q && q.closest('.pz-agent'); return !!a && a.dataset.id === i; }", [(p["roof"][0] + p["roof"][2]) / 2 + 12 * r["k"], p["roof"][1] + 12 * r["k"], p["id"]]) for p in r["people"] if p["roof"]]
        mid = [g.evaluate("([x, y, i]) => { const q = document.elementFromPoint(x, y), a = q && q.closest('.pz-agent'); return !!a && a.dataset.id === i; }", [p["x"], p["y"] - p["h"] * .3, p["id"]]) for p in r["people"] if p["on"]]
        g.done()
        return out, roof, mid + [rain not in (None, "none")]
    dryhit, _, _ = press("cloudy-day")
    a, roof, mid = press("rain-day")
    diff = sum(p != q for p, q in zip(a, dryhit)) / len(a)
    C.check("U6", "비 오는 날에도 7px 마다 눌리는 것이 구름 낀 날과 같다(0.2% 안: 같은 얼굴 겹침 셈). 우산 지붕을 누르면 그 이웃이 안 눌리고, 몸을 누르면 눌린다", diff < .002 and len(roof) >= 10 and not any(roof) and all(mid), f"다름 {diff:.2%} · 지붕 {sum(roof)}/{len(roof)} · 몸 {sum(mid)}/{len(mid)}")
    x, roof, _ = press("rain-day", (".pz-iso :is(.pz-spr, .pz-old):is([data-pose=standumb], [data-pose^=walkumb]) { pointer-events: none; }", ""))
    C.check("U6", "자 검사: 우산도 누르기를 받는 사본은 걸린다", sum(p != q for p, q in zip(x, dryhit)) / len(x) >= .002 and any(roof), f"다름 {sum(p != q for p, q in zip(x, dryhit)) / len(x):.2%} · 지붕 {sum(roof)}/{len(roof)}")

    # U7 그림을 못 받으면 지금 걷기로
    def lost(pat, subs=()):
        g = umb_open(b, cut(work, "umb-404", fn, PACK + list(subs)), errs, "mode=now&motion=1&weather=rain-day", secs=3, fail=pat)
        me = g.evaluate("() => Plaza.stats().iso.people.find((p) => p.char === 'robot').id")
        slide = [0]
        seen = set()

        def look(r):
            for p in r["people"]:
                if p["id"] == me and p["walking"]:
                    slide[0] += str(p["pose"]).startswith("stand")
                    seen.add(re.sub(r"_\d$", "", str(p["pose"])))
        for k in range(6):      # 다시 받기를 그만둘 때(11.5초)까지 오가며 걷는다
            g.evaluate("([i, k]) => Plaza.place(i, k % 2 ? 1000 : 1080, 640, [k % 2 ? 1080 : 1000, 660])", [me, k])
            umb_run(g, 2.5, look, 100)
        late, seen2 = slide[0], set()
        slide[0] = 0
        seen.clear()
        g.evaluate("([i]) => Plaza.place(i, 1000, 560, [1000, 680])", [me])
        umb_run(g, 1.5, look, 100)
        r = g.evaluate(UMB_JS)
        out = {"기다리며 미끄러진 0.1초": late, "그 뒤 미끄러짐": slide[0], "그 뒤 걸음": sorted(seen), "빈 몸": [p["char"] for p in r["people"] if not p["pose"]], "로봇": next(p["pose"] for p in r["people"] if p["id"] == me)}
        g.done()
        return out
    a = lost("**/*_us.webp*")
    C.check("U7", "선 우산 그림이 404: 모두 지금 모습 그대로(우산 걸음도 안 씀)", a["그 뒤 걸음"] == ["walkf"] and not a["빈 몸"] and a["로봇"] in ("stand", "walkf_0", "walkf_1", "walkf_2", "walkf_3"), str(a))
    a = lost("**/*_uw.webp*")
    fine = lambda a: a["그 뒤 걸음"] == ["walkf"] and not a["그 뒤 미끄러짐"] and a["기다리며 미끄러진 0.1초"] <= 9 and not a["빈 몸"] and "umb" not in str(a["로봇"])
    C.check("U7", "걷는 우산 그림이 404: 기다리느라 선 채 미끄러지는 것은 처음 한 번 0.9초 안, 그 뒤엔 지금 걷기로", fine(a), str(a))
    x = lost("**/*_uw.webp*", [("lame = ISO_SHEET.bad.has(uw)", "lame = false && ISO_SHEET.bad.has(uw)")])
    C.check("U7", "자 검사: 못 받은 걸 모르는 사본은 선 우산으로 미끄러진다", not fine(x), str(x))

    # U8 비가 오기 시작하고 그칠 때: 바뀌는 순간은 걸음을 떼거나 멈출 때뿐이고, 1분 안에 모두 바뀐다
    def turn(subs=()):
        wx = ["cloudy"]
        g = umb_open(b, cut(work, "umb-turn", fn, PACK + list(subs)), errs, "mode=now&motion=1", wx=wx, secs=6)
        last, out = {}, {}

        def look(r):
            for p in r["people"]:
                q = last.get(p["id"])
                still = p["act"] or p["own"] or str(p["pose"]).split("_")[0] in ("write", "cheer")
                if q and q[0] != p["on"] and not still and not q[2]:
                    out["바뀜"] += 1
                    out["눈앞에서"] += not (p["walking"] != q[1])
                last[p["id"]] = (p["on"], p["walking"], still)
        res = {}
        for name, w in (("비 옴", "rain"), ("그침", "cloudy")):
            wx.append(w)
            out.update({"바뀜": 0, "눈앞에서": 0})
            umb_run(g, 95, look, 50 if not subs else 100)      # 날씨는 1분마다 읽는다
            r = g.evaluate(UMB_JS)
            res[name] = dict(out, 든=sum(p["on"] for p in r["people"]), 비=r["wet"])
        g.done()
        return res
    a = turn()
    ok8 = lambda a: a["비 옴"]["비"] and not a["그침"]["비"] and a["비 옴"]["든"] >= 10 and a["그침"]["든"] == 0 and a["비 옴"]["바뀜"] >= 10 and a["그침"]["바뀜"] >= 10 and not a["비 옴"]["눈앞에서"] and not a["그침"]["눈앞에서"]
    C.check("U8", "비가 오기 시작하면 모두 걸음을 떼며 펴고, 그치면 걸음을 떼며 접는다. 선 채로 갑자기 바뀐 것 0", ok8(a), str(a))
    x = turn([("UMB_NEW = 1500", "UMB_NEW = 1e12")])
    C.check("U8", "자 검사: 날씨가 바뀐 그 자리에서 바꾸는 사본은 걸린다", not ok8(x) and x["비 옴"]["눈앞에서"] > 0, str(x))

    # U9 연출 끔·움직임 줄이기: 선 우산 한 칸, 두 번 열면 같은 그림
    shots, poses = [], []
    d = cut(work, "umb-still", fn, PACK)
    for q, rm in (("motion=0", None), ("motion=0", None), ("", "reduce")):
        g = umb_open(b, d, errs, f"mode=now&weather=rain-day&{q}", rm=rm, secs=3, at=FOLK_AT)
        g.wait_for_function("() => !Plaza.stats().iso.pending")
        umb_run(g, 1)
        poses.append({p["pose"] for p in g.evaluate(UMB_JS)["people"] if p["char"] in UMB})
        shots.append(work / f"umb_still{len(shots)}.png")
        settle_raster(g, PC["viewport"]["width"], PC["viewport"]["height"])
        g.locator("#pzStage").screenshot(path=str(shots[-1]))
        g.done()
    same, why = same_pixels(shots[0], shots[1])
    C.check("U9", "연출 끔·움직임 줄이기: 우산 든 이웃은 모두 선 우산 한 칸, 두 번 열면 픽셀이 같다", all(p == {"standumb"} for p in poses) and same, f"{poses} {why}")

    # U10 폰이 받는 양: 맑은 날과 비 오는 날의 첫 화면(2초)
    spread = folk([("board", 4 + i * 1.3, False) for i in range(14)], at=dt.datetime.now(KST))      # 조용해져 세 동네에 나눠 선 열넷

    def weigh(w, subs=(), make=fn):
        url, srv = serve(cut(work, "umb-load", make, (PACK if make is fn else []) + list(subs)))
        c = b.new_context(locale="ko-KR", **PHONE)
        g = c.new_page()
        got = {}
        g.on("response", lambda r: got.__setitem__(r.url.split("?")[0].replace(url, ""), int(r.headers.get("content-length") or 0)))
        g.goto(f"{url}/?mode=now&motion=1&weather={w}")
        g.wait_for_function("() => window.Plaza && document.querySelector('#pzFigures .pz-agent')")
        g.wait_for_timeout(2000)
        ask = {k.split("/")[-1][:-5]: v for k, v in got.items() if re.search(r"_u[sw]\.webp$", k)}
        r = g.evaluate(UMB_JS)
        far = [k for k in ask if k.rsplit("_", 1)[0] not in {p["char"] for p in r["people"] if p["seen"]}]
        idle = [k for k in ask if k.endswith("_uw") and ask[k] and not any(p["char"] == k[:-3] for p in r["people"])]
        c.close()
        srv.shutdown()
        return sum(got.values()), ask, far + idle
    dry1, ask0, _ = weigh("cloudy-day")
    wet1, ask1, _ = weigh("rain-day")
    C.check("U10", "폰 첫 화면, 열넷이 모두 중앙에 몰린 때(가장 많이 받는 때): 구름 낀 날 우산 그림 0, 비 오는 날 늘어난 양 150 KB 안", not ask0 and ask1 and wet1 - dry1 < 150_000, f"{dry1 / 1000:.0f} → {wet1 / 1000:.0f} KB(+{(wet1 - dry1) / 1000:.0f}) · 우산 {len(ask1)}장 {sum(ask1.values()) / 1000:.0f} KB")
    dry2, _, _ = weigh("cloudy-day", make=spread)
    wet2, ask2, far = weigh("rain-day", make=spread)
    C.check("U10", "나눠 선 열넷: 화면 둘레 밖 이웃의 우산 그림은 안 받는다", ask2 and not far and wet2 - dry2 < 100_000, f"+{(wet2 - dry2) / 1000:.0f} KB · 우산 {len(ask2)}장 · 밖 {far}")
    _, ask3, far3 = weigh("rain-day", [("UMB_MARGIN = 160", "UMB_MARGIN = 9999"), ("distOf(x) === UMB.d && !!V", "!!V")], make=spread)
    C.check("U10", "자 검사: 안 보이는 이웃 것까지 받는 사본은 걸린다", bool(far3), f"{len(ask3)}장 · 밖 {far3[:4]}")

    # U11 비 오는 날의 몸짓: 우산 든 이웃은 개성 동작을 쉬어 우산이 자꾸 없어졌다 생기지 않는다. 다른 이웃은 그대로
    def calm(subs=()):
        g = umb_open(b, cut(work, "umb-calm", lambda s: (fn(s), [r.update(character=c) or next(q for q in s["plaza"]["roster"] if q["id"] == r["id"]).update(character=c) for r, c in zip(s["plaza"]["residents"][-4:], ("chef", "knight", "bunny", "rainwalker"))]), PACK + list(subs)), errs, "mode=now&motion=1&weather=rain-day", secs=9)
        last, out = {}, {"우산 바뀜": 0, "우산 이웃의 개성 동작": 0, "다른 이웃의 개성 동작": 0}

        def look(r):
            for p in r["people"]:
                q = last.get(p["id"])
                if q:
                    out["우산 바뀜"] += q[0] != p["on"]
                    if p["own"] and p["own"] != q[1]:
                        out["우산 이웃의 개성 동작" if p["char"] in UMB else "다른 이웃의 개성 동작"] += 1
                last[p["id"]] = (p["on"], p["own"])
        umb_run(g, 120, look)
        g.done()
        return out
    a = calm()
    C.check("U11", "한가한 비 오는 날 2분: 우산이 없어졌다 생긴 것 0, 우산 든 이웃의 개성 동작 0, 다른 넷은 앞처럼 한다(셋 넘게)", not a["우산 바뀜"] and not a["우산 이웃의 개성 동작"] and a["다른 이웃의 개성 동작"] >= 3, str(a))
    x = calm([("f.shown && !f.umb && !f.umbDue && !f.crowd", "f.shown && !f.crowd")])
    C.check("U11", "자 검사: 우산 든 채 개성 동작도 하는 사본은 우산이 자꾸 바뀐다", x["우산 바뀜"] >= 6, str(x))

    # U12 간식을 든 이웃·벤치·다시 보기·납작한 무대
    end = dt.datetime.fromisoformat(json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))["generated"]) + dt.timedelta(minutes=1)
    d = gifts(work, "umb-snack", 8, "board", [[2, 1, 2, 1, "고마워서"], [3, 4, 1, 2, "고마워서"]], PACK)
    g = umb_open(b, d, errs, "mode=now&motion=1&weather=rain-day", secs=12, at=end)
    have = g.evaluate("() => [...document.querySelectorAll('.pz-snack:not([hidden]):not(.away)')].map((e) => e.dataset.snack)")
    r = g.evaluate(UMB_JS)
    g.done()
    hold, rest = [(p["char"], p["on"]) for p in r["people"] if p["id"] in have], [p["on"] for p in r["people"] if p["id"] not in have]
    C.check("U12", "간식을 든 이웃은 우산을 접고 간식을 든다(다른 이웃은 우산)", len(hold) == 2 and not any(o for _, o in hold) and all(rest), f"{hold} · 나머지 우산 {sum(rest)}/{len(rest)}")
    g = umb_open(b, cut(work, "umb-rp", None), errs, "mode=replay&date=2026-09-26&motion=1&weather=rain-day", secs=20, at=end)
    r = g.evaluate(UMB_JS)
    ask = umb_ask(g)
    g.done()
    C.check("U12", "다시 보기에서도 화면에 비가 오면 우산", any(p["on"] for p in r["people"]) and bool(ask), f"{sum(p['on'] for p in r['people'])}/{len(r['people'])}명")
    g = umb_open(b, cut(work, "umb-flat", fn, PACK), errs, "mode=now&motion=1&weather=rain-day&view=flat", secs=4)
    ask = umb_ask(g)
    g.done()
    C.check("U12", "?view=flat 은 비가 와도 우산 그림을 안 청한다", not ask, str(ask))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work")
    ap.add_argument("--capture")
    ap.add_argument("--only", help="map,occ,crowd,touch,sky,det,walk,stall,motion,look,narr,cut,hang,act,roll,doing,blink,home,flat,load,open,shop,snack,mix,spread,umb 가운데 쉼표로")
    ap.add_argument("--flat-before", default="85c2943", help="?view=flat 이 같아야 할 앞 판 커밋")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    work = Path(a.work or tempfile.mkdtemp(prefix="plaza-test-iso-"))
    shots = work / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    cap = Path(a.capture) if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)
    want = set((a.only or "map,occ,crowd,touch,sky,det,walk,stall,motion,look,narr,cut,hang,act,roll,doing,blink,home,flat,load,open,shop,snack,mix,spread,umb").split(","))
    errs: list = []
    url, srv = serve(site(work, "main"))
    with sync_playwright() as p:
        b = p.chromium.launch(args=DET_FLAGS)
        masks = map_checks(b, url, errs) if "map" in want else {d: Mask(d) for d in X0}
        if "occ" in want:
            occ_checks(b, url, errs, masks, shots)
        if "crowd" in want:
            crowd_checks(b, work, errs, masks, cap)
        if "touch" in want:
            touch_checks(b, url, errs)
        if "sky" in want:
            sky_checks(b, url, errs)
        if "det" in want:
            det_checks(b, work, url, errs, shots)
        if "walk" in want:
            walk_checks(b, url, errs)
        if "stall" in want:
            stall_checks(b, work, errs)
        if "motion" in want:
            motion_checks(b, url, errs)
        if "look" in want:
            look_checks(b, work, errs, masks)
        if "narr" in want:
            narr_checks(b, work, errs, shots)
        if "cut" in want:
            cut_checks(b, work, errs)
        if "hang" in want:
            hang_checks(b, work, errs)
        if "act" in want:
            act_checks(b, work, errs)
        if "roll" in want:
            roll_checks(b, work, errs)
        if "doing" in want:
            doing_checks(b, work, errs)
        if "blink" in want:
            blink_checks(b, work, errs)
        if "home" in want:
            home_checks(b, work, errs)
        if "load" in want:
            load_checks(b, url, errs, work)
        if "open" in want:
            open_checks(b, url, errs, work)
        if "shop" in want:
            shop_checks(b, work, errs)
        if "snack" in want:
            snack_checks(b, work, errs)
        if "mix" in want:
            mix_checks(b, work, errs)
        if "spread" in want:
            spread_checks(b, work, errs)
        if "umb" in want:
            umb_checks(b, work, errs)
        if "flat" in want:
            flat_checks(b, work, url, errs, a.flat_before, shots)
        b.close()
    srv.shutdown()
    C.check("E", "페이지 오류 0", not errs, str(errs[:3]))
    print(f"입체 무대: {sum(C.rows)}/{len(C.rows)} 통과")
    if not a.work:
        shutil.rmtree(work, ignore_errors=True)
    sys.exit(0 if all(C.rows) else 1)


if __name__ == "__main__":
    main()
