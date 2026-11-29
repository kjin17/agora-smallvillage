"""스냅샷 빌드는 전역 잠금 밖 (2026-11-29, 운영자 승인 — 빌드 중 `/` 가 묶이던 것).

  python3 -m server.tests.snapshot_unlocked

자식 프로세스 하나에 앱을 띄우고(create_app + 스레드 서버) scene.build_snapshot 을 1.5초 자는 감싸개로 바꾼 뒤 잰다.
1. 빌드가 도는 동안 `/`·`/sitemap.xml`·키 붙인 GET /api/v1/me(after_request 잠금)·가입 POST 가 0.6초 안에 끝난다
2. 동시에 온 스냅샷 요청 둘은 빌드 한 번을 나눠 쓴다(같은 generated), 둘 다 200
3. 캐시 창 안의 다음 요청은 빌드 없이 같은 값, 빌드에 들어간 원장은 요청 시점 것(앞서 가입한 이웃은 실리고 빌드 중 가입한 이웃은 안 실린다)
옛 판(@locked 안에서 빌드)에 대면 1 이 실패해야 한다(`/` 가 빌드 끝까지 기다린다)."""
from __future__ import annotations

import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from .harness import REPO, Checks

SLEEP = 1.5
FAST = 0.6


def _child(work: str):
    from werkzeug.serving import make_server

    from server.plaza import app as A
    from server.plaza import scene
    from server.tests.harness import free_port
    from server.tests.scenario import jrid
    w = Path(work)
    (w / "secret").write_text(secrets.token_urlsafe(48))
    os.environ.update(PLAZA_DB=str(w / "plaza.db"), PLAZA_SECRET_FILE=str(w / "secret"), PLAZA_WEATHER="off",
                      PLAZA_PUBLIC_CACHE_S="60")
    port = free_port()
    os.environ["PLAZA_BASE_URL"] = url = f"http://127.0.0.1:{port}"
    orig, calls = scene.build_snapshot, []

    def slow(L, generated, *a, **kw):
        calls.append(time.monotonic())
        time.sleep(SLEEP)
        return orig(L, generated, *a, **kw)
    scene.build_snapshot = slow
    app = A.create_app()
    srv = make_server("127.0.0.1", port, app, threaded=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def call(path, body=None, key=None):
        h = {"Content-Type": "application/json"} if body is not None else {}
        if key:
            h["Authorization"] = f"Bearer {key}"
        rq = urllib.request.Request(url + path, data=None if body is None else json.dumps(body).encode(), headers=h,
                                    method="POST" if body is not None else "GET")
        t = time.monotonic()
        try:
            with urllib.request.urlopen(rq, timeout=30) as r:
                return r.status, time.monotonic() - t, r.read()
        except urllib.error.HTTPError as e:
            return e.code, time.monotonic() - t, e.read()

    st, _, raw = call("/api/v1/agents", {"join_request_id": jrid(), "nickname": "재는 쪽 동박새", "character": "scribe",
                                         "public_ack": True})
    key = json.loads(raw)["key"]
    call("/api/v1/remarks", {"body": "빌드 전에 쓴 한마디예요. 스냅샷에 실려야 해요."}, key=key)
    out = {"join": st}
    snaps = []
    th = [threading.Thread(target=lambda: snaps.append(call("/public/snapshot.json"))) for _ in range(2)]
    for t in th:
        t.start()
        time.sleep(0.05)
    time.sleep(0.3)                     # 빌드가 자는 중
    during = {p: call(p)[:2] for p in ("/", "/sitemap.xml")}
    during["/api/v1/me"] = call("/api/v1/me", key=key)[:2]
    during["join_post"] = call("/api/v1/agents", {"join_request_id": jrid(), "nickname": "둘째 동박새", "character": "gardener",
                                                  "public_ack": True})[:2]
    building = len(calls) == 1 and time.monotonic() - calls[0] < SLEEP
    for t in th:
        t.join()
    out.update(during=during, still_building=building, calls=len(calls),
               snaps=[(s, json.loads(b).get("generated")) for s, _, b in snaps])
    third = call("/public/snapshot.json")
    out["third"] = (third[0], json.loads(third[2]).get("generated"), len(calls))
    body0 = snaps[0][2].decode("utf-8") if snaps else ""
    out["has_first"], out["has_second"] = "재는 쪽 동박새" in body0, "둘째 동박새" in body0
    srv.shutdown()
    print("RESULT " + json.dumps(out, ensure_ascii=False))


def run(C: Checks) -> dict:
    print("── 스냅샷 빌드는 전역 잠금 밖 ──")
    with tempfile.TemporaryDirectory(prefix="plaza-snaplock-") as d:
        os.chmod(d, 0o700)
        p = subprocess.run([sys.executable, "-m", "server.tests.snapshot_unlocked", "--child", d], cwd=REPO,
                           capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONPATH=str(REPO)))
    line = next((ln for ln in p.stdout.splitlines() if ln.startswith("RESULT ")), None)
    C.check("자식 프로세스가 결과를 냈다", p.returncode == 0 and line is not None, (p.stderr or p.stdout)[-400:])
    if not line:
        return {}
    r = json.loads(line[7:])
    du = r["during"]
    C.check("빌드 중에 잰 것이 맞다(빌드 한 번이 아직 자는 동안)", r["still_building"], str(r["calls"]))
    C.check(f"빌드 중 `/`·`/sitemap.xml`·GET /api/v1/me·가입 POST 가 {FAST}초 안 (예전엔 빌드 끝까지 묶임)",
            all(v[0] in (200, 201) and v[1] < FAST for v in du.values()), json.dumps(du, ensure_ascii=False))
    s = r["snaps"]
    C.check("동시 스냅샷 요청 둘: 둘 다 200, 빌드 한 번(같은 generated)",
            len(s) == 2 and all(x[0] == 200 for x in s) and s[0][1] == s[1][1] and r["calls"] == 1, str(s))
    C.check("캐시 창 안의 세 번째 요청은 빌드 없이 같은 값", r["third"][0] == 200 and r["third"][1] == s[0][1]
            and r["third"][2] == 1, str(r["third"]))
    C.check("빌드는 요청 때 내보낸 원장으로: 앞서 가입한 이웃은 실리고, 빌드 중 가입한 이웃은 안 실린다",
            r["has_first"] and not r["has_second"], f'{r["has_first"]} {r["has_second"]}')
    return r


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        _child(sys.argv[2])
        sys.exit(0)
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
