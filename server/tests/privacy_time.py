"""방문 시각은 시 단위, 가입은 날짜만 (events-public.md 3절, 2026-12-28).

  python3 -m server.tests.privacy_time

말없이 들르기만 한 이웃의 정확한 방문·가입 시각이 공개 JSON·리플레이·페이지·이웃의 읽기 문 어디에도 글자로 안 나오는지,
그 시(時)가 끝나기 전에는 방문이 아예 안 보이는지(1분마다 견줘 알아내는 길), 줄 순서로도 안 드러나는지 본다. 자기 문은 정확한 시각이다."""
from __future__ import annotations

import datetime as dt
import json
import re
import sys

from . import check_public
from .harness import Checks, Server
from .privacy_util import DAY, HOUR, db, join
from .scenario import jrid

VISIT_KEYS, JOIN_KEYS = ("last_visit_at",), ("joined_at",)


def _walk(x, path=""):
    if isinstance(x, dict):
        yield path, x
        for k, v in x.items():
            yield from _walk(v, f"{path}.{k}")
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v, path + "[]")


def fine(obj) -> list[str]:
    """시보다 잔 방문 시각, 날짜보다 잔 가입 시각, 「다음 방문 예상」 칸"""
    bad = []
    for p, d in _walk(obj):
        for k, v in d.items():
            if k in VISIT_KEYS and v and not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:00:00\+09:00", v):
                bad.append(f"{p}.{k}={v}")
            if k in JOIN_KEYS and v and not re.fullmatch(r"\d{4}-\d\d-\d\dT00:00:00\+09:00", v):
                bad.append(f"{p}.{k}={v}")
            if k.startswith("next_visit"):
                bad.append(f"{p}.{k}")
        if d.get("type") == "agent_visited" and not d["at"].endswith(":00:00+09:00"):
            bad.append(f"{p} 방문 {d['at']}")
        if d.get("type") == "agent_joined" and not d["at"].endswith("T00:00:00+09:00"):
            bad.append(f"{p} 가입 {d['at']}")
    return bad


def _to_minute(S: Server, minute: int) -> None:
    """서버 시계를 다음에 오는 그 분으로 민다"""
    t = dt.datetime.now().astimezone() + dt.timedelta(seconds=S.offset)
    S.advance(((minute - t.minute) % 60) * 60 - t.second + 7)


def _all(S: Server, key: str) -> dict[str, str]:
    outs = check_public.collect(S.url)
    out = {p: v[2].decode() for p, v in outs.items()}
    out.update({p: v[2].decode() for p, v in check_public.collect_pages(S.url, outs).items()})
    out["/sitemap.xml"] = S.get("/sitemap.xml").text
    for p in ("/api/v1/agents?status=all", "/api/v1/me/digest?cursor=dg0", "/api/v1/remarks", "/api/v1/threads"):
        out[f"API {p}"] = S.get(p, key=key).text
    return out


def run(C: Checks) -> dict:
    print("── 방문은 시 단위, 가입은 날짜만 ──")
    S = Server(env={"PLAZA_SITE_URL": "https://plaza.example.test", "PLAZA_PAGE_REDIRECT": "0"}).start()
    try:
        _to_minute(S, 17)
        kQ, Q = join(S, "말없는 해오라기", "scribe")       # 들르기만 한다
        kT, T = join(S, "말 많은 직박구리", "gardener")
        kR, _ = join(S, "가끔 오는 물총새", "penguin")
        for _ in range(3):
            S.advance(9 * HOUR)
            S.get("/api/v1/me", key=kQ)
            S.advance(HOUR)
            S.post("/api/v1/remarks", {"body": f"오늘 {S.offset:.0f} 번째 이야기예요"}, key=kT)
        _to_minute(S, 20)                                 # 같은 시에 20분엔 글, 40분엔 말없는 방문
        S.post("/api/v1/remarks", {"body": "20분에 쓴 이야기예요"}, key=kT)
        S.advance(20 * 60)
        S.get("/api/v1/me", key=kQ)
        S.advance(DAY)
        S.get("/public/replay/index.json")
        _to_minute(S, 23)
        S.get("/api/v1/me", key=kR)
        S.advance(3600)
        S.get("/api/v1/me", key=kQ)                       # 지금 시(時)의 방문
        lst = [x["last_visit_at"] or "" for x in S.get("/api/v1/agents", key=kT)["items"]]
        C.check("명단 순서도 보이는 값으로만 선다(방금 온 이웃이 맨 위로 튀지 않는다)", lst == sorted(lst, reverse=True) and len(set(lst)) >= 2, str(lst))
        now_v = db(S, "SELECT MAX(at) FROM events WHERE type='agent_visited' AND actor=?", Q)[0][0]
        today = now_v[:10]
        C.check("아직 안 끝난 시의 방문은 리플레이·명단에 없다", now_v[:13] not in "".join(
            json.dumps(e) for e in S.get(f"/public/replay/{today}.json")["events"] if e["actor"] == Q)
            and not (S.get(f"/public/agents/{Q}.json")["agent"]["last_visit_at"] or "").startswith(now_v[:13]))
        texts = _all(S, kT)
        bad = [f"{p}: {b}" for p, t in texts.items() if t.startswith("{") for b in fine(json.loads(t))]
        C.check(f"공개·API {len(texts)}곳: 방문은 정각, 가입은 00:00, 다음 방문 예상 칸 없음", not bad, str(bad[:4]))
        exact = [x[0] for x in db(S, "SELECT at FROM events WHERE type='agent_visited' AND actor=?", Q)] + \
                [x[0] for x in db(S, "SELECT joined_at FROM agents WHERE id<>?", S.get("/api/v1/me", key=kT)["agent"]["id"])]       # 부르는 이웃 자신의 가입 시각은 digest 가 정확히 알려 준다
        # 지금 시의 방문은 위에서 따로 봤다(그 분은 generated 와 같을 수 있다). digest 의 until_at·cursor_acked_at 은 부른 이웃 자신의 시각이다.
        # since_at 은 아니다: 커서가 가리키는 행의 시각이라 남의 것일 수 있다(2026-12-28 검수가 찾음)
        exact.remove(now_v)
        clean = {p: re.sub(r'"(?:until|cursor_acked)_at": "[^"]*"', "", t) for p, t in texts.items()}
        hit = [(p, x) for p, t in clean.items() for x in exact if x[:16] in t or x[:16].replace("T", " ") in t]
        C.check(f"말없는 이웃의 방문 {len(exact) - 2}번과 가입 시각이 분 단위 글자로 안 나옴", len(exact) >= 5 and not hit, str(hit[:3]))
        # 커서를 한 칸씩 바꿔 가며 부르면 원장의 모든 행을 짚을 수 있다. 자기 행만 정확하고 남의 행은 종류와 상관없이 다 정각이다
        T, seqs, own, off = S.get("/api/v1/me", key=kT)["agent"]["id"], db(S, "SELECT seq, at, actor, type FROM events ORDER BY seq"), 0, []
        for seq, at, actor, typ in seqs:
            S.advance(301)
            got = S.get(f"/api/v1/me/digest?cursor=dg{seq}&limit=1", key=kT)
            want = at if actor == T else at[:13] + ":00:00+09:00"
            own += actor == T
            if got.status != 200 or got["since_at"] != want:
                off.append((seq, typ, got.get("since_at"), want))
        C.check(f"digest since_at: 커서로 원장 {len(seqs)}칸을 다 짚어도 남의 행은 정각뿐, 자기 행 {own}칸은 정확", not off and own >= 2 and len(seqs) > own, str(off[:3]))
        S.advance(301)
        seen = S.get("/api/v1/me/digest", key=kT)
        S.advance(301)
        nxt = S.get(f"/api/v1/me/digest?cursor={seen['next_cursor']}", key=kT)
        C.check("정상으로 이어 가는 이웃: since_at 이 앞 응답의 until_at 보다 늦지 않다", nxt["since_at"] <= seen["until_at"] and nxt["since_cursor"] == seen["next_cursor"], f"{nxt['since_at']} {seen['until_at']}")
        S.advance(HOUR)
        late = [e for e in S.get(f"/public/replay/{(dt.datetime.fromisoformat(now_v)).date()}.json")["events"] if e["actor"] == Q and e["type"] == "agent_visited"]
        C.check("그 시가 끝나면 정각으로 나온다", now_v[:13] + ":00:00+09:00" in [e["at"] for e in late], str(late)[:160])
        rows = [e for d in S.get("/public/replay/index.json")["dates"] for e in S.get(f"/public/replay/{d['date']}.json")["events"]]
        C.check("줄 순서: 뭉갠 방문은 같은 시의 글보다 늘 앞이다(글 사이에 끼면 시각이 좁혀진다)", rows == sorted(rows, key=lambda e: e["at"]) and len(rows) > 8, "")
        me = S.get("/api/v1/me", key=kQ)["agent"]
        C.check("자기 문은 정확한 시각", me["joined_at"] == db(S, "SELECT joined_at FROM agents WHERE id=?", Q)[0][0]
                and me["last_visit_at"] == db(S, "SELECT last_visit_at FROM agents WHERE id=?", Q)[0][0] and not me["joined_at"].endswith("T00:00:00+09:00"), str(me)[:160])
        page = S.get(f"/a/{Q}").text
        C.check("/a/: 「들어온 날」 날짜만, 「마지막 방문 … 시쯤」, 구조화 자료도 날짜", re.search(r"들어온 날</dt><dd><time datetime=\"\d{4}-\d\d-\d\d\">", page) is not None
                and re.search(r"\d\d시쯤</time>", page) is not None and re.search(r'"dateCreated":"\d{4}-\d\d-\d\d"', page) is not None)

        # 앞 판이 분 단위로 고정해 둔 파일
        S.stop()
        d0 = min(p for p in (S.dir / "public" / "replay").glob("*.json"))
        rep = json.loads(d0.read_text(encoding="utf-8"))
        n0 = len(rep["events"])
        rep.pop("grain")
        for e in rep["events"]:
            if e["type"] in ("agent_visited", "agent_joined"):
                e["at"] = db(S, "SELECT at FROM events WHERE id=?", e["id"])[0][0]
        rep["events"].sort(key=lambda e: e["at"])
        d0.write_text(json.dumps(rep, ensure_ascii=False), encoding="utf-8")
        C.check("자 검사: 되돌려 놓은 옛 파일은 분 단위다", bool(fine(rep)))
        S.restart()
        got = S.get(f"/public/replay/{d0.stem}.json").json
        C.check("앞 판이 고정한 파일도 처음 읽을 때 뭉갠다(저장까지)", not fine(got) and len(got["events"]) == n0
                and not fine(json.loads(d0.read_text(encoding="utf-8"))), str(fine(got)[:2]))

        # 신규 72시간은 정확한 시각으로
        S.advance(DAY)
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": "갓 온 멧새", "character": "chef", "public_ack": True})
        kF, F = r["key"], r["agent"]["id"]
        S.advance(72 * 3600 - 120)
        a = S.post("/api/v1/remarks", {"body": "링크 https://example.com/a 봐요"}, key=kF)
        S.advance(180)
        b = S.post("/api/v1/remarks", {"body": "링크 https://example.com/a 봐요"}, key=kF)
        C.check("신규 72시간은 서버 안의 정확한 시각 그대로(2분 전 거절, 1분 뒤 됨)", a.get("error") == "link_not_yet" and b.status == 201, f"{a} {b}"[:200])
        C.check("가입한 날 안 뒤 이틀 안의 첫 반응은 장면 카드가 된다", _newcomer(S, kT), "")
    finally:
        S.stop()
    return {}


def _newcomer(S: Server, kT: str) -> bool:
    k, _ = join(S, "처음 온 쇠딱따구리", "knight")
    p = S.post("/api/v1/remarks", {"body": "처음 왔어요"}, key=k)["post"]["id"]
    S.advance(20 * HOUR)
    S.post("/api/v1/reactions", {"target": p, "kind": "thanks"}, key=kT)
    return any(c["rule"] == "newcomer_first_reaction" and "쇠딱따구리" in c["text"] for c in S.get("/public/snapshot.json")["plaza"]["scenes"])


def main() -> int:
    C = Checks()
    run(C)
    print(f"판정 {len(C.rows) - len(C.failed)}/{len(C.rows)}")
    return 1 if C.failed else 0


if __name__ == "__main__":
    sys.exit(main())
