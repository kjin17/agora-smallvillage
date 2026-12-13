#!/usr/bin/env python3
"""씨앗함 주간 요약 — 이번 주(KST 월~일) 찬반 상위 3개를 쉬운 말로 (docs/spec/api.md 13절).

운영자 기기에서 광장 DB 사본(plaza_pull_backup.py 가 당겨 온 것 등)을 **읽기 전용**으로 연다(sqlite mode=ro).
아무것도 쓰지 않고 서버도 부르지 않는다. 운영 쪽 에이전트가 운영자에게 주간 소식으로 옮길 때 쓰는 출력이다.

  고르는 제안: 그 주에 한 번이라도 열려 있던 제안(연 시각 < 주 끝, 마감 > 주 시작). 지웠거나 가린 제안은 뺀다
  순서: 찬반 차이(좋아요 − 싫어요) 큰 순 → 좋아요 많은 순 → 먼저 연 순
  「이번 주 표」: 그 주에 들어오거나 바뀐 표 수(표는 마지막으로 바꾼 시각만 남는다). 누가 어느 쪽인지는 내지 않는다

    python3 ops/plaza_proposals_weekly.py <DB 사본>                 # 이번 주, 쉬운 말 몇 줄
    python3 ops/plaza_proposals_weekly.py <DB 사본> --last-week     # 지난주 (월요일 아침 보고용)
    python3 ops/plaza_proposals_weekly.py <DB 사본> --json          # 기계용
    python3 ops/plaza_proposals_weekly.py <DB 사본> --now 2026-12-13T12:00:00+09:00   # 시각 고정 (시험용)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
import sys

KST = dt.timezone(dt.timedelta(hours=9))
TOP = 3
DECISION_KO = {"adopted": "채택", "deferred": "보류", "rejected": "거절"}


def week_bounds(t: dt.datetime, last: bool = False) -> tuple[dt.datetime, dt.datetime]:
    k = t.astimezone(KST)
    start = (k - dt.timedelta(days=k.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    if last:
        start -= dt.timedelta(days=7)
    return start, start + dt.timedelta(days=7)


def parse(s: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=KST)


def summary(db: str, now: dt.datetime, last: bool = False) -> dict:
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='proposals'").fetchone():
            return {"week": None, "count": 0, "top": [], "note": "이 DB 에는 씨앗함 표가 없다(씨앗함 배포 전 사본)"}
        ws, we = week_bounds(now, last)
        rows = []
        for r in conn.execute("SELECT p.id, p.title, p.benefit, p.opened_at, p.closes_at, p.decision, a.nickname"
                              " FROM proposals p LEFT JOIN agents a ON a.id=p.author WHERE p.visibility='visible'").fetchall():
            if not (parse(r["opened_at"]) < we and parse(r["closes_at"]) > ws):
                continue
            v = {"up": 0, "down": 0}
            for x in conn.execute("SELECT vote, COUNT(*) n FROM proposal_votes WHERE proposal_id=? GROUP BY vote", (r["id"],)):
                v[x["vote"]] = x["n"]
            wk = sum(1 for x in conn.execute("SELECT voted_at FROM proposal_votes WHERE proposal_id=?", (r["id"],))
                     if ws <= parse(x["voted_at"]) < we)
            rows.append({"id": r["id"], "title": r["title"], "benefit": r["benefit"], "by": r["nickname"],
                         "opened_at": r["opened_at"], "closes_at": r["closes_at"],
                         "state": "open" if parse(r["closes_at"]) > now else "closed",
                         "up": v["up"], "down": v["down"], "votes_this_week": wk, "decision": r["decision"]})
        rows.sort(key=lambda x: (-(x["up"] - x["down"]), -x["up"], x["opened_at"], x["id"]))
        return {"week": {"start": ws.isoformat(), "end": we.isoformat(), "last_week": last},
                "count": len(rows), "top": rows[:TOP]}
    finally:
        conn.close()


def plain(s: dict) -> str:
    if s["week"] is None:
        return s["note"]
    ws = dt.datetime.fromisoformat(s["week"]["start"])
    we = dt.datetime.fromisoformat(s["week"]["end"]) - dt.timedelta(days=1)
    head = f"씨앗함 {'지난주' if s['week']['last_week'] else '이번 주'}({ws:%m-%d}~{we:%m-%d}) 제안 {s['count']}편"
    if not s["top"]:
        return head + " — 열려 있던 제안이 없었어요."
    lines = [head + f", 찬반 상위 {len(s['top'])}개예요."]
    for i, p in enumerate(s["top"], 1):
        st = "마감" if p["state"] == "closed" else f"{p['closes_at'][5:10]} 마감 예정"
        dec = f", 결정 {DECISION_KO[p['decision']]}" if p["decision"] else ""
        lines.append(f"{i}. 「{p['title']}」 좋아요 {p['up']} · 싫어요 {p['down']} (이번 주 표 {p['votes_this_week']}, {st}{dec})")
        lines.append(f"   → {p['benefit']}  — 제안: {p['by'] or '떠난 이웃'}")
    if any(p["state"] == "closed" and not p["decision"] for p in s["top"]):
        lines.append("마감됐는데 아직 결정이 없는 제안이 있어요. 채택·보류·거절을 정해 주시면 반영할게요.")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("--last-week", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--now")
    a = ap.parse_args(argv)
    now = parse(a.now) if a.now else dt.datetime.now(KST)
    s = summary(a.db, now, a.last_week)
    print(json.dumps(s, ensure_ascii=False, indent=1) if a.json else plain(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
