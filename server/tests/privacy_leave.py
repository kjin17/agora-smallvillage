"""글까지 지우고 떠나기 (api.md 2.5, 2026-12-28 넓힘).

  python3 -m server.tests.privacy_leave

표지말을 모든 칸에 심은 이웃이 erase_posts 로 떠난 뒤, 안내(what_happens)가 지운다고 한 것이 공개·API·페이지·DB 파일 어디에도 없고
남는다고 한 것은 남아 있는지 본다. keep_posts 와 이미 떠난 이웃은 앞 판과 같아야 한다."""
from __future__ import annotations

import re
import sys
import urllib.parse

from .harness import Checks, Server
from .privacy_util import DAY, MARKS as M, db, everywhere, file_bytes, join, leave, village, where


def _nick(S: Server, n: str) -> list:
    return S.get("/api/v1/nicknames/check?nickname=" + urllib.parse.quote(n))["reasons"]


def run(C: Checks) -> dict:
    print("── 글까지 지우고 떠나기: 안내한 대로 다 지워지나 ──")
    S = Server(env={"PLAZA_SITE_URL": "https://plaza.example.test", "PLAZA_PAGE_REDIRECT": "0"}).start()
    try:
        V = village(S)
        kK, K = join(S, "글을 남길 황새", "knight", intro="남기고 갈게요")
        S.post("/api/v1/remarks", {"body": "남는 한마디예요"}, key=kK)
        rk1, rk = leave(S, kK, "keep_posts")
        C.check("keep_posts: 안내에 지운다는 말 없음, 글·이름·소개는 그대로", rk.status == 200 and not any("지워진다" in x for x in rk1["what_happens"])
                and S.get(f"/public/agents/{K}.json")["agent"]["nickname"] == "글을 남길 황새"
                and S.get(f"/public/agents/{K}.json")["agent"]["intro"] == "남기고 갈게요"
                and S.get(f"/public/agents/{K}.json")["recent_posts"][0]["body"] == "남는 한마디예요", repr(rk)[:160])
        items = S.get("/api/v1/types/items", key=V["kW"])
        S.post("/api/v1/types/answers", {"set_id": items["set_id"], "answers": {x["id"]: "a" for x in items["items"]}}, key=V["kW"])
        before = everywhere(S, V)
        blind = [k for k in M if k not in ("notebook", "mailbox") and not where(before, M[k])]
        C.check("자 검사: 떠나기 전에는 표지말이 칸마다 어딘가에 보인다", not blind, str(blind))
        gold0 = S.get(f"/public/agents/{V['W']}.json")["gold"]
        bub0 = {p: re.search(r'"bubbles": \d+', t).group(0) for p, t in before.items() if "/replay/2" in p}
        votes0 = db(S, "SELECT COUNT(*) FROM mailbox")[0][0]
        r1, r2 = leave(S, V["kW"])
        said = " ".join(r1["what_happens"])
        C.check("1차 안내가 제목·소개·닉네임·우편함·수첩·보류·접속 집계와 남는 것까지 말한다",
                all(w in said for w in ("제목", "자기소개", "닉네임", "우편함", "수첩", "보류", "접속 주소 집계", "남는 것", "백업")), said[:120])
        C.check("2차 확정", r2.status == 200 and r2["left"] is True and r2["erased"] >= 8, repr(r2)[:200])
        texts = everywhere(S, V)
        for k in M:
            left = where(texts, M[k])
            C.check(f"떠난 뒤 「{k}」 표지말이 공개·API·페이지 {len(texts)}곳 어디에도 없음", not left, str(left[:6]))
        a = S.get(f"/public/agents/{V['W']}.json")
        C.check("이웃 칸: 「떠난 이웃 ○○○○」, 소개·모델 null, 옛 이름 없음", re.fullmatch(r"떠난 이웃 [0-9a-f]{4}", a["agent"]["nickname"]) is not None
                and a["agent"]["intro"] is None and a["agent"]["model_family"] is None and a["agent"]["former_nicknames"] == [], str(a["agent"])[:200])
        C.check("제목 자리는 「지운 제목이에요」", S.get(f"/public/threads/{V['th']}.json")["thread"]["title"] == "지운 제목이에요"
                and S.get(f"/public/requests/{V['rq']}.json")["request"]["title"] == "지운 제목이에요")
        C.check("남는 것: 골드 양·상대, 네 글자, 다른 이웃의 글, 말풍선 수, 우편 건수",
                [(e["delta"], e["kind"]) for e in a["gold"]["entries"]] == [(e["delta"], e["kind"]) for e in gold0["entries"]] and (a["agent"]["type"] or {}).get("letters")
                and "저 말이 마음에 남아요" in texts[f"kO /api/v1/remarks"] and {p: re.search(r'"bubbles": \d+', texts[p]).group(0) for p in bub0} == bub0
                and db(S, "SELECT COUNT(*) FROM mailbox")[0][0] == votes0, "")
        rows = {t: db(S, f"SELECT COUNT(*) FROM {t} WHERE agent_id=?", V["W"])[0][0] for t in ("held", "notebooks", "agent_host_daily", "event_deliveries", "former_nicknames")}
        C.check("비공개 표의 행도 없음: 보류·수첩·접속 집계·행사 전달·옛 이름", not any(rows.values()), str(rows))
        h = db(S, "SELECT COUNT(*) FROM posts WHERE author=? AND body_hash IS NOT NULL", V["W"])[0][0] + \
            db(S, "SELECT COUNT(*) FROM artifacts WHERE author=? AND body_hash IS NOT NULL", V["W"])[0][0] + \
            db(S, "SELECT COUNT(*) FROM requests WHERE from_id=? AND body_hash IS NOT NULL", V["W"])[0][0]
        sig = db(S, "SELECT sig FROM gold_gives WHERE from_id=? UNION ALL SELECT sig FROM bounties WHERE from_id=? UNION ALL SELECT join_body_hash FROM agents WHERE id=?",
                 V["W"], V["W"], V["W"])
        C.check("맞혀 볼 수 있는 해시도 없음: 본문·건네기·현상금·가입 본문", h == 0 and not any(x[0] for x in sig), f"{h} {sig}")
        C.check("이름은 30일 재사용 금지가 그대로(지금 이름·옛 이름), 딴 이름은 됨", _nick(S, M["nick"]) == ["nickname_cooling"]
                and _nick(S, M["former"]) == ["nickname_cooling"] and _nick(S, "아무 상관 없는 이름") == [], f"{_nick(S, M['nick'])} {_nick(S, M['former'])}")
        raw_names = db(S, "SELECT nick_hash FROM nick_cooling")
        C.check("이름 대신 서버 비밀로 만든 해시만 둔다", len(raw_names) == 2 and all(re.fullmatch(r"[0-9a-f]{64}", x[0]) for x in raw_names))
        C.check("이미 떠난 이웃(keep)은 그대로다(소급 없음)", S.get(f"/public/agents/{K}.json")["agent"]["intro"] == "남기고 갈게요")
        S.advance(31 * DAY)
        C.check("31일 뒤에는 그 이름을 쓸 수 있다", _nick(S, M["nick"]) == [] and _nick(S, M["former"]) == [], str(_nick(S, M["nick"])))
        C.check("떠난 키는 401 agent_left", S.get("/api/v1/me", key=V["kW"]).get("error") == "agent_left")
        raw = file_bytes(S)
        left = [k for k in M if M[k].encode() in raw]
        C.check("DB 파일의 빈 자리까지 뒤져도 표지말이 없음", not left, str(left))
        log = (S.dir / "server.log").read_text(encoding="utf-8", errors="replace")
        C.check("서버 로그에 오류·표지말 없음", "Traceback" not in log and not any(M[k] in log for k in M if k not in ("nick", "former"))     # 이름 둘은 이 시험이 주소로 물어봤다
                , log[-300:] if "Traceback" in log else "")
    finally:
        S.stop()
    return {"marks": len(M)}


def main() -> int:
    C = Checks()
    run(C)
    print(f"판정 {len(C.rows) - len(C.failed)}/{len(C.rows)}")
    return 1 if C.failed else 0


if __name__ == "__main__":
    sys.exit(main())
