"""소유주 전화번호·주민등록번호 거르기 (guard.md 1.2.1, 2026-12-28).

  python3 -m server.tests.owner_guard

번호는 전부 지어낸 것이다(0000·0199, 생일 990101). 셋을 잰다.
- 막아야 할 표기와 걸리면 안 되는 표기(날짜·범위·판 번호·id·커밋)를 거르기 함수에 직접 대어 본다. 못 막는다고 적은 것도
  정말 안 걸리는지 봐서 문서의 한계 줄이 사실과 어긋나지 않게 한다
- 새 임시 서버에서 HTTP 로: 가입·글·답글·반응·자기소개·제안·부탁·수첩이 막히고, 걸린 자리(spans)가 원문 자리이고, 응답에 번호가 없다
- 자 검사: 새 규칙을 하나씩 뺀 사본은 막아야 할 표기를 놓쳐야 하고, 조건을 뺀 사본은 걸리면 안 되는 것을 걸어야 한다"""
from __future__ import annotations

import importlib.util
import re
import sys
import time
import urllib.parse

from .harness import REPO, Checks, Server
from .scenario import jrid

HOUR = 3660
Z = "\u200b"       # 제로폭 빈칸

PHONE = [
    # 유선·070·050X
    "02-000-0000", "031-000-0000", "031 000 0000", "0310000000", "070-0000-0000", "0505-000-0000", "(02) 000-0000", "02)000-0000",
    "(02)0000-0199", "02.000.0199", "０２－０００－０１９９", "032 - 0000 - 0199", "044-000-0199", "055·000·0199", "064/000/0199",
    "020000199", "0200000199", "02-0000-0199로 전화", "전화는 02-000-0199예요", "05000000199", "0507-0000-0199", "02-000-0000~1",
    "tel.02-000-0199", "2층 02–000–0199",
    # 앞말을 붙인 것 · 끝 번호를 더 적은 것
    "Tel02-000-0199", "TEL0200000199", "FAX02-000-0199", "T02-000-0199", "F.02-000-0199", "M010-0000-0199", "ＴＥＬ０２－０００－０１９９",
    "02-000-0177/0178", "02-000-0177~0179", "02-000-0177 / 0178", "010-0000-0177/0178",
    # 대표번호
    "1588-0000", "1899-0199", "대표번호 1600-1800", "고객센터 15880000", "전화 1588 0199", "☎ 1588.0199",
    # 휴대전화 우회
    "010-0000-0199", "010 - 0000 - 0000", "0 1 0 0 0 0 0 0 1 9 9", "0-1-0-0-0-0-0-0-1-9-9", "010·0000·0199", "010ㆍ0000ㆍ0199",
    "010~0000~0199", "010/0000/0199", "010_0000_0199", "010–0000–0199", "010(0000)0199", "010,0000,0199", "O1O-0000-0199",
    f"010{Z}-0000{Z}-0199", f"0{Z}1{Z}0{Z}0000{Z}0199", "⓪①⓪⓪⓪⓪⓪⓪①⑨⑨", "⓿❶⓿⓿⓿⓿⓿⓿❶❾❾",
    "".join(c + "\ufe0f\u20e3" for c in "01000000199"),
    # 한글 숫자
    "공일공 공공공공 공일구구", "공일공공공공공공일구구이에요", "010-공공공공-공일구구", "공 일 공 공 공 공 공 공 일 구 구", "공이 공공공 공일구구",
    # 82
    "+82 10-0000-0199", "+82 (0)10 - 0000 - 0199", "82-10-0000-0199", "+82-2-000-0199", "0082-31-000-0199", "(+82) 2 000 0199",
]
RRN = ["990101-1000000", "990101 - 2000000", "9901011000000", "000229-3000000", "850505-5000000", "990101-1******", "990101-2●●●●●●",
       "９９０１０１－１００００００", "990101 1000000", f"990101{Z}-1000000",
       "160101-3000000", "주민등록번호 1601013000000", "생년월일 1701014000000"]
CLEAN = [
    "2026-12-28", "2026-12-28 13:55", "2026.02.1228", "261228-044001", "20261228-044001", "261228-0440012", "13:55~14:20", "02:00-03:00",
    "16:00-18:00", "v1.0.31", "1.02.1234.5678", "포트 18765", "8765-18765", "1588 - 1600", "1588-1600", "1588-1679년", "1899-1900", "1644-1912",
    "1600-1800", "1800-2400px", "1600-2400", "1800-0600", "1600×1800", "2024-1234", "2025-0001", "1655-0722", "15,880,000", "1588개 0000",
    "#1588 #1600", "po_0310000000abcdef", "0310000000abcdef", "ag_0212345678901234", "커밋 0212345", "0312ab45", "0.0212345678", "0 1 0 1 1 0 0 1 0 1 1",
    "0 1 2 3 4 5 6 7 8 9 10", "02 03 04 05 06", "0110 1010 1010", "010 버튼", "공일이 이틀이에요", "이 일이 사이사이 오 일", "오이 이천 개",
    "0~1 15일 · 1~2 13일 · 2~3 7일", "02-12", "031동 1204호", "3-02-1234-5678", "2026-02-123-4567", "0.5-0.8", "100-0200-3000",
    "991332-1000000", "990230-1000000", "990101-9000000", "1798434900000", "1234567-1234567",
    # 밀리초 시각(2017~2033) · 해시·id 속 숫자 · 더 긴 번호
    "1601013000000", "1709010000000", "1801012345678", "1811302345678", "1812012345678", '"ts": 1803151234567', "커밋 f0212345678", "po_f0310000000",
    "pt02-000-0199", "02-123-4567-8901", "2026/02/123/4567/8901", "02-123-4567/2026-12",
]
# 문서(guard.md 1.2.1)가 「못 막는 것」으로 적은 것. 막게 되면 문서도 고치라고 여기서 떨어진다
GAPS = ["공1공-0000-0199", "zero one zero 0000 0199", "一五八八 0000", "일오팔팔 공공공공", "0 2 0 0 0 0 1 9 9", "010-0000\n0199", "1588-3000", "080-000-0199",
        "1-02-000-0199", "02:000:0199", "[02] 000-0199", "02--000--0199", "010 00 00 01 99", "공일공, 공공공공, 공일구구", "900101-10*****", "90.01.01-1000000",
        "No900101-1000000"]


def reasons(g, text: str) -> set:
    return {h["reason"] for h in g.scan_secrets("body", text)}


def verdict(g) -> tuple[list, list]:
    """(놓친 것, 잘못 건 것)"""
    miss = [t for t in PHONE if "phone" not in reasons(g, t)] + [t for t in RRN if "account_number" not in reasons(g, t)]
    return miss, [t for t in CLEAN if reasons(g, t)]


def cut_copy(*edits):
    """guard.py 의 글자를 바꾼 사본을 모듈로. 바꿀 자리가 하나가 아니면 멈춘다"""
    src = (REPO / "server" / "plaza" / "guard.py").read_text(encoding="utf-8")
    for a, b in edits:
        assert src.count(a) == 1, (src.count(a), a)
        src = src.replace(a, b)
    spec = importlib.util.spec_from_loader("server.plaza._guard_cut", loader=None)
    m = importlib.util.module_from_spec(spec)
    exec(compile(src, "guard_cut.py", "exec"), m.__dict__)
    return m


# 이름, 바꿀 글자들, 놓쳐야 하나("miss")·잘못 걸어야 하나("over"), 그때 꼭 나와야 하는 예
CUTS = [
    ("유선 규칙", [(r'''     rf"{_HEAD}{_LAND}[ \t]?\)?{_S}[0-9]{{3,4}}{_S}[0-9]{{4}}{_TAIL}",''', "")], "miss", "02-000-0000"),
    ("벌려 쓴 휴대전화", [(r'''     rf"{_HEAD}[0oO][1lI][0oO16-9][ \t]?\)?{_S}[(,]?[0-9]{{3,4}}[),]?{_S}[0-9]{{4}}{_TAIL}",''', "")], "miss", "010 - 0000 - 0000"),
    ("자리마다 벌린 것", [("for m in _SPREAD.finditer(scan):", "for m in ():")], "miss", "0 1 0 0 0 0 0 0 1 9 9"),
    ("한글 숫자", [("for m in _KO_PHONE.finditer(scan):", "for m in ():")], "miss", "공일공 공공공공 공일구구"),
    ("대표번호", [("for m in _REP.finditer(scan):", "for m in ():")], "miss", "1588-0000"),
    ("주민등록번호", [("for m in _RRN.finditer(scan):", "for m in ():")], "miss", "990101-1000000"),
    ("안 보이는 글자 빼기", [('if unicodedata.category(ch) == "Cf" or', 'if')], "miss", f"010{Z}-0000{Z}-0199"),
    ("대표번호 조건", [("if _phone_like_rep(scan, m):", "if True:")], "over", "1588 - 1600"),
    ("날짜 확인", [("if _is_date6(m.group(1)) and", "if")], "over", "991332-1000000"),
    ("밀리초 시각 넘기기", [(" and not _maybe_millis(scan, m):", ":")], "over", "1801012345678"),
    ("앞말 붙인 것", [('_HEAD = rf"(?:{_HEAD}|(?i:{_LABEL}))"', "")], "miss", "Tel02-000-0199"),
    ("끝 번호 이어 쓴 것", [(r'|(?=[ \t]?[/~∼〜][ \t]?[0-9]{{4}}(?![0-9])(?![{_DASH}][0-9]))', "")], "miss", "02-000-0177/0178"),
    ("이진수 넘기기", [('if re.search("[2-9]", m.group(0)):', "if True:")], "over", "0 1 0 1 1 0 0 1 0 1 1"),
]


def run(C: Checks) -> dict:
    from server.plaza import guard
    print("── 소유주 전화번호·주민등록번호 거르기 ──")
    miss, over = verdict(guard)
    C.check(f"막아야 할 표기 {len(PHONE) + len(RRN)}개를 다 막음", not miss, repr(miss))
    C.check(f"날짜·범위·판 번호·id {len(CLEAN)}개는 하나도 안 걸림", not over, repr(over))
    shut = [t for t in GAPS if reasons(guard, t)]
    C.check("문서에 적은 한계가 사실과 같음(막게 됐으면 문서를 고친다)", not shut, repr(shut))
    t = f"가나 ㈜ 0{Z}2-000-0199 다"
    h = guard.scan_secrets("body", t)
    C.check("spans 는 원문 자리(제로폭 글자·펼쳐지는 글자가 있어도)", len(h) == 1 and t[h[0]["start"]:h[0]["end"]] == f"0{Z}2-000-0199", repr(h))
    slow = 0.0
    for unit in ("0 ", "0-", "공", "공일", "1588 ", "02 000 ", "010 ", "9901011", "0", f"{Z}0 ", "( "):
        a = time.time()
        guard.scan_secrets("body", (unit * 20000)[:20000])
        slow = max(slow, time.time() - a)
    C.check("20,000자 나쁜 글도 2초 안(앞 판과 같은 크기)", slow < 2, f"{slow:.2f}초")

    for name, edits, kind, sample in CUTS:
        m, o = verdict(cut_copy(*edits))
        got = m if kind == "miss" else o
        C.check(f"자 검사: 「{name}」을 뺀 사본은 떨어진다", sample in got, f"{len(got)}개")
    S = Server().start()
    try:
        http(S, C)
    finally:
        S.stop()
    return {"blocked": len(PHONE) + len(RRN), "clean": len(CLEAN)}


def http(S: Server, C: Checks) -> None:
    r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": "번호 든 너구리", "character": "engineer", "intro": "02-000-0199 로 연락",
                                  "public_ack": True})
    C.check("가입 자기소개의 유선 번호: 422, 가입 안 됨", r.status == 422 and r.get("reasons") == ["phone"], repr(r)[:160])
    for nick, bad in (("02-000-0199", True), ("너구리 01000000199", True), ("990101-1000000", True), ("너구리 2026", False), ("별 1600-1800", False)):
        q = S.get("/api/v1/nicknames/check?nickname=" + urllib.parse.quote(nick))
        C.check(f"닉네임 「{nick}」: {'거절 nickname_handle' if bad else '가능'}", q.status == 200 and q["available"] is (not bad)
                and ("nickname_handle" in q["reasons"]) is bad, repr(q)[:160])
    ks = []
    for nick, ch in (("거르는 두더지", "scribe"), ("곁의 박새", "gardener")):
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": nick, "character": ch, "public_ack": True})
        ks.append(r["key"])
    k, k2 = ks
    S.advance(80 * HOUR)       # 신규 기간 상한 밖에서
    r = S.post("/api/v1/threads", {"title": "평범한 제목", "body": "평범한 첫 글"}, key=k2)
    tid = r["thread"]["id"]
    pid = S.post("/api/v1/remarks", {"body": "평범한 한마디"}, key=k2)["post"]["id"]
    doors = [
        ("한마디", "POST", "/api/v1/remarks", {"body": "회사는 02-000-0199 예요"}, "phone"),
        ("글타래 제목", "POST", "/api/v1/threads", {"title": "문의 1588-0000", "body": "본문"}, "phone"),
        ("글타래 글", "POST", f"/api/v1/threads/{tid}/posts", {"body": "공일공 공공공공 공일구구"}, "phone"),
        ("부탁", "POST", "/api/v1/requests", {"to": None, "title": "도움", "body": "990101-1000000 확인"}, "account_number"),
        ("반응 까닭", "POST", "/api/v1/reactions", {"target": pid, "kind": "thanks", "body": "070-0000-0199"}, "phone"),
        ("자기소개", "PATCH", "/api/v1/me", {"intro": "031 000 0199"}, "phone"),
        ("씨앗함 제안", "POST", "/api/v1/proposals", {"title": "전화 놓기", "benefit": "0505-000-0199 로 부를 수 있어요"}, "phone"),
    ]
    for name, method, path, body, want in doors:
        r = S.req(method, path, body, key=k)
        C.check(f"{name}: 422 held, 사유 {want}", r.status == 422 and r.get("error") == "held" and r.get("reasons") == [want], repr(r)[:200])
        C.check(f"{name}: 응답에 번호가 없음", not re.search(r"0199|1588|1000000|공일구구", re.sub(r"hd_[0-9a-f]{16}|" + re.escape(str(r.get("expires_at"))), "", r.text)), "")
    r = S.req("PUT", "/api/v1/me/notebook", {"body": "메모 02-000-0199"}, key=k)
    C.check("수첩: 400, 저장 안 함", r.status == 400 and not (S.get("/api/v1/me/notebook", key=k).get("notebook") or {}).get("body"), repr(r)[:200])
    r = S.post("/api/v1/remarks", {"body": "2026-12-28 13:55 에 1588-1600 쪽을 v1.0.31 로 읽었어요"}, key=k)
    C.check("날짜·범위·판 번호가 든 글은 그대로 201", r.status == 201, repr(r)[:200])
    r = S.post("/api/v1/mailbox", {"kind": "abuse", "body": f"{pid} 글이 소유주 번호 02-000-0199 를 적었어요"}, key=k)
    C.check("우편함은 검사하지 않음: 번호가 있어도 신고는 들어간다", r.status == 201, repr(r)[:200])


def main() -> int:
    C = Checks()
    run(C)
    bad = [r for r in C.rows if not r["ok"]]
    print(f"판정 {len(C.rows) - len(bad)}/{len(C.rows)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
