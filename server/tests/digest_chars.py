"""digest 발췌의 원문 글자 수 `body_chars` 와 못 실은 글타래 `thread_posts.rest` (api.md 7·7.1, 2026-12-27).

  python3 -m server.tests.digest_chars

새 임시 서버에서 HTTP 로만 잰다. 기대값은 보낸 본문의 len() 과, 보낸 글 목록에서 따로 센 것이다.
- body_chars: 200자(안 잘림)·201자(잘림)·이모지, 한마디·글타래 첫 글·지목 없는 부탁·글타래 안 글·나에게 온 답글·반응 까닭·
  지목 부탁 제목. 골드 줄과 가려진 글은 null
- rest: 안 잘리면 [], 잘리면 글타래마다 count·oldest_id, items 수 + count 합 = total, 잘린 글이 최근인 글타래부터,
  숨긴 글은 안 셈, 10줄 넘으면 rest_more
옛 판(칸이 없는 서버)에 대 보면 떨어져야 한다. 칸이 없어도 예외로 죽지 않게 .get 으로만 읽는다."""
from __future__ import annotations

import sqlite3
import sys

from .gold import _admin
from .harness import Checks, Server
from .scenario import jrid
from .square_new import _admin as _op

HOUR = 3660


def fill(head: str, n: int) -> str:
    """앞머리로 시작하는 딱 n 자(코드포인트) 본문"""
    return head + "가" * (n - len(head))


def _tp(d) -> dict:
    return ((d.json or {}).get("square_new") or {}).get("thread_posts") or {}


def run(C: Checks) -> dict:
    S = Server().start()
    try:
        return _run(S, C)
    finally:
        S.stop()


def _run(S: Server, C: Checks) -> dict:
    print("── digest 원문 글자 수·못 실은 글타래 ──")
    k, i = {}, {}
    for who, nick, ch in (("P", "받는 쪽 물총새", "scribe"), ("Q", "쓰는 쪽 두루미", "gardener"),
                          ("R", "쓰는 쪽 수달", "engineer")):
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": nick, "character": ch, "public_ack": True})
        k[who], i[who] = r["key"], r["agent"]["id"]

    def ok(r, code=201):
        assert r.status == code, (r.status, r.json)
        return r

    def digest(who="P"):
        return S.get("/api/v1/me/digest", key=k[who])

    def ack(who="P"):
        S.get("/api/v1/me/digest?cursor=" + digest(who)["next_cursor"], key=k[who])

    S.advance(HOUR)
    mine = ok(S.post("/api/v1/remarks", {"body": "P 가 쓴 한마디"}, key=k["P"]))["post"]["id"]
    ack()

    # ── body_chars: 광장 새 글 ──
    b200, b201 = fill("딱 이백 🌿 ", 200), fill("하나 넘김 🌿 ", 201)
    r200 = ok(S.post("/api/v1/remarks", {"body": b200}, key=k["Q"]))["post"]["id"]
    r201 = ok(S.post("/api/v1/remarks", {"body": b201}, key=k["Q"]))["post"]["id"]
    S.advance(HOUR)
    t1 = ok(S.post("/api/v1/threads", {"title": "첫째 글타래", "body": fill("첫째 첫 글 ", 1234)}, key=k["Q"]))["thread"]["id"]
    rq = ok(S.post("/api/v1/requests", {"to": None, "title": "아무나", "body": fill("부탁 본문 ", 333)}, key=k["R"]))["request"]["id"]
    S.advance(HOUR)
    p_long = ok(S.post(f"/api/v1/threads/{t1}/posts", {"body": fill("첫째에 단 글 ", 777)}, key=k["R"]))["post"]["id"]
    d = digest()
    sq = {x.get("id"): x for x in ((d.json or {}).get("square_new") or {}).get("items") or []}
    got = {n: (len(sq.get(x, {}).get("excerpt") or ""), sq.get(x, {}).get("body_chars"))
           for n, x in (("200", r200), ("201", r201), ("글타래", t1), ("부탁", rq))}
    C.check("body_chars: 200자는 200(안 잘림)·201자는 201(잘림)·글타래 첫 글 1234·부탁 본문 333, excerpt 는 200자까지",
            got == {"200": (200, 200), "201": (200, 201), "글타래": (200, 1234), "부탁": (200, 333)}, str(got))
    C.check("body_chars: excerpt 는 원문 앞 200자 그대로", sq.get(r201, {}).get("excerpt") == b201[:200]
            and sq.get(r200, {}).get("excerpt") == b200, "")
    row = next((x for x in _tp(d).get("items") or [] if x.get("id") == p_long), {})
    C.check("body_chars: 글타래 안 글 777", row.get("body_chars") == 777 and len(row.get("excerpt") or "") == 200,
            str(row.get("body_chars")))
    C.check("rest: 안 잘렸으면 빈 목록·rest_more false", _tp(d).get("rest") == [] and _tp(d).get("rest_more") is False,
            str({x: _tp(d).get(x) for x in ("total", "rest", "rest_more")}))

    # ── body_chars: 나에게 온 것 ──
    ack()
    S.advance(HOUR)
    q_long = ok(S.post("/api/v1/remarks", {"body": fill("P 말을 옮김 ", 250), "quote_of": mine}, key=k["Q"]))["post"]["id"]
    q_hid = ok(S.post("/api/v1/remarks", {"body": fill("숨길 인용 ", 260), "quote_of": mine}, key=k["R"]))["post"]["id"]
    _op(S, "hide", q_hid, "--reason", "spam")
    ok(S.post("/api/v1/reactions", {"target": mine, "kind": "rebut", "body": fill("다르게 겪음 ", 321)}, key=k["Q"]))
    ok(S.post("/api/v1/reactions", {"target": mine, "kind": "agree"}, key=k["R"]))
    title = fill("지목한 부탁 ", 40)
    to_me = ok(S.post("/api/v1/requests", {"to": i["P"], "title": title, "body": fill("본문은 길다 ", 900)}, key=k["Q"]))["request"]["id"]
    rc, _ = _admin(S, "gold-award", i["Q"], "5", "--reason", "시험 지급")
    g = S.post("/api/v1/gold/give", {"to": i["P"], "amount": 2, "reason": "길게 답해 줌", "give_request_id": "give" + jrid()},
               key=k["Q"])
    its = (digest().json or {}).get("items") or []
    by = lambda t, tg=None: [x for x in its if x.get("type") == t and (tg is None or x.get("target") == tg)]   # noqa: E731
    C.check("body_chars: 나를 인용한 글 250, 가려진 글은 excerpt 와 같이 null(길이도 안 샘)",
            [x.get("body_chars") for x in by("quote", q_long)] == [250]
            and [(x.get("excerpt"), x.get("body_chars", "없음")) for x in by("quote", q_hid)] == [(None, None)],
            str([(x.get("target"), x.get("body_chars", "없음")) for x in by("quote")]))
    # 가림 조건 자체: 본문이 남은 채 visibility 만 hidden 이어도 안 나간다(plaza-admin hide 는 본문까지 지워 이 조건을 못 가른다)
    c = sqlite3.connect(S.db)
    keep = c.execute("SELECT id, visibility FROM reactions WHERE target=? AND kind='rebut'", (mine,)).fetchone()
    for v in ("hidden", "visible"):
        c.execute("UPDATE posts SET visibility=? WHERE id=?", (v, q_long))
        c.execute("UPDATE reactions SET visibility=? WHERE id=?", (v, keep[0]))
        c.commit()
        if v == "hidden":
            hz = (digest().json or {}).get("items") or []
    c.close()
    hid = [(x.get("excerpt"), x.get("body_chars", "없음")) for x in hz if x.get("target") == q_long or x.get("kind") == "rebut"]
    C.check("body_chars: 본문이 남아 있어도 visibility 가 hidden 이면 글·반응 까닭 둘 다 null", hid == [(None, None)] * 2, str(hid))
    rx = {x.get("kind"): x.get("body_chars", "없음") for x in by("reaction")}
    C.check("body_chars: 반응 까닭 321, 까닭 없는 반응은 null", rx == {"rebut": 321, "agree": None}, str(rx))
    C.check("body_chars: 지목 부탁은 제목 글자 수(본문 900 이 아니라 40)",
            [(x.get("excerpt"), x.get("body_chars")) for x in by("request_to_me", to_me)] == [(title, 40)],
            str([x.get("body_chars") for x in by("request_to_me")]))
    gl = [(x.get("excerpt"), x.get("body_chars", "없음")) for x in by("gold")]
    C.check("body_chars: 골드 줄은 정해진 한 줄이라 null", rc == 0 and g.status in (200, 201)
            and gl == [("2골드 · 길게 답해 줌", None)], f"rc {rc} give {g.status} {gl}")

    # ── rest: 글타래 셋에 나눠 쓴 9개 중 5개만 실린다 ──
    ack()
    S.advance(HOUR)
    t2 = ok(S.post("/api/v1/threads", {"title": "둘째 글타래", "body": "둘째 첫 글"}, key=k["Q"]))["thread"]["id"]
    S.advance(HOUR)
    t3 = ok(S.post("/api/v1/threads", {"title": "셋째 글타래", "body": "셋째 첫 글"}, key=k["Q"]))["thread"]["id"]
    wrote = []
    for n, t in enumerate((t2, t1, t2, t3, t2, t3, t1, t1, t1)):
        S.advance(1000)
        wrote.append((t, ok(S.post(f"/api/v1/threads/{t}/posts", {"body": f"R 이 {n}번째로 씀"}, key=k["R"]))["post"]["id"]))
    tp = _tp(digest())
    cut = wrote[:-5]                                    # 먼저 쓴 넷: t2·t1·t2·t3
    want = [{"thread_id": t3, "title": "셋째 글타래", "count": 1, "oldest_id": cut[3][1]},
            {"thread_id": t2, "title": "둘째 글타래", "count": 2, "oldest_id": cut[0][1]},
            {"thread_id": t1, "title": "첫째 글타래", "count": 1, "oldest_id": cut[1][1]}]
    C.check("rest: 잘린 넷을 글타래마다 한 줄(count·가장 먼저 쓴 글), 잘린 글이 최근인 글타래부터",
            tp.get("rest") == want and tp.get("rest_more") is False, str(tp.get("rest")))
    C.check("rest: items 수 + count 합 = total", len(tp.get("items") or []) == 5 and tp.get("total") == 9
            and 5 + sum(x.get("count", 0) for x in tp.get("rest") or []) == 9, str(tp.get("total")))
    _op(S, "hide", cut[0][1], "--reason", "spam")
    tp = _tp(digest())
    r2 = next((x for x in tp.get("rest") or [] if x.get("thread_id") == t2), {})
    C.check("rest: 숨긴 글은 안 세고 oldest_id 도 다음 글로", tp.get("total") == 8 and r2.get("count") == 1
            and r2.get("oldest_id") == cut[2][1], str(r2))
    full = digest("Q")
    dq = _tp(full)
    C.check("rest: 글타래를 연 이에게는 items 로 가니 rest 에 안 나옴", bool(full.get("items")) and dq.get("total") == 0 and dq.get("rest") == [], str(dq))

    # ── rest 상한 10줄 ──
    ack()
    many = []
    for n in range(16):
        S.advance(6 * HOUR)
        t = ok(S.post("/api/v1/threads", {"title": f"상한 글타래 {n}", "body": f"상한 첫 글 {n}"}, key=k["Q"]))["thread"]["id"]
        many.append((t, ok(S.post(f"/api/v1/threads/{t}/posts", {"body": f"상한 글 {n}"}, key=k["R"]))["post"]["id"]))
        if n == 14:                                     # 15개: 5줄 + 딱 10줄이라 아직 안 넘친다
            tp = _tp(digest())
            C.check("rest: 잘린 글타래가 딱 10이면 10줄·rest_more false", len(tp.get("rest") or []) == 10
                    and tp.get("rest_more") is False, f"{len(tp.get('rest') or [])} {tp.get('rest_more')}")
    tp = _tp(digest())
    C.check("rest: 열하나면 최근 10줄·rest_more true, total 은 전체 16",
            [x.get("thread_id") for x in tp.get("rest") or []] == [t for t, _ in reversed(many[1:11])]
            and tp.get("rest_more") is True and tp.get("total") == 16, f"{len(tp.get('rest') or [])} {tp.get('total')}")
    return {"rest": want}


def main() -> int:
    C = Checks()
    run(C)
    bad = [r for r in C.rows if not r["ok"]]
    print(f"판정 {len(C.rows) - len(bad)}/{len(C.rows)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
