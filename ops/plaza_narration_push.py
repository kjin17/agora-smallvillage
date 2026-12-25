#!/usr/bin/env python3
"""관람자 전용 이야기 올리기 (docs/spec/snapshot-plaza.md 6절) — 운영자 기기 잡.

쓰는 쪽(광장 담당 에이전트 크론, 하루 07:40·21:50)이 이야기 한 장을 설정 narration_outbox 폴더에 <날짜>.json 으로 두면,
이 잡이 아직 안 올린 것을 ssh 로 서버 관리 명령 `plaza-admin narration --file -` 에 넘긴다(표준 입력, 파일을 VM 에 남기지 않음).
  - 서버가 **내용을 거절**(마디 5~10, 8~70자, 링크·비밀·운영 낱말·운영자 표시 이름·같은 닉네임 3마디 이상 금지)하면
    그 장은 다시 시도하지 않는다. 같은 파일을 고쳐 다시 두면(내용 sha256 이 바뀌면) 새 장으로 보고 한 번 더 올린다.
  - **서버까지 못 갔으면**(접속 실패·시간 초과·검사 결과가 안 옴) 「이미 한 것」으로 치지 않고 다음 회차에 다시 올린다(기록 줄에 retry: true).
둘 다 state_dir/plaza_narration/pushed.jsonl 과 출력에 한 줄(결과·까닭)을 남기고, 이번 회차에 하나라도 실패했으면 종료 코드 1 이다.
까닭 글에서 서버 주소·계정·키 경로·이 기기의 경로는 가린다. 기록 파일에 못 읽는 줄이 있으면 그 줄만 건너뛴다.

    python3 ops/plaza_narration_push.py            # 잡이 부르는 모양
    python3 ops/plaza_narration_push.py --dry      # 서버 검사만(--dry-run), 기록 안 함
    python3 ops/plaza_narration_push.py --local <DB 경로>   # ssh 없이 이 기기의 시험 DB 에 (시험용)

글을 다 올린 뒤에 그 글을 읽은 음성을 만들어 올린다(plaza_voice.py, 설정 voice_key_file 이 있을 때만). 음성은 무엇으로 실패해도
글 올리기와 종료 코드에 닿지 않는다. --dry 나 시험용 폴더(--outbox)로 돌 때는 음성을 만들지 않는다(--voice 를 줘야 만든다).

설정(ops.json): narration_outbox (필수), state_dir. 이야기 글은 공개라 기록엔 날짜·결과·까닭만 적는다(본문은 안 적음).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opslib import KST, log, path_conf, vm  # noqa: E402

ADMIN = "docker exec -i plaza_web python -m server.plaza.admin --db /data/plaza.db {what} --file -"
REPO = Path(__file__).resolve().parents[1]


class Unreached(Exception):
    """서버 검사까지 못 갔다(다음 회차에 다시). 글은 이미 가린 것"""


def redact(text: str, *secrets: str) -> str:
    """기록에 남길 글에서 접속 정보를 뺀다: 받은 값 그대로와 그 조각(user@host 의 host·계정, 키 파일 이름), IP, 파일 경로"""
    parts = {p for s in secrets if s for p in (s, s.split("@")[-1])}
    for p in sorted(parts, key=len, reverse=True):
        text = text.replace(p, "<가림>")
    # 계정·키 이름만 따로 나오는 글(「deploy: Permission denied」)도. 짧은 이름이 다른 낱말 속에서 지워지지 않게 낱말째로만
    for w in {p for s in secrets if s for p in (s.split("@")[0] if "@" in s else "", Path(s).name)} - {""}:
        text = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(w)}(?![A-Za-z0-9_])", "<가림>", text)
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b|\b(?:[0-9a-fA-F]{0,4}:){3,7}[0-9a-fA-F]{0,4}", "<주소>", text)
    text = re.sub(r"[\w.+-]+@[\w.-]+", "<주소>", text)
    return re.sub(r"(?<![\w<])~?/(?:[^\s'\":,)\]/]+/)*[^\s'\":,)\]]+", "<경로>", text)


def run_admin(body: bytes, dry: bool, local_db: str | None, what: str = "narration") -> dict:
    """서버 검사 결과 {ok, lines, errors, warnings}. 거기까지 못 가면 Unreached"""
    host = key = ""
    limit = 60 if local_db else 90
    try:
        if local_db:
            cmd = [sys.executable, "-m", "server.plaza.admin", "--db", local_db, what, "--file", "-"] + (["--dry-run"] if dry else [])
        else:
            host, key = vm()
            cmd = ["ssh", "-i", key, "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=20", "-o", "BatchMode=yes",
                   host, ADMIN.format(what=what) + (" --dry-run" if dry else "")]
        p = subprocess.run(cmd, input=body, capture_output=True, timeout=limit, cwd=str(REPO) if local_db else None)
    except subprocess.TimeoutExpired:   # 이 예외의 글에는 명령 전체(주소·키 경로)가 들어 있다
        raise Unreached(f"시간 초과 {limit}초")
    except Exception as e:
        raise Unreached(f"{type(e).__name__}: {redact(str(e), host, key)[:160]}")
    out = p.stdout.decode("utf-8", "replace").strip().splitlines()
    try:
        res = json.loads(out[-1]) if out else None
    except ValueError:
        res = None
    if not isinstance(res, dict) or "ok" not in res:
        raise Unreached(f"응답 없음 rc={p.returncode}: {redact(p.stderr.decode('utf-8', 'replace').strip(), host, key)[-200:]}")
    return res


def read_done(book: Path, ok_only: bool = False) -> set:
    """이미 끝난 장의 sha256(ok_only = 서버가 받은 것만). 못 읽는 줄(깨진 글자·반쯤 쓴 줄·모양이 다른 값)은 그 줄만 건너뛴다: 한 줄 때문에 잡이 매번 죽지 않게"""
    done = set()
    for ln in book.read_bytes().splitlines() if book.exists() else []:
        try:
            r = json.loads(ln)
        except ValueError:   # 깨진 UTF-8(UnicodeDecodeError)도 ValueError 다
            continue
        if isinstance(r, dict) and isinstance(r.get("sha256"), str) and not r.get("retry") and (r.get("ok") or not ok_only):
            done.add(r["sha256"])
    return done


def add_row(book: Path, row: dict) -> None:
    """한 줄 덧붙인다. 앞 회차가 줄 끝을 못 쓰고 멈췄으면 새 줄부터(반쯤 쓴 줄에 붙으면 이 기록도 못 읽는다)"""
    with book.open("ab+") as fp:
        if fp.tell():
            fp.seek(-1, 2)
            if fp.read(1) != b"\n":
                fp.write(b"\n")
        fp.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--local", help="ssh 대신 이 DB 에 (시험용)")
    ap.add_argument("--outbox", help="설정 narration_outbox 대신 (시험용)")
    ap.add_argument("--state", help="설정 state_dir 대신 (시험용)")
    ap.add_argument("--voice", action="store_true", help="--outbox 로 돌 때도 음성을 만든다 (시험용)")
    a = ap.parse_args(argv)
    outbox = Path(a.outbox) if a.outbox else path_conf("narration_outbox")
    state = (Path(a.state) if a.state else path_conf("state_dir")) / "plaza_narration"
    state.mkdir(parents=True, exist_ok=True)
    book = state / "pushed.jsonl"
    done = read_done(book)
    files = sorted(outbox.glob("*.json")) if outbox.is_dir() else []
    pushed = refused = missed = 0
    for f in files:
        body = f.read_bytes()
        h = hashlib.sha256(body).hexdigest()
        if h in done:
            continue
        retry = False
        try:
            res = run_admin(body, a.dry, a.local)
        except Unreached as e:
            retry, res = True, {"ok": False, "errors": [f"서버까지 못 감: {e}"]}
        row = {"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "file": f.name, "sha256": h,
               "ok": bool(res.get("ok")), "lines": res.get("lines"), "errors": res.get("errors") or [], "warnings": res.get("warnings") or []}
        if res.get("ok"):
            pushed += 1
            log(f"이야기 {f.stem} 올림({row['lines']}마디)" + (f" · 경고 {len(row['warnings'])}" if row["warnings"] else "") + (" [dry]" if a.dry else ""))
        elif retry:
            row["retry"] = True
            missed += 1
            log(f"🔴 이야기 {f.stem} 못 올림(다음 회차에 다시): {'; '.join(row['errors'])[:300]}")
        else:
            refused += 1
            log(f"🔴 이야기 {f.stem} 거절됨(고쳐 두기 전엔 다시 안 올림): {'; '.join(row['errors'])[:300]}")
        if not a.dry:
            add_row(book, row)
    log(f"이야기 올리기 끝: 올림 {pushed} · 거절 {refused} · 못 올림 {missed} · 이미 본 것 {len(files) - pushed - refused - missed}")
    if not a.dry and (a.voice or not a.outbox):
        voices(files, book, state, a.local)
    return 1 if refused or missed else 0


def voices(files: list, book: Path, state: Path, local_db: str | None) -> None:
    """음성은 덤이다: 여기서 나는 어떤 예외도 밖으로 안 나간다"""
    try:
        import plaza_voice as V
        ok = read_done(book, ok_only=True)
        V.make_voices([f for f in files if hashlib.sha256(f.read_bytes()).hexdigest() in ok], state,
                      lambda what, body: run_admin(body, False, local_db, what), add_row)
    except Exception as e:
        log(f"🔴 음성 단계가 멈춤(글은 그대로): {str(e)[:160] if type(e).__name__ == 'VoiceError' else type(e).__name__}")


if __name__ == "__main__":
    sys.exit(main())
