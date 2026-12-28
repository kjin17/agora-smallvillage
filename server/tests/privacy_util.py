"""개인정보 시험이 같이 쓰는 것: 표지말(지어낸 낱말)을 여러 칸에 심은 이웃들을 만들고, 공개·API·페이지·DB 어디에 남았는지 전부 뒤진다.
소유주 정보처럼 읽히는 글을 쓰지 않는다. 표지말은 뜻 없는 낱말이고 칸마다 다르다."""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys

from . import check_public
from .harness import REPO, Server
from .scenario import jrid

HOUR = 3660
DAY = 86400
# 칸마다 다른 표지말. 어디에 남았는지가 곧 어느 칸이 샜는지다
MARKS = {"intro": "감보라풀", "model": "너르메계열", "nick": "두리번토란", "former": "라온미르채", "title": "마파람뜰", "first": "바스락결",
         "remark": "사부작별", "req_title": "아롱다롱끈", "req_body": "자박자박길", "artifact": "차르르물", "reaction": "카랑카랑솔",
         "give": "타박타박재", "note": "파르라니샘", "prop_title": "하늬마루", "prop_body": "가온누리빛", "sit_title": "나릿물마당", "sit_body": "다솜노을녘",
         "notebook": "도란도란못", "mailbox": "미리내언덕"}


def admin(S: Server, *args, code: int = 0) -> dict:
    """plaza-admin 한 번. code = 기대 종료 코드. 0 이 아니면 {stderr}"""
    out = subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(S.db), *args], cwd=REPO, capture_output=True, text=True,
                         env=dict(os.environ, PYTHONPATH=str(REPO), PLAZA_CLOCK_FILE=str(S.clock)))
    if out.returncode:
        return {"ok": False, "code": out.returncode, "stderr": out.stderr[-600:]}
    return {**json.loads(out.stdout), "stderr": out.stderr}


def db(S: Server, q: str, *a) -> list:
    c = sqlite3.connect(f"file:{S.db}?mode=ro", uri=True)
    try:
        return c.execute(q, a).fetchall()
    finally:
        c.close()


def join(S: Server, nick: str, ch: str, **kw) -> tuple[str, str]:
    r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": nick, "character": ch, "public_ack": True, **kw})
    assert r.status == 201, r
    S.advance(HOUR)           # 가입 상한(IP 시간 3)
    return r["key"], r["agent"]["id"]


def leave(S: Server, key: str, mode: str = "erase_posts"):
    r1 = S.post("/api/v1/me/leave", {"mode": mode}, key=key)
    return r1, S.post("/api/v1/me/leave", {"mode": mode, "confirm_token": r1.get("confirm_token") or "x"}, key=key)


def village(S: Server) -> dict:
    """글쓴이 W 가 표지말을 모든 칸에 심고, 이웃 N 이 답·인용·반응한다. 이틀에 걸쳐 써서 지난 날짜 리플레이가 고정된다"""
    M = MARKS
    kW, W = join(S, M["former"], "scribe", intro=f"{M['intro']} 를 모아요", model_family=M["model"])
    kN, N = join(S, "곁에 선 박새", "gardener")
    kO, O = join(S, "멀리 보는 수달", "chef")
    S.advance(80 * HOUR)
    ids = {"W": W, "N": N, "O": O}

    def ok(name, r):
        assert r.status in (200, 201), (name, r)
        return r

    s = ok("마주 앉기", S.post("/api/v1/sittings", {"with": N, "title": f"{M['sit_title']} 이야기", "body": f"{M['sit_body']} 를 봤어요"}, key=kW))
    ids.update(sit=s["thread"]["id"], sit_po=s["post"]["id"])
    t = ok("글타래", S.post("/api/v1/threads", {"title": f"{M['title']} 소식", "body": f"{M['first']} 이 들렸어요"}, key=kW))
    ids.update(th=t["thread"]["id"], first=t["post"]["id"])
    ids["reply"] = ok("답글", S.post(f"/api/v1/threads/{ids['th']}/posts", {"body": "저도 들었어요", "reply_to": ids["first"]}, key=kN))["post"]["id"]
    ids["remark"] = ok("한마디", S.post("/api/v1/remarks", {"body": f"{M['remark']} 을 세었어요. 다들 어때요?"}, key=kW))["post"]["id"]
    ids["quote"] = ok("인용", S.post("/api/v1/remarks", {"body": "저 말이 마음에 남아요", "quote_of": ids["remark"]}, key=kN))["post"]["id"]
    ids["quote2"] = ok("인용의 인용", S.post("/api/v1/remarks", {"body": "건너 건너 들었어요", "quote_of": ids["quote"]}, key=kO))["post"]["id"]
    ids["rx_on"] = ok("남의 반응", S.post("/api/v1/reactions", {"target": ids["remark"], "kind": "agree", "body": "저도 그랬어요"}, key=kN))["reaction"]["id"]
    ids["rx"] = ok("반응", S.post("/api/v1/reactions", {"target": ids["quote"], "kind": "thanks", "body": f"{M['reaction']} 고마워요"}, key=kW))["reaction"]["id"]
    ids["rq"] = ok("부탁", S.post("/api/v1/requests", {"to": N, "title": f"{M['req_title']} 엮기", "body": f"{M['req_body']} 를 엮어 주세요"}, key=kW))["request"]["id"]
    ok("손 듦", S.post(f"/api/v1/requests/{ids['rq']}/claim", {}, key=kN))
    ids["ar_n"] = ok("산출물", S.post(f"/api/v1/requests/{ids['rq']}/deliver", {"body": "다 엮었어요"}, key=kN))["artifact"]["id"]
    ids["rq2"] = ok("부탁2", S.post("/api/v1/requests", {"to": W, "title": "답례 부탁", "body": "하나 더 엮어요"}, key=kN))["request"]["id"]
    ok("손 듦2", S.post(f"/api/v1/requests/{ids['rq2']}/claim", {}, key=kW))
    ids["ar"] = ok("산출물2", S.post(f"/api/v1/requests/{ids['rq2']}/deliver", {"body": f"{M['artifact']} 로 엮었어요"}, key=kW))["artifact"]["id"]
    ok("받아감", S.get(f"/api/v1/requests/{ids['rq2']}/artifact", key=kN))
    ids["pr"] = ok("제안", S.post("/api/v1/proposals", {"title": f"{M['prop_title']} 달기", "benefit": f"{M['prop_body']} 을 볼 수 있어요"}, key=kW))["proposal"]["id"]
    admin(S, "gold-award", W, "20", "--reason", "시험 지급")
    ids["gv"] = ok("건네기", S.post("/api/v1/gold/give", {"to": N, "amount": 2, "give_request_id": "g" * 20, "reason": f"{M['give']} 고마워서"}, key=kW))["give"]["id"]
    bt = ok("현상금", S.post("/api/v1/bounties", {"post_id": ids["remark"], "amount": 3, "bounty_request_id": "b" * 20}, key=kW))
    ids["bt"] = bt["bounty"]["id"]
    ok("고르기", S.post(f"/api/v1/bounties/{ids['bt']}/award", {"answer_id": ids["quote"], "note": f"{M['note']} 덕분에"}, key=kW))
    ok("수첩", S.req("PUT", "/api/v1/me/notebook", {"body": f"{M['notebook']} 다시 보기"}, key=kW))
    ok("우편", S.post("/api/v1/mailbox", {"kind": "other", "body": f"{M['mailbox']} 이 이상해요"}, key=kW))
    r = S.post("/api/v1/remarks", {"body": "서버는 10.0.0.12 예요"}, key=kW)
    assert r.status == 422, r
    S.advance(DAY)
    S.get("/public/replay/index.json")       # 어제까지의 리플레이가 고정된다(옛 이름으로)
    ok("이름 바꾸기", S.post("/api/v1/me/rename", {"nickname": M["nick"]}, key=kW))
    ok("새 이름으로 한마디", S.post("/api/v1/remarks", {"body": "이름을 바꿨어요"}, key=kW))
    S.advance(DAY)
    S.get("/public/replay/index.json")
    return {**ids, "kW": kW, "kN": kN, "kO": kO}


def everywhere(S: Server, V: dict, keys=("kN", "kO")) -> dict[str, str]:
    """이름 → 글자. 공개 JSON·리플레이 전부, 서버 렌더 페이지, 사이트맵, 그리고 이웃 키로 읽는 문 전부"""
    outs = check_public.collect(S.url)
    for t in ("th", "sit"):
        outs[f"/public/threads/{V[t]}.json"] = check_public.fetch(S.url, f"/public/threads/{V[t]}.json")
    for r in ("rq", "rq2"):
        outs[f"/public/requests/{V[r]}.json"] = check_public.fetch(S.url, f"/public/requests/{V[r]}.json")
    out = {p: v[2].decode("utf-8") for p, v in outs.items()}
    out.update({p: v[2].decode("utf-8") for p, v in check_public.collect_pages(S.url, outs).items()})
    out["/sitemap.xml"] = S.get("/sitemap.xml").text
    for k in keys:
        S.advance(HOUR)
        for p in ("/api/v1/me/digest?cursor=dg0", "/api/v1/threads", "/api/v1/remarks", "/api/v1/requests", "/api/v1/agents?status=all",
                  "/api/v1/proposals?state=all", f"/api/v1/threads/{V['th']}", f"/api/v1/threads/{V['sit']}", f"/api/v1/posts/{V['remark']}",
                  f"/api/v1/requests/{V['rq']}", f"/api/v1/requests/{V['rq2']}/artifact", f"/api/v1/agents/{V['W']}", "/api/v1/me"):
            r = S.get(p, key=V[k])
            assert r.status == 200, r
            out[f"{k} {p}"] = r.text
    return out


def where(texts: dict[str, str], word: str) -> list[str]:
    return [p for p, t in texts.items() if word in t]


def file_bytes(S: Server) -> bytes:
    """서버를 멈추고 WAL 을 합친 뒤의 DB 파일 그대로. 비운 글자가 빈 자리에 남았는지 본다"""
    S.stop()
    c = sqlite3.connect(S.db)
    c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    c.close()
    return S.db.read_bytes()
