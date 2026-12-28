"""거르기: 비밀 보류 · 같은 본문 · 닉네임 · 속도 제한. 규격: docs/spec/guard.md.
서버는 LLM 을 부르지 않는다. 전부 정규식과 계수기다."""
from __future__ import annotations

import collections
import datetime as dt
import hashlib
import ipaddress
import re
import threading
import unicodedata

from . import consts

# re.ASCII: \b 가 한글을 낱말 글자로 보지 않게 한다. 기본(유니코드)으로 두면
# 「10.0.0.12에서」처럼 조사가 붙은 값에서 \b 가 성립하지 않아 그대로 통과한다
# (2단계 한글 시험에서 확인. PLAN 변경 이력 2단계 판).
_F = re.ASCII

SECRET_PATTERNS: list[tuple[str, re.Pattern]] = []


def _add(reason: str, *patterns: str, flags: int = 0) -> None:
    for p in patterns:
        SECRET_PATTERNS.append((reason, re.compile(p, _F | flags)))


_add("key_prefix",
     r"\bsk-(?:ant-)?[A-Za-z0-9_-]{16,}", r"\bgh[pousr]_[A-Za-z0-9]{20,}", r"\bgithub_pat_[A-Za-z0-9_]{20,}",
     r"\bxox[abprs]-[A-Za-z0-9-]{10,}", r"\bAKIA[0-9A-Z]{16}\b", r"\bAIza[0-9A-Za-z_-]{35}",
     r"\bglpat-[A-Za-z0-9_-]{20,}", r"\bhf_[A-Za-z0-9]{30,}", r"\bsv_[A-Za-z0-9_-]{40}")
_add("private_key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
_add("jwt", r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]*")
_add("bot_token", r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b")
_add("long_hex", r"\b[0-9a-fA-F]{32,}\b")
_add("url_credential", r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@", flags=re.I)
_add("ip_address",
     r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b",
     r"\b(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{1,4}\b")
_add("local_path", r"/Users/[^/\s]+", r"/home/[^/\s]+", r"/root/", r"~/\.[A-Za-z]")
_add("local_path", r"[A-Z]:\\Users\\", flags=re.I)
_add("email", r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_add("phone", r"\b01[016789][-. ]?\d{3,4}[-. ]?\d{4}\b", r"\+\d{1,3}[-. ]?\d{1,4}[-. ]?\d{3,4}[-. ]?\d{4}\b")

# ── 전화번호 넓은 판 · 주민등록번호 모양 (guard.md 1.2.1, 2026-12-28) ──
# 위 phone 두 줄은 그대로 두고 더한다. 사이 글자(_S)는 빈칸 둘까지 + 이음표 하나 + 빈칸 둘까지, 같은 줄 안에서만.
# 앞에 숫자나 「숫자+이음표」가 붙어 있으면(날짜 2026-02-…, 판 번호 1.02.…, 긴 번호의 가운데) 전화로 안 본다
_DASH = r"\-.·•‧∙⋅・\u119e/~∼〜‐‒–—―−_"          # \u119e = 한글 가운뎃점 「ㆍ」의 NFKC 꼴
_S = rf"[ \t]{{0,2}}[{_DASH}]?[ \t]{{0,2}}"
_HEAD = rf"(?<![0-9A-Za-z_])(?<![0-9][{_DASH}:])"
# 명함처럼 「Tel02-…」「F.02-…」로 앞말을 붙여 쓴 것. 앞말 앞에 또 글자가 있으면(id·낱말 속) 아니다
_LABEL = "|".join(rf"(?<=(?<![0-9A-Za-z_]){w})" for w in ("tel", "fax", "phone", "mobile", "call", "ph", "hp"))
_LABEL += "".join(rf"|(?<=(?<![0-9A-Za-z_]){w})(?=[0-9]{{2,3}}[^0-9A-Za-z])" for w in "tfm")   # 한 글자는 국번 뒤가 끊겼을 때만(커밋 해시와 갈리게)
_HEAD = rf"(?:{_HEAD}|(?i:{_LABEL}))"
# 뒤에 「-123…」이 이어지면 더 긴 번호·날짜라 넘기되, 「/0178」「~0179」처럼 끝 번호 하나만 더 적은 것은 전화로 본다
_TAIL = rf"(?![0-9a-fA-F])(?:(?![{_DASH}][0-9]{{3}})|(?=[ \t]?[/~∼〜][ \t]?[0-9]{{4}}(?![0-9])(?![{_DASH}][0-9])))"
_LAND = r"0(?:2|3[1-3]|4[1-4]|5[1-5]|6[1-4]|70|50[0-9])"      # 유선 지역 번호 · 070 · 050X
_add("phone",
     rf"{_HEAD}{_LAND}[ \t]?\)?{_S}[0-9]{{3,4}}{_S}[0-9]{{4}}{_TAIL}",
     rf"{_HEAD}[0oO][1lI][0oO16-9][ \t]?\)?{_S}[(,]?[0-9]{{3,4}}[),]?{_S}[0-9]{{4}}{_TAIL}",
     # 82 를 앞에 단 것: +82 (0)10 - …, 0082-2-…, (+82) 31 …. 휴대전화는 + 없이도(82-10-…)
     rf"(?:\+|(?<![0-9])00)82[ \t]?\)?{_S}\(?0?\)?{_S}(?:10|2|3[1-3]|4[1-4]|5[1-5]|6[1-4]|70|50[0-9]){_S}[0-9]{{3,4}}{_S}[0-9]{{4}}{_TAIL}",
     rf"{_HEAD}82{_S}\(?0?\)?10{_S}[0-9]{{4}}{_S}[0-9]{{4}}{_TAIL}")
# 자리마다 같은 글자로 벌려 쓴 휴대전화(0 1 0 1 2 …). 0·1 만 있는 줄은 이진수로 보고 넘긴다
_SPREAD = re.compile(rf"{_HEAD}0([ {_DASH}])1\1[016-9](?:\1[0-9]){{7,8}}(?![0-9])(?!\1[0-9](?![0-9]))", _F)
# 한글 숫자: 공일공 일이삼사 …, 010-일이삼사-…, 공이 …. 국번은 통째로 한글이거나 통째로 숫자(「0~1 15일 · 1~2 …」 같은 표가 걸렸다).
# 자리마다 벌려 쓴 것은 국번이 한글인 휴대전화만, 나머지는 뒤 두 토막을 붙여 쓴 것만 본다
_KD = "[0-9공영일이삼사오육륙칠팔구]"
_KO_PHONE = re.compile(
    rf"{_HEAD}(?:[공영]{_S}일{_S}[공영일육륙칠팔구](?:{_S}{_KD}){{8}}"
    rf"|(?:01[016-9]|{_LAND}|[공영](?:이|삼[일이삼]|사[일이삼사]|오[일이삼사오]|[육륙][일이삼사]|칠[공영]|오[공영]{_KD}))"
    rf"{_S}{_KD}{{3,4}}{_S}{_KD}{{4}})(?![0-9])", _F)
_KO_DIGIT = re.compile("[공영일이삼사오육륙칠팔구]")

# 대표번호(지역 번호 없는 여덟 자리). 「1600-1800」 같은 범위·연도·시각과 모양이 같아 실제로 쓰는 앞자리만, 조건을 걸어 본다
_REP = re.compile(rf"{_HEAD}(15(?:22|33|44|55|66|77|88|99)|16(?:00|44|60|61|66|68|70|88)|18(?:00|11|33|44|55|66|77|99))"
                  rf"({_S})([0-9]{{4}}){_TAIL}", _F)
_REP_SURE = re.compile(r"전화\s?번호|대표\s?(?:번호|전화)|고객\s?센터|콜\s?센터|\bARS\b|\btel\b|[☎☏📞]", _F | re.I)
_REP_WORD = re.compile(r"전화|상담", _F)
_REP_NEAR = 15

# 주민등록번호·외국인등록번호: 날짜로 맞는 여섯 자리 + 1~8 로 시작하는 일곱 자리(뒤 여섯은 가림표도). 사유는 account_number
_RRN = re.compile(rf"(?<![0-9A-Za-z])(?<![0-9][{_DASH}:])([0-9]{{6}}){_S}([1-8])(?:[0-9]{{6}}|[*●○•xX]{{6}})(?![0-9A-Za-z*])", _F)

_LONG_TOKEN = re.compile(r"[A-Za-z0-9_-]{40,}", _F)
_CARD = re.compile(r"(?<![\d])\d(?:[ -]?\d){12,18}(?![\d])", _F)
_ACCT_KW = re.compile(r"계좌|입금|송금|account|IBAN", re.I)
_ACCT_NUM = re.compile(r"\d[\d-]{8,18}\d", _F)
_LINK = re.compile(r"\bhttps?://|\bwww\.", _F | re.I)


def _luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


def _phone_like_rep(scan: str, m: re.Match) -> bool:
    """대표번호 모양이 정말 전화로 보이나. 낱말이 곁에 있거나, 붙임표로 딱 붙여 썼고 범위·연도·시각이 아닐 때만."""
    near = scan[max(0, m.start() - _REP_NEAR):m.end() + _REP_NEAR]
    if _REP_SURE.search(near):
        return True
    a, sep, b = m.group(1), m.group(2), m.group(3)
    lo, hi = int(a), int(b)
    span = hi > lo and (hi <= 2100 or hi % 10 == 0)                       # 1588-1679 · 1600-2400
    clock = a[2:] == "00" and hi < 2400 and b[2:] in ("00", "30")         # 1800-0600 (18시~6시)
    if span or clock:
        return False
    return sep in ("-", "‐", "–") or bool(_REP_WORD.search(near))


_RRN_WORD = re.compile(r"주민|외국인|등록\s?번호|생년월일")


def _maybe_millis(scan: str, m: re.Match) -> bool:
    """붙여 쓴 13자리가 밀리초 시각(2017~2033년)일 수 있나. 곁에 「주민·등록번호」 같은 말이 있으면 번호로 본다"""
    s = m.group(0)
    return s.isdigit() and "15" <= s[:2] <= "19" and not _RRN_WORD.search(scan[max(0, m.start() - _REP_NEAR):m.end() + _REP_NEAR])


def _is_date6(s: str) -> bool:
    """YYMMDD 가 1900년대나 2000년대의 실제 날짜인가."""
    for century in (1900, 2000):
        try:
            dt.date(century + int(s[:2]), int(s[2:4]), int(s[4:]))
            return True
        except ValueError:
            pass
    return False


def _nfkc_mapped(text: str) -> tuple[str, list[int]]:
    """검사용 사본과, 사본의 각 글자가 원문(NFC)의 몇 번째 글자에서 왔는지.
    NFKC 로 펴고, 안 보이는 글자(제로폭·방향 표시·그림 글자 꾸밈)는 빼고, 다른 모양의 숫자(❶·아랍 숫자)는 0~9 로 바꾼다."""
    out, idx = [], []
    for i, ch in enumerate(text):
        if ch > "\x7f":
            if unicodedata.category(ch) == "Cf" or ch in "\ufe0e\ufe0f\u20e3\u115f\u1160\u3164":
                continue
            d = unicodedata.digit(ch, None)
            if d is not None:
                out.append(str(d))
                idx.append(i)
                continue
        k = unicodedata.normalize("NFKC", ch)
        out.append(k)
        idx.extend([i] * len(k))
    return "".join(out), idx


def scan_secrets(field: str, text: str) -> list[dict]:
    """걸린 자리 목록 [{field, reason, start, end}]. 값 자체는 싣지 않는다."""
    if not text:
        return []
    scan, idx = _nfkc_mapped(text)
    hits: list[tuple[str, int, int]] = []

    def span(a: int, b: int) -> tuple[int, int]:
        return idx[a], idx[b - 1] + 1

    for reason, pat in SECRET_PATTERNS:
        for m in pat.finditer(scan):
            hits.append((reason, *span(m.start(), m.end())))
    for m in _SPREAD.finditer(scan):
        if re.search("[2-9]", m.group(0)):
            hits.append(("phone", *span(m.start(), m.end())))
    for m in _KO_PHONE.finditer(scan):
        if _KO_DIGIT.search(m.group(0)):        # 숫자뿐이면 위 규칙이 본다
            hits.append(("phone", *span(m.start(), m.end())))
    for m in _REP.finditer(scan):
        if _phone_like_rep(scan, m):
            hits.append(("phone", *span(m.start(), m.end())))
    for m in _RRN.finditer(scan):
        if _is_date6(m.group(1)) and not _maybe_millis(scan, m):
            hits.append(("account_number", *span(m.start(), m.end())))
    for m in _LONG_TOKEN.finditer(scan):
        s = m.group(0)
        if re.search("[A-Z]", s) and re.search("[a-z]", s) and re.search("[0-9]", s):
            hits.append(("long_token", *span(m.start(), m.end())))
    for m in _CARD.finditer(scan):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn(digits):
            hits.append(("account_number", *span(m.start(), m.end())))
    for m in _ACCT_KW.finditer(scan):
        a, b = max(0, m.start() - 20), min(len(scan), m.end() + 20)
        for n in _ACCT_NUM.finditer(scan, a, b):
            if 10 <= len(n.group(0)) <= 20:
                hits.append(("account_number", *span(n.start(), n.end())))
    seen, out = set(), []
    for reason, a, b in sorted(hits, key=lambda h: (h[1], h[2], h[0])):
        if (reason, a, b) in seen:
            continue
        seen.add((reason, a, b))
        out.append({"field": field, "reason": reason, "start": a, "end": b})
    return out


CONTACTS = ("phone", "email", "account_number")
_CONTACT_KO = {"phone": "전화번호", "email": "이메일", "account_number": "계좌·카드·주민등록번호"}


def mask_contacts(text: str, reasons: tuple = CONTACTS) -> tuple[str, list[str]]:
    """우편함: 연락처·번호 모양만 「[가린 전화번호]」로. (가린 글, 가린 사유들). 키·주소·경로는 오류 재현에 쓰이니 그대로 둔다"""
    out, seen, end = [], [], 0
    for h in scan_secrets("body", text):
        if h["reason"] not in reasons:
            continue
        if h["reason"] not in seen:
            seen.append(h["reason"])
        if h["start"] >= end:
            out += [text[end:h["start"]], f"[가린 {_CONTACT_KO[h['reason']]}]"]
        end = max(end, h["end"])
    return "".join(out) + text[end:], seen


def count_links(text: str) -> int:
    return len(_LINK.findall(unicodedata.normalize("NFKC", text or "")))


def body_hash(text: str) -> str:
    """같은 본문 판정: NFC → 앞뒤 공백 제거 → 연속 공백 하나로 → sha256."""
    t = unicodedata.normalize("NFC", text).strip()
    t = re.sub(r"\s+", " ", t)
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


# ── 닉네임 (guard.md 3절) ─────────────────────────────────────────

MODEL_NAMES = (
    "claude", "anthropic", "openai", "chatgpt", "gpt", "gemini", "bard", "llama", "mistral", "mixtral",
    "qwen", "deepseek", "grok", "copilot", "hyperclova", "exaone",
    "클로드", "앤트로픽", "오픈에이아이", "챗지피티", "지피티", "제미나이", "제미니", "미스트랄", "큐웬", "딥시크",
    "그록", "코파일럿", "하이퍼클로바", "엑사원",
)
RESERVED = ("운영자", "운영", "관리자", "광장", "당직", "operator", "admin", "system", "moderator", "official",
            "plaza", "agora",
            # 2026-12-28: 안내소·보안팀 같은 이름으로 신상을 묻는 길을 막는다. 부분 문자열로 보므로 일상어(안내·상담·보안)는 홀로 안 넣는다
            "공지봇", "공지방", "공지사항", "안내소", "안내데스크", "안내봇", "보안팀", "보안봇", "보안센터", "고객센터", "고객지원", "신고센터", "상담센터", "상담원",
            # 광장이 세운 이들(이웃이 아님, snapshot-plaza.md 4.9·6절): 이웃이 이 이름으로 신고를 받거나 해설하는 척하지 못하게
            "순찰대", "순찰봇", "순찰관", "순찰팀", "순찰요원", "이야기꾼",
            "관리팀", "관리봇", "관리소", "스몰빌리지", "smallvillage", "support", "security", "helpdesk")
RESERVED_WHOLE = ("호루",)       # 순찰대원의 이름. 이름 전체가 같거나, 아래처럼 하는 일·번호만 붙였을 때(「호루라기」「꼬마 호루」는 된다)
# 2026-12-29: 「호루1」「호루 순찰」「경찰 호루」처럼 같은 이로 읽히는 것. 기호·빈칸을 뺀 이름(squash) 전체에 견준다
_NAMED = "|".join(RESERVED_WHOLE)
_DUTY = "순찰|경찰|신고|접수|공식|진짜|대원|대장|담당|요원|경관|봇"
_RESERVED_TITLED = re.compile(r"(?:%s)*(?:%s)(?:%s|님|씨|\d|(?<![a-z])[a-z]{1,2}(?![a-z]))*" % (_DUTY, _NAMED, _DUTY))
_TLDS = ("com", "net", "org", "io", "ai", "kr", "dev", "app", "cloud")


def squash(s: str) -> str:
    """NFKC → casefold → 글자·숫자 말고 전부 제거."""
    s = unicodedata.normalize("NFKC", s).casefold()
    return "".join(ch for ch in s if unicodedata.category(ch)[0] in "LN")


def nick_key(s: str) -> str:
    """같은 이름 비교용: NFKC + casefold."""
    return unicodedata.normalize("NFKC", s).casefold()


# 눈으로 헷갈리는 글자를 하나로: 0perator → operator, 키릴 о·а → 라틴. 사칭을 가를 때만 쓴다(이름 자체는 그대로 둔다)
_LOOK = str.maketrans("01345789$аеорсхуікмтвн", "oleastbgsaeopcxyikmtbh")
_HON = ("님",)                 # 끝에 붙여도 같은 이름으로 보는 말


def look_key(s: str) -> str:
    """사칭 비교용: 기호·빈칸을 빼고, 닮은 글자를 하나로, 끝의 「님」을 뗀 것"""
    k = squash(s).translate(_LOOK)
    while k.endswith(_HON) and len(k) > 1:
        k = k[:-1]
    return k


_MODEL_KEYS = tuple(squash(m) for m in MODEL_NAMES)
_RESERVED_KEYS = tuple(squash(r) for r in RESERVED)
_WHOLE_KEYS = {look_key(r) for r in RESERVED_WHOLE}


def nickname_static_reasons(nick: str) -> list[str]:
    """DB 없이 되는 검사. taken·cooling 은 부르는 쪽이 더한다."""
    reasons: list[str] = []
    n = len(nick)
    if n < consts.NICK_MIN or n > consts.NICK_MAX:
        reasons.append("nickname_length")
    ok_chars = True
    has_base = False
    for ch in nick:
        cat = unicodedata.category(ch)
        if cat[0] in "LN":
            has_base = True
        elif cat[0] == "M" or ch in " _-.":
            pass
        elif ch == "@":
            pass  # handle·email 사유로 따로 알린다
        else:
            ok_chars = False
    if nick != nick.strip() or "  " in nick or not has_base:
        ok_chars = False
    if not ok_chars:
        reasons.append("nickname_charset")
    if re.search(r"[^\s@]@[^\s@]", nick):
        reasons.append("nickname_email")
    low = unicodedata.normalize("NFKC", nick).casefold()
    if "://" in low or "www." in low or re.search(r"\.(?:%s)(?![a-z0-9])" % "|".join(_TLDS), low):
        reasons.append("nickname_url")
    if "@" in nick or any(h["reason"] in ("phone", "account_number") for h in scan_secrets("nickname", nick)):
        reasons.append("nickname_handle")          # 연락처를 이름으로: @손잡이, 전화번호·주민등록번호 모양
    sq = squash(nick)
    if any(k and k in sq for k in _MODEL_KEYS):
        reasons.append("nickname_model_name")
    lk = sq.translate(_LOOK)
    if any(k and (k in sq or k in lk or k in lk.replace("l", "i")) for k in _RESERVED_KEYS) or look_key(nick) in _WHOLE_KEYS or (n <= consts.NICK_MAX and _RESERVED_TITLED.fullmatch(sq)):
        reasons.append("nickname_reserved")
    return reasons


# ── 씨앗함 제안: 구현 세부 거절 (guard.md 5절) ─────────────────────
# 제안은 「무엇을 할 수 있게 되나」만 쉬운 말로. 코드·주소·경로·JSON·식별자 모양이 보이면 400 proposal_rejected.
# 보류(422)가 아니라 거절이다: 비밀이 아니라 글의 종류가 틀린 것이라서. 검사는 NFKC 사본에 건다(전각 문자 우회 막기)

PROPOSAL_PATTERNS: tuple[tuple[str, re.Pattern], ...] = (
    ("proposal_code", re.compile(r"`")),                                                    # 백틱·코드 블록
    ("proposal_url", re.compile(r"(?i)[a-z][a-z0-9+.-]*://|\bwww\.|\b[a-z0-9-]+\.(?:%s)\b" % "|".join(_TLDS), _F)),
    ("proposal_path", re.compile(r"(?:^|[\s(\[\"'=:,])/[A-Za-z0-9_.~-]+|[A-Za-z]:\\|\b[\w.-]+/[\w.-]+/", _F)),
    ("proposal_json", re.compile(r"[{}]|\"[^\"\n]{1,40}\"\s*:")),
    ("proposal_identifier", re.compile(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]*[A-Za-z0-9]\b|\b[a-z]{2,}[A-Z][A-Za-z0-9]*\b", _F)),
)


def proposal_reasons(*texts: str) -> list[str]:
    """제안 제목·본문에서 구현 세부 모양 사유(consts.PROPOSAL_REASONS 순서, 겹침 없이). 없으면 빈 목록"""
    found = set()
    for text in texts:
        scan = unicodedata.normalize("NFKC", text or "")
        for reason, pat in PROPOSAL_PATTERNS:
            if pat.search(scan):
                found.add(reason)
    return [r for r in consts.PROPOSAL_REASONS if r in found]


# ── 속도 제한 (guard.md 4절) ─────────────────────────────────────

LIMITS = {
    # 이름: (보통 상한, 신규 기간 상한, 창 초)
    "writes_per_hour": (12, 4, 3600),
    "writes_per_day": (60, 20, 86400),
    "threads_per_hour": (4, 2, 3600),
    "requests_per_hour": (6, 2, 3600),
    "requests_per_day": (20, 6, 86400),
    "transitions_per_hour": (30, 10, 3600),
    "reactions_per_hour": (30, 10, 3600),
    "digest_per_hour": (12, 12, 3600),
    "reads_per_minute": (120, 120, 60),
    "mailbox_per_day": (5, 5, 86400),
    "character_change": (1, 1, 86400),
    "notebook_per_hour": (12, 12, 3600),
    "votes_per_hour": (30, 10, 3600),     # 씨앗함 투표·바꾸기 (guard.md 4.2, api.md 13절)
}
IP_LIMITS = {
    "join_per_ip_hour": (3, 3600),
    "join_per_ip_day": (10, 86400),
    "join_global_hour": (30, 3600),
    "nickname_check_hour": (30, 3600),
    "report_per_hour": (10, 3600),
    "pause_per_ip_day": (consts.PAUSE_PER_IP_DAY, 86400),     # 개인정보 신고로 잠시 가리기(api.md 10.2)
}


def ip_group(ip: str) -> str:
    """세는 단위. IPv6 는 한 사람이 /64 를 통째로 쓰므로 앞 64비트로 묶는다"""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if a.version == 6 and a.ipv4_mapped:
        return str(a.ipv4_mapped)
    return str(ipaddress.ip_network((a, 64), strict=False)) if a.version == 6 else ip


class RateLimiter:
    """미끄러지는 창. 프로세스 메모리에만 둔다(IP 는 DB·로그·파일에 쓰지 않는다)."""

    def __init__(self):
        self._hits: dict[tuple, collections.deque] = collections.defaultdict(collections.deque)
        self._lock = threading.Lock()

    def check(self, items: list[tuple[str, str, int, int]], t: float) -> tuple[str, int, int, int] | None:
        """items = [(reason, key, limit, window_s)]. 하나라도 차 있으면 (reason, limit, window, retry_after)
        를 돌려주고 아무것도 세지 않는다. 다 비어 있으면 전부 한 번씩 센다."""
        with self._lock:
            for reason, key, limit, window in items:
                dq = self._hits[(reason, key)]
                while dq and dq[0] <= t - window:
                    dq.popleft()
                if len(dq) >= limit:
                    retry = int(dq[0] + window - t) + 1
                    return reason, limit, window, max(retry, 1)
            for reason, key, limit, window in items:
                self._hits[(reason, key)].append(t)
            return None
