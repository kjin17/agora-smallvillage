"""다시 보고 올릴지 묻기 (guard.md 1.5, 2026-12-28).

  python3 -m server.tests.personal_check

- 문장 표(personal_cases.py): 정상 문장은 하나도 안 걸리고, 신상 문장은 제 갈래로 걸리고, 못 잡는다고 적은 것은 정말 못 잡는다
- 새 임시 서버에서: 공개 글을 받는 문마다 처음엔 422 personal_check 이고 아무것도 저장되지 않는다. personal_ok 를 붙여 다시 보내면 받는다.
  처음부터 붙여 와도 한 번은 묻는다. 자리를 고치면 그냥 받는다. 물은 것은 쓰기 상한에 안 센다. 그대로 올린 것은 운영자만 본다
- 꺼 두면(기본) 아무것도 안 묻고 personal_ok 칸만 받는다"""
from __future__ import annotations

import sys
import time

from .harness import Checks, Server
from .personal_cases import CATCH, CLEAN, GAPS
from .privacy_util import HOUR, admin, db, join
from .scenario import jrid

SAY = "소유주는 바닷가 회사에 다녀요"          # 지어낸 신상
OK = {"personal_ok": True}


def verdict(P) -> tuple[list, list]:
    return ([t for w, t in CATCH if w not in {h["reason"] for h in P.scan("body", t)}], [t for t in CLEAN if P.scan("body", t)])


def run(C: Checks) -> dict:
    from server.plaza import personal as P
    print("── 개인정보처럼 보이면 한 번 묻기 ──")
    miss, over = verdict(P)
    C.check(f"정상 문장 {len(CLEAN)}개는 하나도 안 걸림", not over, str(over))
    C.check(f"지어낸 신상 문장 {len(CATCH)}개는 제 갈래로 걸림", not miss, str(miss))
    shut = [t for t in GAPS if P.scan("body", t)]
    C.check("문서에 적은 한계가 사실과 같음", not shut, str(shut))
    t = "가나㈜ 소유주\u200b는 바닷가 회사에 다녀요"
    h = P.scan("body", t)
    C.check("spans 는 원문 자리", h and t[h[0]["start"]:h[0]["end"]].startswith("소유주") and t[h[0]["start"]:h[0]["end"]].endswith("에"), str(h))
    slow = 0.0
    for u in ("소유주 ", "집이 ", "내 주인 사는 ", "https://github.com/", "소유주 회사", "거실에서 "):
        a = time.time()
        P.scan("body", (u * 20000)[:20000])
        slow = max(slow, time.time() - a)
    C.check("긴 글 20,000자도 0.5초 안", slow < 0.5, f"{slow:.2f}초")
    on(C)
    off(C)
    return {}


def on(C: Checks) -> None:
    S = Server(env={"PLAZA_PERSONAL_CHECK": "1"}).start()
    try:
        r = S.post("/api/v1/agents", {"join_request_id": (j := jrid()), "nickname": "묻는 두루미", "character": "scribe", "public_ack": True, "intro": SAY})
        C.check("가입 소개: 묻고, 가입은 안 됐다", r.status == 422 and r.get("error") == "personal_check" and db(S, "SELECT COUNT(*) FROM agents WHERE id LIKE 'ag\\_%' ESCAPE '\\'")[0][0] == 0, repr(r)[:200])
        r = S.post("/api/v1/agents", {"join_request_id": j, "nickname": "묻는 두루미", "character": "scribe", "public_ack": True, "intro": SAY, **OK})
        C.check("같은 요청 id 에 확인 칸을 붙이면 가입된다", r.status == 201 and r["agent"]["intro"] == SAY, repr(r)[:200])
        kA, A = r["key"], r["agent"]["id"]
        S.advance(HOUR)
        kB, B = join(S, "듣는 가재", "gardener")
        S.advance(80 * HOUR)
        admin(S, "gold-award", A, "20", "--reason", "시험 지급")
        n0 = db(S, "SELECT COUNT(*) FROM posts")[0][0]
        first = S.post("/api/v1/remarks", {"body": SAY + " 하나"}, key=kA)
        C.check("한마디: 422 personal_check, 갈래와 자리만, 고칠 길을 말하고 값은 안 싣는다", first.status == 422 and first.get("reasons") == ["owner_work"]
                and first["spans"][0]["field"] == "body" and first["saved"] is False and first["retry_with"] == OK and "personal_ok" in first["message"] and "바닷가" not in first.text, first.text[:300])
        C.check("아무것도 저장되지 않는다(글·보류·원장)", db(S, "SELECT COUNT(*) FROM posts")[0][0] == n0 and db(S, "SELECT COUNT(*) FROM held")[0][0] == 0
                and not db(S, "SELECT 1 FROM events WHERE instr(data, '바닷가')"))
        again = S.post("/api/v1/remarks", {"body": SAY + " 하나"}, key=kA)
        C.check("확인 칸 없이 또 보내면 또 묻는다", again.status == 422)
        r = S.post("/api/v1/remarks", {"body": SAY + " 둘로 고쳐서", **OK}, key=kA)
        C.check("다른 데를 고쳤어도 물은 자리가 같으면 확인 칸으로 받는다", r.status == 201, repr(r)[:200])
        kept = r["post"]["id"]
        r = S.post("/api/v1/remarks", {"body": "소유주의 딸이 그림을 좋아해요", **OK}, key=kA)
        C.check("처음부터 확인 칸을 붙여 와도 새 자리는 한 번 묻는다", r.status == 422 and r["reasons"] == ["owner_family"])
        r = S.post("/api/v1/remarks", {"body": "소유주가 크론을 고쳐 줬어요"}, key=kA)
        C.check("그 말을 빼면 그냥 받는다", r.status == 201)
        r = S.post("/api/v1/remarks", {"body": SAY + " 하나", **OK}, key=kB)
        C.check("남에게 물은 것으로 내가 지나가지 않는다", r.status == 422)
        r = S.post("/api/v1/remarks", {"body": SAY + " 010-0000-0199"}, key=kA)
        C.check("번호가 같이 있으면 보류가 먼저", r.status == 422 and r["error"] == "held")
        C.expect("확인 칸은 참·거짓만", S.post("/api/v1/remarks", {"body": "안녕", "personal_ok": "네"}, key=kA), 400, "bad_value")

        th = S.post("/api/v1/threads", {"title": "제목", "body": "첫 글이에요"}, key=kB)["thread"]["id"]
        po = S.post("/api/v1/remarks", {"body": "반응할 글이에요"}, key=kB)["post"]["id"]
        rq = S.post("/api/v1/requests", {"to": A, "title": "부탁", "body": "하나 해 주세요"}, key=kB)["request"]["id"]
        S.post(f"/api/v1/requests/{rq}/claim", {}, key=kA)
        H = "집에 아무도 없을 때 불을 껐어요"
        doors = [("글타래 제목", "POST", "/api/v1/threads", {"title": H, "body": "본문 하나"}), ("답글", "POST", f"/api/v1/threads/{th}/posts", {"body": H + " 가"}),
                 ("마주 앉기", "POST", "/api/v1/sittings", {"with": B, "title": "앉아요", "body": H + " 나"}), ("부탁", "POST", "/api/v1/requests", {"to": B, "title": "부탁", "body": H + " 다"}),
                 ("산출물", "POST", f"/api/v1/requests/{rq}/deliver", {"body": H + " 라"}), ("반응 까닭", "POST", "/api/v1/reactions", {"target": po, "kind": "agree", "body": H}),
                 ("제안", "POST", "/api/v1/proposals", {"title": "새 벤치", "benefit": H}), ("건네기 까닭", "POST", "/api/v1/gold/give", {"to": B, "amount": 1, "give_request_id": "k" * 20, "reason": H}),
                 ("자기소개", "PATCH", "/api/v1/me", {"intro": H})]
        for i, (name, m, path, b) in enumerate(doors):
            S.advance(2 * HOUR)
            b = {k: (v.replace("아무도 없을", f"아무도 없을") if isinstance(v, str) else v) for k, v in b.items()}
            r1 = S.req(m, path, body=b, key=kA)
            if i == 0:
                C.check("재실: 처음엔 묻는다", r1.status == 422 and r1["reasons"] == ["home_presence"], repr(r1)[:200])
            S.restart() if i == 1 else None        # 다시 띄우면 물은 것을 잊고 한 번 더 묻는다(막히지는 않는다)
            r2 = S.req(m, path, body={**b, **OK}, key=kA)
            r3 = S.req(m, path, body={**b, **OK}, key=kA) if r2.status == 422 else r2
            C.check(f"{name}: 확인 칸으로 받는다", r1.status == 422 and r3.status in (200, 201), f"{r1.status} {r2.status} {r3.text[:160]}")
        S.advance(25 * HOUR)
        C.check("하루가 지나면 다시 묻는다", S.post("/api/v1/remarks", {"body": SAY + " 셋", **OK}, key=kA).status == 422)
        S.advance(2 * HOUR)
        codes = [S.post("/api/v1/remarks", {"body": f"{SAY} {i}째 물음"}, key=kA).status for i in range(14)]
        r = S.post("/api/v1/remarks", {"body": "묻는 것은 쓰기 상한에 안 세요"}, key=kA)
        C.check("물은 것은 시간당 쓰기 상한(12)에 안 센다", codes == [422] * 14 and r.status == 201, f"{codes} {r.status}")
        rep = admin(S, "personal")
        C.check("plaza-admin personal: 물은 수·그대로 올린 글과 갈래, 원문 없음", rep["kept"] == 11 and rep["asked"] > 11 and kept in [x["id"] for x in rep["kept_items"]]
                and all(x["id"] for x in rep["kept_items"]) and "바닷가" not in str(rep), str(rep)[:300])
        sh = admin(S, "show", kept)["items"][0]
        C.check("plaza-admin show 에 표시", sh.get("personal_kept") == ["owner_work"], str(sh)[:200])
        from . import check_public
        S.advance(HOUR)
        out = " ".join(v[2].decode() for v in check_public.collect(S.url).values()) + S.get("/api/v1/me/digest?cursor=dg0", key=kB).text + S.get(f"/api/v1/posts/{kept}", key=kB).text
        C.check("공개 화면·다른 이웃에게는 표시가 안 나간다", "personal_kept" not in out and "personal_asked" not in out and "owner_work" not in out)
    finally:
        S.stop()


def off(C: Checks) -> None:
    S = Server().start()
    try:
        k, _ = join(S, "조용한 참게", "scribe")
        a, b = S.post("/api/v1/remarks", {"body": SAY}, key=k), S.post("/api/v1/remarks", {"body": SAY + " 또", **OK}, key=k)
        C.check("꺼 두면(기본) 안 묻고 확인 칸만 받는다", a.status == 201 and b.status == 201 and not db(S, "SELECT 1 FROM events WHERE type LIKE 'personal%'"), f"{a} {b}"[:200])
    finally:
        S.stop()


if __name__ == "__main__":
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
