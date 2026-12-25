"""관람자 전용 소리 판정 (docs/spec/snapshot-plaza.md 7절): 「이야기 듣기」(AI 음성)·「배경 음악」.

  python3 -m server.tests.sound.check [--only server|job|screen|real] [--capture <폴더>] [--real <이야기.json> <voice 묶음> <music 묶음>]

서버: 짝 해시가 지금 글과 같은 것만 받고·싣고·낸다, 크기·형식·길이·마디 시각·이름, 글이 바뀌면 앞 음성 삭제, 60일 정리, Range, noindex.
잡: 가짜 합성 서버와 시험 DB 로 진짜 올리기 잡을 돌린다. 글이 먼저 올라가고, 음성이 무엇으로 실패해도 글·종료 코드는 그대로, 같은 글은 안 만듦,
    남은 양·글자 상한, 올리기만 실패하면 다시 만들지 않음, 키가 출력·기록 어디에도 없음.
화면: 누르기 전 소리 요청 0·소리 0, 재생·멈춤·이어서 듣기, 읽는 마디가 띠에, 다른 판·다른 날짜면 안 틀음, 음악은 듣는 동안 작게·탭 가리면 멈춤, 크기·자판·이름.
real: 리포 밖의 진짜 m4a 를 진짜 크롬(AAC)으로. 파일은 인자로 받는다.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from ..harness import REPO, Server
from ..stage3_check import DET_FLAGS, KST, serve, until
from ..stroll_narrator import check as K
from . import fix

KEY = "fake-voice-key-for-tests-0123456789"


def text_key(texts):
    """정답 쪽 셈(서버·잡·화면 코드를 쓰지 않는다)"""
    import hashlib
    return hashlib.sha256("\n".join(texts).encode()).hexdigest()[:16]


def admin(db, clock, *args, stdin: bytes = b"") -> tuple[int, dict]:
    p = subprocess.run([sys.executable, "-B", "-m", "server.plaza.admin", "--db", str(db), *args], cwd=REPO, input=stdin, capture_output=True,
                       env=dict(os.environ, PYTHONPATH=str(REPO), PLAZA_CLOCK_FILE=str(clock)))
    try:
        return p.returncode, json.loads(p.stdout.decode().strip().splitlines()[-1])
    except (ValueError, IndexError):
        return p.returncode, {"raw": (p.stdout + p.stderr).decode()[-400:]}


TEXTS = ["달빛 우체부가 아침 일찍 새 글을 올렸어요 📮", "모래 시계공은 분수 앞에서 한마디를 남겼어요", "점심 무렵 이웃 둘이 동의를 주고받았어요", "오후에는 카페에서 이야기가 길게 이어졌어요", "밤이 되자 광장이 조용해졌어요"]
MARKS = [0, 3, 6.5, 10, 14]


# ───────────────────────── 서버 ─────────────────────────
def server_checks(C) -> None:
    G = "소리 (서버)"
    S = Server().start()
    try:
        ad = lambda *a, stdin=b"": admin(S.db, S.clock, *a, stdin=stdin)   # noqa: E731
        now = dt.datetime.now(KST)
        day = (now - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        box = S.dir / "sound"
        files = lambda: sorted(p.name for p in box.iterdir()) if box.exists() else []   # noqa: E731

        def story(about, texts, edition="day"):
            return ad("narration", "--file", "-", stdin=json.dumps(K.narr_file(about, texts, edition, now.isoformat()), ensure_ascii=False).encode())
        r = S.get("/spectator/sound/index.json")
        C.check(G, "아무것도 없으면 빈 목록 200", r.status == 200 and r.json["voices"] == {} and r.json["music"] is None, r)
        assert story(day, TEXTS, "evening")[0] == 0
        key = text_key(TEXTS)
        good = fix.m4a()
        head = {"about": day, "key": key, "marks": MARKS}
        put = lambda h=head, b=good, *a: ad("voice", "--file", "-", *a, stdin=fix.envelope(h, b))   # noqa: E731
        bads = {
            "다른 글의 해시": put({**head, "key": text_key(TEXTS[:-1] + ["다른 글"])}),
            "이야기가 없는 날": put({**head, "about": "2026-01-01"}),
            "경로 글자가 든 날짜": put({**head, "about": "../../etc"}),
            "경로 글자가 든 해시": put({**head, "key": "../" + key[3:]}),
            "대문자 해시": put({**head, "key": key.upper() if key.upper() != key else "A" * 16}),
            "모르는 칸": put({**head, "name": "x"}),
            "마디 수가 다름": put({**head, "marks": MARKS[:-1]}),
            "마디 시각이 뒤집힘": put({**head, "marks": [0, 6, 3, 10, 14]}),
            "마디 시각이 길이 밖": put({**head, "marks": [0, 3, 6, 10, 21]}),
            "마디 시각이 글자": put({**head, "marks": [0, 3, "6", 10, 14]}),
            "마디 시각이 NaN": put({**head, "marks": [0, 3, float("nan"), 10, 14]}),
            "빈 소리": put(head, b""),
            "4MB 넘음": put(head, fix.m4a(size=4 * 1024 * 1024)),
            "mp3": put(head, b"ID3\x04" + bytes(5000)),
            "HTML": put(head, b"<html><script>1</script></html>" * 50),
            "영상 트랙": put(head, fix.m4a(handler=b"vide", codec=b"avc1")),
            "트랙 둘": put(head, fix.m4a(tracks=2)),
            "소리 트랙인데 다른 코덱": put(head, fix.m4a(codec=b"alac")),
            "끝이 잘림": put(head, good[:-10]),
            "뒤에 다른 것이 붙음": put(head, good + b"<script>"),
            "모르는 상자": put(head, fix.m4a(extra=fix.box(b"uuid", b"x" * 20))),
            "1초": put({**head, "marks": [0, .1, .2, .3, .4]}, fix.m4a(secs=1)),
            "10분": put(head, fix.m4a(secs=600)),
            "첫 줄이 JSON 이 아님": ad("voice", "--file", "-", stdin=b"\x00\x01" * 3000),
            "빈 입력": ad("voice", "--file", "-", stdin=b""),
        }
        C.check(G, f"나쁜 음성 {len(bads)}가지를 예외로 죽지 않고 까닭과 함께 거절, 남긴 파일 0", all(rc == 1 and r.get("errors") for rc, r in bads.values()) and not files(),
                {k: v for k, v in bads.items() if v[0] != 1 or not v[1].get("errors")} or [v[1]["errors"][0][:40] for v in bads.values()][:4])
        dry = put(head, good, "--dry-run")
        C.check(G, "--dry-run 은 저장하지 않는다", dry[0] == 0 and not files(), dry)
        ok = put()
        idx = S.get("/spectator/sound/index.json")
        name = f"{day}-{key}"
        C.check(G, "좋은 음성: 이름 = <날짜>-<글 해시>, 목록에 마디 시각과 함께", ok[0] == 0 and files() == [f"{name}.json", f"{name}.m4a"]
                and idx.json["voices"] == {day: {"key": key, "file": f"{name}.m4a", "secs": 20.0, "marks": MARKS}}, idx)
        a = S.get(f"/spectator/sound/{name}.m4a")
        part = S.get(f"/spectator/sound/{name}.m4a", headers={"Range": "bytes=100-199"})
        C.check(G, "소리를 audio/mp4 로 그대로, Range 는 206(Safari), noindex, 캐시 한 시간", a.status == 200 and a.raw == good and a.ctype == "audio/mp4" and part.status == 206 and part.raw == good[100:200]
                and a.headers.get("X-Robots-Tag") == "noindex" and idx.headers.get("X-Robots-Tag") == "noindex" and "max-age=3600" in a.headers.get("Cache-Control", ""), (a.status, part.status, dict(a.headers)))
        (box / "secret.m4a").write_bytes(b"x")
        odd = {p: S.get(p).status for p in ("/spectator/sound/secret.m4a", "/spectator/sound/..%2Fplaza.m4a", "/spectator/sound/%2e%2e%2f%2e%2e%2fetc%2fpasswd.m4a", f"/spectator/sound/{name}.json", f"/spectator/sound/{day}-{'0' * 16}.m4a",
                                            f"/spectator/sound/{name}%00.m4a", f"/spectator/sound/{name}%0a.m4a", "/spectator/sound/", "/spectator/sound/music-0000000000000000.m4a")}
        (box / "secret.m4a").unlink()
        C.check(G, "이름 꼴이 다르거나 경로 글자가 든 주소·없는 소리는 404", set(odd.values()) == {404}, odd)
        C.check(G, "읽기 말고는 안 받는다(POST·PUT·DELETE 405)", all(S.req(m, "/spectator/sound/index.json").status == 405 for m in ("POST", "PUT", "DELETE")), "")
        # 배경 음악
        mus = lambda h, b=None: ad("music", "--file", "-", stdin=fix.envelope(h, b or fix.m4a(secs=45)))   # noqa: E731
        badm = [mus({"loop": [0, 60]}), mus({"loop": [5, 5]}), mus({"loop": 3}), mus({}), mus({"loop": [0, 44], "x": 1}), mus({"loop": [0, 44]}, b"ID3"), mus({"loop": [0, 44]}, fix.m4a(secs=45, size=3 * 1024 * 1024))]
        m1, m2 = mus({"loop": [0.25, 44.25]}), mus({"loop": [0.25, 44.25]}, fix.m4a(secs=45, size=5000))
        im = S.get("/spectator/sound/index.json").json["music"]
        C.check(G, "음악: 나쁜 것 일곱 거절, 새 곡을 올리면 앞 곡은 지움, 목록에 도는 자리", all(r[0] == 1 and r[1].get("errors") for r in badm) and m1[0] == m2[0] == 0 and [f for f in files() if f.startswith("music")] == [f"music-{m2[1]['key']}.json", f"music-{m2[1]['key']}.m4a"]
                and im == {"file": f"music-{m2[1]['key']}.m4a", "loop": [0.25, 44.25]} and S.get(f"/spectator/sound/{im['file']}").status == 200, (badm[0], im))
        # 저녁판 → 아침판
        same = story(day, TEXTS, "day")
        kept = S.get(f"/spectator/sound/{name}.m4a").status
        C.check(G, "같은 글을 다시 올리면(판 이름만 바뀜) 음성은 그대로", same[0] == 0 and kept == 200, (same, kept))
        new = TEXTS[:-1] + ["밤이 되자 벤치에 이웃이 늘었어요"]
        # 앞 음성을 못 지우는 때(칸이 잠김)에도 이야기는 올라가고, 안 맞는 음성은 안 나간다
        os.chmod(box, 0o500)
        try:
            locked = story(day, new)
            gone = (S.get(f"/spectator/sound/{name}.m4a").status, S.get("/spectator/sound/index.json").json["voices"])
        finally:
            os.chmod(box, 0o700)
        C.check(G, "앞 음성을 못 지워도 새 글은 올라가고, 짝이 안 맞는 음성은 목록에서도 주소에서도 안 나간다", locked[0] == 0 and gone == (404, {}), (locked, gone))
        again = story(day, new)
        C.check(G, "글이 바뀌면 앞 글의 음성 파일을 지운다", again[0] == 0 and not [f for f in files() if f.startswith(day)], files())
        late = put()
        C.check(G, "바뀌기 전 글의 음성이 늦게 와도 거절", late[0] == 1 and "글이 다르다" in late[1]["errors"][0], late)
        k2 = text_key(new)
        assert put({**head, "key": k2})[0] == 0
        rm = ad("narration-remove", day)
        C.check(G, "이야기를 내리면 음성도 내려간다", rm[0] == 0 and not [f for f in files() if f.startswith(day)] and S.get(f"/spectator/sound/{day}-{k2}.m4a").status == 404, files())
        # 60일 정리
        old, edge = [(now - dt.timedelta(days=n)).strftime("%Y-%m-%d") for n in (61, 59)]
        for d in (old, edge, day):
            assert story(d, TEXTS)[0] == 0
        for d in (old, edge):
            for ext in ("json", "m4a"):
                (box / f"{d}-{key}.{ext}").write_bytes(b"{}")
        (box / f".{old}-{key}.m4a.part").write_bytes(b"x")
        put()
        C.check(G, "음성을 올릴 때 60일 넘은 음성과 쓰다 만 조각을 지우고, 59일 된 것·음악은 둔다", {f[:10] for f in files() if not f.startswith("music")} == {edge, day} and any(f.startswith("music") for f in files()) and not any(f.endswith(".part") for f in files()), files())
        rm = [ad("sound-remove", x) for x in (day, "music", "music", "../x")]
        C.check(G, "sound-remove: 음성·음악을 따로 내린다, 없는 것·경로 글자는 not_found", [r[0] for r in rm] == [0, 0, 1, 1], rm)
        # 백업에 안 섞인다
        put()
        out = S.dir / "bk"
        p = subprocess.run([sys.executable, "-B", "-m", "server.tools.plaza_backup", "--db", str(S.db), "--out", str(out)], cwd=REPO, capture_output=True, env=dict(os.environ, PYTHONPATH=str(REPO)))
        left = sorted(f.name for f in out.rglob("*"))
        C.check(G, "데이터 백업(plaza_backup)에는 DB 만, 소리가 안 섞인다", p.returncode == 0 and any(f.endswith(".db") for f in left) and not any("sound" in f or day in f or "m4a" in f for f in left), left)
    finally:
        S.stop()


# ───────────────────────── 올리기 잡 ─────────────────────────
class FakeApi:
    """합성 서버 흉내: 남은 양 읽기와 글자 시각이 딸린 합성. mode 로 고장을 고른다"""
    def __init__(self):
        me = self
        me.mode, me.left, me.made, me.asked, me.keys = "ok", 50000, 0, 0, set()

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def out(self, code, obj, cost=None):
                b = json.dumps(obj).encode()
                self.send_response(code)
                if cost:
                    self.send_header("character-cost", str(cost))
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                me.asked += 1
                me.keys.add(self.headers.get("xi-api-key"))
                self.out(200, {} if me.mode == "noquota" else {"character_limit": 58000, "character_count": 58000 - me.left})

            def do_POST(self):
                me.made += 1
                me.keys.add(self.headers.get("xi-api-key"))
                q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                me.text = t = q["text"]
                if me.mode == "401":
                    return self.out(401, {"detail": {"status": "invalid_api_key", "message": f"key {KEY} bad"}})
                if me.mode == "drop":
                    return self.connection.close()
                secs = len(t) * (0.02 if me.mode == "short" else 0.15)
                n = len(t) - (3 if me.mode == "align" else 0)
                self.out(200, {"audio_base64": base64.b64encode(fix.wav([(220, secs)], rate=44100, vol=100 if me.mode == "quiet" else 9000)).decode(),
                               "alignment": {"characters": list(t[:n]), "character_start_times_seconds": [i * secs / len(t) for i in range(n)], "character_end_times_seconds": [(i + 1) * secs / len(t) for i in range(n)]}}, cost=99)
        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"


def job_checks(C, work: Path) -> None:
    G = "소리 (올리기 잡)"
    if sys.platform != "darwin":
        C.check(G, "afconvert 가 없는 기기라 건너뜀(잡은 macOS 에서만 돈다)", True, "건너뜀")
        return
    S, api = Server().start(), FakeApi()
    S.stop()                                       # DB 만 있으면 된다
    d = work / "job"
    shutil.rmtree(d, ignore_errors=True)
    out = d / "out"
    out.mkdir(parents=True)
    (d / "key").write_text(KEY + "\n")
    now = dt.datetime.now(KST)
    today, day, old = [(now - dt.timedelta(days=n)).strftime("%Y-%m-%d") for n in (0, 1, 2)]
    said = []

    def setup(**kw):
        cfg = {"voice_key_file": str(d / "key"), "voice_id": "voice_x", "voice_model": "m", "voice_api": api.url, "telegram_cred_file": str(d / "none.json"), **kw}
        (d / "ops.json").write_text(json.dumps(cfg))

    def write(about, texts):
        (out / f"{about}.json").write_text(json.dumps(K.narr_file(about, texts, written=now.isoformat()), ensure_ascii=False), encoding="utf-8")

    def job(state, *more, mode="ok", left=50000, patch=""):
        """진짜 잡을 돌린다. 알림만 파일로 받는다. (종료 코드, 합성 횟수, 알림들)"""
        api.mode, api.left, n = mode, left, api.made
        (d / "alerts").write_text("")
        code = f"import sys; sys.path.insert(0, 'ops'); import plaza_voice as V, plaza_narration_push as J\nV.send_telegram = lambda t: open({str(d / 'alerts')!r}, 'a').write(t + '\\n')\n{patch}\nsys.exit(J.main(sys.argv[1:]))"
        p = subprocess.run(["/usr/bin/python3" if Path("/usr/bin/python3").exists() else sys.executable, "-B", "-c", code, "--local", str(S.db), "--outbox", str(out), "--state", str(d / state), *more], cwd=REPO,
                           capture_output=True, text=True, env=dict(os.environ, PLAZA_OPS_CONFIG=str(d / "ops.json"), PYTHONPATH=str(REPO)))
        said.append(p.stdout + p.stderr)
        return p.returncode, api.made - n, (d / "alerts").read_text().splitlines()
    sounds = lambda: admin(S.db, S.clock, "sounds")[1].get("voices", {})   # noqa: E731
    narr = lambda: [x["about"] for x in admin(S.db, S.clock, "narrations")[1]["dates"]]   # noqa: E731
    clear = lambda: [admin(S.db, S.clock, "sound-remove", x) for x in (today, day)]   # noqa: E731

    write(day, TEXTS)
    setup(voice_key_file="")
    r0 = job("off", "--voice")
    C.check(G, "설정에 키 파일이 없으면 음성은 꺼져 있고 글만 올라간다", r0 == (0, 0, []) and narr() == [day] and not sounds(), r0)
    setup()
    r1, r2 = job("a", "--dry", "--voice"), job("b")
    C.check(G, "--dry 와 시험용 폴더(--outbox)로 돌 때는 만들지 않는다", r1[1] == r2[1] == 0 and not sounds(), (r1, r2))
    write(old, TEXTS[::-1])
    r = [job("c", "--voice"), job("c", "--voice")]
    v = sounds()
    raw = b"".join(p.read_bytes() for p in (S.dir / "sound").glob("*.m4a"))
    C.check(G, "글을 올린 뒤 음성 하나를 만들어 올리고, 같은 글이면 다음 회차에 안 만든다. 그저께 글은 안 만든다", r == [(0, 1, []), (0, 0, [])] and list(v) == [day] and v[day]["key"] == text_key(TEXTS) and raw[4:8] == b"ftyp", (r, v))
    said_text = api.text.split("\n\n")
    want = [round(max(0, sum(len(x) + 2 for x in said_text[:i]) * 0.15 - 0.1), 2) for i in range(5)]
    C.check(G, "읽는 글에서 그림 글자를 빼고, 마디 시각은 글자 시각에서 센다", "📮" not in api.text and len(said_text) == 5 and all(abs(a - b) < 0.06 for a, b in zip(v[day]["marks"], want)), (said_text[0], v[day]["marks"], want))
    new = TEXTS[:-1] + ["밤이 되자 벤치에 이웃이 늘었어요"]
    write(day, new)
    r = job("c", "--voice")
    C.check(G, "글이 바뀌면(저녁판 → 아침판) 새로 만들고 앞 음성은 없어진다", r == (0, 1, []) and sounds()[day]["key"] == text_key(new) and len(list((S.dir / "sound").glob("*.m4a"))) == 1, (r, sounds()))
    # 실패들: 글은 올라가고 종료 코드 0
    res = {}
    for i, mode in enumerate(("401", "drop", "align", "short", "quiet", "noquota")):
        admin(S.db, S.clock, "narration-remove", day)
        res[mode] = [job(f"f{i}", "--voice", mode=mode) for _ in range(3)] + [narr() == [old, day], day in sounds()]
    C.check(G, "합성이 무엇으로 실패해도 글은 올라가고 종료 코드 0, 알림은 한 번, 만들기는 두 번까지만", all([x[0] for x in v[:3]] == [0, 0, 0] and [len(x[2]) for x in v[:3]] == [1, 0, 0] and v[3] and not v[4] for v in res.values())
            and all([x[1] for x in res[m][:3]] == [1, 1, 0] for m in ("401", "drop", "align", "short", "quiet")) and sum(x[1] for x in res["noquota"][:3]) == 0, res)
    r = [job("low", "--voice", left=9999), job("low", "--voice", left=9999), job("low", "--voice", left=10000)]
    C.check(G, "남은 양이 1만 아래면 만들지 않고 하루 한 번 알린다. 채워지면 만든다", [x[1] for x in r] == [0, 0, 1] and [len(x[2]) for x in r] == [1, 0, 0] and "9,999" in r[0][2][0] and day in sounds(), r)
    clear()
    long = [("가나다라마 " * 12).strip()[:66] + f" {i}" for i in range(10)]
    r = job("cap", "--voice", patch="V.CHARS_MAX = 100")
    r2 = job("cap", "--voice", patch="V.CHARS_MAX = 100")
    C.check(G, "글자 상한(1,000자)을 넘으면 부르지도 않고 한 번 알린다", (r[1], len(r[2]), r2[1], len(r2[2])) == (0, 1, 0, 0) and len("".join(long)) < 1000 and not sounds(), (r, r2))
    # 올리기만 실패: 만들어 둔 것을 다시 올린다
    cut = "import subprocess\nR = J.run_admin\ndef bad(body, dry, db, what='narration'):\n    if what == 'voice': raise J.Unreached('접속 실패')\n    return R(body, dry, db, what)\nJ.run_admin = bad"
    r = [job("up", "--voice", patch=cut), job("up", "--voice")]
    C.check(G, "만들고 올리기만 실패하면 다음 회차엔 만들지 않고 둔 것을 올린다", [x[:2] for x in r] == [(0, 1), (0, 0)] and day in sounds(), r)
    clear()
    r = job("boom", "--voice", patch="def boom(*a): raise MemoryError('x')\nV.make_voices = boom")
    C.check(G, "음성 단계가 통째로 죽어도 종료 코드 0", r[0] == 0, r)
    (d / "key").unlink()
    r = job("nokey", "--voice")
    C.check(G, "키 파일이 없어져도 글은 그대로, 종료 코드 0", r[:2] == (0, 0), r)
    everything = "".join(said) + "".join(p.read_text(encoding="utf-8", errors="replace") for p in d.rglob("*") if p.is_file() and p.suffix in (".jsonl", ".json", "")) + str(list(S.dir.rglob("*")))
    C.check(G, "키는 머리글로만 갔고 출력·기록·만든 파일에 0번, 이 기기 경로도 출력에 0번", api.keys == {KEY} and KEY not in everything and not any(KEY.encode() in p.read_bytes() for p in d.rglob("*") if p.is_file()) and str(Path.home()) not in "".join(said), api.keys == {KEY})
    sys.path.insert(0, str(REPO / "ops"))
    import plaza_voice as V
    from ...plaza import sound
    C.check(G, "글 해시 셈이 잡·서버·정답에서 같다", V.text_key(TEXTS) == sound.text_key(TEXTS) == text_key(TEXTS), "")
    api.srv.shutdown()


# ───────────────────────── 화면 ─────────────────────────
NOW_DAY = "2026-09-26"
STEP = 1.2                                    # 시험 음성의 마디 하나(초)
SOUND = "(() => ({...Plaza.stats().sound, ...{narr: Plaza.stats().narrator}}))()"
UI = """() => { const g = (id) => document.getElementById(id), R = (e) => { const r = e.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height, on: r.width > 0}; };
  const h = g('pzHear'), m = g('pzMusic'), s = g('pzNarrStrip');
  return {hear: {...R(h), label: h.querySelector('.pz-sl').textContent, name: h.getAttribute('aria-label'), icon: h.dataset.icon, small: R(h.querySelector('small')).on ? h.querySelector('small').textContent : null},
    music: {...R(m), label: m.textContent.trim(), lit: m.classList.contains('on'), pressed: m.getAttribute('aria-pressed'), icon: m.dataset.icon}, link: R(g('pzOutLink')), wrap: R(g('pzWrap')), row: R(document.querySelector('.pz-nrow')),
    strip: {...R(s), text: s.querySelector('.pz-nst').textContent, small: s.querySelector('small').textContent, day: s.querySelector('.pz-nday').textContent}, bubble: !!document.querySelector('#pzNarr:not([hidden]) .pz-nbubble.on'),
    live: g('pzSoundLive').textContent, sw: document.documentElement.scrollWidth, vw: innerWidth}; }"""


def sound_site(work: Path, name: str, js_sub=(), narr=None, voices=None, music=True, broken=False) -> Path:
    """이야기꾼 시험의 정적 사본 + spectator/sound/. voices = {날짜: 해시를 셀 글 목록(None 이면 그 이야기 글)}"""
    narr = {NOW_DAY: K.narr_file(NOW_DAY, K.LINES_NOW, "evening"), K.RP_DATE: K.narr_file(K.RP_DATE, K.LINES_RP)} if narr is None else narr
    site = K.make_site(work, name, js_sub=js_sub, narr=narr)
    d = site / "spectator" / "sound"
    d.mkdir(parents=True)
    idx = {"format": "ai-smallvillage/sound", "schema": 1, "voices": {}, "music": None}
    for about, texts in (voices if voices is not None else {NOW_DAY: None, K.RP_DATE: None}).items():
        n = len(narr[about]["lines"])
        key = text_key(texts or [x["text"] for x in narr[about]["lines"]])
        idx["voices"][about] = {"key": key, "file": f"{about}-{key}.wav", "secs": n * STEP, "marks": [round(i * STEP, 2) for i in range(n)]}
        if not broken:
            (d / f"{about}-{key}.wav").write_bytes(fix.wav([(300 + 60 * i, STEP) for i in range(n)]))
    if music:
        idx["music"] = {"file": "music-0123456789abcdef.wav", "loop": [0.25, 2.25]}
        if not broken:
            (d / "music-0123456789abcdef.wav").write_bytes(fix.wav([(200, 2.5)], ch=2))
    (d / "index.json").write_text(json.dumps(idx), encoding="utf-8")
    return site


class View:
    def __init__(self, browser, site, q="/?mode=now&motion=1", vw=1440, vh=900, **kw):
        self.url, self.srv = serve(site)
        self.reqs = []
        self.P = K.Page(browser, self.url + q, K.NOW_WALL, vw=vw, vh=vh, phone=vw <= 700, reqs=self.reqs, **kw)
        self.pg = self.P.pg
        until(self.pg, "Plaza.stats().narrator !== null", tries=80)
        self.pg.wait_for_timeout(400)

    def s(self):
        return self.pg.evaluate(SOUND)

    def ui(self):
        return self.pg.evaluate(UI)

    def files(self):
        return [u.rsplit("/", 1)[1] for u in self.reqs if "/spectator/sound/" in u and not u.endswith("index.json")]

    def wait(self, cond, tries=60):
        return until(self.pg, f"(() => {{ const s = Plaza.stats().sound; return {cond}; }})()", tries=tries)

    def hide(self, on):
        self.pg.evaluate("(v) => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => v}); document.dispatchEvent(new Event('visibilitychange')); }", on)

    def close(self):
        errs = list(self.P.errs)
        self.P.close()
        self.srv.shutdown()
        return errs


def listen(v: View, secs: float) -> list:
    """소리가 읽는 자리와 띠 글을 같은 순간에 뜬다"""
    out = []
    for _ in range(int(secs / 0.1)):
        out.append(v.pg.evaluate("(() => { const s = Plaza.stats().sound, t = document.querySelector('#pzNarrStrip .pz-nst').textContent; return {state: s.state, at: s.at, line: s.line, text: t, hid: document.getElementById('pzNarrStrip').hidden}; })()"))
        if out[-1]["state"] == "idle" and len(out) > 5:
            break
        v.pg.wait_for_timeout(100)
    return out


def sync_bad(w: list, texts: list) -> list:
    """읽는 중 표본에서 띠 글이 그 시각의 마디와 다르거나 띠가 숨은 것. 자리 갱신이 0.25초 간격이라 마디가 바뀐 뒤 0.45초는 앞 마디도 봐준다"""
    bad = []
    for x in w:
        if x["state"] != "playing" or x["at"] is None:
            continue
        i, j = (min(len(texts) - 1, max(0, int(t / STEP))) for t in (x["at"], x["at"] - 0.45))
        if x["hid"] or x["text"] not in (texts[i], texts[j]):
            bad.append((round(x["at"], 2), x["line"], x["text"][:14]))
    return bad


def quiet_bad(v: View) -> list:
    """누르기 전: 소리 파일 요청·재생·소리 장치가 하나라도 있으면"""
    s = v.s()
    return [w for w, bad in {"소리 요청": v.files(), "재생": s["state"] != "idle", "음악": s["music"], "소리 장치": s["ctx"] is not None,
                             "audio 요소": v.pg.evaluate("document.querySelectorAll('audio,video[autoplay]').length")}.items() if bad]


def duck_run(v: View) -> dict:
    """음악 → 이야기 → 이야기 멈춤 → 탭 가림 → 돌아옴 → 다른 보기 → 돌아옴 → 끄기: 때마다 음악 크기·장치 상태"""
    g, out = v.pg, {}

    def put(k, ms=1300):
        g.wait_for_timeout(ms)
        s = v.s()
        out[k] = (round(s["gain"], 2), s["ctx"], s["state"])
    g.click("#pzMusic"); v.wait("s.gain > 0.3"); put("음악")
    g.click("#pzHear"); v.wait("s.state === 'playing'"); put("듣는 중")
    g.click("#pzHear"); put("이야기 멈춤")
    v.hide(True); put("탭 가림", 800)
    v.hide(False); put("돌아옴")
    g.click("#pzHear"); v.wait("s.state === 'playing'")
    g.click("[data-view=roster]"); put("명단", 800)
    g.click("[data-view=plaza]"); put("광장")
    g.click("#pzMusic"); put("끔", 800)
    return out


DUCK = {"음악": (0.5, "running", "idle"), "듣는 중": (0.1, "running", "playing"), "이야기 멈춤": (0.5, "running", "paused"), "탭 가림": (0.0, "suspended", "paused"), "돌아옴": (0.5, "running", "paused"),
        "명단": (0.0, "suspended", "paused"), "광장": (0.5, "running", "paused"), "끔": (0.0, "suspended", "paused")}


def duck_bad(got: dict) -> dict:
    return {k: (got[k], w) for k, w in DUCK.items() if abs(got[k][0] - w[0]) > 0.03 or got[k][1:] != w[1:]}


def pair_state(browser, site, q="/?mode=now&motion=1") -> tuple:
    v = View(browser, site, q)
    x = (v.ui()["hear"]["on"], v.s()["voice"])
    v.close()
    return x


def screen_checks(C, browser, work: Path, cap: Path | None) -> None:
    G, GM = "소리 (화면)", "소리 (자 검사)"
    errs = []
    site = sound_site(work, "snd")
    v = View(browser, site)
    v.P.run(30000)
    bad, u = quiet_bad(v), v.ui()
    C.check(G, "누르기 전 30초: 소리 파일 요청 0·재생 0·소리 장치 없음(목록만 읽음), 단추 둘과 「AI 음성」이 보임", not bad and u["hear"]["on"] and u["music"]["on"] and u["hear"]["small"] == "AI 음성" and any(r.endswith("sound/index.json") for r in v.reqs), bad or u["hear"])
    v.pg.click("#pzHear")
    ok = v.wait("s.state === 'playing'")
    v.pg.wait_for_timeout(300)
    u = v.ui()
    w = listen(v, 12)
    n = len(K.LINES_NOW)
    lines = list(dict.fromkeys(x["line"] for x in w if x["state"] == "playing"))
    bad = sync_bad(w, K.LINES_NOW)
    C.check(G, "「이야기 듣기」: 그 음성만 불러 틀고, 단추는 「이야기 멈춤」, 띠에 「AI 음성으로 읽는 중」, 무대 말풍선은 접음", ok and v.files() == [f"{NOW_DAY}-{text_key(K.LINES_NOW)}.wav"] * len(v.files()) and v.files() and u["hear"]["label"] == "이야기 멈춤" and u["hear"]["icon"] == "stop"
            and u["strip"]["small"].startswith("AI 음성으로 읽는 중 · 1/7") and not u["bubble"], (v.files(), u["hear"]["label"], u["strip"]["small"]))
    C.check(G, "읽는 마디가 처음부터 끝까지 차례로 띠에 보인다(소리 자리와 0.45초 안)", not bad and lines == list(range(n)), bad[:3] or lines)
    v.P.run(1500)
    u = v.ui()
    C.check(G, "다 읽으면 「이야기 듣기」로 돌아오고 띠도 평소 이야기로", v.s()["state"] == "idle" and u["hear"]["label"] == "이야기 듣기" and "AI 음성" not in u["strip"]["small"], u["strip"])
    # 멈춤·이어서 듣기
    v.pg.click("#pzHear"); v.wait("s.at > 3 && s.state === 'playing'"); v.pg.click("#pzHear"); v.pg.wait_for_timeout(200)
    a = v.s(); v.pg.wait_for_timeout(700); b = v.s(); u = v.ui()
    v.pg.click("#pzHear"); v.wait("s.state === 'playing'"); c = v.s()
    C.check(G, "멈추면 그 자리에 서고 「이어서 듣기」, 다시 누르면 그 자리부터", a["state"] == "paused" and a["at"] == b["at"] > 3 and u["hear"]["label"] == "이어서 듣기" and a["at"] <= c["at"] < a["at"] + 0.6, (a["at"], b["at"], c["at"], u["hear"]["label"]))
    # 듣는 중에 다른 날로
    v.pg.evaluate(f"Plaza.replay({{date: '{K.RP_DATE}', speed: 1}})")
    v.wait(f"s.voice && s.voice.startsWith('{K.RP_DATE}')", tries=80)
    s, u = v.s(), v.ui()
    C.check(G, "듣는 중 다른 날짜 리플레이로 가면 멈추고, 단추는 그날 음성으로", s["state"] == "idle" and s["voice"].startswith(K.RP_DATE) and u["hear"]["label"] == "이야기 듣기", s["voice"])
    v.pg.evaluate(f"Plaza.seek('{K.RP_DATE}T02:00:00+09:00')")
    v.pg.wait_for_timeout(300)
    hid = v.pg.evaluate("document.getElementById('pzNarrStrip').hidden")
    v.pg.click("#pzHear"); v.wait("s.state === 'playing'")
    w = listen(v, 9)
    v.P.run(600)
    C.check(G, "리플레이에서 첫 마디 시각 전이어도 듣는 동안은 띠에 읽는 마디가 보이고, 끝나면 도로 숨는다", hid and not sync_bad(w, [x[0] for x in K.LINES_RP]) and len({x["line"] for x in w if x["state"] == "playing"}) == 5 and v.pg.evaluate("document.getElementById('pzNarrStrip').hidden"), sync_bad(w, [x[0] for x in K.LINES_RP])[:3])
    errs += v.close()
    # 목록을 다시 읽는 동안(느린 망)에도 앞 날짜 음성이 남지 않는다
    v = View(browser, sound_site(work, "snd_slow", js_sub=[("if (!SD.list || Date.now() - SD.at >= 5 * 60e3) {", "if (true) {")]))
    v.pg.click("#pzHear"); v.wait("s.state === 'playing' && s.line >= 1")
    v.pg.route("**/spectator/sound/index.json", lambda r: (v.pg.wait_for_timeout(2500), r.continue_()))
    v.pg.evaluate("Plaza.replay({date: '2026-09-23', speed: 1})")
    stop = until(v.pg, "Plaza.stats().sound.state === 'idle'", tries=15)
    v.pg.wait_for_timeout(3000)
    C.check(G, "듣는 중 이야기가 없는 날로 가면 소리 목록을 기다리지 않고 바로 멈추고, 띠도 비고, 오류 0", stop and not v.ui()["hear"]["on"] and v.pg.evaluate("document.getElementById('pzNarrStrip').hidden") and not v.P.errs, (stop, v.P.errs[:2]))
    errs += v.close()
    # 자판과 이름
    v = View(browser, site)
    v.pg.focus("#pzHear"); v.pg.keyboard.press("Enter"); k1 = v.wait("s.state === 'playing'"); v.pg.keyboard.press("Space"); k2 = v.wait("s.state === 'paused'")
    v.pg.keyboard.press("Tab"); at = v.pg.evaluate("document.activeElement.id"); v.pg.keyboard.press("Space"); k3 = v.wait("s.music && s.gain > 0.3")
    names = [v.pg.get_by_role("button", name=q).count() for q in ("이야기 이어서 듣기 (AI 음성)", "음악 끄기")] + [v.pg.get_by_role("group", name="소리 (누를 때만 나요)").count()]
    ring = v.pg.evaluate("(() => { const e = document.activeElement, c = getComputedStyle(e); return c.outlineStyle !== 'none' && parseFloat(c.outlineWidth) > 0; })()")
    C.check(G, "자판만으로: Enter·Space 로 틀고 멈춤, Tab 으로 음악, 초점 테두리, 읽기 도구 이름", k1 and k2 and k3 and at == "pzMusic" and names == [1, 1, 1] and ring and v.ui()["music"]["lit"] and v.ui()["music"]["pressed"] is None, (k1, k2, k3, at, names, ring))
    v.pg.reload(); v.pg.wait_for_load_state("load"); v.reqs.clear()
    until(v.pg, "!!(window.Plaza && Plaza.stats().narrator)", tries=80); v.P.run(4000)
    C.check(G, "켜 두고 새로 고쳐도 저절로 안 난다", not quiet_bad(v), quiet_bad(v))
    errs += v.close()
    v = View(browser, site)
    got = duck_run(v)
    loop = v.files().count("music-0123456789abcdef.wav")
    C.check(G, "음악: 켜면 0.5, 이야기 듣는 동안 0.1, 멈추면 도로, 탭을 가리거나 다른 보기로 가면 멈췄다 돌아오면 이어짐, 끄면 멈춤. 파일은 한 번만 부름", not duck_bad(got) and loop == 1, duck_bad(got) or got)
    errs += v.close()
    # 짝
    other = K.LINES_NOW[:-1] + ["다른 판의 마지막 마디예요"]
    pairs = {"다른 판의 음성": pair_state(browser, sound_site(work, "snd_other", voices={NOW_DAY: other})),
             "음성이 없는 날": pair_state(browser, sound_site(work, "snd_none", voices={K.RP_DATE: None})),
             "이야기가 없는 날 리플레이": pair_state(browser, site, "/?view=plaza&motion=1&date=2026-09-23&autopause=0&speed=1")}
    C.check(G, "글과 짝이 안 맞는 음성·음성이 없는 날·이야기가 없는 날에는 「이야기 듣기」가 없다", all(x == (False, None) for x in pairs.values()), pairs)
    v = View(browser, sound_site(work, "snd_bare", voices={}, music=False)); u = v.ui()
    C.check(G, "소리가 하나도 없으면 단추 칸이 통째로 없다(링크만 남음)", not u["hear"]["on"] and not u["music"]["on"] and u["link"]["on"], u["hear"])
    errs += v.close()
    v = View(browser, sound_site(work, "snd_broken", broken=True)); seen = []
    for b in ("#pzHear", "#pzMusic"):
        v.pg.click(b); until(v.pg, "document.getElementById('pzSoundLive').textContent !== ''", tries=40)
        x = v.ui(); seen.append((x["live"], x["hear"]["label"], x["music"]["label"], x["music"]["lit"], v.s()["state"])); v.P.run(6000)
    x = v.ui()
    C.check(G, "파일을 못 읽으면 못 틀었다고 알리고(읽기 도구에도) 단추가 처음으로", seen[0][:2] == ("이야기 음성을 못 틀었어요", "재생 실패") and seen[1][0] == "배경 음악을 못 틀었어요" and seen[1][2:4] == ("재생 실패", False) and x["hear"]["label"] == "이야기 듣기" and x["music"]["label"] == "음악 켜기" and x["live"] == "", seen)
    errs += v.close()
    # 연출 끔
    v = View(browser, site, "/?mode=now&motion=0", motion=False)
    v.pg.click("#pzHear"); v.wait("s.state === 'playing'"); w = listen(v, 12)
    C.check(G, "연출을 꺼도 읽는 마디가 띠에 따라온다", not sync_bad(w, K.LINES_NOW) and len({x["line"] for x in w}) >= n, sync_bad(w, K.LINES_NOW)[:3])
    errs += v.close()
    # 상태마다 글자·그림·폭 (12-25 디자인 의견): 불러오는 중은 음성 요청을 붙들어 만든다
    looks, wide = {}, {}
    for vw, vh in ((1440, 900), (390, 844)):
        v = View(browser, site, vw=vw, vh=vh); held, rows, go = [], {}, []
        def put(k):
            u = v.ui(); rows[k] = (u["hear"]["label"], u["hear"]["icon"], u["music"]["label"], u["music"]["icon"], u["music"]["lit"]); wide.setdefault(vw, {})[k] = (round(u["hear"]["w"], 1), round(u["music"]["w"], 1), round(u["strip"]["w"], 1))
            if cap:
                v.pg.evaluate("document.querySelector('.pz-nrow').scrollIntoView({block: 'end'})")
                v.pg.locator(".pz-nrow").screenshot(path=str(cap / f"state-{vw}-{len(rows)}.png"))
        put("꺼짐")
        v.pg.route("**/spectator/sound/2026*.wav", lambda r: r.continue_() if go else held.append(r))
        v.pg.click("#pzHear"); until(v.pg, "Plaza.stats().sound.state === 'loading'"); v.pg.wait_for_timeout(200); put("불러오는 중")
        go.append(1); [r.continue_() for r in held]  # 처리기를 떼면 붙든 요청이 먼저 풀려 두 번 풀게 된다
        v.wait("s.state === 'playing'"); put("이야기만")
        v.pg.click("#pzMusic"); v.wait("s.gain > 0.05"); put("둘 다")
        v.pg.click("#pzHear"); v.wait("s.state === 'paused'"); put("멈춰 둠 + 음악")
        v.pg.click("#pzMusic"); v.pg.wait_for_timeout(200); put("음악 끔")
        looks[vw] = rows
        errs += v.close()
    want = {"꺼짐": ("이야기 듣기", "play", "음악 켜기", "note", False), "불러오는 중": ("불러오는 중", "stop", "음악 켜기", "note", False), "이야기만": ("이야기 멈춤", "stop", "음악 켜기", "note", False),
            "둘 다": ("이야기 멈춤", "stop", "음악 끄기", "note", True), "멈춰 둠 + 음악": ("이어서 듣기", "play", "음악 끄기", "note", True), "음악 끔": ("이어서 듣기", "play", "음악 켜기", "note", False)}
    C.check(G, "상태 여섯 × PC·폰: 단추 글자가 할 일을 말하고, 멈춤 그림은 이야기 단추에만, 음악은 늘 음표", all(r == want for r in looks.values()), {vw: {k: x for k, x in r.items() if x != want[k]} for vw, r in looks.items()})
    C.check(G, "상태가 바뀌어도 단추 둘과 띠의 폭이 그대로(0.5px 안)", all(max(x[i] for x in w.values()) - min(x[i] for x in w.values()) <= 0.5 for w in wide.values() for i in range(3)), wide)
    # 크기
    size, bad = {}, {}
    for vw, vh in ((1920, 1080), (1440, 900), (1280, 800), (1101, 800), (800, 900), (390, 844), (320, 640)):
        for hearing in (False, True):
            v = View(browser, site, vw=vw, vh=vh)
            h0 = v.ui()
            if hearing:
                v.pg.click("#pzMusic"); v.pg.click("#pzHear"); v.wait("s.state === 'playing' && s.line >= 1")
            u = v.ui()
            if cap and vw in (1440, 390):
                v.pg.evaluate("document.querySelector('.pz-nrow').scrollIntoView({block: 'end'})")
                v.pg.wait_for_timeout(200)
                v.pg.screenshot(path=str(cap / f"sound-{vw}-{'on' if hearing else 'off'}.png"))
            errs += v.close()
            H, M, L, W, T = u["hear"], u["music"], u["link"], u["wrap"], u["strip"]
            least = 44 if vw <= 700 else 32
            x = [k for k, no in {"높이": min(H["h"], M["h"]) < least, "무대 위": H["t"] < W["b"] - 1, "서로 겹침": H["r"] > M["l"] + 0.5 or K.ov(H, L) or K.ov(M, L) or K.ov(H, T) or K.ov(M, T), "화면 밖": H["l"] < 0 or M["r"] > u["vw"] or u["sw"] > u["vw"],
                                 "띠 폭": T["w"] < W["w"] / 2, "줄 높이가 바뀜": abs(u["row"]["h"] - h0["row"]["h"]) > 1, "띠 폭이 바뀜": abs(T["w"] - h0["strip"]["w"]) > 1, "폰 링크가 띠와 다른 폭": vw <= 700 and abs(L["w"] - T["w"]) > 1, "AI 음성": H["small"] != "AI 음성"}.items() if no]
            size[f"{vw}{' 켬' if hearing else ''}"] = f"{H['w']:.0f}+{M['w']:.0f}x{H['h']:.0f} 띠 {T['w'] / W['w']:.2f} 줄 {u['row']['h']:.0f}"
            if x:
                bad[f"{vw}{' 켬' if hearing else ''}"] = x
    C.check(G, "폭 일곱(320~1920) × 끔·켬: 단추 높이(폰 44), 무대 아래, 겹침·가로 넘침 0, 띠 폭 절반 이상, 켜도 줄 높이 그대로, 「AI 음성」이 늘 보임", not bad, bad or size)
    C.check(G, "페이지 오류 0", not errs, errs[:3])

    # ── 자 검사 ──
    def mut(name, sub, fn, **kw):
        v = View(browser, sound_site(work, name, js_sub=sub, **kw))
        try:
            return fn(v)
        finally:
            v.close()
    x = mut("m_key", [("v.key === key &&", "")], lambda v: (v.ui()["hear"]["on"], v.s()["voice"]), voices={NOW_DAY: other})
    C.check(GM, "짝을 안 보는 사본 → 다른 판의 음성 단추가 나온다", x[0] is True, x)
    x = mut("m_pre", [("    soundPaint();\n  }\n  const hearSame", "    soundPaint();\n    if (SD.voice) { SD.el = new Audio(SND_DIR + SD.voice.file); SD.el.preload = 'auto'; }\n  }\n  const hearSame")], quiet_bad)
    C.check(GM, "음성을 미리 읽는 사본 → 「소리 요청」", "소리 요청" in x, x)

    def hear_all(v):
        v.pg.click("#pzHear"); v.wait("s.state === 'playing'")
        return sync_bad(listen(v, 12), K.LINES_NOW)
    x = mut("m_line", [("m[i + 1] <= t", "m[i + 1] <= t - 1")], hear_all)
    C.check(GM, "마디를 1초 늦게 넘기는 사본 → 띠와 소리가 어긋남", bool(x), x[:2])
    x = duck_bad(mut("m_duck", [("? MUSIC_UNDER : MUSIC_GAIN", "? MUSIC_GAIN : MUSIC_GAIN")], duck_run))
    C.check(GM, "듣는 동안 음악을 안 줄이는 사본 → 「듣는 중」만 틀림", list(x) == ["듣는 중"], x)
    x = duck_bad(mut("m_hide", [("SD.on && !document.hidden && soundHere()", "SD.on && soundHere()")], duck_run))
    C.check(GM, "탭을 가려도 음악이 나는 사본 → 「탭 가림」만 틀림", list(x) == ["탭 가림"], x)


# ───────────────────────── 진짜 파일로 ─────────────────────────
def real_checks(C, work: Path, story: Path, voice: Path, music: Path, cap: Path | None) -> None:
    """서버 + 진짜 m4a + 진짜 크롬. 소리 묶음은 ops/plaza_voice.py 가 만든 모양(JSON 한 줄 + m4a)"""
    from playwright.sync_api import sync_playwright
    G = "소리 (진짜 파일)"
    S = Server().start()
    try:
        d = json.loads(story.read_text(encoding="utf-8"))
        put = [admin(S.db, S.clock, "narration", "--file", str(story)), admin(S.db, S.clock, "voice", "--file", str(voice)), admin(S.db, S.clock, "music", "--file", str(music))]
        C.check(G, "서버가 진짜 음성·음악을 받는다", all(r[0] == 0 for r in put), put)
        k = put[1][1]
        with sync_playwright() as p:
            b = p.chromium.launch(channel="chrome", args=["--mute-audio"])
            for vw, vh in ((1440, 900), (390, 844)):
                ctx = b.new_context(viewport={"width": vw, "height": vh}, timezone_id="Asia/Seoul", is_mobile=vw < 700, has_touch=vw < 700)
                pg, errs = ctx.new_page(), []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(S.url + "/?mode=now&motion=1")
                until(pg, "!!(window.Plaza && Plaza.stats().sound.voice)", tries=150)
                pg.click("#pzMusic"); m = until(pg, "Plaza.stats().sound.gain > 0.3", tries=80)
                pg.click("#pzHear"); h = until(pg, "Plaza.stats().sound.state === 'playing' && Plaza.stats().sound.at > 1", tries=80)
                seen = []
                for i, t in enumerate(k["marks"]):   # 마디마다 시작 0.5초 뒤에 띠 글을 본다(진짜 시간으로 끝까지 듣는다)
                    until(pg, f"Plaza.stats().sound.at > {t + 0.5}", tries=150)
                    seen.append(pg.evaluate("document.querySelector('#pzNarrStrip .pz-nst').textContent"))
                    if i == 1 and cap:
                        pg.evaluate("document.querySelector('.pz-nrow').scrollIntoView({block: 'end'})")
                        pg.screenshot(path=str(cap / f"real-{vw}.png"))
                    if vw < 700 and i == 2:
                        break
                want = [x["text"] for x in d["lines"]][:len(seen)]
                C.check(G, f"{vw}: 크롬이 음성·음악을 틀고 마디 {len(seen)}개의 띠 글이 소리와 맞는다", m and h and seen == want and not errs, errs or [i for i, (a, c) in enumerate(zip(seen, want)) if a != c])
                ctx.close()
            b.close()
    finally:
        S.stop()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=("server", "job", "screen", "real"))
    ap.add_argument("--work")
    ap.add_argument("--capture")
    ap.add_argument("--real", nargs=3, metavar=("STORY", "VOICE", "MUSIC"))
    a = ap.parse_args(argv)
    work = Path(a.work).expanduser() if a.work else Path(tempfile.mkdtemp(prefix="plaza-sound-"))
    work.mkdir(parents=True, exist_ok=True)
    cap = Path(a.capture).expanduser() if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)

    class C:
        rows = []

        @classmethod
        def check(cls, group, name, ok, detail=""):
            cls.rows.append(bool(ok))
            print(f"  [{'PASS' if ok else 'FAIL'}] {group} · {name}" + (f" — {str(detail)[:900]}" if detail not in ("", None) else ""), flush=True)
            return ok
    if a.only in (None, "server"):
        server_checks(C)
    if a.only in (None, "job"):
        job_checks(C, work)
    if a.only in (None, "screen"):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            br = p.chromium.launch(args=DET_FLAGS)
            try:
                screen_checks(C, br, work, cap)
            finally:
                br.close()
    if a.real:
        real_checks(C, work, *(Path(x).expanduser() for x in a.real), cap)
    print(f"\n{sum(C.rows)}/{len(C.rows)} 통과")
    return 0 if C.rows and all(C.rows) else 1


if __name__ == "__main__":
    sys.exit(main())
