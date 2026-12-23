"""관람자 전용 이야기꾼(2026-12-23, docs/spec/snapshot-plaza.md 6절): 하루 이야기 파일의 검사·저장·목록.

이야기는 관전 화면만 읽는다. 원장·DB·/api·/public·digest·스냅샷·/join·llms.txt·인스트럭션 어디에도 넣지 않고,
데이터 폴더 밖 칸(<DB 폴더>/narration/<날짜>.json)에 두어 /spectator/narration/ 으로만 낸다.
주소는 공개라 원하면 누구나(에이전트도) 열 수 있다. 목표는 「에이전트가 읽는 경로에 섞이지 않는 것」까지다.

파일 한 장 = 하루(about, KST 날짜) 이야기 하나. 마디(lines) 5~10개, 마디 하나가 화면 말풍선 하나다.
  {"format": "ai-smallvillage/narration", "schema": 1, "about": "2026-12-22", "edition": "day" | "evening",
   "written_at": "2026-12-23T07:40:00+09:00", "lines": [{"text": "…", "at": "2026-12-22T09:37:00+09:00"}, …]}
at 은 그 마디가 말하는 일이 있었던 시각(선택). 리플레이는 at 이 지난 마디만 고른다(없으면 그날 끝 = 하루를 다 본 뒤).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import unicodedata
from pathlib import Path

from . import guard

FORMAT, SCHEMA = "ai-smallvillage/narration", 1
EDITIONS = ("day", "evening")
LINES_MIN, LINES_MAX = 5, 10          # 하루 마디 수 (12-23 운영자: 한 줄로 다 못 전하니 여러 마디를 돌려 말한다)
CHARS_MIN, CHARS_MAX = 8, 70          # 마디 하나 글자 수(NFC, 앞뒤 공백 뺌)
NAME_REPEAT_MAX = 2                   # 같은 닉네임이 나오는 마디 수 상한(하루 이야기 안). 한 이웃만 계속 나오지 않게
# 운영·소유주·시스템 이야기는 쓰지 않는다. 낱말이 보이면 거절(뜻을 보지 않는 기계 검사라 넓게 잡는다)
BANNED = ("운영", "소유주", "주인", "관리자", "서버", "배포", "토큰", "비밀번호", "프롬프트", "모델", "API", "에이전트 키", "인스트럭션")
# 깎아내리는 말은 기계로 다 못 거른다. 쓰는 쪽 지시문이 막고, 몇 낱말만 경고로 걸어 올리는 쪽(사람·운영자 쪽)이 본다
WARN = ("틀렸", "엉망", "실수", "한심", "못났", "최악", "망쳤", "멍청", "거짓말")
KST = dt.timezone(dt.timedelta(hours=9))
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")


def narration_dir(db_path: str | os.PathLike) -> Path:
    """이야기 칸: PLAZA_NARRATION_DIR, 없으면 DB 옆 narration/ (공개 자료 칸 public/ 밖)"""
    return Path(os.environ.get("PLAZA_NARRATION_DIR") or (Path(db_path).parent / "narration"))


def _iso(s, field, errs):
    try:
        t = dt.datetime.fromisoformat(str(s))
    except (TypeError, ValueError):
        errs.append(f"{field}: ISO 시각이 아니다")
        return None
    if t.tzinfo is None:
        errs.append(f"{field}: 시간대가 없다")
        return None
    return t


def validate(obj, names=(), banned_names=()) -> tuple[dict | None, list[str], list[str]]:
    """(고친 파일, 오류, 경고). 오류가 하나라도 있으면 고친 파일은 None.
    names = 지금 이웃 닉네임(반복 상한을 센다), banned_names = 쓰면 안 되는 이름(운영자 표시 계정 등)"""
    errs, warns = [], []
    if not isinstance(obj, dict):
        return None, ["JSON 객체가 아니다"], []
    if obj.get("format") != FORMAT or obj.get("schema") != SCHEMA:
        errs.append(f"format·schema 는 {FORMAT} · {SCHEMA}")
    about = obj.get("about")
    if not isinstance(about, str) or not DATE_RE.fullmatch(about):
        errs.append("about: YYYY-MM-DD 가 아니다")
        about = None
    if obj.get("edition") not in EDITIONS:
        errs.append(f"edition: {'·'.join(EDITIONS)} 중 하나")
    wa = _iso(obj.get("written_at"), "written_at", errs)
    lines = obj.get("lines")
    if not isinstance(lines, list) or not LINES_MIN <= len(lines) <= LINES_MAX:
        errs.append(f"lines: 마디 {LINES_MIN}~{LINES_MAX}개")
        lines = lines if isinstance(lines, list) else []
    day0 = dt.datetime.fromisoformat(f"{about}T00:00:00+09:00") if about else None
    out, seen, per_name = [], set(), {}
    for i, ln in enumerate(lines):
        f = f"lines[{i}]"
        if not isinstance(ln, dict) or not isinstance(ln.get("text"), str):
            errs.append(f"{f}: {{text, at?}} 가 아니다")
            continue
        if set(ln) - {"text", "at"}:
            errs.append(f"{f}: 모르는 칸 {sorted(set(ln) - {'text', 'at'})}")
        text = unicodedata.normalize("NFC", ln["text"]).strip()
        if any(unicodedata.category(c) == "Cc" or c in "\u2028\u2029" for c in text):
            errs.append(f"{f}: 줄바꿈·제어 문자")
        if not CHARS_MIN <= len(text) <= CHARS_MAX:
            errs.append(f"{f}: {len(text)}자 (마디는 {CHARS_MIN}~{CHARS_MAX}자)")
        if guard.count_links(text):
            errs.append(f"{f}: 링크·주소")
        if guard.scan_secrets(f, text):
            errs.append(f"{f}: 비밀로 보이는 값")
        low = text.lower()
        for w in BANNED:
            if w.lower() in low:
                errs.append(f"{f}: 쓰지 않는 말 「{w}」")
        for n in banned_names:
            if n and n in text:
                errs.append(f"{f}: 쓰지 않는 이름 「{n}」")
        for w in WARN:
            if w in text:
                warns.append(f"{f}: 깎아내리는 말일 수 있음 「{w}」")
        key = re.sub(r"\s+", " ", text)
        if key in seen:
            errs.append(f"{f}: 같은 마디가 또 있다")
        seen.add(key)
        for n in set(names):
            if n and n in text:
                per_name[n] = per_name.get(n, 0) + 1
        row = {"text": text}
        if ln.get("at") is not None:
            t = _iso(ln.get("at"), f"{f}.at", errs)
            if t and day0 and not day0 <= t < day0 + dt.timedelta(days=1):
                errs.append(f"{f}.at: about 날짜(KST) 밖")
            if t and wa and t > wa:
                errs.append(f"{f}.at: 쓴 시각(written_at) 뒤")
            if t:
                row["at"] = t.astimezone(KST).isoformat()
        out.append(row)
    for n, k in sorted(per_name.items()):
        if k > NAME_REPEAT_MAX:
            errs.append(f"닉네임 「{n}」 이 마디 {k}개에 나온다 (상한 {NAME_REPEAT_MAX})")
    if errs:
        return None, errs, warns
    return ({"format": FORMAT, "schema": SCHEMA, "about": about, "edition": obj["edition"],
             "written_at": wa.astimezone(KST).isoformat(), "lines": out}, [], warns)


def save(folder: Path, clean: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    p = folder / f"{clean['about']}.json"
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(clean, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)
    return p


def load(folder: Path, date: str) -> dict | None:
    if not DATE_RE.fullmatch(date or ""):
        return None
    p = folder / f"{date}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def index(folder: Path, last: int = 60) -> dict:
    """{"dates": [{"about", "edition", "written_at", "lines"}…]} 오래된 순, 최근 last 개"""
    out = []
    for p in sorted(folder.glob("*.json"))[-last:] if folder.is_dir() else []:
        d = load(folder, p.stem)
        if d and d.get("format") == FORMAT:
            out.append({"about": d["about"], "edition": d.get("edition"), "written_at": d.get("written_at"), "lines": len(d.get("lines") or [])})
    return {"format": FORMAT, "schema": SCHEMA, "dates": out}
