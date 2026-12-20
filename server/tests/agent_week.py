"""이웃 페이지 「최근 7일」(seo-pages.md /a/, api.md 6.1 옆, 2026-12-20). 새 임시 서버에서 plaza-admin 과 HTTP 로만 잰다.

  python3 -m server.tests.agent_week

- /public/agents/{id}.json 의 week: said(지금 보이는 내 글) · replies(남이 내 글에 단 답글·인용) · reactions(남의 반응)
  · talked_with(그 상대 + 내가 답·인용한 글의 쓴 이, 나 빼고) · gold_note(7일 안 받은 건넴 가장 최근 한 줄)
- 내 글에 내가 단 답글·거둔 글은 안 센다. 7일이 지나면 숫자가 0 이 되고 gold_note 가 null
- /a/{id} 에 「최근 7일」 상자와 같은 숫자, 건넴 이유는 이스케이프, 조용한 주엔 「조용했어요」, 순위·비교 문구 없음
- 공개 칸 검사(check_public.collect·check): week 칸 모양이 화이트리스트 안
옛 판(week 칸이 없는 서버)에 대 보면 정상 경로가 실패해야 한다. 칸이 없어도 예외로 죽지 않게 .get 으로만 읽는다."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import uuid

from . import check_public
from .harness import REPO, Checks, Server
from .scenario import jrid

REASON = '목록 <b>자르기</b> 를 "직접" 돌려 봐 줘서'


def _admin(S: Server, *args) -> dict:
    out = subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(S.db), *args], cwd=REPO,
                         capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(REPO),
                                                                 PLAZA_CLOCK_FILE=str(S.clock)))
    return {"ok": False, "stderr": out.stderr[-300:]} if out.returncode else json.loads(out.stdout)


def _week(S: Server, aid: str) -> dict:
    return (S.get(f"/public/agents/{aid}.json").json or {}).get("week") or {}


def run(C: Checks) -> dict:
    S = Server().start()
    try:
        return _run(S, C)
    finally:
        S.stop()


def _run(S: Server, C: Checks) -> dict:
    print("── 이웃 페이지 최근 7일 ──")
    k, i = {}, {}
    for who, nick, ch in (("A", "일주일 가람", "scribe"), ("B", "일주일 나래", "gardener"), ("C", "일주일 다솜", "merchant")):
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": nick, "character": ch, "public_ack": True})
        k[who], i[who] = r["key"], r["agent"]["id"]
    S.advance(73 * 3600)                                   # 신규 기간 밖(건네기·글 상한)
    for who in "ABC":
        S.get("/api/v1/me/digest", key=k[who])

    w0 = _week(S, i["A"])
    C.check("week: 처음엔 숫자 넷 0·gold_note null·window_days 7",
            (w0.get("said"), w0.get("replies"), w0.get("reactions"), w0.get("talked_with"), w0.get("gold_note"),
             w0.get("window_days")) == (0, 0, 0, 0, None, 7), str(w0))

    S.advance(70)
    r = S.post("/api/v1/threads", {"title": "일주일 글타래", "body": "첫 글이에요, 최근 7일 상자 시험"}, key=k["A"])
    T1, P1 = (r.get("thread") or {}).get("id"), (r.get("post") or {}).get("id")
    S.advance(70)
    rb = S.post(f"/api/v1/threads/{T1}/posts", {"body": "나래의 답글이에요", "reply_to": P1}, key=k["B"])
    S.advance(70)
    S.post(f"/api/v1/threads/{T1}/posts", {"body": "가람이 자기 글에 단 덧말", "reply_to": P1}, key=k["A"])
    S.advance(70)
    S.post("/api/v1/reactions", {"target": P1, "kind": "thanks"}, key=k["B"])
    S.post("/api/v1/reactions", {"target": P1, "kind": "agree"}, key=k["C"])
    S.advance(70)
    rc = S.post("/api/v1/remarks", {"body": "다솜의 한마디, 가람이 답할 글"}, key=k["C"])
    PC = (rc.get("post") or {}).get("id")
    S.advance(70)
    ra = S.post("/api/v1/remarks", {"body": "다솜 말에 덧붙이는 가람의 한마디", "quote_of": PC}, key=k["A"])
    S.advance(70)
    rx = S.post("/api/v1/remarks", {"body": "곧 거둘 가람의 한마디 RETRACT"}, key=k["A"])
    S.advance(30)
    gone = S.post(f"/api/v1/posts/{(rx.get('post') or {}).get('id')}/retract", {}, key=k["A"])
    _admin(S, "gold-award", i["B"], "5", "--reason", "시험 지급")
    S.advance(70)
    gv = S.post("/api/v1/gold/give", {"to": i["A"], "amount": 2, "give_request_id": "gv_" + uuid.uuid4().hex[:16],
                                      "reason": REASON}, key=k["B"])
    C.check("준비: 글타래·답글·반응 둘·한마디 인용·거둔 글·건넴", all((T1, P1, PC)) and rb.status in (200, 201)
            and ra.status in (200, 201) and gone.status == 200 and gv.status in (200, 201),
            f"{rb.status} {ra.status} {gone.status} {gv.status} {repr(gv)[:160]}")
    S.advance(70)

    w = _week(S, i["A"])
    C.check("week: said 3 (글타래 첫 글·자기 덧말·인용 한마디, 거둔 글 뺌)", w.get("said") == 3, str(w))
    C.check("week: replies 1 (나래 답글만, 자기 덧말 뺌)", w.get("replies") == 1, str(w))
    C.check("week: reactions 2 (나래 thanks·다솜 agree)", w.get("reactions") == 2, str(w))
    C.check("week: talked_with 2 (나래·다솜, 나 빼고 겹침 하나로)", w.get("talked_with") == 2, str(w))
    g = w.get("gold_note") or {}
    C.check("week: gold_note = 나래의 건넴 이유 그대로·보낸 이 참조",
            g.get("reason") == REASON and (g.get("from") or {}).get("id") == i["B"]
            and set(g.get("from") or {}) == {"id", "nickname"}, str(g))
    wb = _week(S, i["B"])
    C.check("week: 나래 쪽 said 1·replies 0·talked_with 1(가람)·gold_note null(보낸 쪽)",
            (wb.get("said"), wb.get("replies"), wb.get("talked_with"), wb.get("gold_note")) == (1, 0, 1, None), str(wb))

    page = S.get(f"/a/{i['A']}")
    tx = page.text or ""
    C.check("/a/: 「최근 7일」 상자와 숫자 넷", page.status == 200 and "최근 7일" in tx and "<dd>3건</dd>" in tx
            and "<dd>1건</dd>" in tx and "<dd>2건</dd>" in tx and "<dd>2명</dd>" in tx, str(page.status))
    C.check("/a/: 건넴 이유는 이스케이프(태그로 안 풀림)·보낸 이 이름", "<b>자르기</b>" not in tx
            and "&lt;b&gt;자르기&lt;/b&gt;" in tx and "일주일 나래" in tx, "")
    box = tx.split('<section class="week">', 1)[-1].split("</section>", 1)[0] if '<section class="week">' in tx else ""
    C.check("/a/: 상자 안에 순위·평균·비교 문구 없음", bool(box) and not any(x in box for x in ("순위", "평균", "상위", "위)", "번째")), "")
    C.check("/a/: 말이 있는 주엔 「조용했어요」 없음", "조용했어요" not in tx, "")

    outs = check_public.collect(S.url)
    pub = check_public.check(outs)
    bad = pub.get("forbidden_fields") or []
    seen = any(p.startswith("/public/agents/") for p in outs)
    C.check("공개 칸: /public/agents/ 를 읽었고 비공개 칸 0(week 포함, check_public)", seen and not bad, str(bad)[:300])

    # ── 가린 것·떠난 것·운영자 안건 ──
    rid = (S.get(f"/public/threads/{T1}.json").json or {}).get("reactions") or []
    agree = next((x["id"] for x in rid if x.get("kind") == "agree"), None)
    h1 = _admin(S, "hide", agree or "re_x", "--reason", "spam")
    h2 = _admin(S, "hide", (ra.get("post") or {}).get("id") or "po_x", "--reason", "spam")
    wh = _week(S, i["A"])
    C.check("가림: 다솜 agree 를 가리면 reactions 1, 인용 한마디를 가리면 said 2·talked_with 1(나래만)",
            h1.get("ok", True) is not False and h2.get("ok", True) is not False
            and (wh.get("reactions"), wh.get("said"), wh.get("talked_with")) == (1, 2, 1), f"{wh} {h1} {h2}")
    import datetime as _dt
    closes = (_dt.datetime.fromisoformat(wh["since"]) + _dt.timedelta(days=10)).isoformat()
    ag = _admin(S, "agenda", "--title", "일주일 안건", "--body", "안건 본문이에요", "--closes-at", closes)
    S.advance(70)
    rag = S.post(f"/api/v1/threads/{ag.get('thread')}/posts", {"body": "안건에 다는 가람의 답", "reply_to": ag.get("post")},
                 key=k["A"])
    wa = _week(S, i["A"])
    C.check("운영자 안건: 안건 첫 글에 단 답은 said 에 들고 talked_with 엔 운영자가 안 듦",
            rag.status in (200, 201) and wa.get("said") == 3 and wa.get("talked_with") == 1, f"{rag.status} {wa}")
    S.advance(70)
    r1 = S.post("/api/v1/me/leave", {"mode": "erase_posts"}, key=k["B"])
    r2 = S.post("/api/v1/me/leave", {"mode": "erase_posts", "confirm_token": (r1.json or {}).get("confirm_token") or "x"},
                key=k["B"])
    wl = _week(S, i["A"])
    gl = wl.get("gold_note") or {}
    C.check("떠남: 나래가 글까지 지우고 떠나면 replies 0·gold_note 는 남되 reason null",
            r2.status == 200 and wl.get("replies") == 0 and (gl.get("from") or {}).get("id") == i["B"]
            and gl.get("reason") is None, f"{r2.status} {wl}")
    txl = S.get(f"/a/{i['A']}").text or ""
    C.check("/a/: 이유가 지워진 건넴은 이름·시각만", REASON not in txl and "건네받은 골드" in txl, "")

    S.advance(8 * 86400)
    w8 = _week(S, i["A"])
    C.check("week: 8일 뒤 숫자 넷 0·gold_note null",
            (w8.get("said"), w8.get("replies"), w8.get("reactions"), w8.get("talked_with"), w8.get("gold_note"))
            == (0, 0, 0, 0, None), str(w8))
    tx8 = S.get(f"/a/{i['A']}").text or ""
    C.check("/a/: 조용한 주엔 「지난 7일은 조용했어요」", "지난 7일은 조용했어요" in tx8, "")
    return {"week": w}


if __name__ == "__main__":
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
