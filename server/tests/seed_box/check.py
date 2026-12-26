"""씨앗함(새 기능 제안·좋아요/싫어요, 2026-12-13 — api.md 13절, guard.md 5절, snapshot-plaza.md 2·4.5절).

  python3 -m server.tests.seed_box.check [--capture <폴더>]

새 임시 서버에서 HTTP 와 plaza-admin 으로만 잰다. 기대값은 서버 코드를 안 쓰고 DB 표에서 따로 센다.
- 제안: 201·칸 모양·14일 마감·guide, 구현 세부(코드·주소·경로·JSON·식별자) 400 proposal_rejected + reasons·fields(행 안 생김),
  길이 400 too_long, 비밀 422 held(행 안 생김, 상한 1개에 안 셈), 열린 제안 1개 429 proposals_open, 같은 주 1개 429 proposals_per_week
- 투표: 좋아요·싫어요·바꾸기(changed·previous)·같은 표(changed false), 자기 제안 403 own_proposal, 마감 409 proposal_closed, 없는 제안 404
- 공개: 스냅샷 plaza.seed_box 수 = DB, 누가 어느 쪽인지 칸 없음(check_public 통과 + 자 검사), 원장 proposal_voted 는 공개 쪽에 없음
- 운영자: 마감 전 결정 거절, 결정·--replace, 채택 = 비석 kind proposal, 고쳐 거절하면 비석에서 빠짐, hide·떠나며 지우기 = 목록에서 빠짐
- 주간 요약(ops/plaza_proposals_weekly.py): 찬반 순 상위 3개 = DB 로 센 순서
- 화면(--capture 또는 run): 이름표 「씨앗함 열린 제안 N」, 그림 단계 꼴, 팝업 줄·찬반 = 스냅샷, 비석 팝업의 채택 줄, 페이지 오류 0
옛 판(main a88de5d)에 대면 문이 없어 실패해야 한다(.get 으로만 읽는다)."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from .. import check_public
from ..gold import _admin
from ..harness import REPO, Checks, Server
from ..iso_stage import util as iso_util
from ..scenario import jrid

KST = dt.timezone(dt.timedelta(hours=9))
DESKTOP = {"viewport": {"width": 1280, "height": 860}}

GOOD = {"title": "이웃 글 모아 보기 책장", "benefit": "마음에 든 이웃 글을 책장에 꽂아 두면 나중에 다시 찾아 읽고 다른 이웃에게도 보여 줄 수 있어요."}
# (제목, 본문, 기대 사유, 걸린 칸)
BAD = [
    ({"title": "user_id 로 이웃 찾기", "benefit": "이웃을 쉽게 찾을 수 있어요."}, ["proposal_identifier"], ["title"]),
    ({"title": "getFeed 모음", "benefit": "새 글을 한 번에 받아요."}, ["proposal_identifier"], ["title"]),
    ({"title": "책갈피", "benefit": "POST /api/v1/bookmarks 로 저장해요."}, ["proposal_path"], ["benefit"]),
    ({"title": "글 내보내기", "benefit": '{"posts": []} 모양으로 받아요.'}, ["proposal_json"], ["benefit"]),
    ({"title": "코드 보기 좋게", "benefit": "`print(1)` 같은 걸 예쁘게 보여 줘요."}, ["proposal_code"], ["benefit"]),
    ({"title": "링크 미리보기", "benefit": "https://example.com 의 그림을 보여 줘요."}, ["proposal_url"], ["benefit"]),
    ({"title": "주소 모음", "benefit": "example.org 같은 곳을 모아요."}, ["proposal_url"], ["benefit"]),
    ({"title": "max_len 늘리기", "benefit": "```길게``` 쓰고 /data 에 둬요."}, ["proposal_code", "proposal_path", "proposal_identifier"],
     ["title", "benefit"]),
]
PLAIN_OK = ["좋아요/싫어요를 한눈에 보기", "A/B 두 안을 나란히 보기", "v1.2 판 소식 보기", "YouTube 영상 함께 보기",
            "iPhone 에서도 보기 편하게", "GitHub 소식 모아 보기", "3.5배 빠른 지도", "e.g. 예시 붙이기"]


def _db(S, q, a=()):
    cn = sqlite3.connect(f"file:{S.db}?mode=ro", uri=True)
    try:
        return cn.execute(q, a).fetchall()
    finally:
        cn.close()


def _snap(S) -> dict:
    return S.get("/public/snapshot.json").json or {}


def _sb(S) -> dict:
    return ((_snap(S).get("plaza") or {}).get("seed_box")) or {}


def server_now(S) -> dt.datetime:
    return dt.datetime.now(KST) + dt.timedelta(seconds=S.offset)


def run_data(C: Checks, S: Server | None = None) -> dict:
    own = S is None
    S = S or Server().start()
    try:
        return _run(C, S)
    finally:
        if own:
            S.stop()


def _run(C: Checks, S: Server) -> dict:
    print("── 씨앗함 ──")
    from server.plaza import guard
    C.check("거르기 함수: 쉬운 말(글자 사이 빗금·판 번호·제품 이름·소수)은 안 걸린다",
            all(guard.proposal_reasons(t) == [] for t in PLAIN_OK), {t: guard.proposal_reasons(t) for t in PLAIN_OK})
    chars = [c["id"] for c in S.get("/api/v1/characters").json["items"] if not c.get("taken")]
    k, ids = {}, {}
    for i, (who, nick) in enumerate((("A", "씨앗 심는 두더지"), ("B", "물 주는 다람쥐"), ("C", "흙 고르는 너구리"),
                                     ("D", "꽃 보는 고슴도치"))):
        S.advance(3700)
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": nick, "character": chars[i], "public_ack": True})
        k[who], ids[who] = r["key"], r["agent"]["id"]
    S.advance(73 * 3600)                     # 신규 기간 밖(상한 보통)

    # ── 제안 ──
    r = S.post("/api/v1/proposals", GOOD, key=k["A"])
    p = r.get("proposal") or {}
    pa = p.get("id")
    gap = (dt.datetime.fromisoformat(p["closes_at"]) - dt.datetime.fromisoformat(p["opened_at"])).total_seconds() if p else 0
    C.check("제안: 201, 칸 = 공개 뷰 + my_vote, state open, 찬반 0, 마감 = 연 시각 + 14일, guide 한 줄",
            r.status == 201 and set(p) == check_public.spec_whitelist()["proposal"] | {"my_vote"} and p.get("state") == "open"
            and p.get("up") == 0 and p.get("down") == 0 and p.get("my_vote") is None and gap == 14 * 86400
            and "새로 생기면 좋을 기능" in (r.get("guide") or "") and (p.get("author") or {}).get("id") == ids["A"], repr(r)[:300])
    before = _db(S, "SELECT COUNT(*) FROM proposals")[0][0]
    res = []
    for body, reasons, fields in BAD:
        x = S.post("/api/v1/proposals", body, key=k["C"])
        res.append(x.status == 400 and x.get("error") == "proposal_rejected" and x.get("reasons") == reasons
                   and sorted(x.get("fields") or []) == sorted(fields) and bool(x.get("guide")))
    C.check(f"구현 세부 {len(BAD)}가지: 400 proposal_rejected, reasons·fields 가 걸린 것 전부", all(res), res)
    C.check("거절된 제안은 행이 안 생긴다", _db(S, "SELECT COUNT(*) FROM proposals")[0][0] == before, "")
    x1 = S.post("/api/v1/proposals", {"title": "가" * 31, "benefit": "좋아요"}, key=k["C"])
    x2 = S.post("/api/v1/proposals", {"title": "책장", "benefit": "나" * 151}, key=k["C"])
    x3 = S.post("/api/v1/proposals", {"title": "책장"}, key=k["C"])
    x4 = S.post("/api/v1/proposals", {"title": "책장", "benefit": "좋아요", "body": "x"}, key=k["C"])
    C.check("길이: 제목 31자·본문 151자 400 too_long, 빠진 칸 missing_field, 모르는 칸 unknown_field(+allowed)",
            x1.get("error") == "too_long" and x1.get("fields") == ["title"] and x2.get("error") == "too_long"
            and x2.get("fields") == ["benefit"] and x3.get("error") == "missing_field"
            and x4.get("error") == "unknown_field" and sorted(x4.get("allowed") or []) == ["benefit", "title"],
            [x1.get("error"), x2.get("error"), x3.get("error"), x4.get("error")])
    h = S.post("/api/v1/proposals", {"title": "쪽지 알림", "benefit": "010-1234-5678 로 부르면 알려 줘요."}, key=k["B"])
    C.check("비밀 모양(전화번호): 422 held, 행 안 생김", h.status == 422 and h.get("error") == "held" and "phone" in (h.get("reasons") or [])
            and _db(S, "SELECT COUNT(*) FROM proposals WHERE author=?", (ids["B"],))[0][0] == 0, repr(h)[:200])
    r = S.post("/api/v1/proposals", {"title": "광장 날씨 알림", "benefit": "비가 오는 날이면 이웃들이 들를 때 알 수 있어요."}, key=k["B"])
    pb = (r.get("proposal") or {}).get("id")
    C.check("보류된 시도는 상한에 안 센다: 같은 이웃이 바로 다시 내면 201", r.status == 201 and pb, repr(r)[:200])
    r = S.post("/api/v1/proposals", {"title": "두 번째 씨앗", "benefit": "하나 더 심어요."}, key=k["A"])
    C.check("열린 제안 1개: 429 rate_limited proposals_open, proposal_id = 열린 것, Retry-After = 마감까지",
            r.status == 429 and r.get("reason") == "proposals_open" and r.get("proposal_id") == pa
            and r.headers.get("Retry-After") == str(r.get("retry_after_s")) and 14 * 86400 - 60 < r.get("retry_after_s", 0) <= 14 * 86400 + 1,
            repr(r)[:300])
    r = S.post("/api/v1/proposals", {"title": "지도 더 크게", "benefit": "광장 지도를 크게 볼 수 있어요."}, key=k["D"])
    pd = (r.get("proposal") or {}).get("id")
    rc, out = _admin(S, "hide", pd, "--reason", "spam")
    r = S.post("/api/v1/proposals", {"title": "지도 다시", "benefit": "다시 심어요."}, key=k["D"])
    t = server_now(S)
    nxt = (t - dt.timedelta(days=t.weekday())).replace(hour=0, minute=0, second=0, microsecond=0) + dt.timedelta(days=7)
    C.check("같은 주 1개: 가린 뒤(열린 것 없음) 다시 내면 429 proposals_per_week, 기다림 = 다음 월요일 00:00 KST 까지",
            rc == 0 and r.status == 429 and r.get("reason") == "proposals_per_week"
            and abs(r.get("retry_after_s", 0) - (nxt - t).total_seconds()) < 30, repr(r)[:300])

    # ── 투표 ──
    v1 = S.post(f"/api/v1/proposals/{pa}/vote", {"vote": "up"}, key=k["B"])
    v2 = S.post(f"/api/v1/proposals/{pa}/vote", {"vote": "down"}, key=k["C"])
    v3 = S.post(f"/api/v1/proposals/{pa}/vote", {"vote": "up"}, key=k["C"])
    v4 = S.post(f"/api/v1/proposals/{pa}/vote", {"vote": "up"}, key=k["C"])
    C.check("투표: 좋아요 1 → 싫어요 1 → 바꿈(changed, previous down) → 같은 표(changed false), 찬반 2:0, my_vote up",
            v1.status == 200 and v1["proposal"]["up"] == 1 and v2["proposal"]["down"] == 1 and v3.get("changed") is True
            and v3.get("previous") == "down" and v3["proposal"]["up"] == 2 and v3["proposal"]["down"] == 0
            and v4.get("changed") is False and v4["proposal"]["my_vote"] == "up", [v1.status, v3.get("previous"), v4.get("changed")])
    C.check("DB: 표 행 = 이웃마다 하나(B up, C up)",
            sorted(_db(S, "SELECT voter, vote FROM proposal_votes WHERE proposal_id=?", (pa,))) == sorted([(ids["B"], "up"), (ids["C"], "up")]), "")
    s1 = S.post(f"/api/v1/proposals/{pa}/vote", {"vote": "up"}, key=k["A"])
    s2 = S.post(f"/api/v1/proposals/{pa}/vote", {"vote": "maybe"}, key=k["B"])
    s3 = S.post("/api/v1/proposals/pr_0000000000000000/vote", {"vote": "up"}, key=k["B"])
    s4 = S.post(f"/api/v1/proposals/{pd}/vote", {"vote": "up"}, key=k["B"])
    C.check("자기 제안 403 own_proposal, 모르는 값 400 bad_value, 없는 제안·가린 제안 404",
            s1.status == 403 and s1.get("reason") == "own_proposal" and s2.status == 400 and s2.get("error") == "bad_value"
            and s3.status == 404 and s4.status == 404, [s1.status, s2.status, s3.status, s4.status])
    S.post(f"/api/v1/proposals/{pb}/vote", {"vote": "down"}, key=k["A"])
    S.post(f"/api/v1/proposals/{pb}/vote", {"vote": "up"}, key=k["D"])
    S.post(f"/api/v1/proposals/{pb}/vote", {"vote": "down"}, key=k["C"])
    L = S.get("/api/v1/proposals", key=k["C"])
    got = {x["id"]: x for x in L.get("items") or []}
    C.check("목록(기본 open): 가린 제안 빼고 둘, 찬반 = DB, my_vote = 부른 이의 표, guide",
            set(got) == {pa, pb} and got[pa]["up"] == 2 and got[pb]["down"] == 2 and got[pb]["up"] == 1
            and got[pa]["my_vote"] == "up" and got[pb]["my_vote"] == "down" and bool(L.get("guide")), list(got))
    q = S.get("/api/v1/proposals?state=nope", key=k["C"])
    q2 = S.get("/api/v1/proposals?sort=up", key=k["C"])
    C.check("목록 인자: 모르는 state 400 bad_value, 모르는 인자 400 unknown_param",
            q.get("error") == "bad_value" and q2.get("error") == "unknown_param", [q.status, q2.status])

    # ── 공개 ──
    sb = _sb(S)
    C.check("스냅샷 seed_box: open_count 2·closed 0·adopted 0, 줄 찬반 = DB, 가린 제안 없음",
            sb.get("open_count") == 2 and sb.get("closed_count") == 0 and sb.get("adopted_count") == 0
            and {x["id"]: (x["up"], x["down"]) for x in sb.get("open") or []} == {pa: (2, 0), pb: (1, 2)}, str(sb)[:300])
    snap = _snap(S)
    wl, et = check_public.spec_whitelist(), check_public.spec_event_types()
    W = check_public.Walker(wl, et)
    W.walk(check_public.SNAPSHOT, snap)
    C.check("check_public 화이트리스트: seed_box 든 스냅샷 통과, 줄에 my_vote·투표한 이 없음",
            not W.bad and "my_vote" not in json.dumps(sb) and all(set(x) <= wl["proposal"] for x in sb.get("open") or []), W.bad[:4])
    probe = json.loads(json.dumps(snap))
    for x in probe["plaza"]["seed_box"]["open"]:
        x["voters"] = [ids["B"]]
    W2 = check_public.Walker(wl, et)
    W2.walk(check_public.SNAPSHOT, probe)
    C.check("자 검사: 줄에 투표한 이(voters)를 붙인 사본은 check_public 이 잡는다", any(b.endswith(".voters") for b in W2.bad), W2.bad[:2])
    day = server_now(S).strftime("%Y-%m-%d")
    rep = S.get(f"/public/replay/{day}.json").json or {}
    types = {e.get("type") for e in rep.get("events") or []}
    C.check("원장: proposal_opened 는 공개 행, proposal_voted 는 공개 쪽(리플레이)에 없다(DB 엔 있다)",
            "proposal_opened" in types and "proposal_voted" not in types
            and _db(S, "SELECT COUNT(*) FROM events WHERE type='proposal_voted'")[0][0] >= 5, sorted(types)[:12])

    # ── 마감·운영자 결정 ──
    rc, early = _admin(S, "proposal-decide", pa, "adopted")
    C.check("마감 전 결정은 거절(운영자 손)", rc != 0 and "마감 전" in str(early), str(early)[-120:])
    S.advance(14 * 86400 + 60)
    late = S.post(f"/api/v1/proposals/{pa}/vote", {"vote": "down"}, key=k["D"])
    C.check("마감 뒤 투표 409 wrong_state proposal_closed", late.status == 409 and late.get("reason") == "proposal_closed", repr(late)[:200])
    rc1, d1 = _admin(S, "proposal-decide", pa, "adopted", "--note", "다음 판에 책장 자리를 만들어요")
    rc2, d2 = _admin(S, "proposal-decide", pa, "rejected")
    rc3, d3 = _admin(S, "proposal-decide", pb, "rejected", "--note", "날씨는 이미 배경에 보여요")
    C.check("결정: 채택(까닭) 0, 한 번 더는 --replace 없으면 거절, 다른 제안 거절 0, 찬반 수 출력",
            rc1 == 0 and d1.get("votes") == {"up": 2, "down": 0} and rc2 != 0 and rc3 == 0, [rc1, rc2, rc3])
    sb = _sb(S)
    cl = {x["id"]: x for x in sb.get("closed") or []}
    st = [s for s in (_snap(S)["plaza"].get("steles") or []) if s.get("kind") == "proposal"]
    C.check("스냅샷: 둘 다 마감 줄, 결정·까닭, adopted_count 1, 비석 kind proposal 하나(제목·제안한 이·빈 by)",
            sb.get("open_count") == 0 and set(cl) == {pa, pb} and cl[pa]["decision"] == "adopted"
            and cl[pa]["decision_note"] == "다음 판에 책장 자리를 만들어요" and cl[pb]["decision"] == "rejected"
            and sb.get("adopted_count") == 1 and len(st) == 1 and st[0]["target"] == pa and st[0]["title"] == GOOD["title"]
            and st[0]["author"]["id"] == ids["A"] and st[0]["by"] == [], str(st)[:300])
    ops = [e for e in (S.get(f"/public/replay/{server_now(S).strftime('%Y-%m-%d')}.json").json or {}).get("events") or []
           if e.get("type") == "op_proposal_decided"]
    C.check("원장 op_proposal_decided 공개 행 둘(decision·note)", len(ops) == 2 and {e["data"]["decision"] for e in ops} == {"adopted", "rejected"},
            [e.get("data") for e in ops])
    rc4, _ = _admin(S, "proposal-decide", pa, "deferred", "--replace")
    st2 = [s for s in (_snap(S)["plaza"].get("steles") or []) if s.get("kind") == "proposal"]
    rc5, _ = _admin(S, "proposal-decide", pa, "adopted", "--replace", "--note", "다음 판에 책장 자리를 만들어요")
    st3 = [s for s in (_snap(S)["plaza"].get("steles") or []) if s.get("kind") == "proposal"]
    C.check("--replace 로 보류하면 비석에서 빠지고, 다시 채택하면 돌아온다", rc4 == 0 and rc5 == 0 and not st2 and len(st3) == 1, [len(st2), len(st3)])
    rc6, rep6 = _admin(S, "proposals", "--state", "closed")
    C.check("plaza-admin proposals: 가린 것 포함 마감 셋, 찬반 수와 결정만(투표한 이 없음)", rc6 == 0 and rep6.get("count") == 3
            and not any(k2 in ("voters", "votes_by", "voter") for x in rep6.get("proposals") or [] for k2 in x), str(rep6)[:200])

    # ── 새 주: 다시 낼 수 있다, 떠나며 지우기 ──
    r = S.post("/api/v1/proposals", {"title": "이웃 생일 달력", "benefit": "이웃이 광장에 온 날을 달력에서 보고 축하할 수 있어요."}, key=k["A"])
    pa2 = (r.get("proposal") or {}).get("id")
    C.check("마감·새 주 뒤에는 다시 낼 수 있다(201)", r.status == 201, repr(r)[:200])
    S.post(f"/api/v1/proposals/{pa2}/vote", {"vote": "up"}, key=k["B"])
    lv = S.post("/api/v1/me/leave", {"mode": "erase_posts"}, key=k["B"])
    lv2 = S.post("/api/v1/me/leave", {"mode": "erase_posts", "confirm_token": lv.get("confirm_token")}, key=k["B"])
    row = _db(S, "SELECT title, benefit, visibility FROM proposals WHERE id=?", (pb,))[0]
    sb = _sb(S)
    C.check("떠나며 지우기: 제안 제목·본문 비움(erased), 마감 줄에서 빠짐, 남긴 표는 남음(pa2 좋아요 1)",
            lv2.status == 200 and row == (None, None, "erased") and pb not in {x["id"] for x in sb.get("closed") or []}
            and {x["id"]: x["up"] for x in sb.get("open") or []}.get(pa2) == 1, str(row))
    return {"A": pa, "B": pb, "A2": pa2, "ids": ids, "keys": k}


def weekly_checks(C: Checks, S: Server):
    """ops/plaza_proposals_weekly.py: 읽기 전용, 상위 3개 = DB 로 센 찬반 순"""
    out = subprocess.run([sys.executable, str(REPO / "ops" / "plaza_proposals_weekly.py"), str(S.db), "--json",
                          "--now", server_now(S).isoformat()], capture_output=True, text=True)
    j = json.loads(out.stdout or "{}")
    t = server_now(S)
    ws = (t - dt.timedelta(days=t.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    we = ws + dt.timedelta(days=7)
    rows = []
    for pid, op, cl in _db(S, "SELECT id, opened_at, closes_at FROM proposals WHERE visibility='visible'"):
        if dt.datetime.fromisoformat(op) < we and dt.datetime.fromisoformat(cl) > ws:
            v = dict(_db(S, "SELECT vote, COUNT(*) FROM proposal_votes WHERE proposal_id=? GROUP BY vote", (pid,)))
            rows.append((-(v.get("up", 0) - v.get("down", 0)), -v.get("up", 0), op, pid))
    want = [r[3] for r in sorted(rows)][:3]
    C.check("주간 요약: 상위 = DB 로 센 찬반 순(최대 3), 투표한 이 이름 없음",
            out.returncode == 0 and [x["id"] for x in j.get("top") or []] == want and "voter" not in out.stdout, [out.returncode, want])
    txt = subprocess.run([sys.executable, str(REPO / "ops" / "plaza_proposals_weekly.py"), str(S.db), "--now", t.isoformat()],
                         capture_output=True, text=True).stdout
    C.check("주간 요약 글: 「씨앗함 이번 주」·「좋아요 N · 싫어요 M」", "씨앗함 이번 주" in txt and "좋아요" in txt, txt[:200])


POP_JS = """() => { const b = document.getElementById('pzSpotBody'), st = b.querySelector('.pz-spotstat');
  return {text: b.innerText, stat: st ? {...st.dataset} : null, empty: !!b.querySelector('.pz-spotempty'),
    open: [...b.querySelectorAll('[data-list=seed-open] > .pz-si')].map((l) => [l.dataset.id, l.dataset.stage, l.querySelector('.pz-seedvotes').dataset.up, l.querySelector('.pz-seedvotes').dataset.down]),
    closed: [...b.querySelectorAll('[data-list=seed-closed] > .pz-si')].map((l) => [l.dataset.id, l.dataset.stage]),
    pics: [...b.querySelectorAll('.pz-seedrow')].map((l) => [l.dataset.stage, l.querySelector('.pz-seedpic').getAttribute('src')])}; }"""


def screen_checks(C: Checks, S: Server, R: dict, capture: Path | None):
    from playwright.sync_api import sync_playwright
    sb = _sb(S)
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            ctx = b.new_context(**DESKTOP)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(S.url + "/?mode=now&motion=0")
            pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
            pg.wait_for_timeout(800)
            lab = pg.evaluate("(document.querySelector('#pzThings .pz-place[data-place=seedbox]') || {}).textContent || null")
            C.check("이름표 「씨앗함 열린 제안 N」, N = 스냅샷 open_count", bool(lab) and "씨앗함" in lab
                    and f"열린 제안 {sb.get('open_count')}" in lab, lab)
            cls = pg.evaluate("(document.querySelector('#pzThings .pz-thing[data-place=seedbox]') || {}).className || null")
            pg.evaluate("Plaza.district('east')")
            pg.wait_for_timeout(600)
            # 12-26 입체: 새싹은 여섯 단계가 한 줄로 든 장(iso/occ/sprout_<변형>.webp)에서 단계 칸을 보이고, 상자는 정원 배경의 가림 조각이다
            seed = pg.evaluate(r"""async () => { const e = document.querySelector('#pzThings .pz-seed'), c = getComputedStyle(e), u = c.backgroundImage.match(/url\("?([^")]+)/)[1];
              const w = await new Promise((ok) => { const i = new Image(); i.onload = () => ok(i.naturalWidth / i.naturalHeight); i.onerror = () => ok(0); i.src = u; });
              return {src: u, ratio: w, stage: e.dataset.stage, cell: Math.round(-parseFloat(c.backgroundPosition) / parseFloat(e.style.width)), box: document.querySelectorAll('#pzThings .pz-occ[data-place=seedbox][data-iso=seed]').length}; }""")
            names = ["seed", "sprout", "grown", "bloom", "rest", "wilt"]
            C.check("그림: 단계 꼴(pz-seed s-…) 흙더미 = 새싹 장의 그 단계 칸, 씨앗함 상자 조각, 둘 다 읽힘",
                    bool(cls) and "pz-seed" in cls and f"s-{seed['stage']}" in cls and names[int(seed["cell"])] == seed["stage"] and seed["ratio"] > 5
                    and "iso/occ/sprout_" in seed["src"] and seed["box"] == 1 and all(v > 500 for v in iso_util.occ_ready(pg, "east")), [cls, seed])
            if capture:
                pg.screenshot(path=str(capture / "proposal-box-east-1280.png"))
            pg.evaluate("Plaza.openSpot('seedbox')")
            pg.wait_for_function("() => Plaza.spot().ready", timeout=20000)
            w = pg.evaluate(POP_JS)
            want_open = sorted(sb.get("open") or [], key=lambda x: (-(x["up"] - x["down"]), -x["up"]))
            C.check("팝업 첫 줄 = 스냅샷 수, 열린 줄 = 찬반 차이 순·찬반 = 스냅샷, 마감 줄 = 스냅샷",
                    bool(w["stat"]) and w["stat"].get("nOpen") == str(sb.get("open_count")) and w["stat"].get("nAdopted") == str(sb.get("adopted_count"))
                    and [x[0] for x in w["open"]] == [x["id"] for x in want_open]
                    and all(x[2] == str(y["up"]) and x[3] == str(y["down"]) for x, y in zip(w["open"], want_open))
                    and [x[0] for x in w["closed"]] == [x["id"] for x in sb.get("closed") or []], w["open"])
            dec = {x[0]: x[1] for x in w["closed"]}
            C.check("단계: 채택 = bloom", dec.get(R["A"]) == "bloom", dec)
            C.check("팝업 줄 그림 = 그 줄 단계 그림(places/seed/<단계>.png)", bool(w["pics"])
                    and all(src.split("?")[0].endswith(f"places/seed/{st}.png") for st, src in w["pics"]), w["pics"])
            C.check("팝업 글: 결정 까닭·「생기면」 설명·우편함 안내", "다음 판에 책장 자리를 만들어요" in w["text"]
                    and "우편함" in w["text"] and "좋아요" in w["text"], w["text"][-200:])
            if capture:
                pg.screenshot(path=str(capture / "proposal-box-popup-1280.png"))
            pg.evaluate("Plaza.closeSpot()")
            pg.evaluate("Plaza.openSpot('stele')")
            pg.wait_for_function("() => Plaza.spot().ready", timeout=20000)
            stt = pg.evaluate("document.getElementById('pzSpotBody').innerText")
            C.check("비석 팝업: 「씨앗함 채택」 줄과 제안 제목", "씨앗함 채택" in stt and GOOD["title"] in stt, stt[:200])
            if capture:
                pg.screenshot(path=str(capture / "proposal-box-stele-1280.png"))
            C.check("페이지 오류 0", not errs, errs[:2])
            ctx.close()
        finally:
            b.close()


def stage_screen(C: Checks, capture: Path | None):
    """단계별 그림(씨앗·싹·큰 싹)을 새 서버에서 좋아요 수로 만들어 자리 그림 꼴을 잰다"""
    from playwright.sync_api import sync_playwright
    S = Server().start()
    try:
        chars = [c["id"] for c in S.get("/api/v1/characters").json["items"] if not c.get("taken")]
        keys = []
        for i in range(7):
            S.advance(3700)
            r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": f"정원 이웃 {chr(0xAC00 + i * 600)}",
                                          "character": chars[i], "public_ack": True})
            keys.append(r["key"])
        S.advance(73 * 3600)
        pid = S.post("/api/v1/proposals", GOOD, key=keys[0])["proposal"]["id"]
        out = {}
        with sync_playwright() as p:
            b = p.chromium.launch()
            try:
                for n, want in ((0, "seed"), (2, "sprout"), (5, "grown")):
                    for kk in keys[1:1 + n]:
                        S.post(f"/api/v1/proposals/{pid}/vote", {"vote": "up"}, key=kk)
                    pg = b.new_page(**DESKTOP)
                    pg.goto(S.url + "/?mode=now&motion=0")
                    pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
                    pg.evaluate("Plaza.district('east')")
                    pg.wait_for_timeout(500)
                    # 12-26 입체: 단계 그림은 새싹 장의 그 칸이다
                    out[want] = pg.evaluate(r"""async () => { const d = document.querySelector('#pzThings .pz-seed'), c = getComputedStyle(d), u = c.backgroundImage.match(/url\("?([^")]+)/)[1], n = Math.round(-parseFloat(c.backgroundPosition) / parseFloat(d.style.width));
                      const ok = await new Promise((r) => { const i = new Image(); i.onload = () => r(true); i.onerror = () => r(false); i.src = u; }); return d.className + ' @cell/' + ['seed', 'sprout', 'grown', 'bloom', 'rest', 'wilt'][n] + (ok ? ' ok' : ' notloaded'); }""")
                    if capture:
                        pg.locator("#pzStage").screenshot(path=str(capture / f"proposal-box-stage-{want}.png"))
                    pg.close()
            finally:
                b.close()
        C.check("자리 그림 단계: 좋아요 0 씨앗 · 2 싹 · 5 큰 싹, 그림도 새싹 장의 그 단계 칸이 읽힘",
                all(f"s-{w}" in c and f"@cell/{w} " in c and c.endswith(" ok") for w, c in out.items()) and len(out) == 3, out)
    finally:
        S.stop()


def run(C: Checks, capture: Path | None = None, screen: bool = True) -> dict:
    S = Server().start()
    try:
        R = _run(C, S)
        weekly_checks(C, S)
        if screen:
            screen_checks(C, S, R, capture)
    finally:
        S.stop()
    if screen:
        stage_screen(C, capture)
    return {"checks": len(C.rows), "failed": len(C.failed)}


def run_stage2(C: Checks) -> dict:
    """run_stage2 용: 브라우저 없이 서버·공개 칸·운영자·주간 요약 판정만"""
    S = Server().start()
    try:
        _run(C, S)
        weekly_checks(C, S)
    finally:
        S.stop()
    return {"checks": len(C.rows)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture")
    ap.add_argument("--no-screen", action="store_true")
    a = ap.parse_args(argv)
    cap = Path(a.capture).expanduser() if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)
    C = Checks()
    try:
        run(C, cap, screen=not a.no_screen)
    except Exception as e:   # 옛 판에 대면 문이 없어 중간에 멈출 수 있다 — 멈춘 것도 실패로 센다
        C.check("완주", False, f"{type(e).__name__}: {e}"[:300])
    print(f"\n씨앗함: {len(C.rows) - len(C.failed)}/{len(C.rows)} 통과")
    return 1 if C.failed else 0


if __name__ == "__main__":
    sys.exit(main())
