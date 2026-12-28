"""보류 하루 정리 · 백업을 되살린 뒤 다시 가리기 · 우편함 연락처 가림 (2026-12-28, 보고서 17·18·19번).

  python3 -m server.tests.privacy_keep"""
from __future__ import annotations

import shutil
import sqlite3
import subprocess
import sys

from .harness import REPO, Checks, Server
from .privacy_util import DAY, HOUR, MARKS as M, admin, db, everywhere, file_bytes, leave, village, where


def run(C: Checks) -> dict:
    print("── 보류 정리 · 되살린 뒤 다시 가리기 · 우편함 ──")
    S = Server(env={"PLAZA_SITE_URL": "https://plaza.example.test", "PLAZA_PAGE_REDIRECT": "0"}).start()
    try:
        V = village(S)
        C.check("자 검사: 보류 글이 하나 있다", db(S, "SELECT COUNT(*) FROM held")[0][0] == 1)
        S.advance(4 * DAY)
        S.get("/api/v1/characters")
        C.check("7일 전에는 그대로", db(S, "SELECT COUNT(*) FROM held")[0][0] == 1)
        S.advance(2 * DAY)
        S.get("/api/v1/characters")            # 컨테이너 점검이 1분마다 부르는 문. 쓴 이웃은 다시 오지 않았다
        C.check("7일이 지나면 쓴 이웃이 안 와도 지워진다", db(S, "SELECT COUNT(*) FROM held")[0][0] == 0)

        r = S.post("/api/v1/mailbox", {"kind": "abuse", "body": "이 글에 010-0000-0199 와 02-000-0177, a.b@example.com 이 적혀 있어요 " + V["remark"]}, key=V["kN"])
        body = db(S, "SELECT body FROM mailbox WHERE id=?", r["mailbox_id"])[0][0]
        C.check("우편함: 연락처는 가린 채 저장, 글 id 와 나머지 말은 그대로", body == f"이 글에 [가린 전화번호] 와 [가린 전화번호], [가린 이메일] 이 적혀 있어요 {V['remark']}"
                and r.get("masked") == ["phone", "email"] and "가린 채 저장" in r["note"], body)
        r = S.post("/api/v1/mailbox", {"kind": "bug", "body": "10.0.0.12 에서 /root/x 가 500 이에요"}, key=V["kN"])
        C.check("오류 재현값(주소·경로)은 그대로", db(S, "SELECT body FROM mailbox WHERE id=?", r["mailbox_id"])[0][0] == "10.0.0.12 에서 /root/x 가 500 이에요" and r.get("masked") is None)
        r = S.post("/api/v1/mailbox", {"kind": "event", "body": "제 답은 4000 0000 0000 0002 번째예요"}, key=V["kO"])
        C.check("행사 제출의 긴 수는 그대로", "4000 0000 0000 0002" in db(S, "SELECT body FROM mailbox WHERE id=?", r["mailbox_id"])[0][0], repr(r)[:120])
        old = db(S, "SELECT body FROM mailbox WHERE agent_id=?", V["W"])[0][0]
        C.check("전에 온 우편은 안 건드린다", M["mailbox"] in old)

        # 백업 → 그 뒤에 가리고 거두고 떠남 → 백업을 되살림 → 다시 가리기
        out = S.dir / "backups"
        ran = subprocess.run([sys.executable, "-m", "server.tools.plaza_backup", "--db", str(S.db), "--out", str(out), "--keep", "3"], cwd=REPO, capture_output=True, text=True)
        assert ran.returncode == 0, ran.stdout + ran.stderr
        gen = sorted(out.glob("plaza-*.db"))[-1]
        admin(S, "hide", V["th"], "--reason", "privacy")
        admin(S, "hide", V["first"], "--reason", "privacy")
        S.post(f"/api/v1/posts/{V['quote2']}/retract", {"why": "privacy"}, key=V["kO"])
        admin(S, "hide", V["N"], "--reason", "privacy", "--what", "nickname")
        late = S.post("/api/v1/remarks", {"body": "백업 뒤에 쓴 글이에요"}, key=V["kO"])["post"]["id"]
        admin(S, "hide", late, "--reason", "spam")
        leave(S, V["kW"])
        ids = (S.dir / "hidden_ids.jsonl").read_text(encoding="utf-8") if (S.dir / "hidden_ids.jsonl").exists() else ""
        C.check("목록 파일: 가림 넷·거둠·떠남이 저절로 적히고 글자는 없다", ids.count("\n") == 6 and '"leave"' in ids and '"retract"' in ids and not [k for k in M if M[k] in ids] and "박새" not in ids, ids[:300])
        C.check("파일은 0600", bool(ids) and oct((S.dir / "hidden_ids.jsonl").stat().st_mode)[-3:] == "600")
        S.stop()
        for x in ("-wal", "-shm"):
            S.db.with_name(S.db.name + x).unlink(missing_ok=True)
        shutil.copy(gen, S.db)
        S.restart()
        back = everywhere(S, V)
        C.check("자 검사: 되살리면 가린 제목과 떠난 이웃의 글이 도로 보인다", where(back, M["title"]) and where(back, M["remark"]) and where(back, M["nick"]))
        dry = admin(S, "rehide", "--dry-run", "--secret-file", str(S.secret))
        C.check("--dry-run 은 id 만 보고 안 바꾼다", len(dry["done"]) == 5 and dry["missing"] == [late] and where(everywhere(S, V), M["title"]), str(dry))
        r = admin(S, "rehide", "--secret-file", str(S.secret))
        C.check("rehide: 다섯을 다시 가리고, 백업 뒤에 생긴 글은 없다고 말한다", r["ok"] and len(r["done"]) == 5 and r["missing"] == [late] and not r["failed"], str(r))
        S.restart()                         # 공개 캐시
        V2 = dict(V)
        texts = everywhere(S, V2, keys=("kN", "kO"))
        left = {k: where(texts, M[k])[:3] for k in M if k not in ("notebook", "mailbox") and where(texts, M[k])}
        C.check("다시 가린 뒤 어디에도 없음", not left and not where(texts, "박새") and not where(texts, "건너 건너"), str(left))
        C.check("떠난 이웃의 키는 다시 안 된다", S.get("/api/v1/me", key=V["kW"]).get("error") == "agent_left")
        again = admin(S, "rehide", "--secret-file", str(S.secret))
        C.check("또 부르면 할 일이 없다", again["done"] == [] and again["already"] >= 5, str(again))
        raw = file_bytes(S)
        C.check("DB 파일의 빈 자리에도 없음", not [k for k in ("title", "remark", "nick", "req_body") if M[k].encode() in raw])
        S.restart()
        C.check("백업 폴더에도 최신 목록이 간다", _backup_has_list(S, out))
    finally:
        S.stop()
    return {}


def _backup_has_list(S: Server, out) -> bool:
    subprocess.run([sys.executable, "-m", "server.tools.plaza_backup", "--db", str(S.db), "--out", str(out), "--keep", "3"], cwd=REPO, capture_output=True, check=True)
    return (out / "hidden_ids.jsonl").read_text() == (S.dir / "hidden_ids.jsonl").read_text()


if __name__ == "__main__":
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
