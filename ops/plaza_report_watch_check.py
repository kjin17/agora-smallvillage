#!/usr/bin/env python3
"""plaza_report_watch.py 검증 — 가짜 DB·가짜 알림으로. 서버에 붙지 않고 아무것도 보내지 않는다.

  1. 서버 안 프로그램을 임시 DB 에 실제로 돌린다: abuse 우편과 공개 신고만, 본문은 한 글자도 안 나온다, DB 가 안 바뀐다
  2. 회차 흐름: 한 번만 알림 · 하루 몫(10·3·4) · 못 읽음은 두 번째부터 한 시간에 한 번 · 조용한 시간 · 상태를 못 쓰면 안 보냄 · 깨우기 실패
  3. plaza_ops_status.py 의 「신고 감시」 칸: 감시가 멈추면 alert
  4. 자 검사: 지키는 줄을 뺀 사본은 떨어져야 한다

    python3 ops/plaza_report_watch_check.py      # 전부 맞으면 exit 0
"""
from __future__ import annotations

import contextlib
import copy
import datetime as dt
import hashlib
import io
import json
import os
import plistlib
import sqlite3
import subprocess
import sys
import tempfile
import types
import urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import opslib  # noqa: E402
import plaza_report_watch as W  # noqa: E402

KST = W.KST
T0 = dt.datetime(2026, 12, 29, 10, 2, tzinfo=KST)                   # 화요일
BODY = "02-000-0199 김가짜 서울 어딘가"                                 # 지어낸 신상. 어디에도 나오면 안 된다
PO, PO2, AG = "po_" + "a" * 16, "po_" + "b" * 16, "ag_" + "c" * 16


def iso(t):
    return t.isoformat(timespec="seconds")


def mail(n, t, ids=(PO,)):
    return {"src": "mail", "id": f"mb_{n:016x}", "at": iso(t), "from": AG, "ids": list(ids)}


def public(n, t):
    return {"src": "public", "id": f"ev_{n:016x}", "at": iso(t), "from": None, "ids": [PO2]}


class World:
    """가짜 서버·텔레그램·깨우기. rows 는 서버에 있는 신고, down 이면 못 읽는다"""

    def __init__(self, mod=W):
        self.W, self.rows, self.down, self.sent, self.woke = mod, [], False, [], []
        self.send_error, self.wake_ok, self.save_ok = None, True, True
        self.paused = []
        self.disk = None

    def round(self, now) -> int:
        def read(since):
            if self.down:
                raise self.W.Unread("시간 초과 60초")
            return {"now": iso(now), "rows": copy.deepcopy([r for r in self.rows if since <= r["at"] <= iso(now)]), "paused": [dict(p) for p in self.paused]}

        def send(text):
            if self.send_error:
                raise self.send_error
            self.sent.append((now, text))

        def save(st):
            if not self.save_ok:
                raise OSError("disk full")
            self.disk = json.dumps(st)

        def wake(text):
            if self.wake_ok:
                self.woke.append(text)
            return self.wake_ok
        with contextlib.redirect_stdout(io.StringIO()):
            with tempfile.TemporaryDirectory() as tmp:              # 회차마다 디스크에서 진짜 load 로 다시 읽는다(모양 검사도 지난다)
                f = Path(tmp) / "st.json"
                if self.disk is not None:
                    f.write_text(self.disk)
                st = self.W.load(f)
            try:
                return self.W.step(st, now, read, send, wake, save)
            except OSError:
                return 1

    def run(self, start, minutes):
        for m in range(0, minutes, 5):
            self.round(start + dt.timedelta(minutes=m))


def flows(mod=W) -> dict:
    """이름 → 맞나. 사본(mod)에도 그대로 돌린다"""
    out = {}
    w = World(mod)
    w.rows = [mail(1, T0 - dt.timedelta(minutes=3)), public(1, T0 - dt.timedelta(minutes=2))]
    w.run(T0, 180)
    out["신고 둘: 한 통, 3시간 동안 다시 안 보냄"] = len(w.sent) == 1 and w.sent[0][1].startswith("🛡️ 광장 신고 2건, 확인할게요") and PO in w.sent[0][1] and PO2 in w.sent[0][1]
    out["깨우기도 한 번, 글 id 가 들어감"] = len(w.woke) == 1 and PO in w.woke[0] and "7.1" in w.woke[0]
    w.rows.append(mail(2, T0 + dt.timedelta(minutes=182)))
    w.run(T0 + dt.timedelta(minutes=185), 5)
    out["뒤에 온 신고는 그 회차에 새 한 통"] = len(w.sent) == 2 and "신고 1건" in w.sent[1][1]

    w = World(mod)
    w.rows = [mail(1, T0 - dt.timedelta(hours=30)), mail(2, T0 - dt.timedelta(hours=2))]
    w.run(T0, 5)
    out["처음 켤 때는 최근 24시간 것만"] = len(w.sent) == 1 and "신고 1건" in w.sent[0][1]

    w = World(mod)
    w.rows = [mail(n, T0 + dt.timedelta(minutes=5 * n)) for n in range(40)]
    w.run(T0, 240)
    day1 = len(w.sent)
    midnight = T0.replace(hour=0, minute=2) + dt.timedelta(days=1)
    w.run(midnight, 60)
    out["몫이 넘쳐도 깨우기는 바로(하루 20번), 다음 날 같은 신고로 또 깨우지 않음"] = len(w.woke) == 21 and sum(t.count("mb_") for t in w.woke) == 40
    out["하루 10통까지, 열째에 그 말이 있고 넘친 30건은 다음 날 한 통"] = day1 == 10 and "여기까지" in w.sent[9][1] and len(w.sent) == 11 and "신고 30건" in w.sent[10][1]

    w = World(mod)
    w.rows = [public(n, T0 + dt.timedelta(minutes=5 * n)) for n in range(30)]
    w.run(T0, 150)
    pub = len(w.sent)
    w.rows.append(mail(1, T0 + dt.timedelta(minutes=151)))
    w.run(T0 + dt.timedelta(minutes=155), 10)
    out["관전자 신고를 쏟아부어도 3통, 이웃 신고는 그 뒤에도 바로 감"] = pub == 3 and len(w.sent) == 4 and "이웃 신고 1 " in w.sent[3][1]

    w = World(mod)                                                  # 못 읽음과 관전자 신고가 먼저 몰린 날
    w.down = True
    w.run(T0, 240)
    w.down, w.rows = False, [public(n, T0 + dt.timedelta(minutes=240 + 5 * n)) for n in range(12)]
    w.run(T0 + dt.timedelta(minutes=240), 60)
    side = len(w.sent)
    w.rows += [mail(n, T0 + dt.timedelta(minutes=300 + 5 * n)) for n in range(6)]
    w.run(T0 + dt.timedelta(minutes=300), 30)
    out["못 읽음·관전자 신고가 몰려도 합해 4통, 이웃 신고 여섯은 그날 다 감"] = side == 4 and len(w.sent) == 10 and all("이웃 신고 1 " in t for _, t in w.sent[4:])

    w = World(mod)
    w.down = True
    w.run(T0, 5)
    first = len(w.sent)
    w.run(T0 + dt.timedelta(minutes=5), 175)
    gaps = [(b[0] - a[0]).total_seconds() / 60 for a, b in zip(w.sent, w.sent[1:])]
    out["못 읽음: 첫 번은 조용, 두 번째부터 한 시간에 한 번"] = first == 0 and len(w.sent) == 3 and all(g >= 58 for g in gaps)
    w.run(T0 + dt.timedelta(minutes=180), 600)
    out["못 읽음은 하루 3통까지"] = len(w.sent) == 3
    w.rows, w.down = [mail(1, T0 + dt.timedelta(minutes=30))], False
    w.run(T0 + dt.timedelta(minutes=780), 10)
    out["다시 읽히면 못 읽은 동안의 신고(12시간 전)를 알림"] = len(w.sent) == 4 and "신고 1건" in w.sent[3][1]

    w = World(mod)
    for n in range(11):                                             # 두 번 끊기고 한 번 붙기를 55분 동안
        w.down = n % 3 != 2
        w.round(T0 + dt.timedelta(minutes=5 * n))
    out["끊겼다 붙었다 해도 한 시간에 한 번"] = len(w.sent) == 1

    w = World(mod)
    w.rows, w.save_ok = [mail(1, T0)], False
    rcs = [w.round(T0 + dt.timedelta(minutes=5 * n)) for n in range(4)]
    out["상태를 못 쓰면 한 통도 안 보내고 1"] = not w.sent and rcs == [1] * 4

    w = World(mod)
    w.rows, w.send_error = [mail(1, T0)], urllib.error.URLError(ConnectionRefusedError())
    w.run(T0, 120)
    out["텔레그램이 끊겨도 깨우기는 한 번 함"] = len(w.woke) == 1
    w.send_error = None
    w.run(T0 + dt.timedelta(minutes=120), 10)
    out["그 뒤 알림이 가도 또 깨우지 않음"] = len(w.woke) == 1
    out["텔레그램이 두 시간 끊겨도 몫을 안 쓰고, 돌아오면 한 통"] = len(w.sent) == 1 and json.loads(w.disk)["sent"] == {"mail": 1}
    w = World(mod)
    w.rows, w.send_error, tries = [mail(1, T0)], TimeoutError(), []
    real = w.round
    w.round = lambda now: tries.append(json.loads(w.disk or "{}").get("sent", {}).get("mail", 0)) or real(now)
    w.run(T0, 120)
    out["갔는지 모르는 실패(시간 초과)는 몫을 써서 하루 10번에서 멈춤"] = max(tries) == 10

    w = World(mod)
    w.rows, w.wake_ok = [mail(1, T0)], False
    w.run(T0, 60)
    out["깨우기가 세 번 안 되면 그 사실을 한 번만 알리고 상태에 적음"] = len(w.sent) == 2 and "처리를 시작하지 못했어요" in w.sent[1][1] and bool(json.loads(w.disk)["wake_failed_at"])
    w.wake_ok = True
    w.rows.append(mail(2, T0 + dt.timedelta(minutes=61)))
    w.run(T0 + dt.timedelta(minutes=65), 5)
    out["다시 깨워지면 그 표시를 지움"] = json.loads(w.disk)["wake_failed_at"] is None

    w = World(mod)                                                  # 개인정보 신고로 서버가 먼저 가려 둔 것
    w.rows, w.paused = [public(1, T0), mail(1, T0)], [{"id": PO2, "at": iso(T0)}]
    w.run(T0, 60)
    out["먼저 가린 글이면 알림에 되살리기·완전히 가리기 두 명령, 가린 글에만"] = len(w.sent) == 1 and f"restore {PO2}\n" in w.sent[0][1] and f"hide {PO2} --reason privacy" in w.sent[0][1] and f"restore {PO}" not in w.sent[0][1]
    w.run(T0 + dt.timedelta(minutes=60), 60 * 22)
    out["하루가 안 지났으면 다시 안 알림"] = len(w.sent) == 1
    w.run(T0 + dt.timedelta(hours=23), 120)
    out["24시간이 지나도 안 골랐으면 한 통 더, 두 명령과 함께"] = len(w.sent) == 2 and "하루가 지났어요" in w.sent[1][1] and f"restore {PO2}" in w.sent[1][1]
    w.run(T0 + dt.timedelta(hours=25), 60 * 24)
    out["그래도 안 고르면 하루에 한 통씩만"] = len(w.sent) == 3
    w.paused = []
    w.run(T0 + dt.timedelta(hours=49), 60 * 25)
    out["고르고 나면 더 안 알리고 표시도 지움"] = len(w.sent) == 3 and json.loads(w.disk)["reminded"] == {}

    w = World(mod)
    w.rows = [public(n, T0 + dt.timedelta(minutes=5 * n)) for n in range(3)]
    w.run(T0, 20)
    late = dict(public(9, T0 + dt.timedelta(minutes=30)), ids=["po_" + "d" * 16])
    w.rows, w.paused, woke = w.rows + [late], [{"id": "po_" + "d" * 16, "at": late["at"]}], len(w.woke)
    w.run(T0 + dt.timedelta(minutes=30), 15)
    out["관전자 몫(3통)이 찬 뒤에도 먼저 가린 글이면 깨우기는 바로"] = len(w.sent) == 3 and len(w.woke) == woke + 1

    w = World(mod)
    old = {k: v for k, v in mod.blank().items() if k != "reminded"}
    w.disk, w.rows = json.dumps({**old, "seen": {mail(1, T0)["id"]: iso(T0)}, "day": f"{T0:%Y-%m-%d}"}), [mail(1, T0)]
    w.run(T0, 10)
    out["앞 판이 쓴 상태 파일을 이어받아 같은 신고를 다시 안 알림"] = not w.sent

    good = json.dumps(mod.blank())
    odd = ["[]", '{"seen": null}', "null", "7", "{", '"x"', good.replace('"seen": {}', '"seen": []'), good.replace('"pending": []', '"pending": [1]'), good.replace('"wakes": 0', '"wakes": "0"'),
           good.replace('"wake": null', '"wake": {"rows": 3, "tries": 0}'), good.replace('"unread": {}', '"unread": {"told": "어제"}'), good.replace('"since": null', '"since": "어제"')]
    fine = []
    for text in odd:
        w = World(mod)
        w.disk, w.rows = text, [mail(1, T0)]
        fine.append(w.round(T0) == 0 and len(w.sent) == 1)
    out[f"상태 파일 모양이 달라도({len(odd)}가지) 새로 시작해 신고를 알림"] = all(fine)
    return out


def make_db(path: Path, paused: bool = True) -> None:
    c = sqlite3.connect(path)
    c.executescript("CREATE TABLE mailbox (id TEXT, agent_id TEXT, kind TEXT, body TEXT, created_at TEXT);"
                    "CREATE TABLE events (seq INTEGER PRIMARY KEY, id TEXT, type TEXT, at TEXT, actor TEXT, subject TEXT, data TEXT);")
    c.executemany("INSERT INTO mailbox VALUES (?,?,?,?,?)", [
        ("mb_" + "1" * 16, AG, "abuse", f"{PO} 에서 물었어요. {BODY} {PO} {PO2}", "2026-12-29T09:59:00+09:00"),
        ("mb_" + "2" * 16, AG, "bug", f"오류 {PO} {BODY}", "2026-12-29T09:59:10+09:00"),
        ("mb_" + "3" * 16, AG, "abuse", f"옛 신고 {BODY}", "2026-12-20T09:59:00+09:00"),
        ("mb_" + "4" * 16, AG, "abuse", BODY, "2026-12-29T09:59:20+09:00")])
    c.executemany("INSERT INTO events (id, type, at, actor, subject, data) VALUES (?,?,?,?,?,?)", [
        ("ev_" + "1" * 16, "public_report_received", "2026-12-29T09:58:00+09:00", None, PO2, '{"reason": "secret"}'),
        ("ev_" + "2" * 16, "post_created", "2026-12-29T09:58:30+09:00", AG, PO, json.dumps({"x": BODY}, ensure_ascii=False))])
    if paused:
        c.execute("CREATE TABLE paused (id TEXT, grp TEXT, owner TEXT, saved TEXT, state TEXT, reports INTEGER, paused_at TEXT, decided_at TEXT)")
        c.executemany("INSERT INTO paused VALUES (?,?,?,?,?,1,?,NULL)", [(PO2, PO2, AG, json.dumps({"body": BODY}, ensure_ascii=False), "held", "2026-12-29T09:58:00+09:00"),
                                                                       (PO, PO, AG, None, "restored", "2026-12-29T09:50:00+09:00")])
    c.commit()
    c.close()


def cut(*edits):
    src = (HERE / "plaza_report_watch.py").read_text(encoding="utf-8")
    for a, b in edits:
        assert src.count(a) == 1, (src.count(a), a)
        src = src.replace(a, b)
    m = types.ModuleType("watch_cut")
    m.__file__ = str(HERE / "plaza_report_watch.py")
    exec(compile(src, "watch_cut.py", "exec"), m.__dict__)
    return m


def main() -> int:
    bad = []

    def check(name, ok, detail=""):
        print(("  [PASS] " if ok else "  [FAIL] ") + name + (f" — {detail}" if detail and not ok else ""))
        if not ok:
            bad.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "plaza.db"
        make_db(db)
        before = hashlib.sha256(db.read_bytes()).hexdigest()
        p = subprocess.run([sys.executable, "-I", "-"], input=W.program("2026-12-29T09:00:00+09:00", str(db)), capture_output=True, timeout=30)
        raw = p.stdout.decode("utf-8")
        got = W.parse(p.stdout)
        check("서버 안 프로그램: 창 안의 abuse 우편 둘과 공개 신고 하나", [r["id"][:4] for r in got["rows"]] == ["mb_1", "mb_4", "ev_1"], raw[:300])
        check("본문에 적힌 글 id 만 차례대로, 겹침 없이. 없으면 빈 목록", [r["ids"] for r in got["rows"]] == [[PO, PO2], [], [PO2]], raw[:300])
        check("본문은 한 낱말도 안 나옴", not any(x in raw or x.encode("unicode_escape").decode() in raw for x in BODY.split() + ["물었어요"]), raw[:300])
        check("잠시 가린 것은 id·시각만, 보는 중인 것만", got["paused"] == [{"id": PO2, "at": "2026-12-29T09:58:00+09:00"}], str(got["paused"]))
        db0 = Path(tmp) / "old.db"
        make_db(db0, paused=False)
        p0 = subprocess.run([sys.executable, "-I", "-"], input=W.program("2026-12-29T09:00:00+09:00", str(db0)), capture_output=True, timeout=30)
        check("그 표가 없는 앞 판 서버도 읽는다", W.parse(p0.stdout)["paused"] == [] and len(W.parse(p0.stdout)["rows"]) == 3)
        check("칸은 다섯뿐(src·id·at·from·ids)", all(set(r) == {"src", "id", "at", "from", "ids"} for r in json.loads(raw)["rows"]))
        check("DB 파일이 그대로", hashlib.sha256(db.read_bytes()).hexdigest() == before)
        wr = W.program("x", str(db)).replace(b"rows = []", b"rows = []\nc.execute(\"DELETE FROM mailbox\")", 1)
        check("같은 연결로는 쓰기가 거부됨", subprocess.run([sys.executable, "-I", "-"], input=wr, capture_output=True, timeout=30).returncode != 0)
    dirty = {"src": "mail", "id": "mb_" + "1" * 16, "at": iso(T0), "from": BODY, "ids": [PO, BODY], "body": BODY}
    check("서버가 다른 것을 섞어 보내도 받은 쪽에서 버림", BODY not in json.dumps(W.clean(dirty), ensure_ascii=False) and W.clean({**dirty, "id": BODY}) is None)
    try:
        W.parse(b"Traceback: secret-host")
        check("모르는 응답은 Unread", False)
    except W.Unread as e:
        check("모르는 응답은 Unread, 받은 글을 안 옮김", "secret-host" not in str(e))

    win = json.loads((HERE / "ops.example.json").read_text())["report_quiet"]
    at = lambda s: W.quiet(dt.datetime.fromisoformat(s + "+09:00"), win)  # noqa: E731
    check("조용한 시간: 월 01:45~02:00, 날마다 03:40~03:55", at("2026-12-28T01:47:00") and at("2026-12-28T02:00:30") and at("2026-12-30T03:47:00"))
    check("조용한 시간 밖: 월 01:42·02:02, 화 01:47, 03:57", not any(map(at, ("2026-12-28T01:42:00", "2026-12-28T02:02:00", "2026-12-29T01:47:00", "2026-12-29T03:57:00"))))
    pl = plistlib.loads((HERE / "launchd" / "local.plaza.reportwatch.plist.example").read_bytes())
    check("launchd 예시: 5분마다 달력으로, RunAtLoad 끔, 로그 자리는 채워 넣기", [d["Minute"] for d in pl["StartCalendarInterval"]] == list(range(2, 60, 5))
          and pl["RunAtLoad"] is False and "StartInterval" not in pl and pl["StandardOutPath"].startswith("__LOG_DIR__/"))

    with tempfile.TemporaryDirectory() as tmp:                      # 감시가 멈춘 것은 상태 한 장(plaza_ops_status)이 알린다
        cfg = Path(tmp) / "ops.json"
        cfg.write_text(json.dumps({"domain": "plaza.example.test", "state_dir": tmp, "backup_dest": tmp}))
        os.environ["PLAZA_OPS_CONFIG"] = str(cfg)
        opslib.CONFIG_PATH = cfg
        import plaza_ops_status as S
        S.STATE_DIR, f = Path(tmp), Path(tmp) / "plaza_report_watch.json"
        look = lambda **kw: f.write_text(json.dumps({**W.blank(), "last_read_at": iso(T0), **kw})) and S.report_watch(T0 + dt.timedelta(minutes=16))  # noqa: E731
        check("상태 칸: 파일이 없으면 unknown", S.report_watch()["state"] == "unknown")
        check("상태 칸: 16분 전(조용한 시간이 낀 간격)에 읽었으면 ok", look()["state"] == "ok")
        late = S.report_watch(T0 + dt.timedelta(minutes=31))
        check("상태 칸: 31분째 못 읽으면 alert", late["state"] == "alert" and "31분째" in late["reason"])
        check("상태 칸: 한 번도 못 읽었으면 alert", look(last_read_at=None)["state"] == "alert")
        it = look(pending=[mail(1, T0)], wake_failed_at=iso(T0))
        check("상태 칸: 못 알린 신고·못 깨운 것도 alert, 신고 id 는 안 실음", it["state"] == "alert" and "1건" in it["reason"] and "못 깨움" in it["reason"] and "mb_" not in json.dumps(it))
        f.write_text("[]")
        check("상태 칸: 모양이 다른 파일은 unknown", S.report_watch()["state"] == "unknown")
        check("상태 칸 이름이 있다", S.LABELS["report_watch"] == "신고 감시")

    for name, ok in flows().items():
        check(name, ok)
    cuts = [("보낸 뒤 pending 비우기", [('                st["pending"] = []\n', "")]),
            ("하루 몫", [("SIDE_CAP = 10, 3, 3, 4 ", "SIDE_CAP = 99, 3, 3, 4 ")]),
            ("관전자 신고 몫", [("SIDE_CAP = 10, 3, 3, 4 ", "SIDE_CAP = 10, 10, 3, 10 ")]),
            ("합한 몫", [("SIDE_CAP = 10, 3, 3, 4 ", "SIDE_CAP = 10, 3, 3, 9 ")]),
            ("상태 모양 보기", [("    if not shaped(st):", "    if st is None:")]),
            ("못 보내도 깨우기", [("                wake_first(rows)\n                rc = 1", "                rc = 1")]),
            ("하루 뒤 재알림", [("REMIND = dt.timedelta(hours=24)", "REMIND = dt.timedelta(days=999)")]),
            ("두 명령", [("    out += choices([i", "    choices([i")]),
            ("앞 판 상태 이어받기", [('        st.setdefault("reminded", {}) ', '        pass ')]),
            ("한 시간에 한 번", [("dt.timedelta(minutes=58)", "dt.timedelta(0)")]),
            ("보내기 전에 저장", [('        st["sent"][kind] = st["sent"].get(kind, 0) + 1\n        save(st)\n', '        st["sent"][kind] = st["sent"].get(kind, 0) + 1\n'),
                                ('if k in paused}\n    save(st)\n', 'if k in paused}\n')])]
    for name, edits in cuts:
        try:
            fell = [k for k, ok in flows(cut(*edits)).items() if not ok]
        except Exception as e:                                      # 모양 검사를 빼면 회차가 죽는다(그것도 떨어진 것)
            fell = [type(e).__name__]
        check(f"자 검사: 「{name}」을 뺀 사본은 떨어진다", bool(fell))
    print(f"결과: {'통과' if not bad else '실패 ' + str(len(bad))}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
