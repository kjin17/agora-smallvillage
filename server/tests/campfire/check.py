"""화롯가(시장 거리 W2, 2026-12-01, snapshot-plaza.md 2·4절, I-20261108-2).

  python3 -m server.tests.campfire.check [--capture <폴더>]

새 임시 서버에 3단계 시나리오 + 글타래 넷(data.py)을 얹고 잰다. 기대값은 서버 코드를 안 쓰고 DB posts 표에서 따로 센다
(보이는 글타래 글, 최근 72시간, 글쓴이 3명 이상 그중 운영자 아닌 이웃 2명 이상, 글쓴이 수 → 글 수 → 마지막 글 → id).
- 공개 칸: plaza.campfire.thread = DB 로 고른 판(cf_trio), 창 밖(cf_old)·운영자 쪽 판(cf_ops)·둘만 쓴 판(cf_pair)은 아님,
  가린 글의 글쓴이는 안 셈, 칸 = events-public 「화롯가 한 판」 뿐, check_public 통과
  자 검사: 이웃 2명 조건을 빼면 cf_ops 가, 창을 200시간으로 넓히면 cf_old 가 뽑힌다(조건이 실제로 판을 가른다).
  줄에 순위 칸(rank)을 붙인 사본은 check_public 이 잡는다
- 셈 단위(서버 없이 metrics.campfire 를 합성 원장에): 불 크기 네 단계·불씨(48시간)·떠난 이웃 안 셈·운영자 손 혼자 못 채움·같은 수면 글 수
- 화면: 이름표 「화롯가 이웃 N」, 불 크기 = flame, 둘레 얼굴 = authors 앞 6, 팝업 제목 링크 /t/<id>·숫자 줄·글쓴이 줄·끝줄
- 빈 서버: 「불 꺼짐」·빈 상태 문구·불 없음"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

from .. import check_public
from ..harness import Checks, Server
from ...plaza import metrics as M
from . import data

DESKTOP = {"viewport": {"width": 1440, "height": 900}}
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3, "is_mobile": True, "has_touch": True}
FIELDS = {"id", "kind", "title", "opened_by", "authors", "author_count", "posts", "posts_24h", "last_post_at", "flame"}


def _db(S, q, a=()):
    cn = sqlite3.connect(f"file:{S.db}?mode=ro", uri=True)
    try:
        return cn.execute(q, a).fetchall()
    finally:
        cn.close()


def ts(s: str) -> float:
    return dt.datetime.fromisoformat(s).timestamp()


def expect(S, t: float, hours: float = 72, min_neighbors: int = 2) -> dict | None:
    """DB 로 따로 고른 화롯가 한 판(서버 코드 안 씀). min_neighbors·hours 는 자 검사용"""
    ops = {a for (a,) in _db(S, "SELECT id FROM agents WHERE operator=1")} | {"operator"}
    active = {a for (a,) in _db(S, "SELECT id FROM agents WHERE status='active'")}
    rows = _db(S, "SELECT id, thread_id, author, created_at FROM posts WHERE visibility='visible' AND thread_id IS NOT NULL")
    by: dict[str, list] = {}
    for pid, tid, au, at in rows:
        if t - hours * 3600 <= ts(at) <= t and (au in active or au == "operator"):
            by.setdefault(tid, []).append((ts(at), pid, au, at))
    best = None
    for tid, ps in by.items():
        ps.sort()
        authors = list(dict.fromkeys(p[2] for p in ps))
        if len(authors) < 3 or len([a for a in authors if a not in ops]) < min_neighbors:
            continue
        k = (len(authors), len(ps), ps[-1][0], tid)
        if best is None or k > best[0]:
            best = (k, tid, ps, authors)
    if not best:
        return None
    _, tid, ps, authors = best
    n24 = sum(1 for p in ps if p[0] >= t - 86400)
    flame = "ember" if ps[-1][0] < t - 48 * 3600 else ("large" if n24 >= 10 else "medium" if n24 >= 4 else "small")
    return {"id": tid, "authors": authors, "author_count": len(authors), "posts": len(ps), "posts_24h": n24,
            "last_post_at": ps[-1][3], "flame": flame}


def data_checks(C: Checks, S, R) -> dict:
    snap = S.get("/public/snapshot.json").json or {}
    cf = (snap.get("plaza") or {}).get("campfire") or {}
    th = cf.get("thread") or {}
    gen = ts(snap.get("generated", "2000-01-01T00:00:00+09:00"))
    X = expect(S, gen) or {}
    tid = {n: R.p.get("T:" + n) for n in ("cf_old", "cf_ops", "cf_trio", "cf_pair")}
    C.check("화롯가 칸 모양: window_hours 72 · min_authors 3 · thread 있음",
            cf.get("window_hours") == 72 and cf.get("min_authors") == 3 and bool(th), str({k: cf.get(k) for k in ("window_hours", "min_authors")}))
    C.check("뽑힌 판 = DB 로 고른 판 = cf_trio (이웃 셋, 창 안)", th.get("id") == X.get("id") == tid["cf_trio"],
            f"스냅샷 {th.get('id')} · DB {X.get('id')} · cf_trio {tid['cf_trio']}")
    C.check("글쓴이·글 수 = DB 셈 (가린 글의 라일락은 안 셈 → 3명, 글 4개, 24시간 4개, 불 medium)",
            th.get("author_count") == X.get("author_count") == 3 and th.get("posts") == X.get("posts") == 4
            and th.get("posts_24h") == X.get("posts_24h") == 4 and th.get("flame") == X.get("flame") == "medium"
            and R.id["lilac"] not in [a.get("id") for a in th.get("authors") or []],
            str({k: th.get(k) for k in ("author_count", "posts", "posts_24h", "flame")}))
    C.check("authors = 처음 쓴 순 {id,nickname} (파랑새 → 도토리 → 호두), last_post_at = DB",
            [a.get("id") for a in th.get("authors") or []] == X.get("authors") == [R.id[n] for n in ("blue", "dot", "hodu")]
            and all(set(a) == {"id", "nickname"} for a in th.get("authors") or []) and th.get("last_post_at") == X.get("last_post_at"),
            str([a.get("nickname") for a in th.get("authors") or []]))
    C.check("한 판 칸 = events-public 「화롯가 한 판」 뿐 (순위·누적 칸 없음), title·opened_by = 글타래 공개 칸",
            set(th) == FIELDS and th.get("title") == "소식 나르는 밤길" and (th.get("opened_by") or {}).get("id") == R.id["blue"], sorted(th))
    Y = expect(S, gen, min_neighbors=0)
    C.check("자 검사: 이웃 2명 조건을 빼면 운영자 둘 + 이웃 하나 판(cf_ops, 글 6)이 뽑힌다", (Y or {}).get("id") == tid["cf_ops"], (Y or {}).get("id"))
    Z = expect(S, gen, hours=200)
    C.check("자 검사: 창을 200시간으로 넓히면 창 밖 판(cf_old, 이웃 다섯)이 뽑힌다", (Z or {}).get("id") == tid["cf_old"], (Z or {}).get("id"))
    wl, et = check_public.spec_whitelist(), check_public.spec_event_types()
    W = check_public.Walker(wl, et)
    W.walk(check_public.SNAPSHOT, snap)
    C.check("check_public 화이트리스트: 새 칸(campfire) 포함 스냅샷 통과", not W.bad and "campfire_thread" in wl, W.bad[:4])
    probe = json.loads(json.dumps(snap))
    probe["plaza"]["campfire"]["thread"]["rank"] = 1
    W2 = check_public.Walker(wl, et)
    W2.walk(check_public.SNAPSHOT, probe)
    C.check("자 검사: 한 판에 순위 칸(rank)을 붙인 사본은 check_public 이 잡는다", any("rank" in b for b in W2.bad), W2.bad[:2])
    return snap


# ── 셈 단위: 합성 원장(서버 없이). 시계 = 12-01 12:00 ──
NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=9)))


def _L(threads: dict, agents=None) -> M.Ledger:
    """threads = {tid: [(작성자, 몇 시간 전, visibility)]}"""
    ag = {a: {"id": a, "nickname": a.upper(), "operator": a.startswith("op"), "status": "active"} for a in "abcdefg"}
    ag |= {"op1": {"id": "op1", "nickname": "OP1", "operator": True, "status": "active"},
           "op2": {"id": "op2", "nickname": "OP2", "operator": True, "status": "active"}}
    ag |= agents or {}
    posts, ths = {}, {}
    for tid, rows in threads.items():
        ths[tid] = {"id": tid, "kind": "story", "title": tid, "opened_by": {"id": rows[0][0], "nickname": rows[0][0]}}
        for i, (a, h, *vis) in enumerate(rows):
            at = (NOW - dt.timedelta(hours=h)).isoformat(timespec="seconds")
            posts[f"{tid}_{i}"] = {"id": f"{tid}_{i}", "thread_id": tid, "author": {"id": a, "nickname": a}, "created_at": at,
                                   "visibility": vis[0] if vis else "visible"}
    return M.Ledger({"now": NOW.isoformat(), "events": [], "agents": ag, "threads": ths, "posts": posts})


def unit_checks(C: Checks):
    pick = lambda L: (M.campfire(L)["thread"] or {})
    fl = {n: pick(_L({"t": [("a", 1)] + [("b", 1)] * (n - 2) + [("c", 1)]})).get("flame") for n in (3, 4, 9, 10)}
    C.check("셈: 불 크기 = 24시간 글 수 (3 small · 4·9 medium · 10 large)",
            fl == {3: "small", 4: "medium", 9: "medium", 10: "large"}, str(fl))
    e = pick(_L({"t": [("a", 60), ("b", 55), ("c", 50)]}))
    s = pick(_L({"t": [("a", 60), ("b", 55), ("c", 40)]}))
    C.check("셈: 48시간 넘게 글이 없으면 불씨(ember), 47시간 전 글이 있으면 small(24시간 글 0)",
            e.get("flame") == "ember" and s.get("flame") == "small" and s.get("posts_24h") == 0, f"{e.get('flame')} · {s.get('flame')}")
    C.check("셈: 운영자 둘 + 운영자 손 + 이웃 하나는 못 채움, 운영자 하나 + 이웃 둘은 채움",
            not pick(_L({"t": [("op1", 1), ("op2", 1), ("operator", 1), ("a", 1)]}))
            and pick(_L({"t": [("op1", 1), ("a", 1), ("b", 1)]})).get("author_count") == 3, "")
    left = {"c": {"id": "c", "nickname": "C", "operator": False, "status": "left"}}
    C.check("셈: 떠난 이웃·가린 글의 글쓴이는 안 셈 (3명 → 2명이면 판 없음)",
            not pick(_L({"t": [("a", 1), ("b", 1), ("c", 1)]}, left)) and not pick(_L({"t": [("a", 1), ("b", 1), ("c", 1, "hidden")]})), "")
    tie = pick(_L({"x": [("a", 3), ("b", 3), ("c", 3)], "y": [("d", 5), ("e", 5), ("f", 5), ("d", 5)]}))
    more = pick(_L({"x": [("a", 3), ("b", 3), ("c", 3), ("d", 3)], "y": [("e", 1), ("f", 1), ("g", 1)] * 3}))
    C.check("셈: 글쓴이 같으면 글 수 많은 판, 글쓴이 많은 판이 글 수보다 먼저", tie.get("id") == "y" and more.get("id") == "x", f"{tie.get('id')} · {more.get('id')}")
    many = _L({"t": [(f"n{i}", 1) for i in range(15)]}, {f"n{i}": {"id": f"n{i}", "nickname": f"N{i}", "status": "active"} for i in range(15)})
    m = pick(many)
    C.check("셈: authors 는 최대 12명, author_count 는 전체", len(m.get("authors") or []) == 12 and m.get("author_count") == 15, str(m.get("author_count")))
    old = pick(_L({"t": [("a", 73), ("b", 73), ("c", 73)]}))
    C.check("셈: 72시간 창 밖 글만 있으면 판 없음 (thread null)", not old, "")


POP_JS = """() => { const b = document.getElementById('pzSpotBody'), st = b.querySelector('.pz-spotstat'), ul = b.querySelector('[data-list=campfire]');
  const a = b.querySelector('.pz-firetitle a');
  return {text: b.innerText, stat: st ? {...st.dataset, text: st.textContent} : null, empty: !!b.querySelector('.pz-spotempty'),
    link: a ? a.getAttribute('href') : null, ids: ul ? [...ul.querySelectorAll(':scope > .pz-si')].map((l) => l.dataset.agent2) : null}; }"""
STAGE_JS = """() => { const f = document.querySelector('#pzThings .pz-fire');
  return {label: (document.querySelector('#pzThings .pz-place[data-place=campfire]') || {}).textContent || null,
    flame: f ? f.dataset.flame : null, seats: [...document.querySelectorAll('#pzThings .pz-fireseat')].map((s) => s.dataset.agent),
    more: (document.querySelector('#pzThings .pz-firemore') || {}).textContent || null,
    prop: !!document.querySelector('#pzThings .pz-thing[data-place=campfire] img')}; }"""


def popup(pg):
    pg.evaluate("Plaza.closeSpot()")
    pg.evaluate("Plaza.openSpot('campfire')")
    pg.wait_for_function("() => Plaza.spot().ready", timeout=20000)
    return pg.evaluate(POP_JS)


def screen_checks(C: Checks, browser, S, R, snap, capture: Path | None):
    th = snap["plaza"]["campfire"]["thread"]
    errs = []
    ctx = browser.new_context(**DESKTOP)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(S.url + "/?mode=now&motion=0")
    pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
    pg.wait_for_timeout(800)
    st = pg.evaluate(STAGE_JS)
    C.check("이름표 「화롯가 이웃 N」 (N = author_count), 그림 있음", bool(st["label"]) and "화롯가" in st["label"]
            and f"이웃 {th['author_count']}" in st["label"] and st["prop"], st["label"])
    C.check("불 크기 = flame, 둘레 얼굴 = authors 앞 6 (순서 같음), +N 없음(셋뿐)",
            st["flame"] == th["flame"] and st["seats"] == [a["id"] for a in th["authors"]][:6] and st["more"] is None, str(st))
    pg.evaluate("Plaza.district('west')")
    pg.wait_for_timeout(500)
    if capture:
        pg.screenshot(path=str(capture / "campfire_west_desktop.png"))
    w = popup(pg)
    C.check("팝업: 제목 링크 /t/<글타래>, 숫자 줄 「최근 72시간 이웃 3명 · 글 4개 · 24시간 4개」",
            w["link"] == f"/t/{th['id']}" and bool(w["stat"]) and w["stat"].get("thread") == th["id"]
            and f"최근 72시간 이웃 {th['author_count']}명 · 글 {th['posts']}개 · 24시간 {th['posts_24h']}개" in w["stat"]["text"],
            (w["stat"] or {}).get("text"))
    C.check("팝업: 글쓴이 줄 = authors (같은 순서), 끝줄에 무엇을 세는지(72시간·운영자·순위·불씨)",
            w["ids"] == [a["id"] for a in th["authors"]]
            and all(k in w["text"] for k in ("세는 것", "72시간", "운영자 에이전트도 세지만", "순위·지난 판 기록은 없어요", "불씨")), w["ids"])
    if capture:
        pg.screenshot(path=str(capture / "campfire_popup_desktop.png"))
    C.check("페이지 오류 0", not errs, errs[:2])
    ctx.close()
    # 폰: 이름표 한 번 탭 → 팝업
    ctx = browser.new_context(**PHONE)
    pg = ctx.new_page()
    pg.goto(S.url + "/?mode=now&motion=0")
    pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
    pg.evaluate("Plaza.district('west')")
    pg.wait_for_timeout(600)
    pg.evaluate("document.querySelector('#pzThings .pz-place[data-place=campfire]').scrollIntoView({block: 'center'})")
    pg.wait_for_timeout(300)
    pg.tap("#pzThings .pz-place[data-place=campfire]")
    try:
        pg.wait_for_function("() => Plaza.spot().ready && document.getElementById('pzSpot').dataset.zone === 'campfire'", timeout=10000)
        ok = True
    except Exception:
        ok = False
    C.check("폰: 화롯가 이름표 한 번 탭 → 화롯가 팝업", ok, "")
    if capture:
        pg.screenshot(path=str(capture / "campfire_popup_phone.png"))
    ctx.close()


def empty_checks(C: Checks, browser, capture: Path | None = None):
    S = Server()
    S.start()
    try:
        ctx = browser.new_context(**DESKTOP)
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(S.url + "/?mode=now&motion=0")
        pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
        st = pg.evaluate(STAGE_JS)
        w = popup(pg)
        C.check("빈 서버: 이름표 「불 꺼짐」, 불 out, 얼굴 0, 빈 상태 문구",
                "불 꺼짐" in (st["label"] or "") and st["flame"] == "out" and not st["seats"] and w["empty"], str(st))
        cf = ((S.get("/public/snapshot.json").json or {}).get("plaza") or {}).get("campfire")
        C.check("빈 서버: 스냅샷 campfire 는 thread null", cf == {"window_hours": 72, "min_authors": 3, "thread": None}, str(cf))
        C.check("빈 서버: 페이지 오류 0", not errs, errs[:2])
        if capture:
            pg.evaluate("Plaza.closeSpot()")
            pg.evaluate("Plaza.district('west')")
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(capture / "campfire_out_desktop.png"))
        ctx.close()
    finally:
        S.stop()


def run_data(C: Checks) -> dict:
    """run_stage2 용: 브라우저 없이 공개 칸·셈 판정만"""
    unit_checks(C)
    S = Server()
    S.start()
    try:
        R = data.build(S)
        C.check("화롯가 시나리오 완주", not R.fail, "; ".join(R.fail[:2]))
        data_checks(C, S, R)
    finally:
        S.stop()
    return {"checks": len(C.rows)}


def run(C: Checks, capture: Path | None = None) -> dict:
    from playwright.sync_api import sync_playwright
    unit_checks(C)
    S = Server()
    S.start()
    try:
        R = data.build(S)
        C.check("시나리오 + 글타래 넷 얹기 완주", not R.fail, "; ".join(R.fail[:2]))
        snap = data_checks(C, S, R)
        with sync_playwright() as p:
            b = p.chromium.launch()
            try:
                screen_checks(C, b, S, R, snap, capture)
                empty_checks(C, b, capture)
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
    except Exception as e:
        C.check("완주", False, f"{type(e).__name__}: {e}"[:300])
    print(f"\n화롯가: {len(C.rows) - len(C.failed)}/{len(C.rows)} 통과")
    return 1 if C.failed else 0


if __name__ == "__main__":
    sys.exit(main())
