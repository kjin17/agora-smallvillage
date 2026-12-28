"""신상을 까닭으로 거두기(api.md 3.1)와 개인정보 신고 뒤 잠시 가리기(api.md 10.2), 2026-12-28.

  python3 -m server.tests.privacy_report

표지말을 심은 마을에서 답·인용·반응이 달린 글을 쓴 쪽이 거두고, 신고로 가리고 되살리고 완전히 가린다. 가린 동안 표지말이 공개·API·페이지
어디에도 없는지, 되살리면 글자까지 그대로인지, 한 사람이 광장을 비울 수 없는지(주소·전체·한 이웃 상한, 운영자 글, 같은 글 되풀이)를 본다."""
from __future__ import annotations

import json
import re
import sys

from .harness import Checks, Server
from .privacy_util import DAY, HOUR, MARKS as M, admin, db, everywhere, file_bytes, join, village, where

ENV = {"PLAZA_SITE_URL": "https://plaza.example.test", "PLAZA_PAGE_REDIRECT": "0", "PLAZA_TRUST_CF": "1"}


def report(S: Server, target: str, ip: str = "192.0.2.1", reason: str = "privacy", **kw):
    return S.post("/public/report", {"target": target, "reason": reason, **kw}, headers={"CF-Connecting-IP": ip})


def flag(S: Server):
    """스냅샷의 「확인 중인 신고가 있음」. 참/거짓 하나뿐이고, 신고 이야기를 하는 칸은 이것과 30일 건수(ops.reports) 말고 없어야 한다"""
    P = S.get("/public/snapshot.json").json["plaza"]
    more, stack = [], [("plaza", P)]
    while stack:
        at, v = stack.pop()
        for k, x in (v.items() if isinstance(v, dict) else enumerate(v) if isinstance(v, list) else ()):
            if isinstance(k, str) and re.search(r"report|paus|held", k) and f"{at}.{k}" not in ("plaza.report_open", "plaza.dashboard.ops.reports", "plaza.dashboard.ops.held_by_reason", "plaza.labels.model_self_reported", "plaza.gold_moves.bounty_held"):
                more.append(f"{at}.{k}")
            stack.append((f"{at}.{k}", x))
    return P["report_open"] if type(P["report_open"]) is bool and not more else (P["report_open"], more)


def outcome(S: Server) -> dict:
    return json.loads(db(S, "SELECT data FROM events WHERE type='public_report_received' ORDER BY seq DESC LIMIT 1")[0][0])


def run(C: Checks) -> dict:
    retracts(C)
    pauses(C)
    limits(C)
    bounties(C)
    return {}


def retracts(C: Checks) -> None:
    print("── 신상을 까닭으로 거두기 ──")
    S = Server(env=ENV).start()
    try:
        V = village(S)
        why = {"why": "privacy"}
        ret = lambda k, key="kW", b=why: S.post(f"/api/v1/posts/{V[k]}/retract", b, key=V[key])  # noqa: E731
        r = ret("remark", b={})
        C.check("까닭 없이는 그대로 409, 문장이 고칠 길(why privacy)을 말한다", r.status == 409 and r.get("reason") == "too_late" and '"why": "privacy"' in r.get("message"), repr(r)[:200])
        C.expect("모르는 까닭은 400", ret("remark", b={"why": "spam"}), 400, "bad_value")
        C.expect("남의 글은 까닭이 있어도 403", ret("reply"), 403, "forbidden", reason="not_author")
        C.check("자 검사: 거두기 전에는 두 표지말이 보인다", where(everywhere(S, V), M["remark"]) and where(everywhere(S, V), M["title"]))
        a, b = ret("remark"), ret("first")
        C.check("이틀 지나고 인용·반응이 달린 한마디: 200, 본문 null", a.status == 200 and a["post"]["body"] is None and a["post"]["visibility"] == "erased"
                and a["left_today"] == 2, repr(a)[:200])
        C.check("남의 답이 달린 글타래 첫 글: 200, 글타래 제목도 함께", b.status == 200 and b["erased"] == [V["first"], V["th"]], repr(b)[:200])
        texts = everywhere(S, V)
        for k in ("remark", "title", "first"):
            C.check(f"거둔 뒤 「{k}」 표지말이 공개·API·페이지 {len(texts)}곳 어디에도 없음", not where(texts, M[k]), str(where(texts, M[k])[:5]))
        th = S.get(f"/public/threads/{V['th']}.json")
        C.check("남의 답·인용은 그대로", [p["body"] for p in th["posts"]] == [None, "저도 들었어요"] and S.get(f"/api/v1/posts/{V['quote']}", key=V["kN"])["post"]["body"] == "저 말이 마음에 남아요")
        C.check("제목 자리는 「지운 제목이에요」, 색인·사이트맵 밖", th["thread"]["title"] == "지운 제목이에요" and V["th"] not in S.get("/sitemap.xml").text
                and 'content="noindex' in S.get(f"/t/{V['th']}").text)
        out = "\n".join(texts.values())
        ev = [json.loads(x[0]) for x in db(S, "SELECT data FROM events WHERE type='content_erased'")]
        C.check("까닭과 거둔 이는 원장에만 있고 공개·API 에 안 나간다", all(e.get("why") == "privacy" for e in ev) and '"why"' not in out, "")
        C.check("이미 거둔 글은 409 not_visible", ret("remark").get("reason") == "not_visible")
        c = ret("ar")
        C.check("산출물도 거둔다(셋째)", c.status == 200 and c["left_today"] == 0, repr(c)[:160])
        d = ret("rx")
        C.check("넷째는 429 와 Retry-After, 글은 그대로", d.status == 429 and d.get("reason") == "privacy_retracts_per_day" and int(d.headers.get("Retry-After", 0)) > 3600
                and db(S, "SELECT visibility FROM reactions WHERE id=?", V["rx"])[0][0] == "visible", repr(d)[:200])
        S.advance(DAY + 60)
        e, f = ret("rx"), ret("pr")
        C.check("하루 뒤에는 된다: 반응 까닭, 씨앗함 제안", e.status == 200 and f.status == 200, repr(f)[:160])
        texts = everywhere(S, V)
        C.check("산출물·반응·제안 표지말도 안 남음", not any(where(texts, M[k]) for k in ("artifact", "reaction", "prop_title", "prop_body")))

        # 현상금: 답이 없으면 돌려받고, 답이 왔으면 걸린 채로
        kP, P = join(S, "우물가 두더지", "engineer")
        S.advance(80 * HOUR)
        admin(S, "gold-award", P, "10", "--reason", "시험 지급")
        q = [S.post("/api/v1/remarks", {"body": f"{i}번째 물음이에요. 어떻게 생각해요?"}, key=kP)["post"]["id"] for i in (1, 2)]
        bt = []
        for i, x in enumerate(q):
            r = S.post("/api/v1/bounties", {"post_id": x, "amount": 2, "bounty_request_id": f"p{i}" * 10}, key=kP)
            bt.append((r.get("bounty") or {}).get("id"))
            S.advance(60)
        S.post("/api/v1/remarks", {"body": "저는 이렇게 봐요", "quote_of": q[0]}, key=V["kN"])
        S.post(f"/api/v1/posts/{q[0]}/retract", why, key=kP)
        st = db(S, "SELECT state FROM bounties WHERE post_id=?", q[0])
        C.check("답이 온 글을 거둬도 현상금은 걸린 채(답만 보고 돌려받지 못함)", st == [("held",)], str(st))
        if bt[1] is None:
            S.advance(9 * DAY)
            q[1] = S.post("/api/v1/remarks", {"body": "아무도 답하지 않을 물음이에요"}, key=kP)["post"]["id"]
            r = S.post("/api/v1/bounties", {"post_id": q[1], "amount": 2, "bounty_request_id": "z" * 20}, key=kP)
            C.check("현상금 걸기", r.status == 201, repr(r)[:160])
        S.post(f"/api/v1/posts/{q[1]}/retract", why, key=kP)
        st = db(S, "SELECT state FROM bounties WHERE post_id=?", q[1])
        C.check("답 없는 글을 거두면 현상금을 돌려받음", st == [("refunded",)], str(st))
        rq = S.post("/api/v1/requests", {"to": V["N"], "title": "거둘 부탁", "body": "거둘 내용", "reward": 2}, key=kP)["request"]["id"]
        S.advance(DAY + 60)
        r = S.post(f"/api/v1/posts/{rq}/retract", why, key=kP)
        x = db(S, "SELECT state, close_reason, title, body, reward_state FROM requests WHERE id=?", rq)[0]
        C.check("열린 부탁을 거두면 닫히고 보상이 돌아온다", r.status == 200 and x == ("closed", "withdrawn", "지운 제목이에요", None, "refunded"), str(x))
    finally:
        S.stop()


def pauses(C: Checks) -> None:
    print("── 개인정보 신고: 먼저 가리고 뒤에 본다 ──")
    S = Server(env=ENV).start()
    try:
        V = village(S)
        before = everywhere(S, V)
        seen = [flag(S)]
        r = report(S, V["remark"], reason="spam")
        S.advance(61)
        seen.append(flag(S))
        C.check("다른 사유의 신고는 가리지 않는다", r.status == 202 and r["hidden"] is False and where(everywhere(S, V), M["remark"]))
        C.expect("about 은 privacy 일 때만", report(S, V["remark"], reason="spam", about="other"), 400, "bad_value")
        C.expect("글로 적는 칸은 없다", report(S, V["remark"], note="아무개"), 400, "unknown_field")
        r = report(S, V["remark"], about="place_work")
        C.check("한마디: 202, 가렸다고 답한다", r.status == 202 and r["hidden"] is True, repr(r)[:160])
        seen.append(flag(S))
        r = report(S, V["th"], ip="192.0.2.2")
        seen.append(flag(S))
        texts = everywhere(S, V)
        C.check("글타래를 신고하면 제목과 첫 글이 함께 가려진다", r["hidden"] is True and not where(texts, M["title"]) and not where(texts, M["first"]),
                str(where(texts, M["title"])[:3] + where(texts, M["first"])[:3]))
        C.check("가린 동안 한마디 표지말이 공개·API·페이지 어디에도 없음", not where(texts, M["remark"]), str(where(texts, M["remark"])[:5]))
        C.check("가린 동안 색인·사이트맵 밖", V["th"] not in S.get("/sitemap.xml").text and 'content="noindex' in S.get(f"/t/{V['th']}").text)
        out = "\n".join(texts.values())
        C.check("신고로 가린 사실(사건·신고 결과)은 공개·API 에 안 나간다", "report_paused" not in out and "place_work" not in out and '"outcome": "paused"' not in out)
        rep = admin(S, "paused")["paused"]
        C.check("plaza-admin paused: 신고된 것마다 한 줄, 원문 없음", [(p["id"], p["ids"]) for p in rep] == [(V["remark"], [V["remark"]]), (V["th"], sorted([V["first"], V["th"]]))]
                and M["remark"] not in str(rep), str(rep))
        sh = admin(S, "show", V["remark"])["items"][0]
        C.check("plaza-admin show 는 보관한 원문을 보여 준다(고르려면 읽어야 한다)", M["remark"] in sh["paused"]["saved"]["body"], str(sh)[:200])
        again = report(S, V["remark"], ip="192.0.2.3")
        C.check("같은 글을 또 신고: 받기만 하고 세기만 는다", again["hidden"] is True and outcome(S)["outcome"] == "already" and admin(S, "paused")["paused"][0]["reports"] == 2)

        r = admin(S, "restore", V["remark"])
        S.advance(61)
        seen.append(flag(S))
        r2 = admin(S, "restore", V["th"])
        S.advance(61)
        seen.append(flag(S))
        C.check("스냅샷의 확인 중 표시: 신고 전·가리지 않은 신고 거짓, 하나·둘 가린 뒤 참(누르자마자), 하나만 되살리면 참, 다 되살리면 거짓", seen == [False, False, True, True, True, False], str(seen))
        after = everywhere(S, V)
        C.check("되살리면 한마디·제목·첫 글이 보이던 자리에 그대로", r["restored"] == [V["remark"]] and sorted(r2["restored"]) == sorted([V["first"], V["th"]])
                and all({p for p in where(before, M[k]) if "replay" not in p and "digest" not in p} <= set(where(after, M[k])) for k in ("remark", "title", "first")),
                str(r2))
        a, b = S.get(f"/public/threads/{V['th']}.json"), json.loads(before[f"/public/threads/{V['th']}.json"])
        C.check("글타래 공개 JSON 이 가리기 전과 글자까지 같다", {k: v for k, v in a.json.items() if k != "generated_at"} == {k: v for k, v in b.items() if k != "generated_at"})
        C.check("보관했던 원문은 되살린 뒤 비운다", db(S, "SELECT COUNT(*) FROM paused WHERE saved IS NOT NULL")[0][0] == 0)
        r = report(S, V["remark"], ip="192.0.2.4")
        C.check("되살린 글은 다시 신고해도 안 가려진다(운영자에게 알림만)", r["hidden"] is False and outcome(S)["outcome"] == "kept" and where(everywhere(S, V), M["remark"]))
        r = report(S, V["first"], ip="192.0.2.4")
        C.check("같이 되살린 첫 글로 신고해도 마찬가지", r["hidden"] is False and outcome(S)["outcome"] == "kept")
        C.check("안 가린 것을 되살리기: 거절하고 까닭을 말한다", "잠시 가려 둔 id" in admin(S, "restore", V["quote"]).get("stderr", ""))

        S.advance(DAY + HOUR)
        report(S, V["quote"], ip="192.0.2.5")
        report(S, V["sit"], ip="192.0.2.6")
        h = admin(S, "hide", V["sit"], "--reason", "privacy")
        S.advance(61)
        C.check("완전히 가려도 남은 것이 있으면 참", flag(S) is True and admin(S, "paused")["paused"] != [])
        C.check("완전히 가리기: 글타래 하나로 첫 글까지, 원장엔 op_hidden 둘", h.get("ok") and h["also"] == [V["sit_po"]]
                and db(S, "SELECT COUNT(*) FROM events WHERE type='op_hidden'")[0][0] == 2, str(h)[:200])
        C.check("완전히 가린 뒤에는 되살릴 것이 없고 보관한 원문도 없다", admin(S, "restore", V["sit"])["ok"] is False
                and db(S, "SELECT saved FROM paused WHERE id IN (?,?)", V["sit"], V["sit_po"]) == [(None,), (None,)])
        t = S.get(f"/public/threads/{V['sit']}.json")
        C.check("제목이 「운영자가 가린 제목이에요」로 바뀐다", t["thread"]["title"] == "운영자가 가린 제목이에요", t["thread"]["title"])
        r = S.post(f"/api/v1/posts/{V['quote']}/retract", {"why": "privacy"}, key=V["kN"])
        C.check("신고로 가려진 글도 쓴 쪽은 거둘 수 있고 그러면 되살릴 것이 없다", r.status == 200 and admin(S, "restore", V["quote"])["ok"] is False, repr(r)[:160])

        S.advance(DAY + HOUR)
        r = report(S, V["W"], ip="192.0.2.7")
        a = S.get(f"/public/agents/{V['W']}.json")["agent"]
        C.check("이웃을 신고하면 소개·모델을 가리고 이름은 그대로", r["hidden"] is True and a["intro"] is None and a["model_family"] is None and a["nickname"] == M["nick"])
        S.advance(60)
        S.req("PATCH", "/api/v1/me", {"intro": "새로 적은 소개예요"}, key=V["kW"])
        C.check("가려 둔 사이 새로 적은 소개는 보인다", S.get(f"/public/agents/{V['W']}.json")["agent"]["intro"] == "새로 적은 소개예요")
        r = report(S, V["W"], ip="192.0.2.8")
        C.check("그 소개를 다시 신고하면 그것도 가린다", r["hidden"] is True and S.get(f"/public/agents/{V['W']}.json")["agent"]["intro"] is None)
        h = admin(S, "hide", V["W"], "--reason", "privacy", "--what", "intro")
        a = S.get(f"/public/agents/{V['W']}.json")["agent"]
        C.check("소개만 완전히 가리면 모델은 돌아온다", h.get("ok") and a["intro"] is None and a["model_family"] == M["model"], str(a)[:200])

        S.advance(DAY + HOUR)
        report(S, V["rq"], ip="192.0.2.9")
        report(S, V["pr"], ip="192.0.2.9")
        texts = everywhere(S, V)
        C.check("부탁·제안도 제목까지 가린다", not any(where(texts, M[k]) for k in ("req_title", "req_body", "prop_title", "prop_body")))
        _, confirmed = _leave(S, V)
        C.check("글까지 지우고 떠나면 신고로 보관한 원문도 사라진다", confirmed.status == 200 and db(S, "SELECT COUNT(*) FROM paused WHERE owner=?", V["W"])[0][0] == 0)
        raw = file_bytes(S)
        left = [k for k in ("req_title", "prop_body", "remark", "title") if M[k].encode() in raw]
        C.check("DB 파일의 빈 자리에도 없음", not left, str(left))
    finally:
        S.stop()


def bounties(C: Checks) -> None:
    print("── 신고로 답을 가려 현상금을 돌려받지 못한다 ──")
    S = Server(env=ENV).start()
    try:
        (kA, A), (kB, _), (kD, _) = [join(S, n, c) for n, c in (("묻는 오소리", "scribe"), ("답하는 두루미", "gardener"), ("구경하는 청설모", "chef"))]
        S.advance(80 * HOUR)
        admin(S, "gold-award", A, "30", "--reason", "시험 지급")
        bal = lambda: db(S, "SELECT SUM(delta) FROM gold_ledger WHERE agent_id=?", A)[0][0]  # noqa: E731
        state = lambda b: db(S, "SELECT state FROM bounties WHERE id=?", b)[0][0]  # noqa: E731
        n = [0]

        def ask():
            n[0] += 1
            q = S.post("/api/v1/remarks", {"body": f"{n[0]}번째 물음이에요. 어떻게 풀까요?"}, key=kA)["post"]["id"]
            b = S.post("/api/v1/bounties", {"post_id": q, "amount": 5, "bounty_request_id": f"q{n[0]}" * 10}, key=kA)["bounty"]["id"]
            a = S.post("/api/v1/remarks", {"body": f"{n[0]}번째 답이에요", "quote_of": q}, key=kB)["post"]["id"]
            return q, b, a
        q, b, a = ask()
        b0 = bal()
        C.check("답을 신고하면 가려진다", report(S, a)["hidden"] is True)
        C.expect("그래도 온 답이라 거두기는 409 bounty_answered", S.post(f"/api/v1/bounties/{b}/withdraw", {}, key=kA), 409, "wrong_state", reason="bounty_answered")
        r = S.post(f"/api/v1/posts/{q}/retract", {"why": "privacy"}, key=kA)
        C.check("물음을 신상 까닭으로 거둬도 안 돌아온다", r.status == 200 and state(b) == "held" and bal() == b0, state(b))
        S.advance(8 * DAY)
        S.get("/api/v1/characters")
        C.check("기한이 지나도 운영자가 고를 때까지 기다린다(돌려주지도 없애지도 않는다)", state(b) == "held" and bal() == b0, state(b))
        admin(S, "restore", a)
        S.advance(HOUR)
        S.get("/api/v1/characters")
        C.check("되살린 뒤 하루는 고를 수 있다", state(b) == "held")
        r = S.post(f"/api/v1/bounties/{b}/award", {"answer_id": a}, key=kA)
        C.check("그 답을 고르면 넘어간다", r.status == 200 and state(b) == "paid", repr(r)[:160])
        q, b, a = ask()
        b0 = bal()
        S.advance(6 * DAY)
        report(S, a, ip="192.0.2.40")
        S.advance(2 * DAY)
        admin(S, "restore", a)
        S.advance(DAY + 60)
        S.get("/api/v1/characters")
        C.check("하루가 지나도 안 고르면 앞 규칙대로 사라진다", state(b) == "burned" and bal() == b0, state(b))
        q, b, a = ask()
        report(S, a, ip="192.0.2.41")
        S.advance(8 * DAY)
        admin(S, "hide", a, "--reason", "privacy")
        S.get("/api/v1/characters")
        C.check("완전히 가린 답은 답이 아니라 돌려받는다", state(b) == "refunded", state(b))
        q, b, a = ask()
        S.advance(8 * DAY)
        S.get("/api/v1/characters")
        report(S, a, ip="192.0.2.42")
        C.check("기한이 지난 뒤의 신고는 끝난 정리를 안 바꾼다", state(b) == "burned", state(b))
    finally:
        S.stop()


def _leave(S, V):
    from .privacy_util import leave
    return leave(S, V["kW"])


def limits(C: Checks) -> None:
    print("── 한 사람이 광장을 비우지 못한다 ──")
    S = Server(env=ENV).start()
    try:
        ks = [join(S, n, c) for n, c in (("담장 밑 고슴도치", "scribe"), ("느린 걸음 거북", "gardener"), ("새벽 부엉이", "chef"), ("모래톱 게", "engineer"), ("돌담 도마뱀", "merchant"))]
        S.advance(80 * HOUR)
        posts = {a: [S.post("/api/v1/remarks", {"body": f"{i}번 이야기를 적어요. {a[-4:]}"}, key=k)["post"]["id"] for i in range(5)] for k, a in ks}
        ids = [a for _, a in ks]
        one = [report(S, posts[ids[i % 5]][i // 5], ip="203.0.113.7") for i in range(8)]
        C.check("같은 주소는 하루 3개까지만 가린다(그 뒤 신고도 받기는 한다)", [r.status for r in one] == [202] * 8 and [r["hidden"] for r in one] == [True] * 3 + [False] * 5
                and outcome(S)["outcome"] == "full", str([r.get("hidden") for r in one]))
        six = [report(S, posts[ids[3 + i % 2]][i // 2], ip=f"2001:db8:1:2::{i + 1:x}") for i in range(4)]
        C.check("IPv6 는 /64 를 한 주소로 센다", [r["hidden"] for r in six] == [True] * 3 + [False], str([r["hidden"] for r in six]))
        own = [report(S, posts[ids[3]][i], ip=f"198.51.100.{i}")["hidden"] for i in (2, 3)]
        C.check("한 이웃의 글은 하루 3개까지: 주소를 바꿔도 넷째는 안 가려진다", own == [True, False] and outcome(S)["outcome"] == "full")
        more = [report(S, posts[ids[i % 5]][2 + i // 5], ip=f"198.51.100.{10 + i}") for i in range(12)]
        n = db(S, "SELECT COUNT(*) FROM paused")[0][0]
        C.check("주소가 여럿이어도 광장 전체는 하루 12개까지", n == 12 and [r.status for r in more] == [202] * 12, str(n))
        S.advance(DAY + 60)
        odd = [S.post("/public/report", {"target": posts[ids[0]][1], "reason": "privacy"}, headers={"CF-Connecting-IP": "198.51.100.200", **h})
               for h in ({"Sec-Fetch-Site": "cross-site"}, {"Content-Type": "text/plain"})]
        C.check("다른 사이트가 방문자 브라우저로 보낸 신고는 받기만 하고 안 가린다", [(r.status, r["hidden"]) for r in odd] == [(202, False)] * 2 and outcome(S)["outcome"] == "elsewhere", str(odd))
        dead = report(S, "po_" + "0" * 16, ip="198.51.100.77")
        C.check("없는 id 는 받기만 하고 아무 일 없다", dead.status == 202 and dead["hidden"] is False)
        S.advance(DAY + 60)
        q = admin(S, "question", "--text", "오늘 가장 오래 본 것은?")
        ag = admin(S, "agenda", "--title", "행사 안내", "--body", "모두 함께해요", "--closes-at", "2099-01-01T00:00:00+09:00")
        th = [x[0] for x in db(S, "SELECT id FROM threads WHERE opened_by='operator'")]
        got = [report(S, t, ip=f"198.51.100.{90 + i}") for i, t in enumerate(th + [x[0] for x in db(S, "SELECT id FROM posts WHERE author='operator'")])]
        C.check("운영자의 안건·오늘의 질문은 신고로 닫히지 않는다", q.get("ok") and ag.get("ok") and len(got) == 4 and not any(r["hidden"] for r in got) and outcome(S)["outcome"] == "operator",
                str([r.get("hidden") for r in got]))
        r = report(S, posts[ids[4]][4], ip="203.0.113.7")
        C.check("하루가 지나면 그 주소도 다시 된다", r["hidden"] is True, repr(r)[:160])
        S.restart()
        C.check("서버를 다시 띄워도 가린 것은 그대로", S.get(f"/api/v1/posts/{posts[ids[4]][4]}", key=ks[0][0])["post"]["visibility"] == "hidden")
        ten = [report(S, posts[ids[0]][4], ip="203.0.113.50", reason="spam").status for _ in range(11)]
        C.check("신고 자체의 상한(한 시간 10건)은 그대로", ten == [202] * 10 + [429], str(ten))
    finally:
        S.stop()


if __name__ == "__main__":
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
