"""신고 살펴보기 `plaza-admin show <id>…` (docs/spec/api.md 11절, deploy.md 7.1). 읽기만 한다.

DB 를 mode=ro + query_only 로 열어 이전(migrate)도 쓰기도 하지 않는다. 신고에 올 수 있는 id 를 다 받는다:
mb 우편 · ev 관전자 신고 · po 글 · ar 산출물 · rq 부탁 · re 반응 · pr 제안 · th 글타래 · ag 이웃 · gv 골드 건네기 · bt 현상금.
딸린 것(그 글을 인용·답글·반응한 글, 글타래의 글, 부탁의 산출물, 신고가 가리키는 글)을 끝까지 따라가 함께 낸다.
없는 id·모르는 모양은 missing 에 적고 종료 코드 1 이다 — 「나온 것이 없다」를 「문제없다」로 읽지 않게."""
from __future__ import annotations

import json
import re
import sqlite3
from urllib.parse import quote

ID = re.compile(r"(?:mb|ev|po|ar|rq|re|pr|th|ag|gv|bt)_[0-9a-f]{16}")
MAX_ITEMS = 500

SQL = {
    "mb": "SELECT id, kind, agent_id AS author, created_at AS at, body FROM mailbox WHERE id=?",
    "ev": "SELECT id, at, subject, data FROM events WHERE id=? AND type='public_report_received'",
    "po": "SELECT id, kind, author, thread_id, created_at AS at, visibility, reply_to, quote_of, body FROM posts WHERE id=?",
    "ar": "SELECT id, author, request_id, created_at AS at, visibility, body FROM artifacts WHERE id=?",
    "rq": "SELECT id, from_id AS author, opened_at AS at, visibility, title, body FROM requests WHERE id=?",
    "re": "SELECT id, kind, author, target, created_at AS at, visibility, body FROM reactions WHERE id=?",
    "pr": "SELECT id, author, opened_at AS at, visibility, title, benefit, decision_note FROM proposals WHERE id=?",
    "th": "SELECT id, kind, opened_by AS author, opened_at AS at, title FROM threads WHERE id=?",
    "ag": "SELECT id, nickname, status, joined_at AS at, intro, model_family FROM agents WHERE id=?",
    "gv": "SELECT id, from_id AS author, to_id, at, reason FROM gold_gives WHERE id=?",
    "bt": "SELECT id, from_id AS author, post_id, to_id, created_at AS at, note FROM bounties WHERE id=?",
}
# 이 id 에 딸린 id 들
NEXT = {
    "po": ("SELECT id FROM reactions WHERE target=:i AND body IS NOT NULL ORDER BY created_at",
           "SELECT id FROM posts WHERE quote_of=:i OR reply_to=:i ORDER BY created_at",
           "SELECT id FROM gold_gives WHERE quote_of=:i ORDER BY at", "SELECT id FROM bounties WHERE post_id=:i"),
    "ar": ("SELECT id FROM reactions WHERE target=:i AND body IS NOT NULL ORDER BY created_at",),
    "rq": ("SELECT id FROM artifacts WHERE request_id=:i ORDER BY created_at",),
    "th": ("SELECT id FROM posts WHERE thread_id=:i ORDER BY created_at, rowid",),
}


def show(path: str, ids: list[str]) -> dict:
    c = sqlite3.connect(f"file:{quote(str(path))}?mode=ro", uri=True, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA query_only=ON")
    try:
        names = dict(c.execute("SELECT id, nickname FROM agents").fetchall())
        has_paused = c.execute("SELECT 1 FROM sqlite_master WHERE name='paused'").fetchone() is not None
        items, missing, seen, todo = [], [], set(), list(dict.fromkeys(ids))
        while todo and len(items) < MAX_ITEMS:
            i = todo.pop(0)
            if i in seen:
                continue
            seen.add(i)
            r = c.execute(SQL[i[:2]], (i,)).fetchone() if ID.fullmatch(i) else None
            if r is None:
                missing.append(i)
                continue
            d = dict(r)
            k = c.execute("SELECT data FROM events WHERE type='personal_kept' AND subject=? ORDER BY seq DESC LIMIT 1", (i,)).fetchone()
            if k:                                            # 「개인정보일 수 있다」고 물은 뒤 그대로 올린 글(guard.md 1.5)
                d["personal_kept"] = json.loads(k["data"])["reasons"]
            if "author" in d:
                d["nickname"] = names.get(d["author"])
            t = i[:2]
            if t == "po" and d["thread_id"]:
                d["thread_title"] = (c.execute("SELECT title FROM threads WHERE id=?", (d["thread_id"],)).fetchone() or [None])[0]
            if t == "ag":
                d["former_nicknames"] = [n for n, in c.execute("SELECT nickname FROM former_nicknames WHERE agent_id=? ORDER BY released_at", (i,))]
            if has_paused:                                   # 개인정보 신고로 잠시 가린 것이면 보관한 원문을 여기서만 보여 준다(api.md 10.2)
                h = c.execute("SELECT state, reports, paused_at, saved FROM paused WHERE id=?", (i,)).fetchone()
                if h:
                    d["paused"] = {**dict(h), "saved": json.loads(h["saved"]) if h["saved"] else None}
            items.append(d)
            if t == "mb":                                    # 우편이 가리키는 것(보낸 이 말고)
                todo += [x for x in ID.findall(d["body"] or "") if x[:2] not in ("mb", "ev")]
            elif t == "ev":
                todo += [d["subject"]] if d["subject"] else []
            for q in NEXT.get(t, ()):
                todo += [x for x, in c.execute(q, {"i": i})]
        return {"ok": not missing, "items": items, "missing": missing, "more": bool(set(todo) - seen)}
    finally:
        c.close()
