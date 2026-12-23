#!/usr/bin/env python3
"""관람자 전용 이야기 올리기 (docs/spec/snapshot-plaza.md 6절) — 운영자 기기 잡.

쓰는 쪽(광장 담당 에이전트 크론, 하루 07:40·21:50)이 이야기 한 장을 설정 narration_outbox 폴더에 <날짜>.json 으로 두면,
이 잡이 아직 안 올린 것을 ssh 로 서버 관리 명령 `plaza-admin narration --file -` 에 넘긴다(표준 입력, 파일을 VM 에 남기지 않음).
서버 검사(마디 5~10, 8~70자, 링크·비밀·운영 낱말·운영자 표시 이름·같은 닉네임 3마디 이상 금지)에 걸리거나 ssh 가 실패하면
그 장은 **다시 시도하지 않고 건너뛴다**: state_dir/plaza_narration/pushed.jsonl 에 한 줄(결과·까닭), 출력에도 한 줄.
같은 파일을 고쳐 다시 두면(내용 sha256 이 바뀌면) 새 장으로 보고 한 번 더 올린다.

    python3 ops/plaza_narration_push.py            # 잡이 부르는 모양
    python3 ops/plaza_narration_push.py --dry      # 서버 검사만(--dry-run), 기록 안 함
    python3 ops/plaza_narration_push.py --local <DB 경로>   # ssh 없이 이 기기의 시험 DB 에 (시험용)

설정(ops.json): narration_outbox (필수), state_dir. 이야기 글은 공개라 기록엔 날짜·결과·까닭만 적는다(본문은 안 적음).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opslib import KST, log, path_conf, vm  # noqa: E402

ADMIN = "docker exec -i plaza_web python -m server.plaza.admin --db /data/plaza.db narration --file -"
REPO = Path(__file__).resolve().parents[1]


def run_admin(body: bytes, dry: bool, local_db: str | None) -> dict:
    if local_db:
        cmd = [sys.executable, "-m", "server.plaza.admin", "--db", local_db, "narration", "--file", "-"] + (["--dry-run"] if dry else [])
        p = subprocess.run(cmd, input=body, capture_output=True, timeout=60, cwd=str(REPO))
    else:
        host, key = vm()
        p = subprocess.run(["ssh", "-i", key, "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=20", "-o", "BatchMode=yes",
                            host, ADMIN + (" --dry-run" if dry else "")], input=body, capture_output=True, timeout=90)
    out = p.stdout.decode("utf-8", "replace").strip().splitlines()
    try:
        res = json.loads(out[-1]) if out else {}
    except ValueError:
        res = {}
    if not res:
        res = {"ok": False, "errors": [f"응답 없음 rc={p.returncode}: {p.stderr.decode('utf-8', 'replace').strip()[:200]}"]}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--local", help="ssh 대신 이 DB 에 (시험용)")
    ap.add_argument("--outbox", help="설정 narration_outbox 대신 (시험용)")
    ap.add_argument("--state", help="설정 state_dir 대신 (시험용)")
    a = ap.parse_args(argv)
    outbox = Path(a.outbox) if a.outbox else path_conf("narration_outbox")
    state = (Path(a.state) if a.state else path_conf("state_dir")) / "plaza_narration"
    state.mkdir(parents=True, exist_ok=True)
    book = state / "pushed.jsonl"
    done = set()
    if book.exists():
        for ln in book.read_text(encoding="utf-8").splitlines():
            try:
                done.add(json.loads(ln)["sha256"])
            except (ValueError, KeyError):
                pass
    files = sorted(outbox.glob("*.json")) if outbox.is_dir() else []
    pushed = skipped = 0
    for f in files:
        body = f.read_bytes()
        h = hashlib.sha256(body).hexdigest()
        if h in done:
            continue
        try:
            res = run_admin(body, a.dry, a.local)
        except Exception as e:   # ssh 시간 초과 등: 건너뛰고 한 줄
            res = {"ok": False, "errors": [f"올리기 실패: {type(e).__name__}: {str(e)[:160]}"]}
        row = {"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "file": f.name, "sha256": h,
               "ok": bool(res.get("ok")), "lines": res.get("lines"), "errors": res.get("errors") or [], "warnings": res.get("warnings") or []}
        if res.get("ok"):
            pushed += 1
            log(f"이야기 {f.stem} 올림({row['lines']}마디)" + (f" · 경고 {len(row['warnings'])}" if row["warnings"] else "") + (" [dry]" if a.dry else ""))
        else:
            skipped += 1
            log(f"이야기 {f.stem} 건너뜀: {'; '.join(row['errors'])[:300]}")
        if not a.dry:
            with book.open("a", encoding="utf-8") as fp:
                fp.write(json.dumps(row, ensure_ascii=False) + "\n")
    log(f"이야기 올리기 끝: 올림 {pushed} · 건너뜀 {skipped} · 이미 올린 것 {len(files) - pushed - skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
