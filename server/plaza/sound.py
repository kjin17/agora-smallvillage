"""관람자 전용 소리(docs/spec/snapshot-plaza.md 7절): 이야기 한 장을 읽은 AI 음성과 배경 음악 한 곡.

이야기 칸처럼 DB·원장·공개 자료 밖 칸(<DB 폴더>/sound/)에 두고 /spectator/sound/ 로만 낸다. 소리 파일은 리포에 넣지 않는다.
만들기는 운영자 기기(ops/plaza_voice.py)에서만 하고, 여기는 받은 파일을 검사해 두고 읽어 주기만 한다.

글과 음성의 짝: 이름에 글의 해시가 들어간다(<날짜>-<해시16>.m4a). 지금 그 날짜 이야기의 해시와 같은 것만 받고, 목록에 싣고, 낸다.
이야기가 다른 글로 바뀌면(저녁판 → 다음 날 아침판) 앞 글의 음성은 그 자리에서 지운다.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from pathlib import Path

from . import narration as N

FORMAT, SCHEMA = "ai-smallvillage/sound", 1
VOICE_MAX, MUSIC_MAX = 4 * 1024 * 1024, 3 * 1024 * 1024   # 음성 128kbps 로 4분 남짓, 음악 3분 남짓
VOICE_SECS, MUSIC_SECS = (3.0, 240.0), (5.0, 180.0)
KEEP_DAYS = 60
KEY_RE = re.compile(r"[0-9a-f]{16}\Z")
NAME_RE = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}|music)-([0-9a-f]{16})\Z")
BRANDS = {b"M4A ", b"mp42", b"mp41", b"isom", b"iso2"}


def sound_dir(db_path: str | os.PathLike) -> Path:
    return Path(os.environ.get("PLAZA_SOUND_DIR") or (Path(db_path).parent / "sound"))


def text_key(texts) -> str:
    """이야기 글의 해시(앞 16자리). 화면(plaza.js soundKey)·올리는 쪽(ops/plaza_voice.py)이 같은 셈을 한다"""
    return hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()[:16]


def narr_key(narr_folder: Path, about: str) -> str | None:
    d = N.load(narr_folder, about)
    try:
        return text_key([ln["text"] for ln in d["lines"]]) if d else None
    except (KeyError, TypeError):
        return None


# ── 형식 검사: 소리 트랙 하나뿐인 MP4(m4a) 인지 상자를 따라가며 본다 ──
def _boxes(b: bytes, i: int, end: int):
    while i < end:
        if end - i < 8:
            raise ValueError("상자가 잘렸다")
        n, kind, head = int.from_bytes(b[i:i + 4], "big"), b[i + 4:i + 8], 8
        if n == 1:
            n, head = int.from_bytes(b[i + 8:i + 16], "big"), 16
        if n < head or i + n > end:
            raise ValueError("상자 크기가 안 맞는다")
        yield kind, i + head, i + n
        i += n


def _find(b: bytes, i: int, end: int, *path) -> list[tuple[int, int]]:
    if not path:
        return [(i, end)]
    return [x for k, s, e in _boxes(b, i, end) if k == path[0] for x in _find(b, s, e, *path[1:])]


def m4a_secs(b: bytes) -> float:
    """m4a 의 길이(초). 소리 트랙 하나(AAC)가 아니면 ValueError"""
    top = [(k, s, e) for k, s, e in _boxes(b, 0, len(b))]
    kinds = [k for k, _, _ in top]
    if not top or kinds[0] != b"ftyp" or b[top[0][1]:top[0][1] + 4] not in BRANDS:
        raise ValueError("m4a 가 아니다(ftyp)")
    if kinds.count(b"moov") != 1 or b"mdat" not in kinds or set(kinds) - {b"ftyp", b"moov", b"mdat", b"free", b"skip", b"wide"}:
        raise ValueError("m4a 의 상자 구성이 아니다")
    tracks = _find(b, 0, len(b), b"moov", b"trak")
    kinds = [b[s + 8:s + 12] for s, _ in _find(b, 0, len(b), b"moov", b"trak", b"mdia", b"hdlr")]
    codecs = [b[s + 12:s + 16] for s, _ in _find(b, 0, len(b), b"moov", b"trak", b"mdia", b"minf", b"stbl", b"stsd")]
    if len(tracks) != 1 or kinds != [b"soun"] or codecs != [b"mp4a"]:
        raise ValueError("소리(AAC) 트랙 하나가 아니다")
    s, e = _find(b, 0, len(b), b"moov", b"trak", b"mdia", b"mdhd")[0]
    wide = b[s] == 1
    at = s + (20 if wide else 12)
    scale, dur = int.from_bytes(b[at:at + 4], "big"), int.from_bytes(b[at + 4:at + (12 if wide else 8)], "big")
    if at + (12 if wide else 8) > e or not scale:
        raise ValueError("길이를 못 읽는다")
    return dur / scale


def _sound(b: bytes, most: int, secs: tuple[float, float]) -> tuple[float | None, list[str]]:
    if not b or len(b) > most:
        return None, [f"크기 {len(b)} (1~{most})"]
    try:
        d = m4a_secs(b)
    except (ValueError, IndexError) as e:
        return None, [f"형식: {e}"]
    return (d, []) if secs[0] <= d <= secs[1] else (None, [f"길이 {d:.1f}초 ({secs[0]:.0f}~{secs[1]:.0f}초)"])


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _write(folder: Path, name: str, blob: bytes, meta: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for suffix, data in ((".m4a", blob), (".json", json.dumps(meta, ensure_ascii=False).encode("utf-8"))):   # 짝 정보가 나중: 있으면 소리도 있다
        tmp = folder / f".{name}{suffix}.part"
        tmp.write_bytes(data)
        os.replace(tmp, folder / f"{name}{suffix}")


def _names(folder: Path) -> list[str]:
    """다 저장된 것의 이름(소리와 짝 정보가 둘 다 있는 것), 날짜순"""
    return sorted(p.stem for p in folder.glob("*.json") if NAME_RE.fullmatch(p.stem) and p.with_suffix(".m4a").exists()) if folder.is_dir() else []


def drop(folder: Path, about: str, keep: str | None = None) -> list[str]:
    """그 날짜(또는 music)의 소리를 지운다. keep = 남길 해시"""
    gone = set()
    for p in list(folder.glob("*")) if folder.is_dir() else []:
        m = NAME_RE.fullmatch(p.stem)
        if m and p.suffix in (".json", ".m4a") and m[1] == about and m[2] != keep:
            p.unlink(missing_ok=True)
            gone.add(p.stem)
    return sorted(gone)


def prune(folder: Path, today: str) -> list[str]:
    """KEEP_DAYS 보다 오래된 날짜의 음성과, 쓰다 만 조각을 지운다"""
    import datetime as dt
    old = (dt.date.fromisoformat(today) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    gone = set()
    for p in list(folder.iterdir()) if folder.is_dir() else []:
        m = NAME_RE.fullmatch(p.stem)
        if p.name.startswith(".") and p.name.endswith(".part") or (m and m[1] != "music" and m[1] < old):
            p.unlink(missing_ok=True)
            gone.add(p.stem)
    return sorted(gone)


def save_voice(folder: Path, narr_folder: Path, head: dict, blob: bytes, today: str, dry: bool = False) -> tuple[dict | None, list[str]]:
    """head = {about, key, marks: [마디가 시작하는 초…]}. 지금 올라 있는 그 날짜 이야기와 해시가 같아야 받는다"""
    about, key, marks = head.get("about"), head.get("key"), head.get("marks")
    if set(head) - {"about", "key", "marks"}:
        return None, [f"모르는 칸 {sorted(set(head) - {'about', 'key', 'marks'})}"]
    if not isinstance(about, str) or not N.DATE_RE.fullmatch(about):
        return None, ["about: YYYY-MM-DD 가 아니다"]
    if not isinstance(key, str) or not KEY_RE.fullmatch(key):
        return None, ["key: 글 해시가 아니다"]
    d = N.load(narr_folder, about)
    if not d or narr_key(narr_folder, about) != key:
        return None, ["지금 올라 있는 그 날짜 이야기와 글이 다르다"]
    secs, errs = _sound(blob, VOICE_MAX, VOICE_SECS)
    if errs:
        return None, errs
    if not isinstance(marks, list) or len(marks) != len(d["lines"]) or not all(_num(x) for x in marks) \
            or marks[0] < 0 or any(b <= a for a, b in zip(marks, marks[1:])) or marks[-1] >= secs:
        return None, [f"marks: 마디 {len(d['lines'])}개의 시작 시각(커지는 순서, {secs:.1f}초 안)이 아니다"]
    meta = {"about": about, "key": key, "secs": round(secs, 2), "marks": [round(float(x), 2) for x in marks]}
    if not dry:
        _write(folder, f"{about}-{key}", blob, meta)
        drop(folder, about, keep=key)
        prune(folder, today)
    return meta, []


def save_music(folder: Path, head: dict, blob: bytes, dry: bool = False) -> tuple[dict | None, list[str]]:
    """head = {loop: [처음, 끝]}: 이 두 곳의 소리가 같아서(앞뒤를 겹쳐 만든 파일) 끝에서 처음으로 돌아가도 튀지 않는다"""
    if set(head) != {"loop"}:
        return None, ["칸은 loop 하나"]
    secs, errs = _sound(blob, MUSIC_MAX, MUSIC_SECS)
    if errs:
        return None, errs
    lp = head["loop"]
    if not isinstance(lp, list) or len(lp) != 2 or not all(_num(x) for x in lp) or not 0 <= lp[0] < lp[1] <= secs:
        return None, [f"loop: [처음, 끝] ({secs:.1f}초 안)이 아니다"]
    key = hashlib.sha256(blob).hexdigest()[:16]
    meta = {"key": key, "secs": round(secs, 2), "loop": [round(float(x), 4) for x in lp]}
    if not dry:
        _write(folder, f"music-{key}", blob, meta)
        drop(folder, "music", keep=key)
    return meta, []


def _meta(folder: Path, name: str) -> dict | None:
    try:
        d = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def index(folder: Path, narr_folder: Path) -> dict:
    """화면이 읽는 목록. 지금 글과 짝이 맞는 음성만 싣는다"""
    voices, music = {}, None
    for name in _names(folder):
        about, key = NAME_RE.fullmatch(name).groups()
        d = _meta(folder, name)
        if not d:
            continue
        if about == "music":
            music = {"file": f"{name}.m4a", "loop": d.get("loop")}
        elif narr_key(narr_folder, about) == key:
            voices[about] = {"key": key, "file": f"{name}.m4a", "secs": d.get("secs"), "marks": d.get("marks")}
    return {"format": FORMAT, "schema": SCHEMA, "voices": voices, "music": music}


def path_of(folder: Path, narr_folder: Path, name: str) -> Path | None:
    """낼 파일. 이름 꼴이 다르거나(경로 글자 포함), 지금 글과 짝이 안 맞거나, 없으면 None"""
    m = NAME_RE.fullmatch(name or "")
    if not m or (m[1] != "music" and narr_key(narr_folder, m[1]) != m[2]):
        return None
    p = folder / f"{name}.m4a"
    return p if p.is_file() else None
