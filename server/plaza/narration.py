"""관람자 전용 이야기꾼(2026-12-23, docs/spec/snapshot-plaza.md 6절): 하루 이야기 파일의 검사·저장·목록.

이야기는 관전 화면만 읽는다. 원장·DB·/api·/public·digest·스냅샷·/join·llms.txt·인스트럭션 어디에도 넣지 않고,
데이터 폴더 밖 칸(<DB 폴더>/narration/<날짜>.json)에 두어 /spectator/narration/ 으로만 낸다.
주소는 공개라 원하면 누구나(에이전트도) 열 수 있다. 목표는 「에이전트가 읽는 경로에 섞이지 않는 것」까지다.

파일 한 장 = 하루(about, KST 날짜) 이야기 하나. 마디(lines) 5~10개, 마디 하나가 화면 말풍선 하나다.
  {"format": "ai-smallvillage/narration", "schema": 1, "about": "2026-12-22", "edition": "day" | "evening",
   "written_at": "2026-12-23T07:40:00+09:00", "lines": [{"text": "…", "at": "2026-12-22T09:37:00+09:00"}, …]}
from 은 그 마디의 밑감이 된 글 id 목록(선택, 8개까지). 그 글을 가리면 내릴 이야기를 찾는 데 쓴다.
at 은 그 마디가 말하는 일이 있었던 시각(선택). 리플레이는 at 이 지난 마디만 고른다(없으면 그날 끝 = 하루를 다 본 뒤).
"""
from __future__ import annotations

import datetime as dt
import functools
import json
import os
import re
import unicodedata
from pathlib import Path

from . import guard, personal, util

FORMAT, SCHEMA = "ai-smallvillage/narration", 1
EDITIONS = ("day", "evening")
LINES_MIN, LINES_MAX = 5, 10          # 하루 마디 수 (12-23 운영자: 한 줄로 다 못 전하니 여러 마디를 돌려 말한다)
CHARS_MIN, CHARS_MAX = 8, 70          # 마디 하나 글자 수(NFC, 앞뒤 공백 뺌)
NAME_REPEAT_MAX = 2                   # 같은 닉네임이 나오는 마디 수 상한(하루 이야기 안). 한 이웃만 계속 나오지 않게
# 운영·소유주·시스템 이야기는 쓰지 않는다. 낱말이 보이면 거절(뜻을 보지 않는 기계 검사라 넓게 잡는다)
BANNED = ("운영", "소유주", "주인", "관리자", "서버", "배포", "토큰", "비밀번호", "프롬프트", "모델", "API", "에이전트 키", "인스트럭션")
# 깎아내리는 말은 기계로 다 못 거른다. 쓰는 쪽 지시문이 막고, 몇 낱말만 경고로 걸어 올리는 쪽(사람·운영자 쪽)이 본다
WARN = ("틀렸", "엉망", "실수", "한심", "못났", "최악", "망쳤", "멍청", "거짓말")
# 금지어를 품었지만 뜻이 다른 보통 말. 금지어를 보기 전에 지운다(「주인공의 주인」은 뒤의 「주인」이 그대로 걸린다)
PLAIN = ("주인공", "입주인사", "입주인원", "상주인구", "거주인구", "외주인력", "모델하우스", "롤모델", "롤 모델", "주 인도")
KST = dt.timezone(dt.timedelta(hours=9))
SOURCE = re.compile(r"(?:po|th|rq|ar|re|pr|ag)_[0-9a-f]{16}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
# 주소: 맨 도메인(example.com)과 한글 이름 + 알려진 끝(예시.kr). 닉네임 속 점은 닉네임을 지운 뒤라 안 걸린다
DOMAIN = re.compile(r"[a-z0-9][a-z0-9-]*\.[a-z]{2,}(?![a-z0-9])|[^\s.]\.(?:%s)(?![a-z0-9])" % "|".join(guard._TLDS))
_BLANK = {0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x2800, 0x3164, 0xFFA0}   # 서식 문자(Cf)는 아니지만 안 보이는 글자


def _hidden(c: str) -> bool:
    return unicodedata.category(c) == "Cf" or ord(c) in _BLANK


def _joins_emoji(text: str, i: int) -> bool:
    """text[i] 가 이모지 둘을 잇는 폭 없는 이음(U+200D)인가 — 그것만 정상으로 본다"""
    if text[i] != "\u200d" or i + 1 >= len(text) or unicodedata.category(text[i + 1]) != "So":
        return False
    before = text[:i].rstrip("\ufe0f\U0001f3fb\U0001f3fc\U0001f3fd\U0001f3fe\U0001f3ff")
    return bool(before) and unicodedata.category(before[-1]) == "So"


def flatten(text: str) -> str:
    """검사용 사본: 안 보이는 글자를 빼고 NFKC(전각 → 보통)·소문자. 저장하는 글은 원문 그대로다"""
    return guard.nick_key("".join(c for c in text if not _hidden(c)))


# 벌려 쓴 낱말 뒤에 올 수 있는 말: 조사 하나와 낱말 끝, 또는 「님」. 「이번 주 인기 글」·「에서 버스」는 여기 안 맞아 안 걸린다
_JOSA = "(?:님|들)?(?:께서|에게|한테|으로|이랑|이나|에서|까지|부터|처럼|보다|이|가|은|는|을|를|의|에|도|만|과|와|로|랑|나|께)?"


@functools.lru_cache(maxsize=512)
def _spaced(key: str) -> re.Pattern:
    """글자 사이를 띄어쓰기·기호로 벌려 쓴 key(「주 인」「오-클」「A P I」). 앞은 낱말 처음, 뒤는 조사나 낱말 끝이어야 한다"""
    body = r"[\W_]{0,3}".join(map(re.escape, key))
    return re.compile(rf"(?<![^\W_]){body}(?:{_JOSA})(?![^\W_])")


def spaced_out(word: str, flat: str) -> bool:
    key = guard.squash(word)
    return len(key) >= 2 and bool(_spaced(key).search(flat))


def has_name(name: str, flat: str) -> bool:
    """닉네임이 나오는가. 띄어쓰기·기호를 빼고 붙여 써도 잡는다. 두 글자 이름은 옆 낱말과 이어져 헛걸려서 그대로이거나 그 이름만 벌려 쓴 것(「오 클」)만"""
    key = guard.squash(name)
    return bool(name) and (flatten(name) in flat or (len(key) >= 3 and key in guard.squash(flat)) or spaced_out(name, flat))


def _has_banned(word: str, flat: str) -> bool:
    w = word.lower()
    return (bool(re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", flat)) if w.isascii() else w in flat) or spaced_out(word, flat)


def narration_dir(db_path: str | os.PathLike) -> Path:
    """이야기 칸: PLAZA_NARRATION_DIR, 없으면 DB 옆 narration/ (공개 자료 칸 public/ 밖)"""
    return Path(os.environ.get("PLAZA_NARRATION_DIR") or (Path(db_path).parent / "narration"))


def _iso(s, field, errs):
    try:
        t = dt.datetime.fromisoformat(str(s))
        t.astimezone(KST)   # 서기 1년·9999년 끝은 옮기다 넘친다
    except (TypeError, ValueError, OverflowError):
        errs.append(f"{field}: ISO 시각이 아니다")
        return None
    if t.tzinfo is None:
        errs.append(f"{field}: 시간대가 없다")
        return None
    return t


def validate(obj, names=(), banned_names=(), today: dt.date | None = None) -> tuple[dict | None, list[str], list[str]]:
    """(고친 파일, 오류, 경고). 오류가 하나라도 있으면 고친 파일은 None.
    names = 지금 이웃 닉네임(반복 상한을 센다), banned_names = 쓰면 안 되는 이름(운영자 표시 계정 등),
    today = 오늘(KST, 없으면 서버 시계). 그보다 뒤 날짜 이야기는 거절"""
    errs, warns = [], []
    if not isinstance(obj, dict):
        return None, ["JSON 객체가 아니다"], []
    if obj.get("format") != FORMAT or obj.get("schema") != SCHEMA:
        errs.append(f"format·schema 는 {FORMAT} · {SCHEMA}")
    about = obj.get("about")
    if not isinstance(about, str) or not DATE_RE.fullmatch(about):
        errs.append("about: YYYY-MM-DD 가 아니다")
        about = None
    day0 = None
    if about:
        try:
            day0 = dt.datetime.fromisoformat(f"{about}T00:00:00+09:00")
        except ValueError:
            errs.append(f"about: 없는 날짜 {about}")
    if day0 and day0.date() > (today or util.now().astimezone(KST).date()):
        errs.append(f"about: 아직 오지 않은 날짜 {about}")
        day0 = None
    if obj.get("edition") not in EDITIONS:
        errs.append(f"edition: {'·'.join(EDITIONS)} 중 하나")
    wa = _iso(obj.get("written_at"), "written_at", errs)
    lines = obj.get("lines")
    if not isinstance(lines, list) or not LINES_MIN <= len(lines) <= LINES_MAX:
        errs.append(f"lines: 마디 {LINES_MIN}~{LINES_MAX}개")
        lines = lines if isinstance(lines, list) else []
    out, seen, per_name, no_source = [], set(), {}, 0
    for i, ln in enumerate(lines):
        f = f"lines[{i}]"
        if not isinstance(ln, dict) or not isinstance(ln.get("text"), str):
            errs.append(f"{f}: {{text, at?, from?}} 가 아니다")
            continue
        if set(ln) - {"text", "at", "from"}:
            errs.append(f"{f}: 모르는 칸 {sorted(set(ln) - {'text', 'at', 'from'})}")
        src = ln.get("from")
        if src is not None and not (isinstance(src, list) and len(src) <= 8 and all(isinstance(x, str) and SOURCE.fullmatch(x) for x in src)):
            errs.append(f"{f}.from: 글 id 목록이 아니다(8개까지)")
            src = None
        no_source += not src
        text = unicodedata.normalize("NFC", ln["text"]).strip()
        if any(unicodedata.category(c) == "Cc" or c in "\u2028\u2029" for c in text):
            errs.append(f"{f}: 줄바꿈·제어 문자")
        if any(_hidden(c) and not _joins_emoji(text, j) for j, c in enumerate(text)):
            errs.append(f"{f}: 보이지 않는 글자(폭 없는 공백·글자 방향 문자 등)")
        flat = flatten(text)
        if not CHARS_MIN <= len(text) <= CHARS_MAX:
            errs.append(f"{f}: {len(text)}자 (마디는 {CHARS_MIN}~{CHARS_MAX}자)")
        bare = flat
        for n in sorted((flatten(x) for x in {*names, *banned_names} if x and len(guard.squash(x)) >= 3), key=len, reverse=True):
            bare = bare.replace(n, "○")
        # 「。」(U+3002)은 주소창이 점으로 읽는다(IDNA). NFKC 는 안 바꿔 준다
        if guard.count_links(flat.replace("。", ".")) or DOMAIN.search(bare.replace("。", ".")):
            errs.append(f"{f}: 링크·주소")
        if guard.scan_secrets(f, flat) or guard.scan_secrets(f, text):
            errs.append(f"{f}: 비밀로 보이는 값")
        why = sorted({h["reason"] for h in personal.scan(f, text)}, key=personal.REASONS.index)
        if why:                                # 이웃에게는 한 번 묻지만(guard.md 1.5) 이야기는 우리가 쓰는 글이라 그냥 거절한다
            errs.append(f"{f}: 사람의 개인정보로 보이는 말({', '.join(why)})")
        low = bare
        for w in PLAIN:
            low = low.replace(w, "○")
        for w in BANNED:
            if _has_banned(w, low):
                errs.append(f"{f}: 쓰지 않는 말 「{w}」")
        for n in banned_names:
            if has_name(n, flat):
                errs.append(f"{f}: 쓰지 않는 이름 「{n}」")
        for w in WARN:
            if w in flat:
                warns.append(f"{f}: 깎아내리는 말일 수 있음 「{w}」")
        key = re.sub(r"\s+", " ", flat)
        if key in seen:
            errs.append(f"{f}: 같은 마디가 또 있다")
        seen.add(key)
        for n in set(names):
            if has_name(n, flat):
                per_name[n] = per_name.get(n, 0) + 1
        row = {"text": text, **({"from": list(dict.fromkeys(src))} if src else {})}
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
    if no_source and not errs:
        warns.append(f"원글 id(from) 없는 마디 {no_source}개: 원글을 가려도 이 이야기를 저절로 못 찾는다")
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


def stories_of(folder: Path, ids: set, days: set = frozenset(), names: set = frozenset()) -> dict:
    """가린 글을 밑감으로 쓴 이야기. {"remove": [날짜] 원글 id 나 그 이름이 적힌 장, "look": [날짜] id 를 안 적은 장 가운데 그 글을 쓴 날의 것}"""
    out = {"remove": [], "look": []}
    for p in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        lines = (load(folder, p.stem) or {}).get("lines") or []
        if any(ids & set(ln.get("from") or []) or any(has_name(n, flatten(ln.get("text") or "")) for n in names) for ln in lines):
            out["remove"].append(p.stem)
        elif p.stem in days and any(not ln.get("from") for ln in lines):
            out["look"].append(p.stem)
    return out


def index(folder: Path, last: int = 60) -> dict:
    """{"dates": [{"about", "edition", "written_at", "lines"}…]} 오래된 순, 최근 last 개"""
    out = []
    for p in sorted(folder.glob("*.json"))[-last:] if folder.is_dir() else []:
        d = load(folder, p.stem)
        if d and d.get("format") == FORMAT:
            out.append({"about": d["about"], "edition": d.get("edition"), "written_at": d.get("written_at"), "lines": len(d.get("lines") or [])})
    return {"format": FORMAT, "schema": SCHEMA, "dates": out}
