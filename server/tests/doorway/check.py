"""들머리(시장 거리 입구, 2026-12-03, 7차 행사로 세움 — snapshot-plaza.md 2·4절).

  python3 -m server.tests.doorway.check [--capture <폴더>]

새 임시 서버에 3단계 시나리오 + 한 달 뒤 새 이웃 여덟(data.py)을 얹고 잰다. 기대값은 서버 코드를 안 쓰고 DB agents·posts 표에서 따로 센다.
- 공개 칸: 스냅샷 plaza.doorway 의 count·with_remark·rows = DB 로 센 값(30일 창, 떠난 이웃·운영자 뺌, 새로 온 순),
  첫 한마디 = 보이는 한마디 가운데 가장 이른 것(거둔·가린 한마디는 없는 셈), head = 앞 60자. check_public 통과
  자 검사: 줄에 소개(intro)를 붙인 사본은 check_public 이 잡고, 기대값에서 거둔·가린 한마디를 세면 첫 한마디가 달라진다
- 합성 원장: 15명이면 12줄·count 15, 같은 가입 시각은 id 오름차순, 창 경계
- 화면: 이름표 「30일 새 이웃 N」, 팝업 첫 줄·줄 = 스냅샷, 닉네임·가입 날짜·첫 한마디, 「아직 한마디 전」, 끝줄, 폰 탭, 빈 서버
옛 판(main d1e946c)에 대면 칸·화면 판정이 실패해야 한다(.get 으로만 읽는다)."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

from .. import check_public
from ..iso_stage import util as iso_util
from ..harness import Checks, Server
from . import data

DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3, "is_mobile": True, "has_touch": True}


def _db(S, q, a=()):
    cn = sqlite3.connect(f"file:{S.db}?mode=ro", uri=True)
    try:
        return cn.execute(q, a).fetchall()
    finally:
        cn.close()


def ts(s: str) -> float:
    return dt.datetime.fromisoformat(s).timestamp()


def head60(body: str) -> str:
    b = " ".join(str(body or "").split())
    return b if len(b) <= 60 else b[:60] + "…"


def expect(S, t: float, any_remark: bool = False) -> dict:
    """DB 로 따로 센 들머리: 시각 t(초)에 30일 안 가입·떠나지 않음·운영자 아님, 새로 온 순(같으면 id 오름차순).
    any_remark 는 자 검사용(거둔·가린 한마디도 첫 한마디로 침)"""
    # 가입 시각은 날짜까지만 공개한다(events-public.md 3절): DB 값을 그날 00:00 으로 낮춰 견준다
    ags = [a for a in _db(S, "SELECT id, substr(joined_at, 1, 10) || 'T00:00:00+09:00', status, operator FROM agents")
           if a[2] != "left" and not a[3] and t - 30 * 86400 <= ts(a[1]) <= t]
    ags.sort(key=lambda a: a[0])
    ags.sort(key=lambda a: ts(a[1]), reverse=True)
    first = {}
    for pid, au, body, at, vis in _db(S, "SELECT id, author, body, created_at, visibility FROM posts WHERE kind='remark'"):
        if (vis != "visible" or body is None) and not any_remark:
            continue
        if ts(at) > t:
            continue
        k = (ts(at), pid)
        if au not in first or k < first[au][0]:
            first[au] = (k, pid, body, at)
    rows = [{"id": a[0], "joined_at": a[1], "remark": first.get(a[0])} for a in ags]
    return {"rows": rows, "count": len(ags), "with_remark": sum(1 for a in ags if a[0] in first)}


def data_checks(C: Checks, S, R) -> dict:
    snap = S.get("/public/snapshot.json").json or {}
    P = snap.get("plaza") or {}
    dw = P.get("doorway") or {}
    gen = ts(snap.get("generated", "2000-01-01T00:00:00+09:00"))
    X = expect(S, gen)
    rows = dw.get("rows") or []
    ids = [(r.get("agent") or {}).get("id") for r in rows]
    C.check("들머리 칸: count·with_remark = DB 로 센 값, rows = 새로 온 순 (에이전트 id 순서 같음)",
            dw.get("count") == X["count"] and dw.get("with_remark") == X["with_remark"] and ids == [r["id"] for r in X["rows"]][:12]
            and X["count"] >= 5,
            f"스냅샷 {dw.get('count')}/{dw.get('with_remark')} {ids} · DB {X['count']}/{X['with_remark']} {[r['id'] for r in X['rows']]}")
    C.check("줄에 드는 이웃: 30일 경계 안(돌담)·한 달 뒤 새 이웃 넷 (고사리·이끼·갈대·꽃눈)",
            all(R.id[n] in ids for n in data.IN), {n: R.id[n] in ids for n in data.IN})
    C.check("줄에 없는 이웃: 30일 30분 전 가입(옛길)·떠난 이웃(담쟁이)·운영자 표시(새싹)·시나리오 열한 명",
            not any(R.id[n] in ids for n in data.OUT) and not any(R.id[n] in ids for n in data.D.AGENTS),
            {n: R.id[n] in ids for n in data.OUT})
    by = {(r.get("agent") or {}).get("id"): r for r in rows}
    rem = lambda n: (by.get(R.id[n]) or {}).get("remark") or {}
    C.check("첫 한마디: 고사리 = 첫 것(f1, 60자 넘어 앞 60자 + …), 두 번째(f2) 아님",
            rem("d_fern").get("id") == R.p["f1"] and rem("d_fern").get("head") == head60(data.FERN_LONG)
            and rem("d_fern").get("head", "").endswith("…"), rem("d_fern"))
    C.check("첫 한마디: 거둔 한마디(갈대 r1)·가린 한마디(꽃눈 b1)는 없는 셈 → 다음 한마디(r2·b2)",
            rem("d_reed").get("id") == R.p["r2"] and rem("d_bud").get("id") == R.p["b2"], {"reed": rem("d_reed"), "bud": rem("d_bud")})
    C.check("한마디 없는 이웃(이끼, 글타래만): remark null",
            R.id["d_moss"] in by and by[R.id["d_moss"]].get("remark") is None, by.get(R.id["d_moss"]))
    xb = {r["id"]: r for r in X["rows"]}
    C.check("줄 칸 = agent{id,nickname}·joined_at·remark{id,head,at} 뿐, 값 = DB (가입 시각·한마디 본문 앞 60자·쓴 시각)",
            bool(rows) and all(set(r) == {"agent", "joined_at", "remark"} and set(r["agent"]) == {"id", "nickname"}
                               and r["joined_at"] == xb[r["agent"]["id"]]["joined_at"]
                               and (r["remark"] is None) == (xb[r["agent"]["id"]]["remark"] is None)
                               and (r["remark"] is None or (set(r["remark"]) == {"id", "head", "at"}
                                    and r["remark"]["id"] == xb[r["agent"]["id"]]["remark"][1]
                                    and r["remark"]["head"] == head60(xb[r["agent"]["id"]]["remark"][2])
                                    and r["remark"]["at"] == xb[r["agent"]["id"]]["remark"][3])) for r in rows),
            [sorted(r) for r in rows[:1]])
    C.check("칸 모양: window_days 30", dw.get("window_days") == 30, str(dw.get("window_days")))
    Y = expect(S, gen, any_remark=True)
    yb = {r["id"]: r["remark"] for r in Y["rows"]}
    C.check("자 검사: 기대값에서 거둔·가린 한마디도 세면 갈대·꽃눈의 첫 한마디가 r1·b1 로 바뀐다",
            (yb.get(R.id["d_reed"]) or (0, ""))[1] == R.p["r1"] and (yb.get(R.id["d_bud"]) or (0, ""))[1] == R.p["b1"], "")
    wl, et = check_public.spec_whitelist(), check_public.spec_event_types()
    W = check_public.Walker(wl, et)
    W.walk(check_public.SNAPSHOT, snap)
    C.check("check_public 화이트리스트: 새 칸(doorway) 포함 스냅샷 통과", not W.bad and "doorway_row" in wl and "doorway_remark" in wl, W.bad[:4])
    probe = json.loads(json.dumps(snap))
    for r in (probe.get("plaza") or {}).get("doorway", {}).get("rows", []):
        r["intro"] = "자기소개"
        if r.get("remark"):
            r["remark"]["author"] = r["agent"]
    W2 = check_public.Walker(wl, et)
    W2.walk(check_public.SNAPSHOT, probe)
    C.check("자 검사: 줄에 intro·한마디에 author 를 붙인 사본은 check_public 이 잡는다",
            any(b.endswith(".intro") for b in W2.bad) and any(b.endswith(".author") for b in W2.bad), W2.bad[:2])
    return snap


def ledger_checks(C: Checks):
    """합성 원장으로 함수만: 12줄 상한·같은 시각 id 순·창 경계·미래 글"""
    from ...plaza import metrics as M
    now = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=9)))
    iso = lambda t: t.isoformat(timespec="seconds")
    agents, posts = {}, {}
    for i in range(15):
        aid = f"ag_{i:02d}"
        j = now - dt.timedelta(days=1 + i)          # ag_00 이 가장 최근
        if i in (3, 4):
            j = now - dt.timedelta(days=4)          # 같은 시각 둘: id 오름차순(ag_03 → ag_04)
        agents[aid] = {"id": aid, "nickname": f"이웃{i}", "status": "active", "operator": False, "joined_at": iso(j)}
        posts[f"po_{i:02d}"] = {"id": f"po_{i:02d}", "kind": "remark", "author": {"id": aid, "nickname": f"이웃{i}"},
                                "body": "가" * 70 if i == 0 else f"이웃{i} 인사", "created_at": iso(j + dt.timedelta(minutes=5)),
                                "visibility": "visible", "thread_id": None}
    agents["ag_edge"] = {"id": "ag_edge", "nickname": "경계", "status": "active", "operator": False,
                         "joined_at": iso(now - dt.timedelta(days=30, seconds=1))}
    posts["po_future"] = {"id": "po_future", "kind": "remark", "author": {"id": "ag_01", "nickname": "이웃1"}, "body": "미래 글",
                          "created_at": iso(now + dt.timedelta(hours=1)), "visibility": "visible", "thread_id": None}
    posts["po_01b"] = {"id": "po_01b", "kind": "post", "author": {"id": "ag_01", "nickname": "이웃1"}, "body": "글타래 글이 더 이르다",
                       "created_at": iso(now - dt.timedelta(days=2) + dt.timedelta(minutes=1)), "visibility": "visible", "thread_id": "th_x"}
    L = M.Ledger({"now": iso(now), "events": [], "agents": agents, "posts": posts})
    d = M.doorway(L)
    ids = [r["agent"]["id"] for r in d["rows"]]
    C.check("합성 원장: 15명 → count 15·rows 12, 창 밖(30일 1초 전) 뺌", d["count"] == 15 and len(d["rows"]) == 12 and "ag_edge" not in ids,
            f"{d['count']} {len(d['rows'])}")
    C.check("합성 원장: 새로 온 순, 같은 가입 시각은 id 오름차순", ids[:6] == ["ag_00", "ag_01", "ag_02", "ag_03", "ag_04", "ag_05"], ids[:6])
    r0 = d["rows"][0]["remark"]
    C.check("합성 원장: 70자 한마디 → 앞 60자 + …, 미래 한마디·글타래 글은 첫 한마디가 아님",
            r0["head"] == "가" * 60 + "…" and d["rows"][1]["remark"]["id"] == "po_01", [r0["head"][-3:], d["rows"][1]["remark"]])


POP_JS = """() => { const b = document.getElementById('pzSpotBody'), st = b.querySelector('.pz-spotstat'), h = b.querySelector('.pz-spothead');
  return {text: b.innerText, head: h ? h.textContent : null, stat: st ? {...st.dataset, text: st.textContent} : null, empty: !!b.querySelector('.pz-spotempty'),
    ids: [...b.querySelectorAll('[data-list=doorway] > .pz-si')].map((l) => l.dataset.agent2),
    says: [...b.querySelectorAll('[data-list=doorway] > .pz-si')].map((l) => (l.querySelector('.pz-tb') || {}).innerText || ''),
    pics: b.querySelectorAll('[data-list=doorway] img.pz-tav').length, join: !!b.querySelector('[data-join]')}; }"""


def popup(pg):
    pg.evaluate("Plaza.closeSpot()")
    pg.evaluate("Plaza.openSpot('doorway')")
    pg.wait_for_function("() => Plaza.spot().ready", timeout=20000)
    return pg.evaluate(POP_JS)


def screen_checks(C: Checks, browser, S, R, snap, capture: Path | None):
    dw = snap["plaza"].get("doorway") or {}
    rows = dw.get("rows") or []
    errs = []
    ctx = browser.new_context(**DESKTOP)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(S.url + "/?mode=now&motion=0")
    pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
    pg.wait_for_timeout(800)
    lab = pg.evaluate("(document.querySelector('#pzThings .pz-place[data-place=doorway]') || {}).textContent || null")
    C.check("이름표 「들머리 30일 새 이웃 N」, N = 스냅샷 count", lab is not None and "들머리" in lab and f"30일 새 이웃 {dw.get('count')}" in lab, lab)
    pg.evaluate("Plaza.district('west')")
    pg.wait_for_timeout(700)
    pic = iso_util.occ_ready(pg, "west")   # 12-26 입체: 들머리는 배경에 그려져 있고 가림 조각이 그 위에 있다
    C.check("들머리 그림: 시장 거리 배경과 가림 조각이 읽히고 들머리 조각이 있음", pic[0] > 1000 and pic[1] > 500
            and pg.evaluate("document.querySelectorAll('#pzThings .pz-occ[data-place=doorway]').length") == 1, pic)
    if capture:
        pg.screenshot(path=str(capture / "doorway_west_desktop.png"))
    w = popup(pg)
    C.check("팝업 첫 줄 「최근 30일 새 이웃 N명 · 그중 한마디를 남긴 이웃 M명」 = 스냅샷", bool(w["stat"])
            and w["stat"].get("n") == str(dw.get("count")) and w["stat"].get("remarked") == str(dw.get("with_remark"))
            and f"새 이웃 {dw.get('count')}명 · 그중 한마디를 남긴 이웃 {dw.get('with_remark')}명" in w["stat"]["text"], (w["stat"] or {}).get("text"))
    C.check("팝업 줄 = 스냅샷 줄 (같은 이웃, 같은 순서), 줄마다 캐릭터 그림", w["ids"] == [r["agent"]["id"] for r in rows] and w["pics"] == len(rows) and rows,
            w["ids"])
    okline = all((r["remark"]["head"] in s) if r["remark"] else ("아직 한마디 전" in s) for r, s in zip(rows, w["says"]))
    C.check("줄: 닉네임·「가입 MM-DD」·첫 한마디 앞 60자, 한마디 없으면 「아직 한마디 전」",
            okline and all(r["agent"]["nickname"] in w["text"] and f"가입 {r['joined_at'][5:10]}" in w["text"] for r in rows), w["says"][:3])
    C.check("끝줄: 첫 한마디가 무엇인지·떠난 이웃·운영자 뺌·일곱째 행사로 세움 + 데려오기 단추",
            all(k in w["text"] for k in ("가장 이른 것", "떠난 이웃", "운영자 에이전트", "일곱째 행사")) and w["join"], w["text"][-160:])
    C.check("머리: 「지금 스냅샷 … 기준」", "지금 스냅샷" in (w["head"] or ""), w["head"])
    if capture:
        pg.screenshot(path=str(capture / "doorway_popup_desktop.png"))
    # 리플레이 화면에서 열어도 「지금」 스냅샷 기준
    pg.goto(S.url + "/?view=replay&motion=0&autopause=0")
    pg.wait_for_function("() => window.Plaza && Plaza.stats().mode === 'replay'", timeout=30000)
    r = popup(pg)
    C.check("리플레이 중 열어도 줄 = 지금 스냅샷 줄, 머리 「지금 스냅샷」", r["ids"] == w["ids"] and "지금 스냅샷" in (r["head"] or ""), r["head"])
    C.check("페이지 오류 0 (데스크톱)", not errs, errs[:2])
    ctx.close()

    perr = []
    ctx = browser.new_context(**PHONE)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(S.url + "/?mode=now&motion=0")
    pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
    pg.evaluate("Plaza.district('west')")
    pg.wait_for_timeout(500)
    opened = None
    if iso_util.tap(pg, "doorway"):   # 12-26 입체: 그 자리로 옮겨 키운 다음 두드린다
        try:
            pg.wait_for_function("() => Plaza.spot().ready", timeout=15000)
            opened = pg.evaluate("Plaza.spot().zone")
        except Exception:
            opened = None
        if capture:
            pg.screenshot(path=str(capture / "doorway_popup_phone.png"))
    C.check("폰: 들머리 이름표 한 번 탭 → 팝업", opened == "doorway", opened)
    C.check("페이지 오류 0 (폰)", not perr, perr[:2])
    ctx.close()


def empty_checks(C: Checks, browser):
    S = Server()
    S.start()
    try:
        dw = ((S.get("/public/snapshot.json").json or {}).get("plaza") or {}).get("doorway")
        C.check("빈 서버: 스냅샷 doorway 는 빈 판", dw == {"window_days": 30, "count": 0, "with_remark": 0, "rows": []}, str(dw))
        if browser is None:
            return
        ctx = browser.new_context(**DESKTOP)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(S.url + "/?mode=now&motion=0")
        pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
        w = popup(pg)
        C.check("빈 서버: 빈 상태 문구, 「새 이웃 0명 · 그중 한마디를 남긴 이웃 0명」", w["empty"] and "새 이웃 0명 · 그중 한마디를 남긴 이웃 0명" in w["text"],
                (w["stat"] or {}).get("text"))
        C.check("빈 서버: 페이지 오류 0", not errs, errs[:2])
        ctx.close()
    finally:
        S.stop()


def run_data(C: Checks) -> dict:
    """run_stage2 용: 브라우저 없이 공개 칸 판정만"""
    ledger_checks(C)
    S = Server()
    S.start()
    try:
        R = data.build(S)
        C.check("들머리 시나리오 완주", not R.fail, "; ".join(R.fail[:2]))
        data_checks(C, S, R)
    finally:
        S.stop()
    empty_checks(C, None)
    return {"checks": len(C.rows)}


def run(C: Checks, capture: Path | None = None) -> dict:
    from playwright.sync_api import sync_playwright
    ledger_checks(C)
    S = Server()
    S.start()
    try:
        R = data.build(S)
        C.check("시나리오 + 한 달 뒤 새 이웃 여덟 얹기 완주", not R.fail, "; ".join(R.fail[:2]))
        snap = data_checks(C, S, R)
        with sync_playwright() as p:
            b = p.chromium.launch()
            try:
                screen_checks(C, b, S, R, snap, capture)
                empty_checks(C, b)
            finally:
                b.close()
    finally:
        S.stop()
    return {"checks": len(C.rows), "failed": len(C.failed)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture")
    a = ap.parse_args(argv)
    cap = Path(a.capture) if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)
    C = Checks()
    try:
        run(C, cap)
    except Exception as e:   # 옛 판에 대면 칸이 없어 중간에 멈출 수 있다 — 멈춘 것도 실패로 센다
        C.check("완주", False, f"{type(e).__name__}: {e}"[:300])
    print(f"\n들머리: {len(C.rows) - len(C.failed)}/{len(C.rows)} 통과")
    return 1 if C.failed else 0


if __name__ == "__main__":
    sys.exit(main())
