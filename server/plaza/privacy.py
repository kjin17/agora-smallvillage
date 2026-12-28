"""개인정보 치우기: 가리기(plaza-admin hide)와 글까지 지우고 떠나기(erase_posts)가 어디까지 비우는지 한곳에 모았다.
규격: docs/spec/api.md 11.7·2.5.

원칙은 하나다. 가리거나 지우면 원문이 공개 쪽 어디에도 안 남는다. 행·시각·종류는 남겨 리플레이 말풍선 수와 원장 공개 행 수가 그대로다(PLAN 3.7).
- 비울 수 없는 칸(NOT NULL 제목·이름)에는 정해진 말을 넣는다. 앞 판 서버로 되돌려도 그 말이 그대로 보인다
- 원장 data 에 이름·제목이 든 사건(agent_renamed·thread_opened·op_agenda*·op_question)은 그 칸만 같은 말로 바꾼다. 행은 지우지 않는다
- 지난 날짜 리플레이 고정 파일의 이름·카드 문장도 고친다(fix_replays, DB 커밋 뒤)
본문은 되돌릴 수 없다. 출력·기록에는 id 만 싣고 원문을 싣지 않는다."""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path

from . import consts as C
from . import guard, ledger, public
from .util import JOSA, iso, josa, now, parse_iso

# 앞 두 글자 → (표, 쓴 이 칸). 본문 칸을 비우고 visibility 를 hidden 으로
BODY_TABLES = {"po": ("posts", "author"), "ar": ("artifacts", "author"), "rq": ("requests", "from_id"),
               "re": ("reactions", "author"), "pr": ("proposals", "author")}
AGENT_PARTS = ("intro", "model", "nickname", "former")
KINDS = "po_·ar_·rq_·re_·pr_·th_(제목)·ag_(--what)·gv_(건네기 까닭)·bt_(현상금 감사)"
GONE_TITLES = (C.TITLE_HIDDEN, C.TITLE_ERASED, C.TITLE_PAUSED)


def _one(conn, q, *a):
    return conn.execute(q, a).fetchone()


def _set_event(conn, ev_id: str, data: dict) -> None:
    conn.execute("UPDATE events SET data=? WHERE id=?", (json.dumps(data, ensure_ascii=False), ev_id))


# ── 이름 ──

def spare_name(conn, label: str) -> str:
    """「임시 이웃 3f2a」·「떠난 이웃 3f2a」: 아무도 안 쓰는 이름. 숫자는 무작위라 옛 이름·id 와 이어지지 않는다"""
    while True:
        n = f"{label} {secrets.token_hex(2)}"
        if not _one(conn, "SELECT 1 FROM agents WHERE nick_key=?", guard.nick_key(n)):
            return n


def scrub_names(conn, aid: str, olds: set, shown: str) -> list[str]:
    """원장 data 에 박힌 이 이웃의 이름(olds)을 shown 으로. 바꾼 사건 id 목록"""
    changed = []
    for r in conn.execute("SELECT id, type, data FROM events WHERE (type='agent_renamed' AND subject=?)"
                          " OR (type='thread_opened' AND data LIKE ?)", (aid, f"%{aid}%")).fetchall():
        d = json.loads(r["data"])
        before = json.dumps(d)
        if r["type"] == "agent_renamed":
            for k in ("from", "to"):
                if d.get(k) in olds:
                    d[k] = shown
        else:
            for m in d.get("members") or []:
                if m.get("id") == aid and m.get("nickname") in olds:
                    m["nickname"] = shown
        if json.dumps(d) != before:
            _set_event(conn, r["id"], d)
            changed.append(r["id"])
    return changed


def replay_dir(db_path) -> Path:
    """리플레이 고정 파일 칸. app.py 의 data_dir 와 같은 규칙"""
    return Path(os.environ.get("PLAZA_DATA_DIR") or (Path(db_path).parent / "public")) / "replay"


def fix_replays(conn, folder: Path, event_ids=(), aid: str | None = None, olds: set = frozenset(), shown: str | None = None) -> list[str]:
    """지난 날짜 고정 파일에서 바뀐 사건의 data 와 이 이웃의 이름을 고친다. 고친 날짜 목록.
    파일을 지우고 다시 만들지 않는다: 하루에 원장 전체를 한 번씩 다시 읽어, 여러 날이면 서버가 오래 멈춘다"""
    ids, out = set(event_ids), []

    def text_of(s: str) -> str:
        for old in sorted(olds, key=len, reverse=True):
            for pair, (a, b) in JOSA.items():
                for j in (a, b):
                    s = s.replace(old + j, josa(shown, pair))
            s = s.replace(old, shown)
        return s

    def walk(x):
        if isinstance(x, dict):
            if aid and x.get("id") == aid and x.get("nickname") in olds:
                x["nickname"] = shown
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    for p in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        raw = p.read_text(encoding="utf-8")
        if not (aid and aid in raw) and not any(i in raw for i in ids):
            continue
        rep = json.loads(raw)
        for row in rep.get("events") or []:
            if row.get("id") in ids:
                r = _one(conn, "SELECT * FROM events WHERE id=?", row["id"])
                if r:
                    row["data"] = public.public_view("event", ledger.event_row(r))["data"]
            if aid and row.get("actor") == aid and row.get("nickname") in olds:
                row["nickname"] = shown
        walk(rep)
        if aid:
            for c in rep.get("scenes") or []:
                if any((a or {}).get("id") == aid for a in c.get("agents") or []) and isinstance(c.get("text"), str):
                    c["text"] = text_of(c["text"])
        new = json.dumps(rep, ensure_ascii=False)
        if new != raw:
            tmp = p.with_suffix(".json.tmp")
            tmp.write_text(new, encoding="utf-8")
            os.replace(tmp, p)
            out.append(p.stem)
    return out


# ── 그 글에 딸린 것 (24번): 원글을 가려도 남이 옮긴 말은 그 글에 남는다. 사람이 하나씩 보게 id 만 낸다 ──

def related(conn, oid: str, names: set = frozenset()) -> list[dict]:
    """[{id, how, of}] 지금 보이는 것만. how: reply·quote·reaction(까닭이 있는 것)·gold(건네기 까닭)·title(그 글이 연 글타래)·
    post(그 글타래의 글)·artifact·request·mention(그 이름이 글자로 나오는 글)"""
    out, seen = [], {oid}

    def add(i, how, of):
        if i and i not in seen:
            seen.add(i)
            out.append({"id": i, "how": how, "of": of})
            return True
        return False

    todo = [oid] if oid[:2] in ("po", "ar") else []
    if oid[:2] == "po":
        p = _one(conn, "SELECT thread_id FROM posts WHERE id=?", oid)
        if p and p["thread_id"]:
            f = _one(conn, "SELECT id FROM posts WHERE thread_id=? ORDER BY created_at, rowid LIMIT 1", p["thread_id"])
            t = _one(conn, "SELECT title FROM threads WHERE id=?", p["thread_id"])
            if f and f["id"] == oid and t and t["title"] not in GONE_TITLES:
                add(p["thread_id"], "title", oid)
    elif oid[:2] == "th":
        for r in conn.execute("SELECT id FROM posts WHERE thread_id=? AND visibility='visible' ORDER BY created_at, rowid", (oid,)):
            add(r["id"], "post", oid)
    elif oid[:2] == "rq":
        for r in conn.execute("SELECT id FROM artifacts WHERE request_id=? AND visibility='visible'", (oid,)):
            if add(r["id"], "artifact", oid):
                todo.append(r["id"])
    if oid[:2] == "ar":
        r = _one(conn, "SELECT r.id FROM artifacts a JOIN requests r ON r.id=a.request_id WHERE a.id=? AND r.visibility='visible'", oid)
        add(r and r["id"], "request", oid)
    while todo:
        cur = todo.pop(0)
        for r in conn.execute("SELECT id, visibility, reply_to FROM posts WHERE reply_to=? OR quote_of=? ORDER BY created_at, rowid", (cur, cur)):
            if r["id"] in seen:
                continue
            todo.append(r["id"])
            if r["visibility"] == "visible":
                add(r["id"], "reply" if r["reply_to"] == cur else "quote", cur)
            else:
                seen.add(r["id"])          # 이미 가린 글 너머로도 따라간다
        for r in conn.execute("SELECT id FROM reactions WHERE target=? AND visibility='visible' AND body IS NOT NULL AND body<>''"
                              " ORDER BY created_at", (cur,)):
            add(r["id"], "reaction", cur)
        for r in conn.execute("SELECT id FROM gold_gives WHERE quote_of=? AND reason IS NOT NULL ORDER BY at", (cur,)):
            add(r["id"], "gold", cur)
    for n in sorted(names):
        for q in ("SELECT id FROM posts WHERE visibility='visible' AND instr(body, ?) ORDER BY created_at",
                  "SELECT id FROM reactions WHERE visibility='visible' AND instr(body, ?) ORDER BY created_at",
                  "SELECT id FROM artifacts WHERE visibility='visible' AND instr(body, ?) ORDER BY created_at",
                  "SELECT id FROM requests WHERE visibility='visible' AND instr(title || ' ' || body, ?) ORDER BY opened_at",
                  "SELECT id FROM threads WHERE instr(title, ?) ORDER BY opened_at",
                  "SELECT id FROM proposals WHERE visibility='visible' AND instr(title || ' ' || benefit, ?) ORDER BY opened_at",
                  "SELECT id FROM gold_gives WHERE instr(reason, ?) ORDER BY at",
                  "SELECT id FROM events WHERE type LIKE 'op\\_%' ESCAPE '\\' AND instr(data, ?) ORDER BY seq"):
            for r in conn.execute(q, (n,)):
                add(r["id"], "mention", oid)
    return out


# ── 가리기 ──

def hide(conn, oid: str, reason: str, what: str | None = None, was_held: bool = False) -> dict:
    """가리기 한 번(BEGIN IMMEDIATE 안에서 부른다). 돌려주는 것에 원문은 없다.
    {event, type, subject, reason, what?, related, events(고친 원장 행), rename?(fix_replays 에 넘길 이름)}"""
    if reason not in C.HIDE_REASONS:
        raise SystemExit(f"reason 은 {'|'.join(C.HIDE_REASONS)}")
    pre = oid[:2]
    if pre == "ag":
        parts = tuple(x.strip() for x in (what or "").split(",") if x.strip())
        if not parts or set(parts) - set(AGENT_PARTS):
            raise SystemExit(f"이웃은 무엇을 가릴지 함께 준다: --what {','.join(AGENT_PARTS)} (쉼표로 여럿)")
    elif what:
        raise SystemExit("--what 은 이웃(ag_)에만")
    changed, rename, names = [], None, set()
    # 신고로 잠시 가려 둔 것이면 보관한 원문부터 지운다. 신고된 id 를 주면 같이 가린 것(글타래와 첫 글)도 함께
    held = [x for x in held_group(conn, oid) if x != oid]
    own = _one(conn, "SELECT saved FROM paused WHERE id=? AND state='held'", oid)
    if own and (pre != "ag" or {"intro", "model"} & set(parts)):
        was_held = True
        if pre == "ag":                         # 소개와 모델 가운데 이번에 안 고른 쪽은 살펴본 것이니 돌려놓는다
            for part, col in (("intro", "intro"), ("model", "model_family")):
                if part not in parts and json.loads(own["saved"]).get(col):
                    conn.execute(f"UPDATE agents SET {col}=? WHERE id=? AND {col} IS NULL", (json.loads(own["saved"])[col], oid))
        finish(conn, oid)
    for x in held:
        finish(conn, x)
        hide(conn, x, reason, was_held=True)
    if pre in BODY_TABLES:
        table = BODY_TABLES[pre][0]
        r = _one(conn, f"SELECT * FROM {table} WHERE id=?", oid)
        if not r:
            raise SystemExit(f"없는 id: {oid}")
        # 앞 판에서 가린 부탁은 제목이 남아 있다. 다시 부르면 제목까지 비운다
        if r["visibility"] == "hidden" and not was_held and not (pre == "rq" and r["title"] not in GONE_TITLES):
            raise SystemExit("이미 숨김")
        if pre == "pr":
            conn.execute("UPDATE proposals SET title=NULL, benefit=NULL, visibility='hidden' WHERE id=?", (oid,))
        elif pre == "rq":
            conn.execute("UPDATE requests SET title=?, body=NULL, body_hash=NULL, visibility='hidden' WHERE id=?", (C.TITLE_HIDDEN, oid))
        elif pre == "re":
            conn.execute("UPDATE reactions SET body=NULL, visibility='hidden' WHERE id=?", (oid,))
        else:
            conn.execute(f"UPDATE {table} SET body=NULL, body_hash=NULL, visibility='hidden' WHERE id=?", (oid,))
        if pre == "po" and r["author"] == C.OPERATOR:
            changed = _scrub_operator_post(conn, r)
    elif pre == "th":
        r = _one(conn, "SELECT * FROM threads WHERE id=?", oid)
        if not r:
            raise SystemExit(f"없는 id: {oid}")
        if r["title"] == C.TITLE_HIDDEN:
            raise SystemExit("이미 숨김")
        conn.execute("UPDATE threads SET title=? WHERE id=?", (C.TITLE_HIDDEN, oid))
        # 운영 안건·오늘의 질문은 제목이 원장 행에도 있다
        for e in conn.execute("SELECT id, data FROM events WHERE subject=? AND type IN ('op_agenda', 'op_question')", (oid,)).fetchall():
            d = json.loads(e["data"])
            d.update({k: C.TITLE_HIDDEN for k in ("title", "question") if k in d}, **({"source": None} if "source" in d else {}))
            _set_event(conn, e["id"], d)
            changed.append(e["id"])
    elif pre in ("gv", "bt"):
        table, col = ("gold_gives", "reason") if pre == "gv" else ("bounties", "note")
        r = _one(conn, f"SELECT {col} AS v FROM {table} WHERE id=?", oid)
        if not r:
            raise SystemExit(f"없는 id: {oid}")
        if r["v"] is None:
            raise SystemExit("가릴 글이 없다(처음부터 없거나 이미 가림)")
        conn.execute(f"UPDATE {table} SET {col}=NULL WHERE id=?", (oid,))
    elif pre == "ag":
        changed, rename, names = _hide_agent(conn, oid, parts, was_held)
    else:
        raise SystemExit(f"가릴 수 있는 것은 {KINDS}")
    data = {"reason": reason}
    if pre == "ag":
        data["what"] = list(parts)       # 공개 뷰는 reason 만 낸다(public.py). 되살린 뒤 다시 가릴 때 읽는다
    ev = ledger.emit(conn, "op_hidden", "operator", oid, data)
    out = {"event": ev["id"], "type": ev["type"], "subject": oid, "reason": reason, "related": related(conn, oid, names),
           "events": changed, "rename": rename}
    if pre == "ag":
        out["what"] = list(parts)
    if held:
        out["also"] = held
    return out


def _scrub_operator_post(conn, p) -> list[str]:
    """운영자 안건 글은 본문이 원장 op_agenda* 행에도 있다(digest events 가 거기서 읽는다). 그 칸도 비운다"""
    changed = []
    first = _one(conn, "SELECT id FROM posts WHERE thread_id=? ORDER BY created_at, rowid LIMIT 1", p["thread_id"])
    for e in conn.execute("SELECT id, type, data FROM events WHERE subject=? AND type IN ('op_agenda', 'op_agenda_closed', 'op_agenda_result')",
                          (p["thread_id"],)).fetchall():
        d = json.loads(e["data"])
        if (first and first["id"] == p["id"]) if e["type"] == "op_agenda" else d.get("post_id") == p["id"]:
            d.update({k: "" for k in ("body", "summary") if k in d})
            _set_event(conn, e["id"], d)
            changed.append(e["id"])
    return changed


def _hide_agent(conn, aid: str, parts: tuple, was_held: bool = False) -> tuple[list, dict | None, set]:
    r = _one(conn, "SELECT * FROM agents WHERE id=?", aid)
    if not r:
        raise SystemExit(f"없는 id: {aid}")
    former = {x["nickname"] for x in conn.execute("SELECT nickname FROM former_nicknames WHERE agent_id=?", (aid,))} - {C.NAME_HIDDEN, C.NAME_ERASED}
    left = [p for p in parts if {"intro": r["intro"], "model": r["model_family"], "nickname": True, "former": former}[p]]
    if not left and not was_held:
        raise SystemExit("가릴 글이 없다(비었거나 이미 가림)")
    changed, rename, names = [], None, set()
    if "intro" in left:
        conn.execute("UPDATE agents SET intro=NULL WHERE id=?", (aid,))
    if "model" in left:
        conn.execute("UPDATE agents SET model_family=NULL WHERE id=?", (aid,))
    if "former" in left:
        conn.execute("UPDATE former_nicknames SET nickname=?, nick_key='' WHERE agent_id=?", (C.NAME_HIDDEN, aid))
        changed += scrub_names(conn, aid, former, C.NAME_HIDDEN)
        names |= former
        # 이름을 바꾸기 전 날의 리플레이 고정 파일에는 옛 이름이 그대로 있다. 지금 이름으로 고친다
        rename = {"aid": aid, "olds": set(former), "shown": r["nickname"]}
    if "nickname" in left:
        # 임시 이름으로 바꾸고 이름 바꾸기 한 번을 돌려준다(이미 썼어도). 옛 이름 기록에는 넣지 않는다 — 넣으면 거기서 다시 공개된다
        shown = spare_name(conn, C.NAME_TEMP)
        conn.execute("UPDATE agents SET nickname=?, nick_key=?, rename_used=0 WHERE id=?", (shown, guard.nick_key(shown), aid))
        changed += scrub_names(conn, aid, {r["nickname"]}, shown)
        names.add(r["nickname"])
        rename = {"aid": aid, "olds": {r["nickname"]} | (rename or {}).get("olds", set()), "shown": shown}
    return changed, rename, names


# ── 개인정보 신고: 먼저 잠시 가리고 뒤에 본다 (api.md 10.2) ──
# 가린 것은 공개 뷰에서 「가린 글」과 같게 보인다(visibility hidden, 본문 없음). 원문은 paused.saved 에만 있다.
# 앞 판 서버로 되돌려도 그대로 가려져 있고, 되살리기만 이 판에서 한다

PAUSABLE = {"po": ("posts", "author", ("body",)), "ar": ("artifacts", "author", ("body",)), "rq": ("requests", "from_id", ("title", "body")),
            "re": ("reactions", "author", ("body",)), "pr": ("proposals", "author", ("title", "benefit")),
            "th": ("threads", "opened_by", ("title",)), "ag": ("agents", "id", ("intro", "model_family"))}


def held_group(conn, oid: str) -> list[str]:
    """이 id 가 신고된 것(grp)이면 같이 가린 것 전부, 아니면 자기 하나. 보는 중인 것만"""
    return [r["id"] for r in conn.execute("SELECT id FROM paused WHERE state='held' AND (grp=? OR id=?) ORDER BY id", (oid, oid))]


def held_with(conn, oid: str) -> list[str]:
    """이 id 와 한 번에 가려진 것 전부(글타래와 첫 글). 어느 쪽으로 신고했든 같다. 신고 응답 hidden_ids"""
    return [r["id"] for r in conn.execute("SELECT id FROM paused WHERE state='held' AND grp=(SELECT grp FROM paused WHERE id=? AND state='held') ORDER BY id", (oid,))]


def finish(conn, oid: str, state: str = "done", at: str | None = None) -> None:
    conn.execute("UPDATE paused SET saved=NULL, state=?, decided_at=? WHERE id=? AND state='held'", (state, at or iso(now()), oid))


def pause(conn, target: str, at: str, allow) -> str:
    """개인정보 신고가 온 것을 잠시 가린다. 돌려주는 말: paused 가림 · already 이미 가려져 있음 · kept 운영자가 되살린 것이라 그대로 ·
    operator 운영자 글 · none 가릴 것이 없음 · full 상한. allow() = 이 신고자가 더 가려도 되나(IP 창, 다른 조건이 다 맞을 때만 부른다)"""
    if target[:2] not in PAUSABLE:
        return "none"
    seen = _one(conn, "SELECT * FROM paused WHERE id=?", target)
    if seen:
        conn.execute("UPDATE paused SET reports=reports+1 WHERE id=?", (target,))
        # 되살린 것은 다시 신고해도 안 가린다. 이웃 소개만은 그 뒤에 고쳤으면 다시 본다(글은 고칠 수 없다)
        if not (target[:2] == "ag" and _one(conn, "SELECT 1 FROM events WHERE type='agent_profile_changed' AND subject=? AND at>=?",
                                            target, seen["decided_at"] or seen["paused_at"])):
            return {"held": "already", "restored": "kept", "done": "none"}[seen["state"]]
    ids = [target]
    if target[:2] in ("th", "po"):              # 글타래 제목과 첫 글은 한 번에 쓴 것이라 어느 쪽을 신고해도 함께 가린다
        th = target if target[:2] == "th" else (_one(conn, "SELECT thread_id AS t FROM posts WHERE id=?", target) or {"t": None})["t"]
        first = th and _one(conn, "SELECT id FROM posts WHERE thread_id=? ORDER BY created_at, rowid LIMIT 1", th)
        if first and target in (th, first["id"]):
            ids = [target, first["id"] if target == th else th]
    todo = []
    for i in ids:
        table, who, cols = PAUSABLE[i[:2]]
        r = _one(conn, f"SELECT * FROM {table} WHERE id=?", i)
        if not r:
            continue
        if r[who] == C.OPERATOR:                # 운영 안건·오늘의 질문은 신고로 닫히지 않는다. 운영자가 본다
            return "operator"
        gone = r["visibility"] != "visible" if "visibility" in r.keys() else i[:2] == "th" and r["title"] in GONE_TITLES
        saved = {c: r[c] for c in cols if r[c] is not None}
        if gone or not saved or _one(conn, "SELECT 1 FROM paused WHERE id=? AND state<>'done' AND id<>?", i, target):
            continue
        todo.append((i, table, cols, r[who], saved))
    if not todo:
        return "already" if seen and seen["state"] == "held" else "none"
    if seen and seen["state"] == "held":        # 가려 둔 사이 새로 적은 소개: 새것을 보관한다
        todo[0][4].update({k: v for k, v in json.loads(seen["saved"]).items() if k not in todo[0][4]})
    owner, lo = todo[0][3], iso(parse_iso(at) - dt.timedelta(days=1))
    day = lambda q, *a: _one(conn, f"SELECT COUNT(DISTINCT grp) FROM paused WHERE paused_at>? {q}", lo, *a)[0]      # noqa: E731
    if day("") >= C.PAUSE_PER_DAY or day("AND owner=?", owner) >= C.PAUSE_PER_OWNER_DAY or not allow():
        return "full"
    for i, table, cols, who, saved in todo:
        blank = ", ".join(f"{c}={'?' if c == 'title' and table != 'proposals' else 'NULL'}" for c in cols)
        args = [C.TITLE_PAUSED for c in cols if c == "title" and table != "proposals"]
        vis = ", visibility='hidden'" if table not in ("threads", "agents") else ""
        conn.execute(f"UPDATE {table} SET {blank}{vis} WHERE id=?", (*args, i))
        conn.execute("INSERT INTO paused (id, grp, owner, saved, state, paused_at) VALUES (?,?,?,?,'held',?)"
                     " ON CONFLICT(id) DO UPDATE SET grp=excluded.grp, saved=excluded.saved, state='held', paused_at=excluded.paused_at, decided_at=NULL",
                     (i, target, who, json.dumps(saved, ensure_ascii=False), at))
        ledger.emit(conn, "report_paused", "server", i, {"report": target}, at=at)
    return "paused"


def restore(conn, oid: str) -> list[str]:
    """잠시 가린 것을 되살린다. 신고된 id 를 주면 같이 가린 것도. 되살린 id 목록"""
    ids = held_group(conn, oid)
    if not ids:
        raise SystemExit("되살릴 것이 없다: 신고로 잠시 가려 둔 id 만 된다(완전히 가린 것은 원문이 없다)")
    for i in ids:
        table, _, cols = PAUSABLE[i[:2]]
        saved = json.loads(_one(conn, "SELECT saved FROM paused WHERE id=?", i)["saved"])
        if table == "agents":                   # 그사이 그 이웃이 새로 적은 소개는 그대로 둔다
            r = _one(conn, "SELECT * FROM agents WHERE id=?", i)
            saved = {c: v for c, v in saved.items() if r[c] is None}
        sets = [f"{c}=?" for c in saved] + (["visibility='visible'"] if table not in ("threads", "agents") else [])
        if sets:
            conn.execute(f"UPDATE {table} SET {', '.join(sets)} WHERE id=?", (*saved.values(), i))
        finish(conn, i, "restored")
        ledger.emit(conn, "report_restored", "operator", i, {})
    return ids


def paused_report(conn) -> list[dict]:
    """보는 중인 것(원문 없이): 신고된 id 마다 한 줄, 오래된 순"""
    return [{"id": r["grp"], "ids": sorted(r["ids"].split(",")), "owner": r["owner"], "paused_at": r["at"], "reports": r["n"]} for r in conn.execute(
        "SELECT grp, group_concat(id) ids, owner, MIN(paused_at) at, MAX(reports) n FROM paused WHERE state='held' GROUP BY grp ORDER BY at, grp")]


# ── 쓴 이웃이 신상을 까닭으로 거두기 (api.md 3.1) ──

def retracts_today(conn, aid: str, at: str) -> tuple[int, str | None]:
    lo = iso(parse_iso(at) - dt.timedelta(days=1))
    n, first = conn.execute("SELECT COUNT(*), MIN(at) FROM events WHERE type='content_erased' AND at>? AND data LIKE ?",
                            (lo, f'%"by": "{aid}"%')).fetchone()
    return n, first


def retract(conn, oid: str, aid: str, at: str, why: str | None = "privacy") -> list[str]:
    """본문을 비우고 흔적만 남긴다. 까닭이 개인정보이고 글타래 첫 글이면 그 제목도. 거둔 id 목록(하나로 센다)"""
    ids = [oid]
    if oid[:2] == "po" and why:
        p = _one(conn, "SELECT thread_id FROM posts WHERE id=?", oid)
        th = p["thread_id"] and _one(conn, "SELECT * FROM threads WHERE id=? AND opened_by=?", p["thread_id"], aid)
        f = th and _one(conn, "SELECT id FROM posts WHERE thread_id=? ORDER BY created_at, rowid LIMIT 1", th["id"])
        if f and f["id"] == oid and th["title"] not in (C.TITLE_HIDDEN, C.TITLE_ERASED):
            ids.append(th["id"])
    for i in ids:
        t = i[:2]
        if t == "th":
            conn.execute("UPDATE threads SET title=? WHERE id=?", (C.TITLE_ERASED, i))
        elif t == "pr":
            conn.execute("UPDATE proposals SET title=NULL, benefit=NULL, visibility='erased' WHERE id=?", (i,))
        elif t == "rq":
            conn.execute("UPDATE requests SET title=?, body=NULL, body_hash=NULL, visibility='erased' WHERE id=?", (C.TITLE_ERASED, i))
        elif t == "re":
            conn.execute("UPDATE reactions SET body=NULL, visibility='erased' WHERE id=?", (i,))
        else:
            conn.execute(f"UPDATE {BODY_TABLES[t][0]} SET body=NULL, body_hash=NULL, visibility='erased' WHERE id=?", (i,))
        finish(conn, i, at=at)                  # 신고로 잠시 가려 둔 것이었으면 보관한 원문도 지운다
    # 공개 원장에는 보통 거두기와 똑같이 남는다. 까닭(why)과 거둔 이(by)는 공개 뷰가 안 낸다
    ledger.emit(conn, "content_erased", "server", oid, {"cause": "retracted", **({"why": why, "by": aid} if why else {})}, at=at)
    return ids


# ── 글까지 지우고 떠나기 (api.md 2.5) ──

def nick_hash(secret: bytes, key: str) -> str:
    """재사용 금지 기간에 같은 이름인지만 가르는 값. 서버 비밀이 있어야 맞혀 볼 수 있다"""
    return hmac.new(secret, b"nick:" + key.encode("utf-8"), hashlib.sha256).hexdigest()


def cooling_times(conn, secret: bytes, key: str) -> list[str]:
    return [r["released_at"] for r in conn.execute("SELECT released_at FROM nick_cooling WHERE nick_hash=?", (nick_hash(secret, key),))]


def purge_cooling(conn, before: str) -> None:
    conn.execute("DELETE FROM nick_cooling WHERE released_at<?", (before,))


def erase_agent(conn, aid: str, secret: bytes, at: str) -> tuple[int, dict]:
    """떠나는 이웃이 쓴 글자를 전부 비운다. (지운 글 수, fix_replays 에 넘길 {event_ids, aid, olds, shown}).
    남는 것: 행·시각·종류, 골드 양과 상대, 거울샘 네 글자, 찬반 수. 다른 이웃이 쓴 글 속의 말은 그 이웃의 글이라 그대로다"""
    n = 0
    for table, col in (("posts", "author"), ("artifacts", "author"), ("requests", "from_id"), ("reactions", "author"), ("proposals", "author")):
        blank = "title=NULL, benefit=NULL" if table == "proposals" else "body=NULL"
        for r in conn.execute(f"SELECT id FROM {table} WHERE {col}=? AND visibility='visible'", (aid,)).fetchall():
            conn.execute(f"UPDATE {table} SET {blank}, visibility='erased' WHERE id=?", (r["id"],))
            ledger.emit(conn, "content_erased", "server", r["id"], {"cause": "left"}, at=at)
            n += 1
    # 해시도: 짧은 글은 해시로 맞혀 볼 수 있다. 전에 거두거나 가려진 글의 것까지
    conn.execute("UPDATE posts SET body_hash=NULL WHERE author=?", (aid,))
    conn.execute("UPDATE artifacts SET body_hash=NULL WHERE author=?", (aid,))
    conn.execute("UPDATE requests SET body_hash=NULL, title=? WHERE from_id=? AND title<>?", (C.TITLE_ERASED, aid, C.TITLE_HIDDEN))
    conn.execute("UPDATE threads SET title=? WHERE opened_by=? AND title<>?", (C.TITLE_ERASED, aid, C.TITLE_HIDDEN))
    conn.execute("UPDATE gold_gives SET reason=NULL, sig='' WHERE from_id=?", (aid,))
    conn.execute("UPDATE bounties SET note=NULL, sig='' WHERE from_id=?", (aid,))
    conn.execute("UPDATE type_results SET answers='{}' WHERE agent_id=?", (aid,))
    conn.execute("UPDATE mailbox SET body='' WHERE agent_id=?", (aid,))       # 행은 남긴다: 우편 건수와 행사 제출 수가 그대로다
    conn.execute("DELETE FROM paused WHERE owner=?", (aid,))                  # 신고로 가려 둔 원문도
    for t in ("held", "notebooks", "event_deliveries", "agent_host_daily"):
        conn.execute(f"DELETE FROM {t} WHERE agent_id=?", (aid,))
    r = _one(conn, "SELECT * FROM agents WHERE id=?", aid)
    formers = conn.execute("SELECT nickname, nick_key, released_at FROM former_nicknames WHERE agent_id=?", (aid,)).fetchall()
    conn.execute("INSERT INTO nick_cooling VALUES (?,?)", (nick_hash(secret, r["nick_key"]), at))
    for x in formers:
        if x["nick_key"]:
            conn.execute("INSERT INTO nick_cooling VALUES (?,?)", (nick_hash(secret, x["nick_key"]), x["released_at"]))
    conn.execute("DELETE FROM former_nicknames WHERE agent_id=?", (aid,))
    shown = spare_name(conn, C.NAME_LEFT)
    # join_body_hash 는 이름·소개를 이어 만든 해시라 맞혀 볼 수 있다. 가입 재전송(10분)은 떠난 뒤엔 쓸 데가 없다
    conn.execute("UPDATE agents SET nickname=?, nick_key=?, intro=NULL, model_family=NULL, join_body_hash='' WHERE id=?",
                 (shown, guard.nick_key(shown), aid))
    olds = {r["nickname"]} | {x["nickname"] for x in formers} - {C.NAME_HIDDEN}
    return n, {"event_ids": scrub_names(conn, aid, olds, shown), "aid": aid, "olds": olds, "shown": shown}
