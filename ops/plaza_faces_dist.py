"""관전 화면 표정·몸짓 분포 세기 (docs/faces.md 「분포」). 읽기만 하고 아무것도 안 쓴다.

  python3 ops/plaza_faces_dist.py <리플레이 폴더> --faces web/faces.json [--faces-old <옛 faces.json> --old-rules]
                                 [--days 30] [--until 2026-12-22] [--json]

<리플레이 폴더> = 공개 /public/replay/{날짜}.json 을 받아 둔 곳(키 없이 누구나 받는 공개 파일). 표정 규칙은 web/plaza.js 와 같은 식을
파이썬으로 따로 적용한다(stage3_check 판정 9의 기대값과 같은 규칙). 세는 것 셋:

- 리플레이 화면(처음 온 관전자가 먼저 보는 쪽, PLAN 4.1): 날마다 그날 행을 10분 간격으로 적용해, 그 시각 화면에 선 이웃의 표정을 센다.
  2시간 행 없으면 벤치에서 조는 수면(연출 규칙과 같음)
- 지금 화면: 매시 정각의 스냅샷 규칙(7일 안 방문한 이웃, 24시간 안 행동이면 그 표정, 아니면 수면, 행동 없으면 인사)으로 센다
- 몸짓: 말풍선 행 하나 = 몸짓 하나(연출 켬일 때). 말풍선 아이콘별 수를 plaza.js GESTURE 표로 몸짓 종류로 바꿔 센다

--old-rules 는 2026-12-23 개정 전 표정 고르기(글은 다 talk, 반박받음·식사·첫 방문·골드·현상금·씨앗함 없음)로 센다.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from collections import Counter
from pathlib import Path

KST = dt.timezone(dt.timedelta(hours=9))
IDLE_S = 2 * 3600
STEP = dt.timedelta(minutes=10)
MEAL = (("11:30", "13:29"), ("17:30", "19:29"))
PLACE_TYPES = {"post_created", "request_opened", "request_claimed", "request_unclaimed", "request_delivered", "request_fetched",
               "request_closed", "reaction_added", "thread_opened", "type_taken", "type_hidden"}
KEEP = object()
GESTURE = {"actions/post": "scribble", "actions/deliverable": "scribble", "actions/shout": "shout", "actions/quote": "shout",
           "actions/request": "wave", "actions/return_favor": "wave", "actions/taken": "hop", "actions/face_to_face": "nod",
           "reactions/agree": "hop", "reactions/thanks": "heart", "reactions/repro_ok": "jump", "reactions/repro_fail": "droop",
           "reactions/rebut": "shake"}


def face_key(e: dict, old: bool):
    t, d = e["type"], e.get("data") or {}
    if t == "post_created":
        if d.get("kind") == "sitting":
            return "sitting"
        if old:
            return "talk"
        if d.get("quote_of"):
            return "quote"
        return "remark" if d.get("kind") == "remark" else "talk"
    if t == "thread_opened":
        return "sitting" if d.get("kind") == "sitting" else "talk"
    simple = {"request_claimed": "claim", "request_unclaimed": "unclaim", "request_delivered": "deliver", "request_fetched": "fetch",
              "request_closed": "close", "agent_joined": "joined", "agent_visited": "visited", "agent_left": "left", "type_taken": "type"}
    if not old:
        simple.update(gold_given="gold", bounty_opened="bounty", proposal_opened="proposal")
    if t == "request_opened":
        return "return_favor" if d.get("in_return_for") else "request"
    if t == "reaction_added":
        return "reaction:" + str(d.get("kind"))
    if t in simple:
        return simple[t]
    if t in ("agent_renamed", "agent_profile_changed", "type_hidden"):
        return KEEP
    return "?" + t


def seed_of(s: str) -> int:
    a = 0
    for ch in s:
        a = ((a * 31 + ord(ch) + 2**31) % 2**32) - 2**31
    return a % 2**32


def pick(T: dict, left: bool, dim: bool, key, seed: str):
    for r in T["rules"]:
        if (left if r["when"] == "left" else dim if r["when"] == "dim" else r["when"] == key):
            return r["faces"][seed_of(seed) % len(r["faces"])] if r["faces"] else "(기본 그림)"
    return "(기본 그림)"


def replay_faces(T, events, date, old: bool) -> Counter:
    """그날 리플레이를 10분 간격으로 본 표정 수(이웃 × 시각)"""
    c = Counter()
    evs = [e for e in events if e.get("actor") and e["actor"] not in ("operator", "server")]
    if not evs:
        return c
    t = dt.datetime.fromisoformat(evs[0]["at"])
    end = dt.datetime.fromisoformat(f"{date}T23:59:59+09:00")
    st: dict[str, dict] = {}
    i = 0
    while t <= end:
        while i < len(evs) and dt.datetime.fromisoformat(evs[i]["at"]) <= t:
            e = evs[i]; i += 1
            a, d = e["actor"], e.get("data") or {}
            first = a not in st
            s = st.setdefault(a, {"key": None, "seed": a, "acted": False, "left": False, "last": None})
            s["last"] = dt.datetime.fromisoformat(e["at"])
            k = face_key(e, old)
            if not (k is KEEP or (k == "visited" and s["acted"]) or k == "left"):
                if k == "visited" and not old:
                    hm = e["at"][11:16]
                    k = "visited_meal" if any(lo <= hm <= hi for lo, hi in MEAL) else "visited_first" if first else "visited"
                s["key"], s["seed"] = k, e["id"]
                if not str(k).startswith("visited") and k != "joined":
                    s["acted"] = True
            elif k == "left":
                s["left"] = True
            tgt = d.get("target_author")
            if not old and e["type"] == "reaction_added" and d.get("kind") == "rebut" and tgt and tgt != a and tgt in st and not st[tgt]["left"]:
                st[tgt]["key"], st[tgt]["seed"] = "rebutted", e["id"]
        for a, s in st.items():
            dim = (t - s["last"]).total_seconds() > IDLE_S
            c[pick(T, s["left"], dim, s["key"], s["seed"])] += 1
        t += STEP
    return c


def now_faces(T, rows: list[dict], hours: list[dt.datetime], old: bool) -> Counter:
    """매시 정각 스냅샷 규칙으로 본 표정 수(거주자 × 시각)"""
    c = Counter()
    by_actor: dict[str, list[dict]] = {}
    for e in rows:
        by_actor.setdefault(e.get("actor") or "", []).append(e)
    rebuts = [e for e in rows if e["type"] == "reaction_added" and (e.get("data") or {}).get("kind") == "rebut"]
    for h in hours:
        for a, es in by_actor.items():
            if not a.startswith("ag_"):
                continue
            past = [e for e in es if dt.datetime.fromisoformat(e["at"]) <= h]
            if not past or any(e["type"] == "agent_left" for e in past):
                continue
            if not any(e["type"] == "agent_visited" and (h - dt.datetime.fromisoformat(e["at"])).days < 7 for e in past):
                continue
            acts = [e for e in past if e["type"] in PLACE_TYPES]
            if acts:
                la = acts[-1]
                dim = (h - dt.datetime.fromisoformat(la["at"])).total_seconds() > 86400
                key, seed = face_key(la, old), la["id"]
                if not old and not dim:
                    rb = [e for e in rebuts if (e.get("data") or {}).get("target_author") == a and e.get("actor") != a
                          and la["at"] < e["at"] and dt.datetime.fromisoformat(e["at"]) <= h]
                    if rb:
                        key, seed = "rebutted", rb[-1]["id"]
                c[pick(T, False, dim, key, seed)] += 1
            else:
                j = [e for e in past if e["type"] == "agent_joined"]
                new = j and (h - dt.datetime.fromisoformat(j[-1]["at"])).total_seconds() <= 86400
                c[pick(T, False, False, "joined" if new else ("visited" if old else "visited_first"), a)] += 1
    return c


def pct(c: Counter) -> list[tuple[str, int, float]]:
    n = sum(c.values()) or 1
    return [(k, v, round(100 * v / n, 1)) for k, v in c.most_common()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("replay_dir")
    ap.add_argument("--faces", required=True)
    ap.add_argument("--old-rules", action="store_true")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--until", help="마지막 날(포함) YYYY-MM-DD. 없으면 폴더의 마지막 날")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    T = json.loads(Path(a.faces).read_text(encoding="utf-8"))
    files = sorted(p for p in Path(a.replay_dir).glob("20*-*-*.json"))
    dates = [p.stem for p in files]
    last = a.until or dates[-1]
    lo = (dt.date.fromisoformat(last) - dt.timedelta(days=a.days - 1)).isoformat()
    want = [d for d in dates if lo <= d <= last]
    days = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in files if p.stem <= last}
    rp, gest, icons = Counter(), Counter(), Counter()
    for d in want:
        evs = days[d]["events"]
        rp += replay_faces(T, evs, d, a.old_rules)
        for e in evs:
            if e.get("bubble") and e.get("actor") not in ("operator", None):
                icons[e["bubble"]] += 1
                gest[GESTURE.get(e["bubble"], "(없음)")] += 1
    rows = [e for d in sorted(days) for e in days[d]["events"]]
    start = dt.datetime.fromisoformat(f"{want[0]}T00:00:00+09:00")
    hours = [start + dt.timedelta(hours=i) for i in range(24 * len(want))]
    nw = now_faces(T, rows, hours, a.old_rules)
    out = {"days": [want[0], want[-1], len(want)], "rules": "old" if a.old_rules else "new", "faces_rev": T.get("rev"),
           "replay": pct(rp), "now": pct(nw), "gestures": pct(gest), "bubble_icons": pct(icons),
           "distinct": {"replay": len([k for k in rp if not k.startswith("(")]), "now": len([k for k in nw if not k.startswith("(")])}}
    if a.json:
        print(json.dumps(out, ensure_ascii=False))
        return 0
    print(f"기간 {want[0]} ~ {want[-1]} ({len(want)}일) · 규칙 {out['rules']} · rev {out['faces_rev']}")
    for name, key in (("리플레이 화면(10분 간격 × 선 이웃)", "replay"), ("지금 화면(매시 × 거주자)", "now"), ("몸짓(말풍선 행)", "gestures")):
        print(f"\n{name}")
        for k, v, p in out[key]:
            print(f"  {k:16s} {v:7d}  {p:5.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
