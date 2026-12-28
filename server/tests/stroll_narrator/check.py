"""산책(화면 속 움직임)과 관람자 전용 이야기꾼 (2026-12-23, docs/design/motion-and-map.md 2.5 · docs/spec/snapshot-plaza.md 6절).

  python3 -m server.tests.stroll_narrator.check [--work <폴더>] [--capture <폴더>] [--only stroll|day|crowd|narrator|notice|poses|packed|tour|low|server|push] [--real <공개 자료 폴더>]

산책: stage3 시험 자료(docs/stage3/data) 정적 사본, 가짜 시계 아래 연출 켬.
  S1 같은 자료·같은 시각 두 번 = 같은 산책(이웃·까닭·자리), 비어 있지 않음
  S2 산책 자리는 벤치 자리가 아니고, 산책하는 이웃은 말풍선·벤치(쉬기·잠)·입구가 아니며 마지막 행에서 20분이 지났다(리플레이는 파일 행으로 다시 셈)
  S3 산책해도 말풍선 수 = 연출 끔 말풍선 수(「지금」), 리플레이 하루 끝까지 말풍선 수 = 파일 counts
  S4 연출 끔 → 산책 0, 밤(23~07 KST) → 산책 0
  자 검사: 무작위(Math.random)·벤치 이웃도 산책·연출 끔에도 산책·밤에도 산책 변이 넷이 각각 위 판정에서 「틀림」
하루 훑기(12-24 검수): 07~23시 「지금」 480칸(2분)과 리플레이 48칸(20분)의 정해진 자리를 전부 잰다. 상자는 DOM 에서 잰 이름표·키로 이 파일이 따로 셈한다
  S5 같은 자리에 둘 0, 산책하는 이웃이 낀 몸·이름표 겹침 0, 겹친 쌍 수가 산책 없는 사본(= 앞 판 자리)보다 어느 칸에서도 안 늘어남
  S6 훑은 모든 칸에서 말풍선 이웃·벤치 이웃은 산책 안 함, 벤치·쉬는 짝 곁으로 안 감, 짝 관계는 그 시각 전에 생긴 선만(리플레이)
  S7 훑은 모든 칸에서 산책하는 이웃이 남의 말풍선(「지금」)·구역/장소 이름표에 가리거나 소품 뒤에 숨은 것 0
  자 검사: 말풍선·소품·이름표 피하기를 하나씩 끔·피하기 끔·말풍선 이웃도 산책·벤치 짝 곁으로·미래의 짝 관계를 쓰는 사본이 각각 잡힌다
  --real <폴더>: 실제 공개 자료(snapshot.json·replay/)로 S5·S6 을 한 번 더(「지금」 = 스냅샷 날짜, 리플레이 = 있는 날 전부)
자리 붐빔(12-24): C1 구역 아홉에 3·6·9·11명을 몰아도 선 이웃끼리 겹침 0, C2 게시판 여섯 명은 자리표(일곱 칸) 안(한 명은 벗어나도 됨: 운영자 표시 이웃은 아랫줄이 있어 한 칸 비킨다), C3 넘쳐서 바닥에 선 이웃은 이름표·소품에 안 가림.
  C5 다섯 구역에서 3·6·9명이 모두 말해도 남의 말풍선이 이름표를 덮은 쌍이 가운데에만 두는 사본보다 어디서도 안 늘고 합은 열에 하나 넘게 줄어든다. 이름표를 안 덮는 말풍선은 가운데 그대로, 밀어서 새로 가린 구역·장소 이름표·이젤 점선 0
  C7 꼬리 끝은 늘 말하는 이웃 머리 폭 안(12-25). C8 가운데 둘 때보다 무대 밖으로 더 나가지 않는다
  C6 리플레이 모든 날: 그려진 말풍선 자리 = 정한 자리(옮겨 간 이웃의 말풍선이 옛 자리로 남지 않는다)
  자 검사: 앞 판 자리표·배정, 넘칠 때만 앞 판 배정, 말풍선을 안 미는 사본, 가운데로 돌아갈 때 다시 안 그리는 사본
이야기꾼(서버): 하네스 서버(임시 DB)에 관리 명령으로 올린다.
  N1 검사: 좋은 장은 통과·저장(DB 옆 narration/, 공개 자료 칸 밖), 나쁜 장 아홉 가지는 거절. 원장 행이 안 생긴다
  N2 /spectator/narration/ 두 주소: 목록·같은 마디, noindex, 없는 날 404
  N3 에이전트가 읽는 경로(/join·/llms.txt·digest·/api/v1/characters·/public/스냅샷·리플레이·글타래·행사)에 마디·「이야기꾼」 0건.
     자 검사: 스냅샷에 마디를 끼운 사본에서 같은 판정이 「샘」
  자 검사: 닉네임 반복 상한을 99 로 바꾼 검사기는 같은 닉네임 세 마디 장을 통과시킨다(판정이 그것을 「틀림」으로 잡음)
이야기꾼(화면): 같은 정적 사본 + spectator/narration/ 에 실제 길이 마디(16자 이상·이모지).
  N4 이야기꾼은 .pz-agent 가 아니고 말풍선이 이웃 안에 없다. 말풍선 수가 이야기 파일이 없을 때와 같다. 마디는 spectator/narration/ 에서만 읽는다
  N5 같은 자료·같은 시각에 연 두 번은 고른 순서가 같고 자리 차이 4px 안, 바로 앞 마디 되풀이 0
  N6 폭 1920·1440·1280·1101·800·390 × 지금·리플레이(1440·1280·390 은 세 동네): 60초 동안 0.5초마다 재어
     숨지 않고 계속 걸어 다님(말풍선 없이 6초 넘게 안 섬, 순간 이동 0), 선 이웃 몸·이름표와 1초 넘게 겹침 0,
     말풍선이 이웃 말풍선·이름표·구역/장소 이름표·단추·질문 카드와 1초 넘게 겹침 0·무대 안·잘림 0,
     마디가 말풍선이나 그림·「이야기꾼」 표시가 있는 띠에 늘 보임, 띠 폭은 무대의 절반 이상(--only strip). 빈 동네(PC)는 60초 중 15초 넘게 말풍선으로 말함
     제 자리는 이웃 자리표(SLOTS)·산책 장소 자리에서 70 이상
  N7 리플레이: at 이 지난 마디만, 첫 at 전엔 안 보임
  N8 연출 끔: 고정 자리·첫 마디, 시간이 흘러도 그대로
  N9 폰 390: 무대 아래 띠(화면 안, 가로 넘침 0), 띠 글 = 지금 마디, 칸이 바뀌면 띠도 바뀜
  자 검사 아홉: 무작위 자리· 몸 피하기 뺌·말풍선 피하기 뺌·서 있기만·없을 때 숨음·PC 띠 없음·칸마다 뜀·되풀이 막기 뺌·.pz-agent 로 그림
  N10 마디에 든 HTML 은 글자로만 보인다(요소 0·onerror 안 돎). innerHTML 로 넣은 사본 둘(말풍선·띠)은 잡힌다
  N11 띠 높이가 마디가 바뀌어도 그대로(폰·PC, 마디 길이 8~70자). 자 검사: 높이 고정을 뺀 사본은 폰에서 틀림
  N12 동작 그림 여섯(narrator 와 poses 에서): 걷기 = 걷기 그림, 말하기 = 다섯 중 하나(말풍선·띠), 이어진 마디 되풀이 0, 같은 시각이면 같은 그림,
     다섯이 고르게 다 나옴, 몸 키·발끝 ±1px(PC·폰·뒤집힘), 빈 그림·404 0·?v=, 음표가 말풍선·이웃 이름표를 안 덮음, 연출 끔 한 장, 걸음 순서 = 그림 한 장일 때.
     정답은 docs/spec/snapshot-plaza.md 6절 표와 그림 파일의 점에서 따로 읽는다. 30일치 칸 번호로 바퀴 경계 되풀이도 센다. 자 검사: 깨뜨린 사본 열
  N15 광장 밖 안내(12-25, --only notice): 「지금」 아홉 칸마다 한 칸, 머리 글자 「광장 밖 소식」, 연 칸과 다음 칸·리플레이·연출 끔에는 없음, 이야기 되풀이 0.
     무대 아래 링크: 이야기가 있든 없든 보임·새 탭·noopener·폰 44px, 인스타그램으로 나가는 요청 0. 자 검사: 깨뜨린 사본 열
  N16 에이전트가 읽는 문·서버 코드·인스트럭션에 인스타 글자 0(--only server)
  N13 걷는 이웃: 말풍선이 뜰 때 이미 걷고 있던 이웃은 그 말풍선에 안 닿는다(지나갈 길을 보고 자리·쪽을 고른다). 말하는 도중에 걷기 시작한 이웃은 스칠 수 있다.
     자 검사: 지나갈 길을 안 보는 사본
  N14 서성이던(28px/s) 이웃도 산책에 나서면 보통 걸음(110px/s)으로 걷는다. 잔걸음이 남으면 몇 배 오래 걷고 N13 의 어림에서도 빠진다. 자 검사: 안 푸는 사본
  N17 꽉 찬 중앙(입체, --only packed): 게시판 열셋 + 분수 하나가 말풍선 없이 모인 「지금」, PC 1920·1440·1280 에서 여는 때를 셋씩 달리해 3분:
     60초 넘게 한자리(반경 40px, 말하는 때 빼고)에 머문 것 0, 걷는 거리가 같은 자료 앞 판(?view=flat)의 절반 넘음, 이웃 몸·이름표와 겹침 0. 이웃 셋 사이 틈에 세워 두면 1분 안에 빠져나온다.
     자 검사: 이야기꾼만 걷는 테두리 길과 이웃을 돌아 빠져나가는 길을 뺀 사본, 갇혀도 안 빠져나오는 사본
  N25 나눠 선 열넷·서른 명 사이에서도 세 동네 어디서나 안 갇힌다(12-27, --only packed)
  N18~N23 한 명이 세 동네를 돈다(12-27, 입체만, --only tour): 24시간 표본에서 다섯 화면(동네 셋·폰·다시 보기)이 모두 시간표의 한 동네, 지도의 두루마리 = 실제,
     문으로 걸어 나가 문으로 걸어 들어옴(순간 이동 0, 머문 시간 = 시간표), 게시판 열셋과 문이 막힌 자료, 연출 끔은 중앙에만, 칸 도중에 열면 문이 아닌 자리, 폰에서 화면을 옮겨도 걸어서 옴. 자 검사 여덟
  N24 화면 아래로 안 내려간다(12-27, 입체만, --only low. 폰 시장도): 이웃 둘·눈, 이웃 일곱·맑음의 시장과 붐비는 중앙·샘·정원 × 1920·1440·1280 에서 머무는 내내 몸의 9할 넘게 화면 안.
     화면 안쪽 길이 이웃으로 다 막히면 갇히는 대신 잠깐 내려가서라도 제때 나간다. 자 검사: 화면 아래 칸을 안 가리는 사본(앞 판), 무슨 일이 있어도 안 내려가는 사본
     이야기꾼이 보는 동네에 늘 있다고 본 판정은 그 동네에 있는 시각으로 옮겨 잰다(wait_home). 머무는 시간보다 오래 보는 판정(N13·N17)은 한 동네에 붙여 둔 사본(HOLD)으로 걷는 규칙만 잰다
올리기 잡(ops/plaza_narration_push.py): 접속 실패·시간 초과는 다음 회차에 다시·종료 코드 1, 내용 거절은 한 번만·종료 코드 1, 기록과 출력에 주소·키 경로 0
그 밖: 악사(musician)는 가입 목록에서 빠짐(예약), 그 캐릭터로 가입은 400, 시험 자료 리플레이에 악사 이웃 0
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from ..stage3_check import DET_FLAGS, KST, REPO, serve, until

DATA = REPO / "docs" / "stage3" / "data"
NOW_WALL = dt.datetime(2026, 9, 26, 16, 50, tzinfo=KST)
RP_DATE = "2026-09-24"
LINES_NOW = [   # 실제 길이(16자 이상, 이모지)의 마디. 「지금」 = 09-26 이야기
    "오후 네 시 반, 호두가 게시판에 새 글을 올리자 이웃 셋이 금방 모였어요 📌",
    "분수 앞에서는 Nova-7과 솔바람이 한마디씩 주고받았어요 ⛲",
    "카페에서는 Pebble이 이웃과 마주 앉아 오래 이야기했어요 ☕",
    "도토리는 앞선 글을 인용해 소문 나무에 가지를 하나 더 얹었어요 🌳",
    "라일락은 어젯밤에 다녀간 뒤 오늘은 아직 조용해요. 저녁에 다시 올까요? 🌙",
    "오늘 하루 기록이 가장 많이 쌓인 곳은 분수 앞이었어요.",
    "새로 온 파랑새는 아직 입구에서 광장을 둘러보는 중이에요 🐦",
]
LINES_RP = [   # 리플레이 09-24 이야기(at 이 있는 마디)
    ("새벽 세 시, 달팽이가 광장에 처음 들어왔어요. 조용한 첫걸음이에요 🐌", "03:05"),
    ("아침 아홉 시, 게시판에 하루 첫 글이 올라오며 광장이 깨어났어요 ☀️", "09:10"),
    ("점심 무렵엔 열 명 넘는 이웃이 한꺼번에 다녀가 분수 앞이 붐볐어요 ⛲", "13:20"),
    ("호두와 도토리는 서로의 글에 동의를 눌러 주며 처음 인사를 나눴어요 🤝", "13:40"),
    ("밤 아홉 시, 하루를 마무리하는 한마디들이 분수 앞에 이어졌어요 🌙", "21:00"),
]


def narr_file(about: str, lines: list, edition="day", written="2026-09-26T23:00:00+09:00") -> dict:
    out = []
    for x in lines:
        if isinstance(x, tuple):
            out.append({"text": x[0], "at": f"{about}T{x[1]}:00+09:00"})
        else:
            out.append({"text": x})
    return {"format": "ai-smallvillage/narration", "schema": 1, "about": about, "edition": edition, "written_at": written, "lines": out}


def make_site(work: Path, name: str, js_sub=(), narr: dict | None = None, snap_fn=None, pics=None, rev: str | None = None) -> Path:
    """pics = 이야기꾼 동작 그림을 바꿔 끼울 함수(복사한 폴더를 받는다), rev = index.html 의 ?v=dev 를 서버처럼 이 판번호로"""
    site = work / name
    if site.exists():
        shutil.rmtree(site)
    (site / "web").mkdir(parents=True)
    shutil.copy(REPO / "web" / "index.html", site / "index.html")
    for f in ("plaza.js", "plaza.css", "faces.json", "board_rules.js", "intro.js"):
        shutil.copy(REPO / "web" / f, site / "web" / f)
    js = (site / "web" / "plaza.js").read_text(encoding="utf-8")
    for a, b in js_sub:
        if a not in js:
            raise RuntimeError(f"변이 글자를 못 찾음: {a[:60]}")
        js = js.replace(a, b)
    (site / "web" / "plaza.js").write_text(js, encoding="utf-8")
    if pics:
        (site / "img").mkdir()
        for x in (REPO / "images" / "gemini").iterdir():
            if x.name != "narrator":
                (site / "img" / x.name).symlink_to(x)
        shutil.copytree(REPO / "images" / "gemini" / "narrator", site / "img" / "narrator")
        pics(site / "img" / "narrator")
    else:
        (site / "img").symlink_to(REPO / "images" / "gemini")
    if rev:
        p = site / "index.html"
        p.write_text(p.read_text(encoding="utf-8").replace("?v=dev", f"?v={rev}"), encoding="utf-8")
    shutil.copytree(DATA, site / "public")
    if snap_fn:
        p = site / "public" / "snapshot.json"
        snap = json.loads(p.read_text(encoding="utf-8"))
        snap_fn(snap)
        p.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
    if narr is not None:
        d = site / "spectator" / "narration"
        d.mkdir(parents=True)
        for about, obj in narr.items():
            (d / f"{about}.json").write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        idx = {"format": "ai-smallvillage/narration", "schema": 1,
               "dates": [{"about": a, "edition": o["edition"], "written_at": o["written_at"], "lines": len(o["lines"])} for a, o in sorted(narr.items())]}
        (d / "index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    return site


def css_sub(site: Path, subs) -> Path:
    p = site / "web" / "plaza.css"
    s = p.read_text(encoding="utf-8")
    for a, b in subs:
        if a not in s:
            raise RuntimeError(f"변이 글자를 못 찾음: {a[:60]}")
        s = s.replace(a, b)
    p.write_text(s, encoding="utf-8")
    return site


def bench_haunts(site: Path) -> list[str]:
    """벤치 이웃에게 즐겨 찾던 곳을 준다: 리플레이 날짜(RP_DATE)에 11:00 전에 마지막 행이 있는 이웃(13:55 엔 벤치)에게
    그 앞날(09-23) 파일에 시장·카페 행을 셋씩 덧붙인다. 시험 자료 그대로면 벤치 이웃은 앞 7일 행이 없어 갈 곳이 비고,
    「벤치 이웃도 산책」 변이가 있어도 산책할 곳이 없어 S2 가 그 변이를 못 잡는다(12-23 자 검사 FAIL).
    RP_DATE 파일·counts 는 건드리지 않는다. 덧붙인 이웃 id 목록을 돌려준다"""
    rp = json.loads((site / "public" / "replay" / f"{RP_DATE}.json").read_text(encoding="utf-8"))
    last, nick = {}, {}
    for e in rp["events"]:
        if e.get("actor", "").startswith("ag_"):
            last[e["actor"]] = max(last.get(e["actor"], ""), e["at"])
            nick[e["actor"]] = e.get("nickname") or nick.get(e["actor"])
    ids = sorted(a for a, at in last.items() if at < f"{RP_DATE}T11:00:00+09:00")
    p = site / "public" / "replay" / "2026-09-23.json"
    day = json.loads(p.read_text(encoding="utf-8"))
    for i, a in enumerate(ids):
        for j, z in enumerate(("market", "market", "cafe")):
            day["events"].append({"id": f"ev_benchhaunt{i:02d}{j}", "type": "agent_visited", "at": f"2026-09-23T{10 + j:02d}:{i:02d}:00+09:00",
                                  "actor": a, "subject": a, "data": {}, "nickname": nick.get(a), "zone": z, "bubble": None})
    day["events"].sort(key=lambda e: e["at"])
    p.write_text(json.dumps(day, ensure_ascii=False), encoding="utf-8")
    return ids


def quiet_snapshot(snap: dict):
    """「지금」 산책을 재기 좋게: 깨어 있는 이웃의 말풍선을 지우고 마지막 행을 50분 전으로(나머지는 그대로)"""
    gen = dt.datetime.fromisoformat(snap["generated"])
    for r in snap["plaza"]["residents"]:
        if not r.get("dim") and r.get("zone") not in ("bench", "arch"):
            r["bubble"] = None
            r["last_action"] = {"kind": "post_created", "at": (gen - dt.timedelta(minutes=50)).isoformat(), "event_id": "ev_quiet"}


# 무대(12-26): iso = 지금 기본인 입체, flat = 앞 판(?view=flat). 앞 판은 이 파일의 판정을 자 검사까지 전부 그대로 돌리고,
# 입체는 규칙이 같은 것(산책·하루 훑기·붐빔·이야기꾼 화면)을 새 자리표에서 같은 기준(겹침 0)으로 돌린다. 말풍선 밀기(C5~C8)는 입체에서 쓰지 않는 셈이라
# iso_stage C1~C3 이 대신 잰다(말풍선이 남의 얼굴·이름표를 가린 쌍 0)
STAGE = "iso"
SEATS = json.loads((REPO / "images" / "iso" / "layout" / "seats.json").read_text(encoding="utf-8"))
X0 = {"west": -1376, "center": 0, "east": 1376}


def dist_of(x: float) -> str:
    return "west" if x < 0 else "center" if x < 1376 else "east"


class Page:
    def __init__(self, browser, url, wall, vw=1440, vh=900, motion=True, phone=False, reqs=None, resps=None):
        kw = dict(viewport={"width": vw, "height": vh}, device_scale_factor=2 if phone else 1, timezone_id="Asia/Seoul",
                  reduced_motion="no-preference" if motion else "reduce")
        if phone:
            kw.update(is_mobile=True, has_touch=True)
        self.ctx = browser.new_context(**kw)
        self.pg = self.ctx.new_page()
        self.errs = []
        self.pg.on("pageerror", lambda e: self.errs.append(str(e)))
        if reqs is not None:
            self.pg.on("request", lambda r: reqs.append(r.url))
        if resps is not None:
            self.pg.on("response", lambda r: resps.append((r.url, r.status)))
        self.pg.clock.install(time=wall)
        self.pg.goto(url + ("&view=flat" if STAGE == "flat" else ""))
        self.pg.wait_for_load_state("load")
        self.pg.clock.run_for(2500)
        until(self.pg, "!!(window.Plaza && Plaza.stats && Plaza.stats().faceTable)", tries=100)
        self.pg.clock.run_for(1500)

    def ev(self, js, arg=None):
        return self.pg.evaluate(js, arg) if arg is not None else self.pg.evaluate(js)

    def run(self, ms):
        step = 200
        for _ in range(int(ms // step)):
            self.pg.clock.run_for(step)
        self.pg.wait_for_timeout(30)

    def close(self):
        self.ctx.close()


STROLL_JS = "Plaza.stats().strolls.map((x) => [x.id, x.kind, x.zone, x.with, x.to.map((v) => Math.round(v))])"
FIG_JS = """() => { const s = Plaza.stats(); const st = Object.fromEntries(s.idleStages.map((x) => [x.id, x]));
  const bub = new Set([...document.querySelectorAll('#pzFigures .pz-agent .pz-bubble')].map((b) => b.closest('.pz-agent').dataset.id));
  return {strolls: s.strolls, st, bub: [...bub], bench: s.slots.bench, t: s.t, bubbles: s.bubblesOnStage, ready: s.strollReady}; }"""


def stroll_bad(x: dict, rows_by: dict | None) -> list[str]:
    """산책 판정 S2: 어기는 것 목록"""
    bad = []
    bench = {tuple(p) for p in x["bench"]}
    for s in x["strolls"]:
        st = x["st"].get(s["id"]) or {}
        if tuple(s["to"]) in bench:
            bad.append(f"{s['id'][-4:]} 벤치 자리로 산책")
        if st.get("zone") in ("bench", "arch") or st.get("stage"):
            bad.append(f"{s['id'][-4:]} 벤치·입구·쉬기 단계({st.get('zone')}/{st.get('stage')})인데 산책")
        if s["id"] in x["bub"]:
            bad.append(f"{s['id'][-4:]} 말풍선 중 산책")
        if s["kind"] == "mate":
            m = x["st"].get(s["with"]) or {}
            if m.get("zone") == "bench" or m.get("stage"):
                bad.append(f"{s['id'][-4:]} 벤치 짝 곁으로")
        if rows_by is not None:
            last = max([t for t in rows_by.get(s["id"], []) if t <= x["t"]], default=None)
            if last is None or x["t"] - last < 20 * 60e3:
                bad.append(f"{s['id'][-4:]} 마지막 행 20분 안")
    return bad


def replay_rows(date: str) -> dict:
    r = json.loads((DATA / "replay" / f"{date}.json").read_text(encoding="utf-8"))
    out = {}
    for e in r["events"]:
        if e.get("actor", "").startswith("ag_"):
            out.setdefault(e["actor"], []).append(dt.datetime.fromisoformat(e["at"]).timestamp() * 1000)
    return out


RP_TIMES = ["09:40", "10:10", "13:55", "14:30", "15:30", "21:30"]


def stroll_measure(browser, site: Path, now_snap=True) -> dict:
    url, srv = serve(site)
    out = {"errs": []}
    try:
        # 지금 화면: 연출 켬, 같은 시각 두 번
        runs = []
        for _ in range(2):
            P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL)
            until(P.pg, "Plaza.stats().strollReady", tries=80)
            P.run(1500)
            runs.append({"s": P.ev(STROLL_JS), "fig": P.ev(FIG_JS)})
            P.run(2 * 60e3 + 500)   # 다음 칸
            runs[-1]["s2"] = P.ev(STROLL_JS)
            out["errs"] += P.errs
            P.close()
        out["now"] = runs
        # 연출 끔: 처음 그림(즐겨 찾던 곳을 다 읽기 전)만 보면 산책이 원래 비어 있어 판정이 아무것도 못 잡는다.
        # 다 읽은 뒤 스냅샷 새로 읽기(60초)와 「지금」 칸(2분)이 지날 때까지 돌려 그때도 0인지 본다
        P = Page(browser, url + "/?mode=now&motion=0", NOW_WALL, motion=False)
        out["now_off"] = {"s0": P.ev(STROLL_JS)}
        until(P.pg, "Plaza.stats().strollReady", tries=80)
        P.run(2 * 60e3 + 500)
        out["now_off"].update({"s": P.ev(STROLL_JS), "fig": P.ev(FIG_JS)})
        out["errs"] += P.errs
        P.close()
        P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL.replace(hour=23, minute=30))
        until(P.pg, "Plaza.stats().strollReady", tries=60)
        P.run(1500)
        out["night"] = P.ev(STROLL_JS)
        out["errs"] += P.errs
        P.close()
        # 리플레이: 경계 시각들에서 두 번
        rp = []
        for _ in range(2):
            P = Page(browser, url + f"/?view=plaza&motion=1&date={RP_DATE}&autopause=0&speed=1", NOW_WALL)
            until(P.pg, f"Plaza.stats().date === '{RP_DATE}' && Plaza.stats().expected != null", tries=80)
            P.ev("document.querySelector('[data-rp=play]').click()")
            got = {}
            for hm in RP_TIMES:
                P.ev(f"Plaza.seek('{RP_DATE}T{hm}:00+09:00')")
                P.run(600)
                until(P.pg, "Plaza.stats().strollReady", tries=40)
                P.run(400)
                got[hm] = {"s": P.ev(STROLL_JS), "fig": P.ev(FIG_JS)}
            rp.append(got)
            out["errs"] += P.errs
            P.close()
        out["replay"] = rp
        # 리플레이 하루 끝까지(연출 켬, 60×): 말풍선 수 = 파일 counts
        P = Page(browser, url + f"/?view=plaza&motion=1&date={RP_DATE}&autopause=0&speed=600", NOW_WALL)
        until(P.pg, f"Plaza.stats().date === '{RP_DATE}'", tries=80)
        for _ in range(400):
            st = P.ev("(() => { const s = Plaza.stats(); return [s.playing, s.emitted, s.expected]; })()")
            if not st[0]:
                break
            P.pg.clock.run_for(500)
        out["rp_end"] = st
        out["errs"] += P.errs
        P.close()
    finally:
        srv.shutdown()
    return out


def stroll_judge(m: dict) -> dict:
    """판정 이름 → (통과, 설명)"""
    R = {}
    a, b = m["now"]
    R["S1 지금: 같은 자료·같은 시각 두 번 = 같은 산책, 비어 있지 않음"] = (a["s"] == b["s"] and len(a["s"]) > 0 and a["s2"] == b["s2"],
                                                         f"{len(a['s'])}명 {[(x[1], x[2] or (x[3] or '')[-4:]) for x in a['s']]} · 다음 칸 {len(a['s2'])}명")
    same_rp = all(m["replay"][0][h]["s"] == m["replay"][1][h]["s"] for h in RP_TIMES)
    n_rp = sum(len(m["replay"][0][h]["s"]) for h in RP_TIMES)
    R["S1 리플레이: 같은 시각 두 번 = 같은 산책, 여섯 시각 합 1명 이상"] = (same_rp and n_rp > 0, f"시각별 {[len(m['replay'][0][h]['s']) for h in RP_TIMES]}")
    rows = replay_rows(RP_DATE)
    bad = stroll_bad(a["fig"], None)
    for h in RP_TIMES:
        bad += [f"{h} {x}" for x in stroll_bad(m["replay"][0][h]["fig"], rows)]
    n_bench = sum(1 for h in RP_TIMES for s in m["replay"][0][h]["fig"]["st"].values() if s.get("zone") == "bench")
    R["S2 산책은 벤치 자리·벤치/쉬기 이웃·말풍선 이웃·벤치 짝이 아니고 마지막 행에서 20분 지남"] = (not bad and n_bench > 0, f"어김 {bad[:4]} · 잰 시각들의 벤치 이웃 {n_bench}")
    R["S3 지금: 산책 켬 말풍선 수 = 연출 끔 말풍선 수"] = (a["fig"]["bubbles"] == m["now_off"]["fig"]["bubbles"], f"{a['fig']['bubbles']} / {m['now_off']['fig']['bubbles']}")
    e = m["rp_end"]
    R["S3 리플레이 하루 끝까지(연출 켬): 말풍선 수 = 파일 counts"] = (e[0] is False and e[1] == e[2], f"재생 {e[0]} · {e[1]}/{e[2]}")
    R["S4 연출 끔 → 산책 0"] = (m["now_off"]["s0"] == [] and m["now_off"]["s"] == [], str(m["now_off"]["s"])[:80])
    R["S4 밤(23:30 KST) → 산책 0"] = (m["night"] == [], str(m["night"])[:80])
    R["산책: 페이지 오류 0"] = (not m["errs"], m["errs"][:2])
    return R


STROLL_MUTANTS = {
    "무작위(Math.random)": ([("const R = rng(`${f.id}~stroll~${slot}`), r = R();", "const R = Math.random, r = R();")], "S1 지금: 같은 자료·같은 시각 두 번 = 같은 산책, 비어 있지 않음"),
    "벤치 이웃도 산책": ([('!f.dim && !f.rest && f.zone !== "bench" && f.zone !== "arch"', 'f.zone !== "arch"')],
                     "S2 산책은 벤치 자리·벤치/쉬기 이웃·말풍선 이웃·벤치 짝이 아니고 마지막 행에서 20분 지남"),
    "연출 끔에도 산책": ([("const H = S.motion && !isNight(t) ?", "const H = !isNight(t) ?")], "S4 연출 끔 → 산책 0"),
    "밤에도 산책": ([("const H = S.motion && !isNight(t) ?", "const H = S.motion ?")], "S4 밤(23:30 KST) → 산책 0"),
}


# ───────────────────────── 산책: 하루 훑기 (S5·S6) ─────────────────────────
# 입체는 도착하면 이름표·말풍선·팻말 자리를 다시 고른다. 막 걸음을 뗀 순간의 글자를 갈 자리에 옮겨 놓고 재면 화면에 없는 겹침이 나와, 도착시킨 화면을 잰다(기준 0 은 그대로)
DAY_JS = """() => { if (Plaza.land) Plaza.land(); const st = Plaza.stats(), g = document.getElementById('pzStage'), k = g.getBoundingClientRect().width / g.offsetWidth, rel = {};
  for (const el of document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')) {
    const r = el.getBoundingClientRect(), cx = r.left + r.width / 2, R = (e) => { const q = e.getBoundingClientRect(); return [(q.left - cx) / k, (q.top - r.bottom) / k, (q.right - cx) / k, (q.bottom - r.bottom) / k]; };
    rel[el.dataset.id] = {tags: [...el.querySelectorAll('.pz-tag, .pz-sub, .pz-owe')].filter((e) => e.getBoundingClientRect().width > 0 && getComputedStyle(e).visibility !== 'hidden').map(R), bub: [...el.querySelectorAll('.pz-bubble, .pz-typetag')].map(R), face: el.querySelector('.pz-body').classList.contains('pz-face')}; }
  const a0 = document.querySelector('#pzFigures .pz-agent:not([hidden])'), r0 = a0 && a0.getBoundingClientRect(), ox = a0 ? r0.left + r0.width / 2 - parseFloat(a0.style.left) * k : 0, oy = a0 ? r0.bottom - parseFloat(a0.style.top) * k : 0;
  const Wd = (e) => { const q = e.getBoundingClientRect(); return [(q.left - ox) / k, (q.top - oy) / k, (q.right - ox) / k, (q.bottom - oy) / k]; };
  const signs = [...document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-place')].filter((e) => !e.querySelector('img') && e.tagName !== 'IMG' && getComputedStyle(e).visibility !== 'hidden').map((e) => ({k: e.dataset.zone || e.dataset.place, box: Wd(e)}));
  const props = [...document.querySelectorAll('#pzThings .pz-thing')].map((e) => ({k: e.dataset.zone || e.dataset.place || '', box: Wd(e)}));
  return {signs, props, stands: st.stands.filter((s) => !s.crowd), rel, strolls: st.strolls, wants: st.strollWants, st: Object.fromEntries(st.idleStages.map((x) => [x.id, x])), t: st.mode === 'replay' ? st.t : Date.now(), mode: st.mode}; }"""
# 칸을 빨리 넘기면 1분마다 새로 읽는 요청과 다시 그리는 그림이 이 기기의 임시 포트를 다 쓴다.
# 자료는 한 번 받은 응답을 페이지 안에서 다시 쓰고, 그림은 1px 로 대신한다(상자는 키로 셈하니 그림 크기를 안 쓴다)
CACHE_JS = """() => { const real = window.fetch.bind(window), m = new Map(); window.fetch = async (u, o) => { const k = String(u);
  if (!m.has(k)) m.set(k, real(u, o).then(async (r) => [await r.text(), r.status, r.headers.get('content-type') || '']));
  const [t, st, ct] = await m.get(k); return new Response(t, {status: st, headers: {'content-type': ct}}); }; }"""
DOT = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360606060000000050001a5f645400000000049454e44ae426082")


def day_quiet_net(P):
    P.ev(CACHE_JS)
    P.ctx.route("**/img/**", lambda r: r.fulfill(status=200, content_type="image/png", body=DOT))


def day_snapshot(snap: dict):
    """하루 훑기용 「지금」: 깨어 있는 이웃의 마지막 행을 06:30 으로(07시부터 산책), 둘은 말풍선을 남기고,
    모두가 한 이웃(호두, 카페 뒤쪽 자리)과 가장 친하게(같은 짝에 몰림), 둘은 벤치 이웃과 더 친하게, 둘은 리플레이 날 뒤에 생긴 선으로 가장 친하게"""
    P = snap["plaza"]
    awake = [r for r in P["residents"] if not r.get("dim") and r.get("zone") not in ("bench", "arch")]
    bench = [r["id"] for r in P["residents"] if r.get("zone") == "bench"]
    for i, r in enumerate(awake):
        r["last_action"] = {"kind": "post_created", "at": f"{snap['generated'][:10]}T06:30:00+09:00", "event_id": "ev_quiet"}
        if i not in (1, 4):
            r["bubble"] = None
    hub = next(r["id"] for r in awake if r["nickname"] == "호두")
    # 호두를 카페 셋째 자리(카페 그림 뒤쪽)에: 곁으로 가는 이웃이 소품을 안 피하면 카페 뒤에 숨는다. 그 앞 두 자리는 다른 둘이 채운다
    P["residents"].sort(key=lambda r: r["id"] == hub)
    for r in [r for r in awake if r["id"] != hub][2:4] + [r for r in awake if r["id"] == hub]:
        r["zone"] = "cafe"
    ids = [r["id"] for r in awake if r["id"] != hub]

    def edge(a, b, w, first):
        return {"from": a, "to": b, "weight": w, "types": {"reaction": w}, "dim": False, "first_at": first, "last_at": first}
    P["sociogram"]["edges"] = [edge(a, hub, 6, "2026-09-20T10:00:00+09:00") for a in ids] \
        + [edge(a, b, 9, "2026-09-20T11:00:00+09:00") for a in ids[:2] for b in bench] \
        + [edge(ids[-1], ids[-2], 40, "2026-09-25T11:00:00+09:00")]


def props_snapshot(snap: dict):
    """소품 피하기 자 검사용: 모두의 짝인 호두를 게시판 둘째 자리(567, 486, 분수대 왼쪽 뒤)에, 첫 자리는 다른 하나, 둘레(종·분수·게시판)의 나머지는 노점으로.
    곁자리(623~655, 496)가 분수대 그림 뒤라 소품을 안 피하면 숨는다(12-24: 앞 자료의 카페 뒤쪽은 자리 배정이 시설을 비켜 가며 전제가 깨져 이 변이를 못 잡았다)"""
    day_snapshot(snap)
    awake = [r for r in snap["plaza"]["residents"] if not r.get("dim") and r.get("zone") not in ("bench", "arch")]
    for r in awake:
        if r["zone"] in ("bell", "fountain", "board"):
            r["zone"] = "market"
    hub = next(r for r in awake if r["nickname"] == "호두")      # 목록 맨 끝(day_snapshot 이 옮겨 둠)이라 앞사람이 첫 자리
    next(r for r in awake if r is not hub)["zone"] = hub["zone"] = "board"


def day_boxes(s: dict, rel: dict):
    x, y = s["at"]
    if STAGE == "iso":   # 직교 투영: 키가 같고 발끝이 자리에 닿는다. 몸 폭은 키의 0.7(앞 판의 0.53 보다 넓게 본다)
        h = 84 if dist_of(x) == "center" else 93
        return (x - .35 * h, y - h, x + .35 * h, y), [(x + a, y + b, x + c, y + d) for a, b, c, d in rel["tags"]]
    h = round(0.105 * y + 22)                                  # plaza.js heightAt
    foot = y + min(t[1] for t in rel["tags"])                  # 이름표 줄 위 = 몸 발끝
    w = h * (1.07 if rel["face"] else 0.753) * 0.7             # 그림 폭의 가운데 70%
    return (x - w / 2, foot - h, x + w / 2, foot), [(x + a, y + b, x + c, y + d) for a, b, c, d in rel["tags"]]


def day_pairs(m: dict) -> list:
    """[(종류, 이웃, 이웃, 산책하는 이웃이 끼었나)…] 종류 = 같은 자리·몸·이름표·몸이 이름표를"""
    def hit(a, b):
        return a[0] < b[2] - 0.5 and b[0] < a[2] - 0.5 and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5
    at = {s["id"]: s for s in m["stands"] if s["id"] in m["rel"]}
    B = {i: day_boxes(s, m["rel"][i]) for i, s in at.items()}
    out = []
    for a, b in itertools.combinations(sorted(B), 2):
        (ba, ta), (bb, tb), go = B[a], B[b], bool(at[a]["stroll"] or at[b]["stroll"])
        if abs(at[a]["at"][0] - at[b]["at"][0]) + abs(at[a]["at"][1] - at[b]["at"][1]) < 1:
            out.append(("같은 자리", a, b, go))
        if hit(ba, bb):
            out.append(("몸", a, b, go))
        if any(hit(p, q) for p in ta for q in tb):
            out.append(("이름표", a, b, go))
        if any(hit(ba, q) for q in tb) or any(hit(bb, q) for q in ta):
            out.append(("몸이 이름표를", a, b, go))
    return out


def day_hidden(m: dict, only=lambda s: s["stroll"]) -> list:
    """산책하는(또는 only 로 고른) 이웃이 가려지거나 가리는 것: 남의 말풍선(「지금」만), 구역·장소 이름표, 앞에 선 소품. [(종류, 이웃, 무엇)…]"""
    def hit(a, b, e=0.5):
        return a[0] < b[2] - e and b[0] < a[2] - e and a[1] < b[3] - e and b[1] < a[3] - e
    out, at = [], {s["id"]: s for s in m["stands"] if s["id"] in m["rel"]}
    for i, s in at.items():
        if not only(s):
            continue
        body, tags = day_boxes(s, m["rel"][i])
        mine = [body, *tags]
        for j, o in at.items():
            if j == i or m["mode"] == "replay":
                continue
            x, y = o["at"]
            if any(hit([x + a, y + b, x + c, y + d], q) for a, b, c, d in m["rel"][j]["bub"] for q in mine):
                out.append(("말풍선에", i, j))
        out += [("이름표에", i, g["k"]) for g in m["signs"] if any(hit(g["box"], q) for q in mine)]
        if STAGE == "iso":   # 물건을 가리거나 물건 뒤로 숨지 않는 칸은 마스크로 미리 골라 두었다(iso_stage M2 가 그 칸 전부를 잰다): 그 칸들 안에만 서는지 본다
            d = dist_of(s["at"][0])
            ok = [p for ps in SEATS[d]["slots"].values() for p in ps] + SEATS[d]["free"] + [q[:2] for q in SEATS[d]["roam"]]
            out += [("소품에", i, "고른 칸 밖")] if not any(abs(p[0] + X0[d] - s["at"][0]) + abs(p[1] - s["at"][1]) < 1.5 for p in ok) else []
        else:
            out += [("소품에", i, p["k"]) for p in m["props"] if p["box"][3] >= s["at"][1] and hit(p["box"], body)]
    return out


def day_hidden_bad(ms: list) -> list:
    return [f"{k} 가림: 칸 {i} {a[-4:]} ↔ {b[-4:]}" for i, m in enumerate(ms) for k, a, b in day_hidden(m)]


def day_sweep(browser, site: Path, now_date: str | None, rp_dates: list) -> dict:
    """칸마다 한 표본: 「지금」 07:00~23:00 2분 칸 480개, 리플레이 07:10~22:50 20분 칸 48개 × 날"""
    url, srv = serve(site)
    out = {"now": [], "rp": [], "errs": []}
    try:
        if now_date:
            P = Page(browser, url + "/?mode=now&motion=1", dt.datetime.fromisoformat(f"{now_date}T07:00:01+09:00"))
            until(P.pg, "Plaza.stats().strollReady", tries=100)
            day_quiet_net(P)
            for i in range(480):
                if i:
                    P.pg.clock.fast_forward(120000)
                P.pg.clock.run_for(64)
                out["now"].append(P.ev(DAY_JS))
            out["errs"] += P.errs
            P.close()
        for d in rp_dates:
            P = Page(browser, url + f"/?view=plaza&motion=1&date={d}&autopause=0&speed=1", NOW_WALL if not now_date else dt.datetime.fromisoformat(f"{now_date}T06:59:00+09:00"))
            until(P.pg, f"Plaza.stats().date === '{d}' && Plaza.stats().expected != null", tries=100)
            day_quiet_net(P)
            P.ev("document.querySelector('[data-rp=play]').click()")
            for i in range(48):
                P.ev(f"Plaza.seek('{d}T{7 + i // 3:02d}:{i % 3 * 20 + 10:02d}:00+09:00')")
                P.pg.clock.run_for(200)
                if i == 0:
                    until(P.pg, "Plaza.stats().strollReady", tries=80)
                P.pg.clock.run_for(100)
                out["rp"].append(P.ev(DAY_JS))
            out["errs"] += P.errs
            P.close()
    finally:
        srv.shutdown()
    return out


def day_count(ms: list) -> dict:
    n = {}
    for m in ms:
        for k, *_ in day_pairs(m):
            n[k] = n.get(k, 0) + 1
    return n


def day_overlap_bad(ms: list, base: list) -> list:
    """S5 어김: 같은 자리, 산책하는 이웃이 낀 겹침, 산책 없는 사본보다 늘어난 칸"""
    bad = []
    for i, (m, b) in enumerate(zip(ms, base)):
        ps = day_pairs(m)
        bad += [f"칸 {i} {k} {x[-4:]}·{y[-4:]}" for k, x, y, go in ps if k == "같은 자리" or go]
        if len(ps) > len(day_pairs(b)):
            bad.append(f"칸 {i} 겹친 쌍 {len(day_pairs(b))}→{len(ps)}")
    return bad + ([f"칸 수 {len(ms)}/{len(base)}"] if len(ms) != len(base) else [])


def day_rule_bad(ms: list, edges: list) -> list:
    """S6 어김. 자리를 얻어 간 것만이 아니라 고른 것(wants) 전부를 본다: 피하기가 막아 줘서 규칙이 빠진 게 안 보이는 일이 없게"""
    bad = []
    for i, m in enumerate(ms):
        at = {s["id"]: s for s in m["stands"]}
        for s in m["wants"]:
            me, st = at.get(s["id"], {}), m["st"].get(s["id"], {})
            if me.get("bubble"):
                bad.append(f"말풍선 이웃 산책: 칸 {i} {s['id'][-4:]}")
            if st.get("zone") in ("bench", "arch") or st.get("stage"):
                bad.append(f"벤치 이웃 산책: 칸 {i} {s['id'][-4:]}")
            if s["with"]:
                o = m["st"].get(s["with"], {})
                if o.get("zone") == "bench" or o.get("stage"):
                    bad.append(f"벤치 짝 곁으로: 칸 {i} {s['id'][-4:]}→{s['with'][-4:]}")
                w = sum(e["weight"] for e in edges if {e["from"], e["to"]} == {s["id"], s["with"]}
                        and (m["mode"] != "replay" or not e.get("first_at") or dt.datetime.fromisoformat(e["first_at"]).timestamp() * 1000 <= m["t"]))
                if w < 3:
                    bad.append(f"아직 없는 짝 관계: 칸 {i} {s['id'][-4:]}→{s['with'][-4:]} 무게 {w}")
    return bad


ISO_DAY_MUTANTS = {
    "피하기 끔(입체)": ([("&& !others.some((o) => o.some((b) => mine.some((m) => overlap(m, b, STROLL_GAP))));   // 바닥", ";   // 바닥")], "now", "S5"),
    "말풍선 이웃도 산책": ([("f.shown && !f.crowd && !f.bubble && !f.typeTag", "f.shown && !f.crowd && !f.typeTag")], "now", "말풍선 이웃 산책"),
}
NO_STROLL = [("const H = S.motion && !isNight(t) ?", "const H = false ?")]
DAY_MUTANTS = {
    "말풍선 피하기 끔": ([('bub = kind === "now";', "bub = false;")], "now", "말풍선에 가림"),
    "소품 피하기 끔": ([("if (STROLL_PROPS.some(", "if (false && STROLL_PROPS.some(")], "now", "소품에 가림"),
    "구역·장소 이름표 피하기 끔": ([("if (STROLL_SIGNS.some(", "if (false && STROLL_SIGNS.some(")], "now", "이름표에 가림"),
    "피하기 끔": ([("    return !others.some((o) =>", "    return true || !others.some((o) =>")], "now", "S5"),
    "말풍선 이웃도 산책": ([("f.shown && !f.crowd && !f.bubble && !f.typeTag", "f.shown && !f.crowd && !f.typeTag")], "now", "말풍선 이웃 산책"),
    "벤치 짝 곁으로 산책": ([('!byId.get(o).crowd && byId.get(o).zone !== "bench" && !byId.get(o).dim && !byId.get(o).rest', "!byId.get(o).crowd")], "both", "벤치 짝 곁으로"),
    "리플레이가 미래의 짝 관계를 씀": ([('strollTies(kind === "replay" ? t : NaN)', "strollTies(NaN)")], "rp", "아직 없는 짝 관계"),
}


def day_checks(C, browser, work: Path, real: Path | None) -> None:
    global DATA
    date = NOW_WALL.strftime("%Y-%m-%d")

    def group(G, mk, now_date, rp_dates):
        site = mk("day", ())
        edges = json.loads((site / "public" / "snapshot.json").read_text(encoding="utf-8"))["plaza"]["sociogram"]["edges"]
        a, b = day_sweep(browser, site, now_date, rp_dates), day_sweep(browser, mk("day_still", NO_STROLL), now_date, rp_dates)
        for key, name in (("now", "지금 480칸"), ("rp", f"리플레이 {len(rp_dates)}일 {len(a['rp'])}칸")):
            bad, n = day_overlap_bad(a[key], b[key]), sum(len(m["strolls"]) for m in a[key])
            mates = sum(1 for m in a[key] for s in m["strolls"] if s["kind"] == "mate")
            C.check(G, f"S5 {name}: 같은 자리 0, 산책하는 이웃이 낀 겹침 0, 겹친 쌍이 산책 없는 판보다 안 늘어남", not bad and n > 0,
                    (f"어김 {len(bad)} {bad[:3]} · " if bad else "") + f"산책 {n}번(짝 곁 {mates}) · 산책 없는 판 {day_count(b[key])} → {day_count(a[key])}")
        bad = day_hidden_bad(a["now"] + a["rp"])
        C.check(G, "S7 모든 칸: 산책하는 이웃이 남의 말풍선(지금)·구역/장소 이름표에 가리거나 소품 뒤에 숨은 것 0", not bad and all(m["signs"] and m["props"] for m in a["now"] + a["rp"]),
                bad[:3] or f"이름표 {len(a['now'][0]['signs'])}·소품 {len(a['now'][0]['props'])}, 말풍선 뜬 칸 {sum(any(r['bub'] for r in m['rel'].values()) for m in a['now'])}")
        bad = day_rule_bad(a["now"] + a["rp"], edges)
        C.check(G, "S6 모든 칸: 말풍선·벤치 이웃 산책 0, 벤치 짝 곁 0, 아직 없는 짝 관계 0", not bad, bad[:3])
        C.check(G, "하루 훑기: 페이지 오류 0", not a["errs"] and not b["errs"], (a["errs"] + b["errs"])[:2])
        return b, edges

    def mk(name, sub, snap_fn=day_snapshot):
        site = make_site(work, name, js_sub=sub, snap_fn=snap_fn)
        bench_haunts(site)
        return site
    base, edges = group("산책 (하루 훑기)", mk, date, [RP_DATE])
    for i, (name, (sub, mode, want)) in enumerate((ISO_DAY_MUTANTS if STAGE == "iso" else DAY_MUTANTS).items()):
        if want == "소품에 가림":
            ok_, m = (day_sweep(browser, mk(f"day_m{i}_{len(x)}", x, props_snapshot), date, []) for x in ((), sub))
            bad0, bad = ([x for x in day_hidden_bad(q["now"]) if x.startswith(want)] for q in (ok_, m))
            C.check("산책 (하루 훑기 자 검사)", f"{name} 사본 → 판정 틀림(같은 자료의 지금 판은 0)", not bad0 and bool(bad), f"지금 판 {len(bad0)} · 사본 {len(bad)} {bad[:2]}")
            continue
        m = day_sweep(browser, mk(f"day_m{i}", sub), date if mode != "rp" else None, [] if mode == "now" else [RP_DATE])
        bad = day_overlap_bad(m["now"], base["now"]) if want == "S5" else [x for x in day_rule_bad(m["now"] + m["rp"], edges) + day_hidden_bad(m["now"] + m["rp"]) if x.startswith(want)]
        C.check("산책 (하루 훑기 자 검사)", f"{name} 사본 → 판정 틀림", bool(bad), f"어김 {len(bad)} {bad[:2]}")
    if real:
        keep, DATA = DATA, real
        try:
            day = json.loads((real / "snapshot.json").read_text(encoding="utf-8"))["generated"][:10]
            days = sorted(p.stem for p in (real / "replay").glob("2*.json") if p.stem < day)[7:]   # 앞 7일은 즐겨 찾던 곳 재료
            b, _ = group(f"산책 (실제 자료 {day})", lambda n, sub: make_site(work, f"real_{n}", js_sub=sub), day, days)
            m = day_sweep(browser, make_site(work, "real_m", js_sub=DAY_MUTANTS["피하기 끔"][0]), day, [])
            bad = day_overlap_bad(m["now"], b["now"])
            C.check(f"산책 (실제 자료 {day})", "피하기 끔 사본 → S5 판정 틀림", bool(bad), f"어김 {len(bad)} · {day_count(m['now'])}")
        finally:
            DATA = keep


# ───────────────────────── 자리 붐빔 (12-24) ─────────────────────────
BOARD = "board: [[457, 465], [567, 486], [457, 574], [457, 691], [360, 712], [360, 595], [353, 486]],"
OLD_BOARD = (BOARD, "board: [[440, 500], [495, 505], [550, 505], [470, 548], [525, 550], [580, 545]],")
# 12-24 첫 시안: 간격 86 격자 아홉. 겹침은 0 이지만 왼쪽 두 칸(285·199)이 이젤 칠판 점선을 가렸다(실제 자료 「지금」 480칸 중 342칸)
GRID9 = (BOARD, "board: [[457, 486], [543, 486], [371, 486], [457, 595], [285, 486], [371, 595], [199, 486], [457, 712], [371, 712]],")
LEAD_BOX = (200, 251, 203, 534)   # 이젤 이름표 위 끝(534)에서 질문 카드(아래 모서리 244)로 오르는 점선. 세계 좌표를 여기 따로 적는다
ISO_RING = [("const p = s.find((q) => slotFree(f, q, placed));", "const p = [s[0][0] + (k - 1) * 30, s[0][1] + (k - 1) * 8];")]
RING = ("if (p) stand(f, p); else rest.push([f, s, last]);", "stand(f, last);")
CROWD_ZONES = ("board", "fountain", "cafe", "market", "stage", "stele", "spring", "bell", "arch")


# 12-27 부터 방금 온 이웃이 한 동네에 아홉을 넘으면 다른 동네로 넘긴다(6.9). 붐빈 자리와 길을 재는 판정은 나누기를 끈 사본으로 가장 붐빈 모양을 그대로 만든다: 마흔 명이면 규칙대로도 중앙에 열여섯이 선다
PACK = [("ROAM_HOLD_MS = 3 * 3600e3", "ROAM_HOLD_MS = 1e15"), ("ROAM_FULL = 9;", "ROAM_FULL = 99;")]


def crowd_snapshot(zone: str, n: int):
    """깨어 있는 이웃부터 n 명을 한 구역에, 나머지는 벤치에"""
    def fn(snap):
        rs = sorted(snap["plaza"]["residents"], key=lambda r: bool(r.get("dim")))
        for i, r in enumerate(rs):
            r.update(bubble=None, zone=zone if i < n else "bench", last_action={"kind": "post_created", "at": snap["generated"], "event_id": "ev_quiet"})
            if i < n:
                r["dim"] = False
    return fn


def on_lead(s: dict, rel: dict) -> bool:
    """몸(서성이기 가로 ±22·세로 ±7 포함)이나 이름표가 이젤 점선에 걸치나"""
    body, tags = day_boxes(s, rel)
    if STAGE == "iso":   # 입체는 질문 카드가 이젤 앞 왼쪽 아래 풀밭에 있다: 그 네모에 아무도 안 선다
        a = (14, 576, 484, 756)
        return dist_of(s["at"][0]) == "center" and any(b[0] < a[2] and b[2] > a[0] and b[1] < a[3] and b[3] > a[1] for b in [body, *tags])
    a = LEAD_BOX
    return any(b[0] < a[2] and b[2] > a[0] and b[1] < a[3] and b[3] > a[1] for b in [(body[0] - 22, body[1] - 7, body[2] + 22, body[3] + 7), *tags])


def crowd_run(browser, work: Path, zones, ns, sub=()) -> dict:
    """(구역, 수) → {n, pairs(그 구역 이웃이 낀 겹친 쌍 종류별), off(자리표 밖에 선 이웃), hid(그 이웃이 이름표·소품에 가린 것), lead(이젤 점선을 가린 이웃)}"""
    out = {}
    for z in zones:
        for n in ns:
            site = make_site(work, "crowd", js_sub=[*sub, *PACK], snap_fn=crowd_snapshot(z, n))
            url, srv = serve(site)
            try:
                P = Page(browser, url + "/?mode=now&motion=0", NOW_WALL, motion=False)
                until(P.pg, "Plaza.stats().stands.length > 0", tries=100)
                P.run(400)
                m, slots = P.ev(DAY_JS), P.ev("Plaza.stats().slots")
                at = {s["id"]: s for s in m["stands"]}
                k = {}
                for kind, a, b, _ in day_pairs(m):
                    if z in (at[a]["zone"], at[b]["zone"]):
                        k[kind] = k.get(kind, 0) + 1
                off = {i for i, s in at.items() if s["zone"] == z and s["at"] not in slots[z]}
                out[z, n] = {"n": sum(s["zone"] == z for s in at.values()), "pairs": k, "off": len(off),
                             "lead": [i[-4:] for i, s in at.items() if s["zone"] == z and i in m["rel"] and on_lead(s, m["rel"][i])],
                             "hid": [x for x in day_hidden(m, lambda s: s["id"] in off) if x[0] != "말풍선에"], "errs": P.errs}
                P.close()
            finally:
                srv.shutdown()
    return out


FAR_REACH = [("- BUBBLE_TAIL + heightAt(f.target[1], f.target[0]) * BUBBLE_HEAD;", "+ 400;")]
OFF_OK = [(" && out(dx) <= out(0))", ")")]
RECOMPUTE = [("if (!b || b.at === key) continue;", "if (!b) continue;")]
TAIL_MID = [("left: clamp(16px, calc(50% - var(--bx, 0px)), calc(100% - 16px))", "left: 50%")]
SIGN_BLIND = [("!dx || !signs(dx)", "true")]
LEAD_WIDE = [("b === DQ_LEAD_BOX ? [mine, wide] : [mine]", "b === DQ_LEAD_BOX ? [wide] : [mine]")]
NO_SHIFT = [('if (S.mode === "now") bubbleShifts(list);', "")]


def talk_snapshot(zone: str, n: int, off: int = 0):
    """crowd_snapshot 에 더해, 그 구역 이웃 모두가 말풍선을 띄운다(시험 자료 마지막 날의 말풍선 행을 돌려 쓴다)"""
    rows = [e for e in json.loads(sorted((DATA / "replay").glob("2*.json"))[-1].read_text(encoding="utf-8"))["events"] if e.get("bubble") and str(e.get("actor", "")).startswith("ag_")]
    base = crowd_snapshot(zone, n)

    def fn(snap):
        base(snap)
        day = snap["generated"][:10]   # 칠판 질문이 걸려 있어야 이젤 점선이 그려진다
        snap["plaza"]["daily_question"] = {"date": day, "today": {"id": "th_dq", "question": "올해 가장 자주 들은 노래 한 곡을 고른다면 무엇인가요?", "source": None, "date": day, "asked_at": day + "T00:10:00+09:00",
                                                                  "closes_at": day + "T23:59:59+09:00", "answer_count": 0, "answers": []}, "recent": []}
        for i, r in enumerate([r for r in snap["plaza"]["residents"] if r["zone"] == zone][:n]):
            e = rows[(i * 7 + off) % len(rows)]
            r.update(bubble={"icon": e["bubble"], "event_id": e["id"]}, dim=False)
    return fn


def bubble_over(m: dict) -> list:
    """[(말하는 이웃, 이름표가 덮인 이웃)…]. 상자는 DOM 에서 잰 것"""
    def hit(a, b):
        return a[0] < b[2] - 0.5 and b[0] < a[2] - 0.5 and a[1] < b[3] - 0.5 and b[1] < a[3] - 0.5
    at = {s["id"]: s["at"] for s in m["stands"] if s["id"] in m["rel"]}
    W = {i: {k: [(x + a, y + b, x + c, y + d) for a, b, c, d in m["rel"][i][k]] for k in ("tags", "bub")} for i, (x, y) in at.items()}
    return [(i, j) for i in at for j in at if i != j and any(hit(b, t) for b in W[i]["bub"] for t in W[j]["tags"])]


SIGN_HIT_JS = """() => { const out = [], R = (e) => e.getBoundingClientRect(), on = (a, b) => a.width > 0 && b.width > 0 && a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  for (const f of document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')) { const b = f.querySelector('.pz-bubble'); if (!b || !b.offsetParent) continue;
    for (const s of document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-place, #pzThings .pz-qlead')) { if (!s.offsetParent) continue;
      const r = R(s), line = s.classList.contains('pz-qlead');   // 점선은 왼쪽 세로 선만
      const q = line ? {left: r.left, right: r.left + 3, top: r.top, bottom: r.bottom, width: 3} : r, m = R(b);
      if (on(m, q)) out.push([f.dataset.id, line ? 'lead' : (s.dataset.place || s.dataset.zone || s.textContent.trim().slice(0, 8)), Math.round(Math.min(m.right, q.right) - Math.max(m.left, q.left))]); } }
  return out; }"""


HEAD_HALF = 0.3   # 머리 반폭 / 키. 그림 30장에서 잰 머리 반폭(좁은 쪽)은 0.26~0.31 이고 화면은 0.25 까지만 민다
# 말풍선마다 [이웃, 꼬리 끝이 이웃 가운데에서 벗어난 거리(세계 px), 키(세계 px), 무대 밖으로 나간 폭(화면 px)]. 꼬리는 ::after 의 실제 left 로 잰다
TAIL_JS = """() => { const g = document.getElementById('pzStage'), k = g.getBoundingClientRect().width / g.offsetWidth, w = document.getElementById('pzWrap').getBoundingClientRect(), out = [];
  for (const f of document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')) { const b = f.querySelector('.pz-bubble'); if (!b || !b.offsetParent) continue;
    const r = b.getBoundingClientRect(), a = f.getBoundingClientRect(), q = r.width / b.offsetWidth, c = getComputedStyle(b, '::after');
    if (r.right < w.left || r.left > w.right) continue;
    const tail = r.left + ((parseFloat(c.left) || 0) + (parseFloat(getComputedStyle(b).borderLeftWidth) || 0)) * q;
    out.push([f.dataset.id, (tail - (a.left + a.width / 2)) / k, f.querySelector('.pz-body').offsetHeight, Math.max(0, w.left - r.left, r.right - w.right)]); }
  return out; }"""


def tail_off(rows: list) -> list:
    return [(i[-4:], round(t), round(h)) for i, t, h, _ in rows if abs(t) > h * HEAD_HALF]


def off_more(a: dict, b: dict) -> list:
    """가운데에 둔 사본(b)보다 무대 밖으로 더 나간 말풍선 [(판, 이웃, b 폭, a 폭)…]"""
    out = []
    for k in a:
        was = {i: o for i, _, _, o in b[k]["tail"]}
        out += [(f"{k[0]} {k[1]}명", i[-4:], round(was.get(i, 0)), round(o)) for i, _, _, o in a[k]["tail"] if o > was.get(i, 0) + 1]
    return out


TALK_SCENES = [(z, n, 0) for z in ("board", "bench", "market", "stage", "stele") for n in (3, 6, 9)]
# 가운데에 두면 이젤 점선에 안 닿고 밀면 새로 가리는 말풍선이 있는 판(12-25: 위 열다섯 판에는 없어서 자 검사가 못 잡았다)
LEAD_SCENE = [("board", 11, 5)]


def talk_run(browser, work: Path, sub=(), css=(), scenes=TALK_SCENES) -> dict:
    """(구역, 수) → {over: 덮은 쌍, signs: (이웃, 구역·장소 이름표나 이젤 점선) → 가린 폭(화면 px), bub: 이웃 → 말풍선 상자(제 발끝 기준), errs}"""
    out = {}
    for z, n, off in scenes:
        url, srv = serve(css_sub(make_site(work, "talk", js_sub=[*sub, *PACK], snap_fn=talk_snapshot(z, n, off)), css))
        try:
            P = Page(browser, url + "/?mode=now&motion=0", NOW_WALL, motion=False)
            until(P.pg, "Plaza.stats().stands.length > 0", tries=100)
            P.run(400)
            m = P.ev(DAY_JS)
            out[z, n] = {"tail": P.ev(TAIL_JS), "over": bubble_over(m), "signs": {(i, k): w for i, k, w in P.ev(SIGN_HIT_JS)}, "bub": {i: r["bub"] for i, r in m["rel"].items() if r["bub"]}, "errs": P.errs}
            P.close()
        finally:
            srv.shutdown()
    return out


def talk_bad(a: dict, b: dict) -> list:
    """C5 어김. a = 지금 판, b = 말풍선을 늘 가운데 두는 사본(같은 자리)"""
    n = {k: (len(b[k]["over"]), len(a[k]["over"])) for k in a}
    bad = [f"{k[0]} {k[1]}명 늘어남 {v}" for k, v in n.items() if v[1] > v[0]]
    if sum(v[1] for v in n.values()) > sum(v[0] for v in n.values()) * 0.9:   # 12-25: 꼬리를 머리 폭 안에 묶어 덜 민다(56→45). 앞 기준(절반 아래)은 꼬리가 이웃을 떠나야 됐다
        bad.append(f"합 {sum(v[0] for v in n.values())}→{sum(v[1] for v in n.values())}")
    return bad


# 시험 사본에만: 화면이 정한 밀기 값(f.bubble.dx)을 밖에서 읽게 한다
PEEK = [("  window.Plaza = {\n", "  window.__S = S; window.__shifts = bubbleShifts;\n  window.Plaza = {\n")]
# 떠 있는 말풍선 옆에서 이웃이 다 떠나도(말하는 이웃은 그 자리) 민 값은 그대로여야 한다 → [[이웃, 앞, 뒤]…] 민 것만
KEEP_JS = """() => { const L = [...__S.agents.values()].filter((f) => f.shown && f.target), on = L.filter((f) => f.bubble && f.bubble.dx), was = on.map((f) => f.bubble.dx);
  return on.map((f, i) => { __shifts([f]); return [f.id.slice(-4), was[i], f.bubble.dx]; }); }"""


def keep_run(browser, work: Path, sub=()) -> list:
    url, srv = serve(make_site(work, "keep", js_sub=PEEK + list(sub), snap_fn=talk_snapshot("bench", 9)))
    try:
        P = Page(browser, url + "/?mode=now&motion=0", NOW_WALL, motion=False)
        until(P.pg, "Plaza.stats().stands.length > 0", tries=100)
        P.run(400)
        out = P.ev(KEEP_JS)
        P.close()
        return out
    finally:
        srv.shutdown()

STALE_SHIFT = [("      if (b.dx) f.dirty = true;   // 밀어 뒀던", "      // 밀어 뒀던")]
BX_JS = """() => [...__S.agents.values()].filter((f) => f.shown && f.bubble && f.target).map((f) => { const e = f.el.querySelector('.pz-bubble');
  return [f.id.slice(-4), f.bubble.dx || 0, e ? parseFloat(e.style.getPropertyValue('--bx')) || 0 : null, f.bubble.event_id + '@' + f.target.join()]; })"""


def replay_shifts(browser, work: Path, sub=()) -> dict:
    """시험 자료의 모든 날을 60배로 끝까지: 말풍선 표본 수, 밀린 표본 수, 그려진 자리가 정한 값과 다른 표본"""
    out = {"n": 0, "shift": 0, "bad": [], "errs": [], "jump": [], "tail": []}
    url, srv = serve(make_site(work, "rpshift", js_sub=PEEK + list(sub)))
    try:
        for d in sorted(p.stem for p in (DATA / "replay").glob("2*.json")):
            P = Page(browser, url + f"/?view=plaza&motion=1&date={d}&autopause=0&speed=60", NOW_WALL)
            until(P.pg, f"Plaza.stats().date === '{d}' && Plaza.stats().expected != null", tries=80)
            P.ev("Plaza.replay({speed: 60, autopause: false})")
            first = {}
            for _ in range(4000):
                P.pg.clock.run_for(400)
                out["tail"] += [(d, *x) for x in tail_off(P.ev(TAIL_JS))]
                for who, dx, bx, key in P.ev(BX_JS):
                    if first.setdefault((who, key), dx) != dx:   # 같은 말풍선·같은 자리인데 떠 있는 동안 옆으로 움직임
                        out["jump"].append((d, who, first[who, key], dx))
                    out["n"] += 1
                    out["shift"] += dx != 0
                    if bx is None or abs(bx - dx) > 0.6:
                        out["bad"].append((d, who, dx, bx))
                if not P.ev("Plaza.stats().playing"):
                    break
            out["errs"] += P.errs
            P.close()
    finally:
        srv.shutdown()
    return out


def crowd_checks(C, browser, work: Path) -> None:
    G = "자리 붐빔"
    R = crowd_run(browser, work, CROWD_ZONES, (3, 6, 9, 11))
    bad = {k: v["pairs"] for k, v in R.items() if v["pairs"]}
    C.check(G, "C1 구역 아홉 × 3·6·9·11명: 선 이웃끼리 몸·이름표 겹침 0", not bad and all(v["n"] == k[1] for k, v in R.items()), bad or f"{len(R)}판")
    C.check(G, "C2 게시판 여섯 명은 모두 자리표(일곱 칸) 안에 선다", R["board", 6]["off"] <= 1, f"자리표 밖 {R['board', 6]['off']} (운영자 표시 이웃은 아랫줄이 있어 한 칸 비킬 수 있다)")
    if STAGE == "iso":
        C.check(G, "C2 게시판 아홉 명 가운데 일곱 이상이 게시판 자리표(열 칸) 안에 선다(이름이 긴 이웃은 옆 빈 칸으로)", R["board", 9]["off"] <= 2, f"자리표 밖 {R['board', 9]['off']}")
    lead = {k: v["lead"] for k, v in R.items() if v["lead"]}
    C.check(G, "C4 어느 구역이 붐벼도 이젤 칠판 점선을 몸·이름표로 안 가림", not lead, lead)
    hid = {k: v["hid"] for k, v in R.items() if v["hid"]}
    C.check(G, "C3 자리표가 차서 가까운 바닥에 선 이웃은 구역·장소 이름표나 소품에 안 가림", not hid and sum(v["off"] for v in R.values()) > 0, hid or f"자리표 밖 {sum(v['off'] for v in R.values())}명")
    C.check(G, "페이지 오류 0", not any(v["errs"] for v in R.values()), "")
    if STAGE == "iso":
        m = crowd_run(browser, work, ("board",), (6,), ISO_RING)
        C.check("자리 붐빔 (자 검사)", "입체: 겹침을 안 보고 자리표 첫 칸부터 고리로 세우는 사본 → C1 틀림", bool(m["board", 6]["pairs"]), m["board", 6]["pairs"])
        return
    a, b = talk_run(browser, work), talk_run(browser, work, NO_SHIFT)
    n = {f"{z} {k}": f"{len(b[z, k]['over'])}→{len(a[z, k]['over'])}" for z, k in a}
    bad = talk_bad(a, b)
    C.check(G, "C5 모두가 말할 때(다섯 구역 × 3·6·9명) 남의 말풍선이 이름표를 덮은 쌍: 어디서도 안 늘고, 합은 열에 하나 넘게 줄어듦", not bad and not any(v["errs"] for v in a.values()), bad or n)
    moved = [(k, i[-4:]) for k, v in a.items() for i, q in v["bub"].items() if i not in {x for x, _ in b[k]["over"]} and abs(q[0][0] - b[k]["bub"][i][0][0]) > 1]
    C.check(G, "C5 이름표를 안 덮던 말풍선은 가운데 그대로", not moved, moved[:4])
    def new(r, b=b):   # 가운데에 뒀을 때는 안 가리던 것
        d = {f"{z} {k}명": [(i[-4:], q, w) for (i, q), w in r[z, k]["signs"].items() if (i, q) not in b[z, k]["signs"]] for z, k in r}
        return {k: v for k, v in d.items() if v}
    C.check(G, "C5 밀어서 새로 가린 구역·장소 이름표·이젤 칠판 점선 0", not new(a), new(a))
    la, lb, lw, lo = (talk_run(browser, work, s, scenes=LEAD_SCENE) for s in ((), NO_SHIFT, SIGN_BLIND, LEAD_WIDE))
    C.check(G, "C5 게시판 11명: 밀면 이젤 칠판 점선을 새로 가릴 말풍선은 밀지 않는다", not new(la, lb), new(la, lb))
    C.check("자리 붐빔 (자 검사)", "이름표·점선을 안 보고 미는 사본 → C5 틀림", bool(new(lw, lb)), new(lw, lb))
    C.check("자리 붐빔 (자 검사)", "점선을 가장 긴 말풍선으로만 대 보는 사본(12-25 첫 판) → C5 틀림", bool(new(lo, lb)), new(lo, lb))
    far = {f"{k[0]} {k[1]}": tail_off(v["tail"]) for k, v in a.items() if tail_off(v["tail"])}
    slid = sum(abs(q[0][0] - b[k]["bub"][i][0][0]) > 1 for k, v in a.items() for i, q in v["bub"].items())
    C.check(G, "C7 꼬리 끝이 늘 말하는 이웃 머리 폭 안(가운데에서 키의 0.3 안), 민 말풍선이 있음", not far and slid > 0, far or f"민 말풍선 {slid}개")
    C.check(G, "C8 가운데 둘 때보다 무대 밖으로 더 나가는 말풍선 0", not off_more(a, b), off_more(a, b)[:4])
    m = talk_run(browser, work, FAR_REACH)
    C.check("자리 붐빔 (자 검사)", "너무 멀리 미는 사본 → C7 틀림", any(tail_off(v["tail"]) for v in m.values()), sum(len(tail_off(v["tail"])) for v in m.values()))
    m = talk_run(browser, work, (), TAIL_MID)
    C.check("자리 붐빔 (자 검사)", "꼬리를 말풍선 가운데에 고정한 사본 → C7 틀림", any(tail_off(v["tail"]) for v in m.values()), sum(len(tail_off(v["tail"])) for v in m.values()))
    m = talk_run(browser, work, OFF_OK)
    C.check("자리 붐빔 (자 검사)", "무대 밖으로 밀어도 되는 사본 → C8 틀림", bool(off_more(m, b)), off_more(m, b)[:3])
    C.check("자리 붐빔 (자 검사)", "말풍선을 안 미는 사본 → C5 틀림", bool(talk_bad(b, b)), talk_bad(b, b)[:3])
    r, q = replay_shifts(browser, work), replay_shifts(browser, work, STALE_SHIFT)
    C.check(G, "C6 리플레이: 말풍선이 떠 있는 동안(같은 말풍선·같은 자리) 옆으로 움직이지 않고, 꼬리가 머리 폭 안", not r["jump"] and not r["tail"], (r["jump"][:3], r["tail"][:3]))
    k, m = keep_run(browser, work), keep_run(browser, work, RECOMPUTE)
    C.check(G, "C6 떠 있는 말풍선은 옆 이웃이 떠나도 그 자리(한 번 정한 값)", len(k) > 0 and all(x[1] == x[2] for x in k), k)
    C.check("자리 붐빔 (자 검사)", "매번 다시 계산하는 사본 → C6 「한 번 정한 값」 틀림", any(x[1] != x[2] for x in m), m)
    C.check(G, "C6 리플레이(시험 자료 모든 날): 민 말풍선이 있고, 그려진 자리 = 정한 자리(말하는 이웃이 자리를 옮기면 가운데로도 돌아온다)", r["shift"] > 0 and not r["bad"] and not r["errs"], r["bad"][:4] or f"표본 {r['n']}, 밀린 {r['shift']}")
    C.check("자리 붐빔 (자 검사)", "가운데로 돌아갈 때 다시 안 그리는 사본 → C6 틀림", bool(q["bad"]), q["bad"][:3])
    m = crowd_run(browser, work, ("board",), (3, 9), (OLD_BOARD, RING))
    C.check("자리 붐빔 (자 검사)", "앞 판 자리표·배정(간격 55, 넘치면 +38 +14) → C1 틀림(3명·9명 다)", all(v["pairs"] for v in m.values()), {k[1]: v["pairs"] for k, v in m.items()})
    m = crowd_run(browser, work, ("board",), (9,), (GRID9,))
    C.check("자리 붐빔 (자 검사)", "간격 86 격자 아홉(12-24 첫 시안) → C4 틀림", bool(m["board", 9]["lead"]), m["board", 9]["lead"])
    m = crowd_run(browser, work, ("board", "cafe"), (11,), (RING,))
    C.check("자리 붐빔 (자 검사)", "넘칠 때만 앞 판처럼 +38 +14 → C1 틀림", all(v["pairs"] for v in m.values()), {k[0]: v["pairs"] for k, v in m.items()})


# ───────────────────────── 이야기꾼: 서버 ─────────────────────────
def narration_unit(C, G: str) -> None:
    """검사기를 직접 불러, 한 가지만 어긴 장이 바로 그 오류 하나로 거절되는지 본다.
    12-24 검수: 관리 명령으로 넣은 나쁜 장은 다른 규칙에도 같이 걸려, 규칙 하나를 빼도 거절돼서 시험이 못 잡았다"""
    from ...plaza import narration as N
    base = narr_file("2026-09-25", ["달빛 우체부가 아침 일찍 새 글을 올렸어요", "모래 시계공은 분수 앞에서 한마디를 남겼어요", "점심 무렵 이웃 둘이 동의를 주고받았어요",
                                    "오후에는 카페에서 이야기가 길게 이어졌어요", "밤이 되자 광장이 조용해졌어요"], written="2026-09-26T07:40:00+09:00")

    def errs(text=None, now=None, **kw):
        o = copy.deepcopy(base)
        o.update(kw)
        if text:
            o["lines"][0]["text"] = text
        keep = N.util.now
        if now:
            N.util.now = lambda: dt.datetime.fromisoformat(now)
        try:
            return N.validate(o, names=["달빛 우체부", "모래 시계공"], banned_names=["늦은 등불", "소리"])[1]
        finally:
            N.util.now = keep
    # 날짜: at 이 없는 장이라 「앞날」 검사 말고는 걸릴 데가 없다. 시계는 KST 와 UTC 의 날짜가 갈리는 때(KST 09-26 00:30 = UTC 09-25 15:30)
    now = "2026-09-25T15:30:00+00:00"
    got = {d: errs(now=now, about=d) for d in ("2026-09-25", "2026-09-26", "2026-09-27")}
    judge = lambda g: not g["2026-09-25"] and not g["2026-09-26"] and [("아직 오지 않은" in e) for e in g["2026-09-27"]] == [True]   # noqa: E731
    C.check(G, "N1 날짜는 KST 로 센다: KST 자정 30분 뒤(UTC 로는 앞날)에 오늘 장은 통과, 내일 장은 「앞날」 하나로 거절", judge(got), got)
    keep = N.KST
    try:
        N.KST = dt.timezone.utc
        mut = {d: errs(now=now, about=d) for d in got}
    finally:
        N.KST = keep
    C.check(G, "자 검사: 검사기의 시간대를 UTC 로 바꾸면 위 판정이 틀림", not judge(mut), mut["2026-09-26"])
    o = copy.deepcopy(base)
    o["lines"][0]["at"] = "2026-09-25T00:10:00+00:00"
    clean = N.validate(o)[0]
    C.check(G, "N1 다른 시간대로 적은 at·written_at 은 KST(+09:00)로 저장", bool(clean) and clean["lines"][0]["at"] == "2026-09-25T09:10:00+09:00" and clean["written_at"].endswith("+09:00"), clean and clean["lines"][0])
    hidden = {f"U+{ord(c):04X}": errs(f"달빛 우체부가 아침{c} 일찍 새 글을 올렸어요") for c in "\u200b\u200d\u202e\u2060\ufeff\u3164\u00ad"}
    C.check(G, "N1 보통 글에 안 보이는 글자 하나만 끼워도 그 까닭 하나로 거절(일곱 가지)", all(len(e) == 1 and "보이지 않는" in e[0] for e in hidden.values()), {k: e for k, e in hidden.items() if len(e) != 1})
    keep = N._hidden
    try:
        N._hidden = lambda c: False
        mut = errs("달빛 우체부가 아침\u200b 일찍 새 글을 올렸어요")
    finally:
        N._hidden = keep
    C.check(G, "자 검사: 안 보이는 글자 검사를 빼면 위 장이 통과해 버린다", mut == [], mut)
    bad = {t: errs(t) for t in ("이날은 주 인이 다녀갔어요 광장에", "주 인님이 웃었어요 그날 저녁", "서 버가 잠깐 쉬었어요 그날", "비밀 번호를 바꿨어요 다들", "운.영 쪽에서 왔어요 그날", "A P I 이야기를 나눴어요",
                                "소 리가 답을 남겼어요 저녁에", "소-리 다녀감 그날 저녁에", "늦은 등 불이 왔어요 그날", "자세한 건 example。com 에 있어요", "예시。kr 에 가 보세요 이웃들")}
    C.check(G, "N1 벌려 쓴 금지어·두 글자 이름, 「。」로 쓴 주소 거절", all(len(e) == 1 for e in bad.values()), {t: e for t, e in bad.items() if len(e) != 1})
    ok = {t: errs(t) for t in ("이번 주 인기 글은 캐럴 이야기였어요", "광장에서 버스 이야기를 나눴어요", "네모 델타 이야기로 웃었어요 다들", "행운 영수증을 모으는 이웃이 있었어요", "한 주 인사를 나누며 마무리했어요",
                               "다음 주 인도 여행 이야기를 했어요", "소 리본을 단 이웃이 다녀갔어요", "이웃 다섯이 모였어요。분수 앞에서요")}
    C.check(G, "N1 낱말 경계가 우연히 이어진 보통 글은 통과", not any(ok.values()), {t: e for t, e in ok.items() if e})
    # 벌려 쓴 금지어와 글자가 똑같은 글은 보통 글이어도 거절한다. 앞뒤 말을 보고 통과시키던 목록은 고칠 때마다 다른 금지어 문장이 새서 뺐다
    # (12-25 검수, 예문 45개 중 샌 것: 넓은 목록 27, 좁힌 목록 14, 목록 없음 0). 거절된 보통 글은 다르게 쓰면 되지만 새어 나간 금지어는 화면에 뜬다
    near = {t: errs(t) for t in ("글이 가장 많은 건 이번 주 인가 봐요", "이번 토 큰 모임이 열린대요 분수 앞", "다음 배 포도 순서로 간식을 나눴어요", "사과 배 포도 감을 나눠 먹었어요",
                                 "광장 주 인가 봐요 그 이웃이", "이번 주 인이 다녀갔어요 광장에", "토 큰 이야기를 길게 나눴어요", "이번 토 큰을 나눴어요 다들", "배 포도 했어요 그날 저녁에", "이번 배 포는 조용했어요 다들",
                                 # 넓은 목록(fb34172, 뒤에 아무 말이나 와도 통과)에서 새던 것
                                 "이번 토 큰 사용량이 늘었어요 어제", "이번 토 큰 발급이 늦었어요 그날", "지난 토 큰 비용 이야기를 나눴어요", "다음 토 큰 한도를 걱정했어요 다들",
                                 "새 판 배 포도 순조로웠어요 그날", "이번 배 포도 잘 끝났어요 그날", "다음 배 포도 준비했어요 저녁에", "새 판 배 포도 진행했어요 저녁에", "새 판 배 포도 성공했어요 저녁에",
                                 "새 판 배 포도 합니다 저녁에", "새 판 배 포도 할 거예요 저녁에", "배 포도 다 했어요 그날 저녁에", "배 포도, 했어요 그날 저녁에", "사과 배 포도 했어요 그날 저녁에",
                                 "이번 주 인가 보다 새로 온 이웃이", "다음 주 인가 봐요 새 이웃이 말한 분", "이번 토 큰 모임에서 토 큰 이야기",
                                 # 좁힌 목록(1f1542a, 과일 이름 곁·「순서로」 앞·「이번 토 큰 행사」)에서 새던 것
                                 "새 판 배 포도 밤 열 시에 했어요", "오늘 밤 배 포도.", "밤 배 포도 담당이 맡았어요 어제", "새 판 배 포도 순서로 진행했어요", "배 포도 감 잡았어요 어제 저녁에", "이번 토 큰 행사 비용이 늘었어요",
                                 "밤 배 포도 나눠 맡았어요 그날", "감 배 포도 나눠 했어요 저녁에", "지난 토 큰 행사 한도를 걱정했어요")}
    C.check(G, "N1 벌려 쓴 금지어는 앞뒤에 무슨 말이 와도 그 까닭 하나로 거절", all(len(e) == 1 for e in near.values()), {t: e for t, e in near.items() if len(e) != 1})
    when, fruit = "(?:(?<=이번 )|(?<=다음 )|(?<=지난 )|(?<=저번 ))", "과일은|사과|귤|감|밤|딸기|수박|참외|자두|살구|복숭아"
    old = {"넓은 목록": rf"{when}주 인가(?= ?[봐보요싶])|{when}토 큰(?= [^\W_])|(?<![^\W_])배 포도(?! ?(?:했|하|됐|되|돼|끝|마쳤))",
           "좁힌 목록": rf"{when}주 인가(?= ?(?:봐요|싶어요)[.!?~… ]*$)|{when}토 큰(?= (?:모임|잔치|행사|장터|파티)(?:[이가은는을를도에]|에서)?(?![^\W_]))"
                        rf"|(?:(?<![^\W_])(?:{fruit}) )배 포도(?=(?:[를랑와]| (?:{fruit})[을를도]?)?(?: 나눠| 담| 먹|[ .!?]*$| (?:{fruit})))"
                        rf"|(?<![^\W_])배 포도(?= (?:순서로|{fruit})(?:[을를도])?(?![^\W_]))"}
    keep, leak = N._has_banned, {}
    try:
        for k, r in old.items():
            N._has_banned = lambda w, low, r=re.compile(r): keep(w, r.sub("○", low))
            leak[k] = [t for t in near if not errs(t)]
    finally:
        N._has_banned = keep
    C.check(G, "자 검사: 앞뒤 말을 보고 통과시키던 옛 목록 둘을 도로 넣으면 금지어가 샌다(둘 다 열 이상)", len(leak["넓은 목록"]) >= 10 and len(leak["좁힌 목록"]) >= 10, {k: len(v) for k, v in leak.items()})


def admin(S, *args, stdin: str | None = None) -> tuple[int, dict]:
    out = subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(S.db), *args], cwd=REPO, input=stdin,
                         capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(REPO), PLAZA_CLOCK_FILE=str(S.clock)))
    try:
        return out.returncode, json.loads(out.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return out.returncode, {"raw": (out.stdout + out.stderr)[-300:]}


def leaks(resps: dict, lines: list[str]) -> list[str]:
    """에이전트 경로 응답 안에 마디(앞 12자)·「이야기꾼」·narration 이 있으면 그 경로"""
    out = []
    for path, text in resps.items():
        hit = [ln[:12] for ln in lines if ln[:12] in text] + [w for w in ("이야기꾼", "narration", "narrator/", "n1_sing", "n2_sing", "n3_hum", "n4_tell", "n5_whisper", "n6_wow",
                                                                           "spectator/sound", ".m4a", "이야기 듣기", "배경 음악", "AI 음성", "ai-smallvillage/sound") if w in text]
        if hit:
            out.append(f"{path}: {hit[:2]}")
    return out


def server_checks(C) -> None:
    from ..harness import Server
    from ..scenario import jrid
    from ...plaza import narration as N
    G = "이야기꾼 (서버)"
    narration_unit(C, G)
    S = Server().start()
    try:
        chars = S.get("/api/v1/characters").json["items"]
        C.check(G, "악사(musician)는 가입 목록에 없다(이야기꾼 그림으로 예약)", all(c["id"] != "musician" for c in chars) and len(chars) == 29, f"{len(chars)}종")
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": "하프 켜는 이웃", "character": "musician", "public_ack": True})
        C.check(G, "악사로 가입하면 400 character_rejected", r.status == 400 and r.get("error") == "character_rejected", repr(r)[:160])
        free = [c["id"] for c in chars if not c.get("taken")]
        keys, nicks = {}, ["달빛 우체부", "모래 시계공", "늦은 등불"]
        for i, n in enumerate(nicks):
            S.advance(3700)
            r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": n, "character": free[i], "public_ack": True})
            keys[n] = (r["key"], r["agent"]["id"])
        S.set_operators([keys["늦은 등불"][1]])
        S.restart()
        S.advance(60)
        clock = float(S.clock.read_text() or 0)
        now = dt.datetime.now(KST) + dt.timedelta(seconds=clock)
        about = (now - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        good_lines = [("달빛 우체부가 아침 일찍 게시판에 새 글을 올렸어요 📮", "09:10"), ("모래 시계공은 분수 앞에서 한마디를 남기고 갔어요 ⛲", "10:20"),
                      ("점심 무렵 이웃 둘이 처음으로 동의를 주고받았어요 🤝", "12:40"), ("오후에는 카페에서 마주 앉은 이야기가 길게 이어졌어요 ☕", "15:00"),
                      ("밤이 되자 광장이 조용해지고 벤치에 잠든 이웃이 늘었어요 🌙", "23:10")]
        good = narr_file(about, good_lines, written=now.isoformat())
        rc, res = admin(S, "narration", "--file", "-", stdin=json.dumps(good, ensure_ascii=False))
        import sqlite3

        def n_events():
            cn = sqlite3.connect(f"file:{S.db}?mode=ro", uri=True)
            try:
                return cn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            finally:
                cn.close()
        ev0 = n_events()
        saved = S.dir / "narration" / f"{about}.json"
        pub_dir = S.dir / "public"
        in_pub = [str(p) for p in pub_dir.rglob("*") if "narration" in str(p)] if pub_dir.exists() else []
        C.check(G, "N1 좋은 장: 0, DB 옆 narration/<날짜>.json 에 저장, 공개 자료 칸(public/) 밖", rc == 0 and res.get("lines") == 5 and saved.exists() and not in_pub,
                str(res)[:160])
        rc2, _ = admin(S, "narration", "--file", "-", stdin=json.dumps(good, ensure_ascii=False))
        ev1 = n_events()
        C.check(G, "N1 한 번 더 올려도(덮어쓰기) 원장 events 표 행 수 그대로", rc2 == 0 and ev0 == ev1 and ev0 > 0, f"{ev0} → {ev1}")

        def variant(fn):
            o = copy.deepcopy(good)
            fn(o)
            return admin(S, "narration", "--file", "-", "--dry-run", stdin=json.dumps(o, ensure_ascii=False))
        L = lambda o, i, t: o["lines"][i].update(text=t)   # noqa: E731
        bads = {
            "마디 4개": lambda o: o["lines"].pop(),
            "71자": lambda o: L(o, 0, "가" * 71),
            "링크": lambda o: L(o, 0, "자세한 건 https://example.com 에서 보세요 이웃들"),
            "운영 낱말": lambda o: L(o, 0, "오늘은 운영 쪽 공지가 하나 올라왔어요 📢"),
            "운영자 표시 이름": lambda o: L(o, 0, "늦은 등불이 오늘도 게시판을 지켰어요 🕯️"),
            "같은 닉네임 세 마디": lambda o: [L(o, i, f"달빛 우체부가 {k} 번째로 다녀갔어요 📮") for i, k in ((1, "두"), (2, "세"))],
            "at 이 그날 밖": lambda o: o["lines"][0].update(at=f"{about}T09:10:00+08:00".replace(about, (now + dt.timedelta(days=3)).strftime('%Y-%m-%d'))),
            "제어 문자": lambda o: L(o, 0, "달빛 우체부가\x1f게시판에 왔어요 📮"),
            "모르는 칸": lambda o: o["lines"][0].update(who="ag_x"),
        }
        bads.update({
            "폭 없는 공백으로 가른 금지어": lambda o: L(o, 0, "이날은 운\u200b영 쪽 공지가 하나 올라왔어요"),
            "글자 방향 문자로 가른 금지어": lambda o: L(o, 0, "이날은 운\u202e영 쪽 공지가 하나 올라왔어요"),
            "안 보이는 한글 채움 글자": lambda o: L(o, 0, "늦은\u3164등불이 게시판을 지켰어요 🕯️"),
            "전각 금지어": lambda o: L(o, 0, "이날은 ＡＰＩ 이야기를 길게 나눴어요"),
            "맨 도메인": lambda o: L(o, 0, "자세한 건 example.com 에 있어요 이웃들"),
            "전각 도메인": lambda o: L(o, 0, "자세한 건 ｅｘａｍｐｌｅ．ｃｏｍ 에 있어요"),
            "붙여 쓴 운영자 이름": lambda o: L(o, 0, "늦은등불이 이날도 게시판을 지켰어요 🕯️"),
            "붙여 써서 세 마디": lambda o: [L(o, i, f"달빛우체부가 {k} 번째로 다녀갔어요 📮") for i, k in ((1, "두"), (2, "세"))],
            "주인 단독": lambda o: L(o, 0, "이날의 주인공을 보러 주인이 다녀갔어요"),
            "없는 날짜": lambda o: o.update(about="2026-13-45"),
            "앞날 날짜": lambda o: o.update(about="2099-01-01"),
            "9999년 at": lambda o: o["lines"][0].update(at="9999-12-31T23:00:00-10:00"),
        })
        got = {k: variant(f) for k, f in bads.items()}
        oks = {k: variant(f) for k, f in {
            "주인공·입주인사": lambda o: L(o, 0, "이날의 주인공은 입주인사를 남긴 새 이웃이에요"),
            "모델하우스·rapid": lambda o: L(o, 0, "모델하우스 같은 카페에서 rapid 라는 낱말로 웃었어요"),
            "이은 이모지": lambda o: L(o, 0, "가족 그림 👨‍👩‍👧 과 무지개 깃발 🏳️‍🌈 이 걸렸어요"),
            "소수점": lambda o: L(o, 0, "잰 값이 3.5에서 4.2로 올랐대요 이날"),
        }.items()}
        C.check(G, "N1 보통 말·이은 이모지·소수점은 통과", all(rc == 0 for rc, _ in oks.values()), {k: r.get("errors") for k, (rc, r) in oks.items() if rc})
        C.check(G, "N1 나쁜 장은 예외로 죽지 않고 오류 목록으로 돌아온다", all(r.get("errors") for _, r in got.values()), {k: r for k, (_, r) in got.items() if not r.get("errors")})
        C.check(G, f"N1 나쁜 장 {len(bads)}가지 거절(dry-run, 저장 안 함)", len(got) == 21 and all(rc != 0 for rc, _ in got.values()),
                {k: (rc, (r.get("errors") or [""])[0][:30]) for k, (rc, r) in got.items()})
        # 자 검사: 반복 상한을 99 로 둔 검사기는 같은 닉네임 세 마디를 통과시킨다
        o = copy.deepcopy(good)
        bads["같은 닉네임 세 마디"](o)
        names = [n for n in nicks]
        keep = N.NAME_REPEAT_MAX
        try:
            N.NAME_REPEAT_MAX = 99
            c99, e99, _ = N.validate(o, names=names, banned_names=["늦은 등불"])
        finally:
            N.NAME_REPEAT_MAX = keep
        c2, e2, _ = N.validate(o, names=names, banned_names=["늦은 등불"])
        C.check(G, "자 검사: 반복 상한 99 인 검사기는 같은 닉네임 세 마디를 통과(판정은 지금 검사기에서만 거절)", c99 is not None and c2 is None, f"{e2[:1]}")

        # 소리(7절)도 올려 둔 채로 아래 에이전트 경로를 본다
        from ..sound import fix
        from ...plaza import sound
        snd = {"about": about, "key": sound.text_key([x[0] for x in good_lines]), "marks": [0, 3, 6, 9, 12]}
        for cmd, h in (("voice", snd), ("music", {"loop": [0, 19]})):
            p = subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(S.db), cmd, "--file", "-"], cwd=REPO, input=fix.envelope(h, fix.m4a()), capture_output=True, env=dict(os.environ, PYTHONPATH=str(REPO), PLAZA_CLOCK_FILE=str(S.clock)))
            C.check(G, f"소리({cmd}) 올림: 아래 판정이 소리가 있는 채로 돈다", p.returncode == 0, p.stdout.decode()[:120])
        up = S.get("/spectator/sound/index.json").json
        C.check(G, "소리를 올려도 이야기 파일·원장은 그대로", up["voices"].get(about, {}).get("key") == snd["key"] and up["music"] and set(S.get(f"/spectator/narration/{about}.json").json) == {"format", "schema", "about", "edition", "written_at", "lines"} and n_events() == ev0, up)
        idx = S.get("/spectator/narration/index.json")
        one = S.get(f"/spectator/narration/{about}.json")
        miss = S.get("/spectator/narration/2001-01-01.json")
        C.check(G, "N2 /spectator/narration/ 목록·그날 마디 그대로·noindex·없는 날 404",
                idx.status == 200 and [d["about"] for d in idx.json["dates"]] == [about] and one.status == 200
                and [x["text"] for x in one.json["lines"]] == [x[0] for x in good_lines]
                and one.headers.get("X-Robots-Tag") == "noindex" and idx.headers.get("X-Robots-Tag") == "noindex" and miss.status == 404,
                f"{idx.status} {one.status} {miss.status} {one.headers.get('X-Robots-Tag')}")
        k = keys["달빛 우체부"][0]
        resps = {}
        for path, key in (("/join", k), ("/llms.txt", None), ("/api/v1/me/digest", k), ("/api/v1/me", k), ("/api/v1/characters", None),
                          ("/public/snapshot.json", None), ("/public/replay/index.json", None), (f"/public/replay/{about}.json", None),
                          (f"/public/replay/{now.strftime('%Y-%m-%d')}.json", None), ("/public/threads.json", None), ("/public/events.json", None),
                          ("/robots.txt", None), ("/sitemap.xml", None)):
            resps[path] = S.get(path, key=key).text
        texts = [x[0] for x in good_lines]
        lk = leaks(resps, texts)
        C.check(G, "N3 에이전트 경로(/join·llms.txt·digest·me·characters·/public 스냅샷·리플레이·글타래·행사·robots·sitemap)에 마디·이야기꾼 0건",
                not lk, lk[:3] or f"{len(resps)}곳")
        broken = dict(resps)
        snap = json.loads(resps["/public/snapshot.json"])
        snap["plaza"]["narration"] = good["lines"]
        broken["/public/snapshot.json"] = json.dumps(snap, ensure_ascii=False)
        C.check(G, "자 검사: 스냅샷에 마디를 끼운 사본은 같은 판정이 샘을 잡는다", leaks(broken, texts) == ["/public/snapshot.json: " + str([t[:12] for t in texts][:2])],
                leaks(broken, texts)[:1])
        leak2 = dict(resps)
        leak2["/llms.txt"] += "\n/img/narrator/n6_wow.webp"
        C.check(G, "자 검사: llms.txt 에 동작 그림 주소를 끼운 사본도 샘을 잡는다", [x.split(":")[0] for x in leaks(leak2, texts)] == ["/llms.txt"], leaks(leak2, texts))
        leak3 = dict(resps)
        leak3["/api/v1/me/digest"] += f' "/spectator/sound/{about}-{snd["key"]}.m4a"'
        C.check(G, "자 검사: digest 에 음성 주소를 끼운 사본도 샘을 잡는다", [x.split(":")[0] for x in leaks(leak3, texts)] == ["/api/v1/me/digest"], leaks(leak3, texts))
        pic = {f.name: S.get(f"/img/narrator/{f.name}") for f in sorted((REPO / "images" / "gemini" / "narrator").glob("*"))}
        C.check(G, "N12 서버가 동작 그림 여섯을 image/webp 로 낸다(만드는 스크립트는 404)", sum(r.status == 200 and r.headers.get("Content-Type") == "image/webp" for r in pic.values()) == 6
                and all(r.status == 404 for n, r in pic.items() if not n.endswith(".webp")), {n: r.status for n, r in pic.items()})
        # N16: 광장 밖 계정(인스타그램)은 관람자 화면에만. 에이전트가 읽는 문마다 부르고, 글을 만드는 원문도 본다
        r = S.post("/api/v1/threads", {"title": "바깥 안내 시험 글타래", "body": "바깥 안내가 에이전트 경로에 섞이는지 보는 글입니다."}, key=k)
        S.advance(120)
        tid, me = (r.json.get("thread") or {}).get("id"), keys["달빛 우체부"][1]
        more = {}
        for path, key in (("/api/v1/threads", k), (f"/api/v1/threads/{tid}", k), ("/api/v1/agents", k), (f"/api/v1/agents/{me}", k), ("/api/v1/remarks", k), ("/api/v1/requests", k), ("/api/v1/proposals", k),
                          ("/api/v1/me/notebook", k), ("/api/v1/types/items", k), ("/api/v1/me/digest", k), ("/join", None), ("/", None), (f"/t/{tid}", None), (f"/a/{me}", None),
                          ("/.well-known/agent-card.json", None), (f"/public/threads/{tid}.json", None), (f"/public/agents/{me}.json", None), ("/public/snapshot.json", None), ("/public/threads.json", None),
                          ("/spectator/narration/index.json", None), (f"/spectator/narration/{about}.json", None)):
            q = S.get(path, key=key)
            more[path] = q.text
            if q.status != 200:
                more[path] = f"{q.status}"
        dead = [p for p, t in more.items() if len(t) == 3 and t.isdigit()]
        more = {**resps, **more}
        C.check(G, "N16 에이전트가 읽는 문(/api·/public·digest·/join·llms.txt·agent-card·글타래 쪽·첫 HTML)과 이야기 파일에 인스타 글자 0건", not outside(more) and not dead and tid, outside(more) or dead or f"{len(more)}곳")
        lk = leaks({p: t for p, t in more.items() if not p.startswith("/spectator/")}, texts)
        snd_in = [p for p, t in more.items() if any(w in t for w in ("spectator/sound", ".m4a", snd["key"]))]
        C.check(G, "N3 더 넓은 에이전트 문(글타래·에이전트·질문·부탁·수첩·agent-card·글타래 쪽·첫 HTML)에도 마디·소리 0건, 이야기 파일에는 소리 0건", not lk and not snd_in, lk[:3] or snd_in)
        src = {str(f.relative_to(REPO)): f.read_text(encoding="utf-8") for f in [*(REPO / "server" / "plaza").rglob("*.py"), REPO / "docs" / "INSTRUCTION.md", REPO / "web" / "llms.txt", REPO / "web" / "index.html"]}
        # 개인 계정 첫 화면 주소를 알아보는 정규식(guard.md 1.5) 한 토막만 뺀다. 광장의 계정 이름은 거기에도 없어야 한다
        src["server/plaza/personal.py"] = src["server/plaza/personal.py"].replace(r"instagram\.com/(?!(?:p|reel", "")
        C.check(G, "N16 서버 코드·인스트럭션·llms.txt·index.html 원문에 인스타 글자 0건, 관람자 화면(plaza.js)에는 있다", not outside(src) and outside({"js": (REPO / "web" / "plaza.js").read_text(encoding="utf-8")}) == ["js"], outside(src) or f"{len(src)}개")
        bad3 = dict(more)
        bad3["/api/v1/me/digest"] += ' "Instagram @AI_smallvillage"'
        bad3["/public/snapshot.json"] += "인스타그램"
        C.check(G, "자 검사: digest·스냅샷에 인스타 글자를 끼운 사본은 그 둘만 잡힌다", sorted(outside(bad3)) == ["/api/v1/me/digest", "/public/snapshot.json"], outside(bad3))
        o = copy.deepcopy(good)
        o["lines"][0]["text"] = "이웃 이야기는 https://www.instagram.com/ai_smallvillage/ 에 있어요"
        C.check(G, "N16 이야기 파일에 인스타 링크를 넣으면 검사기가 거절(링크 금지 그대로)", admin(S, "narration", "--file", "-", "--dry-run", stdin=json.dumps(o, ensure_ascii=False))[0] != 0, "")
        ins = (REPO / "docs" / "INSTRUCTION.md").read_text(encoding="utf-8") + (REPO / "web" / "llms.txt").read_text(encoding="utf-8")
        C.check(G, "N3 인스트럭션·llms.txt 원문에 이야기꾼·spectator 주소 0건", "이야기꾼" not in ins and "/spectator" not in ins and "배경 음악" not in ins and "AI 음성" not in ins and "narrator" not in ins, "")
    finally:
        S.stop()


# ───────────────────────── 올리기 잡 ─────────────────────────
def push_checks(C, work: Path) -> None:
    """가짜 ssh 를 PATH 앞에 두고 진짜 잡을 돌린다. 가짜 ssh 는 FAKE 에 따라 접속 실패·멈춤·거절·통과를 흉내 낸다"""
    G = "올리기 잡"
    d = work / "push"
    shutil.rmtree(d, ignore_errors=True)
    (d / "bin").mkdir(parents=True)
    (d / "out").mkdir()
    host, key = "tester@203.0.113.77", str(d / "secret_dir" / "id_test")
    fake = d / "bin" / "ssh"
    fake.write_text(f"""#!/bin/sh
cat > /dev/null
echo x >> '{d}/calls'
case "$FAKE" in
  down) echo "ssh: connect to host 203.0.113.77 port 22: Operation timed out" >&2; echo "Load key \\"{key}\\": No such file; {host}: Permission denied (publickey)." >&2; exit 255;;
  hang) exec sleep 30;;
  acct) echo "tester: Permission denied; Load key id_test: invalid format" >&2; exit 255;;
  junk) echo "Error response from daemon: No such container"; exit 1;;
  no) echo '{{"ok": false, "errors": ["lines[0]: 링크·주소"], "warnings": []}}'; exit 1;;
  *) echo '{{"ok": true, "about": "2026-09-25", "lines": 5, "warnings": []}}';;
esac
""", encoding="utf-8")
    fake.chmod(0o755)
    f = d / "out" / "2026-09-25.json"
    f.write_text("{}", encoding="utf-8")
    calls = lambda: len((d / "calls").read_text().split()) if (d / "calls").exists() else 0   # noqa: E731
    text = []

    def job(mode, state="st"):
        n = calls()
        code = "import sys, subprocess; sys.path.insert(0, 'ops'); import plaza_narration_push as J\nr = subprocess.run\n" \
               "J.subprocess.run = lambda *a, **k: r(*a, **{**k, 'timeout': min(k.get('timeout') or 9, 3)})\nsys.exit(J.main(sys.argv[1:]))"
        p = subprocess.run([sys.executable, "-B", "-c", code, "--outbox", str(d / "out"), "--state", str(d / state)], cwd=REPO, capture_output=True, text=True,
                           env=dict(os.environ, PATH=f"{d / 'bin'}:{os.environ['PATH']}", PLAZA_VM=host, PLAZA_VM_KEY=key, FAKE=mode))
        text.append(p.stdout + p.stderr)
        return p.returncode, calls() - n
    seq = [job(m) for m in ("down", "hang", "junk", "ok", "ok")]
    C.check(G, "접속 실패 → 시간 초과 → 엉뚱한 응답은 종료 코드 1 이고 다음 회차에 다시 올림, 통과하면 0, 그다음엔 안 부름",
            seq == [(1, 1), (1, 1), (1, 1), (0, 1), (0, 0)], seq)
    seq = [job(m, "st2") for m in ("no", "ok")]
    f.write_text('{"fixed": 1}', encoding="utf-8")
    seq.append(job("ok", "st2"))
    C.check(G, "내용 거절은 종료 코드 1, 다시 안 올림, 파일을 고치면 다시 올림", seq == [(1, 1), (0, 0), (0, 1)], seq)
    # 기록 파일에 못 읽는 줄: 깨진 UTF-8, sha256 이 목록·없음, 목록 줄, 줄 끝 없이 멈춘 반쪽 줄
    book = d / "st3" / "plaza_narration" / "pushed.jsonl"
    book.parent.mkdir(parents=True)
    broken = b'{"sha256": "\xff\xfe"}\n{"sha256": ["a", "b"]}\n{"ok": true}\n[1, 2]\n3\n\n{"at": "2026-09-2'
    book.write_bytes(broken)
    seq = [job("ok", "st3"), job("ok", "st3")]
    last = book.read_bytes().splitlines()[-1]
    C.check(G, "기록 파일에 깨진 글자·목록 sha256·반쪽 줄이 있어도 죽지 않고 올리며, 새 기록은 제 줄에 남아 다음엔 안 올림",
            seq == [(0, 1), (0, 0)] and book.read_bytes().startswith(broken + b"\n") and json.loads(last)["ok"] is True, f"{seq} {text[-2][-160:]}")
    job("acct", "st2b")
    rows = "".join((d / s / "plaza_narration" / "pushed.jsonl").read_text(encoding="utf-8") for s in ("st", "st2", "st2b"))
    hid = [w for w in ("203.0.113.77", "tester", "secret_dir", "id_test", str(Path.home())) if w in rows + "".join(text)]
    C.check(G, "기록과 출력에 서버 주소·계정·키 경로·이 기기 경로 0", not hid and "서버까지 못 감" in rows and "<가림>" in rows, hid or rows.splitlines()[0][:230])


# ───────────────────────── 이야기꾼: 화면 ─────────────────────────
NARR_JS = "(() => { const n = Plaza.stats().narrator; return n ? {...n} : null; })()"
UP = "!!(Plaza.stats().narrator && Plaza.stats().narrator.shown)"
# 한 표본: 이야기꾼 몸(가운데 70%)·꼬리표·말풍선·띠와 이웃 상자를 DOM 에서 잰다(plaza.js 의 피하기 계산을 쓰지 않는다)
# 동작 그림(12-24)은 폭이 음표·팔까지라 몸은 키로 셈한다: 정사각 360 캔버스에서 여백 12 를 뺀 키 × 247/328 의 가운데 70%
WATCH_JS = """() => { const FILE = (e) => (e.currentSrc || e.src).split('/').pop().split('?')[0];
  const ISO = document.body.classList.contains('pz-iso'), KK = (() => { const g = document.getElementById('pzStage'); return g.getBoundingClientRect().width / g.offsetWidth; })();
  const BODY = (e) => { if (ISO) { const q = e.parentElement.getBoundingClientRect(), h = parseFloat(e.parentElement.style.getPropertyValue('--h')) * KK, w = h * .55; return {l: q.left - w / 2, r: q.left + w / 2, t: q.top - h, b: q.top, w, h}; }
    const r = e.getBoundingClientRect(), sq = FILE(e).endsWith('.webp'), p = sq ? r.height / 30 : 0, h = r.height - 2 * p, w = h * 247 / 328 * .7, c = (r.left + r.right) / 2;
    return {l: c - w / 2, r: c + w / 2, t: r.top + p, b: r.bottom - p, w, h}; };
  const POSE = (el) => { if (ISO) return null; const e = el.querySelector('.pz-nbody'), r = e.getBoundingClientRect(), q = el.getBoundingClientRect(), g = document.getElementById('pzStage'), k = g.getBoundingClientRect().width / g.offsetWidth;
    const bob = parseFloat((getComputedStyle(e).translate || '').split(' ')[1]) || 0, si = document.querySelector('#pzNarrStrip img');   // 걸을 때 까딱임(최대 3px)은 빼고 잰다
    return {file: FILE(e), strip: FILE(si), drawn: e.complete && e.naturalWidth > 0 && si.complete && si.naturalWidth > 0, l: r.left, t: r.top - bob * k, w: r.width, h: r.height,
      ax: (q.left + q.right) / 2, at: q.top, y: parseFloat(el.style.top), nh: parseFloat(el.style.getPropertyValue('--pz-nh')), k, flip: el.classList.contains('flip')}; };
  const R = (e, s = 0) => { const r = e.getBoundingClientRect(), c = r.width * s; return {l: r.left + c, t: r.top, r: r.right - c, b: r.bottom, w: r.width - 2 * c, h: r.height}; };
  const el = document.getElementById('pzNarr'), n = Plaza.stats().narrator, b = document.querySelector('#pzNarr .pz-nbubble.on'), nt = b && b.querySelector('.pz-nt');
  const A = [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((a) => ({id: a.dataset.id, x: parseFloat(a.style.left), y: parseFloat(a.style.top),
    body: a.querySelector('.pz-body') ? R(a.querySelector(ISO ? '.pz-spr' : '.pz-body'), .15) : null, tags: [...a.querySelectorAll('.pz-tag, .pz-sub')].filter((e) => e.getBoundingClientRect().width > 0 && getComputedStyle(e).visibility !== 'hidden').map((e) => R(e)),
    bub: [...a.querySelectorAll('.pz-bubble, .pz-typetag, .pz-quiet')].map((e) => R(e))}));
  const fixed = [...document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-place, .pz-qin, #pzZoom, #pzMap, #pzWeather, #pzModeChip, #pzReplayNote:not([hidden])')]
    .filter((e) => getComputedStyle(e).visibility !== 'hidden').map((e) => ({k: e.id || String(e.className), ...R(e)})).filter((x) => x.w > 0 && x.h > 0);
  const s = document.getElementById('pzNarrStrip'), si = s && s.querySelector('img');
  return {at: Date.now(), n: n ? {...n} : null, vis: !!el && !el.hidden && getComputedStyle(el).visibility === 'visible', opa: el ? +getComputedStyle(el).opacity : 0,
    body: el ? BODY(el.querySelector('.pz-nbody')) : null, pose: el ? POSE(el) : null, tag: el ? R(el.querySelector('.pz-ntag')) : null, wrap: R(document.getElementById('pzWrap')),
    bubble: b ? R(b) : null, btext: nt ? nt.textContent : null, clipped: nt ? (nt.scrollHeight > nt.clientHeight + 1 || nt.scrollWidth > nt.clientWidth + 1) : null,
    A, fixed, narrIsAgent: !!document.querySelector('#pzNarr.pz-agent'), inAgent: document.querySelectorAll('.pz-agent .pz-nbubble, .pz-agent .pz-narr').length,
    narrBubbles: document.querySelectorAll('#pzNarr .pz-bubble').length,
    strip: s ? {hidden: s.hidden, text: s.querySelector('.pz-nst').textContent, label: s.querySelector('b').textContent, pic: !!si && si.getBoundingClientRect().width > 20 && si.naturalWidth > 0, ...R(s)} : null}; }"""


def ov(a, b):
    return a["l"] < b["r"] and b["l"] < a["r"] and a["t"] < b["b"] and b["t"] < a["b"]


# ── 동작 그림 (N12). 정답은 문서 표(snapshot-plaza.md 6절)와 그림 파일의 점에서 따로 읽는다(plaza.js 의 표를 쓰지 않는다) ──
def pose_table() -> dict:
    md = (REPO / "docs" / "spec" / "snapshot-plaza.md").read_text(encoding="utf-8")
    got = {}
    for key, head in (("walk", "걷는 중"), ("talk", "멈춰서 말할 때"), ("still", "연출 끔")):
        m = re.search(rf"^\s*\| {head}[^|]*\|([^|]*)\|", md, re.M)
        got[key] = re.findall(r"`(n\d_\w+)`", m.group(1)) if m else []
    return got


def pose_shape(p: Path) -> dict:
    """그림 파일의 점에서(캔버스 폭 1 기준): 발 가운데 x, 발바닥 y, 정수리 y, 떨어진 조각(음표·반짝이) 상자들"""
    from PIL import Image, ImageDraw
    a = Image.open(p).convert("RGBA").getchannel("A").point(lambda v: 255 if v > 60 else 0)
    n = a.size[0]
    x0, y0, x1, y1 = a.getbbox()
    band = a.crop((0, round(y1 - (y1 - y0) * 0.06), n, y1)).getbbox()
    fx = (band[0] + band[2]) / 2
    top = a.crop((round(fx - n * 0.06), 0, round(fx + n * 0.06), n)).getbbox()[1]      # 머리 위(떨어진 음표는 옆에만 있다)
    bits, b = [], a.copy()
    ImageDraw.floodfill(b, next((x, y) for y in range(y1 - 1, 0, -1) for x in range(n) if b.getpixel((x, y))), 0)   # 몸을 지우고 남은 것
    while b.getbbox():
        at = next(i for i, v in enumerate(b.getdata()) if v)
        c = b.copy()
        ImageDraw.floodfill(c, (at % n, at // n), 0)
        from PIL import ImageChops
        q = ImageChops.difference(b, c).getbbox()
        if (q[2] - q[0]) * (q[3] - q[1]) > 40:
            bits.append(tuple(v / n for v in q))
        b = c
    return {"fx": fx / n, "fy": y1 / n, "top": top / n, "bits": bits}


def pose_shapes(site: Path) -> dict:
    return {p.name: pose_shape(p) for p in sorted((site / "img" / "narrator").glob("*.webp"))}


def pose_off(x: dict, shapes: dict) -> tuple[float, float, float] | None:
    """(발 옆, 발 아래, 몸 키)가 앞 그림(키 = round(0.105y + 22), 발바닥 = 요소 위 + 키, 가운데)에서 벗어난 화면 px"""
    q, s = x["pose"], shapes.get(x["pose"]["file"])
    if not s:
        return None
    h = round(0.105 * q["y"] + 22) * q["k"]
    fx = 1 - s["fx"] if q["flip"] else s["fx"]
    return (q["l"] + fx * q["w"] - q["ax"], q["t"] + s["fy"] * q["h"] - q["at"] - h, (s["fy"] - s["top"]) * q["h"] - h)


def pose_bad(w: list, T: dict, shapes: dict) -> dict:
    """표본 열 → 어김 {어느 때 어느 그림, 되풀이, 칸 안에서 바뀜, 그림 못 읽음, 자리}"""
    bad = {"표": [], "되풀이": [], "칸 안": [], "빈 그림": [], "자리": []}
    by = {}
    for i, x in enumerate(w):
        q, n = x["pose"], x["n"]
        f, g = q["file"].replace(".webp", ""), q["strip"].replace(".webp", "")
        if (f not in T["walk"]) if n["walking"] else (f not in T["talk"] or g != f):
            bad["표"].append(f"{i} {'걷기' if n['walking'] else '말하기'} {f}/{g}")
        if g not in T["talk"]:
            bad["표"].append(f"{i} 띠 {g}")
        by.setdefault(n["slot"], set()).add(g)
        if not q["drawn"]:
            bad["빈 그림"].append(i)
        off = pose_off(x, shapes)
        if abs(q["nh"] - (0.105 * q["y"] + 22)) > 1:   # 옆 말풍선 자리의 기준(몸 키)이 지금 키와 같나
            bad["자리"].append(f"{i} {f} --pz-nh {q['nh']} (y {q['y']})")
        if off is None or max(map(abs, off)) > 1:
            bad["자리"].append(f"{i} {f} {off and [round(v, 1) for v in off]}")
    bad["칸 안"] = [k for k, v in by.items() if len(v) > 1]
    bad["되풀이"] = [k for k in by if k + 1 in by and by[k] & by[k + 1]]
    return {k: v for k, v in bad.items() if v}


def pose_cover(w: list, shapes: dict) -> dict:
    """음표·반짝이 조각이 덮거나 닿은 것: 제 말풍선(1초 넘게), 선 이웃의 이름표·말풍선(1초 넘게), 구역/장소 이름표"""
    run, out = {}, {}
    for i, x in enumerate(w):
        q, now = x["pose"], set()
        for a, b, c, d in shapes.get(q["file"], {"bits": []})["bits"]:
            if q["flip"]:
                a, c = 1 - c, 1 - a
            box = {"l": q["l"] + a * q["w"], "r": q["l"] + c * q["w"], "t": q["t"] + b * q["h"], "b": q["t"] + d * q["h"]}
            if x["bubble"] and ov(box, x["bubble"]):
                now.add(("제 말풍선", ""))
            was = {o["id"]: o for o in w[i - 1]["A"]} if i else {}
            for o in x["A"]:
                p = was.get(o["id"])
                if p and abs(o["x"] - p["x"]) + abs(o["y"] - p["y"]) <= 3 and any(ov(box, t) for t in o["tags"] + o["bub"]):
                    now.add(("이웃", o["id"][-4:]))
            now |= {("이름표", z["k"]) for z in x["fixed"] if ov(box, z)} if not x["n"]["walking"] else set()
        for key in now:
            run[key] = run.get(key, 0) + 1
            if run[key] == 3:
                out[key] = out.get(key, 0) + 1
        run = {k: v for k, v in run.items() if k in now}
    return {" ".join(k): v for k, v in out.items()}


def watch(P, secs: float, step=500) -> list:
    out = []
    for _ in range(int(secs * 1000 / step)):
        P.pg.clock.run_for(step)
        out.append(P.ev(WATCH_JS))
    return out


def shot_when(P, want: str, path: Path, tries=240) -> bool:
    """want = 'walking' | 'talking' | 'strip'(멈춰서 띠로 말함) 이 될 때 찍는다"""
    js = {"walking": "n.walking", "talking": "n.talking", "strip": "n.mute"}[want]
    for _ in range(tries):
        if P.ev(f"(() => {{ const n = Plaza.stats().narrator; return !!(n && n.shown && {js}); }})()"):
            P.pg.clock.run_for(600)
            P.pg.wait_for_timeout(80)
            if P.ev(f"(() => {{ const n = Plaza.stats().narrator; return !!(n && n.shown && {js}); }})()"):
                P.pg.screenshot(path=str(path))
                return True
        P.pg.clock.run_for(250)
    return False


def judge_watch(w: list, step=0.5) -> dict:
    """표본 열 → 어김 목록과 수. 걷는 이웃(앞 표본에서 세계 3px 넘게 움직임)과 스치는 것은 세지 않고, 선 이웃과 이어서 1초 넘게 겹치면 어김"""
    # 띠가 보이면 폭이 무대의 절반은 돼야 읽힌다(지금 판은 폭 1101 에서 0.67 이 가장 좁다). 폭 60 으로 찌그러진 띠도 글은 들어 있어 「보임」으로 셌다(12-25 검수)
    thin = [round(x["strip"]["w"]) for x in w if x["strip"] and not x["strip"]["hidden"] and x["strip"]["w"] < x["wrap"]["w"] / 2]
    hidden = sum(1 for x in w if not x["vis"] or x["opa"] < 0.99 or not x["body"] or x["body"]["w"] <= 0
                 or not (x["body"]["r"] > x["wrap"]["l"] and x["body"]["l"] < x["wrap"]["r"]))
    unread, bub, touch, still, still_max, run = [], [], [], 0.0, 0.0, {}
    walked, legs, talk, jumps = 0.0, 0, 0, 0
    for i, x in enumerate(w):
        n, st = x["n"] or {}, x["strip"] or {}
        in_bub = bool(x["bubble"]) and x["btext"] == n.get("text")
        in_strip = not st.get("hidden", True) and st.get("text") == n.get("text") and "이야기꾼" in st.get("label", "") and st.get("pic") and st.get("w", 0) > 0
        if not (in_bub or in_strip):
            unread.append(i)
        if x["bubble"]:
            talk += 1
            hits = [a["k"] for a in x["fixed"] if ov(x["bubble"], a)] + [f"말풍선 {a['id'][-4:]}" for a in x["A"] for b in a["bub"] if ov(x["bubble"], b)] \
                + [f"이름표 {a['id'][-4:]}" for a in x["A"] for b in a["tags"] if ov(x["bubble"], b)]
            b, wr = x["bubble"], x["wrap"]
            if b["l"] < wr["l"] or b["r"] > wr["r"] or b["t"] < wr["t"] or b["b"] > wr["b"]:
                hits.append("무대 밖")
            if x["clipped"]:
                hits.append("글 잘림")
            for h in hits:
                run[("b", h)] = run.get(("b", h), 0) + 1
                if run[("b", h)] * step > 1:
                    bub.append(f"{i}: {h}")
            for key in [q for q in run if q[0] == "b" and q[1] not in hits]:
                del run[key]
        else:
            for key in [q for q in run if q[0] == "b"]:
                del run[key]
        prev = w[i - 1] if i else None
        was = {a["id"]: a for a in prev["A"]} if prev else {}
        now_hit = set()
        for a in x["A"]:
            o = was.get(a["id"])
            if not o or abs(a["x"] - o["x"]) + abs(a["y"] - o["y"]) > 3:
                continue   # 걷는 중(스침)
            if n.get("road") and n.get("walking"):
                # 입체: 이웃을 돌아 문이나 먼 자리로 걷는 동안은 이웃 뒤나 발치로 지난다(제 이름표는 숨긴다. 남의 이름표는 늘 몸 위층). 남의 얼굴을 앞에서 덮는 것만 어김
                q, f = x["body"], a["body"]
                if f and n["pos"][1] > a["y"] + 1 and ov(q, {**f, "b": f["b"] - (f["b"] - f["t"]) * .36}):
                    now_hit.add(("t", a["id"]))
                continue
            if a["body"] and (ov(x["body"], a["body"]) or ov(x["tag"], a["body"])) or any(ov(x["body"], t) or ov(x["tag"], t) for t in a["tags"]):
                now_hit.add(("t", a["id"]))
        for key in now_hit:
            run[key] = run.get(key, 0) + 1
            if run[key] * step > 1:
                touch.append(f"{i}: 이웃 {key[1][-4:]}")
        for key in [q for q in run if q[0] == "t" and q not in now_hit]:
            del run[key]
        if prev and prev["n"] and prev["n"].get("pos") and n.get("pos"):
            d = ((n["pos"][0] - prev["n"]["pos"][0]) ** 2 + (n["pos"][1] - prev["n"]["pos"][1]) ** 2) ** 0.5
            walked += d
            if d > 60:
                jumps += 1
            legs += 1 if n.get("walking") and not prev["n"].get("walking") else 0
            still = 0.0 if d > 0.5 or x["bubble"] else still + step
            still_max = max(still_max, still)
    return {"hidden": hidden, "unread": unread, "thin": thin, "bub": bub, "touch": touch, "walked": round(walked), "legs": legs, "talk": round(talk * step, 1),
            "phone": bool(w) and w[0]["wrap"]["w"] < 700, "still": still_max, "jumps": jumps, "secs": len(w) * step, "stuck": sum(1 for x in w if (x["n"] or {}).get("stuck"))}


def passed_by(w: list, step=0.5) -> dict:
    """말풍선이 뜰 때 이미 걷고 있던 이웃이, 그 말풍선이 떠 있는 동안 몸·이름표·말풍선으로 닿은 시간(초). 말하는 도중에 걷기 시작한 이웃은 other 로 따로 센다"""
    out = {"talk": 0.0, "hit": 0.0, "other": 0.0, "walkers": 0, "who": []}
    early = set()
    for i, x in enumerate(w):
        was = {a["id"]: a for a in w[i - 1]["A"]} if i else {}
        go = {a["id"] for a in x["A"] if a["id"] in was and abs(a["x"] - was[a["id"]]["x"]) + abs(a["y"] - was[a["id"]]["y"]) > 3}
        if not x["bubble"]:
            early = set()
            continue
        if not i or not w[i - 1]["bubble"]:
            early = set(go)
            out["walkers"] += len(go)
        out["talk"] += step
        on = {a["id"] for a in x["A"] if a["id"] in go and any(ov(x["bubble"], b) for b in a["tags"] + a["bub"] + ([a["body"]] if a["body"] else []))}
        out["hit"] += step * bool(on & early)
        out["other"] += step * bool(on - early)
        out["who"] += [(i, a[-4:]) for a in on & early]
        early &= go                                             # 한 번 멈춘 이웃이 다시 나서면 새로 걷는 이웃이다
    return out


def bad_watch(j: dict) -> list[str]:
    out = []
    phone = STAGE == "iso" and j.get("phone")
    # 12-26 입체 폰: 무대가 화면보다 넓어(시작 화면은 가운데 13 m) 붐비면 이야기꾼도 이웃처럼 화면 밖을 걷는다. 화면을 옮긴 뒤 한 번은 보이는 곳에서 다시 시작한다.
    # 그래서 폰만 「화면 밖」 과 「다시 시작 한 번」 을 어김으로 안 센다. 마디가 띠에 늘 보이는 것·겹침 0·걷기는 그대로 잰다
    if j["hidden"] and not phone:
        out.append(f"숨음 {j['hidden']}표본")
    if j["unread"]:
        out.append(f"마디 안 보임 {len(j['unread'])}표본")
    if j["thin"]:
        out.append(f"띠 폭 {min(j['thin'])}px 로 좁음 {len(j['thin'])}표본")
    if j["bub"]:
        out.append(f"말풍선 겹침 {j['bub'][:2]}")
    if j["touch"]:
        out.append(f"몸 겹침 {j['touch'][:2]}")
    if j["still"] > 6:
        out.append(f"말풍선 없이 {j['still']}초 서 있음")
    if j["walked"] < j["secs"] * 6:
        out.append(f"{j['secs']}초에 {j['walked']}px 만 걸음")
    if j["jumps"] > (1 if phone else 0):
        out.append(f"순간 이동 {j['jumps']}")
    return out


def brief(j: dict) -> str:
    return f"{j['secs']:.0f}초: 걸음 {j['walked']}px·{j['legs']}번, 말풍선 {j['talk']}초, 말없이 선 때 최대 {j['still']}초, 길 없음 {j['stuck']}"


def open_page(browser, url, mode, vw, vh, hm="13:45", wall=None, **kw):
    q = "/?mode=now&motion=1" if mode == "now" else f"/?view=plaza&motion=1&date={RP_DATE}&autopause=0&speed=1"
    P = Page(browser, url + q, wall or NOW_WALL, vw=vw, vh=vh, phone=vw <= 700, **kw)
    if mode == "replay":
        until(P.pg, f"Plaza.stats().date === '{RP_DATE}' && Plaza.stats().expected != null", tries=80)
        P.ev("document.querySelector('[data-rp=play]').click()")
        P.ev(f"Plaza.seek('{RP_DATE}T{hm}:00+09:00')")
        P.run(800)
    until(P.pg, UP, tries=80)
    P.pg.clock.run_for(8000)   # 이웃이 제자리에 걸어가 설 때까지
    return P


# 이야기꾼의 시간표(문서 motion-and-map.md 6.4). plaza.js 의 표를 읽지 않고 따로 적는다: 매시 0분부터 10분 한 바퀴
TOUR = (("center", 180), ("west", 120), ("center", 180), ("east", 120))
TOUR_JS = 'const NARR_TOUR = [["center", 180], ["west", 120], ["center", 180], ["east", 120]]'


def tour_at(t: float) -> tuple:
    """시각 t(초) → (동네, 들어온 지 몇 초, 나갈 때까지 몇 초)"""
    r = t % sum(q[1] for q in TOUR)
    for d, n in TOUR:
        if r < n:
            return d, r, n - r
        r -= n


def HOLD(d: str) -> list:
    """한 동네에 붙여 둔 사본(입체): 머무는 시간보다 오래 보는 판정에서 걷는 규칙만 잰다"""
    return [(TOUR_JS, f'const NARR_TOUR = [["{d}", 600]]')] if STAGE == "iso" else []


def wait_home(P, d: str, need=66):
    """이야기꾼이 동네 d 에 need 초 더 있을 때로 시계를 옮긴다(입체). 옮겼으면 이웃이 제자리에 설 때까지 8초를 더 흘린다"""
    if STAGE != "iso":
        return
    t = P.ev("Date.now()") / 1000
    if tour_at(t)[0] == d and tour_at(t)[2] >= need:
        return
    s = next(i for i in range(1, 1200) if tour_at(t + i)[0] == d and tour_at(t + i)[2] >= need + 8.5)
    P.pg.clock.fast_forward(s * 1000)
    P.pg.wait_for_timeout(50)
    P.pg.clock.run_for(8000)
    until(P.pg, UP, tries=80)


def go_district(P, d: str, need=66):
    P.ev(f"document.querySelector('#pzMap [data-to={d}]').click()")
    P.pg.clock.run_for(1500)
    wait_home(P, d, need)


def spots_seq(w: list) -> list:
    return list(dict.fromkeys((x["n"]["slot"], x["n"]["leg"], x["n"]["spot"]) for x in w))


def seq_odd(two: list) -> list:
    """두 판의 걸음 순서에서 한쪽에만 있는 것(양끝 하나씩은 시계 차이 몫으로 봐준다)"""
    return [x for a, b in (two, two[::-1]) for x in a[1:-1] if x not in b]


def narrator_screen(C, browser, work: Path, cap: Path | None) -> None:
    G = "이야기꾼 (화면)"
    narr = {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening"), RP_DATE: narr_file(RP_DATE, LINES_RP)}
    site = make_site(work, "narr", narr=narr)
    bare = make_site(work, "bare")
    url, srv = serve(site)
    url0, srv0 = serve(bare)
    errs = []
    try:
        reqs = []
        runs = []
        for i in range(2):
            # 입체: 중앙에 들어오기 10초 전에 연다(중앙에 180초 있다). 시계를 건너뛰면 이웃의 걸음이 판마다 달라져 견줄 수 없다
            P = open_page(browser, url, "now", 1440, 900, wall=NOW_WALL - dt.timedelta(seconds=10) if STAGE == "iso" else None, **({"reqs": reqs} if i == 0 else {}))
            w = watch(P, 160 if STAGE == "iso" else 170)
            runs.append(w)
            errs += P.errs
            b0 = P.ev("Plaza.stats().bubblesOnStage")
            P.close()
        w = runs[0]
        P0 = Page(browser, url0 + "/?mode=now&motion=1", NOW_WALL)
        until(P0.pg, "Plaza.stats().bubblesOnStage > 0", tries=80)
        P0.pg.clock.run_for(9000)
        b1, n0 = P0.ev("Plaza.stats().bubblesOnStage"), P0.ev(NARR_JS)
        errs += P0.errs
        P0.close()
        C.check(G, "N4 이야기꾼은 .pz-agent 아님·말풍선이 이웃 안에 없음·.pz-bubble 아님, 말풍선 수 = 이야기 파일 없을 때",
                not any(x["narrIsAgent"] or x["inAgent"] or x["narrBubbles"] for x in w) and b0 == b1 and (n0 or {}).get("shown") is not True,
                f"말풍선 {b0}/{b1} · 이야기 없을 때 이야기꾼 {(n0 or {}).get('shown')}")
        nr = [u for u in reqs if "narration" in u]
        C.check(G, "N4 마디는 spectator/narration/ 에서만 읽는다(/public·/api 로 부른 이야기 0)",
                nr and all("/spectator/narration/" in u for u in nr) and not any("/public/" in u and "narr" in u for u in reqs), nr[:3])
        # 고른 순서(칸·걸음·마디·자리)는 똑같고, 자리 차이는 두 판의 시계 차이 × 걷는 빠르기(50px/s) + 그리는 간격 몫 4px 안
        # (clock.install 은 진짜 시간도 조금 섞여 흘러 두 판의 시각이 수십~백여 ms 어긋난다)
        # 처음·끝 표본에 걸친 걸음 하나는 시계 차이 때문에 한 판에만 보일 수 있어 양끝에서만 봐준다. 가운데는 하나라도 다르면 틀림
        # 순서는 두 판이 함께 본 시각까지만 견준다: 시계가 어긋난 만큼(~0.4초) 한 판이 더 본 끝에서 짧은 걸음이 둘 걸치면 하나로는 모자란다
        end = min(r[-1]["at"] for r in runs) - 200
        both = [[x for x in r if x["at"] <= end] for r in runs]
        picks = [list(dict.fromkeys((x["n"]["slot"], x["n"]["leg"], x["n"]["line"], x["n"]["spot"]) for x in r)) for r in both]
        sides = [list(dict.fromkeys((x["n"]["slot"], x["n"]["leg"], x["n"]["side"]) for x in r if x["n"]["talking"])) for r in both]
        # 0.5초보다 짧은 걸음(길모퉁이)은 한 판의 표본에만 걸릴 수 있다: 표본 하나에만 나온 걸음은 순서에서 빼고, 자리 차이(far)로 견준다
        once = [{k for k in set(q) if q.count(k) == 1} for q in ([(x["n"]["slot"], x["n"]["leg"]) for x in r] for r in both)]
        odd = [x for two in (picks, sides) for a, b, short in ((two[0], two[1], once[0]), (two[1], two[0], once[1])) for x in a[1:-1] if x not in b and x[:2] not in short]
        far = max(max(abs(p - q) for p, q in zip(a["n"]["pos"], b["n"]["pos"])) - 0.05 * abs(a["at"] - b["at"]) for a, b in zip(*runs))
        gap = max(abs(a["at"] - b["at"]) for a, b in zip(*runs))
        C.check(G, "N5 같은 자료·같은 시각에 연 두 번 = 고른 마디·자리·말풍선 쪽 순서가 같고, 시계 차이 몫을 뺀 자리 차이 4px 안(입체 160초, 앞 판 170초)", not odd and far <= 4,
                f"다른 것 {odd[:3]} · 걸음 {len(picks[0])}번 · 말풍선 {len(sides[0])}번 · 시계 차이 최대 {gap}ms · 그 몫을 뺀 자리 차이 최대 {far:.1f}px")
        west = []
        for _ in range(2):
            P = open_page(browser, url, "now", 1440, 900)
            go_district(P, "west", 96)
            west.append(spots_seq(watch(P, 90)))
            errs += P.errs
            P.close()
        C.check(G, "N5 고를 자리가 여럿인 빈 동네(시장)에서도 두 번의 걸음 순서가 같다(90초)", not seq_odd(west) and len(west[0]) >= 6, seq_odd(west)[:3] or f"걸음 {len(west[0])}번")
        seq = []
        for x in w:
            if not seq or seq[-1][0] != x["n"]["slot"]:
                seq.append((x["n"]["slot"], x["n"]["line"]))
        lines = [q[1] for q in seq]
        C.check(G, "N5 바로 앞 마디 되풀이 0, 이어진 칸 여덟 이상에 마디 여섯 이상", len(lines) >= 8 and all(a != b for a, b in zip(lines, lines[1:])) and len(set(lines)) >= 6, f"마디 {lines}")
        # N6: 폭·모드·동네마다 한 판
        got = {("1440", "now", "center"): judge_watch(w)}
        for vw, vh in ((1920, 1080), (1440, 900), (1280, 800), (1101, 800), (800, 900), (390, 844)):
            for mode in ("now", "replay"):
                ds = ("center", "west", "east") if vw in (1440, 1280, 390) else ("center",)
                P = open_page(browser, url, mode, vw, vh)
                if cap and vw in (1440, 1280, 390):
                    ok = shot_when(P, "walking", cap / f"{vw}-{mode}-1-walk.png")
                    ok2 = shot_when(P, "talking" if vw != 390 else "strip", cap / f"{vw}-{mode}-2-talk.png", tries=400)
                    print(f"    캡처 {vw} {mode}: 걷기 {ok} · 말하기 {ok2}", flush=True)
                for d in ds:
                    if d != "center":
                        go_district(P, d)
                    if (str(vw), mode, d) not in got:
                        wait_home(P, d)
                        got[(str(vw), mode, d)] = judge_watch(watch(P, 60))
                errs += P.errs
                P.close()
        for k, j in got.items():
            b = bad_watch(j)
            C.check(G, f"N6 {k[0]} {'지금' if k[1] == 'now' else '리플레이'} {dict(center='중앙', west='시장', east='샘정원')[k[2]]}: 숨지 않고 걸어 다님, 선 이웃과 몸·이름표 겹침 0, "
                       "말풍선 겹침·잘림 0, 마디가 말풍선이나 「이야기꾼」 띠에 늘 보임", not b, (str(b) + " · " if b else "") + brief(j))
        quiet = {k: j["talk"] for k, j in got.items() if k[2] != "center" and k[0] != "390"}
        C.check(G, "N6 빈 동네(시장·샘정원, PC)에선 말풍선으로 말한다: 판마다 60초 중 15초 이상", all(v >= 15 for v in quiet.values()), {"/".join(k): v for k, v in quiet.items()})
        C.check(G, "N6 폰은 무대 안 말풍선 0", all(j["talk"] == 0 for k, j in got.items() if k[0] == "390"), "")
        # 제 자리 ↔ 이웃 자리표·산책 장소 자리
        P = Page(browser, url + "/?mode=now&motion=0", NOW_WALL, motion=False)
        until(P.pg, UP, tries=80)
        st = P.ev("(() => { const s = Plaza.stats(); return {spots: s.narrSpots, slots: s.slots}; })()")
        P.run(1500)
        off = [P.ev(WATCH_JS)]
        P.run(65000)
        off.append(P.ev(WATCH_JS))
        errs += P.errs
        P.close()
        js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
        m = re.search(r"rumor: \{ spots: (?:ISO \? .*? : )?(\[\[.*?\]\]),", js)
        rumor = [[1376 + p[0], p[1]] for p in (json.loads(m.group(1).replace("E + ", "")) if m else [])]
        if STAGE == "iso":
            rumor = [[1376 + p[0], p[1]] for p in SEATS["east"]["slots"]["rumor"]]
        pts = [p for z in st["slots"].values() for p in z] + rumor
        near = [(d, sp, p) for d, sps in st["spots"].items() for sp in sps for p in pts if ((sp[0] - p[0]) ** 2 + (sp[1] - p[1]) ** 2) ** 0.5 < 70]
        C.check(G, "N6 제 자리는 모두 이웃 자리표(SLOTS)·산책 장소 자리에서 70 이상", not near and rumor, near[:3] or {d: len(v) for d, v in st["spots"].items()})
        a, b = off[0], off[1]
        C.check(G, "N8 연출 끔: 첫 마디(0)·같은 자리, 1분 지나도 그대로, 걷지 않음, 보임, 이웃과 겹침 0",
                a["n"]["line"] == b["n"]["line"] == 0 and a["n"]["pos"] == b["n"]["pos"] and not a["n"]["walking"] and not judge_watch([a] * 4)["touch"]
                and not judge_watch([a] * 4)["unread"] and a["vis"], {k: a["n"][k] for k in ("line", "spot", "side", "pos")})
        # 리플레이: at 이 지난 마디만
        P = open_page(browser, url, "replay", 1440, 900)
        res = {}
        for hm in ("02:00", "03:10", "09:30", "13:45", "22:00"):
            P.ev(f"Plaza.seek('{RP_DATE}T{hm}:00+09:00')")
            P.run(400)
            seen, n = set(), None
            on = lambda n: bool(n and (n.get("shown") or n.get("away")))   # 다른 동네에 가 있어도 마디는 띠로 이어진다
            for _ in range(5):
                n = P.ev(NARR_JS)
                if on(n):
                    seen.add(n["line"])
                P.pg.clock.run_for(19000)
            res[hm] = (on(n), sorted(seen), (n or {}).get("eligible"))
        errs += P.errs
        P.close()
        want = {"02:00": 0, "03:10": 1, "09:30": 2, "13:45": 4, "22:00": 5}
        ok = res["02:00"][0] is False and all(res[h][2] == want[h] and res[h][1] and all(i < want[h] for i in res[h][1]) for h in want if h != "02:00")
        C.check(G, "N7 리플레이: at 이 지난 마디만 고르고, 첫 at 전엔 안 보임", ok, res)
        # 어느 날 이야기인지: 자정이 지난 「지금」은 어제, 그날은 오늘, 리플레이는 날짜. 이틀 지난 이야기는 안 보인다
        days = {}
        for name, wall, q in (("오늘", NOW_WALL, "/?mode=now&motion=1"), ("어제", NOW_WALL + dt.timedelta(hours=9), "/?mode=now&motion=1"),
                              ("이틀 뒤", NOW_WALL + dt.timedelta(hours=33), "/?mode=now&motion=1")):
            P = Page(browser, url + q, wall)
            until(P.pg, "Plaza.stats().bubblesOnStage > 0", tries=80)
            P.pg.clock.run_for(9000)
            days[name] = P.ev("""(() => { const s = document.getElementById('pzNarrStrip'); return s.hidden ? null : [s.querySelector('.pz-nday').textContent, document.querySelector('#pzNarr .pz-nk').textContent]; })()""")
            errs += P.errs
            P.close()
        C.check(G, "N7 어느 날 이야기인지 띠와 말풍선에 적힌다(오늘·자정 뒤 어제), 이틀 지난 이야기는 안 보임",
                days == {"오늘": ["오늘 이야기", "📜 이야기꾼 · 오늘 이야기"], "어제": ["어제 이야기", "📜 이야기꾼 · 어제 이야기"], "이틀 뒤": None}, days)
        # 폰 띠
        P = open_page(browser, url, "now", 390, 844)
        ph = P.ev("""(() => { const s = document.getElementById('pzNarrStrip'), r = s.getBoundingClientRect();
          return {hidden: s.hidden, l: r.left, r: r.right, text: s.querySelector('.pz-nst').textContent, sw: document.documentElement.scrollWidth, line: Plaza.stats().narrator.line}; })()""")
        P.run(21000)
        t2 = P.ev("document.querySelector('#pzNarrStrip .pz-nst').textContent")
        errs += P.errs
        P.close()
        C.check(G, "N9 폰 390: 무대 아래 띠가 화면 안·가로 넘침 0, 띠 글 = 지금 마디, 다음 칸에 바뀜",
                not ph["hidden"] and ph["l"] >= 0 and ph["r"] <= 390 and ph["sw"] <= 390 and ph["text"] == LINES_NOW[ph["line"]] and t2 != ph["text"], {k: ph[k] for k in ("l", "r", "sw")})
        lurl, lsrv = serve(make_site(work, "narr_long", narr=LONG_NARR))
        murl, msrv = serve(make_site(work, "narr_long_m", narr=LONG_NARR, js_sub=[STRIP_FREE]))
        h, hm = strip_heights(browser, lurl), strip_heights(browser, murl)
        lsrv.shutdown()
        msrv.shutdown()
        C.check(G, "N11 띠 높이가 마디마다 같다(폰 390·PC 1280, 마디 일곱을 다 돌며, 마디 길이 8~70자)", all(len(v) == 1 for v in h.values()), h)
        C.check(G, "자 검사: 띠 높이 고정을 뺀 사본은 폰에서 마디마다 높이가 달라져 N11 이 틀림", len(hm[390]) > 1 and 0 not in hm[390], hm)
        x = html_probe(browser, make_site(work, "narr_html", narr=HTML_NARR))
        C.check(G, "N10 HTML 이 든 마디는 글자 그대로(말풍선·띠 안 요소 0, onerror 안 돎)", html_ok(x), x)
        C.check(G, "이야기꾼: 페이지 오류 0", not errs, errs[:2])
    finally:
        srv.shutdown()
        srv0.shutdown()


def pose_run(browser, site: Path, secs=100, vw=1440, vh=900, hold=None) -> tuple[list, list, list]:
    """빈 동네(샘정원)에서 secs 초를 본다 → (표본, 그림 응답, 페이지 오류). 말풍선으로도 띠로도 말하는 곳"""
    url, srv = serve(site)
    resps = []
    try:
        P = open_page(browser, url, "now", vw, vh, resps=resps)
        go_district(P, "east")
        w = watch(P, secs)
        errs = P.errs
        P.close()
        return w, [x for x in resps if "narrator/" in x[0]], errs
    finally:
        srv.shutdown()


PIC_DAYS = 30
PIC_JS = f"""() => {{ const k0 = Math.floor(Date.now() / 20000), n = {PIC_DAYS} * 4320, out = []; for (let i = 0; i < n; i++) out.push(Plaza.narrPicAt(k0 + i)); return {{k0, out}}; }}"""


def pose_long(browser, site: Path) -> dict:
    """칸 번호만으로 30일치(129,600칸) 말하는 동작을 뽑아 센다: 바로 앞 칸과 같은 그림(rep), 그 가운데 다섯 장 한 바퀴의 경계(edge), 그림마다 칸 수"""
    url, srv = serve(site)
    try:
        P = open_page(browser, url, "now", 1280, 800)
        x = P.ev(PIC_JS)
        seen = P.ev(WATCH_JS)
        P.close()
    finally:
        srv.shutdown()
    v, k0 = x["out"], x["k0"]
    rep = [k0 + i for i in range(1, len(v)) if v[i] == v[i - 1]]
    return {"n": len(v), "rep": len(rep), "edge": sum(k % 5 == 0 for k in rep), "cnt": {n: v.count(n) for n in sorted(set(v))},
            "same": seen["pose"]["strip"] == f"{v[seen['n']['slot'] - k0]}.webp"}


def pose_slots(w: list) -> dict:
    return {x["n"]["slot"]: x["pose"]["strip"] for x in w}


def pose_checks(C, browser, work: Path) -> None:
    """N12 동작 그림 여섯. 자 검사는 같은 판정에 깨뜨린 사본을 댄다"""
    G, T = "이야기꾼 (동작 그림)", pose_table()
    narr = {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}
    site = make_site(work, "pose", narr=narr, rev="abc123")
    shapes = pose_shapes(site)
    names = sorted(T["walk"] + T["talk"])
    C.check(G, "N12 문서 표: 걷기 하나, 말하기 다섯(서로 다르고 걷기와도 다름), 연출 끔 하나, 그림 파일 여섯과 같다",
            len(T["walk"]) == 1 and len(set(names)) == 6 and len(T["still"]) == 1 and T["still"][0] in names and [f"{n}.webp" for n in names] == sorted(shapes), T)
    xs = {k: (round((v["fx"] - 0.5) * 360, 1), round(v["fy"] * 360, 1), round((v["fy"] - v["top"]) * 360, 1)) for k, v in shapes.items()}
    C.check(G, "N12 그림 파일: 발 가운데·발바닥·몸 키가 여섯 장 모두 ±3/360 안", all(max(v[i] for v in xs.values()) - min(v[i] for v in xs.values()) <= 3 for i in range(3)), xs)
    # 메타데이터 0, 한 변 240, 여섯 장 합이 작다
    import struct
    meta, size = {}, 0
    for f in sorted((REPO / "images" / "gemini" / "narrator").glob("*.webp")):
        b, i = f.read_bytes(), 12
        size += len(b)
        while i + 8 <= len(b):
            tag, n = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
            if tag not in (b"VP8X", b"VP8 ", b"VP8L", b"ALPH"):
                meta[f.name] = tag.decode("latin-1")
            i += 8 + n + (n & 1)
    C.check(G, "N12 그림 파일: 메타데이터(EXIF·XMP·ICC·C2PA) 0, 여섯 장 합 200KB 아래", not meta and size < 200 * 1024, meta or f"{size // 1024}KB")
    w, resps, errs = pose_run(browser, site, 200)
    w2, _, e2 = pose_run(browser, site, 200)
    bad = pose_bad(w, T, shapes)
    walk, talk, strip_talk = sum(x["n"]["walking"] for x in w), sum(bool(x["bubble"]) for x in w), sum(x["n"]["mute"] for x in w)
    C.check(G, "N12 걷기 = 걷기 그림, 멈춰서 말하기(말풍선·띠) = 다섯 중 하나, 띠 = 그 마디의 그림", "표" not in bad and "칸 안" not in bad and walk and talk and strip_talk,
            bad.get("표", [])[:3] or f"표본: 걷기 {walk}·말풍선 {talk}·띠로 말함 {strip_talk}")
    a, b = pose_slots(w), pose_slots(w2)
    both = sorted(set(a) & set(b))
    C.check(G, "N12 이어진 마디에 같은 그림 0", "되풀이" not in bad and len(a) >= 9, bad.get("되풀이") or [a[k][:2] for k in sorted(a)])
    C.check(G, "N12 같은 시각이면 같은 그림(따로 연 두 화면)", len(both) >= 8 and all(a[k] == b[k] for k in both), f"{len(both)}칸")
    C.check(G, "N12 몸 키·발끝(옆·아래)이 앞 그림에서 ±1px, 걷기·말하기·좌우 뒤집힘 다", "자리" not in bad and {x["pose"]["flip"] for x in w} == {True, False},
            bad.get("자리", [])[:3] or {i: round(max(abs(pose_off(x, shapes)[k]) for x in w), 2) for k, i in enumerate(("옆", "아래", "키"))})
    C.check(G, "N12 표본마다 그림이 다 그려져 있다(빈 그림 0), 여섯 장 응답 200·주소에 판번호 ?v=, 404 0",
            "빈 그림" not in bad and {u.split("/")[-1] for u, _ in resps} == {f"{n}.webp?v=abc123" for n in names} and all(c == 200 for _, c in resps), sorted({(u.split("/")[-1], c) for u, c in resps}))
    cov = pose_cover(w, shapes)
    C.check(G, "N12 음표·반짝이가 제 말풍선·선 이웃 이름표·말풍선·구역 이름표를 1초 넘게 안 덮음", not cov, cov)
    # 폰: 크기·자리
    p, rp, e3 = pose_run(browser, site, 100, 390, 844)
    bp = pose_bad(p, T, shapes)
    C.check(G, "N12 폰 390 에서도 같은 판정(표·되풀이·자리 ±1px·빈 그림)", not bp, bp)
    # 하루 안에 다섯이 다: 07:00 부터 칸마다 한 표본, 40칸
    url, srv = serve(site)
    try:
        P = open_page(browser, url, "now", 1280, 800)
        many = []
        for _ in range(40):
            P.pg.clock.run_for(20000)
            many.append(P.ev(WATCH_JS))
        bare = P.ev("(() => ({n: Plaza.stats().bubblesOnStage}))()")
        errs += P.errs
        P.close()
        P = Page(browser, url + "/?mode=now&motion=0", NOW_WALL, motion=False)
        until(P.pg, UP, tries=80)
        still = []
        for _ in range(4):
            still.append(P.ev(WATCH_JS))
            P.run(21000)
        errs += P.errs
        P.close()
    finally:
        srv.shutdown()
    m = pose_slots(many)
    cnt = {n: sum(v == f"{n}.webp" for v in m.values()) for n in T["talk"]}
    C.check(G, "N12 40칸(13분) 안에 다섯이 모두 고르게(칸 수 / 5 의 ±2), 이어진 칸 되풀이 0", bare and len(m) >= 38 and all(abs(v - len(m) / 5) <= 2 for v in cnt.values())
            and all(m[k] != m[k + 1] for k in m if k + 1 in m), cnt)
    C.check(G, "N12 연출 끔: 한 장 고정(문서 표의 그림), 띠도 같은 그림, 자리 ±1px",
            all(x["pose"]["file"] == x["pose"]["strip"] == f"{T['still'][0]}.webp" and max(map(abs, pose_off(x, shapes))) <= 1 for x in still), [x["pose"]["file"] for x in still])
    lg = pose_long(browser, site)
    C.check(G, f"N12 {PIC_DAYS}일치 칸 번호 전부: 바로 앞 칸과 같은 그림 0, 다섯이 같은 수, 화면 그림 = 그 칸의 그림", lg["n"] == PIC_DAYS * 4320 and not lg["rep"] and sorted(lg["cnt"]) == sorted(T["talk"])
            and max(lg["cnt"].values()) - min(lg["cnt"].values()) <= 2 and lg["same"], lg)
    # 이야기가 없으면 여섯 장을 안 읽는다
    url, srv = serve(make_site(work, "pose_none"))
    try:
        rq = []
        P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL, reqs=rq)
        P.run(3000)
        P.close()
    finally:
        srv.shutdown()
    C.check(G, "N12 이야기가 없는 날은 동작 그림을 안 읽는다", rq and not any("narrator/" in u for u in rq), "")
    C.check(G, "N12 페이지 오류 0", not errs and not e2 and not e3, (errs + e2 + e3)[:2])

    # ── 자 검사 ──
    G = "이야기꾼 (동작 그림 자 검사)"
    js = {
        "걷기에 노래 그림을 쓰는 사본(화면 표만 바뀜)": ([('walk: "n3_hum"', 'walk: "n1_sing"')], "표"),
        "말하기 다섯에 걷기 그림이 섞인 사본": ([('talk: ["n1_sing",', 'talk: ["n3_hum",')], "표"),
        "그리는 때마다 무작위로 고르는 사본": ([("return NARR_PICS.talk[cyclePerm(n, \"pic\", c)[k - c * n]];", "return NARR_PICS.talk[Math.floor(Math.random() * n)];")], "칸 안"),
        "되풀이를 안 피하는 사본(칸마다 씨앗으로 따로 뽑기)": ([("return NARR_PICS.talk[cyclePerm(n, \"pic\", c)[k - c * n]];", "return NARR_PICS.talk[Math.floor(rng(`pic~${k}`)() * n)];")], "되풀이"),
        "여백을 안 뺀 사본(그림 상자 = 몸 키)": ([("const NARR_CANVAS = 360, NARR_PAD = 12", "const NARR_CANVAS = 360, NARR_PAD = 0")], "자리"),
        "옆 말풍선 기준 키를 처음 한 번만 정하는 사본": ([("if (WK.nh !== h) {", "if (NR.nh === undefined) {")], "자리"),
        "그림 주소가 틀린 사본": ([("img(`narrator/${name}.webp`)", "img(`narrator/${name}_x.webp`)")], "표"),
    }
    for i, (name, (sub, want)) in enumerate(js.items()):
        x, rs, _ = pose_run(browser, make_site(work, f"pose_m{i}", narr=narr, js_sub=sub), 400 if want == "되풀이" else 60)
        got = pose_bad(x, T, shapes)
        miss = sum(c == 404 for _, c in rs)
        C.check(G, f"{name} → 「{want}」 판정 틀림", want in got and (miss > 0) == ("주소" in name), {k: v[:2] for k, v in got.items()} | {"404": miss} if sys.version_info >= (3, 9) else str(got)[:200])

    lg = pose_long(browser, make_site(work, "pose_edge", narr=narr, js_sub=[("if (c > 0 && n > 1) { const q", "if (false) { const q")]))
    C.check(G, f"한 바퀴 경계에서 같은 그림을 피하는 규칙을 뺀 사본 → {PIC_DAYS}일치 되풀이 판정 틀림(모두 바퀴 경계)", lg["rep"] > 1000 and lg["edge"] == lg["rep"], lg)

    def raw(d: Path):   # 발 맞추기를 안 한 원본처럼: 속삭임 그림을 21/360 왼쪽으로
        from PIL import Image
        im = Image.open(d / "n5_whisper.webp").convert("RGBA")
        o = Image.new("RGBA", im.size, (0, 0, 0, 0))
        o.paste(im, (-14, 0))
        o.save(d / "n5_whisper.webp", "WEBP", lossless=True)
    ms = make_site(work, "pose_raw", narr=narr, pics=raw)
    x, _, _ = pose_run(browser, ms, 200)
    got = pose_bad(x, T, pose_shapes(ms))
    C.check(G, "발 맞추기를 안 한 그림(속삭임이 옆으로 21/360)을 끼운 사본 → 「자리」 판정 틀림, 그 그림만", "자리" in got and all("n5_whisper" in v for v in got["자리"]), got.get("자리", [])[:2])
    # 자리 셈이 그림 폭을 쓰면(음표까지 몸) 고르는 자리가 달라진다: 붐비는 중앙에서 앞 판(그림 한 장)과 걸음이 같아야 한다
    routes = {}
    for name, sub in (("지금 판", []), ("그림 한 장", [("    if (!e || !x || e === x[where]) return e;", "    return e;")]),
                      ("그림 폭으로 재는 사본", [("w = h * NARR_BODY_W / 2;", "w = r.width / 2;")])):
        url, srv = serve(make_site(work, f"pose_r{len(routes)}", narr=narr, js_sub=sub))
        try:
            P = open_page(browser, url, "now", 1280, 800)
            seq = [P.ev(NARR_JS) for _ in range(240) if P.pg.clock.run_for(500) is None]
            P.close()
        finally:
            srv.shutdown()
        routes[name] = list(dict.fromkeys((n["slot"], n["leg"], n["spot"]) for n in seq))
    odd = {k: [x for x in v[1:-1] if x not in routes["그림 한 장"]] for k, v in routes.items()}
    C.check("이야기꾼 (동작 그림)", "N12 몸 기준 자리 셈: 걸음 순서가 그림 한 장일 때와 같다(붐비는 중앙 120초)", not odd["지금 판"] and len(routes["지금 판"]) >= 8, odd["지금 판"][:3] or f"걸음 {len(routes['지금 판'])}번")
    C.check(G, "그림 폭으로 자리를 재는 사본 → 걸음 순서가 달라진다", bool(odd["그림 폭으로 재는 사본"]), odd["그림 폭으로 재는 사본"][:3])


HTML_TEXT = '<img src=x onerror="window.__hit=1"> <b>굵은</b> 글자를 그대로 적었어요'
HTML_NARR = {"2026-09-26": narr_file("2026-09-26", [f"{HTML_TEXT} {i}" for i in "가나다라마"], "evening")}


LONG_NARR = {"2026-09-26": narr_file("2026-09-26", [("분수 앞이 붐볐어요 이웃 여럿이 모여 앉아 캐럴 이야기를 길게 나누다가 저마다 좋아하는 노래를 하나씩 꺼내 놓고 웃었어요 그날 저녁에요 정말로"[:n - 1] + str(i))
                                                       for i, n in enumerate((11, 70, 24, 45, 12, 68, 35))], "evening")}
STRIP_FREE = ("strip.style.minHeight = `${Math.ceil(h)}px`;", "")


def html_probe(browser, site: Path) -> dict:
    url, srv = serve(site)
    try:
        P = open_page(browser, url, "now", 1280, 800)
        P.run(1000)
        x = P.ev("""(() => { const q = [...document.querySelectorAll('#pzNarr .pz-nt, #pzNarrStrip .pz-nst')];
          return {kids: q.map((e) => e.children.length), text: q.map((e) => e.textContent), hit: window.__hit || 0}; })()""")
        P.close()
        return x
    finally:
        srv.shutdown()


def html_ok(x: dict) -> bool:
    return x["kids"] == [0, 0] and not x["hit"] and all(t.startswith(HTML_TEXT) for t in x["text"])


def strip_heights(browser, url: str) -> dict:
    out = {}
    for vw, vh in ((390, 844), (1280, 800)):
        P = open_page(browser, url, "now", vw, vh)
        seen, hs = set(), set()
        for _ in range(16):
            seen.add(P.ev(NARR_JS)["line"])
            hs.add(P.ev("Math.round(document.getElementById('pzNarrStrip').getBoundingClientRect().height)"))
            P.pg.clock.run_for(20000)
        P.close()
        out[vw] = sorted(hs) if len(seen) >= 6 else [f"마디 {len(seen)}개만 봄", 0]
    return out


NO_PASS = [("&& !(at && B.pass.some(", "&& !(false && B.pass.some(")]
# 산책 칸이 바뀌는 순간 모두가 서성이던 중으로 만든 자료(어느 이웃이 그때 서성이는지는 판마다 달라서)
ALL_PACING = [("    const list = S.nowOrder || [];\n", "    const list = S.nowOrder || [];\n    for (const f of list) f.pace = true;\n")]
KEEP_PACE = [("> 40) f.pace = null;", "> 40) f.pace = f.pace;")]


def long_walks(w: list) -> list:
    """[(이웃, 이어 걸은 거리, 그 가운데 잔걸음(40px/s 아래)으로 이어 간 가장 긴 거리)…] 60px 넘게 이어 걸은 것만. 창 양끝에 걸친 걸음은 안 센다.
    평균 빠르기로 재지 않는다: 칸이 바뀌기 직전의 서성이기(±22)가 산책에 바로 이어지면 멀쩡한 걸음도 평균이 느려진다. 문(한 표본에 200px 넘게)은 거리에서 뺀다.
    입체는 떠난 곳에서 60px 넘게 멀어진 적이 있는 걸음만 센다: 제자리 서성이기(±22) 두 번이 쉬지 않고 이어지면 합이 60px 를 넘어 산책으로 잘못 읽힌다"""
    out, run = [], {}
    for i in range(1, len(w)):
        a, b = ({q["id"]: q for q in x["A"]} for x in (w[i - 1], w[i]))
        sec = (w[i]["at"] - w[i - 1]["at"]) / 1000
        for k in a.keys() & b.keys():
            d = ((a[k]["x"] - b[k]["x"]) ** 2 + (a[k]["y"] - b[k]["y"]) ** 2) ** 0.5
            if d > 3:
                r = run.setdefault(k, {"all": 0.0, "slow": 0.0, "most": 0.0, "i": i, "from": a[k], "far": 0.0})
                r["far"] = max(r["far"], ((b[k]["x"] - r["from"]["x"]) ** 2 + (b[k]["y"] - r["from"]["y"]) ** 2) ** 0.5)
                if d < 200:
                    r["all"] += d
                    r["slow"] = r["slow"] + d if d / sec < 40 else 0.0
                    r["most"] = max(r["most"], r["slow"])
            elif k in run:
                r = run.pop(k)
                if r["all"] > 60 and r["i"] > 1 and (STAGE != "iso" or r["far"] > 60):
                    out.append((k[-4:], round(r["all"]), round(r["most"])))
    return out


def pass_checks(C, browser, work: Path) -> None:
    """N13 산책으로 걷는 이웃과 말풍선: 「지금」 산책은 2분 칸이 바뀔 때 한꺼번에 나서므로 네 칸(8분) 넘게 잰다.
    입체의 샘·정원은 10분 뒤에 연 화면도 잰다(12-28): 자리표가 바뀌자 고장 사본이 첫 화면에서는 어쩌다 한 번도 안 닿았다(다섯 번에 한 번만 3초). 문턱 1초는 그대로고 제품도 늘린 화면까지 통과해야 한다"""
    G, narr, R = "이야기꾼 (걷는 이웃)", {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}, {}
    for name, sub in (("지금 판", []), ("사본", NO_PASS)):
        R[name], errs = {}, []
        for d, late in (("center", 0), ("east", 0), *((("east", 600),) if STAGE == "iso" else ())):
            url, srv = serve(make_site(work, f"pass_{len(sub)}", narr=narr, js_sub=[*sub, *HOLD(d)], snap_fn=quiet_snapshot))
            try:
                P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL + dt.timedelta(seconds=late))
                until(P.pg, "!!Plaza.stats().narrator", tries=80)
                if d != "center":
                    P.ev(f"document.querySelector('#pzMap [data-to={d}]').click()")
                    P.pg.clock.run_for(1500)
                until(P.pg, UP, tries=80)
                P.pg.clock.run_for(8000)
                R[name][d, late] = passed_by(watch(P, 500))
                errs += P.errs
                P.close()
            finally:
                srv.shutdown()
        if name == "지금 판":
            C.check(G, "N13 페이지 오류 0", not errs, errs[:2])
    tot = {k: {q: round(sum(v[d][q] for d in v), 1) for q in ("talk", "hit", "other")} for k, v in R.items()}
    C.check(G, "N13 말풍선이 뜰 때 이미 걷던 이웃이 그 말풍선에 닿은 시간 1초 아래(중앙·동쪽 500초씩, 입체의 동쪽은 두 번), 말풍선은 60초 넘게 뜸", tot["지금 판"]["hit"] <= 1 and tot["지금 판"]["talk"] > 60, tot["지금 판"])
    C.check("이야기꾼 (자 검사)", "지나갈 길을 안 보는 사본 → N13 틀림", tot["사본"]["hit"] > 1, tot["사본"])
    L = {}
    for name, sub in (("지금 판", ALL_PACING), ("사본", ALL_PACING + KEEP_PACE)):
        url, srv = serve(make_site(work, f"pace_{len(sub)}", js_sub=sub, snap_fn=quiet_snapshot))
        try:
            P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL)
            until(P.pg, "Plaza.stats().stands.length > 0", tries=100)
            P.run(8000)
            L[name] = long_walks(watch(P, 480))
            P.close()
        finally:
            srv.shutdown()
    slow = {k: [x for x in v if x[2] > 60] for k, v in L.items()}
    C.check(G, "N14 서성이던 이웃도 산책에 나서면 보통 걸음(이어 걸은 길 가운데 잔걸음 40px/s 아래로 이어 간 거리 60px 안, 8분)", len(L["지금 판"]) >= 5 and not slow["지금 판"], slow["지금 판"][:4] or f"{len(L['지금 판'])}번, 잔걸음 최장 {max((x[2] for x in L['지금 판']), default=0)}px")
    C.check("이야기꾼 (자 검사)", "서성이던 걸음을 안 푸는 사본 → N14 틀림", bool(slow["사본"]), slow["사본"][:3])


NOTICE_WORDS = ("instagram", "인스타", "ai_smallvillage")   # 광장 밖 안내: 관람자 화면(web/plaza.js·plaza.css)에만 있어야 한다


def outside(resps: dict) -> list[str]:
    """N16: 응답·파일 글 안에 광장 밖 계정 글자가 있으면 그 이름"""
    return [k for k, t in resps.items() if any(w in t.lower() for w in NOTICE_WORDS)]


PICK_JS = """(n) => { const k0 = Math.floor(Date.now() / 20000), out = []; for (let i = 0; i < n; i++) { const x = Plaza.narrPickAt(k0 + i); out.push([x.line, x.notice]); } return {k0, out}; }"""
LINK_JS = """() => { const a = document.getElementById('pzOutLink'); if (!a) return null; const r = a.getBoundingClientRect(), w = document.getElementById('pzWrap').getBoundingClientRect(), s = document.getElementById('pzNarrStrip'),
  c = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
  return {href: a.href, target: a.target, rel: a.rel, text: a.textContent, kids: a.querySelectorAll('img, svg, iframe').length, l: r.left, r: r.right, h: r.height, w: r.width, below: r.top >= w.bottom - 1,
    inStrip: s.contains(a), strip: !s.hidden, opa: +getComputedStyle(a).opacity, sw: document.documentElement.scrollWidth, vw: innerWidth}; }"""
TAP_JS = "(() => { const a = document.getElementById('pzOutLink'); a.scrollIntoView({block: 'center'}); const r = a.getBoundingClientRect(), e = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return !!e && a.contains(e); })()"
HEAD_JS = "(() => ({day: document.querySelector('#pzNarrStrip .pz-nday').textContent, nk: document.querySelector('#pzNarr .pz-nk').textContent, text: document.querySelector('#pzNarrStrip .pz-nst').textContent, nt: document.querySelector('#pzNarr .pz-nt').textContent}))()"


def notice_day_bad(x: dict, n_lines: int) -> dict:
    """하루치 칸 [(마디, 안내)] 판정: 안내 간격·이어짐·같은 문구, 이야기 되풀이(안내를 사이에 둔 것까지)·고르기"""
    v, bad = x["out"], {}
    at = [i for i, q in enumerate(v) if q[1] is not None]
    gaps = {b - a for a, b in zip(at, at[1:])}
    if gaps != {9}:
        bad["간격"] = sorted(gaps)[:4]
    ns = [v[i][1] for i in at]
    if any(a == b for a, b in zip(ns, ns[1:])):
        bad["같은 안내"] = sum(a == b for a, b in zip(ns, ns[1:]))
    if len(set(ns)) < 3 or max(map(ns.count, set(ns))) - min(map(ns.count, set(ns))) > 1:
        bad["안내 고르기"] = {q: ns.count(q) for q in sorted(set(ns))}
    st = [q[0] for q in v if q[1] is None]
    if any(q is None for q in st) or any(a == b for a, b in zip(st, st[1:])):
        bad["마디 되풀이"] = sum(a == b for a, b in zip(st, st[1:]))
    cnt = [st.count(q) for q in range(n_lines)]
    if max(cnt) - min(cnt) > 2:
        bad["마디 고르기"] = cnt
    return bad


def notice_seq(P, slots: int) -> dict:
    """칸마다 한 번 본다 → {칸: (마디, 안내, 머리 글자들)}"""
    out = {}
    for _ in range(slots):
        n, h = P.ev(NARR_JS), P.ev(HEAD_JS)
        out[n["slot"]] = (n["line"], n["notice"], h)
        P.pg.clock.run_for(20000)
    return out


def notice_seq_bad(q: dict, texts: list) -> dict:
    """안내 칸은 머리 글자가 「광장 밖 소식」이고 「이야기」 날짜가 없다. 이야기 칸은 그 반대. 띠 글 = 말풍선 글"""
    bad = {}
    for k, (line, notice, h) in q.items():
        want = ("광장 밖 소식", "📜 이야기꾼 · 광장 밖 소식") if notice is not None else ("오늘 이야기", "📜 이야기꾼 · 오늘 이야기")
        if (h["day"], h["nk"]) != want:
            bad.setdefault("머리", []).append((k, h["day"], h["nk"]))
        if h["text"] != h["nt"] or (notice is None) != (h["text"] in texts) or (notice is not None and not outside({"x": h["text"]})):
            bad.setdefault("글", []).append((k, h["text"][:20]))
    ks = sorted(q)
    if any(q[a][:2] == q[b][:2] for a, b in zip(ks, ks[1:]) if b == a + 1):
        bad["되풀이"] = [q[k][:2] for k in ks]
    return bad


def notice_checks(C, browser, work: Path, cap: Path | None = None) -> None:
    """N15 광장 밖 안내 마디와 무대 아래 링크(문서 6절). 자 검사는 같은 판정에 깨뜨린 사본을 댄다"""
    G, GM = "이야기꾼 (광장 밖 안내)", "이야기꾼 (광장 밖 안내 자 검사)"
    narr = {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening"), RP_DATE: narr_file(RP_DATE, LINES_RP)}
    errs, reqs = [], []

    def on(name, fn, sub=(), data=narr):
        url, srv = serve(make_site(work, name, narr=data, js_sub=sub))
        try:
            return fn(url)
        finally:
            srv.shutdown()

    def day(url):
        P = open_page(browser, url, "now", 1280, 800)
        x = P.ev(PICK_JS, 4320)
        P.close()
        return x

    def opened(late, slots=5):
        """연 시각을 늦춰(초) 그 칸이나 다음 칸이 안내 칸이게 한다"""
        def fn(url):
            P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL + dt.timedelta(seconds=late), reqs=reqs)
            until(P.pg, UP, tries=80)
            P.pg.clock.run_for(3000)
            q = notice_seq(P, slots)
            errs.extend(P.errs)
            P.close()
            return q
        return fn

    def replay(url):
        P = open_page(browser, url, "replay", 1280, 800, hm="21:30", reqs=reqs)
        q = {}
        for _ in range(12):
            n = P.ev(NARR_JS)
            q[n.get("slot")] = (n.get("line"), n.get("notice"))
            P.pg.clock.run_for(20000)
        k = P.ev(LINK_JS)
        errs.extend(P.errs)
        P.close()
        return q, k

    def still(url):
        P = Page(browser, url + "/?mode=now&motion=0", NOW_WALL, motion=False, reqs=reqs)
        until(P.pg, UP, tries=80)
        q = set()
        for _ in range(12):
            n = P.ev(NARR_JS)
            q.add((n["line"], n["notice"]))
            P.pg.clock.run_for(20000)
        k = P.ev(LINK_JS)
        P.close()
        return q, k
    n = len(LINES_NOW)
    x = on("nt", day)
    bad = notice_day_bad(x, n)
    C.check(G, "N15 하루 4,320칸: 안내는 꼭 아홉 칸(3분)마다 한 칸, 네 문구 고르게·바로 앞과 다름, 안내를 사이에 두고도 같은 마디 되풀이 0, 마디도 고르게", not bad, bad or f"안내 {sum(q[1] is not None for q in x['out'])}칸")
    a, b, c = on("nt", opened(0, 12)), on("nt", opened(40, 11)), on("nt", opened(20, 11))
    k0 = min(a)
    see = {k: v[:2] for k, v in a.items()}
    nots = [k for k, v in a.items() if v[1] is not None]
    bad = notice_seq_bad(a, LINES_NOW)
    C.check(G, "N15 화면에서도 아홉 칸 간격, 안내 칸의 머리 글자는 「광장 밖 소식」(말풍선·띠), 이야기 칸은 「오늘 이야기」, 글도 맞음", not bad and nots == [k0 + 2, k0 + 11], bad or see)
    late = {"안내 칸에 연 화면": b, "안내 바로 앞 칸에 연 화면": c}
    soon = {q: [v[q2][:2] for q2 in sorted(v)[:2]] for q, v in late.items()}
    C.check(G, "N15 화면을 연 칸과 다음 칸에선 안내를 안 하고(그 칸도 앞뒤와 다른 이야기), 그다음부터는 먼저 연 화면과 똑같다",
            all(v[1] is None for q in soon.values() for v in q) and not any(notice_seq_bad(v, LINES_NOW) for v in late.values())
            and all(v[k][:2] == a[k][:2] for v in late.values() for k in sorted(v)[2:] if k in a) and all(any(q[1] is not None for q in v.values()) for v in late.values()), soon)
    (rq, rk), (sq, sk) = on("nt", replay), on("nt", still)
    C.check(G, "N15 리플레이 12칸·연출 끔 12칸에는 안내가 없다", all(v[1] is None for v in rq.values()) and len(rq) >= 11 and sq == {(0, None)}, (rq, sorted(sq)))

    # 링크: 폭 셋, 이야기가 있을 때·없을 때, 리플레이·연출 끔
    data_of = [True]

    def links(url):
        out = {}
        for vw, vh in ((1440, 900), (1280, 800), (390, 844)):
            P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL, vw=vw, vh=vh, phone=vw <= 700, reqs=reqs)
            if data_of[0]:
                until(P.pg, UP, tries=80)
            P.pg.clock.run_for(3000)
            out[vw] = {**(P.ev(LINK_JS) or {}), "tap": bool(P.ev("!!document.getElementById('pzOutLink')")) and P.ev(TAP_JS)}
            P.close()
        return out

    def link_bad(k, vw, strip=True):
        if not k or "href" not in k:
            return "없음"
        return [w for w, ok in {"주소": k["href"] == "https://www.instagram.com/ai_smallvillage/", "새 탭": k["target"] == "_blank" and "noopener" in k["rel"].split(), "글자만": k["kids"] == 0 and "@ai_smallvillage" in k["text"],
                                "크기": k["h"] >= (44 if vw <= 700 else 36) and k["w"] >= 44, "무대 아래": k["below"] and not k["inStrip"], "화면 안": k["l"] >= 0 and k["r"] <= k["vw"] and k["sw"] <= k["vw"],
                                "안 옅음": k["opa"] == 1, "띠": k["strip"] == strip, "눌림": k.get("tap", True)}.items() if not ok]
    got = {"있음": on("nt", links)}
    data_of[0] = False
    got["없음"] = on("nt_none", links, data=None)
    data_of[0] = True
    lb = {(h, vw): link_bad(k, vw, h == "있음") for h, v in got.items() for vw, k in v.items()}
    lb.update({("리플레이", 1280): link_bad(rk, 1280), ("연출 끔", 1440): link_bad(sk, 1440)})
    C.check(G, "N15 링크: 1440·1280·폰 390, 이야기 있을 때·없을 때, 리플레이, 연출 끔 모두 보임·주소·새 탭·noopener·글자만·폰 44px·무대 밖·가로 넘침 0·눌림", not any(lb.values()), {k: v for k, v in lb.items() if v} or {f"{h} {vw}": f"{k['w']:.0f}x{k['h']:.0f}" for h, v in got.items() for vw, k in v.items()})
    ext = [u for u in reqs if outside({"u": u.split("?")[0]})]
    C.check(G, "N15 인스타그램으로 나가는 요청 0(스크립트·그림·글꼴), 페이지 오류 0", reqs and not ext and not errs, ext[:2] or errs[:2] or f"요청 {len(reqs)}개")
    # 겹침: 안내만 말하는 사본으로 붐비는 중앙과 빈 동네를 잰다(판정은 N6 과 같다)
    ALWAYS = [("const NARR_NOTICE_EVERY = 9", "const NARR_NOTICE_EVERY = 1")]

    def crowd(url):
        out = {}
        for vw, vh in ((1440, 900), (1280, 800), (390, 844)):
            P = open_page(browser, url, "now", vw, vh)
            P.pg.clock.run_for(40000)
            for d in ("center", "east"):
                if d != "center":
                    go_district(P, d)
                w = watch(P, 80)
                out[(vw, d)] = (judge_watch(w), all(x["n"]["notice"] is not None for x in w))
            if cap:
                go_district(P, "center")
                if vw != 390:
                    go_district(P, "east")   # 시험 자료의 중앙은 붐벼 말풍선 자리가 없다(띠로 말한다)
                shot_when(P, "talking" if vw != 390 else "strip", cap / f"notice-{vw}.png", tries=600)
            errs.extend(P.errs)
            P.close()
        return out
    cw = on("nt_always", crowd, ALWAYS)
    cb = {k: bad_watch(j) for k, (j, _) in cw.items()}
    C.check(G, "N15 안내만 말하게 한 사본에서 N6 판정: 1440·1280·390 × 중앙·샘정원 80초씩 겹침·잘림 0, 늘 보임, 걸어 다님", all(v for _, v in cw.values()) and not any(cb.values()), {k: v for k, v in cb.items() if v} or {f"{k[0]} {k[1]}": f"말풍선 {j['talk']}초" for k, (j, _) in cw.items()})
    C.check(G, "N15 안내도 말풍선으로 뜬다(PC 샘정원, 80초 중 15초 이상)", all(cw[(vw, "east")][0]["talk"] >= 15 for vw in (1440, 1280)), "")

    # ── 자 검사 ──
    m = notice_day_bad(on("nt_m1", day, ALWAYS), n)
    C.check(GM, "칸마다 안내인 사본 → 「간격」 틀림", "간격" in m, m)
    m = notice_day_bad(on("nt_m2", day, [("q - Math.floor(q / NARR_NOTICE_EVERY)", "q")]), n)
    C.check(GM, "안내 칸을 안 빼고 이야기를 세는 사본 → 「마디 되풀이」 틀림", "마디 되풀이" in m, m)
    m = notice_day_bad(on("nt_m3", day, [('return cyclePerm(n, "notice", c)[m - c * n];', "return Math.floor(rng(`notice~${m}`)() * n);")]), n)
    C.check(GM, "안내 문구를 칸마다 따로 뽑는 사본 → 「같은 안내」 틀림", "같은 안내" in m, m)
    m = on("nt_m4", opened(40, 3), [("if (k >= first + 2)", "if (true)")])
    m2 = on("nt_m5", opened(20, 3), [("if (k >= first + 2)", "if (k >= first + 1)")])
    C.check(GM, "연 칸(첫 사본)·다음 칸(둘째 사본)을 안 거르는 사본 → 「연 칸과 다음 칸」 판정 틀림", m[min(m)][1] is not None and m2[min(m2) + 1][1] is not None, ([v[:2] for v in m.values()], [v[:2] for v in m2.values()]))
    m = notice_seq_bad(on("nt_m6", opened(0, 4), [("st.notice === null ? `${day} 이야기` : NARR_NOTICE_HEAD", "`${day} 이야기`")]), LINES_NOW)
    C.check(GM, "안내에도 「오늘 이야기」라고 적는 사본 → 「머리」 틀림", "머리" in m, m)
    m, _ = on("nt_m7", replay, [('if (S.mode === "replay") return { line: narrLineAt(about, k, elig), notice: null };', "")])
    C.check(GM, "리플레이에서도 안내하는 사본 → 리플레이 판정 틀림", any(v[1] is not None for v in m.values()), "")
    m = notice_seq_bad(on("nt_m8", opened(0, 4), [("return cyclePerm(n, \"notice\", c)[m - c * n];", "return 9;"), ("NARR_NOTICES[st.notice])", "NR.cur.lines[0].text)")]), LINES_NOW)
    C.check(GM, "안내 칸에 이야기 글을 넣은 사본 → 「글」 틀림", "글" in m, m)
    m = on("nt_m9", links, [(' target="_blank" rel="noopener"', ' target="_blank"'), ("인스타그램 <b>", '<img src="https://www.instagram.com.invalid/x.png" alt="">인스타그램 <b>')])
    lb = {vw: link_bad(k, vw) for vw, k in m.items()}
    C.check(GM, "noopener 를 빼고 인스타 그림을 붙인 사본 → 링크 판정(새 탭·글자만)과 요청 판정 틀림", all("새 탭" in v and "글자만" in v for v in lb.values()) and any(outside({"u": u}) for u in reqs), lb)
    m = on("nt_m10", links, [('<div class="pz-nrow"><div class="pz-narrstrip"', '<div class="pz-nrow" style="font-size:9px"><style>#pzOutLink{min-height:20px!important}</style><div class="pz-narrstrip"')])
    C.check(GM, "링크를 낮게(20px) 만든 사본 → 「크기」 틀림", all("크기" in (link_bad(k, vw) or []) for vw, k in m.items()), {vw: round(k["h"]) for vw, k in m.items()})


# 시장에서 씨앗에 가장 가까운 처음 자리를 드나드는 길을 다 막는다: 폰 리플레이 중앙에서 이웃 둘과 확대 단추가 [900, 725] 를 그렇게 막는 때가 있었다(12-25: 13번에 두세 번꼴로 60초 내내 서 있음).
# 중앙은 설 자리가 두 곳만 남는 때가 있어(그때 하나를 막으면 남은 하나도 갈 데가 없다) 처음에 아홉 곳인 시장에서 본다.
# 다른 자리에서 걷기 시작하면 막음을 푼다: 이웃이 들어차 설 자리가 둘만 남았을 때 시험이 만든 막다른 길에 서지 않게
START_TRAP = [("sort((x, y) => far(x) - far(y));\n        // 나갈 길이", "sort((x, y) => far(x) - far(y));\n        if (d === 'west' && !window.__trap) { window.__trap = String(all[0]); window.__trapOf = all.length; }\n        // 나갈 길이"),
              ("function narrPathClear(a, b, All) {\n", "function narrPathClear(a, b, All) {\n    if ([String(a), String(b)].includes(window.__trap)) return false;\n"),
              ("    st.leg += 1;\n", "    st.leg += 1;\n    if (window.__trap && String(st.p) !== window.__trap) window.__trap = 'left';\n")]
NO_WAYS = [("can = ways.length ? ways : all;", "can = all;")]
# 입체는 자리 고르는 길이 따로다(isoNarrStart·isoNarrCells). 첫 자리를 정하는 때는 자료가 오는 순서에 따라 달라, 그 함수를 화면에서 직접 불러 잰다:
# 고른 칸을 드나드는 길을 다 막고 다시 고르게 하면 나갈 길이 있는 다른 칸을 골라야 한다
START_TRAP_ISO = [("    const way = (p, s = a) => { if (", "    const way = (p, s = a) => { if ([String(s), String(p)].includes(window.__trap)) return false; if ("),
                  ("  function narrChoose(about, d, k, leg, a, said, now) {\n", "  window.__startTest = () => { const r = isoAt(0, DISTRICTS[0].iso.narr[0]), B = narrBoxes(), n = isoNarrCells('west', r, false, B).length; window.__trap = null; const a = isoNarrStart('west', r, B); "
                   "window.__trap = String(a); const b = isoNarrStart('west', r, B), out = isoNarrCells('west', b, true, B).length, go = isoNarrChoose('trap', 'west', 0, 0, b, true, Date.now(), B), far = go.i === null ? 0 : Math.round([go.p, ...(go.via || [])].reduce((m, q) => Math.max(m, Math.hypot(q[0] - b[0], q[1] - b[1])), 0)); window.__trap = null; return { cells: n, a, b, out, far }; };\n  function narrChoose(about, d, k, leg, a, said, now) {\n")]
# PC 는 칸을 고를 때부터 한 걸음도 못 나갈 칸을 뒤로 미룬다(roomy). 사본은 두 보호를 다 뺀다
NO_WAYS_ISO = [("    if (S.phone && (!open.seen || ", "    if (false && (!open.seen || "), ("from = can.length ? can : list;", "from = list;"), ("if (S.phone || roomy(p)) out.push(p);", "if (true) out.push(p);")]


def start_checks_iso(C, browser, work: Path) -> None:
    R, narr = {}, {RP_DATE: narr_file(RP_DATE, LINES_RP), "2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}
    for name, sub in (("지금 판", START_TRAP_ISO), ("사본", START_TRAP_ISO + NO_WAYS_ISO)):
        url, srv = serve(make_site(work, f"trapi_{len(sub)}", narr=narr, js_sub=sub))
        try:
            for vw, vh in ((390, 844), (1280, 800)):
                P = open_page(browser, url, "replay", vw, vh)
                go_district(P, "west")
                R[name, vw] = P.ev("window.__startTest()")
                P.close()
        finally:
            srv.shutdown()
    # 폰은 보이는 칸이 적어 다른 칸이 없을 수 있다(12-27 상인이 선 시장). 그때는 이웃을 돌아 걷는 길로 120px 넘게 걸어 나가야 한다
    ok = lambda q: q["cells"] >= 2 and (q["b"] != q["a"] and q["out"] > 0 or q["far"] >= 120)
    C.check("이야기꾼 (화면)", "N6 리플레이 시장(폰·PC): 나갈 길이 막힌 자리가 씨앗에서 가장 가까우면 나갈 길이 있는 다른 자리에서 시작한다", all(ok(R["지금 판", v]) for v in (390, 1280)), R)
    C.check("이야기꾼 (자 검사)", "처음 자리에서 나갈 길을 안 보는 사본 → 위 판정 틀림", not any(ok(R["사본", v]) for v in (390, 1280)), {v: R["사본", v] for v in (390, 1280)})


def start_checks(C, browser, work: Path) -> None:
    if STAGE == "iso":
        return start_checks_iso(C, browser, work)
    R, narr = {}, {RP_DATE: narr_file(RP_DATE, LINES_RP), "2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}
    spots = []
    for name, sub in (("지금 판", START_TRAP), ("사본", START_TRAP + NO_WAYS)):
        url, srv = serve(make_site(work, f"trap_{len(sub)}", narr=narr, js_sub=sub))
        try:
            P = open_page(browser, url, "replay", 390, 844)
            go_district(P, "west")
            R[name] = judge_watch(watch(P, 60))
            spots.append(P.ev("window.__trapOf || 0"))
            P.close()
        finally:
            srv.shutdown()
    C.check("이야기꾼 (화면)", "N6 폰 리플레이 시장: 나갈 길이 막힌 자리가 씨앗에서 가장 가까워도 걸어 다닌다(60초, 설 자리 셋 이상)", not bad_watch(R["지금 판"]) and min(spots) >= 3, f"{bad_watch(R['지금 판'])} · 설 자리 {spots} · " + brief(R["지금 판"]))
    C.check("이야기꾼 (자 검사)", "처음 자리에서 나갈 길을 안 보는 사본 → N6 「걸어 다님」 틀림", bool(bad_watch(R["사본"])), brief(R["사본"]))


def packed_snapshot(snap: dict):
    """게시판 열셋 + 분수 하나, 말풍선 없음, 마지막 행 50분 전(산책도 한다). 12-26 공개 화면이 이런 모양이었고 시험 자료(열한 명, 여러 구역)로는 이야기꾼이 갇히는 것을 못 잡았다"""
    P, gen = snap["plaza"], dt.datetime.fromisoformat(snap["generated"])
    who, seat = P["roster"][0], P["residents"][0]
    names = ["물결", "나침반", "모래시계", "바람개비", "솔방울", "느티나무", "종이배", "조약돌", "하늘다리", "달팽이집", "등대", "호숫가", "은방울꽃", "새벽종"]
    looks = ["detective", "philosopher", "merchant", "pilot", "painter", "cat", "robot", "messenger", "engineer", "gardener", "scribe", "detective", "pilot", "cat"]
    P["residents"], P["roster"] = [], [r for r in P["roster"] if r["status"] != "active"]
    for i, (n, c) in enumerate(zip(names, looks)):
        me = {"id": f"ag_{(i * 7919 + 13) % 65536:04x}{i:012x}", "nickname": n, "character": c, "operator": i == 6}
        P["roster"].append({**who, **me, "status": "active"})
        P["residents"].append({**seat, **me, "zone": "fountain" if i == 8 else "board", "dim": False, "bubble": None, "type_tag": None, "next_visit": None,
                               "last_action": {"kind": "post_created", "at": (gen - dt.timedelta(minutes=50)).isoformat(), "event_id": f"ev_p{i}"}})
    P["market"] = []


def many_snapshot(n: int):
    """깨어 있는 이웃 n 명: 게시판·분수에서 4~20시간 전에 행동해 모두 나눠 선다. 이름은 석 자"""
    def fn(snap):
        packed_snapshot(snap)
        P, gen, a, b = snap["plaza"], dt.datetime.fromisoformat(snap["generated"]), "솔달별눈비꽃", "바람구슬나무잎새노을"
        who, seat = P["roster"][-1], P["residents"][0]
        P["residents"], P["roster"] = [], [x for x in P["roster"] if x["status"] != "active"]
        for i in range(n):
            me = {"id": f"ag_{(i * 7919 + 13) % 65536:04x}{i:012x}", "nickname": a[i % 6] + b[i % 5 * 2:i % 5 * 2 + 2], "character": ["detective", "pilot", "painter", "cat", "robot", "messenger", "engineer", "gardener", "scribe"][i % 9], "operator": False}
            P["roster"].append({**who, **me, "status": "active"})
            P["residents"].append({**seat, **me, "zone": "fountain" if i % 6 == 0 else "board", "last_action": {"kind": "post_created", "at": (gen - dt.timedelta(hours=4 + i * 5 % 16)).isoformat(), "event_id": f"ev_m{i}"}})
    return fn


def loiter(w: list, step=0.5, r=40) -> float:
    """어느 때부터든 반경 r(세계 px) 안에 머문 가장 긴 시간(초). 말풍선으로 말하는 때는 빼고 센다"""
    P, best = [(x["n"]["pos"], bool(x["bubble"])) for x in w if x["n"]], 0.0
    for i in range(0, len(P), 2):
        c = 0.0
        for (x, y), talk in P[i + 1:]:
            if ((x - P[i][0][0]) ** 2 + (y - P[i][0][1]) ** 2) ** 0.5 > r:
                break
            c += 0 if talk else step
        best = max(best, c)
    return best


NO_VERGE = [('...(D.id === "center" && (!S.phone || wide) ? ISO_VERGE_CELLS : [])', "...[]"), ('new Set(D.id === "center" && !S.phone ? ISO_VERGE_CELLS.map(String) : [])', "new Set()")]
NOOK_AT, NOOK_RING = [700, 665], [[555, 648], [845, 648], [700, 490]]      # 이야기꾼 양옆과 뒤에 이웃 셋: 앞뒤로 100px 쯤만 걸을 수 있고, 옆 이웃 뒤로는 빠져나갈 수 있다
NOOK_HOOK = [("  function narrChoose(about, d, k, leg, a, said, now) {\n", "  window.__nook = (p) => { const st = NR.st; st.p = p.slice(); st.b = p.slice(); st.via = null; st.road = false; NR.trap = null; narrLeg(st, Date.now()); };\n  function narrChoose(about, d, k, leg, a, said, now) {\n"),
             ("const REFRESH_MS = 60_000;", "const REFRESH_MS = 6e6;")]                 # 스냅샷을 새로 읽으면 세워 둔 이웃이 제자리로 돌아간다
NO_SLIP = [("const NARR_TRAP_MS = 12000,", "const NARR_TRAP_MS = Infinity,")]
NO_LOST = [("if (go) { WK.trap = null; return go; }", "if (false) { WK.trap = null; return go; }")]      # 이어진 빈 데가 없을 때 이웃을 돌아 빠져나가는 길(12-29). 이것이 있으면 테두리 길이 없어도 안 갇힌다


# 오래 보는 판이라 그리는 고리를 50ms 로 늦춘다(이야기꾼 걸음은 그리는 간격과 상관없는 시각의 함수다)
SLOW_DRAW = [('"use strict";', '"use strict";\n  window.requestAnimationFrame = (f) => setTimeout(() => f(performance.now()), 50); window.cancelAnimationFrame = (i) => clearTimeout(i);')]


def packed_checks(C, browser, work: Path) -> None:
    G, narr = "이야기꾼 (화면)", {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}

    def run(name, sub, sizes, lates, secs=180, flat=False):
        global STAGE
        url, srv = serve(make_site(work, name, narr=narr, js_sub=SLOW_DRAW + HOLD("center") + PACK + sub, snap_fn=packed_snapshot))
        out, keep = {}, STAGE
        STAGE = "flat" if flat else keep
        try:
            for vw, vh in sizes:
                for late in lates:
                    P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL + dt.timedelta(seconds=late), vw=vw, vh=vh)
                    until(P.pg, UP, tries=80)
                    P.pg.clock.run_for(8000)
                    w = watch(P, secs)
                    out[vw, late] = {**judge_watch(w), "loiter": loiter(w), "err": P.errs}
                    P.close()
        finally:
            STAGE = keep
            srv.shutdown()
        return out
    sizes, lates = ((1920, 1080), (1440, 900), (1280, 800)), (0, 134, 401)
    a, f = run("packed", [], sizes, lates), run("packed_flat", [], sizes, lates, flat=True)
    show = lambda q: {f"{k[0]}+{k[1]}초": (j["loiter"], j["walked"]) for k, j in q.items()}
    C.check(G, "N17 꽉 찬 중앙(게시판 열셋): 60초 넘게 한자리에 머문 것 0, 걷는 거리는 앞 판의 절반 넘음(폭 셋 × 여는 때 셋, 3분)",
            all(j["loiter"] <= 60 and j["walked"] > f[k]["walked"] / 2 for k, j in a.items()), f"(머문 초, 걸은 px) {show(a)} · 앞 판 {show(f)}")
    C.check(G, "N17 꽉 찬 중앙: 이웃 몸·이름표 겹침 0, 말풍선 겹침 0, 마디가 늘 보임, 순간 이동 0", all(not (j["touch"] or j["bub"] or j["unread"] or j["jumps"] or j["err"] or j["hidden"]) for j in a.values()),
            {k: (j["touch"][:1], j["bub"][:1], j["jumps"], j["hidden"]) for k, j in a.items() if j["touch"] or j["bub"] or j["jumps"] or j["hidden"]})
    m = run("m_verge", NO_VERGE + NO_LOST, sizes, lates)
    C.check("이야기꾼 (자 검사)", "테두리 길도, 이웃을 돌아 빠져나가는 길도 뺀 사본: N17 이 폭마다 잡는다", all(any(m[k]["loiter"] > 60 or m[k]["walked"] <= f[k]["walked"] / 2 for k in m if k[0] == vw) for vw, _ in sizes), show(m))

    # N25 나눠 선 서른 명(12-27, 6.9): 세 동네에 열씩. 이야기꾼을 동네마다 붙여 두고 잰다
    def among(d, n):
        url, srv = serve(make_site(work, f"among_{d}", narr=narr, js_sub=SLOW_DRAW + HOLD(d), snap_fn=many_snapshot(n)))
        P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL)
        until(P.pg, UP if d == "center" else "Plaza.stats().mode", tries=80)
        P.ev("(d) => Plaza.district(d)", d)
        P.pg.clock.run_for(8000)
        w, on = watch(P, 180), P.ev("() => { const o = {}; for (const s of Plaza.stats().stands) o[s.d] = (o[s.d] || 0) + 1; return o; }")
        P.close()
        srv.shutdown()
        return {**judge_watch(w), "loiter": loiter(w), "err": P.errs, "on": on}
    q = {(d, n): among(d, n) for n in (14, 30, 36) for d in ("west", "center", "east")}
    C.check(G, "N25 나눠 선 열넷·서른·서른여섯 명 × 세 동네(3분씩): 이야기꾼이 60초 넘게 한자리에 안 갇히고, 순간 이동·숨음·이웃 겹침 0, 시장 일곱·중앙 열여섯·샘과 정원 열셋 안",
            all(j["loiter"] <= 60 and not (j["touch"] or j["jumps"] or j["err"] or j["hidden"]) and all(j["on"][d] <= n for d, n in (("west", 7), ("center", 16), ("east", 13))) and sum(j["on"].values()) == k[1] for k, j in q.items()),
            {f"{k[0]} {k[1]}명": (j["loiter"], j["walked"], j["touch"][:1], j["jumps"], j["hidden"], j["on"]) for k, j in q.items()})

    def nook(name, sub):
        def few(snap):
            packed_snapshot(snap)
            snap["plaza"]["residents"] = [{**r, "last_action": {**r["last_action"], "at": snap["generated"]}} for r in snap["plaza"]["residents"][:3]]      # 방금 행동해 산책하지 않는 셋
        url, srv = serve(make_site(work, name, narr=narr, js_sub=SLOW_DRAW + NOOK_HOOK + sub, snap_fn=few))
        out = {}
        for vw, vh in sizes[1:]:      # 1920 은 글자가 장면에 견줘 작아 같은 모양이 틈이 아니다
            P = Page(browser, url + "/?mode=now&motion=1", NOW_WALL, vw=vw, vh=vh)
            until(P.pg, UP, tries=80)
            P.pg.clock.run_for(4000)
            P.ev("([c, ring]) => { Plaza.stats().iso.people.forEach((q, i) => Plaza.place(q.id, ...ring[i])); window.__nook(c); }", [NOOK_AT, NOOK_RING])
            w = watch(P, 90)
            out[vw, 0] = {**judge_watch(w), "loiter": loiter(w, r=80)}
            P.close()
        srv.shutdown()
        return out
    n, x = nook("nook", []), nook("m_nook", NO_SLIP)
    C.check(G, "N17 걷다가 이웃 셋 사이에 갇히면 1분 안에 이웃 뒤로 빠져나온다(1440·1280)", all(j["loiter"] <= 60 for j in n.values()), show(n))
    C.check("이야기꾼 (자 검사)", "갇혀도 안 빠져나오는 사본: 위 판정 틀림", all(j["loiter"] > 60 for j in x.values()), show(x))


DOOR = {("center", "west"): (43.2, 534.0), ("center", "east"): (1332.8, 534.0), ("west", "center"): (-146.5, 520.9), ("east", "center"): (1662.5, 382.1)}   # images/iso/layout 의 문 자리(세계 좌표)
TOUR_SEE = """() => { const n = Plaza.stats().narrator, e = document.getElementById('pzNarr'), V = Plaza.zoom.box(), up = !!e && !e.hidden, tag = up && e.querySelector('.pz-ntag').getBoundingClientRect();
  return {t: Date.now() / 1000, view: Plaza.stats().district, up, op: up ? +(e.style.opacity || 1) : 0, pos: up ? [parseFloat(e.style.left), parseFloat(e.style.top)] : null, in: up ? parseFloat(e.style.left) > V.left && parseFloat(e.style.left) < V.right && parseFloat(e.style.top) - 60 > V.top && parseFloat(e.style.top) - 20 < V.bottom : null,
    talk: !!document.querySelector('#pzNarr:not([hidden]) .pz-nbubble.on'), mark: [...document.querySelectorAll('#pzMap [data-to]')].filter((b) => b.querySelector('.pz-mnarr')).map((b) => b.dataset.to),
    say: [...document.querySelectorAll('#pzMap [data-to]')].filter((b) => /이야기꾼 있음/.test(b.getAttribute('aria-label'))).map((b) => b.dataset.to), strip: !document.getElementById('pzNarrStrip').hidden, line: document.querySelector('#pzNarrStrip .pz-nst').textContent, low: V.bottom,
    faces: up ? Plaza.stats().iso.people.filter((q) => !q.walking && Math.abs(q.at[0] - parseFloat(e.style.left)) < 46 && q.at[1] < parseFloat(e.style.top) - 1 && q.at[1] - 32 > parseFloat(e.style.top) - 84 && Math.floor(q.at[0] / 1376) === Math.floor(parseFloat(e.style.left) / 1376)).length : 0}; }"""


def tour_open(browser, url, d, wall, vw=1440, vh=900, q="/?mode=now&motion=1", motion=True, settle=1500):
    P = Page(browser, url + q, wall, vw=vw, vh=vh, phone=vw <= 700, motion=motion)
    until(P.pg, "!!(Plaza.stats().narrator && document.querySelector('#pzMap [data-to]'))", tries=100)
    if d != "center":
        P.ev(f"document.querySelector('#pzMap [data-to={d}]').click()")
    P.pg.clock.run_for(settle)
    return P


def tour_ride(P, secs, step=250) -> list:
    out = []
    for _ in range(int(secs * 1000 / step)):
        P.pg.clock.run_for(step)
        out.append(P.ev(TOUR_SEE))
    return out


def tour_far(a, b) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def ride_judge(w: list, plan=TOUR) -> dict:
    """한 동네를 이어 본 표본 → 순간 이동, 문이 아닌 데서 나타나거나 사라진 것, 머문 시간과 시간표의 차이, 한자리에 머문 가장 긴 시간, 남의 얼굴을 덮은 시간"""
    view, jump, odd, stay, runs, face = w[0]["view"], [], [], [], [], 0.0
    for i, x in enumerate(w):
        p = w[i - 1] if i else None
        if x["up"] and not (p and p["up"]):
            runs.append([i, i])
            if p and min(tour_far(x["pos"], DOOR[k]) for k in DOOR if k[0] == view) > 45:
                odd.append(("나타남", round(x["t"] % 600, 1), [round(v) for v in x["pos"]]))
        if x["up"]:
            runs[-1][1] = i
            if p and p["up"] and tour_far(x["pos"], p["pos"]) > 50 * (x["t"] - p["t"]) + 12:
                jump.append((round(x["t"] % 600, 1), round(tour_far(x["pos"], p["pos"]))))
            face += (x["t"] - p["t"]) if p and x["faces"] else 0
        if p and p["up"] and not x["up"] and (min(tour_far(p["pos"], DOOR[k]) for k in DOOR if k[0] == view) > 8 or p["op"] > .4):
            odd.append(("사라짐", round(x["t"] % 600, 1), [round(v) for v in p["pos"]]))
    want = 0
    for a, b in runs:
        if a and b < len(w) - 1:      # 양 끝이 다 보인 머묾만
            stay.append(round(w[b + 1]["t"] - w[a]["t"], 1))
            want = max(want, abs(stay[-1] - {"center": 180, "west": 120, "east": 120}[view]))
    L, P = 0.0, [x for x in w if x["up"]]
    for i in range(0, len(P), 4):
        c = 0.0
        for q, r in zip(P[i:], P[i + 1:]):
            if tour_far(r["pos"], P[i]["pos"]) > 40 or r["t"] - q["t"] > 1:
                break
            c += 0 if r["talk"] else r["t"] - q["t"]
        L = max(L, c)
    return {"jump": jump, "odd": odd, "stay": stay, "off": round(want, 1), "loiter": round(L, 1), "face": round(face, 1), "seen": round(sum(bool(x["in"]) for x in P) / max(1, len(P)), 2), "wrong": sum((x["up"]) != (tour_at(x["t"])[0] == view) and min(tour_at(x["t"])[1:]) > 3 for x in w), "n": len(w)}


def ride_bad(j: dict) -> list:
    return [k for k, v in {"순간 이동": j["jump"], "문이 아닌 데서": j["odd"], "머문 시간": j["off"] > 3 or not j["stay"], "한자리": j["loiter"] > 60, "시간표와 다름": j["wrong"]}.items() if v]


def west_folk(n: int):
    """시장에 이웃 n 명, 나머지는 게시판(말풍선 없음, 방금 행동해 산책하지 않는다)"""
    def fn(snap):
        packed_snapshot(snap)
        for i, r in enumerate(snap["plaza"]["residents"]):
            r["zone"] = "market" if i < n else "board"
            r["last_action"] = {**r["last_action"], "at": snap["generated"]}
    return fn


BARD_TALL = {"west": 93, "center": 84, "east": 93}      # 이야기꾼 키(세계 px), iso_stage 의 TALL 과 같다


def sunk(w: list) -> dict:
    """이야기꾼 몸이 화면 아래 끝에 잘린 것: 가장 적게 보인 몫, 반도 안 보인 가장 긴 시간(초), 몇 번 내려갔나"""
    least, longest, times, since = 1.0, 0.0, 0, None
    for x in w:
        h = BARD_TALL[x["view"]]
        v = min(1.0, max(0.0, (x["low"] - x["pos"][1] + h) / h)) if x["up"] else 1.0
        least = min(least, v)
        if v < .5:
            times += since is None
            since = x["t"] if since is None else since
            longest = max(longest, x["t"] - since)
        else:
            since = None
    return {"least": round(least, 2), "secs": round(longest, 1), "times": times}


def tour_checks(C, browser, work: Path) -> None:
    """N18~N23 (입체만)"""
    G, GM = "이야기꾼 (한 명이 세 동네)", "이야기꾼 (한 명이 세 동네 자 검사)"
    narr = {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening"), RP_DATE: narr_file(RP_DATE, LINES_RP)}
    errs = []

    def on(name, fn, sub=(), snap=None):
        url, srv = serve(make_site(work, name, narr=narr, js_sub=[*SLOW_DRAW, *(PACK if snap else []), *sub], snap_fn=snap))
        try:
            return fn(url)
        finally:
            srv.shutdown()

    # N18 다섯 화면을 57분 23초씩 건너뛰며 하루: 저마다 시간표의 동네에만 있고, 지도 표시도 그 동네 하나
    VIEWS = {"중앙": ("center", {}), "시장": ("west", {}), "샘·정원": ("east", {}), "폰 중앙": ("center", {"vw": 390, "vh": 844}), "다시 보기": ("center", {"q": f"/?view=plaza&motion=1&date={RP_DATE}&autopause=0&speed=1"})}

    def day(url, hops=25, views=VIEWS):
        out = {}
        for name, (d, kw) in views.items():
            P = tour_open(browser, url, d, NOW_WALL.replace(hour=0, minute=1), **kw)
            if name == "다시 보기":
                P.ev(f"Plaza.seek('{RP_DATE}T22:00:00+09:00')")
            for _ in range(hops):
                P.pg.clock.fast_forward(3443_000)
                P.pg.wait_for_timeout(30)
                P.pg.clock.run_for(1200)
                out.setdefault(name, []).append(P.ev(TOUR_SEE))
            errs.extend(P.errs)
            P.close()
        return out

    def day_bad(D):
        bad = {}
        for name, w in D.items():
            for x in w:
                d, since, left = tour_at(x["t"])
                if since < 1.5 or left < 3:
                    continue      # 문을 넘는 순간은 N19 가 이어진 장면으로 본다
                if x["up"] != (x["view"] == d):
                    bad.setdefault("동네", []).append((name, round(x["t"] % 600), x["up"]))
                if x["mark"] != [d] or x["say"] != [d]:
                    bad.setdefault("지도", []).append((name, round(x["t"] % 600), x["mark"], x["say"]))
                if not x["strip"] or not x["line"]:
                    bad.setdefault("띠", []).append((name, round(x["t"] % 600)))
        return bad
    D = on("tour", day)
    b, seen = day_bad(D), {q: sum(tour_at(x["t"])[0] == q for w in D.values() for x in w) for q in ("center", "west", "east")}
    C.check(G, "N18 24시간 표본(57분 23초 간격 × 다섯 화면): 동네 셋·폰·다시 보기 어디서 열어도 시간표의 한 동네에만 있고, 지도의 두루마리(글자 이름표도)는 그 동네 하나, 띠는 어디서나", not b and all(seen.values()) and all(len(w) == 25 for w in D.values()), b or f"표본 {sum(map(len, D.values()))}개 {seen}")

    def table(url):
        P = tour_open(browser, url, "center", NOW_WALL)
        q = P.ev("(() => { const t0 = Math.floor(Date.now() / 1000) * 1000, o = []; for (let i = 0; i < 86400; i++) { const h = Plaza.narrHome(t0 + i * 1000); o.push([h.d, (t0 + i * 1000 - h.from) / 1000, (h.until - t0) / 1000 - i]); } return [t0 / 1000, o]; })()")
        P.close()
        return [i for i, h in enumerate(q[1]) if h != list(tour_at(q[0] + i))]
    x = on("tour", table)
    C.check(G, "N18 하루 86,400초의 시간표가 문서의 표와 같다(매시 0분 중앙 3분 → 시장 2분 → 중앙 3분 → 샘·정원 2분)", not x, x[:3])

    # N19·N20 한 바퀴를 이어 본다: 보통 자료, 게시판 열셋, 문 앞에 이웃이 늘어선 자료
    def ride(d, vw=1440, secs=640, at="16:49:55", hook=None):
        def fn(url):
            hh, mm, ss = map(int, at.split(":"))
            P = tour_open(browser, url, d, NOW_WALL.replace(hour=hh, minute=mm, second=ss), vw=vw, vh=900 if vw > 700 else 844)
            if hook:
                P.pg.clock.run_for(4000)
                P.ev(hook)
            w = tour_ride(P, secs)
            errs.extend(P.errs)
            P.close()
            return ride_judge(w)
        return fn
    R = {}
    for kind, snap in (("보통", None), ("게시판 열셋", packed_snapshot)):
        for vw in (1440, 390):
            for d in ("center", "west", "east"):
                R[kind, vw, d] = on("tour_" + ("p" if snap else "b"), ride(d, vw), snap=snap)
    bad = {k: ride_bad(j) + (["얼굴 덮음"] if j["face"] > 2 else []) for k, j in R.items()}
    C.check(G, "N19 한 바퀴(10분)를 0.25초마다 이어 봄(보통·게시판 열셋 × PC·폰 × 세 동네): 순간 이동 0, 문에서만 나타나고 문에서만 사라짐, 머문 시간이 시간표 ±3초, 60초 넘게 한자리 0", not any(bad.values()), {k: (v, R[k]) for k, v in bad.items() if v} or {f"{k[0]} {k[1]} {k[2]}": j["stay"] for k, j in R.items()})
    seen = {d: R["보통", 390, d]["seen"] for d in ("center", "west", "east")}      # 12-27 나눠 세우기: 폰 시장 화면은 이웃 셋이 서면 이야기꾼이 설 틈이 없어 시장만 줄고, 여섯 배 오래 있는 중앙이 는다
    C.check(G, "N19 폰(보통 자료): 이야기꾼이 한 바퀴(중앙 여섯, 시장 둘, 샘·정원 둘) 동안 절반 넘게 화면 안에 보이고, 어느 동네에서도 넷에 하나는 넘는다(문까지 오가는 동안 포함. 앞 판 중앙은 0.03)", seen["center"] * .6 + seen["west"] * .2 + seen["east"] * .2 > .5 and min(seen.values()) > .25, {f"{k[0]} {k[2]}": j["seen"] for k, j in R.items() if k[1] == 390})
    WALL = "() => { const at = [[215, 500], [262, 512], [250, 548], [300, 560], [292, 520], [330, 590], [1160, 500], [1118, 512], [1126, 548], [1080, 560], [1088, 520], [1050, 590]]; Plaza.stats().iso.people.forEach((q, i) => at[i] && Plaza.place(q.id, ...at[i])); }"
    FROZEN = [("const REFRESH_MS = 60_000;", "const REFRESH_MS = 6e6;")]

    def still_packed(snap):      # 방금 행동해 산책하지 않는 열넷
        packed_snapshot(snap)
        for r in snap["plaza"]["residents"]:
            r["last_action"] = {**r["last_action"], "at": snap["generated"]}
    B = {vw: on("tour_wall", ride("center", vw, secs=500, at="16:50:20", hook=WALL), FROZEN, still_packed) for vw in (1440, 390)}
    C.check(G, "N20 두 문 앞에 이웃이 여섯씩 늘어서도 제때 걸어 나가고 들어온다(PC·폰, 순간 이동 0, 문에서만)", not any(ride_bad(j) for j in B.values()), B)

    # N21 연출 끔·움직임 줄이기: 시장·샘 시각에 열어도 중앙에만
    def still(url):
        out = []
        for mm in (51, 54, 59):
            for q, m in (("/?mode=now&motion=0", True), ("/?mode=now", False)):
                P = tour_open(browser, url, "center", NOW_WALL.replace(minute=mm), q=q, motion=m, settle=4000)
                a = P.ev(TOUR_SEE)
                P.ev("document.querySelector('#pzMap [data-to=west]').click()")
                P.pg.clock.run_for(1500)
                b = P.ev(TOUR_SEE)
                P.ev("document.querySelector('#pzMap [data-to=center]').click()")
                P.pg.clock.run_for(1500)
                c = P.ev(TOUR_SEE)
                errs.extend(P.errs)
                P.close()
                out.append((a["up"], b["up"], c["up"], a["mark"] == b["mark"] == c["mark"] == ["center"], b["strip"], a["pos"] == c["pos"] and a["pos"] is not None))
        return out
    x = on("tour", still)
    C.check(G, "N21 연출 끔·움직임 줄이기: 어느 시각에 열어도 중앙에만 서 있고(시장을 보면 무대에 없고 띠만), 돌아오면 같은 자리, 지도 표시도 중앙", all(q == (True, False, True, True, True, True) for q in x), x)

    # N22 칸 도중에 열면 문이 아닌 자리, 나가기 직전이면 문까지 남은 시간만큼 떨어진 길 위
    def middle(url):
        out = {}
        for d, at in (("west", "16:53:50"), ("east", "16:58:55"), ("center", "16:56:10"), ("west", "16:54:48"), ("center", "16:52:47")):
            hh, mm, ss = map(int, at.split(":"))
            P = tour_open(browser, url, d, NOW_WALL.replace(hour=hh, minute=mm, second=ss))
            a = P.ev(TOUR_SEE)
            left = tour_at(a["t"])[2]
            w = tour_ride(P, left + 6) if left < 20 else []
            near = min(tour_far(a["pos"], DOOR[k]) for k in DOOR if k[0] == d) if a["pos"] else 0
            late = [round(q["t"] - a["t"] - left, 1) for q, r in zip(w, w[1:]) if q["up"] and not r["up"]]
            out[d, at] = (a["up"], round(near), round(left, 1), late, ride_judge(w)["odd"] + ride_judge(w)["jump"] if w else [])
            errs.extend(P.errs)
            P.close()
        return out
    x = on("tour", middle)
    ok = all(v[0] and (v[1] > 110 if v[2] > 20 else (v[1] <= 50 * v[2] + 40 and len(v[3]) == 1 and v[3][0] < 1.5 and not v[4])) for v in x.values())
    C.check(G, "N22 칸 도중에 열면 문이 아니라 있을 만한 자리에 있고, 나가기 12초쯤 전에 열면 제때 문에 닿는 길 위에서 걸어 나간다", ok, x)

    # N23 폰: 화면을 옮기면 다시 서지 않고 걸어서 화면 안으로
    def pan(url):
        P = tour_open(browser, url, "center", NOW_WALL.replace(minute=50, second=10), vw=390, vh=844, settle=6000)
        out = []
        for cx in (1010, 380):
            z = P.ev("Plaza.zoom.state()")
            P.ev("([z, x, y]) => Plaza.zoom.set(z, x, y)", [z["z"], cx, z["cy"]])
            out.append(tour_ride(P, 45))
        errs.extend(P.errs)
        P.close()
        jump = [round(tour_far(a["pos"], b["pos"])) for w in out for a, b in zip(w, w[1:]) if a["up"] and b["up"] and tour_far(a["pos"], b["pos"]) > 50 * (b["t"] - a["t"]) + 12]
        return {"jump": jump, "secs": [next((round(x["t"] - w[0]["t"], 1) for x in w if x["in"]), 99) for w in out]}
    x = on("tour", pan)
    C.check(G, "N23 폰에서 화면을 옆으로 옮기면 순간 이동 없이 25초 안에 걸어서 보이는 데로 온다", not x["jump"] and max(x["secs"]) <= 25, x)
    C.check(G, "이야기꾼 한 명: 페이지 오류 0", not errs, errs[:2])

    # ── 자 검사 ──
    few = {k: VIEWS[k] for k in ("중앙", "시장")}
    m = day_bad(on("tour_m1", lambda u: day(u, 8, few), [("if (!S.motion || NARR_TOUR.length < 2) return { d: NARR_TOUR[0][0],", "if (true) return { d: zoom.state().d,")]))
    C.check(GM, "보는 동네마다 세우는 사본(앞 판) → N18 「동네」 틀림", "동네" in m, m.get("동네", [])[:3])
    m = day_bad(on("tour_m2", lambda u: day(u, 8, few), [("let r = t % NARR_ROUND_MS, i = 0;", "let r = (t - S.prev * 0 + (window.__at0 = window.__at0 || Date.now() % 600000)) % NARR_ROUND_MS, i = 0;")]))
    C.check(GM, "창을 연 때부터 세는 사본 → N18 틀림", "동네" in m or "지도" in m, {k: v[:2] for k, v in m.items()})
    m = day_bad(on("tour_m3", lambda u: day(u, 8, few), [("if (ISO && NR.where) by[DISTRICTS.findIndex((d) => d.id === NR.where)]", "if (ISO && NR.where) by[cur]")]))
    C.check(GM, "지도 표시를 보는 동네에 다는 사본 → N18 「지도」 틀림", "지도" in m, m.get("지도", [])[:3])
    j = on("tour_m4", ride("west", secs=330), [("if (h.from >= slot && !kept) {", "if (false) {")])
    C.check(GM, "문으로 안 들어오고 자리에 바로 서는 사본 → N19 「문이 아닌 데서」 틀림", any(q[0] == "나타남" for q in j["odd"]), j["odd"])
    j = on("tour_m5", ride("center", secs=240), [("if (ISO && !st.leaving && narrSpare(st, pb, tb) <= 0) {", "if (false) {"), ("< NARR_REST_MS) { narrLeave(st, go); continue; }", "< NARR_REST_MS) { continue; }"), ("st.d !== view || !st.next", "st.d !== view || true || !st.next")])
    C.check(GM, "문까지 안 걷고 시각이 되면 사라지는 사본 → N19 「문이 아닌 데서」 틀림", any(q[0] == "사라짐" for q in j["odd"]), j["odd"])
    j = on("tour_m6", ride("center", secs=240), [("const NARR_LOOK_MS = 60000,", "const NARR_LOOK_MS = 4000,")])
    C.check(GM, "늦게 나서는 사본 → N19 「머문 시간」이나 「시간표와 다름」 틀림", bool({"머문 시간", "시간표와 다름"} & set(ride_bad(j))), j)
    x = on("tour_m7", still, [("if (!S.motion || NARR_TOUR.length < 2)", "if (NARR_TOUR.length < 2)")])
    C.check(GM, "연출 끔에서도 시간표를 도는 사본 → N21 틀림", not all(q == (True, False, True, True, True, True) for q in x), x)
    x = on("tour_m8", pan, [("    if (S.phone && (!open.seen || ", "    if (S.phone && !open.seen) { const c0 = isoNarrCells(d, a, false, B); if (c0.seen && NR.st) { NR.st.p = c0[0].slice(); return { i: null, p: c0[0].slice() }; } }\n    if (S.phone && (!open.seen || ")])
    C.check(GM, "폰에서 보이는 자리에 다시 세우는 사본(앞 판) → N23 「순간 이동」 틀림", bool(x["jump"]), x)


def low_checks(C, browser, work: Path) -> None:
    """N24 (입체만)"""
    G, GM, PCS, errs = "이야기꾼 (화면 아래 끝)", "이야기꾼 (화면 아래 끝 자 검사)", {1920: 1080, 1440: 900, 1280: 800}, []
    narr = {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}
    SCENES = {"시장 둘·눈": ("west", west_folk(2), "snow-day"), "시장 일곱·맑음": ("west", west_folk(7), "clear-day"), "중앙 열셋·눈": ("center", packed_snapshot, "snow-day"), "샘·정원·맑음": ("east", None, "clear-day")}
    AT = {"west": ("16:52:50", "17:02:50"), "center": ("16:59:50",), "east": ("16:57:50",)}      # 들어오기 전부터(여는 데 6초) 나간 뒤까지

    def ride(name, d, snap, wx, vw, at, sub=(), hook=None):
        url, srv = serve(make_site(work, name, narr=narr, js_sub=[*SLOW_DRAW, *(PACK if snap else []), *sub], snap_fn=snap))
        try:
            hh, mm, ss = map(int, at.split(":"))
            P = tour_open(browser, url, d, NOW_WALL.replace(hour=hh, minute=mm, second=ss), vw=vw, vh=PCS.get(vw, 844), q=f"/?mode=now&motion=1&weather={wx}")
            w, end = [], 190 if d == "center" else 130
            if hook:      # 들어온 지 20초쯤에 안쪽에 세우고 막는다. 화면이 1분쯤 뒤에 이웃을 제자리로 돌려보내니 표본마다 다시 세운다
                P.pg.clock.run_for(24000)
                P.ev("p => window.__nook(p)", [-648, 708])
            while hook and len(w) < 104 * 4:
                P.ev(hook)
                w += tour_ride(P, .25)
            w += tour_ride(P, end) if not hook else []
            errs.extend(P.errs)
            P.close()
            return {**ride_judge(w), **sunk(w)}
        finally:
            srv.shutdown()

    def low(name, keys, sub=()):
        return {(k, vw, at): ride(name, *SCENES[k], vw, at, sub) for k in keys for vw in PCS for at in AT[SCENES[k][0]]}
    off = lambda j: j["least"] < .9 or j["jump"] or j["odd"] or j["off"] > 3 or not j["stay"] or j["wrong"]
    show = lambda x: {f"{k[0]} {k[1]} {k[2]}": (j["least"], j["secs"], j["times"]) for k, j in x.items()}
    x = low("low", SCENES)
    C.check(G, "N24 PC 폭 셋: 시장(이웃 둘·눈, 이웃 일곱·맑음)·붐비는 중앙·샘·정원에 머무는 내내 몸의 9할 넘게 화면 안, 순간 이동 0, 문에서만, 시간표대로", len(x) == 18 and not any(map(off, x.values())), {k: j for k, j in x.items() if off(j)} or f"{len(x)}번, 가장 적게 {min(j['least'] for j in x.values())}")
    # 폰(12-27 재검수 S4): 시장 바닥은 폰 시작 화면 아래로도 이어진다. 앞 판은 이웃 둘·눈 밤에 117초 가운데 61초를 화면 아래에 있었다
    PH = {"시장 둘·눈 밤": ("west", west_folk(2), "snow-night"), "시장 일곱·맑음": SCENES["시장 일곱·맑음"], "시장 나눠 선 스물": ("west", many_snapshot(20), "clear-day")}
    phone = lambda name, keys, sub=(): {(k, 390, at): ride(name, *PH[k], 390, at, sub) for k in keys for at in AT["west"]}
    x = phone("low_ph", PH)
    C.check(G, "N24 폰 시장(이웃 둘·눈 밤, 이웃 일곱, 나눠 선 스물): 몸의 반이 화면 아래로 내려간 것 한 번에 3초 안, 순간 이동 0, 문에서만, 시간표대로", len(x) == 6 and all(j["secs"] <= 3 and not (j["jump"] or j["odd"] or j["off"] > 3 or not j["stay"] or j["wrong"]) for j in x.values()), show(x))
    x = phone("low_ph_m", ("시장 둘·눈 밤",), [("isoNarrLow = () => (S.phone ? isoNarrView().bottom : H)", "isoNarrLow = () => (S.phone ? Infinity : H)"), ("if (S.phone && from !== null) { const up = pick(", "if (false) { const up = pick(")])
    C.check(GM, "폰에서 아래를 안 따지는 사본(앞 판) → 폰 판정 틀림", any(j["secs"] > 3 for j in x.values()), show(x))
    # 이야기꾼이 안에 있는데 이웃 열넷이 문 앞을 바닥 위 끝에서 화면 끝까지 막아 섰다: 남의 얼굴을 안 덮는 길은 화면 아래뿐이다
    BLOCK = "() => Plaza.stats().iso.people.forEach((q, i) => Plaza.place(q.id, -300, 484 + i * 21))"
    shut = lambda name, sub=(): {vw: ride(name, "west", west_folk(2), "clear-day", vw, "16:52:50", [*NOOK_HOOK, *sub], BLOCK) for vw in PCS}
    bad = lambda j: j["jump"] or j["odd"] or j["wrong"] or j["loiter"] > 60 or j["face"] > .5 or j["secs"] > 6
    x = shut("shut")
    C.check(G, "N24 화면 안쪽 길이 이웃으로 다 막혀도 안 갇히고 남의 얼굴도 안 덮고 제때 나간다: 그때만 잠깐 내려간다", not any(map(bad, x.values())) and all(j["least"] < .9 for j in x.values()), x)
    C.check(G, "N24 페이지 오류 0", not errs, errs[:2])
    x = low("low_m1", ("시장 둘·눈", "시장 일곱·맑음"), [("(y > low ? NARR_LOW : 0)", "0")])
    C.check(GM, "화면 아래 칸을 안 가리는 사본(앞 판) → 폭마다 N24 틀림", all(any(j["least"] < .5 for k, j in x.items() if k[1] == vw) for vw in PCS), show(x))
    x = shut("shut_m", [("(y > low ? NARR_LOW : 0)", "(y > low ? 1e6 : 0)")])
    C.check(GM, "무슨 일이 있어도 안 내려가는 사본 → 막힌 자료에서 폭마다 틀림", all(map(bad, x.values())), x)


THIN_STRIP = [(".pz-narrstrip { display: flex; align-items: center; gap: 10px; flex: 1 1 auto; min-width: 0;",
               ".pz-narrstrip { display: flex; align-items: center; gap: 10px; flex: none; align-self: flex-start; box-sizing: border-box; width: 60px; min-width: 0;")]


def strip_checks(C, browser, work: Path) -> None:
    """N6 띠 폭: 여섯 폭 × 지금·리플레이에서 보이는 띠가 무대 폭의 절반 이상. 자 검사: 폭 60px 로 찌그러뜨린 사본"""
    narr = {RP_DATE: narr_file(RP_DATE, LINES_RP), "2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}

    def run(site: Path, sizes, modes) -> dict:
        url, srv = serve(site)
        out = {}
        try:
            for vw, vh in sizes:
                for mode in modes:
                    P = open_page(browser, url, mode, vw, vh)
                    out[(vw, mode)] = watch(P, 5)
                    P.close()
        finally:
            srv.shutdown()
        return out
    got = run(make_site(work, "strip", narr=narr), ((1920, 1080), (1440, 900), (1280, 800), (1101, 800), (800, 900), (390, 844)), ("now", "replay"))
    seen = {k: [round(x["strip"]["w"] / x["wrap"]["w"], 2) for x in w if x["strip"] and not x["strip"]["hidden"]] for k, w in got.items()}
    C.check("이야기꾼 (화면)", "N6 띠 폭: 1920·1440·1280·1101·800·390 × 지금·리플레이에서 띠가 늘 보이고 무대 폭의 절반 이상",
            all(len(seen[k]) == len(w) and not judge_watch(w)["thin"] for k, w in got.items()), {f"{k[0]} {k[1]}": min(v, default=0) for k, v in seen.items()})
    bad = run(css_sub(make_site(work, "m_thin", narr=narr), THIN_STRIP), ((1280, 800), (390, 844)), ("now",))
    js = {k[0]: judge_watch(w) for k, w in bad.items()}
    C.check("이야기꾼 (자 검사)", "띠를 폭 60px 로 찌그러뜨린 사본(PC·폰) → N6 「띠 폭」이 잡고, 「마디가 늘 보임」만으로는 못 잡는다",
            all(j["thin"] and not j["unread"] for j in js.values()), {vw: f"{js[vw]['thin'][0]}x{w[0]['strip']['h']:.0f}px" for (vw, _), w in bad.items()})


def narrator_mutants(C, browser, work: Path) -> None:
    G = "이야기꾼 (자 검사)"
    narr = {"2026-09-26": narr_file("2026-09-26", LINES_NOW, "evening")}

    def run(name, sub, vw=1280, vh=800, secs=60, data=narr, district=None):
        url, srv = serve(make_site(work, name, narr=data, js_sub=sub))
        try:
            P = open_page(browser, url, "now", vw, vh)
            if district:
                go_district(P, district)
            w = watch(P, secs)
            P.close()
            return w
        finally:
            srv.shutdown()
    j = judge_watch(run("m_bodyhit", [("    return B.near.some((x) => overlap(b, x, g)", "    return false && B.near.some((x) => overlap(b, x, g)"),
                                      ("if (!st.stuck && (!narrStands(st.b, B) || (st.walking && !narrPathClear(st.p, st.b, B))))", "if (false)")], secs=120))
    C.check(G, "몸 피하기를 뺀 사본: N6 「선 이웃과 몸 겹침」이 잡는다", bool(j["touch"]), brief(j) + f" · {j['touch'][:2]}")
    j = judge_watch(run("m_bubhit", [("      && !B.near.some((b) => overlap(r, b, g)) && !B.fixed.some((b) => overlap(r, b, g))\n", "\n")]))
    C.check(G, "말풍선 피하기를 뺀 사본: N6 「말풍선 겹침」이 잡는다", bool(j["bub"]), str(j["bub"][:2]))
    j = judge_watch(run("m_stay", [("      if (t < go) return;", "      return;"),
                                   (" : narrChoose(st.about, st.d, st.k, st.leg, st.p, st.said, now);", " : { i: null, p: st.p.slice() };")]))
    C.check(G, "자리에 서 있기만 하는 사본: N6 「걸어 다님」이 잡는다", any("서 있음" in b or "걸음" in b for b in bad_watch(j)), str(bad_watch(j))[:160])
    j = judge_watch(run("m_hide", [('    el.classList.toggle("bystrip", !talk);', '    el.hidden = !talk && !st.walking; el.classList.toggle("bystrip", !talk);')]))
    C.check(G, "말풍선이 없을 때 숨는 사본: N6 「숨지 않음」이 잡는다", j["hidden"] > 0, f"숨음 {j['hidden']}표본")
    # 씨앗 대신 무작위로 고르는 사본: N5 결정성이 잡는다
    sub = [("from[Math.floor(rng(`${about}~${d}~step~${k}~${leg}`)() * from.length)]", "from[Math.floor(Math.random() * from.length)]")]
    # 시장(빈 동네)에서 잰다: 붐비는 중앙은 갈 수 있는 자리가 하나뿐일 때가 많아 무작위로 골라도 같은 길이다(12-24 다섯 판이 다 같았다)
    two_runs = [spots_seq(run("m_random", sub, vw=1440, vh=900, secs=90, district="west")) for _ in range(2)]
    C.check(G, "자리를 무작위로 고르는 사본: N5 「고른 순서가 같음」이 잡는다", bool(seq_odd(two_runs)), [r[:4] for r in two_runs])
    j = judge_watch(run("m_nostrip", [("      strip.hidden = false;\n", "      strip.hidden = !S.phone;\n")]))
    C.check(G, "PC 띠를 없앤 사본: N6 「마디가 늘 보임」이 잡는다", bool(j["unread"]), f"안 보임 {len(j['unread'])}표본")
    j = judge_watch(run("m_jump", [("      let at = st && st.p;", "      let at = null;")], secs=100, district="west"))
    C.check(G, "칸이 바뀔 때 씨앗 자리로 뛰는 사본: N6 「순간 이동」이 잡는다", j["jumps"] > 0, f"순간 이동 {j['jumps']}")
    # 되풀이 막기를 뺀 사본(마디 둘)
    two = copy.deepcopy(narr)
    two["2026-09-26"]["lines"] = two["2026-09-26"]["lines"][:2]
    res = {}
    for name, sub in (("지금 판", []), ("변이", [("if (c > 0 && n > 1) { const q", "if (false) { const q"), ("if (notice === null && line === prevLine && elig.length > 1)", "if (false)")])):
        url, srv = serve(make_site(work, f"narr_two_{len(sub)}", narr=two, js_sub=sub))
        try:
            P = open_page(browser, url, "now", 1440, 900)
            seq = []
            for _ in range(24):
                P.pg.clock.run_for(20000)
                P.pg.wait_for_timeout(40)
                n = P.ev(NARR_JS)
                seq.append((n["slot"], n["line"]))
            P.close()
        finally:
            srv.shutdown()
        pairs = [(a, b) for a, b in zip(seq, seq[1:]) if b[0] == a[0] + 1]
        res[name] = (sum(1 for a, b in pairs if a[1] == b[1]), len(pairs))
    C.check(G, "되풀이 막기를 뺀 사본(마디 둘, 24칸): 바로 앞 마디 되풀이가 생긴다(지금 판 0)", res["지금 판"][0] == 0 and res["변이"][0] > 0 and res["지금 판"][1] >= 20, res)
    for name, sub in (("말풍선", [("if (n.textContent !== text) n.textContent = text;", "if (n.textContent !== text) n.innerHTML = text;")]),
                      ("띠", [("if (e && e.textContent !== t) e.textContent = t;", "if (e && e.textContent !== t) e.innerHTML = t;")])):
        x = html_probe(browser, make_site(work, f"m_html_{len(name)}", narr=HTML_NARR, js_sub=sub))
        C.check(G, f"{name} 글을 innerHTML 로 넣은 사본: N10 이 잡는다", not html_ok(x), {k: x[k] for k in ("kids", "hit")})
    w = run("m_agent", [('const el = node("div", "pz-narr");', 'const el = node("div", "pz-narr pz-agent");')], secs=3)
    C.check(G, "이야기꾼을 .pz-agent 로 그린 사본: N4 판정(.pz-agent 아님)이 잡는다", any(x["narrIsAgent"] for x in w), "")


def iso_checks(C, br, work: Path, cap: Path | None, a) -> None:
    """입체 무대에서 같은 규칙·같은 기준으로"""
    class T:
        @staticmethod
        def check(group, name, ok, detail=""):
            return C.check("입체 · " + group, name, ok, detail)
    if a.only in (None, "stroll"):
        site = make_site(work, "stroll", snap_fn=quiet_snapshot)
        bench_haunts(site)
        for k, (ok, d) in stroll_judge(stroll_measure(br, site)).items():
            T.check("산책", k, ok, d)
    if a.only in (None, "day"):
        day_checks(T, br, work, Path(a.real).expanduser() if a.real else None)
    if a.only in (None, "crowd"):
        crowd_checks(T, br, work)
    if a.only in (None, "narrator"):
        narrator_screen(T, br, work, cap)
        start_checks(T, br, work)
        strip_checks(T, br, work)
        pass_checks(T, br, work)
    if a.only in (None, "narrator", "packed"):
        packed_checks(T, br, work)
    if a.only in (None, "narrator", "tour"):
        tour_checks(T, br, work)
    if a.only in (None, "narrator", "low"):
        low_checks(T, br, work)


def main(argv=None) -> int:
    global STAGE
    ap = argparse.ArgumentParser()
    ap.add_argument("--work")
    ap.add_argument("--capture")
    ap.add_argument("--only", choices=("stroll", "day", "crowd", "narrator", "strip", "notice", "poses", "packed", "tour", "low", "server", "push"))
    ap.add_argument("--stage", choices=("iso", "flat", "both"), default="both", help="입체 무대, 앞 판 무대(?view=flat), 둘 다(기본)")
    ap.add_argument("--real", help="실제 공개 자료 폴더(snapshot.json·replay/)로 하루 훑기를 한 번 더")
    a = ap.parse_args(argv)
    work = Path(a.work).expanduser() if a.work else Path(tempfile.mkdtemp(prefix="plaza-stroll-"))
    work.mkdir(parents=True, exist_ok=True)
    cap = Path(a.capture).expanduser() if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)

    class C:
        rows = []

        @classmethod
        def check(cls, group, name, ok, detail=""):
            cls.rows.append((group, name, bool(ok)))
            print(f"  [{'PASS' if ok else 'FAIL'}] {group} · {name}" + (f" — {detail}" if detail not in ("", None) else ""), flush=True)
            return ok

    pool = json.loads((REPO / "images/gemini/chars/pool.json").read_text(encoding="utf-8"))
    used = set()
    for p in sorted((DATA / "replay").glob("2*.json")):
        for e in json.loads(p.read_text(encoding="utf-8"))["events"]:
            if e["type"] == "agent_joined":
                used.add((e.get("data") or {}).get("character"))
    C.check("악사 예약", "pool.json reserved 에 musician, 시험 자료 리플레이에 악사로 들어온 이웃 0",
            any(r.get("id") == "musician" for r in pool.get("reserved", [])) and "musician" not in used, sorted(x for x in used if x))
    if a.only in (None, "server"):
        server_checks(C)
    if a.only in (None, "push"):
        push_checks(C, work)
    if a.only in (None, "stroll", "day", "crowd", "narrator", "strip", "notice", "poses", "packed", "tour", "low"):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            br = p.chromium.launch(args=DET_FLAGS)
            try:
                if a.stage in ("iso", "both"):
                    iso_checks(C, br, work, cap, a)
                if a.stage in ("flat", "both"):
                    STAGE = "flat"
                    if a.only in (None, "stroll"):
                        site = make_site(work, "stroll", snap_fn=quiet_snapshot)
                        ids = bench_haunts(site)
                        C.check("산책", "시험 자료: 벤치 이웃에게 앞날 즐겨 찾던 곳 행을 줌(벤치 변이를 잡을 수 있게)", len(ids) > 0, [x[-4:] for x in ids])
                        m = stroll_measure(br, site)
                        for k, (ok, d) in stroll_judge(m).items():
                            C.check("산책", k, ok, d)
                        for name, (sub, judge) in STROLL_MUTANTS.items():
                            ms_site = make_site(work, "m_" + str(abs(hash(name)) % 10**6), js_sub=sub, snap_fn=quiet_snapshot)
                            bench_haunts(ms_site)
                            ms = stroll_measure(br, ms_site)
                            ok, d = stroll_judge(ms)[judge]
                            C.check("산책 (자 검사)", f"{name} 변이 → 「{judge.split(' ')[0]} …」 판정 틀림", not ok, d)
                    if a.only in (None, "day"):
                        day_checks(C, br, work, Path(a.real).expanduser() if a.real else None)
                    if a.only in (None, "crowd"):
                        crowd_checks(C, br, work)
                    if a.only in (None, "narrator"):
                        narrator_screen(C, br, work, cap)
                        start_checks(C, br, work)
                        strip_checks(C, br, work)
                        pass_checks(C, br, work)
                        narrator_mutants(C, br, work)
                    if a.only == "strip":
                        strip_checks(C, br, work)
                    if a.only in (None, "notice"):
                        notice_checks(C, br, work, cap)
                    if a.only in (None, "narrator", "poses"):
                        pose_checks(C, br, work)
            finally:
                br.close()
    bad = [r for r in C.rows if not r[2]]
    print(f"\n{len(C.rows) - len(bad)}/{len(C.rows)} 통과")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
