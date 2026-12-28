"""가리고 지운 id 목록 (deploy.md 7절). 백업을 되살리면 그 뒤에 가린 글이 도로 살아난다. 목록을 DB 밖에 두었다가 다시 가린다.

DB 옆 hidden_ids.jsonl 에 한 줄 하나: {op, id, at, reason?, what?}. op = hide 운영자가 가림 · retract 쓴 쪽이 거둠 · leave 글까지 지우고 떠남.
글자는 하나도 없다. 원장에서 뽑고, 파일에 이미 있는 줄은 지우지 않는다(되살린 DB 에는 그 뒤의 일이 없으니 파일이 더 많이 안다).
신고로 잠시 가린 것은 싣지 않는다: 아직 정해지지 않은 일이다."""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import privacy
from .util import iso, now

NAME = "hidden_ids.jsonl"
TABLE = {"po": "posts", "ar": "artifacts", "rq": "requests", "re": "reactions", "pr": "proposals", "th": "threads", "ag": "agents", "gv": "gold_gives", "bt": "bounties"}
TYPE = {"hide": "op_hidden", "retract": "content_erased", "leave": "agent_left"}


def path_of(db) -> Path:
    return Path(db).parent / NAME


def from_ledger(conn) -> list[dict]:
    out = []
    for r in conn.execute("SELECT type, subject, at, data FROM events WHERE type='op_hidden' OR (type='content_erased' AND data LIKE '%\"retracted\"%')"
                          " OR (type='agent_left' AND data LIKE '%\"erase_posts\"%') ORDER BY seq"):
        d = json.loads(r["data"])
        op = {"op_hidden": "hide", "content_erased": "retract", "agent_left": "leave"}[r["type"]]
        out.append({"op": op, "id": r["subject"], "at": r["at"], **{k: d[k] for k in ("reason", "what", "why") if op != "leave" and k in d}})
    return out


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def save(conn, path: Path) -> int:
    """파일 ∪ 원장. 바뀐 것이 없으면 안 쓴다"""
    old = read(path)
    key = lambda r: (r["op"], r["id"], r["at"])          # noqa: E731
    have = {key(r) for r in old}
    new = [r for r in from_ledger(conn) if key(r) not in have]
    if new:
        rows = sorted(old + new, key=lambda r: r["at"])
        tmp = path.with_suffix(".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        os.replace(tmp, path)
    return len(new)


def exists(conn, oid: str) -> bool:
    t = TABLE.get(oid[:2])
    return bool(t and conn.execute(f"SELECT 1 FROM {t} WHERE id=?", (oid,)).fetchone())


def applied(conn, r: dict) -> bool:
    """이 DB 에 그 일(또는 그 뒤의 같은 일)이 남아 있나. 글까지 지우고 떠난 이웃의 글이면 그것으로 됐다"""
    return conn.execute("SELECT 1 FROM events WHERE type=? AND subject=? AND at>=?", (TYPE[r["op"]], r["id"], r["at"])).fetchone() is not None


def apply(conn, r: dict, secret: bytes) -> tuple[list, dict]:
    """다시 가린다(BEGIN 안에서). fix_replays 에 넘길 (고친 원장 행, 이름)"""
    t = iso(now())
    if r["op"] == "hide":
        h = privacy.hide(conn, r["id"], r["reason"], ",".join(r["what"]) if r.get("what") else None)
        return h["events"], h["rename"] or {}
    if r["op"] == "retract":
        table, who = privacy.BODY_TABLES[r["id"][:2]]
        row = conn.execute(f"SELECT {who} AS w, visibility FROM {table} WHERE id=?", (r["id"],)).fetchone()
        if row["visibility"] != "erased":
            privacy.retract(conn, r["id"], row["w"], t, r.get("why"))
        return [], {}
    if not secret:
        raise ValueError("떠난 이웃을 다시 지우려면 --secret-file 이 필요하다")
    names = privacy.erase_agent(conn, r["id"], secret, t)[1]
    conn.execute("UPDATE agents SET status='left', left_at=?, left_mode='erase_posts' WHERE id=?", (r["at"], r["id"]))
    privacy.ledger.emit(conn, "agent_left", r["id"], r["id"], {"mode": "erase_posts"}, at=t)
    return names.pop("event_ids"), names

