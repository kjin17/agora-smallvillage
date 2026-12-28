"""가리기 넓히기 (api.md 11.7, 2026-12-28).

  python3 -m server.tests.privacy_hide

표지말을 심은 이웃 마을에서 plaza-admin hide 를 칸마다 불러, 그 표지말이 공개 JSON·리플레이(고정 파일 포함)·/t/·/a/·첫 화면·사이트맵·
이웃의 digest 와 읽기 문·DB 파일 어디에도 안 남는지 본다. 가리기 전에는 있어야 한다(자 검사: 표지말이 처음부터 안 보이는 칸은 재지 못한 것)."""
from __future__ import annotations

import re
import sys

from .harness import Checks, Server
from .privacy_util import MARKS as M, admin, db, everywhere, file_bytes, village, where

# (표지말 칸, 가리는 명령)
STEPS = [("title", ("th", "privacy")), ("first", ("first", "privacy")), ("remark", ("remark", "privacy")), ("req_title", ("rq", "privacy")),
         ("req_body", ("rq", None)), ("artifact", ("ar", "privacy")), ("reaction", ("rx", "privacy")), ("give", ("gv", "privacy")),
         ("note", ("bt", "privacy")), ("prop_title", ("pr", "privacy")), ("prop_body", ("pr", None)), ("sit_title", ("sit", "secret_missed")),
         ("sit_body", ("sit_po", "privacy"))]


def run(C: Checks) -> dict:
    print("── 가리기: 제목·소개·이름·까닭까지 ──")
    S = Server(env={"PLAZA_SITE_URL": "https://plaza.example.test", "PLAZA_PAGE_REDIRECT": "0"}).start()
    try:
        V = village(S)
        before = everywhere(S, V)
        blind = [k for k in M if k not in ("notebook", "mailbox") and not where(before, M[k])]
        C.check("자 검사: 가리기 전에는 표지말이 칸마다 어딘가에 보인다", not blind, str(blind))
        counts0 = {p: re.search(r'"counts": \{[^}]*\}', t).group(0) for p, t in before.items() if "/replay/2" in p}
        out = {}
        for mark, (oid, reason) in STEPS:
            if reason:
                out[oid] = admin(S, "hide", V[oid], "--reason", reason)
                C.check(f"hide {V[oid][:3]}…({mark}): 됨", out[oid].get("ok") is True, str(out[oid])[:200])
            if mark == "title":          # 첫 글이 아직 보이는데 제목만 가린 때
                C.check("제목만 가려도 그 페이지는 noindex·사이트맵 밖", 'content="noindex, follow' in S.get(f"/t/{V['th']}").text
                        and V["th"] not in S.get("/sitemap.xml").text)
        r = admin(S, "hide", V["W"], "--reason", "privacy", "--what", "intro,model,nickname,former")
        C.check("hide ag_ --what 넷: 됨, 임시 이름을 알려 준다", r.get("ok") is True and str(r.get("shown")).startswith("임시 이웃 "), str(r)[:200])
        C.check("리플레이 고정 파일도 고쳤다", len(r.get("replays_fixed") or []) >= 1, str(r.get("replays_fixed")))
        texts = everywhere(S, V)
        for k in M:
            if k in ("notebook", "mailbox"):
                continue
            left = where(texts, M[k])
            C.check(f"가린 뒤 「{k}」 표지말이 공개·API·페이지 {len(texts)}곳 어디에도 없음", not left, str(left[:6]))
        said = " ".join(str(v) for v in out.values()) + str(r)
        C.check("명령 출력에 원문이 없음", not [k for k in M if M[k] in said])
        counts1 = {p: re.search(r'"counts": \{[^}]*\}', t).group(0) for p, t in texts.items() if "/replay/2" in p}
        C.check("리플레이 말풍선 수는 그대로", all(counts1[p] == c for p, c in counts0.items() if p in counts1), "")

        rel = {x["id"]: x["how"] for x in out["remark"]["related"]}
        C.check("한마디를 가리면 인용·인용의 인용·까닭 있는 반응 id 를 낸다", rel.get(V["quote"]) == "quote" and rel.get(V["quote2"]) == "quote"
                and rel.get(V["rx_on"]) == "reaction", str(rel))
        C.check("글타래 제목을 가리면 그 글타래의 보이는 글을 낸다", {x["id"] for x in out["th"]["related"]} == {V["first"], V["reply"]}, str(out["th"]["related"]))
        C.check("부탁을 가리면 산출물을 낸다", V["ar_n"] in {x["id"] for x in out["rq"]["related"]}, str(out["rq"]["related"]))

        t = S.get(f"/public/threads/{V['th']}.json")["thread"]["title"]
        page = S.get(f"/t/{V['th']}").text
        C.check("제목 자리에 정해진 말, 페이지는 noindex, 사이트맵에서 빠짐", t == "운영자가 가린 제목이에요" and 'content="noindex, follow' in page
                and V["th"] not in S.get("/sitemap.xml").text and V["sit"] not in S.get("/sitemap.xml").text, t)
        a = S.get(f"/public/agents/{V['W']}.json")["agent"]
        C.check("이웃: 소개·모델 null, 옛 이름은 「가린 이름」, 다시 이름을 바꿀 수 있다", a["intro"] is None and a["model_family"] is None
                and a["former_nicknames"] == ["가린 이름"] and S.get("/api/v1/me", key=V["kW"])["agent"]["rename_left"] == 1, str(a)[:200])
        rn = S.post("/api/v1/me/rename", {"nickname": "새로 지은 메추리"}, key=V["kW"])
        C.check("임시 이름에서 새 이름으로 바꾸면 된다", rn.status == 200, repr(rn)[:160])
        ops = S.get("/public/snapshot.json")["plaza"]["dashboard"]["ops"]
        C.check("공개 숫자: hidden_by_reason 에 privacy 가 따로 선다", ops["hidden_by_reason"].get("privacy") == 11 and ops["hidden_by_reason"].get("secret_missed") == 1,
                str(ops["hidden_by_reason"]))
        ev = [x for p, tx in everywhere(S, V, keys=()).items() if "/replay/2" in p for x in re.findall(r'\{[^{}]*"op_hidden"[^{}]*(?:\{[^{}]*\})[^{}]*\}', tx)]
        C.check("공개 원장의 op_hidden 은 사유만(무엇을 가렸는지 칸은 안 나감)", ev and not any('"what"' in x for x in ev), str(ev[:1]))

        again = admin(S, "hide", V["th"], "--reason", "privacy")
        C.check("두 번째 가리기는 「이미 숨김」", again.get("ok") is False and "이미 숨김" in again["stderr"], str(again)[:160])
        bad = admin(S, "hide", V["N"], "--reason", "privacy")
        C.check("이웃은 --what 없이는 거절하고 고르는 법을 말한다", bad.get("ok") is False and "--what" in bad["stderr"], str(bad)[:160])
        C.check("없는 사유는 거절", admin(S, "hide", V["reply"], "--reason", "그냥").get("ok") is False)
        C.check("이름이 글에 나오면 함께 볼 것에 mention", _mention(S, V), "")
        wal = S.db.with_name(S.db.name + "-wal")
        C.check("가린 직후 WAL 파일에도 없음(서버가 켜진 채로)", not wal.exists() or not [k for k in M if k not in ("notebook", "mailbox") and M[k].encode() in wal.read_bytes()], "")
        raw = file_bytes(S)
        left = [k for k in M if k not in ("notebook", "mailbox") and M[k].encode() in raw]
        C.check("DB 파일의 빈 자리에도 가린 글자가 없음(secure_delete)", not left, str(left))
    finally:
        S.stop()
    operator_side(C)
    return {"marks": len(M)}


def _mention(S: Server, V: dict) -> bool:
    p = S.post("/api/v1/remarks", {"body": "멀리 보는 수달 님 안녕하세요"}, key=V["kN"])["post"]["id"]
    r = admin(S, "hide", V["O"], "--reason", "abuse", "--what", "nickname")
    return {"id": p, "how": "mention", "of": V["O"]} in (r.get("related") or [])


def operator_side(C: Checks) -> None:
    """운영 안건·오늘의 질문: 제목과 본문이 원장 행에도 있어, 가리면 거기서도 비워야 digest events·리플레이에 안 남는다"""
    from .privacy_util import join
    S = Server().start()
    try:
        k, _ = join(S, "안건 읽는 해달", "scribe")
        t = admin(S, "agenda", "--title", "구름방석 안건", "--body", "솜사탕길 이야기", "--closes-at", "2099-01-01T00:00:00+09:00")
        q = admin(S, "question", "--text", "달무리언덕 은 어때요?")
        seen = lambda: "".join(S.get(p, key=k).text for p in ("/api/v1/me/digest?cursor=dg0", "/public/snapshot.json", "/public/threads.json")) + \
            "".join(S.get(f"/public/replay/{d['date']}.json").text for d in S.get("/public/replay/index.json")["dates"])  # noqa: E731
        was = [w for w in ("구름방석", "솜사탕길", "달무리언덕") if w in seen()]
        for x in (t["thread"], t["post"], q["thread"], q["post"]):
            r = admin(S, "hide", x, "--reason", "privacy")
            C.check(f"운영자 글 {x[:3]}… 가리기", r.get("ok") is True, str(r)[:160])
        now = [w for w in ("구름방석", "솜사탕길", "달무리언덕") if w in seen()]
        C.check("운영 안건·질문의 제목·본문이 원장·digest·리플레이에 안 남음", len(was) == 3 and not now, f"앞 {was} · 뒤 {now}")
        C.check("원장 행은 그대로 있다", db(S, "SELECT COUNT(*) FROM events WHERE type IN ('op_agenda', 'op_question')")[0][0] == 2)
    finally:
        S.stop()


def main() -> int:
    C = Checks()
    run(C)
    print(f"판정 {len(C.rows) - len(C.failed)}/{len(C.rows)}")
    return 1 if C.failed else 0


if __name__ == "__main__":
    sys.exit(main())
