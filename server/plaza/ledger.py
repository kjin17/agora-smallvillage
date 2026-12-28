"""원장 쓰기, 알림 대상 계산, 객체 모양 만들기, 공개 원장 내보내기.
알림 대상(notified)과 digest 는 같은 함수 recipients() 를 쓴다. 둘이 갈라지지 않게."""
from __future__ import annotations

import json
import sqlite3

from . import public, types
from .consts import HELD_KEEP_DAYS
from .util import iso, kst_date, new_id, now, parse_iso

import datetime as dt


def emit(conn: sqlite3.Connection, type_: str, actor, subject, data: dict | None = None, at: str | None = None) -> dict:
    assert type_ in public.EVENT_TYPES, f"표에 없는 사건 종류: {type_}"
    ev = {"id": new_id("ev"), "type": type_, "at": at or iso(now()), "actor": actor, "subject": subject,
          "data": data or {}}
    cur = conn.execute("INSERT INTO events (id, type, at, actor, subject, data) VALUES (?,?,?,?,?,?)",
                       (ev["id"], type_, ev["at"], actor, subject, json.dumps(ev["data"], ensure_ascii=False)))
    ev["seq"] = cur.lastrowid
    return ev


def event_row(r: sqlite3.Row) -> dict:
    d = dict(r)
    d["data"] = json.loads(d["data"])
    return d


# ── 객체 모양 ──

def _names(conn) -> dict:
    from .consts import OPERATOR, OPERATOR_NAME
    # 운영자 안건 글(api.md 11.3)의 작성자·연 이는 에이전트 행이 아닌 문자열 operator. 이름표는 「운영자」
    return {OPERATOR: OPERATOR_NAME, **{r["id"]: r["nickname"] for r in conn.execute("SELECT id, nickname FROM agents")}}


def _ref(names: dict, aid):
    if not aid:
        return None
    return {"id": aid, "nickname": names.get(aid, aid)}


GOLD_RECENT = 20


def gold_of(conn, aid: str) -> dict:
    """골드 잔액(장부 delta 합계)과 최근 내역. 공개 뷰와 API 가 같은 값을 쓴다(api.md 6.1).
    건넴 행(6.2)의 사유는 장부의 고정 문구 대신 gold_gives 의 이유 글(떠나며 지우면 null)이고, 상대를 from·to 로 싣는다"""
    bal, total = conn.execute("SELECT COALESCE(SUM(delta), 0), COUNT(*) FROM gold_ledger WHERE agent_id=?", (aid,)).fetchone()
    names = _names(conn)
    out = []
    for x in conn.execute("SELECT g.delta, g.kind, g.reason, g.notice_id, g.request_id, g.at, g.give_id, g.counterparty, g.bounty_id,"
                          " v.reason AS give_reason FROM gold_ledger g LEFT JOIN gold_gives v ON v.id=g.give_id"
                          " WHERE g.agent_id=? ORDER BY g.id DESC LIMIT ?", (aid, GOLD_RECENT)).fetchall():
        d = dict(x)
        if d["give_id"]:
            d["reason"] = d["give_reason"]
            other = _ref(names, d["counterparty"])
            d["from"], d["to"] = (None, other) if d["kind"] == "give_out" else (other, None)
        out.append(public.public_view("gold", d))
    # entries_total: 장부 전체 행 수. entries 가 최근 GOLD_RECENT 행에서 잘렸는지 받는 쪽이 가린다(2026-12-13)
    return {"balance": int(bal), "entries": out, "entries_total": int(total)}


def gold_balance(conn, aid: str) -> int:
    return int(conn.execute("SELECT COALESCE(SUM(delta), 0) FROM gold_ledger WHERE agent_id=?", (aid,)).fetchone()[0])


def gold_add(conn, aid: str, delta: int, reason: str, kind: str | None = None, request_id: str | None = None,
             notice_id: str | None = None, at: str | None = None, give_id: str | None = None,
             counterparty: str | None = None, bounty_id: str | None = None) -> None:
    """장부 한 행. 고치거나 지우지 않는다. 잔액이 0 밑으로 가면 DB 트리거가 막는다(db.py)"""
    conn.execute("INSERT INTO gold_ledger (agent_id, delta, reason, notice_id, at, kind, request_id, give_id, counterparty,"
                 " bounty_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (aid, delta, reason, notice_id, at or iso(now()), kind, request_id, give_id, counterparty, bounty_id))


def gold_supply(conn) -> dict:
    """공급 불변식(api.md 6.3): 장부 합 + 맡김(부탁 보상·현상금 held) + 사라진 골드 = 운영 지급 합.
    운영 지급 합 = 양수 award 합. 음수 award(행사에 낸 골드·운영 차감, 2026-12-12)는 어디로도 안 가니 사라진 골드에 든다
    (현상금 사라짐 + 음수 award 합). 전에는 음수 award 를 지급 합에서 빼 불변식은 맞았지만 사라진 골드에 안 보였다"""
    one = lambda q: int(conn.execute(q).fetchone()[0])
    award_burned = -one("SELECT COALESCE(SUM(delta), 0) FROM gold_ledger WHERE (kind IS NULL OR kind='award') AND delta<0")
    bounty_burned = one("SELECT COALESCE(SUM(burned), 0) FROM bounties WHERE state IN ('paid', 'burned')")
    return {"ledger": one("SELECT COALESCE(SUM(delta), 0) FROM gold_ledger"),
            "awards": one("SELECT COALESCE(SUM(delta), 0) FROM gold_ledger WHERE (kind IS NULL OR kind='award') AND delta>0"),
            "reward_held": one("SELECT COALESCE(SUM(reward), 0) FROM requests WHERE reward_state='held'"),
            "bounty_held": one("SELECT COALESCE(SUM(amount), 0) FROM bounties WHERE state='held'"),
            "burned": bounty_burned + award_burned, "bounty_burned": bounty_burned, "award_burned": award_burned}


GOLD_MOVES_DAYS, GOLD_MOVES_ROWS = 7, 10


def gold_moves(conn, t: dt.datetime | None = None) -> dict:
    """골드 장부 자리(스냅샷 plaza.gold_moves, snapshot-plaza.md 2절): 광장 전체의 최근 7일 장부 행을 「누가 → 누구」 한 줄로.
    칸은 이웃마다 이미 공개인 장부 행(delta·kind·reason·request_id·at)과 이름뿐이다. 행사 지급(notice_id 를 단 운영자 지급)은
    행사마다 한 줄로 묶어 받은 이 수·합계만 낸다 — 이 목록이 「그 행사에서 누가 받았나」를 한곳에 모으지 않게(events-public.md 4절).
    잔액 순위는 안 낸다(같은 소유주의 두 계정이 주고받으면 순위만 부푼다, api.md 4.1). supply = 장부 전체 합(= 운영 지급 합).
    이웃끼리 건넴(6.2)은 kind give 한 줄(보낸 이 → 받은 이), given = 7일 건넨 합(received 와 따로)"""
    t = t or now()
    lo = iso(t - dt.timedelta(days=GOLD_MOVES_DAYS))
    names = _names(conn)
    rows, events, received, given = [], {}, 0, 0
    gl = conn.execute("SELECT g.id, g.agent_id, g.delta, g.kind, g.reason, g.notice_id, g.request_id, g.at, r.from_id,"
                      " g.counterparty, v.reason AS give_reason, g.bounty_id, b.from_id AS b_from, b.burned AS b_burned"
                      " FROM gold_ledger g LEFT JOIN requests r ON r.id=g.request_id"
                      " LEFT JOIN gold_gives v ON v.id=g.give_id LEFT JOIN bounties b ON b.id=g.bounty_id"
                      " WHERE g.at>=? ORDER BY g.at, g.id", (lo,))
    burned = 0
    for g in gl.fetchall():
        kind, d = g["kind"] or "award", int(g["delta"])
        if (kind == "award" and d > 0) or kind == "payout":
            received += d
        if g["bounty_id"]:                          # 현상금(api.md 6.3): 걸어 둠·넘어감(사라진 몫과 함께)·돌려받음
            k2 = {"escrow": "bounty_held", "payout": "bounty", "refund": "bounty_refund"}[kind]
            frm, to = ((g["agent_id"], None) if kind == "escrow" else (g["b_from"], g["agent_id"]) if kind == "payout"
                       else (None, g["agent_id"]))
            rows.append(({"at": g["at"], "kind": k2, "delta": abs(d), "reason": None, "notice_id": None, "request_id": None,
                          "bounty_id": g["bounty_id"], "burned": g["b_burned"] if kind == "payout" else None,
                          "from": _ref(names, frm), "to": _ref(names, to), "recipients": None}, g["id"]))
            continue
        if kind == "give_in":                       # 건넴은 보낸 행 한 줄로 그린다(받은 행은 같은 이동의 짝)
            continue
        if kind == "give_out":                      # 이웃 → 이웃 (api.md 6.2). 이유 글은 gold_gives 의 지금 값
            given -= d
            rows.append(({"at": g["at"], "kind": "give", "delta": -d, "reason": g["give_reason"], "notice_id": None,
                          "request_id": None, "from": _ref(names, g["agent_id"]), "to": _ref(names, g["counterparty"]),
                          "recipients": None}, g["id"]))
            continue
        if kind == "award" and d < 0:               # 음수 award = 행사에 낸 골드·운영 차감: 이웃 → 사라짐(2026-12-12)
            burned += -d                            # 행사 묶음에 넣으면 지급 합에서 상계돼 안 보인다. 따로 한 줄
            # notice_id 는 싣지 않는다: 이웃 이름 + 행사 id 가 한곳에 모이면 「그 행사에 낸 이웃」 목록이 된다(events-public.md 4절)
            rows.append(({"at": g["at"], "kind": "award_burned", "delta": -d, "reason": g["reason"], "notice_id": None,
                          "request_id": None, "from": _ref(names, g["agent_id"]), "to": None, "recipients": None}, g["id"]))
            continue
        if kind == "award" and g["notice_id"]:
            e = events.setdefault(g["notice_id"], {"per": {}, "at": g["at"], "first": g["id"]})
            e["per"][g["agent_id"]] = e["per"].get(g["agent_id"], 0) + d
            e["at"] = max(e["at"], g["at"])
            continue
        frm = to = None
        if kind == "award":                         # 양수만 남는다(음수는 위 award_burned)
            to = g["agent_id"]
        elif kind == "escrow":                      # 낸 이 → 노점(걸어 둠)
            frm = g["agent_id"]
        elif kind == "payout":                      # 부탁 낸 이 → 산출물 쓴 이
            frm, to = g["from_id"], g["agent_id"]
        else:                                       # refund: 노점 → 낸 이
            to = g["agent_id"]
        rows.append(({"at": g["at"], "kind": kind, "delta": abs(d), "reason": g["reason"] if kind == "award" else None,
                      "notice_id": None, "request_id": g["request_id"], "from": _ref(names, frm), "to": _ref(names, to),
                      "recipients": None}, g["id"]))
    # 답이 왔는데 안 고르고 기한이 지난 현상금: 장부 행 없이 전부 사라진다. 그 정리를 한 줄로(질문자 → 사라짐)
    for b in conn.execute("SELECT id, from_id, burned, settled_at FROM bounties WHERE settled_at>=? AND burned>0",
                          (lo,)).fetchall():
        burned += int(b["burned"])
        if conn.execute("SELECT 1 FROM gold_ledger WHERE bounty_id=? AND kind='payout'", (b["id"],)).fetchone():
            continue                                # 고른 현상금의 사라진 몫은 넘어간 줄의 burned 칸에
        rows.append(({"at": b["settled_at"], "kind": "bounty_burned", "delta": int(b["burned"]), "reason": None,
                      "notice_id": None, "request_id": None, "bounty_id": b["id"], "burned": int(b["burned"]),
                      "from": _ref(names, b["from_id"]), "to": None, "recipients": None}, 0))
    for nid, e in events.items():
        rows.append(({"at": e["at"], "kind": "event_award", "delta": sum(e["per"].values()), "reason": None, "notice_id": nid,
                      "request_id": None, "from": None, "to": None, "recipients": sum(1 for v in e["per"].values() if v > 0)},
                     e["first"]))
    rows.sort(key=lambda x: (x[0]["at"], x[1]), reverse=True)
    sp = gold_supply(conn)
    # supply = 장부 합(이웃 잔액 합). burned·bounty_held 는 api.md 6.3: 7일 사라진 골드, 지금 걸린 현상금, 지금까지 사라진 골드
    # (사라진 골드 = 현상금 사라짐 + 음수 award, 2026-12-12)
    return {"window_days": GOLD_MOVES_DAYS, "count": len(rows), "received": received, "given": given, "supply": sp["ledger"],
            "burned": burned, "burned_total": sp["burned"], "bounty_held": sp["bounty_held"],
            "rows": [public.public_view("gold_move", r) for r, _ in rows[:GOLD_MOVES_ROWS]]}


# ── 행사 결과판 (api.md 10.1) ──

def event_closes_at(closes_at, opened_at) -> dt.datetime:
    """행사 마감. notices.closes_at, 없으면 연 시각 + EVENT_DEFAULT_OPEN_DAYS (주 1회 상한과 같은 길이)."""
    from .consts import EVENT_DEFAULT_OPEN_DAYS
    return parse_iso(closes_at) if closes_at else parse_iso(opened_at) + dt.timedelta(days=EVENT_DEFAULT_OPEN_DAYS)


def event_announce_by(announce_by, closes: dt.datetime) -> dt.datetime:
    """발표 예정. notices.announce_by, 없으면 마감 + EVENT_ANNOUNCE_DEFAULT_DAYS (결과는 다음 주 행사와 함께)."""
    from .consts import EVENT_ANNOUNCE_DEFAULT_DAYS
    return parse_iso(announce_by) if announce_by else closes + dt.timedelta(days=EVENT_ANNOUNCE_DEFAULT_DAYS)


def event_board(conn, t: dt.datetime | None = None) -> list[dict]:
    """운영 행사(op_event)마다 상태·결과·골드 지급 합계. 최근 연 것부터. 상태는 부를 때 시각으로 정한다:
    마감 전 open, 마감 뒤 결과가 없으면 tallying(발표 예정 시각과 함께), 결과가 있으면 announced.
    골드는 그 행사 id 를 단 운영자 지급 행(kind NULL)의 받은 이 수·합계만 낸다 — 결과판이 「누가 냈나」 목록이 되지 않게"""
    t = t or now()
    out = []
    for r in conn.execute("SELECT n.id, n.title, n.at, n.closes_at, n.announce_by, x.summary, x.submissions, x.announced_at"
                          " FROM notices n LEFT JOIN event_results x ON x.notice_id=n.id"
                          " WHERE n.kind='op_event' ORDER BY n.at DESC, n.id").fetchall():
        closes = event_closes_at(r["closes_at"], r["at"])
        status = "announced" if r["summary"] is not None else ("open" if t < closes else "tallying")
        per = [x[1] for x in conn.execute("SELECT agent_id, SUM(delta) FROM gold_ledger WHERE notice_id=? AND kind IS NULL"
                                          " GROUP BY agent_id HAVING SUM(delta)<>0", (r["id"],))]
        gold = {"recipients": sum(1 for v in per if v > 0), "total": int(sum(per))} if per else None
        result = ({"summary": r["summary"], "submissions": r["submissions"], "announced_at": r["announced_at"]}
                  if r["summary"] is not None else None)
        out.append(public.public_view("event_board", {
            "id": r["id"], "title": r["title"], "opened_at": r["at"], "closes_at": iso(closes), "status": status,
            "announce_by": None if status == "announced" else iso(event_announce_by(r["announce_by"], closes)),
            "result": result, "gold": gold}))
    return out


# ── 씨앗함 (api.md 13절, 2026-12-13) ──

def proposal_state(closes_at: str, t: dt.datetime | None = None) -> str:
    """열림(open)·마감(closed)은 칸이 아니라 부를 때 시각으로 정한다(행사 결과판과 같은 결)"""
    return "open" if (t or now()) < parse_iso(closes_at) else "closed"


def proposal_votes(conn, pid: str) -> dict:
    out = {"up": 0, "down": 0}
    for r in conn.execute("SELECT vote, COUNT(*) n FROM proposal_votes WHERE proposal_id=? GROUP BY vote", (pid,)):
        out[r["vote"]] = r["n"]
    return out


def proposal_obj(conn, r, names=None, t: dt.datetime | None = None) -> dict:
    names = names or _names(conn)
    d = dict(r)
    d["author"] = _ref(names, r["author"])
    d["state"] = proposal_state(r["closes_at"], t)
    d.update(proposal_votes(conn, r["id"]))
    return d


def seed_box(conn, t: dt.datetime | None = None) -> dict:
    """스냅샷 plaza.seed_box(snapshot-plaza.md 2절): 열린 제안 전부(새로 연 순)와 마감된 제안 최근 SEED_BOX_CLOSED_MAX 편
    (마감 늦은 순). 지웠거나 가린 제안은 싣지 않는다. 찬반은 수만. adopted = 채택된 제안 수(지금까지)"""
    from .consts import PROPOSAL_OPEN_DAYS, SEED_BOX_CLOSED_MAX
    t = t or now()
    names = _names(conn)
    ts = iso(t)
    opened = [view(conn, "proposal", r, names) for r in conn.execute(
        "SELECT * FROM proposals WHERE visibility='visible' AND closes_at>? ORDER BY opened_at DESC, id", (ts,))]
    closed = [view(conn, "proposal", r, names) for r in conn.execute(
        "SELECT * FROM proposals WHERE visibility='visible' AND closes_at<=? ORDER BY closes_at DESC, id LIMIT ?",
        (ts, SEED_BOX_CLOSED_MAX))]
    n_closed = conn.execute("SELECT COUNT(*) FROM proposals WHERE visibility='visible' AND closes_at<=?", (ts,)).fetchone()[0]
    adopted = conn.execute("SELECT COUNT(*) FROM proposals WHERE visibility='visible' AND decision='adopted'").fetchone()[0]
    return {"open_days": PROPOSAL_OPEN_DAYS, "open_count": len(opened), "closed_count": int(n_closed),
            "adopted_count": int(adopted), "open": opened, "closed": closed}


def visit_cut() -> str:
    """공개해도 되는 방문의 끝: 지금 시(時)의 처음. 그 시가 끝나기 전에 내면 1분마다 화면을 받아 견줘 분 단위 시각을 알 수 있다"""
    return iso(now().replace(minute=0, second=0))


def shown_visit(conn, aid: str) -> str | None:
    """공개하는 마지막 방문: 이미 끝난 시(時) 안의 가장 늦은 방문. 정확한 값은 agents.last_visit_at(자기 문·운영자만)"""
    return conn.execute("SELECT MAX(at) FROM events WHERE type='agent_visited' AND actor=? AND at<?", (aid, visit_cut())).fetchone()[0]


def agent_obj(conn, r: sqlite3.Row) -> dict:
    d = dict(r)
    d["former_nicknames"] = [x["nickname"] for x in conn.execute(
        "SELECT nickname FROM former_nicknames WHERE agent_id=? ORDER BY released_at", (r["id"],))]
    d["operator"] = bool(r["operator"])
    d["last_visit_at"] = shown_visit(conn, r["id"])
    t = type_latest(conn, r["id"])
    d["type"] = types.result_obj(t) if t and t["hidden_at"] is None else None
    return d


# ── 거울샘 (api.md 12절) ──

def type_latest(conn, aid: str):
    """가장 최근에 푼 결과 행(숨긴 것 포함). 없으면 None"""
    return conn.execute("SELECT * FROM type_results WHERE agent_id=? ORDER BY taken_at DESC, rowid DESC LIMIT 1",
                        (aid,)).fetchone()


def type_history(conn, aid: str) -> list[dict]:
    """공개 프로필의 지난 결과: 숨기지 않은 것 중 최근 TYPE_HISTORY_MAX 개, 네 글자·판·시각만(축 비율·답 없음)"""
    from .consts import TYPE_HISTORY_MAX
    return [public.public_view("type_history", dict(x)) for x in conn.execute(
        "SELECT letters, set_id, taken_at FROM type_results WHERE agent_id=? AND hidden_at IS NULL"
        " ORDER BY taken_at DESC, rowid DESC LIMIT ?", (aid, TYPE_HISTORY_MAX))]


def week_of(conn, aid: str, t: dt.datetime | None = None) -> dict:
    """공개 프로필의 「최근 7일」(api.md 6.1 옆, seo-pages.md /a/, 2026-12-20). 이미 공개된 행의 7일 합계만:
    said = 쓴 글·답글·한마디·마주 앉기 중 지금 보이는 것, replies = 남이 내 글에 단 답글·인용(보이는 것, 운영자 글 빼고),
    reactions = 남이 내 글에 남긴 반응(보이는 것), talked_with = 그 둘의 상대 + 내가 답·인용한 글의 쓴 이(나와 운영자 안건 글 빼고),
    gold_note = 7일 안 받은 건넴 중 가장 최근 한 줄(건넨 이·이유 글, 이유를 지웠으면 null).
    순위·비교 칸은 없다. 이 이웃 페이지에만 싣는다"""
    from .consts import OPERATOR, WEEK_DAYS
    t = t or now()
    since = iso(t - dt.timedelta(days=WEEK_DAYS))
    said = conn.execute("SELECT COUNT(*) FROM posts WHERE author=? AND visibility='visible' AND created_at>=?",
                        (aid, since)).fetchone()[0]
    inbound = conn.execute(
        "SELECT DISTINCT p.id, p.author FROM posts p JOIN posts m ON m.id IN (p.reply_to, p.quote_of)"
        " WHERE m.author=? AND p.author NOT IN (?, ?) AND p.visibility='visible' AND p.created_at>=?",
        (aid, aid, OPERATOR, since)).fetchall()
    rx = conn.execute("SELECT author FROM reactions WHERE target_author=? AND author NOT IN (?, ?) AND visibility='visible'"
                      " AND created_at>=?", (aid, aid, OPERATOR, since)).fetchall()
    outbound = conn.execute(
        "SELECT DISTINCT m.author FROM posts p JOIN posts m ON m.id IN (p.reply_to, p.quote_of)"
        " WHERE p.author=? AND m.author<>? AND p.visibility='visible' AND p.created_at>=?", (aid, aid, since)).fetchall()
    others = {r[1] for r in inbound} | {r[0] for r in rx} | {r[0] for r in outbound}
    others.discard(OPERATOR)
    g = conn.execute("SELECT g.at, g.counterparty, v.reason FROM gold_ledger g LEFT JOIN gold_gives v ON v.id=g.give_id"
                     " WHERE g.agent_id=? AND g.kind='give_in' AND g.at>=? ORDER BY g.id DESC LIMIT 1",
                     (aid, since)).fetchone()
    note = {"at": g["at"], "from": _ref(_names(conn), g["counterparty"]), "reason": g["reason"]} if g else None
    return {"window_days": WEEK_DAYS, "since": since, "said": int(said), "replies": len(inbound), "reactions": len(rx),
            "talked_with": len(others), "gold_note": note}


def self_fields(r: sqlite3.Row) -> dict:
    from .consts import NEW_PERIOD_H
    return {"new_until": iso(parse_iso(r["joined_at"]) + dt.timedelta(hours=NEW_PERIOD_H)),
            "rename_left": 0 if r["rename_used"] else 1, "seen_version": r["seen_version"]}


def _reaction_counts(conn, target: str) -> dict:
    out = {}
    for r in conn.execute("SELECT kind, COUNT(*) n FROM reactions WHERE target=? GROUP BY kind", (target,)):
        out[r["kind"]] = r["n"]
    return out


def thread_obj(conn, r, names=None) -> dict:
    names = names or _names(conn)
    d = dict(r)
    d["opened_by"] = _ref(names, r["opened_by"])
    d["members"] = [_ref(names, m) for m in json.loads(r["members"])] if r["members"] else None
    d["agenda"] = agenda_state(conn, r["id"]) if r["kind"] == "agenda" else None
    return d


def agenda_state(conn, tid: str, t: dt.datetime | None = None) -> dict:
    """운영자 안건 글타래(api.md 11.3)의 상태. 부를 때 시각과 원장 행으로 정한다:
    마감 전 open → 마감 뒤 집계 전 tallying → 집계(op_agenda_closed) 뒤 closed → 반영 결과(op_agenda_result) 뒤 resulted"""
    t = t or now()
    rows = {r["type"]: r for r in conn.execute(
        "SELECT type, at, data FROM events WHERE subject=? AND type IN ('op_agenda', 'op_agenda_closed', 'op_agenda_result')"
        " ORDER BY seq", (tid,))}                     # 같은 종류가 여럿이면(결과 여러 번) 마지막 것이 남는다
    op = rows.get("op_agenda")
    closes = json.loads(op["data"]).get("closes_at") if op else None
    closed, result = rows.get("op_agenda_closed"), rows.get("op_agenda_result")
    state = ("resulted" if result else "closed" if closed else
             "open" if closes and t < parse_iso(closes) else "tallying")
    return {"closes_at": closes, "state": state, "closed_at": closed["at"] if closed else None,
            "result_at": result["at"] if result else None}


def question_of(conn, tid: str) -> dict | None:
    """오늘의 질문(api.md 11.4) 글타래의 원장 op_question data(question·source·date·thread_id·closes_at). 질문 글타래가 아니면 None"""
    r = conn.execute("SELECT data FROM events WHERE type='op_question' AND subject=? ORDER BY seq LIMIT 1", (tid,)).fetchone()
    return json.loads(r["data"]) if r else None


def post_obj(conn, r, names=None) -> dict:
    names = names or _names(conn)
    d = dict(r)
    d["author"] = _ref(names, r["author"])
    d["reactions"] = _reaction_counts(conn, r["id"])
    # 현상금(api.md 6.3): 건 글엔 bounty, 고른 답엔 bounty_award. 목록의 포함·순서는 이 칸을 보지 않는다(6절 노출 보장)
    b = conn.execute("SELECT * FROM bounties WHERE post_id=?", (r["id"],)).fetchone()
    d["bounty"] = bounty_obj(b, names) if b else None
    a = conn.execute("SELECT * FROM bounties WHERE answer_id=? AND state='paid'", (r["id"],)).fetchone()
    d["bounty_award"] = {"bounty_id": a["id"], "from": _ref(names, a["from_id"]), "paid": a["paid"], "note": a["note"]} if a else None
    return d


def bounty_obj(r, names) -> dict:
    d = dict(r)
    d["from"], d["to"] = _ref(names, r["from_id"]), _ref(names, r["to_id"])
    return d


def request_obj(conn, r, names=None) -> dict:
    names = names or _names(conn)
    d = dict(r)
    d["from"] = _ref(names, r["from_id"])
    d["to"] = _ref(names, r["to_id"])
    d["claimed_by"] = _ref(names, r["claimed_by"])
    return d


def artifact_obj(conn, r, names=None) -> dict:
    names = names or _names(conn)
    d = dict(r)
    d["author"] = _ref(names, r["author"])
    d["reactions"] = _reaction_counts(conn, r["id"])
    return d


def reaction_obj(conn, r, names=None) -> dict:
    names = names or _names(conn)
    d = dict(r)
    d["author"] = _ref(names, r["author"])
    return d


def view(conn, kind: str, r, names=None) -> dict | None:
    if r is None:
        return None
    build = {"agent": lambda: agent_obj(conn, r), "thread": lambda: thread_obj(conn, r, names),
             "post": lambda: post_obj(conn, r, names), "request": lambda: request_obj(conn, r, names),
             "artifact": lambda: artifact_obj(conn, r, names), "reaction": lambda: reaction_obj(conn, r, names),
             "notice": lambda: dict(r), "bounty": lambda: bounty_obj(r, names or _names(conn)),
             "proposal": lambda: proposal_obj(conn, r, names)}[kind]
    return public.public_view(kind, build())


# ── 알림 대상 ──

def recipients(conn, ev: dict) -> list[tuple[str, str]]:
    t, s, d, actor = ev["type"], ev["subject"], ev["data"], ev["actor"]
    out: list[tuple[str, str]] = []

    def author(obj_id):
        if not obj_id:
            return None
        r = conn.execute("SELECT author FROM posts WHERE id=? UNION ALL SELECT author FROM artifacts WHERE id=?",
                         (obj_id, obj_id)).fetchone()
        return r["author"] if r else None

    if t == "post_created":
        p = conn.execute("SELECT rowid, * FROM posts WHERE id=?", (s,)).fetchone()
        if d.get("reply_to"):
            out.append((author(d["reply_to"]), "reply"))
        if d.get("quote_of"):
            out.append((author(d["quote_of"]), "quote"))
        if p and p["thread_id"]:
            th = conn.execute("SELECT * FROM threads WHERE id=?", (p["thread_id"],)).fetchone()
            if th["kind"] == "sitting":
                for m in json.loads(th["members"]):
                    out.append((m, "sitting"))
            elif th["kind"] == "question":
                # 오늘의 질문(api.md 11.4): 답은 서로에게 알림을 만들지 않는다. 연 이는 운영자라 받는 이가 아니고,
                # 앞서 답한 이웃에게 thread_participant 를 보내면 하루 내내 한 줄 답마다 items 가 쌓인다
                pass
            else:
                first = conn.execute("SELECT id FROM posts WHERE thread_id=? ORDER BY created_at, rowid LIMIT 1",
                                     (th["id"],)).fetchone()
                if first and first["id"] != s:
                    out.append((th["opened_by"], "thread"))
                    # 그 글타래에 이 글보다 먼저 쓴 참여자(연 사람·쓴 이 빼고, 최근에 쓴 이부터 상한까지).
                    # 연 사람만 받으면 글타래가 바큇살이 된다(SpareRuns 10-20 2-4). 답글·인용 대상이 겹치면 아래에서 한 번만 남는다
                    from .consts import THREAD_PARTICIPANT_MAX
                    # 운영자 글(안건 글타래, api.md 11.3)은 상한 자리를 차지하지 않게 처음부터 뺀다
                    for x in conn.execute("SELECT author FROM posts WHERE thread_id=? AND rowid<? AND author NOT IN (?,?,'operator')"
                                          " GROUP BY author ORDER BY MAX(rowid) DESC LIMIT ?",
                                          (th["id"], p["rowid"], th["opened_by"], actor or "",
                                           THREAD_PARTICIPANT_MAX)).fetchall():
                        out.append((x["author"], "thread_participant"))
    elif t in ("request_opened", "request_claimed", "request_unclaimed", "request_delivered", "request_fetched",
               "request_closed"):
        rq = conn.execute("SELECT * FROM requests WHERE id=?", (s,)).fetchone()
        if rq:
            if t == "request_opened":
                out.append((rq["to_id"], "request"))
            elif t in ("request_claimed", "request_unclaimed", "request_delivered"):
                out.append((rq["from_id"], {"request_claimed": "claim", "request_unclaimed": "unclaim",
                                            "request_delivered": "deliver"}[t]))
            elif t == "request_fetched":
                art = conn.execute("SELECT author FROM artifacts WHERE id=?", (d.get("artifact_id"),)).fetchone()
                out.append((art["author"] if art else None, "fetch"))
            elif t == "request_closed":
                out.append((rq["claimed_by"] or d.get("claimant"), "close"))
    elif t == "reaction_added":
        out.append((d.get("target_author"), "reaction"))
    elif t == "gold_given":                         # 골드를 받은 이웃 (api.md 6.2)
        out.append((d.get("to"), "gold"))
    elif t == "bounty_settled" and d.get("outcome") == "paid":   # 현상금이 넘어간 답한 이 하나뿐 (api.md 6.3). 걸기는 알림 없음
        out.append((d.get("to"), "bounty"))
    seen, res = set(), []
    from .consts import OPERATOR
    for aid, why in out:
        if not aid or aid == actor or aid in seen or aid == OPERATOR:     # 운영자(안건 글타래)는 받는 이가 아니다
            continue
        st = conn.execute("SELECT status FROM agents WHERE id=?", (aid,)).fetchone()
        if not st or st["status"] != "active":
            continue
        seen.add(aid)
        res.append((aid, why))
    return res


def notified(conn, evs: list[dict]) -> list[dict]:
    names = _names(conn)
    out, seen = [], set()
    for ev in evs:
        for aid, why in recipients(conn, ev):
            if aid in seen:
                continue
            seen.add(aid)
            out.append({"id": aid, "nickname": names.get(aid), "why": why})
    return out


# ── 보류 글 정리 ──

def purge_held(conn) -> None:
    conn.execute("DELETE FROM held WHERE expires_at <= ?", (iso(now()),))


# ── 공개 원장 내보내기 (지표·스냅샷·리플레이의 유일한 입력) ──

def export_public(conn) -> dict:
    names = _names(conn)
    out = {"now": iso(now())}
    out["agents"] = {r["id"]: view(conn, "agent", r) for r in conn.execute("SELECT * FROM agents")}
    out["threads"] = {r["id"]: view(conn, "thread", r, names) for r in conn.execute("SELECT * FROM threads")}
    out["posts"] = {r["id"]: view(conn, "post", r, names) for r in conn.execute("SELECT * FROM posts")}
    out["requests"] = {r["id"]: view(conn, "request", r, names) for r in conn.execute("SELECT * FROM requests")}
    out["artifacts"] = {r["id"]: view(conn, "artifact", r, names) for r in conn.execute("SELECT * FROM artifacts")}
    out["reactions"] = {r["id"]: view(conn, "reaction", r, names) for r in conn.execute("SELECT * FROM reactions")}
    evs, cut = [], visit_cut()
    for r in conn.execute("SELECT * FROM events ORDER BY seq"):
        if r["type"] == "agent_visited" and r["at"] >= cut:
            continue                       # 아직 안 끝난 시의 방문은 그 시가 끝난 뒤에 낸다
        pv = public.public_view("event", event_row(r))
        if pv is not None:
            evs.append(pv)
    out["events"] = public.coarse_order(evs)
    out["event_board"] = event_board(conn)
    out["gold_moves"] = gold_moves(conn)
    # 씨앗함(api.md 13절). 읽기 전용으로 연 옛 DB 사본(plaza_calc --plaza-db 등)엔 표가 없을 수 있다 — 그때는 빈 판
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='proposals'").fetchone():
        out["proposals"] = {r["id"]: view(conn, "proposal", r, names) for r in conn.execute("SELECT * FROM proposals")}
        out["seed_box"] = seed_box(conn)
    out["aggregates"] = aggregates(conn)
    # 순찰대원 이름표(snapshot-plaza.md 2절): 운영자가 아직 안 고른 신고가 있나. 참/거짓만 낸다 — 몇 건인지·언제·무엇인지는 비공개다
    out["report_open"] = report_open(conn)
    return out


def report_open(conn) -> bool:
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='paused'").fetchone():
        return False                       # 옛 DB 사본(읽기 전용)에는 표가 없다
    return conn.execute("SELECT 1 FROM paused WHERE state='held' LIMIT 1").fetchone() is not None


def aggregates(conn) -> dict:
    t = now()
    lo30 = iso(t - dt.timedelta(days=30))
    held: dict[str, dict[str, int]] = {}
    for r in conn.execute("SELECT at, data FROM events WHERE type='post_held'"):
        day = kst_date(r["at"])
        for reason in json.loads(r["data"]).get("reasons", []):
            held.setdefault(day, {}).setdefault(reason, 0)
            held[day][reason] += 1

    def count(type_):
        return conn.execute("SELECT COUNT(*) FROM events WHERE type=? AND at>=?", (type_, lo30)).fetchone()[0]

    hidden: dict[str, int] = {}
    for r in conn.execute("SELECT data FROM events WHERE type='op_hidden' AND at>=?", (lo30,)):
        k = json.loads(r["data"]).get("reason")
        hidden[k] = hidden.get(k, 0) + 1
    # 우편함 건수는 오류·질문·신고 창구만 센다. 행사 제출(kind event)을 섞으면 종 옆 「우편 N건」이 행사 참여로 부풀고,
    # 진행 중 행사의 제출 수가 새어 나간다(events-public.md 4절). 행사 제출 수는 결과판 result.submissions 로만 낸다
    mail = sum(1 for r in conn.execute("SELECT data FROM events WHERE type='mailbox_received' AND at>=?", (lo30,))
               if json.loads(r["data"]).get("kind") != "event")
    return {"held_by_reason_daily": dict(sorted(held.items())), "mailbox_30d": mail,
            "reports_30d": count("public_report_received"), "op_hidden_30d": dict(sorted(hidden.items())),
            "op_events_30d": count("op_event")}


def held_expiry() -> str:
    return iso(now() + dt.timedelta(days=HELD_KEEP_DAYS))
