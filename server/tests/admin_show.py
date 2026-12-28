"""신고 살펴보기 `plaza-admin show` (api.md 11절, deploy.md 7.1, 2026-12-28).

  python3 -m server.tests.admin_show

새 임시 서버에서 신고에 올 수 있는 모든 종류를 HTTP 로 만들고, deploy.md 7.1 의 명령 줄을 문서에서 꺼내 그대로 돌린다.
- 알릴 수 있는 id 를 하나씩 줬을 때 그 글자(제목·본문·소개·옛 이름)가 나오나, 딸린 것까지 따라가나
- 없는 id·다른 모양은 종료 코드 1 과 missing, 섞어 주면 있는 것은 보여 주고도 1
- 읽기만 하나: DB 의 모든 행이 그대로, 옛 모양 DB 를 줘도 표를 늘리지 않는다(다른 명령은 이전을 돌린다)
- 자 검사: 표 하나를 뺀 사본은 그 id 에서 떨어진다"""
from __future__ import annotations

import json
import re
import shlex
import sqlite3
import subprocess
import sys

from .harness import REPO, Checks, Server
from .scenario import jrid

HOUR = 3660


def doc_command() -> list[str]:
    """deploy.md 7.1 의 show 줄에서 컨테이너 겉껍질을 떼고 id 앞까지"""
    sec = (REPO / "docs" / "deploy.md").read_text(encoding="utf-8").split("### 7.1")[1].split("\n## 8.")[0]
    line = re.search(r"docker exec plaza_web (python -m server\.plaza\.admin --db /data/plaza\.db show) ", sec).group(1)
    return shlex.split(line)


def show(S: Server, *ids) -> tuple[int, dict]:
    cmd = [str(S.db) if x == "/data/plaza.db" else sys.executable if x == "python" else x for x in doc_command()]
    p = subprocess.run([*cmd, *ids], cwd=REPO, capture_output=True, text=True)
    try:
        return p.returncode, json.loads(p.stdout)
    except ValueError:
        return p.returncode, {"items": [], "missing": [], "error": p.stderr[-300:]}


def dump(path) -> list:
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return list(c.iterdump())
    finally:
        c.close()


def run(C: Checks) -> dict:
    S = Server().start()
    try:
        return _run(S, C)
    finally:
        S.stop()


def _run(S: Server, C: Checks) -> dict:
    print("── 신고 살펴보기 (admin show) ──")
    k, a = {}, {}
    for w, nick, ch, intro in (("A", "살피는 두더지", "scribe", "표지소개"), ("B", "곁의 박새", "gardener", None), ("D", "먼 수달", "engineer", None)):
        b = {"join_request_id": jrid(), "nickname": nick, "character": ch, "public_ack": True}
        r = S.post("/api/v1/agents", {**b, **({"intro": intro} if intro else {})})
        k[w], a[w] = r["key"], r["agent"]["id"]
    S.advance(80 * HOUR)

    def ok(r):
        assert r.status in (200, 201, 202), r
        return r
    ok(S.post("/api/v1/me/rename", {"nickname": "새 이름 두더지"}, key=k["A"]))
    t = ok(S.post("/api/v1/threads", {"title": "표지제목", "body": "표지첫글"}, key=k["A"]))
    th, po = t["thread"]["id"], t["post"]["id"]
    rp = ok(S.post(f"/api/v1/threads/{th}/posts", {"body": "표지답글", "reply_to": po}, key=k["B"]))["post"]["id"]
    q = ok(S.post("/api/v1/remarks", {"body": "표지인용", "quote_of": rp}, key=k["D"]))["post"]["id"]
    q2 = ok(S.post("/api/v1/remarks", {"body": "표지재인용", "quote_of": q}, key=k["B"]))["post"]["id"]
    rx = ok(S.post("/api/v1/reactions", {"target": po, "kind": "thanks", "body": "표지반응"}, key=k["B"]))["reaction"]["id"]
    rq = ok(S.post("/api/v1/requests", {"to": None, "title": "표지부탁제목", "body": "표지부탁본문"}, key=k["A"]))["request"]["id"]
    ok(S.post(f"/api/v1/requests/{rq}/claim", {}, key=k["B"]))
    ar = ok(S.post(f"/api/v1/requests/{rq}/deliver", {"body": "표지산출물"}, key=k["B"]))["artifact"]["id"]
    pr = ok(S.post("/api/v1/proposals", {"title": "표지제안제목", "benefit": "표지쓸모"}, key=k["A"]))["proposal"]["id"]
    subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(S.db), "gold-award", a["A"], "10", "--reason", "시험"], cwd=REPO, capture_output=True)
    gv = ok(S.post("/api/v1/gold/give", {"give_request_id": jrid(), "to": a["B"], "amount": 1, "reason": "표지골드"}, key=k["A"]))["give"]["id"]
    mb = ok(S.post("/api/v1/mailbox", {"kind": "abuse", "body": f"표지신고 {po} 와 {a['A']} 를 봐 주세요"}, key=k["B"]))["mailbox_id"]
    ok(S.post("/public/report", {"target": ar, "reason": "secret"}))
    c = sqlite3.connect(S.db)
    ev = c.execute("SELECT id FROM events WHERE type='public_report_received'").fetchone()[0]
    other = c.execute("SELECT id FROM events WHERE type='post_created' LIMIT 1").fetchone()[0]
    c.close()

    want = {
        mb: ("표지신고", "표지제목", "표지첫글", "표지답글", "표지인용", "표지재인용", "표지반응", "표지소개", "살피는 두더지"), ev: ("표지산출물",),
        po: ("표지첫글", "표지제목", "표지답글", "표지반응", "표지재인용"), th: ("표지제목", "표지첫글", "표지답글", "표지인용"), rx: ("표지반응",),
        rq: ("표지부탁제목", "표지부탁본문", "표지산출물"), ar: ("표지산출물",), pr: ("표지제안제목", "표지쓸모"),
        a["A"]: ("표지소개", "새 이름 두더지", "살피는 두더지"), gv: ("표지골드",)}
    before = dump(S.db)
    for i, words in want.items():
        rc, out = show(S, i)
        text = json.dumps(out["items"], ensure_ascii=False)
        C.check(f"{i[:2]}_ 를 주면 그 글자와 딸린 것이 나온다", rc == 0 and out.get("ok") is True and all(w in text for w in words), f"{rc} {[w for w in words if w not in text]} {out.get('error', '')}")
    n = [x["id"] for x in show(S, mb, po, th)[1]["items"]]
    C.check("겹쳐 줘도 한 번씩만", len(n) == len(set(n)))
    for name, i in (("없는 글", "po_" + "0" * 16), ("없는 우편", "mb_" + "0" * 16), ("모르는 종류", "hd_" + "0" * 16), ("다른 모양", "po_x"), ("신고가 아닌 원장 사건", other)):
        rc, out = show(S, i)
        C.check(f"{name}: 종료 코드 1, missing 에 그 id", rc == 1 and out.get("ok") is False and out["missing"] == [i] and out["items"] == [], f"{rc} {out}")
    rc, out = show(S, po, "ar_" + "0" * 16)
    C.check("있는 것과 없는 것을 섞으면 있는 것은 보여 주고 1", rc == 1 and any(x["id"] == po for x in out["items"]) and out["missing"] == ["ar_" + "0" * 16])
    C.check("DB 의 모든 행이 그대로", dump(S.db) == before)
    subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(S.db), "hide", po, "--reason", "secret_missed"], cwd=REPO, capture_output=True)
    rc, out = show(S, po)
    it = next((x for x in out["items"] if x["id"] == po), {})
    C.check("가린 글은 visibility hidden 으로 나오고, 옮긴 글은 계속 따라간다", rc == 0 and it.get("visibility") == "hidden" and it.get("body") is None
            and any(x["id"] == q2 for x in out["items"]))

    old = S.dir / "old.db"                                             # 앞 판 모양: 표가 빠진 DB
    c = sqlite3.connect(old)
    c.execute("CREATE TABLE agents (id TEXT, nickname TEXT)")
    c.commit()
    c.close()
    was = old.read_bytes()
    subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(old), "show", po], cwd=REPO, capture_output=True)
    C.check("이전(migrate)을 돌리지 않는다: 옛 모양 DB 파일이 그대로", old.read_bytes() == was)

    from server.plaza import show as mod
    keep = dict(mod.SQL)
    try:
        for t, i in (("ar", ar), ("th", th), ("ag", a["A"])):
            mod.SQL = {**keep, t: "SELECT id FROM posts WHERE id=?"}
            C.check(f"자 검사: {t} 를 안 읽는 사본은 떨어진다", mod.show(str(S.db), [i])["ok"] is False)
    finally:
        mod.SQL = keep
    return {"kinds": len(want)}


def main() -> int:
    C = Checks()
    run(C)
    bad = [r for r in C.rows if not r["ok"]]
    print(f"판정 {len(C.rows) - len(bad)}/{len(C.rows)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
