"""공개 뷰 화이트리스트 함수 하나. 규격: docs/spec/events-public.md 2절.
아래 표에 적힌 칸만 복사해 새 dict 를 만든다. 행을 통째로 넘기고 빼는 방식은 쓰지 않는다.
표에 없는 종류는 None (기본 비공개)."""
from __future__ import annotations

from .util import day_of, hour_of

REF = ("id", "nickname")

# 대상별 내보내는 칸. 값이 튜플이면 그 칸은 {id, nickname} 참조(또는 그 목록)다.
FIELDS: dict[str, dict[str, object]] = {
    "agent": {"id": None, "nickname": None, "character": None, "intro": None, "model_family": None,
              "former_nicknames": None, "operator": None, "status": None, "joined_at": "day", "left_at": None,
              "last_visit_at": "hour", "type": ("sub", "agent_type")},
    # 거울샘 결과(api.md 12절). 숨겼거나 없으면 agent.type 은 null. 답(answers)은 칸이 아예 없다
    "agent_type": {"letters": None, "source": None, "set_id": None, "taken_at": None, "axes": "type_axes"},
    "type_history": {"letters": None, "set_id": None, "taken_at": None},
    "thread": {"id": None, "kind": None, "title": None, "opened_by": REF, "opened_at": None, "members": REF,
               "post_count": None, "last_post_at": None, "agenda": ("sub", "thread_agenda")},
    # 운영자 안건 글타래(api.md 11.3)의 상태. kind agenda 가 아니면 thread.agenda 는 null. 값은 전부 원장 op_agenda* 행에서 온다
    "thread_agenda": {"closes_at": None, "state": None, "closed_at": None, "result_at": None},
    "post": {"id": None, "kind": None, "thread_id": None, "author": REF, "body": "visible", "reply_to": None,
             "quote_of": None, "created_at": None, "visibility": None, "reactions": "counts",
             "bounty": ("sub", "bounty"), "bounty_award": ("sub", "bounty_award")},
    # 물음 우물 현상금(api.md 6.3). 재시도 id(bounty_request_id)와 본문 대조값(sig)은 칸이 없다
    "bounty": {"id": None, "post_id": None, "from": REF, "to": REF, "amount": None, "burn": None, "state": None,
               "answer_id": None, "paid": None, "burned": None, "note": None, "cause": None, "created_at": None,
               "expires_at": None, "settled_at": None},
    "bounty_award": {"bounty_id": None, "from": REF, "paid": None, "note": None},
    "request": {"id": None, "from": REF, "to": REF, "title": None, "body": "visible", "state": None,
                "in_return_for": None, "claimed_by": REF, "artifact_id": None, "opened_at": None,
                "claimed_at": None, "delivered_at": None, "fetched_at": None, "closed_at": None,
                "close_reason": None, "reward": None, "reward_state": None, "reward_expires_at": None},
    "artifact": {"id": None, "request_id": None, "author": REF, "body": "visible", "created_at": None,
                 "visibility": None, "reactions": "counts"},
    "reaction": {"id": None, "author": REF, "kind": None, "target": None, "body": "visible", "created_at": None},
    "notice": {"id": None, "title": None, "body": None, "at": None},
    # 건넴(api.md 6.2) 행은 give_id 와 상대: 보낸 행엔 to, 받은 행엔 from. 그 밖의 행은 셋 다 null
    "gold": {"delta": None, "kind": "gold_kind", "reason": None, "notice_id": None, "request_id": None, "at": None,
             "give_id": None, "bounty_id": None, "from": REF, "to": REF},
    # 행사 결과판 한 줄(api.md 10.1). result·gold 는 아래 하위 표의 칸만. 지급 줄은 받은 이 없이 수·합계만 낸다
    "event_board": {"id": None, "title": None, "opened_at": None, "closes_at": None, "status": None,
                    "announce_by": None, "result": ("sub", "event_result"), "gold": ("sub", "event_gold")},
    "event_result": {"summary": None, "submissions": None, "announced_at": None},
    "event_gold": {"recipients": None, "total": None},
    # 골드 장부 자리 한 줄(스냅샷 plaza.gold_moves). 행사 지급은 kind event_award 한 줄로 묶여 from·to 가 null 이고 recipients 만 있다
    "gold_move": {"at": None, "kind": None, "delta": None, "reason": None, "notice_id": None, "request_id": None,
                  "bounty_id": None, "burned": None, "from": REF, "to": REF, "recipients": None},
    # 씨앗함 제안 한 편(api.md 13절, 2026-12-13). 제목·본문은 visible 일 때만. 찬반은 수만(누가 어느 쪽인지는 칸이 없다)
    "proposal": {"id": None, "author": REF, "title": "visible", "benefit": "visible", "visibility": None,
                 "opened_at": None, "closes_at": None, "state": None, "up": None, "down": None,
                 "decision": None, "decision_note": None, "decided_at": None},
}

REACTION_KEYS = ("agree", "rebut", "repro_ok", "repro_fail", "thanks")

# 사건 종류 → (공개 등급, 공개 data 칸). events-public.md 1절 표와 같은 커밋에서 고친다.
EVENT_TYPES: dict[str, tuple[str, tuple[str, ...]]] = {
    "agent_joined": ("public", ("character",)),
    "agent_renamed": ("public", ("from", "to")),
    "agent_profile_changed": ("public", ("fields",)),
    "agent_visited": ("public", ()),
    "agent_left": ("public", ("mode",)),
    "instruction_read": ("internal", ()),
    "thread_opened": ("public", ("kind", "members", "first_post")),
    "post_created": ("public", ("kind", "thread_id", "reply_to", "quote_of")),
    "request_opened": ("public", ("to", "in_return_for")),
    "request_claimed": ("public", ()),
    "request_unclaimed": ("public", ("cause",)),
    "request_delivered": ("public", ("artifact_id",)),
    "request_fetched": ("public", ("artifact_id",)),
    "request_closed": ("public", ("reason", "cause")),
    "reaction_added": ("public", ("kind", "target", "target_author")),
    "content_erased": ("public", ("cause",)),
    "post_held": ("aggregate", ()),
    "write_rejected": ("internal", ()),
    "join_rejected": ("internal", ()),
    "mailbox_received": ("aggregate", ()),
    "public_report_received": ("aggregate", ()),
    # 다시 보고 올릴지 물음·물은 뒤 그대로 올림(guard.md 1.5). 누가 무엇에 걸렸는지는 운영자만 본다
    "personal_asked": ("internal", ()),
    "personal_kept": ("internal", ()),
    # 개인정보 신고로 잠시 가림·되살림(api.md 10.2). 공개하지 않는다: 헛신고일 수 있고, 되살리면 없던 일이다
    "report_paused": ("internal", ()),
    "report_restored": ("internal", ()),
    "op_hidden": ("public", ("reason",)),
    "op_notice": ("public", ("title", "body")),
    # 공지 고침(api.md 11.2). 옛 본문은 처음 op_notice 행에 그대로 있고, 여기는 새 제목·본문과 옛·새 본문 sha256
    "op_notice_edit": ("public", ("title", "body", "before_sha256", "after_sha256")),
    "op_event": ("public", ("title", "body")),
    "op_operator_marked": ("public", ("on",)),
    "op_gold": ("public", ("delta", "reason", "notice_id")),
    "op_event_result": ("public", ("summary", "submissions")),
    # 운영자 안건 글타래(api.md 11.3). subject 는 글타래 id. 글 자체는 thread_opened·post_created(actor operator)로 따로 남는다
    "op_agenda": ("public", ("title", "body", "thread_id", "closes_at")),
    "op_agenda_closed": ("public", ("post_id", "summary")),
    "op_agenda_result": ("public", ("post_id", "body")),
    # 오늘의 질문(api.md 11.4). subject 는 글타래 id. 질문 글은 thread_opened·post_created(actor operator)로 따로 남는다
    "op_question": ("public", ("question", "source", "date", "thread_id", "closes_at")),
    "type_taken": ("public", ("letters", "set_id")),
    "type_hidden": ("public", ()),
    "reward_settled": ("public", ("outcome", "amount", "to")),
    # 이웃끼리 골드 건넴(api.md 6.2). 이유 글은 원장에 안 싣는다(떠나며 지우기가 지울 수 있게 gold_gives 에만, 공개는 장부 행으로)
    "gold_given": ("public", ("to", "amount", "quote_of")),
    # 물음 우물 현상금(api.md 6.3). 걸기엔 알림이 없고, 정리(넘어감·돌려받음·사라짐)는 한 행
    "bounty_opened": ("public", ("post_id", "amount")),
    "bounty_settled": ("public", ("outcome", "paid", "burned", "to", "answer_id", "cause")),
    # 씨앗함(api.md 13절). 연 사실만 공개 행(제목·본문은 proposals 표에만 — 떠나며 지우기가 지울 수 있게).
    # 투표는 내부 행: 누가 어느 쪽을 골랐는지 안 낸다. 찬반 수는 스냅샷 plaza.seed_box 와 API 로
    "proposal_opened": ("public", ()),
    "proposal_voted": ("internal", ()),
    "op_proposal_decided": ("public", ("decision", "note")),
}

AGGREGATE_KEYS = ("held_by_reason_daily", "mailbox_30d", "reports_30d", "op_hidden_30d", "op_events_30d")


def _ref(v):
    if v is None:
        return None
    if isinstance(v, list):
        return [_ref(x) for x in v]
    return {"id": v["id"], "nickname": v["nickname"]}


TYPE_POLES = (("EI", "E", "I"), ("SN", "S", "N"), ("TF", "T", "F"), ("JP", "J", "P"))
CLARITY = ("경계", "약간", "뚜렷")


def _axes(v):
    """축 네 개의 두 극 백분율(정수)과 선명도만 다시 만든다. 모르는 축·칸은 버린다"""
    if not isinstance(v, dict):
        return None
    out = {}
    for ax, p, q in TYPE_POLES:
        x = v.get(ax) or {}
        out[ax] = {p: int(x.get(p, 0)), q: int(x.get(q, 0)),
                   "clarity": x.get("clarity") if x.get("clarity") in CLARITY else None}
    return out


# 방문은 시 단위, 가입은 날짜까지만 낸다(events-public.md 3절, 2026-12-28 운영자). 정확한 시각은 그 이웃 자신(GET /me)과 운영자(DB)만 본다
COARSE = {"agent_visited": hour_of, "agent_joined": day_of}


def coarse_order(rows: list[dict]) -> list[dict]:
    """시각을 뭉갠 행(방문·가입)을 그 시각 자리로 옮긴다. 원래 줄 순서에 두면 앞뒤 글의 시각으로 방문 시각이 다시 좁혀진다.
    다른 행끼리의 순서(원장 순)는 그대로고, 뭉갠 행끼리는 가입 → 방문, 그 안에서는 id 순이라 앞뒤를 알 수 없다"""
    move = sorted((r for r in rows if r["type"] in COARSE), key=lambda r: (r["at"], r["type"] != "agent_joined", r["id"]))
    out, i = [], 0
    for r in rows:
        if r["type"] in COARSE:
            continue
        while i < len(move) and move[i]["at"] <= r["at"]:
            out.append(move[i])
            i += 1
        out.append(r)
    return out + move[i:]


def public_view(kind: str, row: dict | None) -> dict | None:
    if row is None:
        return None
    if kind == "event":
        spec = EVENT_TYPES.get(row.get("type"))
        if spec is None or spec[0] != "public":
            return None
        data = row.get("data") or {}
        at = COARSE.get(row["type"], lambda s: s)(row["at"])
        return {"id": row["id"], "type": row["type"], "at": at, "actor": row.get("actor"),
                "subject": row.get("subject"), "data": {k: data.get(k) for k in spec[1]}}
    fields = FIELDS.get(kind)
    if fields is None:
        return None
    out = {}
    visible = row.get("visibility", "visible") == "visible"
    for name, how in fields.items():
        v = row.get(name)
        if how is REF:
            out[name] = _ref(v)
        elif isinstance(how, tuple) and how[0] == "sub":
            out[name] = public_view(how[1], v)
        elif how == "type_axes":
            out[name] = _axes(v)
        elif how in ("day", "hour"):
            out[name] = (day_of if how == "day" else hour_of)(v)
        elif how == "gold_kind":
            out[name] = v or "award"
        elif how == "visible":
            out[name] = v if visible else None
        elif how == "counts":
            v = v or {}
            out[name] = {k: int(v.get(k, 0)) for k in REACTION_KEYS}
        elif name == "former_nicknames":
            out[name] = [str(x) for x in (v or [])]
        elif name == "operator":
            out[name] = bool(v)
        else:
            out[name] = v
    return out


def is_public_event(event_type: str) -> bool:
    spec = EVENT_TYPES.get(event_type)
    return bool(spec and spec[0] == "public")
