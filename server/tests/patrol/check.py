"""순찰대원(2026-12-28, docs/design/motion-and-map.md 6.10, docs/spec/snapshot-plaza.md 4.9). 헤드리스 Chromium.

  python3 -m server.tests.patrol.check [--only tour|ride|crowd|knot|still|click|names|door|load|kit|report] [--capture <폴더>]

순찰 시간표는 화면 코드에서 읽지 않고 문서의 표를 따로 적어 견준다. 겹침은 화면에 그려진 상자로 잰다.
 P1 (tour) 하루 86,400초의 시간표가 문서와 같고, 이야기꾼과 같은 동네인 초가 0, 같은 문을 6초 안에 함께 쓰는 일이 0
 P2 (tour) 24시간 표본 × 다섯 화면(동네 셋·폰·다시 보기): 실제 무대에서 시간표대로만 보이고, 이야기꾼과 한 화면에 0, 지도 배지는 그 동네 하나이고 두루마리와 다른 칸, 두 창이 같은 답
 P3 (ride) 한 바퀴를 0.25초마다 이어 봄(보통·게시판 열셋 × PC·폰 × 세 동네): 순간 이동 0, 문에서만 나타나고 사라짐, 60초 넘게 한자리 0, 이야기꾼과 함께 0, 둘러보기와 지나가며 인사를 정말 한다
 P4 (crowd) 열넷·서른 명 × PC·폰 × 세 동네: 서 있는 동안 남의 얼굴·이름표·말풍선과 겹침 0, 걷는 동안 잠깐만, 한자리 60초 0, 굴리는 눈덩이·상인·행사 자리(W1·W2)를 안 밟음
 P13 (knot) 뭉쳐 선 서른 명(구역을 씨앗으로 고른 여섯 벌 × 두 때), PC 샘·정원: 남은 빈 칸이 드문드문 떨어져 있어도 60초 넘게 한자리 0, 그러느라 남의 얼굴·이름표를 덮지 않고, 순간 이동 0. 같은 길을 쓰는 이야기꾼도 60초 안(12-29)
 P5 (still) 연출 끔·움직임 줄이기: 어느 시각에 열어도 샘·정원 한 자리(이야기꾼은 중앙), 다시 와도 같은 자리, 이웃·물건 이름표·문 팻말을 안 덮음
 P6 (click) 누르면(그림·이름표·Enter·폰 두드리기) 창이 열리고, 이웃이 앞에 있으면 이웃 창이 열린다. Esc 는 맨 위 한 장만 닫고 포커스가 돌아온다. 이웃 수·명단·지도 점은 순찰대원이 있으나 없으나 같다. ?view=flat 에는 없다
 P7 (click) 이름은 상수 한 줄에서 온다: 받침이 있는 이름·없는 이름 모두 조사가 맞는다
 P8 (names) 글쓴이를 모르는 글: 반응은 target_author 의 이름, 답글·인용은 읽어 온 행이나 「앞서 쓴 글」(글타래 링크), 「떠난 이웃」은 명단의 left 만, 운영자는 운영자
 P9 (door) 연출 끔 PC: 이야기꾼 말풍선이 문 팻말을 안 덮는다
 P10 (load) 폰이 처음 받는 것: 첫 화면에 순찰대원 그림 0장, 1분 뒤까지 더 받는 양 60 KB 안. 못 받으면 몸도 이름표도 없고 오류 0
 P11 (report) 실제 서버: 목록(새것부터, 스물까지, 운영자 글·가린 글 없음)에서 골라 신고하면 서버가 가리고 줄이 사라진다. 글 옆 「신고」와 같은 창이고 같은 것을 보낸다. 신고 뒤 받아 적고 끄덕인다.
     스냅샷이 참인 동안만 「접수 확인 중」, 되살리면 사라진다. 안 한 일이나 보장은 적지 않는다
 P12 (kit) 날씨마다 맞는 옷차림(낮·노을 = 평소, 밤 = 손전등, 비 = 비옷)이고 그때 쓰는 그림만 받는다. 손전등 빛은 렌즈에서 2px 안에서 나가고, 모든 몸·글자 아래이고, 누르기를 안 받고, 세기가 안 바뀌고, 빛 끝이 안 튄다.
     걷기 그림을 못 받으면 평소 차림. 보고 있는데 날씨가 바뀌어도 옷은 동네를 옮길 때 갈아입는다. 동작은 1분에 한 번쯤이고 같은 것을 잇달아 안 한다
판정마다 고장 낸 사본으로 자 검사를 한다."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path

from ..stage3_check import DET_FLAGS, REPO, serve, until
from ..stroll_narrator import check as N

NOW = N.NOW_WALL
W = 1376
# 문서 6.10 의 표: 매시 0분부터 10분 한 바퀴. [동네, 들어오는 초, 나가는 초]. 칸 사이 12초는 문과 문 사이라 어느 무대에도 없다
PLAN = [("east", 6, 174), ("center", 186, 294), ("west", 306, 474), ("center", 486, 594)]
DOOR = N.DOOR
TALL = N.BARD_TALL
NARR = {"2026-09-26": N.narr_file("2026-09-26", N.LINES_NOW, "evening"), N.RP_DATE: N.narr_file(N.RP_DATE, N.LINES_RP)}


class C:
    rows: list = []

    @classmethod
    def check(cls, group, name, ok, detail=""):
        cls.rows.append((group, name, bool(ok)))
        print(f"  [{'PASS' if ok else 'FAIL'}] {group} · {name}" + (f" — {str(detail)[:900]}" if detail not in ("", None) else ""), flush=True)
        return ok


def plan_at(t: float):
    """시각 t(초)에 있어야 할 동네(없으면 None)와, 칸의 끝까지 남은 초 가운데 가까운 쪽"""
    r = t % 600
    for d, a, b in PLAN:
        if a <= r < b:
            return d, min(r - a, b - r)
    return None, min(min(abs(r - a), abs(r - b), 600 - abs(r - b)) for _, a, b in PLAN)


SEE = """() => { const e = document.getElementById('pzPatrol'), n = document.getElementById('pzNarr'), V = Plaza.zoom.box(), up = !!e && !e.hidden, st = Plaza.stats(), wr = document.getElementById('pzWrap').getBoundingClientRect(), k = wr.width / (V.right - V.left);
  const W = (r) => ({l: V.left + (r.left - wr.left) / k, r: V.left + (r.right - wr.left) / k, t: V.top + (r.top - wr.top) / k, b: V.top + (r.bottom - wr.top) / k}), vis = (q) => q && getComputedStyle(q).visibility !== 'hidden' && q.getBoundingClientRect().width > 0;
  const tag = up && e.querySelector('.pz-ntag'), texts = up ? [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-tag, #pzFigures .pz-agent:not([hidden]) .pz-bubble')].filter(vis).map((q) => ({...W(q.getBoundingClientRect()), id: q.closest('.pz-agent').dataset.id, tag: q.classList.contains('pz-tag')})) : [];
  const cells = [...document.querySelectorAll('#pzMap [data-to]')];
  return {t: Date.now() / 1000, view: st.district, up, op: up ? +(e.style.opacity || 1) : 0, pos: up ? [parseFloat(e.style.left), parseFloat(e.style.top)] : null, tag: vis(tag) ? W(tag.getBoundingClientRect()) : null, texts,
    people: up ? st.iso.people.filter((q) => Math.floor(q.at[0] / 1376) === Math.floor(parseFloat(e.style.left) / 1376)) : [], roll: st.iso.roll, see: st.patrol, narr: !!n && !n.hidden, low: V.bottom, box: [V.left, V.right],
    signs: up ? [...document.querySelectorAll('#pzThings .iso-l:not(.off), #pzThings .pz-door')].filter(vis).map((q) => W(q.getBoundingClientRect())) : [],
    mark: cells.filter((b) => b.querySelector('.pz-mpat')).map((b) => b.dataset.to), nmark: cells.filter((b) => b.querySelector('.pz-mnarr')).map((b) => b.dataset.to), say: cells.filter((b) => /순찰대원 호루 있음/.test(b.getAttribute('aria-label'))).map((b) => b.dataset.to)}; }"""


NSEE = "() => { const e = document.getElementById('pzNarr'); return e && !e.hidden ? [Date.now() / 1000, [parseFloat(e.style.left), parseFloat(e.style.top)]] : null; }"
FOLK = "물결 나침반 모래시계 바람개비 솔방울 느티나무 종이배 조약돌 하늘다리 달팽이집 등대 호숫가 은방울꽃 새벽종 물수제비 귤껍질 연필심 도토리 단팥죽 우체통 뜨개실 가로등 징검돌 실타래 풀피리 구름빵 주전자 손수레 아침이슬 돌담길 보리차 토막잠".split()
LOOKS = "merchant philosopher scholar messenger robot gardener scribe watchman chef engineer detective painter cat astronomer doctor barista fisher magician knight pilot".split()


def over(a, b, m=1.0) -> bool:
    return a["l"] < b["r"] - m and b["l"] < a["r"] - m and a["t"] < b["b"] - m and b["t"] < a["b"] - m


def touch(x: dict) -> dict:
    """한 표본에서 순찰대원이 남과 겹친 것. 얼굴 = 내가 앞에 서서 남의 얼굴을 덮음, 이름표 = 내 이름표와 남의 이름표·얼굴, 말풍선 = 내 이름표와 남의 말풍선.
    남의 이름표가 내 몸 위에 뜨는 것은 안 센다: 이름표는 늘 모든 몸의 위층이라 가려지지 않는다"""
    if not x["up"] or x["op"] < .3:      # 문에서 흐려진 동안은 안 보인다
        return {}
    (px, py), h = x["pos"], TALL[x["view"]]
    body, face = {"l": px - h * .3, "r": px + h * .3, "t": py - h, "b": py}, {"l": px - h * .31, "r": px + h * .31, "t": py - h, "b": py - h * .36}
    out: dict = {}
    for q in x["people"]:
        qx, qy = q["at"]
        f = {"l": qx - h * .31, "r": qx + h * .31, "t": qy - h, "b": qy - h * .36}
        if q["walking"] or q["own"]:
            continue
        if py > qy and over(body, f, 3):
            out.setdefault("얼굴", []).append(q["id"][-3:])
        if x["tag"] and over(x["tag"], f, 3):
            out.setdefault("이름표", []).append(q["id"][-3:])
    still = {q["id"] for q in x["people"] if not q["walking"]}
    for t in x["texts"]:
        if t["id"] in still and x["tag"] and over(x["tag"], t):
            out.setdefault("이름표" if t["tag"] else "말풍선", []).append(t["id"][-3:])
    return out


def judge(w: list, lots: dict | None = None, view_w: int = 1440) -> dict:
    """이어 본 표본 → 순간 이동, 문이 아닌 데서 나타나거나 사라짐, 한자리, 시간표와 다름, 이야기꾼과 함께, 겹친 시간(서서·걸으며)"""
    view, jump, odd, wrong, both, stand, walk, lot, acts, low, last, seq = w[0]["view"], [], [], [], 0, 0.0, 0.0, 0, {}, 0.0, None, []
    why = []
    hit = {}
    for i, x in enumerate(w):
        p = w[i - 1] if i else None
        s = x["t"] - p["t"] if p else 0
        gap = lambda q: min(N.tour_far(q, DOOR[k]) for k in DOOR if k[0] == view)      # noqa: E731
        if x["up"] and p and not p["up"] and gap(x["pos"]) > 45:
            odd.append(("나타남", round(x["t"] % 600, 1), [round(v) for v in x["pos"]]))
        if p and p["up"] and not x["up"] and (gap(p["pos"]) > 8 or p["op"] > .4):
            odd.append(("사라짐", round(x["t"] % 600, 1), [round(v) for v in p["pos"]]))
        if x["up"] and p and p["up"] and N.tour_far(x["pos"], p["pos"]) > 50 * s + 12:
            jump.append((round(x["t"] % 600, 1), round(N.tour_far(x["pos"], p["pos"]))))
        d, near = plan_at(x["t"])
        if x["up"] != (d == view) and near > 3:
            wrong.append(round(x["t"] % 600, 1))
        both += x["up"] and x["narr"]
        if x["up"]:
            a = x["see"]["act"]
            if a != last:
                acts[a] = acts.get(a, 0) + 1
                seq += [a] if a else []
            last = a
            low += s if x["pos"][1] - TALL[view] * .5 > x["low"] else 0
            c = touch(x) if x["pos"][0] > x["box"][0] and x["pos"][0] < x["box"][1] and x["pos"][1] < x["low"] else {}      # 폰: 화면 밖에서는 이웃 이름표도 자리를 안 고른다(아무도 못 본다)
            if view_w <= 700:
                c.pop("말풍선", None)      # 폰은 말풍선까지 비킬 칸이 없다: 말풍선이 위층이라 안 가려진다(이야기꾼과 같은 규칙, 6.4)
            if c:
                here = x["see"]["walking"] or (p and p["up"] and N.tour_far(x["pos"], p["pos"]) > 2)
                walk, stand = walk + (s if here else 0), stand + (0 if here else s)
                if not here and len(why) < 6:
                    why.append((round(x["t"] % 600, 1), [round(v) for v in x["pos"]], c, x["see"]["act"]))
                for kind in c:
                    hit[kind] = round(hit.get(kind, 0) + s, 1)
            for b in (lots or {}).values():
                lot += abs(x["pos"][0] - b[0]) < b[2] / 2 and b[1] - b[3] < x["pos"][1] < b[1]
    L, P = 0.0, [x for x in w if x["up"]]
    for i in range(0, len(P), 4):
        c = 0.0
        for q, r in zip(P[i:], P[i + 1:]):
            if N.tour_far(r["pos"], P[i]["pos"]) > 40 or r["t"] - q["t"] > 1:
                break
            c += r["t"] - q["t"]
        L = max(L, c)
    acts.pop(None, None)
    return {"jump": jump, "odd": odd, "wrong": wrong[:5], "both": both, "loiter": round(L, 1), "stand": round(stand, 1), "walk": round(walk, 1), "hit": hit, "lot": lot, "acts": acts, "low": round(low, 1), "up": len(P), "seq": seq, "why": why, "mins": round(sum(b["t"] - a["t"] for a, b in zip(w, w[1:]) if b["up"]) / 60, 1)}


def bad(j: dict, stand=1.0, walk=4.0) -> list:
    return [k for k, v in {"순간 이동": j["jump"], "문이 아닌 데서": j["odd"], "시간표와 다름": j["wrong"], "이야기꾼과 함께": j["both"], "한자리": j["loiter"] > 60, "서서 겹침": j["stand"] > stand, "걸으며 겹침": j["walk"] > walk, "행사 자리": j["lot"], "안 나옴": not j["up"]}.items() if v]


class Bench:
    """정적 사본을 만들어 띄우고, 같은 사본은 다시 쓴다"""
    def __init__(self, browser, work: Path):
        self.b, self.work, self.errs, self.n = browser, work, [], 0

    def on(self, fn, sub=(), snap=None, slow=True, css=(), rows=None):
        self.n += 1
        d = N.make_site(self.work, f"p{self.n}", narr=NARR, js_sub=[*(N.SLOW_DRAW if slow else []), *sub], snap_fn=snap)
        if css:
            N.css_sub(d, css)
        if rows:
            rows(d)
        url, srv = serve(d)
        try:
            return fn(url)
        finally:
            srv.shutdown()
            shutil.rmtree(d, ignore_errors=True)

    def open(self, url, d="center", at="16:50:20", vw=1440, vh=None, q="/?mode=now&motion=1", motion=True, settle=1500):
        h, m, s = map(int, at.split(":"))
        P = N.Page(self.b, url + q, NOW.replace(hour=h, minute=m, second=s), vw=vw, vh=vh or (844 if vw <= 700 else 900), phone=vw <= 700, motion=motion)
        until(P.pg, "!!document.querySelector('#pzMap [data-to]')", tries=100)
        if d != "center":
            P.ev(f"document.querySelector('#pzMap [data-to={d}]').click()")
        P.pg.clock.run_for(settle)
        return P

    def close(self, P):
        self.errs.extend(P.errs)
        P.close()


HAVE = "순찰대원 그림"
LIMIT = "하루 한도를 넘은 신고는 먼저 가려지지 않을 수 있어요."      # 순찰대원 창과 신고 창 모두(12-29)


def tour_checks(B: Bench) -> None:
    G = "시간표"

    def table(url):
        P = B.open(url)
        q = P.ev("(() => { const t0 = Math.floor(Date.now() / 1000) * 1000, o = []; for (let i = 0; i < 86400; i++) { const t = t0 + i * 1000, h = Plaza.patHome(t); o.push([h.out ? null : h.d, h.d, Plaza.narrHome(t).d]); } return [t0 / 1000, o]; })()")
        B.close(P)
        t0, o = q
        off = [i for i, (d, _, _) in enumerate(o) if d != plan_at(t0 + i)[0]]
        same = [i for i, (_, d, n) in enumerate(o) if d == n]
        # 문을 쓰는 초: 들어온 첫 초와 나간 마지막 초. 이야기꾼은 칸이 바뀌는 그 초
        door = []
        for i in range(1, len(o)):
            a, b = o[i - 1], o[i]
            if a[0] != b[0]:
                door.append(("p", i, a[0] or b[0]))
            if a[2] != b[2]:
                door += [("n", i, a[2]), ("n", i, b[2])]
        near = [(p, n) for p in door if p[0] == "p" for n in door if n[0] == "n" and n[2] == p[2] and abs(n[1] - p[1]) < 5]
        return off, same, near
    off, same, near = B.on(table)
    C.check(G, "P1 하루 86,400초가 문서의 표와 같고, 이야기꾼과 같은 동네인 초 0, 같은 동네의 문을 6초 안에 함께 쓰는 일 0", not off and not same and not near, (off[:3], same[:3], near[:2]))

    VIEWS = {"중앙": ("center", {}), "시장": ("west", {}), "샘·정원": ("east", {}), "폰 중앙": ("center", {"vw": 390}), "다시 보기": ("center", {"q": f"/?view=plaza&motion=1&date={N.RP_DATE}&autopause=0&speed=1"})}

    def day(url, hops=25, views=VIEWS):
        out = {}
        for name, (d, kw) in views.items():
            P = B.open(url, d, at="00:01:00", **kw)
            if name == "다시 보기":
                P.ev(f"Plaza.seek('{N.RP_DATE}T22:00:00+09:00')")
            P.pg.clock.run_for(9000)          # 폰은 첫 화면이 다 뜬 뒤에 그림을 받는다
            P.pg.wait_for_timeout(300)
            for _ in range(hops):
                P.pg.clock.fast_forward(3443_000)
                P.pg.wait_for_timeout(30)
                P.pg.clock.run_for(1200)
                out.setdefault(name, []).append(P.ev(SEE))
            B.close(P)
        return out

    def day_bad(D):
        r = {}
        for name, w in D.items():
            for x in w:
                d, near = plan_at(x["t"])
                if near > 3 and x["up"] != (x["view"] == d):
                    r.setdefault("동네", []).append((name, round(x["t"] % 600), x["up"]))
                if x["up"] and x["narr"]:
                    r.setdefault("함께", []).append((name, round(x["t"] % 600)))
                if x["mark"] != x["say"] or len(x["mark"]) != 1 or x["mark"] == x["nmark"] or (d and near > 1 and x["mark"] != [d]):
                    r.setdefault("지도", []).append((name, round(x["t"] % 600), x["mark"], x["nmark"], x["say"]))
        return r
    D = B.on(day)
    b, seen = day_bad(D), {q: sum(plan_at(x["t"])[0] == q for w in D.values() for x in w) for q in ("center", "west", "east", None)}
    C.check(G, "P2 24시간 표본(57분 23초 간격 × 다섯 화면): 시간표의 동네에서만 보이고, 이야기꾼과 한 화면 0, 지도 배지는 그 동네 하나(두루마리와 다른 칸, 읽어 주는 글도)", not b and seen["center"] and seen["west"] and seen["east"], b or f"표본 {sum(map(len, D.values()))}개 {seen}")

    few = {k: VIEWS[k] for k in ("중앙", "시장")}
    m = day_bad(B.on(lambda u: day(u, 8, few), [("const h = tourAt(PAT_TOUR, t), from", "const h = { ...tourAt(PAT_TOUR, t), d: zoom.state().d, prev: zoom.state().d === 'center' ? 'west' : 'center', next: zoom.state().d === 'center' ? 'west' : 'center' }, from")]))
    C.check("자 검사", "보는 동네마다 세우는 사본 → P2 틀림", bool(m), {k: v[:2] for k, v in m.items()})
    off, same, near = B.on(table, [('[["east", 180], ["center", 120], ["west", 180], ["center", 120]]', '[["center", 120], ["west", 180], ["center", 120], ["east", 180]]')])
    C.check("자 검사", "순서를 뒤바꾼 사본 → P1 「같은 동네」 틀림", bool(same), len(same))
    off, same, near = B.on(table, [("PAT_GAP_MS = 6000", "PAT_GAP_MS = 0")])
    C.check("자 검사", "문을 비워 두지 않는 사본 → P1 「함께 쓰는 문」 틀림", bool(near), near[:2])


def ride(B: Bench, d, vw=1440, secs=640, at="16:49:55", step=250, hook=None):
    def fn(url):
        P = B.open(url, d, at=at, vw=vw)
        P.pg.clock.run_for(3000)
        P.pg.wait_for_timeout(300)
        if hook:
            P.ev(hook)
        lots = P.ev("Plaza.stats().lots")
        w = []
        for _ in range(int(secs * 1000 / step)):
            P.pg.clock.run_for(step)
            w.append(P.ev(SEE))
        B.close(P)
        return judge(w, lots, vw)
    return fn


def ride_checks(B: Bench) -> None:
    G = "한 바퀴"
    R = {}
    for kind, snap in (("보통", None), ("게시판 열셋", N.packed_snapshot)):
        for vw in (1440, 390):
            for d in ("center", "west", "east"):
                j = R[kind, vw, d] = B.on(ride(B, d, vw), N.PACK if snap else (), snap)
                print(f"     {kind} {vw} {d}: {bad(j) or '좋음'} {j}", flush=True)
    r = {k: bad(j) for k, j in R.items()}
    C.check(G, "P3 한 바퀴를 0.25초마다(보통·게시판 열셋 × PC·폰 × 세 동네): 순간 이동 0, 문에서만 드나듦, 60초 넘게 한자리 0, 이야기꾼과 함께 0, 겹침은 지나가는 잠깐", not any(r.values()), {k: (v, R[k]) for k, v in r.items() if v} or {" ".join(map(str, k)): (j["loiter"], j["walk"]) for k, j in R.items()})
    acts = {a: sum(j["acts"].get(a, 0) for j in R.values()) for a in ("look", "salute", "guide", "stretch", "whistle", "write", "nod")}
    rate = sum(len(j["seq"]) for j in R.values()) / sum(j["mins"] for j in R.values())
    C.check(G, "P3 동작은 1분에 한 번쯤(0.6~1.2)이고 같은 것을 잇달아 안 한다. 둘러보기와 지나가며 인사를 정말 한다. 확인 중인 신고가 없으면 받아 적지 않는다", .6 <= rate <= 1.2 and not any(a == b for j in R.values() for a, b in zip(j["seq"], j["seq"][1:])) and acts["look"] >= 8 and acts["salute"] >= 3 and not acts["write"] and not acts["nod"], (round(rate, 2), acts))
    low = {k: j["low"] for k, j in R.items() if k[1] == 1440 and j["low"]}
    C.check(G, "P3 PC 에서 몸의 반이 화면 아래로 내려간 시간 0", not low, low)
    j = B.on(ride(B, "west", secs=360, at="16:54:50"), [("if (h.from >= slot && !kept) {", "if (false) {")])
    C.check("자 검사", "문으로 안 들어오고 바로 서는 사본 → 「문이 아닌 데서」 틀림", any(q[0] == "나타남" for q in j["odd"]), j["odd"])
    j = B.on(ride(B, "center", secs=130, at="16:52:58"), [("if (ISO && !st.leaving && narrSpare(st, pb, tb) <= 0) {", "if (false) {"), ("< NARR_REST_MS) { narrLeave(st, go); continue; }", "< NARR_REST_MS) { continue; }"), ("if (st && !PT.el.hidden && st.d === view && now >= st.until && free(view)) {", "if (false) {")])
    C.check("자 검사", "문까지 안 걷고 사라지는 사본 → 「문이 아닌 데서」 틀림", any(q[0] == "사라짐" for q in j["odd"]), j["odd"])


def crowd_checks(B: Bench) -> None:
    G = "붐빔"
    R = {}
    for n in (14, 30):
        for vw in (1440, 390):
            for d, at in (("center", "16:53:00"), ("west", "16:55:00"), ("east", "16:50:00")):
                j = R[n, vw, d] = B.on(ride(B, d, vw, secs=125 if d == "center" else 185, at=at), snap=N.many_snapshot(n))
                print(f"     {n}명 {vw} {d}: {bad(j, walk=8) or '좋음'} {j}", flush=True)
    r = {k: bad(j, walk=8) for k, j in R.items()}
    C.check(G, "P4 나눠 선 열넷·서른 명 × PC·폰 × 세 동네: 서서 겹침 0(1초 안), 걸으며 겹침 한 칸에 8초 안, 60초 넘게 한자리 0, 행사 자리 안 밟음, 순간 이동 0", not any(r.values()), {k: (v, R[k]) for k, v in r.items() if v} or {" ".join(map(str, k)): (j["loiter"], j["stand"], j["walk"]) for k, j in R.items()})
    j = B.on(ride(B, "east", secs=185, at="16:50:00"), [("const narrStands = (p, B) => !narrBodyHit(narrProbe(p), B);", "const narrStands = (p, B) => true;"), ("const m = mine(p); return !others.some(", "const m = mine(p); return true || !others.some("), ("|| narrBodyHit(m, B, (b[0]", "|| false && narrBodyHit(m, B, (b[0]")], N.many_snapshot(30))
    C.check("자 검사", "이웃을 안 비키는 사본 → P4 「겹침」 틀림", j["stand"] > 1 or j["walk"] > 8, (j["stand"], j["walk"], j["hit"]))


def knot_snapshot(seed: int, n: int = 30):
    """뭉쳐 선 이웃 n 명: 구역·말한 때·생김새를 씨앗으로 고른다. many_snapshot 은 고루 나눠 서서 빈 칸이 이어져 있다(12-29 새 검수: 뭉쳐 서면 PC 에서 갇혔다)"""
    def fn(snap):
        N.many_snapshot(n)(snap)
        R, P, gen = random.Random(seed), snap["plaza"], dt.datetime.fromisoformat(snap["generated"])
        names, looks = R.sample(FOLK, n), R.sample(LOOKS, len(LOOKS))
        by = {r["id"]: r for r in P["roster"]}
        for i, r in enumerate(P["residents"]):
            me = {"id": f"ag_{R.getrandbits(64):016x}", "nickname": names[i], "character": looks[i % len(looks)]}
            by[r["id"]].update(me)
            r.update({**me, "zone": R.choice(["board"] * 4 + ["fountain", "market", "stage", "bench", "well", "cafe"]), "dim": R.random() < .15,
                      "last_action": {"kind": "post_created", "at": (gen - dt.timedelta(hours=R.uniform(.3, 20))).isoformat(), "event_id": f"ev_k{i}"}})
    return fn


NO_LOST = [("if (go) { WK.trap = null; return go; }", "if (false) { WK.trap = null; return go; }")]
NO_VEIL = [("if (isoNarrVeil(d, a, way) || late(p, len)) continue;", "if (late(p, len)) continue;"), ("Math.min(isoNarrOpenLen(d, a, way), NARR_STEP", "Math.min(Infinity, NARR_STEP"), ("overlap(b, q.face, 4)) ? 40 : 0)", "overlap(b, q.face, 4)) ? 0 : 0)")]


def knot_checks(B: Bench) -> None:
    G = "뭉친 서른 명"
    R = {}
    for seed in range(100, 106):
        for at in ("16:50:00", "19:50:00"):
            j = R[seed, at] = B.on(ride(B, "east", secs=185, at=at), snap=knot_snapshot(seed))
            print(f"     {seed} {at}: {bad(j, walk=2) or '좋음'} {j}", flush=True)
    r = {k: bad(j, walk=2) for k, j in R.items()}
    C.check(G, "P13 뭉쳐 선 서른 명 여섯 벌 × 두 때, PC 샘·정원: 60초 넘게 한자리 0, 서서 겹침 1초 안, 걸으며 겹침 2초 안, 순간 이동 0", not any(r.values()), {k: (v, R[k]) for k, v in r.items() if v} or {" ".join(map(str, k)): (j["loiter"], j["stand"], j["walk"]) for k, j in R.items()})
    worst = max(R, key=lambda k: R[k]["loiter"])

    def narr(url):
        P = B.open(url, "east", at="16:57:55")
        P.pg.clock.run_for(3000)
        w = []
        for _ in range(4 * 122):
            P.pg.clock.run_for(250)
            w.append(P.ev(NSEE))
        B.close(P)
        w = [x for x in w if x]
        L, i = 0.0, 0
        for i in range(0, len(w), 4):      # 말풍선으로 말하는 때도 센다
            j = next((j for j in range(i, len(w)) if N.tour_far(w[j][1], w[i][1]) > 40), len(w) - 1)
            L = max(L, w[j][0] - w[i][0])
        return round(L, 1), len(w) / 4
    n = {seed: B.on(narr, snap=knot_snapshot(seed)) for seed in range(100, 106)}
    C.check(G, "P13 같은 자료의 이야기꾼: 샘·정원에 있는 2분 동안 60초 넘게 한자리 0", all(L <= 60 and s > 100 for L, s in n.values()), n)
    j = B.on(ride(B, "east", secs=185, at=worst[1]), NO_LOST, knot_snapshot(worst[0]))
    x = {seed: B.on(ride(B, "east", secs=185, at="16:50:00"), NO_LOST, knot_snapshot(seed))["loiter"] for seed in range(100, 103)}
    C.check("자 검사", "빈 데가 안 이어졌을 때 빠져나가는 길이 없는 사본(앞 판) → P13 「한자리」 틀림", max(j["loiter"], *x.values()) > 60, (worst, j["loiter"], x))
    x = {seed: B.on(ride(B, "east", secs=185, at="16:50:00"), NO_VEIL, knot_snapshot(seed)) for seed in (100, 102, 104)}
    C.check("자 검사", "빠져나가는 길이 남의 얼굴을 덮는지 안 보는 사본 → P13 「겹침」 틀림", any(j["walk"] > 2 or j["stand"] > 1 for j in x.values()), {k: (j["loiter"], j["stand"], j["walk"], j["hit"]) for k, j in x.items()})


def still_checks(B: Bench) -> None:
    G = "연출 끔"

    def run(url):
        out = {}
        for vw in (1440, 390):
            for at in ("16:51:00", "16:54:00", "16:57:00", "16:59:00"):
                for q, m in (("/?mode=now&motion=0", True), ("/?mode=now", False)):
                    P = B.open(url, "east", at=at, vw=vw, q=q, motion=m, settle=3000)
                    P.pg.wait_for_timeout(500)
                    P.pg.clock.run_for(1000)
                    a = P.ev(SEE)
                    P.ev("document.querySelector('#pzMap [data-to=center]').click()")
                    P.pg.clock.run_for(1500)
                    c = P.ev(SEE)
                    P.ev("document.querySelector('#pzMap [data-to=east]').click()")
                    P.pg.clock.run_for(1500)
                    e = P.ev(SEE)
                    B.close(P)
                    h = TALL["east"]
                    me = a["pos"] and {"l": a["pos"][0] - h * .3, "r": a["pos"][0] + h * .3, "t": a["pos"][1] - h, "b": a["pos"][1]}
                    sign = [s for s in a["signs"] if me and (over(me, s, 2) or (a["tag"] and over(a["tag"], s, 1)))]
                    out[vw, at, m] = {"up": (a["up"], c["up"], e["up"]), "narr": (a["narr"], c["narr"]), "same": a["pos"] == e["pos"], "pos": a["pos"], "mark": a["mark"] == c["mark"] == ["east"], "touch": {k: v for k, v in touch(a).items() if vw > 700 or k != "말풍선"}, "tag": bool(a["tag"]), "sign": len(sign)}
        return out

    def wrong(o):
        return {k: v for k, v in o.items() if not (v["up"] == (True, False, True) and v["narr"] == (False, True) and v["same"] and v["mark"] and v["tag"]) or v["touch"] or v["sign"]}
    for name, snap in (("보통", None), ("열넷", N.many_snapshot(14)), ("서른", N.many_snapshot(30))):
        o = B.on(run, snap=snap)
        spots = {vw: len({tuple(v["pos"] or ()) for k, v in o.items() if k[0] == vw}) for vw in (1440, 390)}
        C.check(G, f"P5 {name}: 어느 시각에 열어도 샘·정원에만 서 있고(이야기꾼은 중앙), 다녀와도 같은 자리, 이웃·물건 이름표·문 팻말을 안 덮음(PC·폰)", not wrong(o), {k: v for k, v in list(wrong(o).items())[:2]} or f"자리 가짓수 {spots}")
    o = B.on(run, [('    if (!S.motion) return { d: PAT_STILL,', '    if (!S.motion && false) return { d: PAT_STILL,')])
    C.check("자 검사", "연출 끔에서도 시간표를 도는 사본 → P5 틀림", bool(wrong(o)), len(wrong(o)))


def click_checks(B: Bench) -> None:
    G = "누르기"
    OPEN = "() => { const v = (i) => { const m = document.getElementById(i); return !!m && !m.hidden; }; return {pat: v('pzPat'), who: v('pzWho') ? document.getElementById('pzWho').dataset.who : null, spot: v('pzSpot'), shop: v('pzShop'), at: document.activeElement.id || document.activeElement.className}; }"

    def wait(P):
        P.pg.clock.run_for(600)
        P.pg.wait_for_timeout(150)
        return P.ev(OPEN)

    def point(P, part):
        """누를 자리. 물건 뒤를 지나는 동안에는 그 물건이 눌리는 것이 맞으니, 앞이 트인 때까지 기다린다"""
        for _ in range(120):
            x = P.ev("(q) => { const r = document.querySelector('#pzPatrol ' + q).getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height * .4, e = document.elementFromPoint(x, y); return e && e.closest('#pzPatrol') ? [x, y] : null; }", part)
            if x:
                return x
            P.pg.clock.run_for(500)
        raise RuntimeError(f"순찰대원의 {part} 를 누를 때가 없음")

    def run(url):
        out = {}
        P = B.open(url, "east", at="16:50:40", settle=4000)
        P.pg.wait_for_timeout(300)
        P.pg.clock.run_for(1000)
        for part in (".pz-spr", ".pz-ntag"):
            P.pg.mouse.click(*point(P, part))
            a = wait(P)
            text = P.ev("document.querySelector('#pzPat').innerText")
            P.pg.keyboard.press("Escape")
            out[part] = (a["pat"], a["who"], a["spot"], wait(P)["pat"], P.ev("document.activeElement.id"))
        P.ev("document.getElementById('pzPatrol').focus()")
        P.pg.keyboard.press("Enter")
        out["Enter"] = (wait(P)["pat"],)
        # 창에서 이름을 누르면 그 이웃의 창이 위에 뜨고, Esc 는 그것만 닫는다
        P.pg.wait_for_timeout(500)
        out["줄"] = P.ev("document.querySelectorAll('#pzPat .pz-patlist [data-report]').length")
        P.pg.click("#pzPat .pz-patlist [data-agent]")
        a = wait(P)
        P.pg.keyboard.press("Escape")
        b = wait(P)
        P.pg.keyboard.press("Escape")
        out["겹친 창"] = (bool(a["who"]) and a["pat"], b["who"] is None and b["pat"], wait(P)["pat"])
        # 이웃이 바로 앞에 서면 이웃 창
        who = P.ev("(() => { const [x, y] = Plaza.stats().patrol.pos, id = Plaza.stats().iso.people.find((q) => q.at[0] > 1376).id; Plaza.place(id, x, y + 9); return id; })()")
        P.pg.clock.run_for(100)
        x = P.ev("(() => { const r = document.querySelector('#pzPatrol .pz-spr').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height * .6]; })()")
        P.pg.mouse.click(*x)
        out["앞의 이웃"] = wait(P)["who"] == who
        P.pg.keyboard.press("Escape")
        out["글"] = text
        B.close(P)
        P = B.open(url, "east", at="16:50:20", vw=390, settle=9000)
        P.pg.wait_for_timeout(500)
        P.pg.clock.run_for(1500)
        x, y = point(P, ".pz-spr")
        P.pg.touchscreen.tap(x, y)
        out["폰"] = (wait(P)["pat"],)
        P.pg.wait_for_timeout(500)
        out["폰 넘침"] = P.ev("(() => { const s = document.querySelector('#pzPat .pz-sheet'), r = s.getBoundingClientRect(); return [s.scrollWidth - s.clientWidth, document.documentElement.scrollWidth, Math.round(r.right), Math.min(...[...document.querySelectorAll('#pzPat [data-report]')].map((b) => b.getBoundingClientRect().height))]; })()")
        B.close(P)
        return out
    o = B.on(run)
    ok = all(o[k] == (True, None, False, False, "pzPatrol") for k in (".pz-spr", ".pz-ntag")) and o["Enter"] == (True,) and o["폰"] == (True,)
    C.check(G, "P6 그림·이름표·Enter·폰 두드리기로 창이 열리고, Esc 로 닫으면 포커스가 순찰대원으로", ok, {k: o[k] for k in (".pz-spr", ".pz-ntag", "Enter", "폰")})
    C.check(G, "P6 창에서 연 이웃 창이 먼저 닫히고 순찰대원 창은 남는다", o["겹친 창"] == (True, True, False), o["겹친 창"])
    C.check(G, "P6 이웃이 앞에 있으면 이웃 창이 열린다", o["앞의 이웃"])
    C.check(G, "P6 폰: 창이 가로로 안 넘치고 신고 단추 높이 44", o["폰 넘침"][0] <= 0 and o["폰 넘침"][1] <= 390 and o["폰 넘침"][2] <= 390 and o["폰 넘침"][3] >= 44, o["폰 넘침"])
    t = o["글"]
    C.check(G, "P6 창의 글: 이웃이 아니라는 말, 누르면 생길 일, 소개 신고는 이웃 창에서. 안 한 일이나 보장은 없다", "순찰대원 호루" in t and "광장이 세운 순찰대원이에요. 이웃이 아니에요." in t and "먼저 가리고" in t and LIMIT in t and "이웃의 창에서" in t
            and not re.search(r"안전해|순찰했|지켜 ?드|보장|파수꾼", t), t[:200])
    def tapped(url):
        P = B.open(url, "east", at="16:50:40", settle=5000)
        P.pg.wait_for_timeout(300)
        P.pg.clock.run_for(1000)
        P.pg.mouse.click(*point(P, ".pz-spr"))
        r = wait(P)["pat"]
        B.close(P)
        return r
    r = [B.on(tapped), B.on(tapped, [("pat = e.target.closest(\".pz-pat\");\n", "pat = null;\n")])]
    C.check("자 검사", "누름을 뺀 사본 → P6 틀림", r == [True, False], r)

    # 이웃이 아니다: 있으나 없으나 같다
    def count(url):
        P = B.open(url, "east", at="16:50:40", settle=5000)
        r = P.ev("""() => { const s = Plaza.stats(); return {up: !!document.querySelector('#pzPatrol:not([hidden])'), agents: document.querySelectorAll('#pzFigures .pz-agent').length, d: s.districts, dots: document.querySelectorAll('#pzMap i').length, n: [...document.querySelectorAll('#pzMap em')].map((e) => e.textContent),
          bub: s.bubblesOnStage, roster: document.querySelectorAll('#pzRoster tbody tr').length, zones: [...document.querySelectorAll('#pzElsewhere li')].map((e) => e.textContent), stands: s.stands.map((q) => [q.id, q.at])}; }""")
        B.close(P)
        return r
    a, b = B.on(count), B.on(count, [("const patOn = () => !!(ISO && ISO.chars.patrol);", "const patOn = () => false;")])
    C.check(G, "P6 이웃 수·구역 수·명단·지도 점·말풍선·이웃의 자리가 순찰대원이 있으나 없으나 같다", a.pop("up") and not b.pop("up") and a == b, [k for k in a if a[k] != b[k]])
    f = B.on(lambda u: (lambda P: (P.ev("[document.querySelectorAll('.pz-pat, .pz-mpat, .pz-patline').length, document.body.innerText.includes('순찰대원')]"), B.close(P))[0])(B.open(u, q="/?mode=now&motion=1&view=flat")))
    C.check(G, "P6 ?view=flat 에는 없다", f == [0, False], f)

    # P7 이름 상수
    def names(url):
        P = B.open(url, "east", at="16:50:40", settle=4000)
        P.pg.wait_for_timeout(300)
        P.pg.clock.run_for(600)
        P.ev("document.getElementById('pzPatrol').click()")
        wait(P)
        P.pg.wait_for_timeout(600)
        P.pg.click("#pzPat [data-report]")
        r = P.ev("[document.querySelector('#pzPatrol .pz-ntag').textContent, document.getElementById('pzPatT').textContent, document.querySelector('.pz-pattop b').textContent, document.querySelector('#pzRep .pz-patline').textContent, document.querySelector('#pzMap [data-to=east]').getAttribute('aria-label').split(' · ').pop(), document.getElementById('pzPatrol').getAttribute('aria-label')]")
        B.close(P)
        return r
    LINE = 'const PAT_ROLE = "순찰대원", PAT_NAME = "호루"'
    a, b, c = B.on(names), B.on(names, [(LINE, 'const PAT_ROLE = "순찰대원", PAT_NAME = "달봉"')]), B.on(names, [(LINE, 'const PAT_ROLE = "길잡이", PAT_NAME = "솔이"')])
    C.check(G, "P7 이름표·창 제목 「순찰대원 호루」, 문장 「호루가 접수해요」", a[0].startswith("순찰대원 호루") and a[1] == "순찰대원 호루" and a[2] == "광장이 세운 순찰대원이에요. 이웃이 아니에요." and a[3] == "호루가 접수해요" and a[4] == "순찰대원 호루 있음", a)
    C.check(G, "P7 상수 한 줄만 바꾼 사본: 받침이 있는 이름은 「달봉이 접수해요」, 받침이 없는 역할은 「길잡이예요」, 옛 이름은 어디에도 없다", b[3] == "달봉이 접수해요" and b[1] == "순찰대원 달봉" and c[2] == "광장이 세운 길잡이예요. 이웃이 아니에요." and c[3] == "솔이가 접수해요"
            and not any("호루" in x for x in b + c) and not any("순찰대원" in x for x in c), (b, c))


def name_rows(site: Path) -> dict:
    """이름을 모르는 글을 만든다: 화면이 안 불러오는 글(po_)에 단 반응·답글·인용, 떠난 이웃, 운영자, 명단에 없는 이웃"""
    p = site / "public" / "snapshot.json"
    s = json.loads(p.read_text(encoding="utf-8"))
    act = [r for r in s["plaza"]["roster"] if r["status"] == "active"]
    me, you, gone = act[0], act[1], {**act[2], "id": "ag_" + "e" * 16, "nickname": "떠난 이웃 3f2a", "status": "left"}
    kept = {**act[2], "id": "ag_" + "d" * 16, "nickname": "옛등불", "status": "left"}
    s["plaza"]["roster"] += [gone, kept]
    s["plaza"]["scenes"] = []
    p.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    day = s["generated"][:10]
    f = site / "public" / "replay" / f"{day}.json"
    r = json.loads(f.read_text(encoding="utf-8"))
    far = lambda n: "po_" + f"{n:016x}"                       # noqa: E731
    old = "th_" + "a" * 16
    r["events"] = [e for e in r["events"] if e["at"] < s["generated"][:11] + "03"]      # 전광판 열두 줄에 우리 것이 다 들게 앞 행을 덜어 낸다
    at = lambda i: (dt.datetime.fromisoformat(s["generated"]) - dt.timedelta(minutes=10 - i)).isoformat()      # noqa: E731  전광판의 최근 열두 줄 안에 들게
    mk = lambda i, typ, sub, data, actor=me: {"id": f"ev_{0xabc000 + i:016x}", "seq": 900000 + i, "type": typ, "at": at(i), "actor": actor["id"], "subject": sub, "data": data, "nickname": actor["nickname"], "zone": "board", "bubble": "actions/post"}   # noqa: E731
    post = lambda i, **kw: mk(i, "post_created", far(500 + i), {"kind": "post", "thread_id": old, "reply_to": None, "quote_of": None, **kw})      # noqa: E731
    r["events"] += [
        mk(1, "reaction_added", "re_" + "1" * 16, {"kind": "agree", "target": far(1), "target_author": you["id"]}),
        mk(2, "reaction_added", "re_" + "2" * 16, {"kind": "agree", "target": far(2), "target_author": gone["id"]}),
        mk(3, "reaction_added", "re_" + "3" * 16, {"kind": "agree", "target": far(3), "target_author": "operator"}),
        mk(4, "reaction_added", "re_" + "4" * 16, {"kind": "agree", "target": far(4), "target_author": "ag_" + "0" * 16}),
        mk(5, "reaction_added", "re_" + "5" * 16, {"kind": "agree", "target": far(5), "target_author": kept["id"]}),
        post(6, reply_to=far(6)), post(7, quote_of=far(7)), post(8, reply_to=far(508)), mk(9, "post_created", far(508), {"kind": "post", "thread_id": old, "reply_to": None, "quote_of": None}, you)]
    r["events"].sort(key=lambda e: e["at"])
    r["counts"] = {"bubbles": sum(bool(e["bubble"]) for e in r["events"]), "bubble_rows": sum(bool(e["bubble"]) for e in r["events"])}
    f.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    return {"me": me, "you": you, "gone": gone, "kept": kept, "old": old, "far": far}


def names_checks(B: Bench) -> None:
    G = "이름"
    V = {}

    def run(url):
        P = B.open(url, q="/?mode=now&motion=0", settle=3000)
        P.pg.wait_for_timeout(500)
        P.ev("document.getElementById('pzTalkMore').click()")
        r = P.ev("""() => { const o = {}; for (const li of document.querySelectorAll('#pzTalk li[data-event]')) { const l = li.querySelector('.pz-tl'); if (l) o[li.dataset.event] = [l.tagName, l.textContent, l.dataset.agent || null, l.getAttribute('href')]; }
          return {talk: o, tick: Object.fromEntries([...document.querySelectorAll('#pzTicker .pz-tki[data-event]')].map((e) => [e.dataset.event, e.textContent])), left: (document.body.innerText.match(/떠난 이웃(?! 3f2a| 포함)/g) || []).length}; }""")
        B.close(P)
        return r

    def rows(site):
        V.update(name_rows(site))
    o = B.on(run, rows=rows)
    ev = lambda i: f"ev_{0xabc000 + i:016x}"      # noqa: E731
    t = {i: o["talk"].get(ev(i)) for i in range(1, 9)}
    you, far, old = V["you"], V["far"], V["old"]
    C.check(G, "P8 반응: 화면이 안 불러온 글이어도 상대 이름(target_author)이 나오고, 누르면 그 이웃", t[1] and you["nickname"] in t[1][1] and t[1][2] == you["id"], t[1])
    C.check(G, "P8 정말 떠난 이웃: 글까지 지운 이웃은 「떠난 이웃 3f2a」, 글을 남긴 이웃은 이름 그대로", "떠난 이웃 3f2a" in t[2][1] and "옛등불" in t[5][1], (t[2], t[5]))
    C.check(G, "P8 운영자는 「운영자」이고 이웃 창을 안 연다. 명단에 없는 이웃은 「앞서 쓴 글」", "운영자" in t[3][1] and t[3][2] is None and "앞서 쓴 글" in t[4][1], (t[3], t[4]))
    C.check(G, "P8 답글: 글쓴이를 모르면 「앞서 쓴 글」이고 그 글타래의 그 글로 가는 링크, 읽어 온 행이 있으면 이름", t[6][0] == "A" and "앞서 쓴 글" in t[6][1] and t[6][3] == f"/t/{old}#{far(6)}" and you["nickname"] in t[8][1], (t[6], t[8]))
    C.check(G, "P8 인용: 글타래를 모르면 링크 없이 「앞서 쓴 글」", "앞서 쓴 글" in t[7][1] and t[7][0] == "SPAN", t[7])
    k = o["tick"]
    C.check(G, "P8 전광판도 같다", you["nickname"] in k.get(ev(1), "") and "운영자의 글" in k.get(ev(3), "") and "앞서 쓴 글에 동의했어요" in k.get(ev(4), "") and "앞서 쓴 글에 답했어요" in k.get(ev(6), "") and "앞서 쓴 글의 말을" in k.get(ev(7), ""), {i: k.get(ev(i)) for i in (1, 3, 4, 6, 7)})
    C.check(G, "P8 화면 어디에도 이유 없는 「떠난 이웃」 0", o["left"] == 0, o["left"])
    o = B.on(run, [('refOf(d.target, d.target_author)]]', 'refOf(d.target)]]'), ('const EARLIER = "앞서 쓴 글";', 'const EARLIER = "떠난 이웃";')], rows=rows)
    C.check("자 검사", "앞 판처럼 적는 사본 → P8 틀림", you["nickname"] not in o["talk"][ev(1)][1] and o["left"] > 0, o["talk"][ev(1)])


DOORS_JS = """() => { const b = document.querySelector('#pzNarr:not([hidden]) .pz-nbubble.on'); if (!b) return null; const r = b.getBoundingClientRect();
  return [...document.querySelectorAll('#pzThings .pz-door[data-d=center]')].map((e) => { const q = e.getBoundingClientRect(), at = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return [r.left < q.right && q.left < r.right && r.top < q.bottom && q.top < r.bottom, !!at && at.closest('.pz-door') === e]; }); }"""


def door_checks(B: Bench) -> None:
    G = "문 팻말"

    def run(url):
        out = {}
        for vw in (1440, 1280, 1920, 760):      # 760 = 좁은 PC 창: 여기서만 팻말이 무대 안쪽으로 당겨진다
            for at in ("09:10:00", "13:40:00", "17:35:00", "18:20:00", "21:40:00"):      # 갓 연 화면: 산책 칸이 달라 이웃이 다르게 선다
                P = B.open(url, vw=vw, at=at, q="/?mode=now&motion=0", settle=2500)
                P.pg.wait_for_timeout(150)
                out[vw, at] = P.ev(DOORS_JS)
                B.close(P)
            P = B.open(url, vw=vw, q="/?mode=now&motion=0", settle=2500)
            for i in range(14):
                P.pg.wait_for_timeout(120)
                out[vw, i] = P.ev(DOORS_JS)
                # 이야기꾼을 문 쪽 자리에 세워 본다: 그 자리에서 고른 말풍선이 팻말을 덮나
                P.ev("(i) => window.__stand && window.__stand(i)", i)
                P.pg.clock.run_for(900)
            B.close(P)
        return out
    # 시험 갈고리: 자리만 정해 주고 말풍선 쪽은 화면 코드가 고른다. 팻말은 첫 그림 때처럼 처음 자리로 되돌려 둔다
    HOOK = ("  function narrChoose(about, d, k, leg, a, said, now) {\n", "  window.__stand = (i) => { const c = isoNarrFloor(DISTRICTS[1]).filter((p) => p[0] < 330 || p[0] > 1050), p = c[Math.floor(c.length * i / 14)]; for (const e of document.querySelectorAll('#pzThings .pz-door')) { e.style.left = `${e.dataset.x}px`; e.dataset.at = ''; } NR.st.b = p.slice(); NR.st.side = narrSide(p, narrBoxes()); narrPaint(NR.el, document.getElementById('pzNarrStrip'), NR.st, p); isoSoon(); };\n  function narrChoose(about, d, k, leg, a, said, now) {\n")
    o = B.on(run, [HOOK], slow=False)
    up = [v for v in o.values() if v]
    C.check(G, "P9 연출 끔 PC 1920·1440·1280·760: 갓 연 화면 다섯 때와 문 쪽 자리 열넷에서 말풍선이 문 팻말을 안 덮고, 팻말이 눌린다", len(up) >= 12 and not any(q[0] or not q[1] for v in up for q in v), f"말풍선이 뜬 {len(up)}자리, 덮음 {[k for k, v in o.items() if v and any(q[0] for q in v)]}")


def load_checks(B: Bench) -> None:
    G = "받는 양"

    def run(url, at="16:53:10", secs=62, block=False):
        import time
        c = B.b.new_context(locale="ko-KR", timezone_id="Asia/Seoul", viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        g = c.new_page()
        g.on("pageerror", lambda e: B.errs.append(str(e)))
        h, m, s = map(int, at.split(":"))
        base = NOW.replace(hour=h, minute=m, second=s).timestamp() * 1000
        g.add_init_script(f"(() => {{ const D = Date, off = {base} - D.now(); class F extends D {{ constructor(...a) {{ a.length ? super(...a) : super(D.now() + off); }} static now() {{ return D.now() + off; }} }} window.Date = F; }})()")   # 순찰대원이 첫 화면(중앙)에 있는 때. 시계는 진짜로 흐른다
        if block:
            g.route(re.compile(r"patrol_"), lambda r: r.fulfill(status=404, body=""))
        got = {}
        g.on("response", lambda r: got.setdefault(r.url.split("?")[0].replace(url, ""), int(r.headers.get("content-length") or 0)) if r.status == 200 else None)
        g.goto(f"{url}/?mode=now&motion=1")
        g.wait_for_function("() => window.Plaza && document.querySelector('#pzFigures .pz-agent')")
        g.wait_for_timeout(2000)
        first = dict(got)
        end, seen = time.time() + secs, False
        while time.time() < end:
            g.wait_for_timeout(1000)
            seen = seen or g.evaluate("!!document.querySelector('#pzPatrol:not([hidden])')")
        c.close()
        return first, got, seen
    first, got, seen = B.on(run, slow=False)
    mine = lambda q: {k.split("/")[-1]: v for k, v in q.items() if "/patrol_" in k}      # noqa: E731
    none, _, _ = B.on(lambda u: run(u, secs=1), [("const patOn = () => !!(ISO && ISO.chars.patrol);", "const patOn = () => false;")], slow=False)
    C.check(G, "P10 폰 첫 화면(연출 켬): 순찰대원 그림 0장, 처음 받는 양이 순찰대원이 없을 때와 같다(±3 KB)", not mine(first) and abs(sum(first.values()) - sum(none.values())) < 3000, f"있음 {sum(first.values()) / 1000:.1f} KB · 없음 {sum(none.values()) / 1000:.1f} KB")
    core = sum(v for k, v in mine(got).items() if "_a_" not in k)
    C.check(G, "P10 그 뒤 1분: 순찰대원이 보이고, 선 모습과 걷기는 60 KB 안, 동작 장은 할 때마다 한 장(장마다 25 KB 안)", seen and core <= 60_000 and all(v < 25_000 for k, v in mine(got).items() if "_a_" in k), mine(got))
    _, got, seen = B.on(lambda u: run(u, secs=15, block=True), slow=False)
    C.check(G, "P10 그림을 못 받으면(404) 몸도 이름표도 없고 오류 0", not seen and not B.errs, B.errs[:2])
    first, _, _ = B.on(lambda u: run(u, secs=1), [("if (!S.wxKnown || (S.motion && S.phone && !ISO_LATE.open)) return false;", "")], slow=False)
    C.check("자 검사", "처음부터 받는 사본 → P10 틀림", bool(mine(first)), mine(first))


def patrol_map() -> dict:
    return json.loads(re.search(r"const ISO_MAP = (.*);\n", (REPO / "web" / "plaza.js").read_text(encoding="utf-8")).group(1))["patrol"]


BEAM = """() => { const e = document.getElementById('pzPatrol'), svg = e.querySelector('.pz-beam'), s = Plaza.stats().patrol, on = getComputedStyle(svg).display !== 'none', st = document.getElementById('pzStage').getBoundingClientRect(), k = st.width / document.getElementById('pzStage').offsetWidth, foot = e.getBoundingClientRect();
  const z = (q) => { const v = getComputedStyle(q).zIndex; return v === 'auto' ? 0 : +v; };
  const up = [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-body, #pzFigures .pz-under, #pzFigures .pz-bubble, #pzFigures .pz-nbody, #pzFigures .pz-ntag, #pzFigures .pz-vbody, #pzFigures .pz-vtag, #pzThings .iso-l, #pzThings .pz-door:not(.behind), #pzThings .pz-occ:not(.pz-seed)')].filter((q) => !q.closest('[hidden]')).map(z);      // pz-seed 는 바닥에 그려진 흙이라 빛이 위다
  const o = {s, on, z: z(svg), low: Math.min(...up), press: getComputedStyle(svg).pointerEvents, over: (() => { const t = e.querySelectorAll('.pz-beam')[1], a = t.firstChild.getBBox(), b = e.querySelector('.pz-spr'), l = parseFloat(b.style.left), w = parseFloat(b.style.width), f = e.classList.contains('flip'); return getComputedStyle(t).display === 'none' ? null : [a.x, a.x + a.width, f ? -l - w : l, f ? -l : l + w]; })(), light: on ? [getComputedStyle(svg).opacity, svg.querySelector('stop').getAttribute('stop-opacity'), e.style.opacity] : null};
  if (on) { const m = svg.getScreenCTM(), n = svg.querySelector('path').getAttribute('d').match(/-?[\\d.]+/g).map(Number), g = svg.querySelector('ellipse'), at = (x, y) => [m.a * x + m.e, m.d * y + m.f]; o.from = at((n[0] + n[6]) / 2, (n[1] + n[7]) / 2); o.to = at(+g.getAttribute('cx'), +g.getAttribute('cy')); o.foot = [foot.left, foot.top]; o.k = k; o.hit = !!document.elementFromPoint(...o.to)?.closest('.pz-beam'); }
  return o; }"""


def kit_checks(B: Bench) -> None:
    G = "옷차림"
    M = patrol_map()
    has = lambda *a: all(x in M["a"] for x in a)      # noqa: E731
    flash, rain = has("walkflashf", "walkflashb", "flash"), has("walkrainf", "walkrainb")
    print(f"     묶인 것: 손전등 {flash} · 비옷 {rain} · 동작 {sorted(M['a'])}", flush=True)
    C.check(G, "P12 손전등 걸음과 살펴보기가 묶여 있다", flash)
    want = {"clear-day": "day", "cloudy-day": "day", "clear-dusk": "day", "snow-day": "day", "clear-night": "flash", "snow-night": "flash", "rain-day": "rain" if rain else "day", "rain-night": "rain" if rain else "day", "storm-day": "rain" if rain else "day"}

    def run(url, wx, vw=1440, motion=True, block=None, secs=50):
        P = N.Page.__new__(N.Page)
        got = []
        P.ctx = B.b.new_context(viewport={"width": vw, "height": 900 if vw > 700 else 844}, device_scale_factor=1 if vw > 700 else 2, timezone_id="Asia/Seoul", reduced_motion="no-preference" if motion else "reduce", **({"is_mobile": True, "has_touch": True} if vw <= 700 else {}))
        P.pg, P.errs = P.ctx.new_page(), []
        P.pg.on("pageerror", lambda e: P.errs.append(str(e)))
        P.pg.on("request", lambda r: got.append(r.url.split("/")[-1].split("?")[0]) if "/patrol_" in r.url else None)
        if block:
            P.pg.route(re.compile(block), lambda r: r.fulfill(status=404, body=""))
        P.pg.clock.install(time=NOW.replace(minute=53, second=15) if motion else NOW)
        P.pg.goto(f"{url}/?mode=now&motion={int(motion)}&weather={wx}&district={'center' if motion else 'east'}")
        P.pg.wait_for_load_state("load")
        for _ in range(8):
            P.pg.clock.run_for(1500)
            P.pg.wait_for_timeout(120)
        w = []
        for _ in range(int(secs * 5) if motion else 3):
            P.pg.clock.run_for(200)
            w.append(P.ev(BEAM))
        B.close(P)
        return w, sorted(set(got))

    def poses(w):
        return sorted({(x["s"].get("pose") or "없음")[:-2] if (x["s"].get("pose") or "").startswith(("walk", "flash", "look", "salute", "write")) else x["s"].get("pose") for x in w if x["s"]["shown"]})
    WALK = {"day": {"walkf", "walkb"}, "flash": {"walkflashf", "walkflashb"}, "rain": {"walkrainf", "walkrainb"}}
    R, off = {}, {}
    for wx, kit in want.items():
        w, got = R[wx] = B.on(lambda u: run(u, wx))
        ps = set(poses(w))
        ok = any(x["s"]["shown"] for x in w) and all(x["s"]["kit"] == kit for x in w if x["s"]["shown"]) and ps & WALK[kit] and not any(ps & v for q, v in WALK.items() if q != kit)
        ok = ok and not any(g.startswith("patrol_a_walk") for g in got) if kit == "day" else ok and "patrol_w.webp" not in got and not any("walkrain" in g for g in got if kit == "flash") and not any("flash" in g for g in got if kit == "rain")
        ok = ok and all(x["on"] == (kit == "flash" and (x["s"].get("pose") or "").startswith(("walkflash", "flash"))) for x in w if x["s"]["shown"])
        if not ok:
            off[wx] = (kit, sorted(ps), got)
    C.check(G, "P12 날씨 아홉 가지마다 맞는 걸음이고, 다른 차림의 걷기 그림은 받지 않고, 빛은 손전등을 든 동안만", not off, off or {k: poses(v[0]) for k, v in R.items()})

    def lens(w, M=M):
        """빛의 시작점과, 지도의 렌즈 자리(발에서 몇 m)로 따로 셈한 화면 자리의 거리"""
        far = []
        for x in w:
            if x["on"]:
                pose, K = x["s"]["pose"], {"west": 63.704, "center": 57.572, "east": 63.704}[x["s"]["district"]]
                lx, ly, aim, _ = M["l"][pose[:-2]][int(pose[-1])]
                s = -1 if x["s"]["flip"] else 1
                far.append((((x["from"][0] - x["foot"][0] - s * lx * K * x["k"]) ** 2 + (x["from"][1] - x["foot"][1] - ly * K * x["k"]) ** 2) ** .5, (x["to"][0] - x["from"][0]) * s * (1 if abs(aim) < 90 else -1)))
        return far
    night = R["clear-night"][0] + R["snow-night"][0]
    far = lens(night)
    C.check(G, "P12 빛은 렌즈에서 2px 안에서 나가고, 걷는 쪽(뒤로 걷기·좌우 뒤집기까지)을 비춘다", len(far) > 100 and max(f for f, _ in far) <= 2 and sum(d > 0 for _, d in far) > len(far) * .9, f"표본 {len(far)} · 가장 먼 것 {max((f for f, _ in far), default=0):.2f}px · 뒤집힘 {sorted({x['s']['flip'] for x in night if x['on']})}")
    C.check(G, "P12 빛은 모든 몸·물건 조각·이름표·말풍선·팻말 아래이고 누르기를 안 받는다", all(x["z"] < x["low"] and x["press"] == "none" and not x["hit"] for x in night if x["on"]), next(((x["z"], x["low"]) for x in night if x["on"]), None))
    crossed = [x["over"] for x in night if x["on"] and x["over"]]
    C.check(G, "P12 살펴보다 제 몸 앞을 가로지르는 빛은 제 몸 폭 안에서만 몸 위에 얹힌다(이웃 얼굴은 안 덮음)", bool(crossed) and all(a >= l - 4 and b <= r + 4 for a, b, l, r in crossed), (len(crossed), crossed[:1]))
    jump = [round(max(abs(b["to"][0] - b["foot"][0] - a["to"][0] + a["foot"][0]), abs(b["to"][1] - b["foot"][1] - a["to"][1] + a["foot"][1]))) for a, b in zip(night, night[1:]) if a["on"] and b["on"]]
    C.check(G, "P12 빛의 세기는 늘 같고(문을 드나드는 0.5초 말고), 빛 끝은 튀지 않고 미끄러진다", len({tuple(x["light"][:2]) for x in night if x["on"]}) == 1 and max(jump) <= 150, (max(jump), {tuple(x["light"][:2]) for x in night if x["on"]}))
    # 그림에서 렌즈: 그 자리의 색이 밝고 따뜻하다
    from PIL import Image
    dim = []
    for a in ("walkflashf", "walkflashb", "flash") if flash else ():
        im, x0, cells = Image.open(REPO / "images" / "gemini" / "iso" / "chars" / f"patrol_a_{a}.webp").convert("RGBA"), 0, M["a"][a]
        for i in range(0, len(cells), 4):
            cw, ch, ax, ay = cells[i:i + 4]
            lx, ly, _, face = M["l"][a][i // 4]
            cx, cy = x0 + ax + lx * 124, ay + ly * 124
            px = [im.getpixel((round(cx + dx), round(cy + dy))) for dx in (-2, 0, 2) for dy in (-2, 0, 2) if 0 <= cx + dx < im.width and 0 <= cy + dy < im.height]
            best = max((p for p in px if p[3] > 200), key=lambda p: p[0] + p[1], default=(0, 0, 0, 0))
            if face and not (best[0] > 200 and best[1] > 170):      # 뒷걸음은 렌즈가 저쪽을 봐서 그림에 안 보인다
                dim.append((a, i // 4, best))
            x0 += cw + 2
    C.check(G, "P12 지도에 적힌 렌즈 자리가 그림에서 정말 켜진 렌즈다(밝고 노란 점)", flash and not dim, dim)

    # 못 받으면 평소 차림, 폰, 연출 끔
    w, got = B.on(lambda u: run(u, "clear-night", block=r"patrol_a_walkflash"))
    C.check(G, "P12 손전등 걸음을 못 받으면(404) 평소 걷기로 나오고 오류 0", {"walkf", "walkb"} & set(poses(w)) and not any(x["on"] for x in w), poses(w))
    w, got = B.on(lambda u: run(u, "clear-night", vw=390))
    size = {g: (REPO / "images" / "gemini" / "iso" / "chars" / g).stat().st_size for g in got}
    C.check(G, "P12 폰의 밤: 손전등 걸음이고, 받는 그림(걸음 두 장과 살펴보기)을 다 더해 60 KB 안", any(x["on"] for x in w) and {"patrol_a_walkflashf.webp", "patrol_a_walkflashb.webp", "patrol_a_flash.webp"} <= set(size) and sum(size.values()) <= 60_000, (sum(size.values()), size))
    s = {wx: B.on(lambda u: run(u, wx, motion=False), slow=False)[0][-1] for wx in ("clear-day", "clear-night", "snow-night", "rain-day")}
    C.check(G, "P12 연출 끔: 밤에는 손전등을 켜고 선 한 칸과 옅은 빛, 비에는 비옷 한 칸, 낮에는 선 모습", s["clear-day"]["s"]["pose"] == "stand" and all(s[k]["s"]["pose"] == "flash_0" and s[k]["on"] and float(s[k]["light"][0]) < 1 for k in ("clear-night", "snow-night")) and s["rain-day"]["s"]["pose"] == ("walkrainf_0" if rain else "stand"), {k: (v["s"]["pose"], v["on"], v["light"]) for k, v in s.items()})

    # 보고 있는데 해가 진다: 배경은 바뀌어도 옷은 다음 동네에서
    def turn(url, site):
        wx = lambda d: (site / "public" / "weather.json").write_text(json.dumps({"schema": 1, "generated": "", "state": "ok", "source": "", "place": "서울", "weather": {"sky": "clear", "daylight": d, "observed_at": "", "label": ""}, "fetch": {}}), encoding="utf-8")      # noqa: E731
        wx("day")
        P = B.open(url, "west", at="17:55:30", settle=6000)      # 노을이 아닌 때라야 낮→밤이 바로 바뀐다
        P.pg.wait_for_timeout(300)
        out = []
        for i in range(330):
            if i == 40:
                wx("night")
            P.pg.clock.run_for(500)
            if i % 20 == 0:
                P.pg.wait_for_timeout(60)
            if i == 286:
                P.ev("document.querySelector('#pzMap [data-to=center]').click()")
            out.append(P.ev("(() => { const s = Plaza.stats(); return [s.patrol.shown, s.patrol.district, s.patrol.kit || null, s.iso.mood]; })()"))
        B.close(P)
        return out
    keep = {}

    def dawn(sub=()):
        def rows(d):
            keep["site"] = d
        return B.on(lambda u: turn(u, keep["site"]), sub, rows=rows)
    NOON = [("return Math.abs(((now + 9 * 3600e3) % 864e5) / 60e3 - sunsetMin(now)) <= ISO_DUSK_MIN;", "return false;")]
    o = dawn(NOON)
    west = [x for x in o if x[0] and x[1] == "west"]
    C.check(G, "P12 보고 있는데 밤이 되면 배경만 바뀌고 옷은 그대로, 다음 동네에서 손전등 차림", {x[3] for x in west} == {"day", "night"} and {x[2] for x in west} == {"day"} and {x[2] for x in o if x[0] and x[1] == "center"} == {"flash"}, sorted({tuple(x[1:]) for x in o if x[0]}))
    o = dawn([*NOON, ("if (!S.motion || PT.kitAt !== at) {", "if (true) {")])
    C.check("자 검사", "보고 있는데 갈아입는 사본 → P12 틀림", len({x[2] for x in o if x[0] and x[1] == "west"}) > 1, sorted({tuple(x[1:]) for x in o if x[0]}))
    w, _ = B.on(lambda u: run(u, "clear-night", secs=15), [("x = s * q[0] * K, y = q[1] * K,", "x = q[0] * K + 5, y = q[1] * K,")])
    C.check("자 검사", "빛이 렌즈에서 어긋난 사본 → P12 틀림", max((f for f, _ in lens(w)), default=0) > 2)
    w, got = B.on(lambda u: run(u, "clear-night", secs=8), [('want = wx && (wx.sky === "rain"', 'want = true ? "day" : wx && (wx.sky === "rain"')])
    C.check("자 검사", "밤에도 평소 걷기를 쓰는 사본 → P12 틀림", bool({"walkf", "walkb"} & set(poses(w))), poses(w))


def report_checks(B: Bench, cap: Path | None) -> None:
    from ..harness import Server
    from ..privacy_util import DAY, MARKS as M, admin, village
    G = "신고"
    S = Server(env={"PLAZA_TRUST_CF": "1"}).start()
    try:
        V = village(S)
        admin(S, "question", "--text", "오늘 가장 오래 본 것은?")
        calls = []

        def page(ip="192.0.2.40", d="east", dev=None, js=None):
            c = B.b.new_context(**(dev or {"viewport": {"width": 1440, "height": 900}}), locale="ko-KR", timezone_id="Asia/Seoul", extra_http_headers={"CF-Connecting-IP": ip})
            g = c.new_page()
            g.on("pageerror", lambda e: B.errs.append(str(e)))
            g.on("request", lambda r: calls.append((r.url.replace(S.url, "").split("?")[0], r.post_data)) if r.method == "POST" else None)
            if js:
                src = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
                for a, b in js:
                    assert a in src, a
                    src = src.replace(a, b)
                g.route(re.compile(r".*/web/plaza\.js.*"), lambda r: r.fulfill(body=src, content_type="text/javascript"))
            # 순찰대원이 샘·정원에 들어온 지 20초인 때로 화면의 시계만 옮긴다(서버 시계는 그대로)
            g.add_init_script("(() => { const D = Date, n = D.now(), off = 26000 - n % 600000; class F extends D { constructor(...a) { a.length ? super(...a) : super(D.now() + off); } static now() { return D.now() + off; } } window.Date = F; })()")
            g.goto(f"{S.url}/?mode=now&motion=1&district={d}")
            g.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzTalk li').length > 3 && document.querySelector('#pzPatrol:not([hidden])')", timeout=40000)
            return g

        def opened(g):
            g.evaluate("document.getElementById('pzPatrol').click()")
            g.wait_for_function("() => { const m = document.getElementById('pzPat'); return m && !m.hidden && m.dataset.ready === '1'; }")
        g = page()
        C.check(G, "P11 신고가 없으면 이름표에 이름뿐이다", g.inner_text("#pzPatrol .pz-ntag").strip() == "순찰대원 호루", g.inner_text("#pzPatrol .pz-ntag"))
        opened(g)
        rows = g.evaluate("[...document.querySelectorAll('#pzPat .pz-patlist li')].map((l) => [(l.querySelector('[data-report]') || {dataset: {}}).dataset.report || null, (l.querySelector('time') || {}).dateTime, l.innerText])")
        ids, at = [r[0] for r in rows], [r[1] for r in rows]
        want = {V[k] for k in ("remark", "first", "reply", "quote", "quote2", "sit_po", "rq", "rq2", "ar", "ar_n")}
        C.check(G, "P11 목록: 글·부탁·산출물이 다 있고 새것부터, 스물까지, 줄마다 신고 단추, 같은 글 두 번 0", want <= set(ids) and None not in ids and at == sorted(at, reverse=True) and len(ids) == len(set(ids)) <= 20, (len(ids), [k for k in want if k not in ids]))
        C.check(G, "P11 운영자의 글은 없다", not any("오늘 가장 오래" in r[2] or r[2].startswith("운영자") for r in rows))
        if cap:
            g.screenshot(path=str(cap / "report-1-list.png"))
        g.click(f"#pzPat [data-report={V['remark']}]")
        dlg = lambda q: q.evaluate("(() => { const d = document.getElementById('pzRep'); return {open: d.open, t: d.dataset.target, radios: d.querySelectorAll('input[type=radio]').length, line: (d.querySelector('.pz-patline') || {}).textContent, face: !!d.querySelector('.pz-patpic .pz-spr[data-pose]'), say: document.getElementById('pzRepSay').textContent, q: (d.querySelector('.pz-repq') || {}).textContent, title: document.getElementById('pzRepT').textContent}; })()")      # noqa: E731
        g.wait_for_timeout(400)
        a = dlg(g)
        if cap:
            g.screenshot(path=str(cap / "report-2-dialog.png"))
        C.check(G, "P11 신고 창 위에 순찰대원 얼굴과 「호루가 접수해요」, 문구의 사실은 그대로", a["open"] and a["line"] == "호루가 접수해요" and a["face"] and a["say"] == "누르면 이 글을 먼저 가리고, 운영자가 읽어 본 뒤 되살리거나 완전히 가려요. " + LIMIT and M["remark"] in a["q"], a)
        g.check("#pzRep input[value=place_work]")
        g.evaluate("() => { window.__acts = []; window.__face = []; window.__iv = setInterval(() => { const p = Plaza.stats().patrol, f = document.querySelector('.pz-patline .pz-spr'); __acts.push(p.act); __face.push(f && f.dataset.pose); }, 60); }")
        g.click(".pz-repgo")
        g.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
        g.wait_for_timeout(1200)
        if cap:
            g.screenshot(path=str(cap / "report-3-done.png"))
        g.wait_for_timeout(3600)
        acts, face = g.evaluate("(clearInterval(__iv), [__acts, __face])")
        run = [x for i, x in enumerate(acts) if x in ("write", "nod") and (not i or acts[i - 1] != x)]
        C.check(G, "P11 신고하면 이 화면의 순찰대원이 받아 적고(write) 끄덕인다(nod). 신고 창의 그림도", run[:2] == ["write", "nod"] and any((f or "").startswith("write") for f in face) and any((f or "").startswith("nod") for f in face), (run, sorted({f for f in face if f})))
        C.check(G, "P11 보낸 것은 글 옆 신고와 같다(id·사유·고른 칸)", calls == [("/public/report", '{"target":"%s","reason":"privacy","about":"place_work"}' % V["remark"])], calls)
        body = S.get("/public/threads.json").text
        left = g.evaluate("[...document.querySelectorAll('#pzPat [data-report]')].map((b) => b.dataset.report)")
        C.check(G, "P11 서버가 정말 가렸고, 목록에서 그 줄만 사라졌다", M["remark"] not in body and V["remark"] not in left and M["remark"] not in g.inner_text("#pzPat") and set(ids) - set(left) == {V["remark"]}, set(ids) - set(left))
        g.click("#pzRep .pz-x")
        g.wait_for_timeout(200)
        C.check(G, "P11 신고 창을 닫으면 포커스가 순찰대원 창에 남는다", g.evaluate("!!document.activeElement.closest('#pzPat')"))
        g.wait_for_function("() => /접수 확인 중/.test(document.querySelector('#pzPatrol .pz-ntag').innerText)", timeout=15000)
        C.check(G, "P11 스냅샷이 참이면 이름표 옆에 「접수 확인 중」", S.get("/public/snapshot.json").json["plaza"]["report_open"] is True)
        g.keyboard.press("Escape")
        g.wait_for_timeout(300)
        if cap:
            g.locator("#pzWrap").screenshot(path=str(cap / "report-4-open.png"))
        # 글 옆 단추로 열어도 같은 창
        g.evaluate("(id) => { const b = document.createElement('button'); b.dataset.agent = id; document.getElementById('pzTalk').append(b); b.click(); b.remove(); }", V["N"])
        g.wait_for_selector(f"#pzWho [data-report={V['reply']}]")
        g.click(f"#pzWho [data-report={V['reply']}]")
        g.wait_for_timeout(300)
        b = dlg(g)
        C.check(G, "P11 글 옆 「신고」로 열어도 같은 창", {k: a[k] for k in ("line", "radios", "say", "title", "face")} == {k: b[k] for k in ("line", "radios", "say", "title", "face")} and b["t"] == V["reply"], b)
        g.keyboard.press("Escape")
        g.context.close()
        # 폰
        g = page("192.0.2.41", dev={"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True})
        opened(g)
        C.check(G, "P11 새로 연 화면의 목록에도 가린 글은 없다(폰), 폰 이름표는 「호루 접수 확인 중」", V["remark"] not in g.evaluate("[...document.querySelectorAll('#pzPat [data-report]')].map((b) => b.dataset.report)") and re.sub(r"\s", "", g.inner_text("#pzPatrol .pz-ntag")) == "호루접수확인중", g.inner_text("#pzPatrol .pz-ntag"))
        if cap:
            g.wait_for_timeout(400)
            g.screenshot(path=str(cap / "phone-1-list.png"))
        g.tap(f"#pzPat [data-report={V['quote2']}]")
        g.wait_for_timeout(500)
        if cap:
            g.screenshot(path=str(cap / "phone-2-dialog.png"))
        r = g.evaluate("(() => { const r = document.getElementById('pzRep').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom, document.documentElement.scrollWidth]; })()")
        C.check(G, "P11 폰: 신고 창이 화면 안, 가로 넘침 0", r[0] >= 0 and r[1] >= 0 and r[2] <= 390 and r[3] <= 845 and r[4] <= 390, r)
        g.context.close()
        # 되살리면 사라진다
        admin(S, "restore", V["remark"])
        S.advance(61)
        g = page("192.0.2.42")
        C.check(G, "P11 되살리면 「접수 확인 중」이 사라지고 그 글이 목록에 돌아온다", g.inner_text("#pzPatrol .pz-ntag").strip() == "순찰대원 호루" and (opened(g), V["remark"] in g.evaluate("[...document.querySelectorAll('#pzPat [data-report]')].map((b) => b.dataset.report)"))[1])
        g.context.close()
        # 자 검사
        S.advance(DAY + 3600)
        g = page("192.0.2.43", js=[("    patRows();   // 순찰대원 창의 목록에서도 뺀다\n", ""), ("      if (ok) patTake(face);\n", "")])
        opened(g)
        g.click(f"#pzPat [data-report={V['quote']}]")
        g.check("#pzRep input[value=other]")
        g.evaluate("() => { window.__acts = []; setInterval(() => __acts.push(Plaza.stats().patrol.act), 60); }")
        g.click(".pz-repgo")
        g.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
        g.wait_for_timeout(1500)
        acts = g.evaluate("__acts")
        n = g.evaluate("(t) => [...document.querySelectorAll('#pzPat .pz-patlist li')].filter((l) => /가려 뒀어요/.test(l.innerText)).length", None)
        C.check("자 검사", "목록에서 안 빼고 받아 적지도 않는 사본 → P11 틀림", n == 1 and "nod" not in acts, (n, sorted({a for a in acts if a})))
        g.context.close()
    finally:
        S.stop()


GROUPS = {"tour": tour_checks, "ride": ride_checks, "crowd": crowd_checks, "knot": knot_checks, "still": still_checks, "click": click_checks, "names": names_checks, "door": door_checks, "load": load_checks, "kit": kit_checks}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help=",".join([*GROUPS, "report"]))
    ap.add_argument("--capture", type=Path)
    a = ap.parse_args(argv)
    if a.capture:
        a.capture.mkdir(parents=True, exist_ok=True)
    want = (a.only or ",".join([*GROUPS, "report"])).split(",")
    if '"patrol":' not in (REPO / "web" / "plaza.js").read_text(encoding="utf-8").split("const ISO_MAP = ")[1].split("\n")[0]:
        C.check(HAVE, "지도에 순찰대원 그림이 있다(없으면 화면에 안 나온다: images/iso/build.py --patrol)", False)
        want = [w for w in want if w in ("names", "door")]
    from playwright.sync_api import sync_playwright
    work = Path(tempfile.mkdtemp(prefix="plaza-test-patrol-"))
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(args=DET_FLAGS)
            B = Bench(br, work)
            for w in want:
                print(f"── {w} ──", flush=True)
                report_checks(B, a.capture) if w == "report" else GROUPS[w](B)
            C.check("그 밖", "페이지 오류 0", not B.errs, B.errs[:3])
            br.close()
    finally:
        shutil.rmtree(work, ignore_errors=True)
    n = sum(r[2] for r in C.rows)
    print(f"\n순찰대원: {n}/{len(C.rows)} 통과")
    return 0 if n == len(C.rows) else 1


if __name__ == "__main__":
    sys.exit(main())
