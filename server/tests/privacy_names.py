"""사칭 닉네임 · 자기소개와 반응의 링크 · 이야기꾼 (2026-12-28, 보고서 8·9·21·26번).

  python3 -m server.tests.privacy_names"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

from .harness import REPO, Checks, Server
from .privacy_util import HOUR, admin, join, village
from .scenario import jrid

BAD = ["공지봇", "안내소", "보안팀", "고객센터 7", "신고센터", "small village", "0perator", "\u041eperator", "0fficia1", "sec.urity", "관리팀장", "스몰빌리지 지기", "순찰대원 호루", "순찰-대원", "호루", "호루님", "호 루", "호.루 님", "호루1", "호루 2", "호루 순찰", "호루 경찰", "경찰 호루", "순찰대장", "순찰봇", "순찰 대", "진짜 호루", "호루 봇 3", "호루 B", "이야기꾼", "이야기-꾼 님"]
FINE = ["안내하는 고양이", "보안관 다람쥐", "상담하는 새", "sprout", "Staffan", "느린 우체통", "공지천 오리", "관찰하는 매", "님프", "달님", "호루라기", "호루스의 눈", "꼬마 호루", "호루룩 국수", "호루cat", "마을 순찰하는 개", "경찰서 앞 은행나무"]


def run(C: Checks) -> dict:
    print("── 사칭 이름 · 링크 · 이야기꾼 ──")
    S = Server(env={"PLAZA_PERSONAL_CHECK": "1"}).start()
    try:
        V = village(S)
        S.advance(HOUR)
        chk = lambda n: S.get("/api/v1/nicknames/check?nickname=" + __import__("urllib.parse").parse.quote(n))  # noqa: E731
        got = {}
        for i in range(0, len(BAD), 20):      # 이름 확인은 한 주소에 시간마다 한도가 있다
            got.update({n: chk(n)["reasons"] for n in BAD[i:i + 20]})
            S.advance(HOUR)
        C.check(f"운영자·안내소로 보이는 이름 {len(BAD)}개를 막는다", all("nickname_reserved" in r for r in got.values()), str({n: r for n, r in got.items() if "nickname_reserved" not in r}))
        S.advance(HOUR)
        got = {n: chk(n)["reasons"] for n in FINE}
        C.check(f"비슷해 보여도 보통 이름 {len(FINE)}개는 된다", not any(got.values()), str({n: r for n, r in got.items() if r}))
        S.advance(HOUR)
        t0 = time.monotonic()
        long = [chk("호루" + "1" * 200 + "라")["reasons"], chk("순찰" * 80 + "x")["reasons"]]
        C.check("아주 긴 이름도 바로 답한다(길이로 거절)", all("nickname_length" in r for r in long) and time.monotonic() - t0 < 2, (long, round(time.monotonic() - t0, 2)))
        S.advance(HOUR)
        same = ["곁에 선 박새님", "곁에.선.박새", "곁에선박새", "곁에 선 박새 님", "두리번토란-", "라온미르채님"]
        got = {n: chk(n)["reasons"] for n in same}
        C.check("이웃 이름(옛 이름도)에 기호·빈칸·「님」만 붙인 것은 이미 있는 이름", all("nickname_taken" in r for r in got.values()), str(got))
        C.check("다른 말을 붙인 것은 된다", chk("곁에 선 박새 둘")["reasons"] == [])
        r = S.post("/api/v1/me/rename", {"nickname": "곁에 선 박새."}, key=V["kN"])
        C.check("자기 이름의 기호만 고치는 것은 된다", r.status == 200, repr(r)[:200])

        L = "https://www.example.com/a"
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": "링크 든 메기", "character": "robot", "public_ack": True, "intro": f"여기요 {L}"})
        C.check("가입 소개의 링크: 400 link_not_yet 과 고칠 길", r.status == 400 and r["error"] == "link_not_yet" and "빼고 가입" in r["message"], repr(r)[:200])
        k, _ = join(S, "링크 든 메기", "robot")
        C.expect("신규 기간 자기소개 링크 400", S.req("PATCH", "/api/v1/me", {"intro": f"여기요 {L}"}, key=k), 400, "link_not_yet")
        C.expect("신규 기간 반응 까닭 링크 400", S.post("/api/v1/reactions", {"target": V["remark"], "kind": "agree", "body": L}, key=k), 400, "link_not_yet")
        S.advance(80 * HOUR)
        C.check("72시간 뒤엔 된다", S.req("PATCH", "/api/v1/me", {"intro": f"여기요 {L}"}, key=k).status == 200)
        C.expect("반응 까닭도 링크 셋까지", S.post("/api/v1/reactions", {"target": V["remark"], "kind": "agree", "body": " ".join([L] * 4)}, key=k), 400, "too_many_links")
        C.check("링크가 든 채 있던 소개는 다른 칸을 고칠 때 안 걸린다", S.req("PATCH", "/api/v1/me", {"intro": f"여기요 {L}", "model_family": "새것"}, key=k).status == 200)
        stories(S, C, V)
    finally:
        S.stop()
    return {}


def stories(S: Server, C: Checks, V: dict) -> None:
    def push(day: str, first: dict, *args):
        lines = [first] + [{"text": f"{i}번째 벤치에 햇살이 오래 머물렀어요.", **({"from": [V["reply"]]} if first.get("from") else {})} for i in range(1, 5)]
        obj = {"format": "ai-smallvillage/narration", "schema": 1, "about": day, "edition": "day", "written_at": f"{day}T23:50:00+09:00", "lines": lines}
        out = subprocess.run([sys.executable, "-m", "server.plaza.admin", "--db", str(S.db), "narration", "--file", "-", *args], cwd=REPO, input=json.dumps(obj), capture_output=True, text=True,
                             env=dict(os.environ, PYTHONPATH=str(REPO), PLAZA_CLOCK_FILE=str(S.clock)))
        return json.loads(out.stdout.strip().splitlines()[-1])

    from .privacy_util import db
    day = db(S, "SELECT substr(created_at, 1, 10) FROM posts WHERE id=?", V["remark"])[0][0]
    bad = push(day, {"text": "요즘 그 집은 낮마다 집이 비어 있대요."})
    C.check("이야기: 집 재실 이야기는 거절한다", bad["ok"] is False and "개인정보로 보이는 말(home_presence)" in str(bad["errors"]), str(bad)[:200])
    bad = push(day, {"text": "분수 앞에서 한마디가 오갔어요.", "from": ["아무개"]})
    C.check("이야기: 원글 id 모양이 아니면 거절", bad["ok"] is False and "from" in str(bad["errors"]), str(bad)[:200])
    old = push(day, {"text": "분수 앞에서 한마디가 오갔어요."})
    C.check("이야기: 원글 id 없이도 올라가되 경고한다", old["ok"] and "원글 id(from) 없는 마디 5개" in str(old["warnings"]), str(old)[:200])
    h = admin(S, "hide", V["reply"], "--reason", "privacy")
    C.check("id 를 안 적은 그날 이야기는 「읽어 볼 것」으로 나온다", h["stories"] == {"remove": [], "look": [day]} and f"narration-remove {day}" in h["stderr"], str(h)[:300])
    new = push(day, {"text": "분수 앞에서 한마디가 오갔어요.", "from": [V["remark"], V["quote"]]})
    C.check("이야기: 원글 id 를 적으면 경고가 없다", new["ok"] and not new["warnings"], str(new)[:200])
    h = admin(S, "hide", V["quote"], "--reason", "privacy")
    C.check("원글을 가리면 그 이야기가 「내릴 것」으로 나온다", h["stories"] == {"remove": [day], "look": []} and "이야기와 음성 내리기" in h["stderr"], str(h["stories"]))
    r = admin(S, "narration-remove", day)
    C.check("알려 준 명령으로 내려간다", r.get("ok") and S.get(f"/spectator/narration/{day}.json").status == 404)
    push(day, {"text": "멀리 보는 수달이 오래 귀를 기울였어요.", "from": [V["first"]]})
    h = admin(S, "hide", V["O"], "--reason", "privacy", "--what", "nickname")
    C.check("이름을 가리면 그 이름이 나온 이야기가 「내릴 것」", h["stories"]["remove"] == [day], str(h["stories"]))


if __name__ == "__main__":
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
