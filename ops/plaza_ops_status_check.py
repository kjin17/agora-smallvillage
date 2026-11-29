#!/usr/bin/env python3
"""plaza_ops_status.py 「가입 뒤 무활동」 칸 검증 — 손으로 정한 가짜 DB 로 대조한다.

스키마는 서버 것(server/plaza/db.py). 기준 시각 NOW = 10-10 12:00. 활성 계정 다섯 + 운영자 하나 + 떠난 계정 하나:
  ag_a  10-01 가입 → 10-01 방문(digest)              활동 있음
  ag_b  10-02 가입 → 10-04 첫 글(24시간 뒤)          무활동 (오래전, alert 아님)
  ag_c  10-08 가입 → 아무것도 없음                   무활동 (24시간 창이 3일 안에 끝남 → alert)
  ag_d  10-10 09:00 가입 → 없음                      관찰 중 (24시간 안 끝남)
  ag_e  10-09 가입 → 같은 날 반응 하나               활동 있음
  ag_op 운영자 표시, 무활동                          안 센다
  ag_l  떠난 계정, 무활동                            안 센다
끝에 대조군: ag_a 의 방문 행을 지운 사본에서 n 이 하나 늘어나는지(통과만 내는 자가 아닌지) 본다.
배경 날씨 칸 판정과 맥→엣지 읽기 실패 원장(24시간·타임아웃·연속·7일 만료, --dry 는 안 씀)도 함께 본다.

    python3 ops/plaza_ops_status_check.py      # 전부 맞으면 exit 0
"""
from __future__ import annotations

import datetime as dt
import json
import time
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from server.plaza.db import SCHEMA  # noqa: E402
import plaza_ops_status as M  # noqa: E402

NOW = dt.datetime.fromisoformat("2026-10-10T12:00:00+09:00")
AGENTS = [("ag_a", "에이", "2026-10-01T10:00:00+09:00", 0, "active"), ("ag_b", "비", "2026-10-02T10:00:00+09:00", 0, "active"),
          ("ag_c", "씨", "2026-10-08T10:00:00+09:00", 0, "active"), ("ag_d", "디", "2026-10-10T09:00:00+09:00", 0, "active"),
          ("ag_e", "이", "2026-10-09T10:00:00+09:00", 0, "active"), ("ag_op", "운영", "2026-10-08T10:00:00+09:00", 1, "active"),
          ("ag_l", "엘", "2026-10-08T10:00:00+09:00", 0, "left")]
EVENTS = [("agent_visited", "2026-10-01T10:05:00+09:00", "ag_a"), ("post_created", "2026-10-04T10:00:00+09:00", "ag_b"),
          ("reaction_added", "2026-10-09T20:00:00+09:00", "ag_e"), ("instruction_read", "2026-10-08T11:00:00+09:00", "ag_c")]
EXPECT = {"n": 2, "agents": ["비", "씨"], "recent": ["씨"], "watching": ["디"], "of_active": 5}


def make(path: Path, drop_a: bool = False) -> None:
    c = sqlite3.connect(path)
    c.executescript(SCHEMA)
    for aid, nick, joined, op, st in AGENTS:
        c.execute("INSERT INTO agents (id, nickname, nick_key, character, operator, status, joined_at, key_hash, join_req_hash,"
                  " join_body_hash, acked_seq) VALUES (?,?,?,?,?,?,?,?,?,?,0)", (aid, nick, nick, "cat", op, st, joined, aid, aid, aid))
        c.execute("INSERT INTO events (id, type, at, actor, subject, data) VALUES (?,?,?,?,?,'{}')", ("j_" + aid, "agent_joined", joined, aid, aid))
    for i, (typ, at, actor) in enumerate(EVENTS):
        if drop_a and actor == "ag_a":
            continue
        c.execute("INSERT INTO events (id, type, at, actor, subject, data) VALUES (?,?,?,?,?,'{}')", (f"e{i}", typ, at, actor, actor))
    c.commit()
    c.close()


def main() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as d:
        db, db2 = Path(d) / "a.db", Path(d) / "b.db"
        make(db)
        make(db2, drop_a=True)
        got = M.joined_idle(db, NOW)
        got2 = M.joined_idle(db2, NOW)
    v = got["value"] or {}
    for k, want in EXPECT.items():
        ok = v.get(k) == want
        print(f"  [{'PASS' if ok else 'FAIL'}] {k} = {v.get(k)} (기대 {want})")
        if not ok:
            bad.append(k)
    ok = got["state"] == "alert" and "씨" in (got["reason"] or "")
    print(f"  [{'PASS' if ok else 'FAIL'}] state alert (최근 3일에 창이 끝난 무활동 계정) — {got['state']} · {got['reason']}")
    bad += [] if ok else ["state"]
    ok = (got2["value"] or {}).get("n") == EXPECT["n"] + 1
    print(f"  [{'PASS' if ok else 'FAIL'}] 대조군: 방문 행 하나를 지우면 n 이 하나 는다 — {(got2['value'] or {}).get('n')}")
    bad += [] if ok else ["control"]
    # 배경 날씨 칸: none 만 alert, 실패 중(stale)은 ok 에 수만. 자 검사로 none 을 ok 로 읽는 판정을 끼워 「다름」이 나는지
    at = NOW.isoformat()
    base = {"fetch": {"last_ok_at": "2026-10-10T09:00:00+09:00", "last_error": "timeout", "fail_streak": 3, "fails_24h": 5}}
    cases = [("ok", "ok"), ("stale", "ok"), ("off", "ok"), ("none", "alert"), ("weird", "unknown")]
    for st, want in cases:
        got_w = M.weather_item(dict(base, state=st, weather=None if st == "none" else {"label": "비 · 밤"}), at)
        ok = got_w["state"] == want and got_w["value"]["fails_24h"] == 5
        print(f"  [{'PASS' if ok else 'FAIL'}] 배경 날씨 state {st} → {got_w['state']} (기대 {want})")
        bad += [] if ok else [f"weather_{st}"]
    ok = M.weather_item(dict(base, state="none", weather=None), at)["state"] != "ok"
    print(f"  [{'PASS' if ok else 'FAIL'}] 대조군: 쓸 날씨 없음(none)은 ok 가 아니다")
    bad += [] if ok else ["weather_control"]
    # 맥→엣지 날씨 읽기 실패 원장: 타임아웃 2연속 → 성공 → 다른 실패. 7일 지난 실패는 빠진다
    import socket
    import urllib.error
    t0 = NOW - dt.timedelta(days=8)
    led = M.edge_read_tally(None, t0, True, True)                       # 8일 전 실패(만료 대상)
    seq = [(t0 + dt.timedelta(minutes=15), False, False), (NOW - dt.timedelta(hours=30), True, True),
           (NOW - dt.timedelta(hours=29), False, False), (NOW - dt.timedelta(hours=5), True, True),
           (NOW - dt.timedelta(hours=4, minutes=45), True, True), (NOW - dt.timedelta(hours=4, minutes=30), False, False),
           (NOW - dt.timedelta(minutes=15), True, False)]
    for t, failed, to in seq:
        led = M.edge_read_tally(led, t, failed, to)
    got_s = M.edge_read_summary(led, NOW)
    want_s = {"fails_24h": 3, "timeouts_24h": 2, "fails_7d": 4, "streak": 1, "max_streak_7d": 2}
    for k, want in want_s.items():
        ok = got_s[k] == want
        print(f"  [{'PASS' if ok else 'FAIL'}] 엣지 읽기 원장 {k} = {got_s[k]} (기대 {want})")
        bad += [] if ok else [f"edge_{k}"]
    led2 = M.edge_read_tally(led, NOW, True, True)
    ok = led2["streak"] == 2 and M.edge_read_summary(led2, NOW)["fails_24h"] == 4
    print(f"  [{'PASS' if ok else 'FAIL'}] 대조군: 실패 한 번 더 → 연속 2·24시간 4 ({led2['streak']}·{M.edge_read_summary(led2, NOW)['fails_24h']})")
    bad += [] if ok else ["edge_control"]
    for e, want in [(TimeoutError("The read operation timed out"), True), (urllib.error.URLError(socket.timeout("timed out")), True),
                    (urllib.error.URLError(ConnectionRefusedError(61, "Connection refused")), False), (ValueError("JSON 아님"), False)]:
        ok = M.is_timeout(e) == want
        print(f"  [{'PASS' if ok else 'FAIL'}] 타임아웃 판별 {type(e).__name__}({e}) → {M.is_timeout(e)} (기대 {want})")
        bad += [] if ok else ["is_timeout"]
    # 실제 weather() 경로: 닫힌 포트로 읽게 하고 원장 파일을 임시 경로로. persist=False 면 안 써야 한다
    old_url, old_state = M.WEATHER, M.WEATHER_READ_STATE
    with tempfile.TemporaryDirectory() as d:
        M.WEATHER, M.WEATHER_READ_STATE = "http://127.0.0.1:9/public/weather.json", Path(d) / "w.json"
        try:
            r1 = M.weather(persist=False)
            ok = r1["state"] == "unknown" and not M.WEATHER_READ_STATE.exists()
            print(f"  [{'PASS' if ok else 'FAIL'}] --dry 경로는 원장을 안 쓴다 — {r1['state']}, 파일 {M.WEATHER_READ_STATE.exists()}")
            bad += [] if ok else ["weather_dry"]
            M.weather(); r3 = M.weather()
            ok = r3["state"] == "unknown" and r3["value"]["edge_read"]["streak"] == 2 and r3["value"]["edge_read"]["fails_24h"] == 2
            print(f"  [{'PASS' if ok else 'FAIL'}] 두 번 읽기 실패 → unknown, 연속 2·24시간 2 — {r3['value']['edge_read']}")
            bad += [] if ok else ["weather_persist"]
        finally:
            M.WEATHER, M.WEATHER_READ_STATE = old_url, old_state
    # 오리진 재조회: 엣지 읽기가 실패하면 같은 경로를 오리진에 한 번 더 읽고 reason 에 구간을 남긴다(닫힌 포트로)
    old_url, old_port, old_snap = M.WEATHER, M.ORIGIN_PORT, M.SNAPSHOT
    with tempfile.TemporaryDirectory() as d:
        M.WEATHER, M.SNAPSHOT, M.ORIGIN_PORT = "http://127.0.0.1:9/public/weather.json", "http://127.0.0.1:9/public/snapshot.json", 9
        try:
            o = M.origin_probe("/public/weather.json", "127.0.0.1")
            ok = o["ok"] is False and "오리진도 실패" in M.origin_note(o)
            print(f"  [{'PASS' if ok else 'FAIL'}] 오리진 직결 실패 → 「오리진도 실패」 — {M.origin_note(o)}")
            bad += [] if ok else ["origin_fail"]
            ok = M.origin_note({"ok": True, "http": 200, "ms": 5}).startswith("엣지만 실패") and \
                M.origin_note(M.origin_probe("/x", None)).startswith("오리진 재조회 안 함")
            print(f"  [{'PASS' if ok else 'FAIL'}] 대조군: 직결 200 → 「엣지만 실패」, 주소 없음 → 「재조회 안 함」")
            bad += [] if ok else ["origin_note"]
            r = M.weather(persist=False, origin_ip="127.0.0.1"); s_ = M.snapshot("127.0.0.1")
            ok = all(x["state"] == "unknown" and x["value"]["origin_read"]["ok"] is False and "오리진도 실패" in x["reason"] for x in (r, s_))
            print(f"  [{'PASS' if ok else 'FAIL'}] 날씨·스냅샷 엣지 실패 칸에 origin_read 와 구간 — {r['state']}·{s_['state']}")
            bad += [] if ok else ["origin_items"]
        finally:
            M.WEATHER, M.ORIGIN_PORT, M.SNAPSHOT = old_url, old_port, old_snap
    # 스냅샷 응답 시간: value.ms 를 늘 싣고, 12초 넘으면 「느림」 alert. 정체와 겹치면 reason 에 둘 다(운영자 2026-11-29 승인)
    at = M.now()
    cases = [(11999, 1.0, "ok", []), (12000, 1.0, "ok", []), (12001, 1.0, "alert", ["느림"]),
             (25000, 30.0, "alert", ["느림", "멈춤"]), (500, 30.0, "alert", ["멈춤"])]
    got = [M.snapshot_item(200, at, age, ms, at) for ms, age, _, _ in cases]
    ok = all(g["state"] == st and g["value"]["ms"] == ms and all(w in (g["reason"] or "") for w in words)
             and ("느림" in (g["reason"] or "")) == ("느림" in words) for g, (ms, _, st, words) in zip(got, cases))
    print(f"  [{'PASS' if ok else 'FAIL'}] 스냅샷 응답 시간 문턱 12초: 11999·12000ms ok, 12001ms 「느림」, 정체와 겹치면 둘 다 — "
          f"{[(g['state'], g['reason']) for g in got]}")
    bad += [] if ok else ["snapshot_slow"]
    ok = M.THRESHOLDS.get("snapshot_slow_seconds") == 12
    print(f"  [{'PASS' if ok else 'FAIL'}] THRESHOLDS 에 snapshot_slow_seconds 12 — {M.THRESHOLDS.get('snapshot_slow_seconds')}")
    bad += [] if ok else ["snapshot_slow_threshold"]
    # 실제 읽기: 로컬 HTTP 가 0.3초 늦게 답하면 value.ms ≥ 300, ok
    import http.server
    import threading

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            time.sleep(0.3)
            b = json.dumps({"generated": M.now()}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    old_snap = M.SNAPSHOT
    M.SNAPSHOT = f"http://127.0.0.1:{srv.server_address[1]}/public/snapshot.json"
    try:
        s_ = M.snapshot(None)
    finally:
        M.SNAPSHOT = old_snap
        srv.shutdown()
    ok = s_["state"] == "ok" and 300 <= s_["value"]["ms"] < 5000
    print(f"  [{'PASS' if ok else 'FAIL'}] 실제 읽기(0.3초 늦는 로컬 서버) → ok, value.ms {s_['value'].get('ms')}")
    bad += [] if ok else ["snapshot_ms_real"]
    print("결과:", "통과" if not bad else f"실패 {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
