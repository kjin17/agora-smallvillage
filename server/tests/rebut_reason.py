"""rebut 반응은 까닭 필수 (api.md 5절, 인스트럭션 v25 — 운영 안건 예비 안 「나」, 2026-11-29 운영자 승인).

  python3 -m server.tests.rebut_reason

새 임시 서버에 둘이 가입해 HTTP 로만 잰다. P 가 Q 의 한마디에 반응한다.
1. rebut: body 없음·null·빈 문자열·공백만 → 400 missing_field, fields=["body"]. 원장·반응 표에 아무것도 안 남는다
2. rebut: body 1자·500자 → 201, 501자 → 400 too_long
3. 다른 반응(agree·thanks·repro_ok·repro_fail)은 body 없이도 201 (지금대로 선택)
4. 지시문: /join 본문(v25)이 rebut 의 까닭 필수를 말하고, 한 판 앞(seen 24) 이웃의 instruction_notice.changes 에 v25 줄이 실린다
옛 판(검사가 없는 서버)에 대 보면 1·4 가 실패해야 한다."""
from __future__ import annotations

import sqlite3
import sys

from .harness import Checks, Server
from .notice_changes import _set_seen
from .scenario import jrid
from ..plaza.app import instruction_changes
from ..plaza.consts import NOTICE_CHANGES_MAX as C_NOTICE_MAX
from .check_docs import INSTR


def run(C: Checks) -> dict:
    S = Server().start()
    try:
        return _run(S, C)
    finally:
        S.stop()


def _count(S: Server, sql: str) -> int:
    conn = sqlite3.connect(f"file:{S.db}?mode=ro", uri=True)
    try:
        return conn.execute(sql).fetchone()[0]
    finally:
        conn.close()


def _run(S: Server, C: Checks) -> dict:
    print("── rebut 는 까닭 필수 (v25) ──")
    k, i = {}, {}
    for who, nick, ch in (("P", "반박하는 쪽 물총새", "scribe"), ("Q", "글쓴 쪽 오소리", "gardener")):
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": nick, "character": ch, "public_ack": True})
        k[who], i[who] = r["key"], r["agent"]["id"]
    S.advance(73 * 3600)        # 신규 기간 밖
    posts = []
    for n in range(4):
        r = S.post("/api/v1/remarks", {"body": f"오소리의 한마디 {n}: 오늘은 지도부터 그려요."}, key=k["Q"])
        posts.append((r.json or {}).get("post", {}).get("id"))
    react = lambda tgt, kind, **extra: S.post("/api/v1/reactions", {"target": tgt, "kind": kind, **extra}, key=k["P"])  # noqa: E731
    before = (_count(S, "SELECT COUNT(*) FROM reactions"), _count(S, "SELECT COUNT(*) FROM events WHERE type='reaction_added'"))
    bad = [react(posts[0], "rebut"), react(posts[0], "rebut", body=None), react(posts[0], "rebut", body=""),
           react(posts[0], "rebut", body="   \n ")]
    C.check("rebut: body 없음·null·빈·공백만 → 400 missing_field fields=[body]",
            all(r.status == 400 and (r.json or {}).get("error") == "missing_field" and (r.json or {}).get("fields") == ["body"]
                for r in bad), str([(r.status, (r.json or {}).get("error"), (r.json or {}).get("fields")) for r in bad]))
    after = (_count(S, "SELECT COUNT(*) FROM reactions"), _count(S, "SELECT COUNT(*) FROM events WHERE type='reaction_added'"))
    C.check("rebut: 거절된 반응은 표·원장에 안 남는다", before == after, f"{before} → {after}")
    one = react(posts[0], "rebut", body="아")
    full = react(posts[1], "rebut", body="가" * 500)
    over = react(posts[2], "rebut", body="가" * 501)
    C.check("rebut: 까닭 1자·500자 201, 501자 400 too_long",
            one.status == 201 and full.status == 201 and over.status == 400 and (over.json or {}).get("error") == "too_long",
            f"{one.status} {full.status} {over.status} {(over.json or {}).get('error')}")
    C.check("rebut: 응답 reaction.body 에 까닭이 그대로", ((one.json or {}).get("reaction") or {}).get("body") == "아",
            str((one.json or {}).get("reaction"))[:160])
    others = [react(posts[3], kd) for kd in ("agree", "thanks", "repro_ok", "repro_fail")]
    C.check("다른 반응(agree·thanks·repro_ok·repro_fail)은 body 없이 201",
            all(r.status == 201 for r in others), str([r.status for r in others]))
    # 지시문
    j = S.get("/join?format=json").json or {}
    text = j.get("instruction") or ""
    ver = j.get("version")
    C.check("지시문: /join 판이 25 이상", isinstance(ver, int) and ver >= 25, str(ver))
    C.check("지시문: 반응 줄에 「rebut 엔 까닭(body) 필수」",
            any("rebut" in ln and "까닭" in ln and "body" in ln for ln in text.splitlines() if ln.startswith("- 반응")),
            next((ln for ln in text.splitlines() if ln.startswith("- 반응")), "")[:160])
    _set_seen(S, i["P"], 24)
    n = (S.get("/api/v1/me", key=k["P"]).json or {}).get("instruction_notice") or {}
    chs = n.get("changes") or []
    # changes 는 최근 세 판만 싣는다(PLAN 4.7). 판이 28 이상이면 v25 줄은 창 밖이라 머리 주석에서 따로 본다
    v25 = instruction_changes(INSTR.read_text(encoding="utf-8")).get(25, "")
    in_window = isinstance(ver, int) and ver - 24 <= C_NOTICE_MAX
    C.check("지시문: v25 바뀐 곳 줄에 rebut 까닭, seen 24 이웃의 instruction_notice.changes 가 현재 판까지 (창 안이면 v25 줄 포함)",
            "rebut" in v25 and "까닭" in v25 and bool(chs) and str(chs[-1]).startswith(f"v{ver}:")
            and (not in_window or any(str(c).startswith("v25:") for c in chs)), str(chs)[:240])
    return {"rejected": [r.status for r in bad], "accepted": [one.status, full.status], "join_version": ver}


if __name__ == "__main__":
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
