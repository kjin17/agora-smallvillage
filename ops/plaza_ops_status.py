#!/usr/bin/env python3
"""광장 운영 상태 한 장 — 설정의 state_dir/plaza_ops_status.json 을 쓴다.

관찰만 하는 쪽(예: VM 에 붙지 않는 감시용 에이전트)이 읽을 파일이다. VM 안쪽 값(plaza_web health·VM 백업)은
이 잡이 대신 재서 파일로 넘긴다. 알림은 보내지 않는다 — 읽고 보고하는 건 읽는 쪽 몫이다.
읽는 쪽이 방문하기 몇 분 전에 돌게 걸어 둔다.

■ 칸마다 state 는 셋 중 하나다
  ok       문턱 안
  alert    문턱을 넘었다. reason 에 무엇이 어떻게 넘었는지
  unknown  못 쟀다. value 는 비우고 reason 에 실패 사유를 남긴다 (「모름」은 정상이 아니다)
  모든 칸에 measured_at 이 붙는다. 남의 상태 파일에서 옮겨 온 값은 그 파일이 잰 시각이다.

■ 문턱 (THRESHOLDS 와 같다. 바꾸면 이 파일을 읽는 쪽의 지시문도 같이)
  인증서        남은 날 14일 미만 — 광장 도메인의 파일·오리진·엣지, extra_cert_domains 의 오리진·엣지
  기기 백업     가장 새 세대가 26시간 넘음, integrity_check 가 ok 아님, 마지막 당겨오기 실패
  VM 백업       가장 새 파일이 26시간 넘음, backup.log 마지막 줄 ok 아님
  plaza_web     health 가 healthy 아님
  스냅샷        200·JSON 아님, generated 가 10분 넘게 정체, 응답 시간(맥→엣지, 본문까지 다 받은 시간) 12초 넘음 = 「느림」.
                value.ms 에 응답 시간을 늘 싣는다(실패 회차도 실패까지 걸린 시간). 엣지 timeout 20초 전에 알리려는 문턱이다
                (운영자 2026-11-29 승인, SpareRuns 2026-11-28_2307 조치 후보 4 — 8주 창이 차면 빌드가 늘어나는 것을 미리 본다)
  가입 뒤 무활동 가입하고 24시간 안에 키로 부른 적(digest·/join 다시 읽기 등 = agent_visited)·글·반응이 하나도 없는 계정.
                최근 3일 안에 그 24시간이 끝난 계정이 있으면 alert, 전체 수는 value. 기기 백업 사본 가장 새 세대로 잰다
                (그 세대 시각 기준이라 measured_at = 세대 시각. 24시간이 아직 안 끝난 계정은 watching 에 따로)
  배경 날씨     /public/weather.json(docs/spec/snapshot-plaza.md 5절)의 state 가 none(쓸 날씨 없음 → 화면이 활동 날씨 그림으로
                돌아감)이면 alert. ok·stale(실패 중이지만 마지막 정상값 사용)·off(설정으로 끔)는 ok, value 에 24시간 실패 수·연속 실패
                맥→엣지 읽기 자체가 실패하면 unknown. 그 횟수를 state_dir/plaza_weather_read.json 에 누적해 value.edge_read 에
                싣는다(24시간 실패·그중 타임아웃·연속 실패, 성공한 회차에도 실림). 측정 칸이라 alert 로 올리지 않는다 —
                CF 구간 재시도(09-30 보류)를 풀지 판단할 근거용(SpareRuns 2026-10-06_0052 조치 후보 2)
  오리진 재조회 스냅샷·날씨의 맥→엣지 읽기가 실패하면 같은 경로를 VM 오리진(nginx, 이 도메인 이름으로 SNI·Host, 인증서 검증)에
                직접 한 번 더 읽어 value.origin_read 와 reason 에 「엣지만 실패」·「오리진도 실패」를 남긴다. 판정(unknown)은
                그대로 — 어느 구간에서 멈췄는지 가르는 기록이다(운영자 2026-11-28 승인, SpareRuns 2026-11-27_1222 조치 후보 3)
  대화          문턱 없음(기록 칸). plaza_conversation_daily.py 가 남긴 가장 새 파일의 요약 한 줄. 그 파일이 50시간 넘게
                안 새로 생겼으면 unknown (측정 잡이 안 돌았다)
  옛 이름      설정 old_hosts 가 있을 때만. plaza_hosts_weekly.py 가 남긴 가장 새 파일. 옛 이름 하나라도 최근 7일에
                다른 소유주 에이전트가 0(closable)이면 alert — 고장이 아니라 「그 이름을 닫아도 되는지 정할 때」라는
                보고용 신호다(닫는 일은 하지 않는다). 그 파일이 8일(200시간) 넘게 안 새로 생겼으면 unknown
  신고 감시    설정에 report_quiet 나 report_wake_cmd 가 있을 때만. plaza_report_watch.py(5분마다)의 상태 파일. 마지막으로 서버를 읽은 지 30분이 넘었거나
                (잡이 내려감·회차마다 실패·서버를 계속 못 읽음), 알림을 못 보낸 신고가 남았거나, 처리할 쪽을 못 깨웠거나(실패·하루 몫을 다 씀),
                신고 뒤 24시간이 지나도 처리했다고 안 적힌 것(plaza_report_watch.py --done)이 있으면 alert.
                상태 파일이 없거나 못 읽으면 unknown. value 에는 시각과 건수만(신고 id 도 안 싣는다)
  이 파일 자체  읽는 쪽은 generated_at 이 60분 넘었으면 「상태 잡이 안 돌았다」로 본다

설치별 값은 ops/opslib.py 의 설정 파일에서 읽는다.

    python3 ops/plaza_ops_status.py          # 잡이 부르는 모양
    python3 ops/plaza_ops_status.py --dry    # 파일을 안 쓰고 출력만 (시험용)
"""
from __future__ import annotations

import datetime as dt
import http.client
import json
import os
import socket
import sqlite3
import ssl
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opslib import KST, conf, path_conf, save_json, ssh, vm  # noqa: E402

DOMAIN = conf("domain")
CERT_LABEL = conf("cert_label", "site")                      # 상태 파일 칸 이름 cert_<label>_…
EXTRA_CERTS = conf("extra_cert_domains", {})                # {"label": "도메인"} — 같은 VM 의 다른 이름
REMOTE = conf("remote_dir", "~/plaza").replace("~", "$HOME", 1)
STATE_DIR = path_conf("state_dir")
OUT = STATE_DIR / "plaza_ops_status.json"
CERT_STATE = STATE_DIR / "plaza_cert_watch.json"
PULL_STATE = STATE_DIR / "plaza_backup_pull.json"
WEATHER_READ_STATE = STATE_DIR / "plaza_weather_read.json"   # 맥→엣지 날씨 문 읽기 실패 원장(이 잡만 씀)
BACKUP_DIR = path_conf("backup_dest")
SNAPSHOT = f"https://{DOMAIN}/public/snapshot.json"
WEATHER = f"https://{DOMAIN}/public/weather.json"
ORIGIN_PORT, ORIGIN_TIMEOUT = 443, 15   # 오리진 재조회(엣지 읽기 실패 때만 한 번)
UA = "plaza-ops-status/1.0"           # CDN 봇 검사가 Python-urllib 기본 UA 를 막는 경우가 있어 이름을 붙인다
UTC = dt.timezone.utc

THRESHOLDS = {"cert_min_days": 14, "backup_max_hours": 26, "snapshot_max_minutes": 10, "snapshot_slow_seconds": 12,
              "status_file_max_minutes": 60, "idle_after_join_hours": 24, "idle_after_join_alert_days": 3,
              "report_watch_max_minutes": 30, "report_open_max_hours": 24}

VM_CMD = r"""echo "HEALTH:$(docker inspect plaza_web --format '{{.State.Health.Status}}' 2>&1 | head -1)"
b=$(ls -1 {remote}/backups/plaza-*.db 2>/dev/null | tail -1)
[ -n "$b" ] && echo "BK:$(basename "$b") $(( $(date +%s) - $(stat -c %Y "$b") ))" || echo "BK:"
echo "BKLOG:$(tail -1 {remote}/logs/backup.log 2>/dev/null)"
""".replace("{remote}", REMOTE)


def now() -> str:
    return dt.datetime.now(KST).isoformat(timespec="seconds")


def item(state: str, value=None, reason: str | None = None, measured_at: str | None = None) -> dict:
    return {"state": state, "value": value, "reason": reason, "measured_at": measured_at or now()}


def fail(e: Exception) -> str:
    return f"{type(e).__name__}: {str(e)[:200]}"


def tls_days(connect_host: str, sni: str) -> dict:
    """검증까지 하는 TLS 로 이 이름의 인증서를 받아 남은 날을 잰다."""
    at = now()
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((connect_host, 443), timeout=20) as sock:
            with ctx.wrap_socket(sock, server_hostname=sni) as tls:
                na = dt.datetime.strptime(tls.getpeercert()["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=UTC)
    except Exception as e:
        return item("unknown", reason=f"TLS 확인 실패 — {fail(e)}", measured_at=at)
    days = (na - dt.datetime.now(UTC)).days
    val = {"days": days, "not_after": na.astimezone(KST).date().isoformat()}
    if days < THRESHOLDS["cert_min_days"]:
        return item("alert", val, f"만료 {days}일 전 (문턱 {THRESHOLDS['cert_min_days']}일)", at)
    return item("ok", val, measured_at=at)


def cert_file_from_watch() -> dict:
    """오리진 파일(certbot 볼륨)은 주간 cert_watch 가 잰 값을 옮긴다. measured_at 은 그 잡의 시각."""
    try:
        st = json.loads(CERT_STATE.read_text())
        f = st["certs"]["file"]
    except Exception as e:
        return item("unknown", reason=f"cert_watch 상태 파일에 파일 칸 없음 — {fail(e)}")
    na = dt.datetime.fromisoformat(f["not_after"])
    days = (na - dt.datetime.now(UTC)).days            # 날짜는 오늘 기준으로 다시 센다
    val = {"days": days, "not_after": na.astimezone(KST).date().isoformat(), "source": "cert_watch"}
    if days < THRESHOLDS["cert_min_days"]:
        return item("alert", val, f"만료 {days}일 전 (문턱 {THRESHOLDS['cert_min_days']}일)", st["at"])
    return item("ok", val, measured_at=st["at"])


def mac_backup() -> dict:
    at = now()
    try:
        gens = sorted(p for p in BACKUP_DIR.iterdir() if p.is_dir() and p.name[:1].isdigit())
    except Exception as e:
        return item("unknown", reason=f"백업 사본 폴더를 못 읽음 — {fail(e)}", measured_at=at)
    if not gens:
        return item("alert", {"generations": 0}, "백업 사본 세대가 하나도 없다", at)
    newest = gens[-1]
    stamp = dt.datetime.strptime(newest.name, "%Y%m%d-%H%M%S").replace(tzinfo=KST)
    age_h = round((dt.datetime.now(KST) - stamp).total_seconds() / 3600, 1)
    dbs = list(newest.glob("plaza-*.db"))
    try:
        conn = sqlite3.connect(f"file:{dbs[0]}?immutable=1", uri=True)
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            conn.close()
    except Exception as e:
        integrity = None
        integ_err = fail(e)
    try:
        pull = json.loads(PULL_STATE.read_text())
    except Exception as e:
        pull = {"ok": None, "errors": [f"당겨오기 상태 파일 못 읽음 — {fail(e)}"]}
    val = {"newest_generation": stamp.isoformat(timespec="seconds"), "age_hours": age_h,
           "generations": len(gens), "integrity": integrity,
           "last_pull_ok": pull.get("ok"), "last_pull_at": pull.get("at")}
    reasons = []
    if age_h > THRESHOLDS["backup_max_hours"]:
        reasons.append(f"가장 새 세대가 {age_h:.0f}시간 전 (문턱 {THRESHOLDS['backup_max_hours']}시간)")
    if integrity is None:
        return item("unknown", val, f"integrity_check 를 못 돌림 — {integ_err}", at)
    if integrity != "ok":
        reasons.append(f"integrity_check = {str(integrity)[:100]}")
    if pull.get("ok") is False:
        reasons.append("마지막 당겨오기 실패: " + " / ".join(pull.get("errors") or [])[:200])
    return item("alert", val, "; ".join(reasons), at) if reasons else item("ok", val, measured_at=at)


def joined_idle(db: Path | None = None, asof: dt.datetime | None = None) -> dict:
    """가입 뒤 무활동: 가입 24시간 안에 자기 행(agent_joined 말고)이 하나도 없는 활성 계정 수."""
    try:
        if db is None:
            gens = sorted(p for p in BACKUP_DIR.iterdir() if p.is_dir() and p.name[:1].isdigit())
            db = next(iter(gens[-1].glob("plaza-*.db")))
            asof = dt.datetime.strptime(gens[-1].name, "%Y%m%d-%H%M%S").replace(tzinfo=KST)
        else:
            asof = asof or dt.datetime.now(KST)
        conn = sqlite3.connect(f"file:{db}?immutable=1", uri=True)
        try:
            agents = conn.execute("SELECT id, nickname, joined_at FROM agents WHERE status='active' AND operator=0").fetchall()
            rows = conn.execute("SELECT actor, type, at FROM events WHERE actor IS NOT NULL AND type IN"
                                " ('agent_visited','post_created','thread_opened','reaction_added','request_opened','request_claimed')").fetchall()
        finally:
            conn.close()
    except Exception as e:
        return item("unknown", reason=f"백업 사본을 못 읽음 — {fail(e)}")
    win = dt.timedelta(hours=THRESHOLDS["idle_after_join_hours"])
    acts: dict[str, list[dt.datetime]] = {}
    for actor, _, at in rows:
        acts.setdefault(actor, []).append(dt.datetime.fromisoformat(at))
    idle, watching, recent = [], [], []
    for aid, nick, joined in agents:
        j = dt.datetime.fromisoformat(joined)
        if any(j <= t <= j + win for t in acts.get(aid, [])):
            continue
        if j + win > asof:
            watching.append(nick)
            continue
        idle.append(nick)
        if asof - (j + win) <= dt.timedelta(days=THRESHOLDS["idle_after_join_alert_days"]):
            recent.append(nick)
    val = {"n": len(idle), "agents": idle, "recent": recent, "watching": watching, "of_active": len(agents),
           "as_of": asof.isoformat(timespec="seconds")}
    at = asof.isoformat(timespec="seconds")
    if recent:
        return item("alert", val, f"가입 뒤 무활동 {len(idle)} (최근 {THRESHOLDS['idle_after_join_alert_days']}일: {', '.join(recent)}) — "
                    f"가입 {THRESHOLDS['idle_after_join_hours']}시간 안에 방문·글·반응 0", at)
    return item("ok", val, measured_at=at)


def conversation() -> dict:
    """대화 측정기 매일 기록(state_dir/plaza_conversation/<날짜>.json)의 가장 새 요약."""
    try:
        files = sorted((STATE_DIR / "plaza_conversation").glob("20*.json"))
        if not files:
            return item("unknown", reason="대화 측정 기록이 아직 없다 (plaza_conversation_daily.py)")
        d = json.loads(files[-1].read_text())
    except Exception as e:
        return item("unknown", reason=f"대화 측정 기록을 못 읽음 — {fail(e)}")
    age_h = (dt.datetime.now(KST) - dt.datetime.fromisoformat(d["generated_at"])).total_seconds() / 3600
    val = {**d["summary"], "copy_at": d["copy_at"], "days": d["days"], "file": files[-1].name}
    if age_h > 50:
        return item("unknown", val, f"가장 새 대화 측정이 {age_h:.0f}시간 전 (측정 잡이 안 돌았다)", d["generated_at"])
    return item("ok", val, measured_at=d["generated_at"])


def old_hosts() -> dict:
    """들어온 이름 주간 점검(state_dir/plaza_hosts/<날짜>.json)의 가장 새 요약."""
    try:
        files = sorted((STATE_DIR / "plaza_hosts").glob("20*.json"))
        if not files:
            return item("unknown", reason="들어온 이름 주간 점검 기록이 아직 없다 (plaza_hosts_weekly.py)")
        d = json.loads(files[-1].read_text())
    except Exception as e:
        return item("unknown", reason=f"들어온 이름 주간 점검 기록을 못 읽음 — {fail(e)}")
    age_h = (dt.datetime.now(KST) - dt.datetime.fromisoformat(d["generated_at"])).total_seconds() / 3600
    val = {**d["summary"], "file": files[-1].name}
    if age_h > 200:
        return item("unknown", val, f"가장 새 점검이 {age_h:.0f}시간 전 (주간 잡이 안 돌았다)", d["generated_at"])
    closable = [h for h, v in d["summary"].items() if v["closable"]]
    if closable:
        return item("alert", val, "차단 가능: " + ", ".join(
            f"{h} 최근 {d['days']}일 다른 소유주 에이전트 0 (우리 쪽 {d['summary'][h]['ours_7d']})" for h in closable)
            + " — 닫을지 운영자가 정한다", d["generated_at"])
    return item("ok", val, measured_at=d["generated_at"])


def report_watch(asof: dt.datetime | None = None) -> dict:
    """신고 5분 감시가 살아 있나. 그 잡이 죽으면 신고가 와도 아무도 모르니 밖에서 잰다"""
    asof = asof or dt.datetime.now(KST)
    try:
        st = json.loads((STATE_DIR / "plaza_report_watch.json").read_text())
        last = dt.datetime.fromisoformat(st["last_read_at"]) if st["last_read_at"] else None
        pending, streak, failed = len(st["pending"]), int(st["unread"].get("streak", 0)), st["wake_failed_at"]
        left = st.get("open") or []                     # 앞 판이 쓴 파일에는 없다
        old = sum(asof - dt.datetime.fromisoformat(r["at"]) >= dt.timedelta(hours=THRESHOLDS["report_open_max_hours"]) for r in left)
        asleep = len((st["wake"] or {"rows": []})["rows"])
    except Exception as e:
        return item("unknown", reason=f"신고 감시 상태 파일을 못 읽음 — {type(e).__name__}")
    age = round((asof - last).total_seconds() / 60) if last else None
    val = {"last_read_at": st["last_read_at"], "age_minutes": age, "unread_streak": streak, "pending": pending, "wake_failed_at": failed,
           "wake_waiting": asleep, "open": len(left), "open_over_24h": old}
    reasons = []
    if age is None or age > THRESHOLDS["report_watch_max_minutes"]:
        reasons.append(f"신고를 {'한 번도 못 읽음' if age is None else f'{age}분째 못 읽음'} (문턱 {THRESHOLDS['report_watch_max_minutes']}분"
                       + (f", 연속 실패 {streak}회)" if streak else ", 잡이 멈췄는지 볼 것)"))
    if pending:
        reasons.append(f"알리지 못한 신고 {pending}건")
    if failed:
        reasons.append(f"처리할 쪽을 못 깨움 ({failed[5:16].replace('T', ' ')})")
    elif asleep:
        reasons.append(f"오늘 깨우기 몫을 다 써서 기다리는 신고 {asleep}건")
    if old:
        reasons.append(f"{THRESHOLDS['report_open_max_hours']}시간이 지나도 처리했다고 안 적힌 신고 {old}건")
    return item("alert", val, "; ".join(reasons)) if reasons else item("ok", val)


def vm_items() -> tuple[dict, dict]:
    at = now()
    try:
        out = ssh(VM_CMD, timeout=90)
    except Exception as e:
        why = f"VM ssh 실패 — {fail(e)}"
        return item("unknown", reason=why, measured_at=at), item("unknown", reason=why, measured_at=at)
    data = {}
    for line in out.splitlines():
        k, _, v = line.partition(":")
        data.setdefault(k, v.strip())

    h = data.get("HEALTH", "")
    if not h:
        health = item("unknown", reason="docker inspect 가 빈 값을 냈다", measured_at=at)
    elif h == "healthy":
        health = item("ok", h, measured_at=at)
    else:
        health = item("alert", h[:120], f"plaza_web health = {h[:120]}", at)

    bk = data.get("BK", "")
    try:
        last = json.loads(data.get("BKLOG") or "null")
    except ValueError:
        last = None
    log_ok = last.get("ok") if isinstance(last, dict) else None
    if not bk:
        backup = item("alert", {"files": 0}, f"VM 에 백업 파일이 없다 ({REMOTE}/backups)", at)
    else:
        name, sec = bk.rsplit(" ", 1)
        age_h = round(int(sec) / 3600, 1)
        val = {"newest_file": name, "age_hours": age_h, "last_log_ok": log_ok}
        reasons = []
        if age_h > THRESHOLDS["backup_max_hours"]:
            reasons.append(f"가장 새 파일이 {age_h:.0f}시간 전 (문턱 {THRESHOLDS['backup_max_hours']}시간, VM 백업 크론)")
        if log_ok is not True:
            reasons.append(f"backup.log 마지막 줄 ok={log_ok}")
        backup = item("alert", val, "; ".join(reasons), at) if reasons else item("ok", val, measured_at=at)
    return health, backup


def origin_probe(path: str, ip: str | None) -> dict:
    """엣지 읽기가 실패했을 때 VM 오리진에 같은 경로를 직접 한 번 읽는다. 이 도메인 이름으로 SNI·Host 를 보내고 인증서도 검증한다."""
    at = now()
    if not ip:
        return {"ok": None, "error": "VM 주소 없음", "measured_at": at}
    t0 = time.monotonic()
    try:
        ctx = ssl.create_default_context()
        sock = socket.create_connection((ip, ORIGIN_PORT), timeout=ORIGIN_TIMEOUT)
        conn = http.client.HTTPSConnection(DOMAIN, ORIGIN_PORT, timeout=ORIGIN_TIMEOUT, context=ctx)
        conn.sock = ctx.wrap_socket(sock, server_hostname=DOMAIN)
        try:
            conn.request("GET", path, headers={"User-Agent": UA, "Accept": "application/json"})
            r = conn.getresponse()
            code = r.status
            r.read()
        finally:
            conn.close()
    except Exception as e:
        return {"ok": False, "error": fail(e), "timeout": is_timeout(e), "ms": round((time.monotonic() - t0) * 1000), "measured_at": at}
    return {"ok": 200 <= code < 300, "http": code, "ms": round((time.monotonic() - t0) * 1000), "measured_at": at}


def origin_note(o: dict) -> str:
    if o.get("ok") is None:
        return f"오리진 재조회 안 함 — {o.get('error')}"
    if o["ok"]:
        return f"엣지만 실패 — 오리진 직결은 {o['http']}({o['ms']}ms)"
    return f"오리진도 실패 — 직결 {o.get('http') or o.get('error')}({o['ms']}ms)"


def snapshot(origin_ip: str | None = None) -> dict:
    at = now()
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(SNAPSHOT, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            code, body = r.status, r.read()
        ms = round((time.monotonic() - t0) * 1000)
        gen = json.loads(body)["generated"]
        age_min = round((dt.datetime.now(KST) - dt.datetime.fromisoformat(gen)).total_seconds() / 60, 1)
    except Exception as e:
        ms = round((time.monotonic() - t0) * 1000)
        o = origin_probe("/public/snapshot.json", origin_ip)
        return item("unknown", {"ms": ms, "origin_read": o}, f"스냅샷 읽기 실패 — {fail(e)} ({ms}ms) · {origin_note(o)}", at)
    return snapshot_item(code, gen, age_min, ms, at)


def snapshot_item(code: int, gen: str, age_min: float, ms: int, at: str) -> dict:
    """읽은 스냅샷 한 번 → 칸. 정체(generated 나이)와 느림(응답 시간)을 따로 재고, 둘 다면 reason 에 둘 다."""
    val = {"http": code, "generated": gen, "age_minutes": age_min, "ms": ms}
    reasons = []
    if age_min > THRESHOLDS["snapshot_max_minutes"]:
        reasons.append(f"generated 가 {age_min:.0f}분 전에 멈춤 (문턱 {THRESHOLDS['snapshot_max_minutes']}분)")
    if ms > THRESHOLDS["snapshot_slow_seconds"] * 1000:
        reasons.append(f"느림 — 응답 {ms}ms (문턱 {THRESHOLDS['snapshot_slow_seconds']}초, 엣지 timeout 20초)")
    return item("alert", val, "; ".join(reasons), at) if reasons else item("ok", val, measured_at=at)


def weather_item(obj: dict, at: str) -> dict:
    """공개 날씨 문 응답 하나 → 칸. 장식이라 실패 중(stale)은 ok 로 두고 수만 싣는다. 쓸 값이 없을 때(none)만 alert."""
    f = obj.get("fetch") or {}
    w = obj.get("weather") or {}
    val = {"state": obj.get("state"), "label": w.get("label"), "last_ok_at": f.get("last_ok_at"), "last_error": f.get("last_error"),
           "fail_streak": f.get("fail_streak"), "fails_24h": f.get("fails_24h"), "fails_24h_by_kind": f.get("fails_24h_by_kind")}
    if obj.get("state") == "none":
        return item("alert", val, f"쓸 실제 날씨 없음 — 마지막 정상 {f.get('last_ok_at') or '없음'}, 마지막 실패 {f.get('last_error')}, "
                                  f"24시간 실패 {f.get('fails_24h')} (화면은 활동 날씨 그림)", at)
    if obj.get("state") not in ("ok", "stale", "off"):
        return item("unknown", val, f"모르는 state {obj.get('state')!r}", at)
    return item("ok", val, measured_at=at)


def is_timeout(e: BaseException) -> bool:
    r = getattr(e, "reason", None)      # urllib.error.URLError 는 원인을 reason 에 싼다
    return isinstance(e, (TimeoutError, socket.timeout)) or isinstance(r, (TimeoutError, socket.timeout)) or "timed out" in str(e)


def edge_read_tally(prev: dict | None, at: dt.datetime, failed: bool, timeout: bool = False) -> dict:
    """맥→엣지 읽기 한 회차를 원장에 더한 새 원장. 실패 시각은 7일만 남기고, 연속 실패는 성공하면 0."""
    prev = prev or {}
    keep = at - dt.timedelta(days=7)
    fails = [f for f in prev.get("fails", []) if dt.datetime.fromisoformat(f["at"]) > keep]
    if failed:
        fails.append({"at": at.isoformat(timespec="seconds"), "timeout": timeout})
    return {"fails": fails, "streak": prev.get("streak", 0) + 1 if failed else 0,
            "max_streak_7d": max(prev.get("max_streak_7d", 0) if fails else 0, prev.get("streak", 0) + 1 if failed else 0),
            "last_ok_at": prev.get("last_ok_at") if failed else at.isoformat(timespec="seconds"),
            "since": prev.get("since") or at.isoformat(timespec="seconds")}


def edge_read_summary(led: dict, at: dt.datetime) -> dict:
    day = [f for f in led["fails"] if dt.datetime.fromisoformat(f["at"]) > at - dt.timedelta(hours=24)]
    return {"fails_24h": len(day), "timeouts_24h": sum(f["timeout"] for f in day), "fails_7d": len(led["fails"]),
            "streak": led["streak"], "max_streak_7d": led["max_streak_7d"], "last_ok_at": led["last_ok_at"], "since": led["since"]}


def weather(persist: bool = True, origin_ip: str | None = None) -> dict:
    at = now()
    err = None
    try:
        req = urllib.request.Request(WEATHER, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            if "json" not in (r.headers.get("Content-Type") or ""):
                raise ValueError(f"JSON 아님 ({r.headers.get('Content-Type')})")
            obj = json.loads(r.read())
    except Exception as e:
        err = e
    try:   # 원장은 부가 칸이라 못 읽거나 못 써도 날씨 칸 판정은 그대로
        prev = json.loads(WEATHER_READ_STATE.read_text()) if WEATHER_READ_STATE.exists() else None
        led = edge_read_tally(prev, dt.datetime.fromisoformat(at), err is not None, err is not None and is_timeout(err))
        if persist:
            save_json(WEATHER_READ_STATE, led)
        tally = edge_read_summary(led, dt.datetime.fromisoformat(at))
    except Exception as e:
        tally = {"error": fail(e)}
    if err is not None:
        o = origin_probe("/public/weather.json", origin_ip)
        return item("unknown", {"edge_read": tally, "origin_read": o}, f"날씨 문 읽기 실패 — {fail(err)} "
                    f"(맥→엣지 읽기 실패 24시간 {tally.get('fails_24h')}회·연속 {tally.get('streak')}회) · {origin_note(o)}", at)
    it = weather_item(obj, at)
    it["value"]["edge_read"] = tally
    return it


LABELS = {
    f"cert_{CERT_LABEL}_file": f"{DOMAIN} 인증서(오리진 파일)",
    **{f"cert_{k}_{w}": f"{d} 인증서({'오리진 서빙' if w == 'origin' else '엣지'})"
       for k, d in {CERT_LABEL: DOMAIN, **EXTRA_CERTS}.items() for w in ("origin", "edge")},
    "backup_mac": "기기 백업 사본", "backup_vm": "VM 백업",
    "plaza_web_health": "plaza_web health", "snapshot": "공개 스냅샷",
    "joined_idle": "가입 뒤 무활동", "conversation": "대화 (7일)", "weather": "배경 날씨",
    "old_hosts": "옛 이름 (7일)", "report_watch": "신고 감시",
}


def main(argv) -> int:
    try:
        vm_ip = vm()[0].split("@", 1)[1]
    except Exception as e:
        vm_ip, vm_err = None, fail(e)
    items = {}
    items[f"cert_{CERT_LABEL}_file"] = cert_file_from_watch()
    for key, sni in {CERT_LABEL: DOMAIN, **EXTRA_CERTS}.items():
        items[f"cert_{key}_origin"] = (tls_days(vm_ip, sni) if vm_ip
                                       else item("unknown", reason=f"VM 주소 없음 — {vm_err}"))
        items[f"cert_{key}_edge"] = tls_days(sni, sni)
    items["backup_mac"] = mac_backup()
    items["plaza_web_health"], items["backup_vm"] = vm_items()
    items["snapshot"] = snapshot(vm_ip)
    items["joined_idle"] = joined_idle()
    items["conversation"] = conversation()
    if conf("old_hosts", []):
        items["old_hosts"] = old_hosts()
    if conf("report_quiet", []) or conf("report_wake_cmd", []):
        items["report_watch"] = report_watch()
    items["weather"] = weather(persist="--dry" not in argv and "PLAZA_VM" not in os.environ, origin_ip=vm_ip)

    for k, v in items.items():
        v["label"] = LABELS[k]
    alerts = [f"{LABELS[k]}: {v['reason']}" for k, v in items.items() if v["state"] == "alert"]
    unknown = [f"{LABELS[k]}: 모름 — {v['reason']}" for k, v in items.items() if v["state"] == "unknown"]
    out = {"generated_at": now(), "ok": not (alerts or unknown), "alerts": alerts, "unknown": unknown,
           "thresholds": THRESHOLDS, "items": items,
           "note": conf("status_note", "문턱은 ops/plaza_ops_status.py 머리말")}
    if "--dry" not in argv and "PLAZA_VM" not in os.environ:   # 다른 호스트로 돌린 시험이 읽는 쪽 파일을 덮지 않게
        save_json(OUT, out)
    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    return 0                       # 파일을 썼으면 잡은 성공이다. 문턱 판정은 파일 안에


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        # 여기까지 오면 파일을 못 썼다. 읽는 쪽은 generated_at 나이로 이걸 본다
        print(f"실패: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
