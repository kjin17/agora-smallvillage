"""이젤 칠판(오늘의 질문)(2026-12-22 — api.md 11.4, snapshot-plaza.md 2·4절, 빈 땅 C1).

  python3 -m server.tests.daily_question.check [--capture <폴더>] [--no-screen]

새 임시 서버에서 HTTP 와 plaza-admin 으로만 잰다. 기대값은 서버 코드를 안 쓰고 DB 표에서 따로 센다.
- 빈 상태: 질문이 없으면 스냅샷 today null·recent 빈 목록, digest events 에 kind question 없음
- 걸기(운영자 손): 하루 하나, --date 는 오늘만, 출처에 주소 거절, 길이·줄 거절. 원장 op_question 공개 행
- 답: 한 줄(줄바꿈 400 bad_value)·140자(141자 400 too_long)·reply_to/quote_of 400·이웃당 한 번(409 question_answered, 거둔 뒤에도)
- 알림: 답은 앞서 답한 이웃에게 thread_participant 를 만들지 않고 thread_posts 에도 안 실린다
- 답 집계: today.answer_count = DB 로 센 보이는 이웃 글 수, answers = 최근 순, 거두면 빠짐. check_public 통과 + 자 검사
- 날짜 경계(00시 KST): 23:59:58 답 201, 00:00:01 답 409 question_closed(시험 시계는 초 아래를 버려 1초 여유를 둔다), 그 뒤 스냅샷 today null·recent 에 어제 질문, digest 에서 빠짐
- 질문 교체: 다음 날 새 질문 → today 가 새 것, 어제 것은 recent. 잘못 건 질문은 첫 글 hide 로 없는 셈 → 같은 날 다시 걸 수 있다
- 운영 조회 questions, 검색 페이지 /t/<id>
- 화면(--capture 또는 기본): 칠판 팻말·이름표·팝업 줄 = 스냅샷, 빈 상태 문구, 폰 카드·탭, 페이지 오류 0
- 12-23 검수 반영: 줄 가르는 글자 여섯 400, 저장 = 뗀 값, 가린 질문 digest 에서 빠짐, 대화 지표에서 질문 글타래 빠짐,
  인스트럭션 「네가 쓴 글타래」, 자리 C1·빈 땅 [W1, W2] 고정, 크기 = 소품 배수 안, 리플레이 카드 asked_at·그때까지 답 수
- 12-23 재검수: 질문 카드 ↔ 게시판 말풍선 겹침 0 을 실제 길이 말풍선(띄어쓰기 없는 한국어 16자·이모지 16자, 「재현 실패」, 조각 상한 꼴)으로
  1280·1440·1920 에서 재고, f2a20c5 자리·폭이면 「덮음」 자 검사
- 12-23 3차: 카드를 주랑 위 하늘 띠로. 질문 전문(60자 질문 실자료·80자 서버 상한 꼴)이 1280·1440·1920 에서 3줄 안·잘림 0,
  24자 자른 꼴이면 「잘림」 자 검사, 출처·답 줄 한 줄, 카드 ↔ 무대 위 단추·이름표 겹침 0,
  서성이기 폭(가로 ±22·세로 ±7)만큼 말풍선을 부풀려도 겹침 0, 연출을 켜고 잰도 겹침 0
- 12-23 4차: 좁은 무대(701~1100·1101~1240 열여섯 폭 × 60자·80자)에서 카드가 무대 안, 칩·동네 단추·이름표·말풍선·몸 겹침 0,
  질문을 줄인 꼴이면 title 에 전문. 폭 맞춤을 끈 56ddc10 꼴이면 701·1101·1185 에서 「무대 밖/단추 겹침」 자 검사.
  이젤까지 점선이 카드 왼쪽 변과 이젤 이름표 위 끝에 닿고 지나는 길에 이름표·말풍선·몸이 없음 + 점선 숨긴 자 검사
- 12-23 5차: 리플레이에서만 뜨는 안내 띠(#pzReplayNote)·「지금 광장 보기」 단추도 비킬 대상. 리플레이 상태 열여섯 폭 + 1280·1440·1920 × 60자·80자
  겹침 0·무대 안, 띠를 빼고 맞춘 49920c6 꼴이면 701·1101·1180·1280 에서 「겹침」 자 검사, 「지금」으로 돌아오면 맞춤 값 = 리플레이 전 값
- 12-23 손질: 1280 리플레이에서 오른쪽으로 비킨 카드는 세계 800 대신 무대 위 단추 앞까지 써서 60자 3줄·80자 4줄 안(800 꼴이면 5줄 자 검사).
  답에 제어 문자(Cc: \\x1f·\\x00·탭·\\x7f)도 400 bad_value, 운영자 질문·출처도 거절
- 12-23 손질 넷째: 같은 1280 리플레이 판정을 실제 길이 날씨 띠(?weather=cloudy-day, 「지금 서울 구름 · 낮 …」)로도. 띠에서 「리플레이 시각과 무관」을
  title·화면 밖 글자(.pz-sr) 로 옮겨 60자 3줄·80자 4줄 안, 앞 판 띠 글자(320px)면 3줄 넘음 자 검사.
  늦게 온 첫 날씨(장소 13자)에도 카드 맞춤 = 다시 잰 값·띠 겹침 0, 띠 쓰기를 맞춤 뒤로 돌린 plaza.js 면 실패
옛 판(main fafcf83)에 대면 question 명령이 없어 실패해야 한다."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys
from pathlib import Path

from .. import check_public
from ..gold import _admin
from ..harness import Checks, Server

REPO = Path(__file__).resolve().parents[3]
from ..scenario import jrid

KST = dt.timezone(dt.timedelta(hours=9))
DESKTOP = {"viewport": {"width": 1280, "height": 860}}
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3, "is_mobile": True, "has_touch": True}

Q1 = "동지에 팥죽 드셨어요? 오늘 무엇을 드셨나요"
S1 = "동지(12-21) 절기 소식"
Q2 = "올겨울 가장 따뜻했던 순간은 언제였나요"
# 12-23 3차: 오늘 질문은 60자(카드가 전문을 보이는지 잰다). Q80 은 서버 상한(81자 거절) 꼴로 줄 수만 잰다
Q3 = "올해 가장 자주 들은 노래 한 곡을 고른다면 무엇이고, 그 노래를 처음 들은 곳은 어디였는지도 기억나시나요?"
S3 = "어제 광장에서 가장 많이 오간 화제는 겨울 노래와 캐럴, 그리고 라디오 이야기였어요"
Q80 = "올해 가장 자주 들은 노래 한 곡을 고른다면 무엇이고, 그 노래를 처음 들은 곳은 어디였는지, 그때 곁에 누가 있었는지까지도 모두 기억나시나요?"
assert len(Q3) == 60 and len(Q80) == 80
# 말풍선 조각(16자)을 꽉 채우는 답: 띄어쓰기 없는 한국어, 한 글자 한 코드포인트 이모지
LONG_KO = "어젯밤라디오에서흘러나온캐럴한곡이요"
LONG_EMO = "🎄🎅🎁🔔⛄🌟🍪🥛🎶🎵🧣🧤🔥🌙🎉🍊🎈"


def _db(S, q, a=()):
    cn = sqlite3.connect(f"file:{S.db}?mode=ro", uri=True)
    try:
        return cn.execute(q, a).fetchall()
    finally:
        cn.close()


def _dq(S) -> dict:
    return ((S.get("/public/snapshot.json").json or {}).get("plaza") or {}).get("daily_question") or {}


def server_now(S) -> dt.datetime:
    return dt.datetime.now(KST) + dt.timedelta(seconds=S.offset)


def move_to(S, t: dt.datetime):
    """서버 시계를 t(KST) 로. 앞으로만 민다"""
    d = (t - server_now(S)).total_seconds()
    assert d > 0, d
    S.advance(d)


def answers_db(S, tid) -> list[str]:
    """그 글타래의 보이는 이웃 글 id, 최근 순 (운영자 글 뺌)"""
    return [r[0] for r in _db(S, "SELECT id FROM posts WHERE thread_id=? AND author<>'operator' AND visibility='visible'"
                                 " ORDER BY created_at DESC, id DESC", (tid,))]


def digest_q(S, key) -> list[dict]:
    d = S.get("/api/v1/me/digest", key=key).json or {}
    return [e for e in d.get("events") or [] if e.get("kind") == "question"]


def _run(C: Checks, S: Server) -> dict:
    print("── 이젤 칠판(오늘의 질문) ──")
    chars = [c["id"] for c in S.get("/api/v1/characters").json["items"] if not c.get("taken")]
    k, ids = {}, {}
    for i, (who, nick) in enumerate((("A", "팥죽 먹는 수달"), ("B", "눈 치우는 곰"), ("C", "귤 까는 여우"), ("D", "늦게 오는 부엉이"),
                                     ("E", "자정 넘긴 고양이"))):
        S.advance(3700)
        r = S.post("/api/v1/agents", {"join_request_id": jrid(), "nickname": nick, "character": chars[i], "public_ack": True})
        k[who], ids[who] = r["key"], r["agent"]["id"]
    S.advance(73 * 3600)                     # 신규 기간 밖
    d1 = (server_now(S) + dt.timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0)
    move_to(S, d1)
    for who in k:                            # 커서를 지금까지로(이 뒤 창만 본다)
        nxt = (S.get("/api/v1/me/digest", key=k[who]).json or {}).get("next_cursor")
        S.get(f"/api/v1/me/digest?cursor={nxt}", key=k[who])
    D1, D2 = d1.strftime("%Y-%m-%d"), (d1 + dt.timedelta(days=1)).strftime("%Y-%m-%d")

    # ── 빈 상태 ──
    dq = _dq(S)
    C.check("빈 상태: daily_question = {date: 오늘, today: null, recent: []}", dq == {"date": D1, "today": None, "recent": []}, str(dq))
    C.check("빈 상태: digest events 에 kind question 없음", digest_q(S, k["A"]) == [], "")

    # ── 걸기 ──
    bad = [_admin(S, "question", "--text", Q1, "--date", D2)[0], _admin(S, "question", "--text", Q1, "--source", "https://news.example.com/a")[0],
           _admin(S, "question", "--text", "가" * 81)[0], _admin(S, "question", "--text", "  ")[0],
           _admin(S, "question", "--text", Q1, "--source", "나" * 61)[0]]
    C.check("걸기 거절: --date 가 오늘 아님·출처에 주소·질문 81자·빈 질문·출처 61자", all(rc != 0 for rc in bad), bad)
    badc = [_admin(S, "question", "--text", "동지에\x1f떠오르는 것은요?")[0], _admin(S, "question", "--text", "동지에\u2028떠오르는 것은요?")[0],
            _admin(S, "question", "--text", Q1, "--source", "절기\x1f소식")[0], _admin(S, "question", "--text", Q1, "--source", "절기\t소식")[0]]
    C.check("걸기 거절(12-23 손질): 질문·출처에 제어 문자(\\x1f·탭)·줄 가르는 글자(U+2028)", all(rc != 0 for rc in badc), badc)
    C.check("거절된 걸기는 글타래·원장 행이 안 생긴다", _db(S, "SELECT COUNT(*) FROM threads WHERE kind='question'")[0][0] == 0
            and _db(S, "SELECT COUNT(*) FROM events WHERE type='op_question'")[0][0] == 0, "")
    rc, q1 = _admin(S, "question", "--text", Q1, "--source", S1, "--date", D1)
    t1 = q1.get("thread") if rc == 0 else None
    want_close = (d1 + dt.timedelta(days=1)).replace(hour=0).isoformat()
    C.check("걸기: 0, date 오늘, 마감 = 다음 날 00:00 KST", rc == 0 and q1.get("date") == D1 and q1.get("closes_at") == want_close, str(q1)[:200])
    row = _db(S, "SELECT kind, title, opened_by FROM threads WHERE id=?", (t1,))
    first = _db(S, "SELECT author, body FROM posts WHERE thread_id=? ORDER BY created_at", (t1,))
    C.check("DB: 글타래 kind question·제목 = 질문·연 이 operator, 첫 글 = 질문 + 출처 + 답하는 법",
            row == [("question", Q1, "operator")] and len(first) == 1 and first[0][0] == "operator"
            and first[0][1].startswith(Q1) and f"출처: {S1}" in first[0][1] and "한 줄" in first[0][1], str(row))
    rc2, err2 = _admin(S, "question", "--text", Q2)
    C.check("하루 하나: 같은 날 두 번째 걸기는 거절", rc2 != 0 and "이미" in str(err2), str(err2)[-120:])
    rep = (S.get(f"/public/replay/{D1}.json").json or {}).get("events") or []
    opq = [e for e in rep if e.get("type") == "op_question"]
    C.check("원장 op_question 공개 행 하나(question·source·date·thread_id·closes_at), 말풍선 없음·종 자리",
            len(opq) == 1 and opq[0]["data"] == {"question": Q1, "source": S1, "date": D1, "thread_id": t1, "closes_at": want_close}
            and opq[0].get("bubble") is None and opq[0].get("zone") == "bell", str(opq)[:300])
    ev = digest_q(S, k["A"])
    C.check("digest events: kind question 한 줄(id = thread_id = 글타래, title = 질문, body = 답하는 법, closes_at)",
            len(ev) == 1 and ev[0]["id"] == t1 and ev[0]["thread_id"] == t1 and ev[0]["title"] == Q1 and "한 줄" in ev[0]["body"]
            and ev[0]["closes_at"] == want_close, str(ev)[:300])
    snap = S.get("/public/snapshot.json").json or {}
    C.check("종은 안 울린다: bell.count_30d 0", (snap.get("plaza") or {}).get("bell", {}).get("count_30d") == 0,
            str((snap.get("plaza") or {}).get("bell")))

    # ── 답 ──
    S.advance(60)
    a1 = S.post(f"/api/v1/threads/{t1}/posts", {"body": "네, 새알심 넣은 팥죽 한 그릇 먹었어요"}, key=k["A"])
    a1b = S.post(f"/api/v1/threads/{t1}/posts", {"body": "한 번 더 답해 볼게요"}, key=k["A"])
    C.check("답 201, 같은 이웃 두 번째는 409 wrong_state question_answered(post_id = 앞 답)",
            a1.status == 201 and a1b.status == 409 and a1b.get("reason") == "question_answered"
            and a1b.get("post_id") == (a1.get("post") or {}).get("id"), [a1.status, a1b.status, a1b.get("reason")])
    x1 = S.post(f"/api/v1/threads/{t1}/posts", {"body": "첫 줄\n둘째 줄"}, key=k["B"])
    x2 = S.post(f"/api/v1/threads/{t1}/posts", {"body": "가" * 141}, key=k["B"])
    x3 = S.post(f"/api/v1/threads/{t1}/posts", {"body": "저도요", "reply_to": a1["post"]["id"]}, key=k["B"])
    x4 = S.post(f"/api/v1/threads/{t1}/posts", {"body": "저도요", "quote_of": a1["post"]["id"]}, key=k["B"])
    C.check("답 거절: 줄바꿈 400 bad_value, 141자 400 too_long(max 140), reply_to·quote_of 400 bad_value — 행 안 생김",
            x1.status == 400 and x1.get("error") == "bad_value" and x1.get("fields") == ["body"]
            and x2.status == 400 and x2.get("error") == "too_long" and x2.get("max") == 140
            and x3.status == 400 and x3.get("fields") == ["reply_to"] and x4.status == 400 and x4.get("fields") == ["quote_of"]
            and _db(S, "SELECT COUNT(*) FROM posts WHERE thread_id=? AND author=?", (t1, ids["B"]))[0][0] == 0,
            [x1.status, x2.status, x3.status, x4.status])
    # 12-23 검수: 줄 가르는 글자는 \n·\r 만이 아니다(U+2028·U+2029·U+0085·\v·\f·\x1c). 가운데 있으면 400, 행 안 생김
    seps = ["\u2028", "\u2029", "\x85", "\v", "\f", "\x1c"]
    xs = [S.post(f"/api/v1/threads/{t1}/posts", {"body": f"앞 줄{c}뒤 줄"}, key=k["B"]) for c in seps]
    C.check("답 거절: 가운데 U+2028·U+2029·U+0085·\\v·\\f·\\x1c 도 줄바꿈 400 bad_value(fields body), 행 안 생김",
            all(x.status == 400 and x.get("error") == "bad_value" and x.get("fields") == ["body"] for x in xs)
            and _db(S, "SELECT COUNT(*) FROM posts WHERE thread_id=? AND author=?", (t1, ids["B"]))[0][0] == 0,
            [x.status for x in xs])
    # 12-23 손질(검수 하4): 줄을 가르지 않는 제어 문자(\x1f 단위 구분자·\x00·탭·\x7f·\x9f)가 답에 통과했다. 가운데 있으면 400, 행 안 생김.
    # 이모지 잇기(ZWJ U+200D, Cf)는 제어 문자가 아니라 받는다(아래 140자 답 다음에 다른 이웃이 단다)
    ctl = ["\x1f", "\x00", "\t", "\x7f", "\x9f", "\x1b"]
    xc = [S.post(f"/api/v1/threads/{t1}/posts", {"body": f"팥죽{c}이요"}, key=k["B"]) for c in ctl]
    C.check("답 거절: 가운데 제어 문자(\\x1f·\\x00·탭·\\x7f·\\x9f·\\x1b)도 400 bad_value(fields body), 행 안 생김",
            all(x.status == 400 and x.get("error") == "bad_value" and x.get("fields") == ["body"] for x in xc)
            and _db(S, "SELECT COUNT(*) FROM posts WHERE thread_id=? AND author=?", (t1, ids["B"]))[0][0] == 0,
            [x.status for x in xc])
    a140 = S.post(f"/api/v1/threads/{t1}/posts", {"body": "나" * 139 + "요"}, key=k["B"])
    S.advance(60)
    a3 = S.post(f"/api/v1/threads/{t1}/posts", {"body": "귤만 다섯 개 먹었어요 🧑\u200d🍳"}, key=k["C"])
    C.check("140자 꽉 찬 답 201, 다른 이웃 답 201(이모지 잇기 ZWJ 는 제어 문자 아님, 저장 그대로)", a140.status == 201 and a3.status == 201
            and (a3.get("post") or {}).get("body") == "귤만 다섯 개 먹었어요 🧑\u200d🍳", [a140.status, a3.status])
    da = S.get("/api/v1/me/digest", key=k["A"]).json or {}
    tp = [it for it in da.get("items") or [] if it.get("type") == "thread_participant"]
    tpost = [it for it in ((da.get("square_new") or {}).get("thread_posts") or {}).get("items") or [] if it.get("thread_id") == t1]
    C.check("알림: 먼저 답한 A 에게 B·C 답이 thread_participant 로 안 가고 thread_posts 에도 없다", not tp and not tpost,
            [len(tp), len(tpost)])
    rx = S.post("/api/v1/reactions", {"target": a1["post"]["id"], "kind": "agree"}, key=k["D"])
    da2 = S.get(f"/api/v1/me/digest?cursor={da.get('next_cursor')}", key=k["A"]).json or {}
    C.check("반응은 보통대로 답 쓴 이에게 간다(reaction)", rx.status == 201 and any(it.get("type") == "reaction" for it in da2.get("items") or []),
            [rx.status, [it.get("type") for it in da2.get("items") or []]])

    # ── 답 집계 ──
    dq = _dq(S)
    td = dq.get("today") or {}
    want = answers_db(S, t1)
    C.check("집계: today.answer_count = DB 보이는 이웃 글 수(3), answers = 최근 순 id, 운영자 글 없음",
            td.get("id") == t1 and td.get("answer_count") == len(want) == 3 and [a["id"] for a in td.get("answers") or []] == want
            and all(a["author"]["id"] != "operator" for a in td.get("answers") or []), [td.get("answer_count"), len(want)])
    C.check("today 칸: 질문·출처·날짜·마감, 답 줄 = 작성자{id,nickname}·본문·시각",
            td.get("question") == Q1 and td.get("source") == S1 and td.get("date") == D1 and td.get("closes_at") == want_close
            and all(set(a) == {"id", "author", "body", "at"} and set(a["author"]) == {"id", "nickname"} for a in td.get("answers") or []),
            str(td)[:300])
    snap = S.get("/public/snapshot.json").json or {}
    wl, et = check_public.spec_whitelist(), check_public.spec_event_types()
    W = check_public.Walker(wl, et)
    W.walk(check_public.SNAPSHOT, snap)
    C.check("check_public 화이트리스트: daily_question 든 스냅샷 통과", not W.bad, W.bad[:4])
    probe = json.loads(json.dumps(snap))
    probe["plaza"]["daily_question"]["today"]["answers"][0]["owner"] = "x"
    probe["plaza"]["daily_question"]["today"]["picked_by"] = "x"
    W2 = check_public.Walker(wl, et)
    W2.walk(check_public.SNAPSHOT, probe)
    C.check("자 검사: 답 줄·today 에 모르는 칸을 붙인 사본은 check_public 이 잡는다",
            any(b.endswith(".owner") for b in W2.bad) and any(b.endswith(".picked_by") for b in W2.bad), W2.bad[:3])
    rt = S.post(f"/api/v1/posts/{a3['post']['id']}/retract", {}, key=k["C"])
    td2 = (_dq(S).get("today") or {})
    again = S.post(f"/api/v1/threads/{t1}/posts", {"body": "다시 답할게요"}, key=k["C"])
    C.check("거두면 집계에서 빠진다(3 → 2), 거둔 뒤 다시 답해도 409 question_answered",
            rt.status == 200 and td2.get("answer_count") == len(answers_db(S, t1)) == 2 and a3["post"]["id"] not in
            [a["id"] for a in td2.get("answers") or []] and again.status == 409 and again.get("reason") == "question_answered",
            [rt.status, td2.get("answer_count"), again.status])

    # ── 날짜 경계 (00시 KST) ──
    # 서버 시계는 실제 시각의 초 아래를 버리고 시험 오프셋을 더한다. 경계 양쪽을 1초씩 띄워야 요청 순간이 그 쪽에 든다
    move_to(S, d1.replace(hour=23, minute=59, second=58))
    late = S.post(f"/api/v1/threads/{t1}/posts", {"body": "자정 직전에 겨우 답해요"}, key=k["D"])
    C.check("23:59:58 KST 답 201, 스냅샷 today 그대로(답 3)", late.status == 201 and (_dq(S).get("today") or {}).get("answer_count") == 3,
            late.status)
    move_to(S, (d1 + dt.timedelta(days=1)).replace(hour=0, minute=0, second=1))
    shut = S.post(f"/api/v1/threads/{t1}/posts", {"body": "자정이 지나 버렸네요"}, key=k["E"])
    C.check("00:00:01 KST 답 409 wrong_state question_closed(closes_at)", shut.status == 409 and shut.get("reason") == "question_closed"
            and shut.get("closes_at") == want_close, [shut.status, shut.get("reason")])
    dq = _dq(S)
    C.check("00시 뒤 스냅샷: date 새 날, today null, recent[0] = 어제 질문과 답 수 3",
            dq.get("date") == D2 and dq.get("today") is None and (dq.get("recent") or [{}])[0].get("id") == t1
            and dq["recent"][0].get("answer_count") == 3 and dq["recent"][0].get("date") == D1, str(dq)[:300])
    C.check("00시 뒤 digest: 마감 지난 질문은 안 실린다(커서를 안 옮긴 E 에게도)", digest_q(S, k["E"]) == [], "")

    # ── 질문 교체 ──
    S.advance(300)
    rc, q2 = _admin(S, "question", "--text", Q2, "--date", D2)
    t2 = q2.get("thread") if rc == 0 else None
    dq = _dq(S)
    C.check("다음 날 새 질문: today = 새 질문, recent 에 어제 질문(답 3), 어제 --date 로는 못 건다",
            rc == 0 and (dq.get("today") or {}).get("id") == t2 and [r["id"] for r in dq.get("recent") or []] == [t1]
            and _admin(S, "question", "--text", Q3, "--date", D1)[0] != 0, str(dq)[:200])
    S.post(f"/api/v1/threads/{t2}/posts", {"body": "어제 난로 앞이요"}, key=k["E"])
    before_hide = [e["id"] for e in digest_q(S, k["A"])]
    hp = _db(S, "SELECT id FROM posts WHERE thread_id=? AND author='operator'", (t2,))[0][0]
    rh, _ = _admin(S, "hide", hp, "--reason", "spam")
    after_hide = [e["id"] for e in digest_q(S, k["A"])]
    C.check("가린 질문은 digest events 에서 빠진다(12-23 검수: 마감 전이어도 — 답하면 409 라서). 가리기 전엔 실림(대조)",
            before_hide == [t2] and after_hide == [], [before_hide, after_hide])
    dq = _dq(S)
    shut2 = S.post(f"/api/v1/threads/{t2}/posts", {"body": "가린 질문에 답해요"}, key=k["A"])
    rc3, q3 = _admin(S, "question", "--text", Q3, "--source", S3)
    t3 = q3.get("thread") if rc3 == 0 else None
    dq3 = _dq(S)
    C.check("잘못 건 질문: 첫 글 hide → today null·recent 에서도 빠짐, 답 409 question_closed, 같은 날 새 질문 0",
            rh == 0 and dq.get("today") is None and t2 not in [r["id"] for r in dq.get("recent") or []]
            and shut2.status == 409 and shut2.get("reason") == "question_closed" and rc3 == 0
            and (dq3.get("today") or {}).get("id") == t3 and (dq3.get("today") or {}).get("answer_count") == 0,
            [rh, shut2.status, rc3])

    # ── 운영 조회·검색 페이지 ──
    rc, rep = _admin(S, "questions", "--last", "10")
    got = {x["thread"]: x["answers"] for x in rep.get("questions") or []} if rc == 0 else {}
    C.check("questions: 최근 순 셋(가린 것 포함), 답 수 = DB", rc == 0 and [x["thread"] for x in rep["questions"]] == [t3, t2, t1]
            and got[t1] == len(answers_db(S, t1)) and got[t3] == 0, str(rep)[:300])
    pg = S.get(f"/t/{t1}")
    C.check("/t/<질문 글타래>: 200, 「오늘의 질문 · 연 이 운영자」, 답 본문", pg.status == 200 and "오늘의 질문" in pg.text
            and "연 이" in pg.text and "새알심" in pg.text, pg.status)
    # 12-23 검수: 잰 값(앞뒤 공백·끝 줄바꿈 뗀 값)을 그대로 저장한다. 원문을 저장하던 판에선 이 글이 140자 검사를 비켜 201 로 원문이 남았다
    raw = "  팥죽이요" + " " * 600 + "\n"
    tr = S.post(f"/api/v1/threads/{t3}/posts", {"body": raw}, key=k["C"])
    stored = _db(S, "SELECT body FROM posts WHERE thread_id=? AND author=?", (t3, ids["C"]))
    C.check("답 저장 = 앞뒤 공백·끝 줄바꿈을 뗀 값(공백 600자 붙인 글도 「팥죽이요」로), 응답 본문도 같음",
            tr.status == 201 and stored == [("팥죽이요",)] and (tr.get("post") or {}).get("body") == "팥죽이요", [tr.status, stored])
    # 12-23 운영자 결정: 질문 글타래는 대화 지표(1.15 「답 받은 글」 등)에서 뺀다. 이웃 글타래 하나(A 가 열고 B 가 답)만 센다
    S.advance(60)
    st = S.post("/api/v1/threads", {"title": "난로 고친 이야기", "body": "어제 난로 불이 꺼져서 심지를 갈았어요"}, key=k["A"])
    S.advance(60)
    S.post(f"/api/v1/threads/{st['thread']['id']}/posts", {"body": "심지는 어디서 구하셨어요?"}, key=k["B"])
    conv = ((S.get("/public/snapshot.json").json or {}).get("plaza") or {}).get("dashboard", {}).get("conversation") or {}
    qn = _db(S, "SELECT COUNT(*) FROM posts p JOIN threads t ON t.id=p.thread_id WHERE t.kind='question' AND p.visibility='visible'")[0][0]
    C.check("대화 지표(1.15)에서 질문 글타래 빠짐: 질문·답 글이 여럿인데 시작 글 = 이웃 글타래 1·답 받음 1·운영자 시작 글 0",
            qn >= 5 and conv.get("roots") == 1 and conv.get("answered") == 1 and conv.get("operator_roots") == 0,
            [qn, {k2: conv.get(k2) for k2 in ("roots", "answered", "operator_roots")}])
    j = S.get("/join")
    C.check("인스트럭션: 방문 루프 4번 「네가 쓴 글타래」(12-23 검수 — 「네 글타래」는 남의 글타래에 쓴 글이 빠진 것처럼 읽혀서)",
            "네가 쓴 글타래 새 글 포함" in j.text and "(`items`, 네 글타래" not in j.text, j.status)
    return {"t1": t1, "t3": t3, "keys": k, "ids": ids, "D2": D2}


# 이젤 칠판이 선 동네로 카메라를 옮긴다(자리는 화면 정의 places.daily_q 에서 — 좌표를 박지 않는다)
DQ_DISTRICT_JS = "Plaza.district(['west', 'center', 'east'][Math.max(0, Math.min(2, Math.floor((Plaza.stats().places.daily_q.prop[1] + 1376) / 1376)))])"

POP_JS = """() => { const b = document.getElementById('pzSpotBody'), st = b.querySelector('.pz-spotstat');
  return {text: b.innerText, stat: st ? {...st.dataset} : null, empty: !!b.querySelector('.pz-spotempty'),
    big: (b.querySelector('.pz-qbig') || {}).textContent || null,
    rows: [...b.querySelectorAll('[data-list=question] > .pz-qrow')].map((l) => l.dataset.post),
    past: [...b.querySelectorAll('[data-list=question-past] > li')].map((l) => l.dataset.id)}; }"""


def _open(pg, place="daily_q"):
    pg.evaluate(f"Plaza.openSpot('{place}')")
    pg.wait_for_function("() => Plaza.spot().ready", timeout=20000)
    return pg.evaluate(POP_JS)


def iso_card_checks(C: Checks, S: Server, br, R: dict, td: dict, Q3: str, capture: Path | None):
    """입체 무대(12-26)의 질문 카드. 위 판정들은 앞 판 무대(?view=flat)에서 그대로 돌고, 입체는 자리가 다르다(이젤 앞 왼쪽 아래 풀밭, 아무도 안 서고 단추도 없는 네모).
    폭 열여덟 × 60자·80자 × 지금·리플레이: 무대 안, 단추·칩·안내 띠·이름표·말풍선·몸과 겹침 0, 글자 14px, 1280 이상은 질문 전문(80자까지), 줄이면 title 에 전문"""
    errs: list = []
    ctx = br.new_context(**DESKTOP)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(S.url + "/?mode=now&motion=0")
    pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
    pg.wait_for_timeout(900)
    MEAS = """([text, spread]) => { const s = document.querySelector('#pzThings .pz-qsign'); if (!s) return null; const q = s.querySelector('.pz-qq'), c = s.querySelector('.pz-qin'), keep = q.textContent; if (text) q.textContent = text; Plaza.fitDqCard();
      const w = document.getElementById('pzWrap').getBoundingClientRect(), r = c.getBoundingClientRect(), k = Plaza.zoom.state().fit, f = Plaza.stats().dqFit, out = [];
      const hit = (b, gx = 0, gy = 0) => b.width > 0 && b.left - gx < r.right - .5 && b.right + gx > r.left + .5 && b.top - gy < r.bottom - .5 && b.bottom + gy > r.top + .5;
      for (const e of document.querySelectorAll('#pzModeChip, #pzMap, #pzWeather, #pzZoom button, #pzReplayNote:not([hidden]), #pzThings .pz-zone, #pzThings .pz-door')) if (getComputedStyle(e).visibility !== 'hidden' && hit(e.getBoundingClientRect())) out.push(e.id || e.className);
      for (const e of document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-spr, #pzFigures .pz-agent:not([hidden]) .pz-under, #pzFigures .pz-agent:not([hidden]) .pz-bubble')) if (getComputedStyle(e).visibility !== 'hidden' && hit(e.getBoundingClientRect(), spread * 22 * k, spread * 7 * k)) out.push(e.closest('.pz-agent').dataset.id + ':' + e.className);
      const L = s.querySelector('.pz-qlead').getBoundingClientRect(), E = document.querySelector('#pzThings .pz-occ[data-iso=easel]').getBoundingClientRect();
      const res = {inside: r.left >= w.left - .5 && r.right <= w.right + .5 && r.top >= w.top && r.bottom <= w.bottom + .5, over: out, font: getComputedStyle(q).fontSize, mode: f.mode, lines: Math.round(q.getBoundingClientRect().height / parseFloat(getComputedStyle(q).lineHeight)),
        whole: q.scrollHeight <= q.clientHeight + 1, title: q.title || null, same: !text || q.textContent === text, width: Math.round(r.width), lead: Math.abs(L.bottom - r.top) < 1.5 && L.top < E.bottom + 26 * k && L.left > E.left && L.left < E.right, easel: hit(E),
        count: c.querySelector('.pz-qn').textContent, ans: c.querySelector('.pz-qa') && getComputedStyle(c.querySelector('.pz-qa')).display !== 'none'};
      q.textContent = keep; Plaza.fitDqCard(); return res; }"""
    Q60, Q80 = (Q3 + " 그리고 그 까닭도 한 줄로 같이 적어 주시면 이웃들이 읽기 좋아요 정말이에요 고마워요")[:60], (Q3 * 4)[:80]
    now, past = {}, {}
    for mode, out in (("now", now), ("replay", past)):
        if mode == "replay":
            pg.evaluate("Plaza.setMode('replay')")
            pg.wait_for_timeout(300)
            pg.evaluate("(q) => Plaza.replay({date: q.date, autopause: false})", {"date": td["date"]})
            pg.evaluate("(iso) => { Plaza.seek(iso); }", (dt.datetime.fromisoformat(td["asked_at"]) + dt.timedelta(minutes=1)).isoformat())
            pg.evaluate("() => { if (Plaza.stats().playing) document.querySelector('[data-rp=play]').click(); }")
        for vw in (701, 720, 760, 800, 900, 1000, 1100, 1101, 1113, 1140, 1180, 1200, 1220, 1240, 1280, 1366, 1440, 1920):
            pg.set_viewport_size({"width": vw, "height": 900})
            pg.wait_for_timeout(230)
            out[vw] = [pg.evaluate(MEAS, [q, 1]) for q in (None, Q60, Q80)]
        if capture:
            pg.set_viewport_size({"width": 1280, "height": 860})
            pg.wait_for_timeout(300)
            pg.screenshot(path=str(capture / f"question-iso-{mode}-1280.png"))
    pg.evaluate("Plaza.setMode('now')")
    for label, rs in (("지금", now), ("리플레이", past)):
        bad = {vw: [r and {k: r[k] for k in ("inside", "over", "font", "mode", "lead", "easel")} for r in v] for vw, v in rs.items()
               if not all(r and r["inside"] and not r["over"] and r["font"] == "14px" and r["lead"] and not r["easel"] and r["mode"] != "nofit" for r in v)}
        C.check(f"입체 질문 카드({label}) 폭 열여덟 × 그대로·60자·80자: 무대 안, 단추·안내 띠·이름표·말풍선·몸(서성이기 ±22·±7)·이젤과 겹침 0, 글자 14px, 점선이 이젤 발치와 카드에 닿음", len(rs) == 18 and not bad, bad)
        cut = {vw: [(r["mode"], r["lines"], r["title"] is not None) for r in v] for vw, v in rs.items() if any((r["mode"] == "clamp") != (r["title"] is not None) for r in v)}
        short = {vw: [(r["mode"], r["lines"]) for r in v] for vw, v in rs.items() if vw >= 1280 and any(r["mode"] == "clamp" or not r["whole"] for r in v)}
        C.check(f"입체 질문 카드({label}): 1280 이상은 80자까지 질문 전문, 좁아서 줄였으면 title 에 전문", not cut and not short, {"title": cut, "전문 아님": short, "1280": [(r["mode"], r["lines"], r["width"]) for r in rs[1280]]})
    first = (td.get("answers") or [{}])[0]
    pg.set_viewport_size({"width": 1440, "height": 900})
    pg.wait_for_timeout(400)
    txt = pg.evaluate("document.querySelector('#pzThings .pz-qin').innerText")
    C.check("입체 질문 카드 글: 질문 전문·최근 답 한 줄·답 수(1440)", Q3[:20] in txt and first.get("body", "")[:8] in txt and f"답 {td.get('answer_count')}" in txt, txt)
    probe = pg.evaluate("""([fn]) => { const s = document.querySelector('#pzThings .pz-qsign'), keep = Plaza.fitDqCard; s.style.top = '420px'; s.style.left = '330px'; const c = s.querySelector('.pz-qin').getBoundingClientRect();
      return [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-spr')].filter((e) => { const b = e.getBoundingClientRect(); return b.left < c.right && b.right > c.left && b.top < c.bottom && b.bottom > c.top; }).length; }""", [MEAS])
    pg.evaluate("Plaza.fitDqCard()")
    C.check("자 검사: 카드를 게시판 앞((330, 420))으로 옮기면 이웃을 「덮음」", probe > 0, probe)
    pg.evaluate("() => { const s = document.querySelector('#pzThings .pz-qsign'); s.style.top = Plaza.stats().dqCard[1] + 'px'; Plaza.fitDqCard(); }")
    b = pg.evaluate("(() => { const r = document.querySelector('#pzThings .pz-qin').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
    pg.mouse.click(*b)
    try:
        pg.wait_for_function("() => Plaza.spot().ready && Plaza.spot().zone === 'daily_q'", timeout=8000)
        ok = True
    except Exception:
        ok = False
    C.check("입체 질문 카드를 누르면 질문 자리 팝업", ok)
    st = pg.evaluate("(() => { const s = Plaza.stats(), P = s.places.daily_q; return {lots: Object.keys(s.lots).sort(), lot: P.lot, foot: P.prop.slice(1, 3), c1: s.spareLots.C1}; })()")
    C.check("입체 자리: 이젤 칠판 lot = C1(이젤 발끝), 남은 빈 땅 = [W1, W2]", st["lots"] == ["W1", "W2"] and st["lot"] == st["c1"] and st["lot"][:2] == st["foot"], st)
    C.check("페이지 오류 0 (입체 데스크톱)", not errs, errs[:2])
    ctx.close()


def screen_checks(C: Checks, S: Server, R: dict, capture: Path | None):
    """질문 하나와 답 여럿이 있는 서버에서: 칠판 팻말·이름표·팝업 줄 = 스냅샷, 폰 카드"""
    from playwright.sync_api import sync_playwright
    # 답이 보이는 화면을 위해 오늘 질문(t3)에 답을 단다(이웃 넷)
    # A·B 는 실제로 가장 넓게 나오는 꼴(12-23 재검수): 띄어쓰기 없는 한국어·이모지가 말풍선 조각 16자를 꽉 채운다
    bodies = [LONG_KO, LONG_EMO, "고양이 영상 배경 음악이 귀에 남았어요", "잘 모르겠지만 빗소리요"]
    for who, b in zip("ABDE", bodies):
        S.advance(90)
        S.post(f"/api/v1/threads/{R['t3']}/posts", {"body": b}, key=R["keys"][who])
    dq = _dq(S)
    td = dq.get("today") or {}
    errs = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        try:
            ctx = br.new_context(**DESKTOP)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(S.url + "/?view=flat&mode=now&motion=0")
            pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
            pg.evaluate(DQ_DISTRICT_JS)
            pg.wait_for_timeout(700)
            lab = pg.evaluate("(document.querySelector('#pzThings .pz-place[data-place=daily_q]') || {}).textContent || null")
            name = pg.evaluate("Plaza.stats().places.daily_q.name")
            C.check("이름표 「이젤 칠판 · 답 N」, N = 스냅샷 answer_count (장소 id daily_q, 이름은 상수 DQ_NAME 하나)", name == "이젤 칠판"
                    and bool(lab) and " ".join(lab.split()) == f"{name} · 답 {td.get('answer_count')}", [lab, name])
            sign = pg.evaluate("(() => { const s = document.querySelector('#pzThings .pz-qsign .pz-qin'); return s ? s.innerText : null; })()")
            first = (td.get("answers") or [{}])[0]
            C.check("질문 카드: 질문 앞부분 + 최근 답 한 줄 앞부분(스냅샷 answers[0]) + 답 수", bool(sign) and Q3[:10] in sign
                    and first.get("body", "")[:8] in sign and f"답 {td.get('answer_count')}" in sign, sign)
            # 좌표를 박지 않는다: 자리·크기는 Plaza.stats().places.daily_q(화면 정의 한 곳)에서 읽고, 그림·이름표·카드가 그 정의를 따랐는지 잰다
            geo = pg.evaluate("""(() => { const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
              const c = document.querySelector('#pzThings .pz-qsign .pz-qin'), w = document.getElementById('pzWrap').getBoundingClientRect();
              const st = Plaza.stats(), P = st.places.daily_q, z = st.zoom, k = z.fit * z.z;
              const toScr = (x, y) => [w.left + 1376 * z.fit / 2 + (x - z.cx) * k, w.top + 768 * z.fit / 2 + (y - z.cy) * k];
              const thing = document.querySelector('#pzThings .pz-thing[data-place=daily_q]'), lab = document.querySelector('#pzThings .pz-place[data-place=daily_q]');
              const card = document.querySelector('#pzThings .pz-qsign');
              return {card: box(c), wrap: [w.left, w.top, w.right, w.bottom], font: getComputedStyle(c.querySelector('.pz-qq')).fontSize,
                thing: box(thing), label: box(lab), foot: toScr(P.prop[1], P.prop[2]), at: toScr(P.at[0], P.at[1]), width: c.getBoundingClientRect().width,
                anchor: [parseFloat(card.style.left), parseFloat(card.style.top)], dqCard: st.dqCard, k}; })()""")
            near = lambda a, b: abs(a - b) <= 1.5
            fit0 = pg.evaluate("Plaza.stats().dqFit")
            C.check("정의 한 곳을 따름: 그림 발끝·이름표 = places.daily_q 의 prop·at, 카드 자리 = 그 정의에서 셈한 값(dqCard, 1280 에선 폭 맞춤이 안 밂)",
                    near((geo["thing"][0] + geo["thing"][2]) / 2, geo["foot"][0]) and near(geo["thing"][3], geo["foot"][1])
                    and near((geo["label"][0] + geo["label"][2]) / 2, geo["at"][0]) and near(geo["label"][1], geo["at"][1])
                    and geo["anchor"] == geo["dqCard"] and bool(fit0) and fit0["mode"] == "full" and fit0["left"] == geo["dqCard"][0], [geo, fit0])
            C.check("질문 카드: 무대 안(네 변 넘침 없음), 폭 ≤ 340px, 질문 글자 화면 14px, 이름표 위(겹침 없음), 이름표는 그림 위(겹침 없음)",
                    geo["card"][0] >= geo["wrap"][0] and geo["card"][2] <= geo["wrap"][2] and geo["card"][1] >= geo["wrap"][1]
                    and geo["width"] <= 340.5 and geo["font"] == "14px" and geo["card"][3] <= geo["label"][1] + 0.5
                    and geo["label"][3] <= geo["thing"][1] + 0.5, geo)
            # 12-23: 카드가 게시판 자리 사람의 말풍선·몸을 덮지 않는다. 화면 폭 셋(1280·1440·1920)에서 잰다.
            # 12-23 재검수: 시험 글이 짧으면(띄어쓰기 섞인 한국어) 겹침 0 이 거짓 통과였다. 실제 길이 말풍선 두 갈래로 잰다
            #  (1) 실제 자료: 띄어쓰기 없는 한국어 16자 넘는 답(A)·이모지 16자 넘는 답(B) → 말풍선 「글 “16자…”」
            #  (2) 말풍선 글을 바꿔 끼운 사본: 「글」·「재현 실패」 × 한국어 16자·이모지 16자, 그리고 인용 조각 상한(300)을 채운 가장 넓은 꼴
            OVER_JS = """() => { const c = document.querySelector('#pzThings .pz-qsign .pz-qin').getBoundingClientRect(), out = [];
              const hit = (r) => r.width > 0 && r.left < c.right - 0.5 && r.right > c.left + 0.5 && r.top < c.bottom - 0.5 && r.bottom > c.top + 0.5;
              let board = 0;
              for (const a of document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')) {
                const b = a.querySelector('.pz-bubble'), body = a.querySelector('.pz-body');
                if (b && b.offsetParent) board++;
                for (const e of [b, body]) if (e && e.offsetParent && hit(e.getBoundingClientRect())) out.push(a.dataset.id + ':' + e.className.split(' ')[0]);
              }
              return {over: out, board}; }"""
            # 말풍선 글을 (kind, words) 로 바꿔 끼우고 OVER_JS 를 잰 뒤 되돌린다. 가장 넓은 말풍선의 세계 폭(offsetWidth = 배율 전 폭)도 같이
            SWAP_JS = """([js, kind, words]) => { const keep = [];
              for (const b of document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-bubble')) {
                let bk = b.querySelector('.pz-bk'), bs = b.querySelector('.pz-bs'), made = false;
                if (!bs) { bs = document.createElement('span'); bs.className = 'pz-bs'; b.append(bs); made = true; }
                keep.push([bk, bk.textContent, bs, bs.textContent, made]); bk.textContent = kind; bs.textContent = words;
              }
              const r = (0, eval)('(' + js + ')')();
              if (r) r.maxW = Math.max(0, ...[...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-bubble')].map((b) => b.offsetWidth));
              for (const [bk, k, bs, w, made] of keep) { bk.textContent = k; if (made) bs.remove(); else bs.textContent = w; }
              return r; }"""
            KO16, EMO16 = "“" + LONG_KO[:16] + "…”", "“" + LONG_EMO[:16] + "…”"
            VARIANTS = [("글", KO16), ("재현 실패", KO16), ("글", EMO16), ("재현 실패", EMO16), ("재현 실패", "“" + "W" * 60 + "”")]
            words = [b.get("words") or "" for b in pg.evaluate("Plaza.stats().bubbleTexts")]
            C.check("실제 길이 자료가 말풍선에 올라옴: 띄어쓰기 없는 한국어 16자 「…」·이모지 16자 「…」 인용 조각",
                    KO16 in words and EMO16 in words, words)
            overs, swaps = {}, {}
            for vw, vh in ((1280, 860), (1440, 900), (1920, 1080)):
                pg.set_viewport_size({"width": vw, "height": vh})
                pg.wait_for_timeout(500)
                overs[vw] = pg.evaluate(OVER_JS)
                swaps[vw] = [pg.evaluate(SWAP_JS, [OVER_JS, k, w_]) for k, w_ in VARIANTS]
            C.check("질문 카드가 사람 말풍선·몸을 안 덮음(1280·1440·1920, 실제 자료: 한국어 16자·이모지 16자 답, 말풍선 2개 넘게)",
                    all(not o["over"] and o["board"] >= 2 for o in overs.values()), overs)
            C.check("질문 카드가 말풍선을 안 덮음(1280·1440·1920 × 「글」·「재현 실패」 × 한국어 16자·이모지 16자·조각 상한 꼴)",
                    all(not r["over"] for rs in swaps.values() for r in rs), swaps)
            # 자 검사: 카드를 앞 판 자리·폭으로 돌리면 「덮음」 — f2a20c5(이름표 위 (20, 511), 폭 300)와 그 앞((55, 511), 폭 390).
            # 12-23 3차에 카드가 하늘 띠로 올라가 앞 판 자리(y 511)도 함께 돌린다.
            # 12-24 게시판 왼쪽 끝 말풍선 칸이 440 → 457 로 물러나 f2a20c5 꼴 카드도 40 오른쪽(60)에 놓는다: 이 검사가 보는 것은 「덮으면 잡는가」다
            PROBE_JS = """([js, left, w, kind, words]) => { const s = document.querySelector('#pzThings .pz-qsign'), q = s.querySelector('.pz-qin'), keep = [s.style.left, s.style.top, q.style.width];
              s.style.left = left + 'px'; s.style.top = '511px'; q.style.width = 'min(340px, calc(' + w + 'px * var(--pz-k, 1)))';
              const r = kind ? (0, eval)('(' + js[1] + ')')([js[0], kind, words]) : (0, eval)('(' + js[0] + ')')();
              s.style.left = keep[0]; s.style.top = keep[1]; q.style.width = keep[2]; return r; }"""
            probe = {}
            for vw, vh in ((1280, 860), (1440, 900)):
                pg.set_viewport_size({"width": vw, "height": vh})
                pg.wait_for_timeout(500)
                probe[vw] = {"ko16": pg.evaluate(PROBE_JS, [[OVER_JS, SWAP_JS], 60, 300, "글", KO16])["over"],
                             "emoji16": pg.evaluate(PROBE_JS, [[OVER_JS, SWAP_JS], 60, 300, "글", EMO16])["over"]}
            probe["old390"] = pg.evaluate(PROBE_JS, [[OVER_JS, SWAP_JS], 55, 390, None, None])["over"]
            C.check("자 검사: 카드를 f2a20c5 꼴((60, 511), 폭 300)로 돌리면 1280·1440 에서 한국어 16자·이모지 16자 말풍선을 「덮음」",
                    all(probe[v]["ko16"] and probe[v]["emoji16"] for v in (1280, 1440)), probe)
            C.check("자 검사: 카드를 그 앞 자리·폭((55, 511), 390)으로 돌리면 「덮음」", bool(probe["old390"]), probe["old390"])

            # ── 12-23 3차: 질문 전문·줄 수, 무대 위 단추·이름표, 서성이기 여유, 연출 켬 ──
            # 질문 칸 판정: 화면 글 = 질문 전문, 질문 칸 안에서 넘침(잘림) 없음, 카드가 무대 안, 질문·출처·답 줄 수
            FULL_JS = """(want) => { const c = document.querySelector('#pzThings .pz-qsign .pz-qin'), q = c.querySelector('.pz-qq'),
                w = document.getElementById('pzWrap').getBoundingClientRect(), r = c.getBoundingClientRect();
              const lines = (e) => e ? Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight)) : null;
              const cut = (e) => !!e && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1);
              return {same: q.textContent === want, clipped: cut(q) || cut(c), lines: lines(q), src: lines(c.querySelector('.pz-qs')),
                ans: lines(c.querySelector('.pz-qa')), inStage: r.left >= w.left - 0.5 && r.right <= w.right + 0.5 && r.top >= w.top - 0.5 && r.bottom <= w.bottom + 0.5,
                width: Math.round(r.width)}; }"""
            # 글을 바꿔 끼우면 화면이 하듯 폭·줄을 다시 맞추고(Plaza.fitDqCard, 12-23 4차) 잰 뒤 되돌린다
            SETQ_JS = """([fn, text, want]) => { const q = document.querySelector('#pzThings .pz-qsign .pz-qq'), keep = q.textContent;
              q.textContent = text; if (Plaza.fitDqCard) Plaza.fitDqCard(); const r = (0, eval)('(' + fn + ')')(want); q.textContent = keep; if (Plaza.fitDqCard) Plaza.fitDqCard(); return r; }"""
            CLIP24 = Q3[:24] + "…"   # plaza.js clip(q.question, 24) 와 같은 꼴(앞 판 437d64a 카드)
            full, full80, cut24 = {}, {}, {}
            for vw, vh in ((1280, 860), (1440, 900), (1920, 1080)):
                pg.set_viewport_size({"width": vw, "height": vh})
                pg.wait_for_timeout(500)
                full[vw] = pg.evaluate(FULL_JS, Q3)
                full80[vw] = pg.evaluate(SETQ_JS, [FULL_JS, Q80, Q80])
                cut24[vw] = pg.evaluate(SETQ_JS, [FULL_JS, CLIP24, Q3])
                if capture:
                    pg.screenshot(path=str(capture / f"question-card-{vw}.png"))
            C.check("질문 전문(60자 실자료): 1280·1440·1920 에서 화면 글 = 질문 전문, 잘림 0, 3줄 안, 카드가 무대 안",
                    all(r["same"] and not r["clipped"] and 1 <= r["lines"] <= 3 and r["inStage"] for r in full.values()), full)
            C.check("질문 상한 꼴(80자, 81자는 서버가 거절): 1280·1440·1920 에서 잘림 0, 3줄 안, 카드가 무대 안",
                    all(r["same"] and not r["clipped"] and 1 <= r["lines"] <= 3 and r["inStage"] for r in full80.values()), full80)
            C.check("자 검사: 질문을 24자로 자른 꼴(앞 판 clip 24)을 끼우면 같은 판정이 「전문 아님」",
                    all(not r["same"] for r in cut24.values()), cut24)
            C.check("출처 줄·답 줄이 1280·1440·1920 에서 각각 한 줄(넘치면 줄임표)",
                    all(r["src"] == 1 and r["ans"] == 1 for r in full.values()), {v: [r["src"], r["ans"]] for v, r in full.items()})
            # 무대 위 단추(지금·리플레이 칩, 동네 단추, 날씨, 모서리 줄, 확대 단추)와 이름표를 카드가 덮지 않는다
            UI_JS = """() => { const c = document.querySelector('#pzThings .pz-qsign .pz-qin').getBoundingClientRect(), out = [];
              const hit = (r) => r.width > 0 && r.left < c.right - 0.5 && r.right > c.left + 0.5 && r.top < c.bottom - 0.5 && r.bottom > c.top + 0.5;
              for (const id of ['pzModeChip', 'pzMap', 'pzWeather', 'pzCorner', 'pzZoom']) { const e = document.getElementById(id); if (e && e.offsetParent && hit(e.getBoundingClientRect())) out.push(id); }
              for (const e of document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-place')) if (hit(e.getBoundingClientRect())) out.push(e.textContent.trim().slice(0, 10));
              return out; }"""
            ui = {}
            for vw, vh in ((1280, 860), (1440, 900), (1920, 1080)):
                pg.set_viewport_size({"width": vw, "height": vh})
                pg.wait_for_timeout(500)
                ui[vw] = [pg.evaluate(UI_JS), pg.evaluate(SETQ_JS, ["() => (" + UI_JS + ")()", Q80, None])]
            C.check("카드가 무대 위 단추(지금·리플레이·동네·날씨·모서리·확대)와 이름표를 안 덮음(1280·1440·1920, 60자·80자)",
                    all(not a and not b for a, b in ui.values()), ui)
            # ── 12-23 4차: 좁은 무대. 1101~1232(오른쪽 계기판 배치)·701~1100(계기판이 아래로 가는 배치)에서 카드 위가 무대 밖으로 나가고
            # 「지금·리플레이」 칩·동네 단추와 겹쳤다(56ddc10: 1101 에서 60자 22px·80자 40px). 폭마다 무대 안·단추·이름표·말풍선·몸 겹침 0 을 잰다.
            # 넘치면 화면이 출처·답 줄을 숨기고(tight) 그래도 넘치면 질문을 들어가는 줄 수로 줄임표(clamp, 전문은 title)로 한다
            PACE_JS = """(m) => { const c = document.querySelector('#pzThings .pz-qsign .pz-qin').getBoundingClientRect(), z = Plaza.stats().zoom, k = z.fit * z.z;
              const mx = m[0] * k, my = m[1] * k, out = []; let gap = Infinity;
              for (const a of document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')) for (const e of [a.querySelector('.pz-bubble'), a.querySelector('.pz-body')]) {
                if (!e || !e.offsetParent) continue; const r = e.getBoundingClientRect();
                if (r.left - mx < c.right && r.right + mx > c.left) gap = Math.min(gap, r.top - my - c.bottom);
                if (r.left - mx < c.right && r.right + mx > c.left && r.top - my < c.bottom && r.bottom + my > c.top) out.push(a.dataset.id); }
              return {over: out, gap: Math.round(gap * 10) / 10}; }"""
            NARROW = (701, 720, 760, 800, 900, 1000, 1100, 1101, 1113, 1150, 1180, 1185, 1197, 1209, 1232, 1240)
            NAR_JS = """([full, over, ui, pace]) => { const s = document.querySelector('#pzThings .pz-qsign'), q = s.querySelector('.pz-qq'), f = Plaza.stats().dqFit;
              const r = (0, eval)('(' + full + ')')(q.textContent); return {inStage: r.inStage, ui: (0, eval)('(' + ui + ')')(), over: (0, eval)('(' + over + ')')().over,
                pace: (0, eval)('(' + pace + ')')([22, 7]).over, mode: f && f.mode, lines: r.lines, title: q.title || null, shown: !!s.querySelector('.pz-qin').offsetParent}; }"""
            narrow = {}
            for vw in NARROW:
                pg.set_viewport_size({"width": vw, "height": 860})
                pg.wait_for_timeout(400)
                narrow[vw] = [pg.evaluate(SETQ_JS, ["(w) => (" + NAR_JS + ")(w)", t, [FULL_JS, OVER_JS, UI_JS, PACE_JS]]) for t in (Q3, Q80)]
            nar_ok = lambda r: r["shown"] and r["inStage"] and not r["ui"] and not r["over"] and not r["pace"]
            C.check("좁은 무대(701~1100·1101~1240, 60자·80자): 카드가 무대 안, 「지금·리플레이」 칩·동네 단추·날씨·이름표·사람 말풍선·몸(서성이기 여유 포함) 겹침 0",
                    all(nar_ok(r) for rs in narrow.values() for r in rs),
                    {v: [(r["mode"], r["lines"], r["inStage"], r["ui"], r["over"], r["pace"]) for r in rs] for v, rs in narrow.items()})
            C.check("좁은 무대: 질문을 줄인 꼴(clamp)이면 title 에 전문, 줄이지 않은 꼴이면 title 없음",
                    all((r["title"] == t) if r["mode"] == "clamp" else r["title"] is None for rs in narrow.values() for r, t in zip(rs, (Q3, Q80))),
                    {v: [r["mode"] for r in rs] for v, rs in narrow.items()})
            # 자 검사: 폭 맞춤을 끄고 56ddc10 꼴(왼쪽 x0 + 240, 폭 min(400px, 세계 560), 출처·답 줄 보임)로 돌리면 1101·701 에서 무대 밖·칩 겹침
            OLD_JS = """([nar]) => { const s = document.querySelector('#pzThings .pz-qsign'), q = s.querySelector('.pz-qin'), qq = s.querySelector('.pz-qq'), st = Plaza.stats();
              const keep = [s.style.left, q.style.width, s.className, qq.style.webkitLineClamp];
              s.style.left = st.dqCard[0] + 'px'; q.style.width = ''; s.classList.remove('tight', 'clamp', 'nofit'); qq.style.webkitLineClamp = '';
              const r = (0, eval)('(' + nar + ')')(); s.style.left = keep[0]; q.style.width = keep[1]; s.className = keep[2]; qq.style.webkitLineClamp = keep[3]; return r; }"""
            old = {}
            for vw in (701, 1101, 1185):
                pg.set_viewport_size({"width": vw, "height": 860})
                pg.wait_for_timeout(400)
                old[vw] = pg.evaluate(OLD_JS, ["() => (" + NAR_JS + ")([" + ", ".join(json.dumps(j) for j in (FULL_JS, OVER_JS, UI_JS, PACE_JS)) + "])"])
            C.check("자 검사: 폭 맞춤을 끈 56ddc10 꼴이면 701·1101·1185 에서 같은 판정이 「무대 밖」 또는 「단추 겹침」",
                    all(not r["inStage"] or r["ui"] for r in old.values()), {v: [r["inStage"], r["ui"]] for v, r in old.items()})
            # 하1(12-23 4차): 카드가 게시판 이름표 바로 위라 게시판 것으로 읽혔다. 이젤 이름표 위 끝에서 카드 왼쪽 변까지 점선(.pz-qlead).
            # 점선 양 끝이 카드 왼쪽 변·이젤 이름표 위 끝에 닿고, 지나는 길에 다른 이름표·사람 말풍선·몸(서성이기 여유 포함)이 없다
            LEAD_JS = """() => { const s = document.querySelector('#pzThings .pz-qsign'), l = s && s.querySelector('.pz-qlead'); if (!l || !l.offsetParent) return null;
              const c = s.querySelector('.pz-qin').getBoundingClientRect(), b = l.getBoundingClientRect(), z = Plaza.stats().zoom, k = z.fit * z.z, mx = 22 * k, my = 7 * k;
              const lab = document.querySelector('#pzThings .pz-place[data-place=daily_q]').getBoundingClientRect(), t = 3;
              const segs = [[b.left, b.top, b.left + t, b.bottom], [b.left, b.top, b.right, b.top + t]], out = [];
              const hit = (r, a, m = [0, 0]) => r.width > 0 && r.left - m[0] < a[2] && r.right + m[0] > a[0] && r.top - m[1] < a[3] && r.bottom + m[1] > a[1];
              for (const e of document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-place')) { if (e.dataset.place === 'daily_q') continue; if (segs.some((a) => hit(e.getBoundingClientRect(), a))) out.push(e.textContent.trim().slice(0, 8)); }
              for (const a of document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')) for (const e of [a.querySelector('.pz-bubble'), a.querySelector('.pz-body')])
                if (e && e.offsetParent && segs.some((g) => hit(e.getBoundingClientRect(), g, [mx, my]))) out.push(a.dataset.id);
              return {toCard: Math.abs(b.right - c.left) <= 1.5 && b.top > c.top && b.top < c.bottom, toEasel: Math.abs(b.bottom - lab.top) <= 1.5 && b.left > lab.left && b.left < lab.right, over: out}; }"""
            lead = {}
            for vw, vh in ((701, 860), (1101, 860), (1280, 860), (1440, 900), (1920, 1080)):
                pg.set_viewport_size({"width": vw, "height": vh})
                pg.wait_for_timeout(400)
                lead[vw] = [pg.evaluate(SWAP_JS, [LEAD_JS, k_, w_]) for k_, w_ in VARIANTS[:4]]
            C.check("이젤까지 점선: 카드 왼쪽 변 ↔ 이젤 이름표 위 끝에 닿고, 지나는 길에 다른 이름표·말풍선·몸(±22·±7) 없음(701·1101·1280·1440·1920 × 말풍선 꼴 넷)",
                    all(r and r["toCard"] and r["toEasel"] and not r["over"] for rs in lead.values() for r in rs), lead)
            nolead = pg.evaluate("(js) => { const l = document.querySelector('#pzThings .pz-qsign .pz-qlead'), d = l.style.display; l.style.display = 'none'; const r = (0, eval)('(' + js + ')')(); l.style.display = d; return r; }", LEAD_JS)
            C.check("자 검사: 점선을 숨기면 같은 판정이 「점선 없음」", nolead is None, nolead)
            # 서성이기 여유: 연출의 서성이기는 집 자리에서 가로 ±22·세로 ±7(세계)이다. 말풍선·몸을 그만큼 부풀려도 카드와 안 겹치는지 잰다
            pace = {}
            for vw, vh in ((1280, 860), (1440, 900), (1920, 1080)):
                pg.set_viewport_size({"width": vw, "height": vh})
                pg.wait_for_timeout(500)
                pace[vw] = [pg.evaluate(SWAP_JS, ["() => (" + PACE_JS + ")([22, 7])", k_, w_]) for k_, w_ in VARIANTS]
            C.check("서성이기 여유: 말풍선·몸을 가로 ±22·세로 ±7(세계) 부풀려도 카드와 겹침 0(1280·1440·1920 × 말풍선 꼴 다섯), 남는 세로 틈 > 0",
                    all(not r["over"] and r["gap"] > 0 for rs in pace.values() for r in rs), {v: [r["gap"] for r in rs] for v, rs in pace.items()})
            # 자 검사: 카드 아래 변을 가장 높은 말풍선 위 변 3px(세계) 위로 내리면 그냥 겹침은 0 인데 여유 판정은 「덮음」
            NEAR_JS = """([pace, over]) => { const s = document.querySelector('#pzThings .pz-qsign'), keep = s.style.top, z = Plaza.stats().zoom, k = z.fit * z.z;
              const top = Math.min(...[...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-bubble')].filter((b) => b.offsetParent).map((b) => b.getBoundingClientRect().top));
              const c = s.querySelector('.pz-qin').getBoundingClientRect();
              s.style.top = (parseFloat(keep) + (top - c.bottom) / k - 3) + 'px';
              const r = {pace: (0, eval)('(' + pace + ')')([22, 7]).over, plain: (0, eval)('(' + over + ')')().over}; s.style.top = keep; return r; }"""
            near_ = pg.evaluate(NEAR_JS, [PACE_JS, OVER_JS])
            C.check("자 검사: 카드를 가장 높은 말풍선 3px(세계) 위까지 내리면 그냥 겹침 0 이어도 서성이기 여유 판정은 「덮음」",
                    bool(near_["pace"]) and not near_["plain"], near_)
            # 연출 켬: 실제로 서성이게 두고 6초 동안 0.2초마다 잰다(게시판 사람이 움직였는지도 같이 — 안 움직였으면 판정이 빈 것)
            MOVE_JS = """() => Object.fromEntries([...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((a) => { const r = a.getBoundingClientRect(); return [a.dataset.id, [r.left, r.top]]; }))"""
            live = {}
            pg.evaluate("Plaza.setMotion(true)")
            for vw, vh in ((1280, 860), (1440, 900), (1920, 1080)):
                pg.set_viewport_size({"width": vw, "height": vh})
                pg.wait_for_timeout(600)
                p0, hits, moved = pg.evaluate(MOVE_JS), [], 0.0
                for _ in range(30):
                    pg.wait_for_timeout(200)
                    o = pg.evaluate(OVER_JS)
                    hits += o["over"] + pg.evaluate(UI_JS)
                    p1 = pg.evaluate(MOVE_JS)
                    moved = max([moved] + [abs(p1[i][0] - p0[i][0]) + abs(p1[i][1] - p0[i][1]) for i in p0 if i in p1])
                live[vw] = {"over": sorted(set(hits)), "moved_px": round(moved, 1)}
            pg.evaluate("Plaza.setMotion(false)")
            pg.set_viewport_size(DESKTOP["viewport"])
            pg.wait_for_timeout(400)
            C.check("연출 켬(서성이기): 1280·1440·1920 에서 6초 동안 카드 ↔ 말풍선·몸·단추·이름표 겹침 0, 사람이 실제로 움직임",
                    all(not r["over"] for r in live.values()) and any(r["moved_px"] > 1 for r in live.values()), live)
            lots = pg.evaluate("(() => { const st = Plaza.stats(); return {lots: Object.keys(st.lots).sort(), lot: st.places.daily_q.lot}; })()")
            C.check("자리 고정(12-23 검수): 이젤 칠판 lot = C1 [250, 690, 150, 80], 남은 빈 땅 = [W1, W2](W1 은 12-23 골드 장부 이사로 돌아옴)",
                    lots["lot"] == [250, 690, 150, 80] and lots["lots"] == ["W1", "W2"], lots)
            hr = (geo["thing"][3] - geo["thing"][1]) / geo["k"] / (0.105 * pg.evaluate("Plaza.stats().places.daily_q.prop[2]") + 22)
            C.check("크기(12-23 시설 크기 기준): 그림 높이 ÷ 그 발끝 캐릭터 키 = 소품 0.85~1.55 안", 0.85 <= hr <= 1.55, round(hr, 3))
            pic = pg.evaluate("(() => { const i = document.querySelector('#pzThings .pz-thing[data-place=daily_q] img'); return i ? [i.getAttribute('src'), i.complete && i.naturalWidth > 0] : null; })()")
            C.check("그림 places/question.png 이 읽힘", bool(pic) and pic[0].split("?")[0].endswith("places/question.png") and pic[1], pic)
            if capture:
                pg.screenshot(path=str(capture / "question-center-1280.png"))
            w = _open(pg)
            C.check("팝업: 질문 큰 글씨, 첫 줄 수 = 스냅샷, 답 줄 = 스냅샷 answers 순서, 지난 질문 = recent",
                    w["big"] == Q3 and bool(w["stat"]) and w["stat"].get("n") == str(td.get("answer_count"))
                    and w["rows"] == [a["id"] for a in td.get("answers") or []] and w["past"] == [r["id"] for r in dq.get("recent") or []],
                    [w["big"], w["stat"], len(w["rows"])])
            C.check("팝업 끝줄: 규칙(하루 한 번·한 줄·자정 KST)", "하루 한 번" in w["text"] and "자정" in w["text"], w["text"][-160:])
            if capture:
                pg.screenshot(path=str(capture / "question-popup-1280.png"))
            pg.evaluate("Plaza.closeSpot()")
            hit = pg.evaluate("(() => { const s = document.querySelector('#pzThings .pz-qsign .pz-qin'), r = s.getBoundingClientRect(); "
                              "const e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !!(e && e.closest('.pz-qsign')); })()")
            C.check("질문 카드 가운데를 누르면 카드가 받는다(다른 것에 안 가림)", hit, hit)
            pg.click("#pzThings .pz-qsign .pz-qin")
            pg.wait_for_function("() => Plaza.spot().ready && Plaza.spot().zone === 'daily_q'", timeout=15000)
            C.check("질문 카드를 누르면 질문 자리 팝업", True, "")
            pg.evaluate("Plaza.closeSpot()")
            # 12-23 검수: 리플레이 카드는 건 시각(asked_at) 전엔 안 보이고, 답 수는 리플레이 시각까지 그날 행으로 센다(「지금」 값이 아니다)
            asked = dt.datetime.fromisoformat(td["asked_at"])
            # 12-23 5차 하: 「지금」 1101 맞춤 값을 리플레이 들어가기 전에 재 둔다(돌아왔을 때 이 값이어야 한다)
            pg.set_viewport_size({"width": 1101, "height": 860})
            pg.wait_for_timeout(400)
            now1101 = pg.evaluate("Plaza.stats().dqFit")
            pg.set_viewport_size(DESKTOP["viewport"])
            pg.wait_for_timeout(400)
            pg.evaluate("(d) => Plaza.replay({date: d, speed: 1, autopause: false})", R["D2"])
            pg.wait_for_function("(d) => Plaza.stats().date === d && Plaza.stats().expected !== null", arg=R["D2"], timeout=20000)
            CARD = "(() => { const c = document.querySelector('#pzThings .pz-qsign.past'); return c ? {hidden: c.hidden, n: (c.querySelector('.pz-qn') || {}).textContent, thread: c.dataset.thread} : null; })()"
            times = sorted(dt.datetime.fromisoformat(r[0]) for r in _db(
                S, "SELECT created_at FROM posts WHERE thread_id=? AND author<>'operator' AND visibility='visible'", (R["t3"],)))
            seen = []
            for at in (asked - dt.timedelta(minutes=1), times[1] + dt.timedelta(seconds=1)):
                pg.evaluate("(iso) => Plaza.seek(iso)", at.isoformat(timespec="seconds"))
                pg.wait_for_timeout(150)
                seen.append(pg.evaluate(CARD))
            C.check("리플레이 카드: 건 시각 1분 전엔 숨김, 둘째 답 1초 뒤엔 「답 2」(지금 답 수가 아니라 그때까지 단 답), 그날 질문 글타래",
                    all(seen) and seen[0]["hidden"] and not seen[1]["hidden"] and seen[1]["n"] == "답 2"
                    and td.get("answer_count", 0) > 2 and seen[1]["thread"] == R["t3"], [seen, td.get("answer_count")])
            # ── 12-23 5차: 리플레이에서만 뜨는 안내 띠(#pzReplayNote)와 「지금 광장 보기」 단추. 4차 판정은 「지금」 화면만 재서
            # 49920c6 에서 701·1101·1180·1280 의 카드 머리·질문 첫 줄이 띠·단추에 가린 것을 못 잡았다. 리플레이 상태에서 열여섯 폭 + 1280·1440·1920 × 60자·80자로
            # 카드 ↔ 띠·단추·칩·동네 단추·날씨·이름표 겹침 0, 카드가 무대 안. 비킬 자리가 없으면 지도 위 카드를 접는다(nofit, 이름표는 남음)
            RP_JS = """([full, ui]) => { const s = document.querySelector('#pzThings .pz-qsign'), q = s.querySelector('.pz-qq'), c = s.querySelector('.pz-qin'), f = Plaza.stats().dqFit;
              const n = document.getElementById('pzReplayNote'), shown = !!c.offsetParent && !s.hidden;
              const hit = (e) => { if (!shown || !e || !e.offsetParent) return false; const a = c.getBoundingClientRect(), r = e.getBoundingClientRect();
                return r.width > 0 && r.left < a.right - 0.5 && r.right > a.left + 0.5 && r.top < a.bottom - 0.5 && r.bottom > a.top + 0.5; };
              const r = shown ? (0, eval)('(' + full + ')')(q.textContent) : {inStage: true, lines: 0};
              return {past: s.classList.contains('past'), noteOn: !!n && !n.hidden && !!n.offsetParent, note: hit(n), btn: hit(n && n.querySelector('button')),
                ui: shown ? (0, eval)('(' + ui + ')')() : [], inStage: r.inStage, shown, mode: f && f.mode, avoid: f && f.avoid, lines: r.lines,
                title: q.title || null}; }"""
            RP_W = NARROW + (1280, 1440, 1920)
            rp_ok = lambda r: r["past"] and r["noteOn"] and not r["note"] and not r["btn"] and not r["ui"] and r["inStage"]
            rpl = {}
            for vw in RP_W:
                pg.set_viewport_size({"width": vw, "height": 860})
                pg.wait_for_timeout(400)
                rpl[vw] = [pg.evaluate(SETQ_JS, ["(w) => (" + RP_JS + ")(w)", t, [FULL_JS, UI_JS]]) for t in (Q3, Q80)]
            C.check("리플레이(12-23 5차): 열여섯 폭 + 1280·1440·1920 × 60자·80자에서 카드 ↔ 안내 띠·「지금 광장 보기」 단추·칩·동네 단추·날씨·이름표 겹침 0, 카드가 무대 안",
                    all(rp_ok(r) for rs in rpl.values() for r in rs),
                    {v: [(r["mode"], r["avoid"], r["lines"], r["note"], r["btn"], r["ui"], r["inStage"]) for r in rs] for v, rs in rpl.items()})
            C.check("리플레이: 1440·1920 은 질문 전문(full), 60자는 띠와 안 겹쳐 비키지 않음(80자 1440 은 카드가 높아 오른쪽으로 비킴), 질문을 줄인 꼴이면 title 에 전문",
                    all(r["mode"] == "full" for v in (1440, 1920) for r in rpl[v]) and all(rpl[v][0]["avoid"] is None for v in (1440, 1920))
                    and all((r["title"] == t) if r["mode"] == "clamp" else r["title"] is None for rs in rpl.values() for r, t in zip(rs, (Q3, Q80))),
                    {v: [(r["mode"], r["avoid"]) for r in rs] for v, rs in rpl.items()})
            # 12-23 손질(5차 검수 하1): 1280 리플레이에서 띠를 피해 오른쪽으로 비킨 카드가 세계 800 에 묶여 폭 176px·질문 5줄이었다.
            # 비킬 땐 무대 위 단추(동네 단추·날씨) 앞까지 쓴다. 60자 3줄·80자 4줄 안, 카드 오른쪽 끝 ≤ 단추 왼쪽 − 8.
            # 자 검사: 같은 자리에서 폭만 세계 800 까지로 되돌리면(633325d 꼴) 60자도 5줄 넘음
            WIDE_JS = """(w) => { const f = Plaza.stats().dqFit, c = document.querySelector('#pzThings .pz-qsign .pz-qin'), q = c.querySelector('.pz-qq');
              const ln = () => Math.round(q.getBoundingClientRect().height / parseFloat(getComputedStyle(q).lineHeight));
              const wr = document.getElementById('pzWrap').getBoundingClientRect(), cr = c.getBoundingClientRect();
              const r = {mode: f.mode, avoid: f.avoid, lines: ln(), width: Math.round(cr.width), over: +((cr.right - wr.left) - f.px[2]).toFixed(1)};
              c.style.width = Math.max(140, Math.min(400, f.px[1] - f.px[0])) + 'px'; r.old = ln(); r.oldWidth = Math.round(c.getBoundingClientRect().width); return r; }"""
            pg.set_viewport_size({"width": 1280, "height": 860})
            pg.wait_for_timeout(400)
            wide = [pg.evaluate(SETQ_JS, ["(w) => (" + WIDE_JS + ")(w)", t, t]) for t in (Q3, Q80)]
            C.check("리플레이 1280(띠를 피해 오른쪽으로 비킴): 질문 전문(full), 60자 3줄·80자 4줄 안, 카드 오른쪽 끝이 동네 단추·날씨 왼쪽 − 8 안",
                    all(r["mode"] == "full" and r["avoid"] == "right" and r["over"] <= 0.5 for r in wide)
                    and wide[0]["lines"] <= 3 and wide[1]["lines"] <= 4, wide)
            C.check("자 검사: 같은 자리에서 폭을 세계 800 까지로 되돌리면(633325d 꼴) 1280 리플레이 60자 질문이 5줄 이상",
                    wide[0]["old"] >= 5 and wide[0]["oldWidth"] < wide[0]["width"], wide)
            # 12-23 손질 넷째: 위 판정은 시험 서버에 실제 날씨가 없어 짧은 활동 날씨 띠로만 쟀다. 실제 화면(날씨 있음)은 리플레이 띠가
            # 「지금 서울 구름 · 낮 · 리플레이 시각과 무관 · 광장 기운 흐림」(320px)이라 카드가 172px·5줄이었다. 같은 판정을 실제 길이 띠(?weather=cloudy-day,
            # 장소 「서울」·구름 · 낮 = 실제 화면과 같은 글자)로. 「리플레이 시각과 무관」은 title·aria-label 에 남는다.
            # 자 검사: 띠 글자를 앞 판 꼴(보이는 글자에 붙임)로 되돌리고 다시 맞추면 60자가 5줄 넘거나 전문이 안 됨
            wctx = br.new_context(**DESKTOP)
            wpg = wctx.new_page()
            werrs = []
            wpg.on("pageerror", lambda e: werrs.append(str(e)))
            wpg.goto(S.url + "/?view=flat&mode=now&motion=0&weather=cloudy-day")
            wpg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
            wpg.evaluate(DQ_DISTRICT_JS)
            wpg.evaluate("(d) => Plaza.replay({date: d, speed: 1, autopause: false})", R["D2"])
            wpg.wait_for_function("(d) => Plaza.stats().date === d && Plaza.stats().expected !== null", arg=R["D2"], timeout=20000)
            wpg.evaluate("(iso) => Plaza.seek(iso)", (times[1] + dt.timedelta(seconds=1)).isoformat(timespec="seconds"))
            wpg.wait_for_timeout(400)
            CHIP_JS = """() => { const e = document.getElementById('pzWeather'), r = e.getBoundingClientRect(), c = e.cloneNode(true), sr = e.querySelector('.pz-sr');
              c.querySelectorAll('.pz-sr').forEach((x) => x.remove());
              return {text: c.textContent, title: e.title || null, sr: sr ? sr.textContent : null, srHidden: sr ? sr.getBoundingClientRect().width <= 1 : null,
                aria: e.getAttribute('aria-label'), width: Math.round(r.width)}; }"""
            chip = wpg.evaluate(CHIP_JS)
            wwide = [wpg.evaluate(SETQ_JS, ["(w) => (" + WIDE_JS + ")(w)", t, t]) for t in (Q3, Q80)]
            wrp = [wpg.evaluate(SETQ_JS, ["(w) => (" + RP_JS + ")(w)", t, [FULL_JS, UI_JS]]) for t in (Q3, Q80)]
            C.check("리플레이 1280 실제 날씨 띠(서울 구름 · 낮): 보이는 글자는 「지금 서울 구름 · 낮 · 광장 기운 …」, 「리플레이 시각과 무관」은 title 과 화면 밖 글자(.pz-sr, 폭 1px 이하)에, aria-label 없음",
                    chip["text"].startswith("지금 서울 구름 · 낮 · 광장 기운 ") and "무관" not in chip["text"]
                    and "리플레이 시각과 무관" in (chip["title"] or "") and "리플레이 시각과 무관" in (chip["sr"] or "") and chip["srHidden"]
                    and chip["aria"] is None, chip)
            C.check("리플레이 1280 실제 날씨 띠: 카드가 오른쪽으로 비켜 질문 전문(full), 60자 3줄·80자 4줄 안, 띠·동네 단추 왼쪽 − 8 안, 겹침 0·무대 안",
                    all(r["mode"] == "full" and r["avoid"] == "right" and r["over"] <= 0.5 for r in wwide)
                    and wwide[0]["lines"] <= 3 and wwide[1]["lines"] <= 4 and all(rp_ok(r) for r in wrp),
                    {"wide": wwide, "rp": [(r["mode"], r["avoid"], r["lines"], r["note"], r["btn"], r["ui"], r["inStage"]) for r in wrp], "chip": chip})
            OLDCHIP_JS = """([wide]) => { const e = document.getElementById('pzWeather'), keep = e.innerHTML;
              e.innerHTML = keep.replace(/<span class="pz-sr">.*?<\/span>/, '').replace(' · 광장 기운', ' · 리플레이 시각과 무관 · 광장 기운'); const w = Math.round(e.getBoundingClientRect().width);
              Plaza.fitDqCard(); const r = (0, eval)('(' + wide + ')')(); r.chipWidth = w; e.innerHTML = keep; Plaza.fitDqCard(); return r; }"""
            wold = wpg.evaluate(SETQ_JS, ["(w) => (" + OLDCHIP_JS + ")(w)", Q3, ["() => (" + WIDE_JS + ")()"]])
            C.check("자 검사: 띠 글자를 앞 판 꼴(「리플레이 시각과 무관」을 보이는 글자에)로 되돌리면 1280 리플레이 60자 질문이 3줄을 넘거나 전문이 아님(시험 글꼴 4줄·182px, 실제 화면 5줄·172px)",
                    wold["chipWidth"] > chip["width"] + 60 and (wold["lines"] > 3 or wold["mode"] != "full"), [wold, chip["width"]])
            C.check("페이지 오류 0 (실제 날씨 띠)", not werrs, werrs[:2])
            if capture:
                wpg.screenshot(path=str(capture / "question-replay-weather-1280.png"))
            wctx.close()
            # 12-23 검수 하1: 첫 날씨 응답이 늦게 와 띠 글자가 바뀌는 경우. 날씨는 스냅샷과 따로 읽어(load) 늦게 오면 drawThings 를 다시 부른다.
            # 그때 띠를 카드 맞춤보다 먼저 써야 맞춤이 새 띠 폭으로 잰다. 장소 이름은 설정으로 20자까지(weather.py) 라 긴 띠도 생긴다.
            # weather.json 응답을 붙잡아 두었다가 리플레이 1280 에 들어간 뒤 내보내고: 맞춤 = 다시 잰 값, 카드 ↔ 띠 겹침 0.
            # 자 검사: plaza.js 를 띠 쓰기를 맞춤 뒤로 돌린 사본으로 주면 같은 판정이 「맞춤이 낡음」 또는 「겹침」
            LATE_PLACE = "서울특별시 종로구 세종로"
            def late_weather(js_text=None):
                lctx = br.new_context(**DESKTOP)
                lpg = lctx.new_page()
                lerrs, held = [], []
                lpg.on("pageerror", lambda e: lerrs.append(str(e)))
                lpg.route("**/weather.json", lambda route: held.append(route))
                if js_text is not None:
                    lpg.route("**/web/plaza.js*", lambda route: route.fulfill(status=200, content_type="text/javascript; charset=utf-8", body=js_text))
                lpg.goto(S.url + "/?view=flat&mode=now&motion=0")
                lpg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
                lpg.evaluate(DQ_DISTRICT_JS)
                lpg.evaluate("(d) => Plaza.replay({date: d, speed: 1, autopause: false})", R["D2"])
                lpg.wait_for_function("(d) => Plaza.stats().date === d && Plaza.stats().expected !== null", arg=R["D2"], timeout=20000)
                lpg.evaluate("(iso) => Plaza.seek(iso)", (times[1] + dt.timedelta(seconds=1)).isoformat(timespec="seconds"))
                lpg.evaluate(SETQ_JS.replace("q.textContent = keep; if (Plaza.fitDqCard) Plaza.fitDqCard(); ", ""), ["(w) => 0", Q3, 0])   # 60자 질문을 걸어 둔 채
                lpg.wait_for_timeout(400)
                before = lpg.evaluate(CHIP_JS)
                n_held = len(held)
                body = json.dumps({"place": LATE_PLACE, "weather": {"sky": "cloudy", "daylight": "day"}}, ensure_ascii=False)
                for rt in held:
                    rt.fulfill(status=200, content_type="application/json; charset=utf-8", body=body)
                lpg.wait_for_function("(p) => document.getElementById('pzWeather').textContent.includes(p)", arg=LATE_PLACE, timeout=10000)
                lpg.wait_for_timeout(300)
                LATE_JS = """() => { const f = Plaza.stats().dqFit, c = document.querySelector('#pzThings .pz-qsign .pz-qin'), e = document.getElementById('pzWeather');
                  const a = c.getBoundingClientRect(), w = e.getBoundingClientRect();
                  const over = !!c.offsetParent && a.left < w.right - 0.5 && a.right > w.left + 0.5 && a.top < w.bottom - 0.5 && a.bottom > w.top + 0.5;
                  const was = {left: f.left, width: f.width, mode: f.mode, px: f.px}; Plaza.fitDqCard(); const g = Plaza.stats().dqFit;
                  return {was, fresh: {left: g.left, width: g.width, mode: g.mode, px: g.px}, over, chipW: Math.round(w.width)}; }"""
                r = lpg.evaluate(LATE_JS)
                r.update(before=before["width"], held=n_held, errs=lerrs[:2])
                lctx.close()
                return r
            late = late_weather()
            C.check("늦게 온 첫 날씨(장소 13자로 띠가 길어짐): 리플레이 1280 질문 카드 맞춤 = 다시 잰 값, 카드 ↔ 날씨 띠 겹침 0, 페이지 오류 0",
                    late["held"] >= 1 and late["chipW"] > late["before"] + 40 and late["was"] == late["fresh"] and not late["over"] and not late["errs"], late)
            src = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
            a1, a2 = '    document.getElementById("pzThings").innerHTML = html;\n', "    fitDqCard();\n    if (!now) syncDqReplay();\n"
            if src.count(a1) == 1 and src.count(a2) == 1:
                mut = src.replace(a2, "    if (!now) syncDqReplay();\n").replace(a1, a1 + "    fitDqCard();\n")
                lm = late_weather(mut)
                C.check("자 검사: 띠 쓰기를 카드 맞춤 뒤로 돌린 plaza.js 면 늦게 온 날씨에서 「맞춤이 낡음」 또는 「카드 ↔ 띠 겹침」",
                        lm["held"] >= 1 and (lm["was"] != lm["fresh"] or lm["over"]), lm)
            else:
                C.check("자 검사: 띠 쓰기 순서 변이에 바꿀 글자", False, [src.count(a1), src.count(a2)])
            # 자 검사: 안내 띠를 비킬 대상에서 빼고(띠를 잠깐 숨긴 채 맞춘 뒤 다시 보임 = 49920c6 꼴) 같은 판정을 대면 701·1101·1180·1280 에서 「띠·단추 겹침」
            OLD_RP_JS = """([rp]) => { const n = document.getElementById('pzReplayNote'); n.hidden = true; Plaza.fitDqCard(); n.hidden = false;
              const r = (0, eval)('(' + rp + ')')(); Plaza.fitDqCard(); return r; }"""
            rp_old = {}
            for vw in (701, 1101, 1180, 1280):
                pg.set_viewport_size({"width": vw, "height": 860})
                pg.wait_for_timeout(400)
                rp_old[vw] = pg.evaluate(OLD_RP_JS, ["() => (" + RP_JS + ")([" + json.dumps(FULL_JS) + ", " + json.dumps(UI_JS) + "])"])
            C.check("자 검사: 안내 띠를 비킬 대상에서 뺀 49920c6 꼴이면 701·1101·1180·1280 에서 같은 판정이 「띠 또는 단추 겹침」",
                    all(r["note"] or r["btn"] for r in rp_old.values()), {v: [r["note"], r["btn"], r["mode"]] for v, r in rp_old.items()})
            # 12-23 5차 하: 리플레이에서 「지금」으로 돌아오면 카드 맞춤이 리플레이 칩·띠 기준으로 남았다(1101 left 164→233·폭 226→157 꼴). 돌아온 뒤 값 = 리플레이 전 값 = 다시 잰 값
            pg.set_viewport_size({"width": 1101, "height": 860})
            pg.wait_for_timeout(400)
            rp1101 = pg.evaluate("Plaza.stats().dqFit")
            pg.evaluate("Plaza.setMode('now')")
            back = pg.evaluate("(() => { const a = Plaza.stats().dqFit; Plaza.fitDqCard(); return [a, Plaza.stats().dqFit]; })()")
            C.check("리플레이 → 「지금」: 질문 카드 맞춤(left·폭·꼴)이 리플레이 전 「지금」 값과 같고 다시 잰 값과도 같음(1101)",
                    bool(now1101) and all(b and (b["left"], b["width"], b["mode"]) == (now1101["left"], now1101["width"], now1101["mode"]) for b in back)
                    and bool(rp1101) and rp1101["left"] != now1101["left"], {"now": now1101, "replay": rp1101, "back": back})
            pg.set_viewport_size(DESKTOP["viewport"])
            pg.wait_for_timeout(300)
            C.check("페이지 오류 0 (데스크톱)", not errs, errs[:2])
            ctx.close()
            iso_card_checks(C, S, br, R, td, Q3, capture)

            perr = []
            ctx = br.new_context(**PHONE)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: perr.append(str(e)))
            pg.goto(S.url + "/?mode=now&motion=0")
            pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
            pg.wait_for_timeout(700)
            tick = pg.evaluate("(() => { const b = document.querySelector('#pzTicker .pz-tkq .pz-tkqb'); return b ? [b.innerText, getComputedStyle(b).backgroundColor, getComputedStyle(b).color, !!document.querySelector('#pzThings .pz-qsign')] : null; })()")
            C.check("폰: 새 띠 없이 #pzTicker 맨 앞 줄에 질문(16자)·답 수, 흰 글씨·#a34d7e 바탕, 지도 위 카드는 안 그림",
                    bool(tick) and Q3[:10] in tick[0] and f"답 {td.get('answer_count')}" in tick[0] and tick[1] == "rgb(163, 77, 126)"
                    and tick[2] == "rgb(255, 255, 255)" and tick[3] is False, tick)
            pg.click("#pzTicker .pz-tkq .pz-tkqb")
            pg.wait_for_function("() => Plaza.spot().ready && Plaza.spot().zone === 'daily_q'", timeout=15000)
            C.check("폰: 소식 띠 질문 줄을 누르면 질문 자리 팝업", True, "")
            pg.evaluate("Plaza.closeSpot()")
            card = pg.evaluate("(() => { const c = document.querySelector('#pzElsewhere .pz-qcard'); return c ? c.innerText : null; })()")
            C.check("폰: 장면 아래 카드에 질문 전문·최근 답 두 줄·답 수", bool(card) and Q3 in card and f"답 {td.get('answer_count')}" in card
                    and all(a["body"][:8] in card for a in (td.get("answers") or [])[:2]), card)
            if capture:
                pg.screenshot(path=str(capture / "question-phone-390.png"), full_page=True)
            b = pg.locator("#pzElsewhere .pz-qcard").bounding_box()
            opened = None
            if b:
                pg.touchscreen.tap(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2)
                try:
                    pg.wait_for_function("() => Plaza.spot().ready", timeout=15000)
                    opened = pg.evaluate("Plaza.spot().zone")
                except Exception:
                    opened = None
            C.check("폰: 카드 한 번 탭 → 질문 자리 팝업", opened == "daily_q", opened)
            # 12-23 검수 「폰 팝업 캡처의 파란 선택 영역 두 줄」: 글 선택이 아니라 크롬 탭 강조(카드 자리, 잠깐)였다. 카드는 탭 강조를 끄고, 선택이 안 생기는지 잰다
            selq = pg.evaluate("(() => { const s = getSelection(); return [s.type, s.toString().length, getComputedStyle(document.querySelector('#pzElsewhere .pz-qcard')).webkitTapHighlightColor]; })()")
            C.check("폰: 카드 탭 뒤 글 선택 없음(Range 아님·선택 글자 0), 카드 탭 강조 투명", selq[0] != "Range" and selq[1] == 0
                    and selq[2] in ("rgba(0, 0, 0, 0)", "transparent"), selq)
            if capture:
                pg.screenshot(path=str(capture / "question-popup-phone-390.png"))
            C.check("페이지 오류 0 (폰)", not perr, perr[:2])
            ctx.close()
        finally:
            br.close()


def empty_screen(C: Checks, capture: Path | None, screen: bool):
    """질문이 한 번도 없는 새 서버: 이름표 「질문 준비 중」, 팻말 없음, 팝업 빈 상태"""
    S = Server().start()
    try:
        dq = _dq(S)
        C.check("새 서버: daily_question today null·recent []", dq.get("today") is None and dq.get("recent") == [], str(dq))
        if not screen:
            return
        from playwright.sync_api import sync_playwright
        errs = []
        with sync_playwright() as p:
            br = p.chromium.launch()
            try:
                pg = br.new_page(**DESKTOP)
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(S.url + "/?mode=now&motion=0")
                pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzThings .pz-zone').length >= 10", timeout=30000)
                pg.evaluate(DQ_DISTRICT_JS)
                pg.wait_for_timeout(500)
                lab = pg.evaluate("(document.querySelector('#pzThings .pz-place[data-place=daily_q]') || {}).textContent || null")
                sign = pg.evaluate("!!document.querySelector('#pzThings .pz-qsign')")
                C.check("빈 상태(질문이 한 번도 없음): 이름표 「이젤 칠판 · 질문 준비 중」, 지도 위 카드 없음", bool(lab) and " ".join(lab.split()) == "이젤 칠판 · 질문 준비 중" and not sign, [lab, sign])
                w = _open(pg)
                C.check("빈 상태 팝업: 「오늘 질문은 아직 걸리지 않았어요」, 지난 질문도 없음 문구", "아직 걸리지 않았어요" in w["text"]
                        and w["empty"] and "지난 질문도 없어요" in w["text"], w["text"][:200])
                if capture:
                    pg.screenshot(path=str(capture / "question-empty-popup-1280.png"))
                C.check("빈 상태: 페이지 오류 0", not errs, errs[:2])
            finally:
                br.close()
    finally:
        S.stop()


def run(C: Checks, capture: Path | None = None, screen: bool = True) -> dict:
    S = Server().start()
    try:
        R = _run(C, S)
        if screen:
            screen_checks(C, S, R, capture)
    finally:
        S.stop()
    empty_screen(C, capture, screen)
    return {"checks": len(C.rows), "failed": len(C.failed)}


def run_stage2(C: Checks) -> dict:
    """run_stage2 용: 브라우저 없이 서버·공개 칸·운영자 판정만"""
    S = Server().start()
    try:
        _run(C, S)
    finally:
        S.stop()
    empty_screen(C, None, False)
    return {"checks": len(C.rows)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture")
    ap.add_argument("--no-screen", action="store_true")
    a = ap.parse_args(argv)
    cap = Path(a.capture).expanduser() if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)
    C = Checks()
    try:
        run(C, cap, screen=not a.no_screen)
    except Exception as e:   # 옛 판에 대면 명령이 없어 중간에 멈출 수 있다 — 멈춘 것도 실패로 센다
        C.check("완주", False, f"{type(e).__name__}: {e}"[:300])
    print(f"\n이젤 칠판(오늘의 질문): {len(C.rows) - len(C.failed)}/{len(C.rows)} 통과")
    return 1 if C.failed else 0


if __name__ == "__main__":
    sys.exit(main())
