"""리플레이 잠자기 B'(2026-12-23, docs/faces.md 「쉬기와 잠」): 2시간 행 없으면 벤치로, 낮(07~23시 KST)엔 깨어 쉬기(rest),
6시간 넘거나 밤(23~07시 KST)이면 졸기(doze, 17 수면).

  python3 -m server.tests.sleep_rest.check [--work <폴더>] [--capture <폴더>]

stage3 시험 자료(docs/stage3/data)의 정적 사본에 지어낸 하루 리플레이를 얹고, 가짜 시계 아래 리플레이 시각을 경계마다 옮겨 잰다.
- 기대값은 화면 코드·stage3 기대값 함수와 따로, 아래 WANT 표에 글자 그대로 적었다(같은 식을 다시 계산하지 않는다)
- 경계: 2시간 정각(아직 행동)·2시간+30초, 6시간 정각(아직 쉬기)·6시간+30초, 06:59:30/07:00:00/07:00:30, 22:59:30/23:00:00/23:00:30,
  자정 가까이(23:59:59)·자정 넘어 첫 행(00:10) 뒤 새벽 02시. 리플레이 파일은 하루 단위라 자정을 넘는 재생은 없다
- 잰 것: 구역(벤치)·단계(rest/doze), 몸 그림 규칙(rest = 서 있는 그림, doze = 17 수면), 흐림(dim 클래스), 쉬기 클래스, 툴팁 「닉네임 · 마지막 기록 N시간 전」
- 브라우저 시간대는 KST 가 아닌 America/New_York(보는 사람의 시간대와 상관없이 KST 로 가르는지)
- 같은 자료·같은 리플레이 시각이면 벽시계(가짜 시계 시작 시각)가 달라도 같은 결과
- 자 검사(변이 사본 넷): 밤 경계 22시, 잠 기준 4시간, 보는 사람 시간대 시각(getHours), 쉬기 단계 없음(옛 규칙) — 각각 같은 표에서 「틀림」
- 다시 보기에서 벤치가 넘칠 때(12-27, 나눠 세우기): 열두 명이면 오래 쉰 아홉은 벤치에, 셋은 숨기지 않고 다른 두 동네에 나눠 선다. 아래 「넘침 팻말」 판정은 「지금」(24시간 조용한 이웃)에서 잰다
- 벤치가 붐빌 때(12-23): 3·9·12명 겹침, 12명 중 열째·열한째 벤치 말풍선(말풍선 이웃이 칸을 먼저 받음, 변이 둘), HTML 글자 닉네임(innerHTML 변이),
  폰 390·430 확대 단추가 벤치 이웃을 안 가림(폰 여덟 칸, 변이 하나)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

from ..stage3_check import DET_FLAGS, KST, REPO, Checks, plaza_site, serve, until

DATA = REPO / "docs" / "stage3" / "data"
DAY = "2026-09-24"
TZ_VIEWER = "America/New_York"

# 지어낸 하루: (이웃 번호, 행 시각 KST). 모두 한마디(post_created remark, 분수, 말풍선 없음)
ROWS = [(0, "00:10:00"), (1, "04:30:00"), (2, "08:00:00"), (3, "17:00:00"), (4, "20:50:00"), (5, "21:30:00")]

# 기대값(손으로 적음): 리플레이 시각 → {이웃 번호: None(행동 중, 제 구역) | ("rest"|"doze", 툴팁 N시간)}. 아직 행이 없는 이웃은 안 적는다
WANT = {
    "02:09:30": {0: None},                                  # 1시간 59분 30초
    "02:10:00": {0: None},                                  # 정확히 2시간: 아직 행동
    "02:10:30": {0: ("doze", 2)},                           # 밤 02시, 2시간 넘음 → 졸기
    "06:30:30": {0: ("doze", 6), 1: ("doze", 2)},
    "06:59:30": {0: ("doze", 6), 1: ("doze", 2)},           # 아직 밤
    "07:00:00": {0: ("doze", 6), 1: ("rest", 2)},           # 07:00:00 부터 낮
    "07:00:30": {0: ("doze", 6), 1: ("rest", 2)},           # 낮: 2시간 30초 → 깨어 쉬기, 6시간 50분은 그대로 졸기
    "10:29:30": {0: ("doze", 10), 1: ("rest", 5), 2: ("rest", 2)},
    "10:30:00": {0: ("doze", 10), 1: ("rest", 6), 2: ("rest", 2)},   # 정확히 6시간: 아직 쉬기
    "10:30:30": {0: ("doze", 10), 1: ("doze", 6), 2: ("rest", 2)},   # 6시간 넘음 → 졸기
    "22:59:30": {0: ("doze", 22), 1: ("doze", 18), 2: ("doze", 14), 3: ("rest", 5), 4: ("rest", 2), 5: None},
    "23:00:00": {0: ("doze", 22), 1: ("doze", 18), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 2), 5: None},   # 23:00:00 부터 밤(#3 은 6시간 정각이지만 밤이라 졸기)
    "23:00:30": {0: ("doze", 22), 1: ("doze", 18), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 2), 5: None},
    "23:30:30": {0: ("doze", 23), 1: ("doze", 19), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 2), 5: ("doze", 2)},
    "23:59:59": {0: ("doze", 23), 1: ("doze", 19), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 3), 5: ("doze", 2)},
}

MUTANTS = {   # 변이 이름 → (plaza.js 에서 바꿀 글자, 바꾼 글자)
    "밤 경계 22시": ("NIGHT_KST = [23, 7]", "NIGHT_KST = [22, 7]"),
    "잠 기준 4시간": ("IDLE_TO_SLEEP_MS = 6 * 3600e3", "IDLE_TO_SLEEP_MS = 4 * 3600e3"),
    "보는 사람 시간대(getHours)": ("const kstHour = (t) => new Date(t + 9 * 3600e3).getUTCHours();", "const kstHour = (t) => new Date(t).getHours();"),
    "쉬기 없음(옛 규칙)": ('(isNight(t) || idle > IDLE_TO_SLEEP_MS ? "doze" : "rest")', '"doze"'),
}

READ_JS = """() => { const st = Object.fromEntries(Plaza.stats().idleStages.map((x) => [x.id, x]));
  return [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((el) => { const b = el.querySelector('.pz-body');
    return {id: el.dataset.id, zone: (st[el.dataset.id] || {}).zone, stage: (st[el.dataset.id] || {}).stage, rule: b ? b.dataset.rule || null : null,
      src: b ? b.getAttribute('src') || ((b.querySelector('.pz-spr') || {dataset: {}}).dataset.pose || null) : null, dim: el.classList.contains('dim'), rest: el.classList.contains('rest'), title: el.getAttribute('title')}; }); }"""


def synth(ids: list[str]) -> dict:
    evs = []
    for i, (w, hms) in enumerate(ROWS):
        evs.append({"id": f"ev_rest{i:02d}", "type": "post_created", "at": f"{DAY}T{hms}+09:00", "actor": ids[w], "subject": f"po_rest{i}",
                    "data": {"kind": "remark", "thread_id": "th_rest"}, "nickname": None, "zone": "fountain", "bubble": None})
    return {"schema": 1, "date": DAY, "tz": "+09:00", "final": True, "generated": f"{DAY}T23:59:59+09:00", "events": evs, "scenes": [],
            "counts": {"bubbles": 0, "bubble_rows": 0}}


def make_site(work: Path, name: str, js: str | None = None) -> Path:
    site = plaza_site(work / name, DATA)
    if js is not None:
        (site / "web" / "plaza.js").write_text(js, encoding="utf-8")
    snap = json.loads((site / "public" / "snapshot.json").read_text(encoding="utf-8"))
    roster = [a for a in snap["plaza"]["roster"] if a.get("status") == "active" and not a.get("operator")]
    ids = [a["id"] for a in roster[:len({w for w, _ in ROWS})]]
    (site / "public" / "replay" / f"{DAY}.json").write_text(json.dumps(synth(ids), ensure_ascii=False), encoding="utf-8")
    idx = json.loads((site / "public" / "replay" / "index.json").read_text(encoding="utf-8"))
    idx["dates"] = [{"date": DAY, "bubbles": 0, "scenes": 0}] + idx["dates"]
    (site / "public" / "replay" / "index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    return site


def roster_of(site: Path) -> tuple[list[str], dict]:
    snap = json.loads((site / "public" / "snapshot.json").read_text(encoding="utf-8"))
    roster = [a for a in snap["plaza"]["roster"] if a.get("status") == "active" and not a.get("operator")]
    return [a["id"] for a in roster[:6]], {a["id"]: a for a in snap["plaza"]["roster"]}, snap


def measure(browser, site: Path, wall: dt.datetime, errs: list, capture: Path | None = None) -> dict:
    url, srv = serve(site)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, reduced_motion="reduce", timezone_id=TZ_VIEWER)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.clock.install(time=wall)
    pg.goto(f"{url}/?view=replay&motion=0&date={DAY}&autopause=0&speed=1")
    pg.wait_for_load_state("load")
    pg.clock.run_for(1500)
    until(pg, "!!(window.Plaza && Plaza.stats && Plaza.stats().faceTable)", tries=100)
    pg.evaluate(f"Plaza.replay({{date: '{DAY}', speed: 1, autopause: false}})")
    pg.clock.run_for(300)
    pg.click('[data-rp="play"]')   # 멈춤: 옮긴 시각 그대로 재야 2시간·6시간 정각을 잴 수 있다(재생 중이면 0.1초씩 흐른다)
    pg.clock.run_for(300)
    out = {}
    try:
        for hms in WANT:
            pg.evaluate(f"Plaza.seek('{DAY}T{hms}+09:00')")
            pg.clock.run_for(100)
            until(pg, "Plaza.stats().facesPending === 0", tries=60)
            pg.clock.run_for(100)
            out[hms] = pg.evaluate(READ_JS)
            if capture and hms in ("10:29:30", "23:00:30"):
                pg.screenshot(path=str(capture / f"sleep-{hms.replace(':', '')}.png"))
    finally:
        ctx.close()
        srv.shutdown()
    return out


def diff(got: dict, ids: list[str], roster: dict) -> list[str]:
    bad = []
    for hms, want in WANT.items():
        g = {x["id"]: x for x in got.get(hms, [])}
        if set(g) != {ids[w] for w in want}:
            bad.append(f"{hms} 화면에 선 이웃 {len(g)}명 ≠ 기대 {len(want)}명")
        for w, exp in want.items():
            x = g.get(ids[w])
            if not x:
                continue
            nick = (roster.get(ids[w]) or {}).get("nickname", "")
            if exp is None:
                ok = x["stage"] is None and x["zone"] == "fountain" and not x["dim"] and not x["rest"] and x["title"] is None and x["rule"] == "remark"
            else:
                stage, hrs = exp
                ok = (x["stage"] == stage and x["zone"] == "bench" and x["dim"] and x["rest"] == (stage == "rest")
                      and x["rule"] == ("rest" if stage == "rest" else "dim") and x["title"] == f"{nick} · 마지막 기록 {hrs}시간 전"
                      # 12-26 입체: 몸을 수면 표정 그림으로 바꾸지 않는다. 쉬기 = 선 모습이나 앉은 모습, 졸기 = 선 모습·앉은 모습·조는 동작(그림이 있는 캐릭터만)
                      and (x["src"] or "").split("_")[0] in (("stand", "sit") if stage == "rest" else ("stand", "sit", "doze")))
            if not ok:
                bad.append(f"{hms} #{w}: 기대 {exp} · 화면 {x['stage']}/{x['zone']}/{x['rule']}/dim {x['dim']}/rest {x['rest']}/{x['title']}")
    return bad


# ── 벤치가 붐빌 때(12-23 손질): 새벽에 열두 명이 모두 벤치에 있으면 칸 아홉 + 「+3명 더 쉬는 중」 팻말. 닉네임은 길이 상한(20자) 꼴도 섞는다
CROWD_NICKS = ["여울목", "새벽별", "늦게오는우체부아저씨와고양이두마리랑", "종이학"]
CROWD_AT = "03:00:00"
# 12-23 검수 하: HTML 글자가 든 닉네임(그린 이웃 하나·넘쳐서 안 그린 이웃 하나). 이름표·툴팁·팻말이 글자 그대로여야 하고 요소가 생기면 안 된다
HTML_NICKS = {"draw": "<img src=x onerror=__pzx=1>", "hide": '<b>굵게</b>&amp;"'}
CROWD_BUBBLE_AT = "03:00:30"   # 벤치 말풍선 행(구역 bench, 한마디). 얼굴 그림이 다 읽힌 뒤 03:00:29 로 옮겨 띄운다


def make_crowd(work: Path, name: str, n: int, js: str | None = None, bubbles: tuple[int, ...] = ()) -> tuple[Path, list[str], dict]:
    """n 명이 새벽에 모두 벤치. bubbles = id 순 번호들: 그 이웃은 CROWD_BUBBLE_AT 에 벤치에서 한마디(말풍선). n 이 12 면 HTML 닉네임 둘을 섞는다"""
    site = plaza_site(work / name, DATA)
    if js is not None:
        (site / "web" / "plaza.js").write_text(js, encoding="utf-8")
    snap = json.loads((site / "public" / "snapshot.json").read_text(encoding="utf-8"))
    ros = [a for a in snap["plaza"]["roster"] if a.get("status") == "active" and not a.get("operator")]
    i = 0
    while len(ros) < n:
        b = dict(ros[i % len(ros)], id=f"ag_000crowd{i:02d}", nickname=CROWD_NICKS[i % len(CROWD_NICKS)])
        snap["plaza"]["roster"].append(b)
        ros.append(b)
        i += 1
    ids = [a["id"] for a in ros[:n]]
    if n >= 12:
        order = sorted(ids)
        for a in ros[:n]:
            if a["id"] == order[1]:
                a["nickname"] = HTML_NICKS["draw"]
            elif a["id"] == order[-1]:
                a["nickname"] = HTML_NICKS["hide"]
    # 「지금」: 같은 n 명이 24시간 넘게 조용해 모두 벤치(말풍선 번호는 벤치에서 말풍선)
    snap["plaza"]["residents"] = [{"id": a["id"], "nickname": a["nickname"], "character": a["character"], "operator": False, "zone": "bench", "dim": True, "last_action": None, "next_visit": None, "type_tag": None,
                                   "bubble": {"icon": "actions/shout", "event_id": f"ev_crowdb{k:02d}"} if k in bubbles else None} for k, a in enumerate(sorted(ros[:n], key=lambda a: a["id"]))]
    (site / "public" / "snapshot.json").write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
    evs = [{"id": f"ev_crowd{k:02d}", "type": "post_created", "at": f"{DAY}T00:{10 + k * 2:02d}:00+09:00", "actor": a, "subject": f"po_crowd{k}",
            "data": {"kind": "remark", "thread_id": "th_crowd"}, "nickname": None, "zone": "fountain", "bubble": None} for k, a in enumerate(ids)]
    evs += [{"id": f"ev_crowdb{k:02d}", "type": "post_created", "at": f"{DAY}T{CROWD_BUBBLE_AT}+09:00", "actor": sorted(ids)[k], "subject": f"po_crowdb{k}",
             "data": {"kind": "remark", "thread_id": None}, "nickname": None, "zone": "bench", "bubble": "actions/shout"} for k in bubbles]
    day = {"schema": 1, "date": DAY, "tz": "+09:00", "final": True, "generated": f"{DAY}T23:59:59+09:00", "events": evs, "scenes": [],
           "counts": {"bubbles": len(bubbles), "bubble_rows": len(bubbles)}}
    (site / "public" / "replay" / f"{DAY}.json").write_text(json.dumps(day, ensure_ascii=False), encoding="utf-8")
    idx = json.loads((site / "public" / "replay" / "index.json").read_text(encoding="utf-8"))
    idx["dates"] = [{"date": DAY, "bubbles": len(bubbles), "scenes": 0}] + idx["dates"]
    (site / "public" / "replay" / "index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    return site, ids, {a["id"]: a["nickname"] for a in ros[:n]}


CROWD_JS = """(ids) => { const R = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
  const figs = [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].filter((el) => ids.includes(el.dataset.id)).map((el) => {
    const b = el.querySelector('.pz-spr'), t = el.querySelector('.pz-tag');
    return {id: el.dataset.id, body: R(b), tag: getComputedStyle(t).visibility === 'hidden' ? null : R(t), name: t.textContent, tagTitle: t.title || null, clipped: t.scrollWidth > t.clientWidth + 1,
      tagKids: t.children.length, bubble: !!el.querySelector('.pz-bubble'), title: el.getAttribute('title')}; });
  const m = document.getElementById('pzBenchMore'), lab = document.querySelector('#pzThings .pz-zone[data-zone=bench]');
  return {figs, wrap: R(document.getElementById('pzWrap')), more: m && !m.hidden ? {text: m.textContent, title: m.title, box: R(m)} : null,
    label: lab && getComputedStyle(lab).visibility !== 'hidden' ? R(lab) : null, zoom: R(document.getElementById('pzZoom') || document.body),
    zbtn: [...document.querySelectorAll('#pzZoom button')].filter((b) => b.offsetParent && getComputedStyle(b).display !== 'none').map(R),
    xss: typeof window.__pzx !== 'undefined', stray: document.querySelectorAll('#pzFigures img[src="x"], #pzFigures b, #pzBenchMore *').length}; }"""


def crowd_measure(browser, site: Path, ids: list[str], wall: dt.datetime, errs: list, vw: int, capture: Path | None = None, bubbles: int = 0, whole: bool = True, now: bool = False) -> dict:
    """now = 「지금」 화면(24시간 조용한 이웃의 벤치), 아니면 다시 보기 새벽 03시. 다시 보기는 세 동네를 차례로 띄워 by 에 담는다"""
    url, srv = serve(site)
    phone = vw <= 700   # 폰: 화면 폭 700 이하(PHONE_PX). 손가락 화면으로 띄운다
    ctx = browser.new_context(viewport={"width": vw, "height": 844 if phone else 900}, device_scale_factor=2 if phone else 1, is_mobile=phone, has_touch=phone,
                              reduced_motion="reduce", timezone_id=TZ_VIEWER)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    try:
        pg.clock.install(time=wall)
        pg.goto(f"{url}/?mode=now&motion=0" if now else f"{url}/?view=replay&motion=0&date={DAY}&autopause=0&speed=1")
        pg.wait_for_load_state("load")
        pg.clock.run_for(1500)
        until(pg, "!!(window.Plaza && Plaza.stats && Plaza.stats().faceTable)", tries=100)
        if now:   # 이웃이 다 그려진 뒤에 동네와 배율을 옮긴다
            until(pg, "document.querySelectorAll('#pzFigures .pz-agent').length > 0 && Plaza.stats().iso.pending === 0", tries=100)
            pg.clock.run_for(600)
        else:
            pg.evaluate(f"Plaza.replay({{date: '{DAY}', speed: 1, autopause: false}})")
            pg.clock.run_for(300)
            pg.click('[data-rp="play"]')
            pg.clock.run_for(300)
            pg.evaluate(f"Plaza.seek('{DAY}T{CROWD_AT}+09:00')")
            pg.clock.run_for(200)
        pg.evaluate("Plaza.district('east')")
        pg.clock.run_for(800)
        if phone and whole:   # 12-26 입체 폰: 시작 화면은 가운데만이라 「전체」 로 줄여 벤치 이웃을 모두 화면에 넣고 잰다
            pg.evaluate("document.querySelector('#pzZoom [data-z=fit]').click()")
            pg.clock.run_for(400)
        # 몸 그림(표정 그림 포함)이 다 읽혀야 상자 크기가 맞다
        for _ in range(80):
            if pg.evaluate("Plaza.stats().iso.pending === 0 && [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-spr')]"
                           ".every((b) => b.dataset.pose)"):
                break
            pg.clock.run_for(250)
            pg.wait_for_timeout(50)
        pg.clock.run_for(300)
        if bubbles and not now:   # 말풍선은 벽시계 2.6초만 뜬다: 얼굴이 다 읽힌 뒤 말풍선 행 1초 전으로 옮겨 띄우고 바로 잰다
            hh, mm, ss = CROWD_BUBBLE_AT.split(":")
            pg.evaluate(f"Plaza.seek('{DAY}T{hh}:{mm}:{int(ss) - 1:02d}+09:00')")
            pg.evaluate("Plaza.resume()")   # 위 재생 단추 누름으로 멈춰 있다: 다시 재생(빈 시간 건너뛰기는 옮긴 뒤라 꺼져 있음)
            for _ in range(30):
                pg.clock.run_for(100)
                if pg.evaluate("Plaza.stats().bubblesOnStage") >= bubbles:
                    break
            for _ in range(10):
                pg.clock.run_for(50)
                if pg.evaluate("Plaza.stats().iso.pending === 0 && [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-spr')].every((b) => b.dataset.pose)"):
                    break
        if not now:   # 넘친 이웃이 선 다른 동네도 띄워 잰다(샘·정원은 맨 뒤에: 말풍선이 뜬 채로)
            by = {}
            for d in ("west", "center", "east"):
                pg.evaluate("(d) => Plaza.district(d)", d)
                if phone and whole:
                    pg.evaluate("document.querySelector('#pzZoom [data-z=fit]').click()")
                pg.clock.run_for(250)
                pg.wait_for_timeout(60)
                here = set(pg.evaluate("(d) => Plaza.stats().stands.filter((s) => s.d === d).map((s) => s.id)", d))
                by[d] = pg.evaluate(CROWD_JS, ids)
                by[d]["figs"] = [f for f in by[d]["figs"] if f["id"] in here]
        out = pg.evaluate(CROWD_JS, ids) if now else {**by["east"], "by": by}
        out["benchCrowd"] = pg.evaluate("Plaza.stats().benchCrowd")
        out["benchCap"] = pg.evaluate("Plaza.stats().benchCap")
        if capture:
            pg.screenshot(path=str(capture / f"bench-crowd-{len(ids)}{'-b' if bubbles else ''}{'-now' if now else ''}-{vw}.png"))
        return out
    finally:
        ctx.close()
        srv.shutdown()


def crowd_bad(r: dict) -> list[str]:
    """겹침: 이름표끼리 0, 이름표 ↔ 다른 몸의 가운데 70%(그림 상자 양옆 투명 여백 뺌) 0, 몸끼리 가로 겹침 ≤ 작은 몸 폭의 25%(세로도 겹칠 때),
    벤치 이름표·넘침 팻말 ↔ 몸·이름표 0, 넘침 팻말 ↔ 벤치 이름표 0, 모두 무대 안"""
    ov = lambda a, b: bool(a and b) and a[0] < b[2] - 0.5 and a[2] > b[0] + 0.5 and a[1] < b[3] - 0.5 and a[3] > b[1] + 0.5   # 감춘 이름표(None)는 안 겹친다
    core = lambda b: [b[0] + (b[2] - b[0]) * 0.15, b[1], b[2] - (b[2] - b[0]) * 0.15, b[3]]
    bad, F = [], r["figs"]
    for i, A in enumerate(F):
        for B in F[i + 1:]:
            if ov(A["tag"], B["tag"]):
                bad.append(f"이름표 겹침 {A['name']}·{B['name']}")
            if ov(A["tag"], core(B["body"])) or ov(B["tag"], core(A["body"])):
                bad.append(f"이름표↔몸 {A['name']}·{B['name']}")
            a, b = A["body"], B["body"]
            if ov(a, b) and min(a[2], b[2]) - max(a[0], b[0]) > 0.25 * min(a[2] - a[0], b[2] - b[0]):
                bad.append(f"몸 겹침 {A['name']}·{B['name']} {min(a[2], b[2]) - max(a[0], b[0]):.0f}px")
    for nm, box in (("벤치 이름표", r["label"]), ("넘침 팻말", r["more"] and r["more"]["box"])):
        if box:
            for A in F:
                if ov(box, A["tag"]) or ov(box, core(A["body"])):
                    bad.append(f"{nm}↔{A['name']}")
    if r["more"] and r["label"] and ov(r["more"]["box"], r["label"]):
        bad.append("넘침 팻말↔벤치 이름표")
    w = r["wrap"]
    for A in F:
        for box in (A["body"], A["tag"]):
            if box and (box[0] < w[0] - 0.5 or box[2] > w[2] + 0.5 or box[3] > w[3] + 0.5):
                bad.append(f"무대 밖 {A['name']}")
                break
    return bad


SPREAD_MUTANTS = (("넘친 이웃을 숨김(앞 판)", "for (const f of bench) if (!sit.includes(f)) go.push(f);", ""),
                  ("이름 순서로 벤치에", "!!b.bubble - !!a.bubble || age(a, b)", "!!b.bubble - !!a.bubble"))


def spread_bad(r: dict, ids: list[str]) -> list[str]:
    """다시 보기에서 벤치가 넘칠 때. ids 는 마지막 기록이 이른 차례(make_crowd): 앞의 아홉이 벤치 몫"""
    by = {d: [f["id"] for f in x["figs"]] for d, x in r["by"].items()}
    bad = [f"안 그림 {i}" for i in ids if i not in sum(by.values(), [])]
    if set(by["east"]) != set(ids[:9]):
        bad.append(f"벤치에 오래 쉰 아홉이 아님 {len(by['east'])}")
    over = max(0, len(ids) - 9)
    if max(len(by["west"]), len(by["center"])) > (over + 1) // 2:
        bad.append(f"한 동네로 몰림 시장 {len(by['west'])} 중앙 {len(by['center'])}")
    bad += ["넘침 팻말"] if r["more"] else []
    return bad + [f"{d}: {b}" for d, x in r["by"].items() for b in crowd_bad({**x, "label": x["label"] if d == "east" else None})]


def crowd_checks(C: Checks, G: str, br, work: Path, wall: dt.datetime, errs: list, capture: Path | None) -> None:
    res, spread = {}, {}
    for n in (3, 9, 12):
        site, ids, nk = make_crowd(work, f"crowd{n}", n)
        res[n] = {vw: crowd_measure(br, site, ids, wall, errs, vw, capture, now=True) for vw in (1280, 1440, 1920)}
        spread[n] = (ids, {vw: crowd_measure(br, site, ids, wall, errs, vw, capture) for vw in (1280, 1440, 1920, 390)})
        if n == 12:
            hidden = [nk[i] for i in sorted(ids)[9:]]   # 자리는 id 순으로 나눈다: 열째부터 안 그림
    summary = {n: {vw: (len(r["figs"]), r["more"] and r["more"]["text"], crowd_bad(r)[:3]) for vw, r in v.items()} for n, v in res.items()}
    C.check(G, "다시 보기 새벽 03시, 3·9·12명 × 1280·1440·1920·폰 390: 아무도 안 숨고 팻말도 없음, 오래 쉰 아홉까지 벤치, 넘친 이웃은 다른 두 동네에 하나둘씩, 세 동네 모두 겹침 0",
            all(not spread_bad(r, ids) for ids, v in spread.values() for r in v.values()), {n: {vw: spread_bad(r, ids)[:3] or {d: len(x["figs"]) for d, x in r["by"].items()} for vw, r in v.items()} for n, (ids, v) in spread.items()})
    js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
    mut = {}
    for name, a, b in SPREAD_MUTANTS:
        ms, mids, _ = make_crowd(work, "crowd12-spread-mut", 12, js.replace(a, b))
        mut[name] = spread_bad(crowd_measure(br, ms, mids, wall, [], 1440), mids)[:2] if js.count(a) == 1 else None
    C.check(G, f"자 검사: 사본 {len(mut)}개({' · '.join(mut)})는 위 판정에서 「틀림」", all(mut.values()), mut)
    C.check(G, "「지금」 벤치가 붐빔(3·9·12명 × 1280·1440·1920): 이름표끼리·이름표↔몸·벤치 이름표·넘침 팻말 겹침 0, 몸끼리 가로 겹침 ≤ 25%, 무대 안",
            all(not crowd_bad(r) for v in res.values() for r in v.values()), summary)
    r12 = res[12][1440]
    C.check(G, "12명: 벤치에 아홉 명을 그리고 팻말 「+3명 더 쉬는 중」(툴팁에 안 그린 세 이웃 닉네임), 9명 이하는 팻말 없음",
            all(len(r["figs"]) == 9 and r["more"] and r["more"]["text"] == "+3명 더 쉬는 중" for r in res[12].values())
            and all(h in (r12["more"] or {}).get("title", "") for h in hidden)
            and all(len(r["figs"]) == n and r["more"] is None for n in (3, 9) for r in res[n].values()), summary)
    longs = [f for v in res.values() for r in v.values() for f in r["figs"] if f["clipped"]]
    C.check(G, "긴 닉네임(20자 꼴)은 이름표 폭 상한(화면 120px)에서 줄임표, 이름표 title 에 전체 이름",
            bool(longs) and all(f["tagTitle"] in (CROWD_NICKS[2], HTML_NICKS["draw"]) and f["tagTitle"] == f["name"] for f in longs),
            [(f["name"], f["tagTitle"]) for f in longs[:2]])
    # 12-23 검수 하: HTML 글자 닉네임. 이름표·이름표 title 은 글자 그대로, 팻말 title 에 숨긴 이웃 이름 글자 그대로, 요소·스크립트 없음
    figs12 = [f for r in res[12].values() for f in r["figs"]]
    drawn_html = [f for f in figs12 if f["name"] == HTML_NICKS["draw"]]
    C.check(G, "HTML 글자 닉네임: 이름표·title 글자 그대로(자식 요소 0), 넘침 팻말 title 에 「<b>굵게</b>&amp;\"」 글자 그대로, img·b 요소 0, onerror 안 돎",
            len(drawn_html) == 3 and all(f["tagKids"] == 0 and f["tagTitle"] == HTML_NICKS["draw"] for f in drawn_html)
            and all(HTML_NICKS["hide"] in ((r["more"] or {}).get("title") or "") and not r["xss"] and r["stray"] == 0 for r in res[12].values()),
            {vw: (len([f for f in r["figs"] if f["name"] == HTML_NICKS["draw"]]), (r["more"] or {}).get("title", "")[-30:], r["xss"], r["stray"]) for vw, r in res[12].items()})
    # 자 검사: 이름표를 innerHTML 로 넣는 변이면 위 판정이 「틀림」(요소가 생기거나 onerror 가 돎)
    js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
    tag_a = 'node("span", `pz-tag ${a.operator ? "op" : ""} ${f.zone === "arch" && S.mode === "now" ? "new" : ""}`, name)'
    tag_b = 'Object.assign(node("span", `pz-tag ${a.operator ? "op" : ""} ${f.zone === "arch" && S.mode === "now" ? "new" : ""}`), { innerHTML: name })'
    if js.count(tag_a) == 1:
        ms, mids, _ = make_crowd(work, "crowd12-html", 12, js.replace(tag_a, tag_b))
        mr = crowd_measure(br, ms, mids, wall, [], 1440, now=True)
        hit = [f for f in mr["figs"] if f["id"] == sorted(mids)[1]]
        caught = mr["xss"] or mr["stray"] > 0 or not hit or hit[0]["tagKids"] > 0 or hit[0]["name"] != HTML_NICKS["draw"]
        C.check(G, "자 검사: 이름표를 innerHTML 로 넣는 변이면 HTML 닉네임 판정이 「틀림」", caught,
                {"xss": mr["xss"], "stray": mr["stray"], "tag": hit and (hit[0]["name"], hit[0]["tagKids"])})
    else:
        C.check(G, "자 검사: 이름표 innerHTML 변이로 바꿀 글자", False, "바꿀 글자 없음")
    bubble_checks(C, G, br, work, wall, errs, capture)
    phone_checks(C, G, br, work, wall, errs, capture)
    # 자 검사: 앞 판 벤치 자리(셋 + 고리 +38·+14, 넘침 없음, 이름표 상한 없음)면 12명에서 겹침
    js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
    import re
    # 12-26 입체: 벤치 자리표는 지도 자료(iso-map)에 있다. 첫 자리 셋과 고리로 바꾼 사본
    old = re.sub(r'"bench":\[ \[.*?\] \]', '"bench":[ [900,640],[1000,700],[970,650] ]', js, count=1)
    old = old.replace("stand(f, s.find((q) => slotFree(f, q, placed)) || slotSpread(s).find((q) => slotOpen(f, q, placed)) || isoLeast(f, s, placed)); continue;", "stand(f, last); continue;")
    old = old.replace('f.crowd = !!seat && z === "bench" && !seat.has(f);', "f.crowd = false;")
    old = old.replace('f.el.classList.toggle("onbench", f.zone === "bench" && !f.roam);', "")
    if old.count("[ [900,640],[1000,700]") == 1 and "stand(f, last); continue;\n      }" in old and "f.crowd = false;" in old:
        site, ids, _ = make_crowd(work, "crowd-old", 12, old)
        ob = crowd_bad(crowd_measure(br, site, ids, wall, [], 1440, now=True))
        C.check(G, "자 검사: 앞 판 벤치 자리(셋 + 고리, 넘침 없음)면 12명 1440 에서 겹침", len(ob) > 0, f"{len(ob)} {ob[:3]}")
    else:
        C.check(G, "자 검사: 앞 판 벤치 자리로 바꿀 글자", False, "바꿀 글자 없음")


BUBBLE_SEATS = (9, 10)   # id 순 열째·열한째(넘치는 자리)가 벤치에서 말풍선
BUBBLE_MUTANTS = {   # 변이 이름 → (plaza.js 에서 바꿀 글자, 바꾼 글자)
    "말풍선 이웃도 넘치면 숨김": ("seat = new Set(bench.filter((f) => f.bubble || room-- > 0));", "seat = new Set(bench.slice(0, cap));"),
    "말풍선 이웃은 고리 자리(앞 판)": ("seat = new Set(bench.filter((f) => f.bubble || room-- > 0));", "seat = new Set(bench.filter((f, i) => f.bubble || i < cap));"),
}


def bubble_bad(r: dict, ids: list[str]) -> list[str]:
    want = {sorted(ids)[k] for k in BUBBLE_SEATS}
    drawn = {f["id"] for f in r["figs"]}
    bad = [f"말풍선 이웃 안 그림 {i}" for i in sorted(want - drawn)]
    bad += [f"말풍선 없음 {f['id']}" for f in r["figs"] if f["id"] in want and not f["bubble"]]
    bad += [f"말풍선 이웃이 팻말에 {i}" for i in r["benchCrowd"] if i in want]
    if len(r["figs"]) != 9 or not r["more"] or r["more"]["text"] != "+3명 더 쉬는 중":
        bad.append(f"그린 {len(r['figs'])} · 팻말 {r['more'] and r['more']['text']}")
    return bad + crowd_bad(r)


def bubble_checks(C: Checks, G: str, br, work: Path, wall: dt.datetime, errs: list, capture: Path | None) -> None:
    """12-23 검수 하: 벤치 열 명째 이상 + 벤치 말풍선. 말풍선 이웃은 넘쳐도 그리고(말풍선 수 = 행 수), 격자 칸을 먼저 받아 고리 자리에 서지 않는다"""
    site, ids, _ = make_crowd(work, "crowd12b", 12, bubbles=BUBBLE_SEATS)
    res = {vw: crowd_measure(br, site, ids, wall, errs, vw, capture, bubbles=len(BUBBLE_SEATS), now=True) for vw in (1280, 1440, 1920)}
    rp = crowd_measure(br, site, ids, wall, errs, 1440, capture, bubbles=len(BUBBLE_SEATS))
    talk = {f["id"] for f in rp["by"]["east"]["figs"] if f["bubble"]}
    C.check(G, "다시 보기: 벤치에서 말하는 열째·열한째 이웃은 다른 동네로 안 넘기고 벤치에서 말풍선을 띄운다, 열두 명 모두 그림",
            talk == {sorted(ids)[k] for k in BUBBLE_SEATS} and sum(len(x["figs"]) for x in rp["by"].values()) == 12 and len(rp["by"]["east"]["figs"]) == 9, {d: len(x["figs"]) for d, x in rp["by"].items()})
    C.check(G, "「지금」 벤치 12명 중 열째·열한째가 벤치에서 말풍선(1280·1440·1920): 둘 다 그리고 말풍선 뜸, 아홉 명 + 「+3명 더 쉬는 중」(말풍선 이웃은 팻말에 없음), 겹침 0",
            all(not bubble_bad(r, ids) for r in res.values()), {vw: bubble_bad(r, ids)[:3] for vw, r in res.items()})
    js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
    out = {}
    for name, (a, b) in BUBBLE_MUTANTS.items():
        if js.count(a) != 1:
            out[name] = "바꿀 글자 없음"
            continue
        ms, mids, _ = make_crowd(work, "crowd12b-mut", 12, js.replace(a, b), bubbles=BUBBLE_SEATS)
        out[name] = len(bubble_bad(crowd_measure(br, ms, mids, wall, [], 1440, bubbles=len(BUBBLE_SEATS), now=True), mids))
    C.check(G, f"자 검사: 변이 사본 {len(BUBBLE_MUTANTS)}개({' · '.join(BUBBLE_MUTANTS)})가 각각 벤치 말풍선 판정에서 「틀림」",
            all(isinstance(v, int) and v > 0 for v in out.values()), out)


def zoom_bad(r: dict) -> list[str]:
    ov = lambda a, b: bool(a) and a[0] < b[2] - 0.5 and a[2] > b[0] + 0.5 and a[1] < b[3] - 0.5 and a[3] > b[1] + 0.5
    return [f"확대 단추↔{f['name']}" for f in r["figs"] for z in r["zbtn"] if ov(f["body"], z) or ov(f["tag"], z)]


def phone_checks(C: Checks, G: str, br, work: Path, wall: dt.datetime, errs: list, capture: Path | None) -> None:
    """12-23 배포 확인: 폰 390 에서 오른쪽 아래 확대 「+」 단추가 벤치 앞줄 오른쪽 둘째 칸 이웃의 몸을 가림 → 앞 판은 폰에서 그 칸을 뺐다. 입체는 화면을 옮길 수 있어 아홉 칸 그대로"""
    res = {}
    for n in (2, 8, 12):
        site, ids, _ = make_crowd(work, f"crowd{n}-phone", n)
        res[n] = {vw: crowd_measure(br, site, ids, wall, errs, vw, capture, now=True) for vw in (390, 430)}
    summ = {n: {vw: (len(r["figs"]), r["benchCap"], r["more"] and r["more"]["text"], zoom_bad(r)[:2], crowd_bad(r)[:2]) for vw, r in v.items()} for n, v in res.items()}
    C.check(G, "「지금」 폰 390·430(벤치 2·8·12명) 「전체」 에서: 확대 단추가 벤치 이웃의 몸·이름표를 안 가림, 겹침 0, 칸 9(12명이면 아홉 + 「+3명 더 쉬는 중」, 8명 이하는 팻말 없음)",
            all(not zoom_bad(r) and not crowd_bad(r) and r["benchCap"] == 9 and r["zbtn"] for v in res.values() for r in v.values())
            and all(len(r["figs"]) == 9 and r["more"] and r["more"]["text"] == "+3명 더 쉬는 중" for r in res[12].values())
            and all(len(r["figs"]) == n and r["more"] is None for n in (2, 8) for r in res[n].values()), summ)
    # 12-26 입체: 폰 화면은 끌어서 옮길 수 있어 칸을 빼지 않는다(앞 판은 화면에 붙박이라 한 칸을 뺐다). 자는 시작 배율로 본다: 거기서는 단추가 이웃을 가린다
    ms, mids, _ = make_crowd(work, "crowd8-phone-start", 8)
    zb = zoom_bad(crowd_measure(br, ms, mids, wall, [], 390, whole=False, now=True))
    C.check(G, "자 검사: 시작 배율(가운데만)에서는 확대 단추가 벤치 이웃을 가린 것으로 잡힌다", len(zb) > 0, zb[:2])


def run(C: Checks, work: Path, capture: Path | None) -> None:
    from playwright.sync_api import sync_playwright
    G = "잠자기 B'"
    site = make_site(work, "site")
    ids, roster, snap = roster_of(site)
    wall = dt.datetime.fromisoformat(snap["generated"]).astimezone(KST) + dt.timedelta(minutes=1)
    errs: list[str] = []
    with sync_playwright() as p:
        br = p.chromium.launch(args=DET_FLAGS)
        try:
            got = measure(br, site, wall, errs, capture)
            bad = diff(got, ids, roster)
            C.check(G, f"경계 시각 {len(WANT)}개(2시간·6시간 정각과 ±30초, 06:59:30/07:00:00/07:00:30, 22:59:30/23:00:00/23:00:30, 새벽 02시, 23:59:59) × 이웃 여섯: "
                       "구역·단계·그림 규칙·흐림·쉬기 클래스·툴팁이 손으로 적은 표와 같음(브라우저 시간대 America/New_York)",
                    not bad and len(got) == len(WANT), f"틀림 {len(bad)} {bad[:3]}")
            rest_seen = sum(1 for v in got.values() for x in v if x["stage"] == "rest")
            doze_seen = sum(1 for v in got.values() for x in v if x["stage"] == "doze")
            C.check(G, "쉬기·졸기 둘 다 나옴(표가 한쪽만 재지 않음)", rest_seen >= 8 and doze_seen >= 20, f"쉬기 {rest_seen} · 졸기 {doze_seen}")
            got2 = measure(br, site, wall + dt.timedelta(hours=13, minutes=17), errs)
            C.check(G, "같은 자료·같은 리플레이 시각이면 벽시계가 13시간 17분 달라도 같은 결과(시계·무작위 없음)", got2 == got,
                    f"다른 시각 {[h for h in WANT if got2.get(h) != got.get(h)][:3]}")
            js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
            res = {}
            for name, (a, b) in MUTANTS.items():
                if js.count(a) != 1:
                    res[name] = "바꿀 글자 없음"
                    continue
                ms = make_site(work, "mut", js.replace(a, b))
                res[name] = len(diff(measure(br, ms, wall, []), ids, roster))
            C.check(G, f"자 검사: 변이 사본 {len(MUTANTS)}개({' · '.join(MUTANTS)})가 각각 같은 표에서 「틀림」",
                    all(isinstance(v, int) and v > 0 for v in res.values()), res)
            crowd_checks(C, G, br, work, wall, errs, capture)
            # 12-23 검수 하: ops/plaza_faces_dist.py 가 빈 폴더·기간 밖 --until 에서 IndexError 로 멈추던 것 → 종료 코드 2 와 사람 말
            import subprocess
            (work / "empty-replay").mkdir(exist_ok=True)
            dist = [subprocess.run([sys.executable, str(REPO / "ops" / "plaza_faces_dist.py"), str(d), "--faces", str(REPO / "web" / "faces.json"), *extra],
                                   capture_output=True, text=True) for d, extra in ((work / "empty-replay", []), (DATA / "replay", ["--until", "2000-01-01"]))]
            C.check(G, "ops/plaza_faces_dist.py: 빈 폴더·기간 밖 --until 이면 IndexError 없이 종료 코드 2 와 「리플레이 파일이 없어요」",
                    all(r.returncode == 2 and "리플레이 파일이 없어요" in r.stderr and "Traceback" not in r.stderr for r in dist),
                    [(r.returncode, r.stderr.strip()[-80:]) for r in dist])
            C.check(G, "페이지 오류 0", not errs, errs[:2])
        finally:
            br.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work")
    ap.add_argument("--capture")
    a = ap.parse_args(argv)
    work = Path(a.work).expanduser() if a.work else Path(tempfile.mkdtemp(prefix="plaza-sleep-"))
    work.mkdir(parents=True, exist_ok=True)
    cap = Path(a.capture).expanduser() if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)
    C = Checks()
    try:
        run(C, work, cap)
    except Exception as e:
        import traceback; traceback.print_exc()
        C.check("잠자기 B'", "완주", False, f"{type(e).__name__}: {e}"[:300])
    bad = [r for r in C.rows if not r["ok"]]
    print(f"\n잠자기 B': {len(C.rows) - len(bad)}/{len(C.rows)} 통과")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
