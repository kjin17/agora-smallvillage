#!/usr/bin/env python3
"""관람자 전용 소리 만들기 (docs/spec/snapshot-plaza.md 7절) — 운영자 기기(macOS)에서만.

이야기 음성은 올리기 잡(plaza_narration_push.py)이 글을 다 올린 뒤 make_voices() 를 부른다. 글 올리기와 따로라서 음성이 무엇으로 실패해도
글은 이미 올라가 있고 잡의 종료 코드도 글만 본다. 하는 일:
  1. 서버가 받은 오늘·어제 이야기 가운데 아직 음성이 없는 글(해시로 셈)만 고른다. 같은 글이면 다시 만들지 않는다
  2. 글자 수 상한(CHARS_MAX)과 남은 양(FLOOR)을 본다. 남은 양이 모자라거나 못 읽으면 만들지 않고 알린다
  3. 음성 합성(글자마다 시각이 같이 온다) → 소리 크기를 맞춤 → m4a → 서버 `plaza-admin voice --file -` (ssh 표준 입력)
  만든 소리는 state_dir/plaza_narration/voice/ 에 둬서, 올리기만 실패했으면 다음 회차에 새로 만들지 않고 그것을 올린다.
  만들기는 글 하나에 TRIES 번까지: 합성을 부르기 바로 앞에 「만들려고 했다」(tried) 한 줄을 먼저 적고, 못 적으면 부르지 않는다(만드는 중에 끊겨도 센다).
  같은 잡이 둘 돌면 뒤에 온 쪽은 음성을 건너뛴다(voice.lock). 결과는 state_dir/plaza_narration/voice.jsonl 과 출력에 한 줄(글·키·접속 정보는 안 적음).

    python3 ops/plaza_voice.py music <곡.mp3> --loop 44 --out music.bin   # 배경 음악: 끝을 처음에 겹쳐 이어 붙는 파일로. 서버 `plaza-admin music --file -` 에 넣을 모양
    python3 ops/plaza_voice.py left                                      # 남은 양만 본다(만들지 않음)

설정(ops.json): voice_key_file (없으면 음성 기능 전체가 꺼진 것), voice_id, voice_model. 키는 요청 머리글로만 쓰고 어디에도 적지 않는다.
끄기: 설정에서 voice_key_file 을 지운다. 이미 올린 음성 내리기: `plaza-admin sound-remove <날짜>`.
"""
from __future__ import annotations

import argparse
import array
import base64
import datetime as dt
import fcntl
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opslib import KST, conf, log, send_telegram  # noqa: E402

API = "https://api.elevenlabs.io"
CHARS_MAX, FLOOR, TRIES = 1000, 10000, 2
DAYS = 2                       # 오늘·어제 이야기만
KEEP_CACHE = 14                # 이 기기에 둔 소리(날짜 수)
PEAK, GAIN_MAX = 28700, 3.0    # 원본이 작아서(최고 14,000쯤) 최고값을 여기에 맞춘다: 12-25 에 고른 견본과 같은 크기
RATE = 44100
PACE = (0.07, 0.35)            # 글자 하나에 걸린 초. 이 밖이면 글을 빼먹거나 되풀이한 것
LEAD = 0.1                     # 글자 시각이 실제 소리보다 0.1초쯤 늦다


class VoiceError(Exception):
    """까닭 글에 키·주소가 들어가지 않게 만든 것만 담는다"""


class LowQuota(VoiceError):
    """남은 양이 모자람(알림을 따로 이미 보냈다)"""


def text_key(texts) -> str:
    """server/plaza/sound.py text_key 와 같은 셈(시험이 둘을 맞대 본다). 서버가 저장하는 글처럼 NFC·앞뒤 공백을 뺀 뒤"""
    return hashlib.sha256("\n".join(unicodedata.normalize("NFC", t).strip() for t in texts).encode("utf-8")).hexdigest()[:16]


def spoken(text: str) -> str:
    """읽을 글: 그림 글자(이모지)는 빼고, 대괄호는 합성 쪽이 몸짓 지시로 읽어서 뺀다"""
    t = "".join(c for c in unicodedata.normalize("NFC", text) if unicodedata.category(c) not in ("So", "Sk", "Cf", "Cs", "Co", "Cn") and not 0xFE00 <= ord(c) <= 0xFE0F and ord(c) != 0x20E3)
    return re.sub(r"\s+", " ", t.translate({ord(c): " " for c in "[]<>{}"})).strip()


def settings() -> dict | None:
    """음성 설정. 켜져 있지 않으면 None"""
    try:
        f = conf("voice_key_file", "")
    except RuntimeError:
        return None
    if not f:
        return None
    try:
        key = Path(f).expanduser().read_text(encoding="utf-8").strip()
    except (OSError, ValueError, TypeError):
        raise VoiceError("음성 키 파일을 못 읽음")
    if not key or not key.isascii() or not key.isprintable():
        raise VoiceError("음성 키 파일이 비었거나 모양이 다름")
    voice = conf("voice_id", "")
    if not voice:
        raise VoiceError("설정에 voice_id 가 없음")
    return {"key": key, "voice": voice, "model": conf("voice_model", "eleven_v4"), "api": conf("voice_api", API)}


def _call(st: dict, path: str, body: dict | None = None, timeout: int = 60) -> tuple[dict, object]:
    req = urllib.request.Request(st["api"] + path, data=None if body is None else json.dumps(body).encode("utf-8"),
                                 headers={"xi-api-key": st["key"], "Content-Type": "application/json", "User-Agent": "plaza-ops"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read()), r.headers
    except urllib.error.HTTPError as e:   # 응답 글은 안 옮긴다(보낸 글·계정 정보가 섞일 수 있다). 종류 이름만
        try:
            why = json.loads(e.read()[:4000]).get("detail", {})
            why = why.get("status") or why.get("code") if isinstance(why, dict) else ""
        except (ValueError, AttributeError, OSError):
            why = ""
        raise VoiceError(f"HTTP {e.code}" + (f" {why}" if isinstance(why, str) and re.fullmatch(r"[a-z_]{3,40}", why) else ""))
    except Exception as e:
        raise VoiceError(type(e).__name__)


def left(st: dict) -> int:
    """이번 달에 더 쓸 수 있는 양"""
    d, _ = _call(st, "/v1/user/subscription")
    try:
        return int(d["character_limit"]) - int(d["character_count"])
    except (KeyError, TypeError, ValueError):
        raise VoiceError("남은 양을 못 읽음")


# ── 소리 다루기: macOS afconvert ──
def _afconvert(*args) -> None:
    p = subprocess.run(["/usr/bin/afconvert", *map(str, args)], capture_output=True, timeout=120)
    if p.returncode:
        raise VoiceError(f"afconvert rc={p.returncode}")


def pcm(src: Path, ch: int, work: Path) -> array.array:
    """16비트 표본(사이사이 섞인 채널)"""
    w = work / "in.wav"
    _afconvert("-f", "WAVE", "-d", f"LEI16@{RATE}", "-c", ch, src, w)
    b = w.read_bytes()
    i = 12
    while i + 8 <= len(b):
        n = int.from_bytes(b[i + 4:i + 8], "little")
        if b[i:i + 4] == b"data":
            a = array.array("h", b[i + 8:i + 8 + n - n % (2 * ch)])
            if sys.byteorder == "big":
                a.byteswap()
            return a
        i += 8 + n + n % 2
    raise VoiceError("소리 표본을 못 읽음")


def m4a(a: array.array, ch: int, work: Path) -> bytes:
    raw = array.array("h", a)
    if sys.byteorder == "big":
        raw.byteswap()
    d = raw.tobytes()
    head = b"RIFF" + (36 + len(d)).to_bytes(4, "little") + b"WAVEfmt " + (16).to_bytes(4, "little") + (1).to_bytes(2, "little") + ch.to_bytes(2, "little") \
        + RATE.to_bytes(4, "little") + (RATE * ch * 2).to_bytes(4, "little") + (ch * 2).to_bytes(2, "little") + (16).to_bytes(2, "little") + b"data" + len(d).to_bytes(4, "little")
    (work / "out.wav").write_bytes(head + d)
    _afconvert("-f", "m4af", "-d", "aac", "-b", 128000, work / "out.wav", work / "out.m4a")
    return (work / "out.m4a").read_bytes()


def louder(a: array.array) -> array.array:
    top = max(max(a, default=0), -min(a, default=0))
    if top < 500:
        raise VoiceError("소리가 거의 없음")
    g = min(PEAK / top, GAIN_MAX)
    return array.array("h", (max(-32768, min(32767, round(x * g))) for x in a))


def make(st: dict, texts: list[str]) -> tuple[bytes, list[float], int | None]:
    """(m4a, 마디가 시작하는 초, 비용)"""
    says = [spoken(t) for t in texts]
    text = "\n\n".join(says)
    d, head = _call(st, f"/v1/text-to-speech/{st['voice']}/with-timestamps?output_format=mp3_44100_128",
                    {"text": text, "model_id": st["model"], "language_code": "ko"}, timeout=240)
    al = d.get("alignment") or {}
    ats = al.get("character_start_times_seconds") or []
    if "".join(al.get("characters") or []) != text or len(ats) != len(text):
        raise VoiceError("글자 시각이 글과 안 맞음")
    try:
        mp3 = base64.b64decode(d["audio_base64"], validate=True)
    except (KeyError, TypeError, ValueError):
        raise VoiceError("소리가 안 옴")
    marks, i = [], 0
    for s in says:
        marks.append(round(max(0.0, ats[i] - LEAD), 2))
        i += len(s) + 2
    with tempfile.TemporaryDirectory(prefix="plaza-voice-") as t:
        work = Path(t)
        (work / "in").write_bytes(mp3)   # 이름에 확장자를 안 붙이면 afconvert 가 내용을 보고 형식을 안다
        a = pcm(work / "in", 1, work)
        secs = len(a) / RATE
        if not PACE[0] <= secs / len(text) <= PACE[1]:
            raise VoiceError(f"길이가 이상함: {len(text)}자에 {secs:.0f}초")
        if any(b <= a_ for a_, b in zip(marks, marks[1:])) or marks[-1] >= secs:
            raise VoiceError("마디 시각이 순서대로가 아님")
        blob = m4a(louder(a), 1, work)
    cost = head.get("character-cost") if head else None
    return blob, marks, int(cost) if cost and str(cost).isdigit() else None


def envelope(head: dict, blob: bytes) -> bytes:
    """서버 관리 명령 voice·music 이 받는 모양: JSON 한 줄 + 소리 그대로"""
    return json.dumps(head).encode("ascii") + b"\n" + blob


# ── 배경 음악: 이어 붙는 파일 ──
def loop_music(a: array.array, ch: int, secs: float, pad: float = 0.25) -> tuple[array.array, list[float]]:
    """secs 초마다 도는 곡으로. 그 뒤에 남은 울림은 처음에 겹쳐 더하고, 파일 앞뒤에 이어질 소리를 pad 초씩 더 붙인다.
    그래서 파일 안의 pad 초와 pad+secs 초는 같은 소리고, 형식을 바꾸며 앞에 몇 ms 가 끼어도 돌아가는 자리가 튀지 않는다"""
    n, p = round(secs * RATE) * ch, round(pad * RATE) * ch
    if not p < n <= len(a):
        raise VoiceError("도는 길이가 곡보다 길거나 너무 짧음")
    body = array.array("h", a[:n])
    for i, x in enumerate(a[n:2 * n]):
        body[i] = max(-32768, min(32767, body[i] + x))
    return body[-p:] + body + body[:p], [pad, pad + n / ch / RATE]


# ── 잡이 부르는 곳 ──
def _rows(book: Path) -> list[dict]:
    out = []
    for ln in book.read_bytes().splitlines() if book.exists() else []:
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if isinstance(r, dict):
            out.append(r)
    return out


def _alert(book: Path, add_row, tag: str, text: str) -> None:
    """같은 일은 한 번만 알린다. 알림이 실패해도 멈추지 않고, 다음 회차에 다시 알린다"""
    if any(r.get("alert") == tag for r in _rows(book)):
        return
    try:
        send_telegram(text)
    except Exception as e:
        log(f"🔴 음성 알림을 못 보냄: {type(e).__name__}")
        return
    add_row(book, {"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "alert": tag})


def make_voices(files: list[Path], state: Path, send, add_row) -> int:
    """files = 서버가 받은 이야기 파일들. send(명령, 몸) -> 서버 답(못 가면 예외). 새로 올린 음성 수를 돌려준다"""
    book, today = state / "voice.jsonl", dt.datetime.now(KST).date()
    try:
        st = settings()
    except VoiceError as e:   # voice_key_file 은 적혀 있는데 키나 목소리가 빠짐: 끈 것이 아니라 고장이다
        _alert(book, add_row, f"off-{today}", f"🔴 광장 이야기 음성이 멈춰 있어요: {e}. 글은 올라가 있어요. 일부러 끈 거면 설정에서 voice_key_file 을 지워 주세요.")
        raise
    if st is None:
        return 0
    with (state / "voice.lock").open("a") as lock:   # 프로세스가 죽으면 저절로 풀린다
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log("음성은 다른 잡이 만드는 중이라 건너뜀(글은 그대로)")
            return 0
        return _make_all(st, files, state, book, today, send, add_row)


def _make_all(st: dict, files: list[Path], state: Path, book: Path, today: dt.date, send, add_row) -> int:
    """잠금을 쥔 채로만 부른다"""
    box = state / "voice"
    box.mkdir(parents=True, exist_ok=True)
    first = (today - dt.timedelta(days=DAYS - 1)).isoformat()
    for p in box.iterdir():
        if p.name[:10] < (today - dt.timedelta(days=KEEP_CACHE)).isoformat():
            p.unlink()
    n = 0
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        about, texts = d["about"], [ln["text"] for ln in d["lines"]]
        if not first <= about <= today.isoformat():
            continue
        name = f"{about}-{text_key(texts)}"
        mine = [r for r in _rows(book) if r.get("voice") == name]
        if any(r.get("ok") or r.get("final") for r in mine):
            continue
        row = {"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "voice": name}
        kept = box / f"{name}.bin"
        try:
            if not kept.exists():
                chars = len("\n\n".join(spoken(t) for t in texts))
                if chars > CHARS_MAX:
                    row["final"] = True
                    raise VoiceError(f"글이 {chars}자로 상한 {CHARS_MAX}자를 넘음")
                if sum(1 for r in mine if r.get("tried")) >= TRIES:   # 만드는 중에 끊기기만 했으면 아직 아무도 모른다. 이미 알렸으면 안 겹친다
                    _alert(book, add_row, f"fail-{name}", f"🔴 광장 이야기 음성({about})을 {TRIES}번 만들려다 끝내지 못해 더 만들지 않아요. 글은 올라가 있어요.")
                    continue
                rest = left(st)
                if rest < FLOOR:
                    _alert(book, add_row, f"low-{today:%Y-%m-%d}", f"🔴 광장 이야기 음성: 남은 양 {rest:,} 이 {FLOOR:,} 아래라 만들지 않았어요. 글은 올라가 있어요.")
                    raise LowQuota(f"남은 양 {rest} < {FLOOR}")
                add_row(book, {"at": row["at"], "voice": name, "tried": True})   # 여기부터는 끊겨도 양을 썼을 수 있다. 못 적으면 예외로 빠져 부르지 않는다
                blob, marks, cost = make(st, texts)
                row.update(chars=chars, cost=cost, left=rest)
                part = box / f"{name}.part"
                part.write_bytes(envelope({"about": about, "key": text_key(texts), "marks": marks}, blob))
                part.replace(kept)
            res = send("voice", kept.read_bytes())
            if not res.get("ok"):
                raise VoiceError("서버가 안 받음: " + "; ".join(map(str, res.get("errors") or []))[:200])
            row["ok"] = True
            n += 1
            log(f"음성 {about} 올림(글자 {row.get('chars', '-')} · 비용 {row.get('cost', '-')})")
        except Exception as e:
            row.update(ok=False, error=str(e)[:240] if isinstance(e, VoiceError) or type(e).__name__ == "Unreached" else type(e).__name__)
            log(f"🔴 음성 {about} 못 올림(글은 그대로): {row['error']}")
            if not isinstance(e, LowQuota):
                _alert(book, add_row, f"fail-{name}", f"🔴 광장 이야기 음성({about})을 못 올렸어요: {row['error']}. 글은 올라가 있어요.")
        add_row(book, row)
    return n


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("left")
    m = sub.add_parser("music")
    m.add_argument("file")
    m.add_argument("--loop", type=float, required=True, help="도는 길이(초). 박자에 맞는 자리")
    m.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "left":
        st = settings()
        print("음성 꺼짐" if st is None else f"남은 양 {left(st):,}")
        return 0
    with tempfile.TemporaryDirectory(prefix="plaza-voice-") as t:
        x, lp = loop_music(pcm(Path(a.file), 2, Path(t)), 2, a.loop)
        blob = m4a(x, 2, Path(t))
    Path(a.out).write_bytes(envelope({"loop": lp}, blob))
    print(json.dumps({"loop": lp, "bytes": len(blob)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
