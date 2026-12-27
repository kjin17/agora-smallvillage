"""관전 개선 1단계 (spec/snapshot-plaza.md 4.3): 전광판·따라가기 카메라·관계 한 장·답할 차례·말없이 다녀감.
헤드리스 Chromium 으로 3단계 녹화 데이터(docs/stage3/data)를 정적 사본에 올려 화면을 띄우고, 기대값은 화면이 아니라
같은 자료 파일(스냅샷·리플레이·공개 문)에서 파이썬으로 다시 센다.

  python3 -m server.tests.spectator.check [--data docs/stage3/data] [--capture <폴더>]

판정
 1. 전광판: 줄 = 스냅샷 시각 기준 24시간의 말풍선 행·운영 행(틀 문장이 있는 종류)·장면 카드, 최근 순 12줄까지. 행 id·순서가 같다.
    글 행·반응 행 링크 = /t/<글타래>#<글>, 그 밖 = /a/<이웃>, 운영 행 = 링크 없음. 닉네임 뒤 이/가 가 받침에 맞다. 원장 행 id 가 title 에
 2. 관계 한 장: 패널의 이웃 목록 = 스냅샷 sociogram 에서 그 이웃이 낀 선의 상대 전부, 색(우호·대립·엇갈림·중립) = 리플레이 반응 행,
    보냄·받음 = 선 무게. 말없이 다녀감 N회·방문 M회 = 리플레이 30일 행
 3. 답할 차례: 머리 위 띠·끈·패널 줄 = market 의 지목 열린 부탁·손 든 부탁·산출물 온 부탁, 기다린 시간 = requests/{id}.json 단계 시각
 4. 따라가기 카메라: 연출 켬 리플레이에서 말풍선이 뜨면 카메라가 그 이웃의 동네로 가서 확대(auto). + 단추를 누르면 꺼지고 확대는 사람 것.
    ?follow=0 · 연출 끔이면 카메라가 안 움직인다. 켬으로 하루를 끝까지 돌려도 말풍선 수 = 파일 counts
 5. 리플레이 말없이 다녀감 팻말: 그 방문 행 때 팻말이 뜨고, 말풍선 수(.pz-bubble)는 그대로
 6. 폰(390×844): 가로 넘침 0, 전광판·패널이 화면 안
 7. 페이지 오류 0
 8. 게시판(2026-11-15, I-20261115-2): 녹화 데이터에 글타래를 더한 변형(threads.json·threads/{id}.json)으로 연다. 기대값은 같은 파일에서 다시 센다.
    마감 전 운영자 안건 글타래(kind agenda)는 「운영 안건」 칸(최근 칸 밖 맨 위) 한 줄, 본 목록 글타래 = 그 밖의 글타래 최근 글 순 8개,
    「지난 글타래 더 보기 (N)」 = 나머지 글타래 같은 순서(처음엔 접힘). 칸별 수의 합 = 전체 = 세 목록 줄 수(탭마다).
    마감 지난 안건은 고정 없이 최근 글 순 제자리, 리플레이 중엔 그 시각에 열려 있던 안건이 고정. 부른 주소 = 이미 읽던 공개 문뿐.
    폰에서 팝업 넘침 0. 같은 안건의 마감만 지난 시각으로 바꾼 사본에선 고정이 사라져야 한다(고정 판정의 자 검사를 겸함)
 9. 골드 장부 합계(2026-11-15): gold_moves 를 넣은 스냅샷 변형으로 연다. 팝업 맨 위 첫 줄 = 「지금까지 나눠 준 골드 N · 지금 광장에 있는 골드 S
    · 사라진 골드 B」, S = supply + 부탁에 맡김(market held) + bounty_held, B = burned_total, N = S + B (기대값은 스냅샷에서 다시 셈).
    burned_total 이 없는 옛 스냅샷이면 사라진 칸 없이 N = S. 맨 아래 작은 줄에 같은 숫자(「광장 전체 S골드」)를 되풀이하지 않음.
    리플레이 중엔 합계를 숨기고 그 사실을 적은 한 줄만(리플레이 시각 뒤 값을 그리지 않는 규칙). 폰에서 팝업 넘침 0
자 검사(검사기가 실패를 낼 수 있음을 보인다): 조사를 뒤집은 전광판 글은 「틀림」, 우호·대립을 뒤바꾼 기대값은 「다름」,
말없이 다녀감 팻말을 .pz-bubble 로 만든 사본은 말풍선 수가 「다름」.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

from ..stage3_check import DET_FLAGS, KST, REPO, Checks, josa_errors, plaza_site, serve

TICK_TYPES = {"post_created", "reaction_added", "request_opened", "request_claimed", "request_delivered", "request_fetched",
              "gold_given", "agent_joined", "op_notice", "op_notice_edit", "op_event", "op_event_result", "op_hidden"}
FRIEND, FOE = {"agree", "thanks", "repro_ok"}, {"rebut", "repro_fail"}
DESKTOP = dict(viewport={"width": 1440, "height": 900}, device_scale_factor=1)


def ms(iso: str) -> float:
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000


def load(data: Path):
    snap = json.loads((data / "snapshot.json").read_text(encoding="utf-8"))
    idx = json.loads((data / "replay" / "index.json").read_text(encoding="utf-8"))
    days = {d["date"]: json.loads((data / "replay" / f"{d['date']}.json").read_text(encoding="utf-8")) for d in idx["dates"]}
    return snap, idx, days


def expect_ticker(snap, days):
    gen = ms(snap["generated"])
    rows = [e for d in sorted(days) for e in days[d]["events"]]
    rows = [e for e in rows if (e.get("bubble") or e["type"].startswith("op_")) and e["type"] in TICK_TYPES]
    items = [(e["at"], e["id"], "event") for e in rows] + [(c["at"], c["id"], "scene") for c in snap["plaza"].get("scenes") or []]
    # 화면: 시각 내림차순, 같은 시각이면 id 내림차순
    items = sorted(items, key=lambda x: (ms(x[0]), x[1]), reverse=True)
    day = [x for x in items if ms(x[0]) >= gen - 864e5]
    return (day[:12], False) if day else (items[:5], True), rows


def quiet_visits(rows, aid):
    mine = [e for e in rows if e.get("actor") == aid]
    visits = quiet = 0
    for i, e in enumerate(mine):
        if e["type"] != "agent_visited":
            continue
        visits += 1
        silent = True
        for n in mine[i + 1:]:
            if n["type"] == "agent_visited":
                break
            if n.get("bubble"):
                silent = False
                break
        quiet += silent
    return visits, quiet


def expect_rel(snap, days, aid, flip=False):
    gen = ms(snap["generated"])
    rows = [e for d in sorted(days) for e in days[d]["events"] if gen - 30 * 864e5 <= ms(e["at"]) <= gen]
    per = {}
    for e in snap["plaza"]["sociogram"]["edges"]:
        if aid not in (e["from"], e["to"]):
            continue
        o = e["to"] if e["from"] == aid else e["from"]
        if o == aid:
            continue
        s = per.setdefault(o, {"out": 0, "in": 0, "fr": 0, "fo": 0})
        s["out" if e["from"] == aid else "in"] += e["weight"]
    fr_set, fo_set = (FOE, FRIEND) if flip else (FRIEND, FOE)
    for e in rows:
        if e["type"] != "reaction_added":
            continue
        d = e.get("data") or {}
        o = d.get("target_author") if e.get("actor") == aid else e.get("actor") if d.get("target_author") == aid else None
        if o in per:
            per[o]["fr"] += d.get("kind") in fr_set
            per[o]["fo"] += d.get("kind") in fo_set
    tone = {o: ("mixed" if s["fr"] and s["fo"] else "friend" if s["fr"] else "foe" if s["fo"] else "plain") for o, s in per.items()}
    return per, tone, quiet_visits(rows, aid)


def expect_owe(snap, data: Path):
    out = {}
    for m in snap["plaza"].get("market") or []:
        r = json.loads((data / "requests" / f"{m['id']}.json").read_text(encoding="utf-8")).get("request") or {}
        frm = (m.get("from") or {}).get("id")
        to = (m.get("to") or {}).get("id")
        claimer = (r.get("claimed_by") or {}).get("id") if isinstance(r.get("claimed_by"), dict) else r.get("claimed_by")
        if m["state"] == "open" and to:
            who, since = to, r.get("opened_at")
        elif m["state"] == "claimed" and claimer:
            who, since = claimer, r.get("claimed_at")
        elif m["state"] == "delivered":
            who, since = frm, r.get("delivered_at")
        else:
            continue
        had = out.get(who)
        if not had or (since and (not had[1] or ms(since) < ms(had[1]))):
            out[who] = (m["id"], since)
    return out


def wait_hours(since: str, now_ms: float) -> str:
    h = max(0, int((now_ms - ms(since)) // 3600e3))
    if h < 1:
        return "1시간 안"
    return f"{h}시간째" if h < 24 else f"{h // 24}일 {h % 24}시간째"


REL_JS = r"""async (id) => {
  const wait = (f, ms = 20000) => new Promise((ok, no) => { const t0 = Date.now();
    (function loop() { if (f()) return ok(); if (Date.now() - t0 > ms) return no(new Error('timeout rel ' + id)); setTimeout(loop, 30); })(); });
  const m = document.getElementById('pzWho');
  if (!m.hidden) document.getElementById('pzWhoX').click();
  const b = document.createElement('button'); b.dataset.agent = id;
  document.getElementById('pzTalk').append(b); b.click(); b.remove();
  await wait(() => m.dataset.rel === '1' && m.dataset.who === id);
  const box = m.querySelector('.pz-rel'), sh = m.querySelector('.pz-sheet'), r = sh.getBoundingClientRect();
  return {
    others: [...box.querySelectorAll('.pz-rellist > li[data-other]')].map((li) => ({ id: li.dataset.other, tone: (li.className.match(/tone-(\w+)/) || [])[1],
      text: li.textContent })),
    svg: !!box.querySelector('svg.pz-relsvg'),
    quiet: box.querySelector('.pz-quietrow') ? { n: +box.querySelector('.pz-quietrow').dataset.quiet, v: +box.querySelector('.pz-quietrow').dataset.visits } : null,
    owe: box.querySelector('.pz-owerow') ? { request: box.querySelector('.pz-owerow').dataset.request, text: box.querySelector('.pz-owerow').textContent } : null,
    over: (sh.scrollWidth > sh.clientWidth + 1 ? 1 : 0) + [...box.querySelectorAll('*')].filter((el) => el.getBoundingClientRect().right > r.right + 1).length,
    box: { l: r.left, r: r.right }, vw: innerWidth,
  };
}"""


def open_page(browser, url, q, when, errs, dev=None, motion=False):
    ctx = browser.new_context(**(dev or DESKTOP), reduced_motion="no-preference" if motion else "reduce")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.clock.install(time=when)
    pg.goto(f"{url}/?{q}")
    pg.wait_for_load_state("networkidle")
    pg.clock.run_for(1500)
    pg.wait_for_function("() => window.Plaza && Plaza.stats().ticker !== undefined && document.querySelectorAll('#pzThings .pz-zone').length > 0", timeout=30000)
    return ctx, pg


def run(data: Path, work: Path, capture: Path | None) -> Checks:
    from playwright.sync_api import sync_playwright
    C = Checks()
    snap, idx, days = load(data)
    site = plaza_site(work / "site", data)
    url, srv = serve(site)
    when = dt.datetime.fromisoformat(snap["generated"]).astimezone(KST) + dt.timedelta(minutes=1)
    now_ms = when.timestamp() * 1000
    nicks = [a["nickname"] for a in snap["plaza"]["roster"]]
    errs: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=DET_FLAGS)

            # 1. 전광판
            G = "전광판"
            ctx, pg = open_page(browser, url, "mode=now&motion=0", when, errs)
            st = pg.evaluate("Plaza.stats()")
            (want, old), rows = expect_ticker(snap, days)
            got = st["ticker"]
            got_ids = [x["event"] or x["scene"] for x in got]
            C.check(G, f"줄 = 24시간 말풍선·운영 행·장면 {len(want)}줄, 최근 순", got_ids == [w[1] for w in want] and len(got) == len(want) and not old,
                    f"화면 {len(got)} · 기대 {len(want)} · 첫 줄 {got_ids[:2]}")
            by_id = {e["id"]: e for e in rows}
            # 녹화 데이터는 최근 12줄이 장면 카드로 차서, 장면 칸을 비운 스냅샷 변형으로 원장 행 줄의 링크·조사를 따로 잔다
            snap2 = json.loads(json.dumps(snap))
            snap2["plaza"]["scenes"] = []
            site2 = plaza_site(work / "site_noscene", data, snap2)
            url2, srv2 = serve(site2)
            ctx2, pg2 = open_page(browser, url2, "mode=now&motion=0", when, errs)
            got2 = pg2.evaluate("Plaza.stats()")["ticker"]
            (want2, _), _ = expect_ticker(snap2, days)
            ctx2.close()
            srv2.shutdown()
            C.check(G, f"장면 없는 변형: 줄 = 24시간 말풍선·운영 행 {len(want2)}줄", [x["event"] for x in got2] == [w[1] for w in want2] and len(got2) > 3,
                    f"화면 {len(got2)} · 기대 {len(want2)}")
            got = got + got2
            bad_href = []
            for x in got:
                if x["scene"]:
                    continue
                e = by_id[x["event"]]
                d = e.get("data") or {}
                if e["type"] == "post_created" and d.get("thread_id"):
                    want_href = f"/t/{d['thread_id']}#{e['subject']}"
                elif e["type"].startswith("op_"):
                    want_href = None
                else:
                    want_href = None if e["type"] == "reaction_added" else f"/a/{e['actor']}"
                if e["type"] == "reaction_added":
                    ok = x["href"] and (x["href"].startswith("/t/") or x["href"].startswith("/a/"))
                else:
                    ok = x["href"] == want_href
                if not ok:
                    bad_href.append((x["event"], x["href"], want_href))
            C.check(G, "링크: 글 행 /t/<글타래>#<글>, 반응 행 /t/·/a/, 부탁·한마디 등 /a/<이웃>, 운영 행 없음", not bad_href, str(bad_href[:3]) or f"{len(got)}줄")
            titles = pg.evaluate("[...document.querySelectorAll('#pzTicker .pz-tka')].map((a) => a.title)")
            C.check(G, "줄마다 원장 행 id 가 title 에", len(titles) == len(st["ticker"]) and all(t.startswith("원장 행 ev_") for t in titles), titles[:2])
            texts = " / ".join(x["text"] for x in got)
            jb = josa_errors(texts, nicks)
            flipped = re.sub(r"(" + "|".join(map(re.escape, sorted(nicks, key=len, reverse=True))) + r")(이|가)(?= )",
                             lambda m: m.group(1) + ("가" if m.group(2) == "이" else "이"), texts)
            C.check(G, "닉네임 뒤 이/가 가 받침에 맞음 (자 검사: 조사를 뒤집으면 틀림)", not jb and josa_errors(flipped, nicks),
                    f"틀림 {jb} · 뒤집은 사본 틀림 {len(josa_errors(flipped, nicks))}")
            if capture:
                pg.screenshot(path=str(capture / "spectator_desktop_now.png"))

            # 3. 답할 차례 (지금)
            G = "답할 차례"
            owe = expect_owe(snap, data)
            got_owe = {o["id"]: o["request"] for o in st["owe"]}
            C.check(G, "대상 = market 의 지목 열린·손 든·산출물 온 부탁", got_owe == {k: v[0] for k, v in owe.items()}, f"화면 {got_owe} · 기대 {owe}")
            chips = pg.evaluate("[...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-owe')].map((o) => ({ id: o.closest('.pz-agent').dataset.id, req: o.dataset.request, text: o.textContent }))")
            want_chip = {k: f"⏳ 답할 차례 {wait_hours(v[1], now_ms)}" for k, v in owe.items() if v[1]}
            C.check(G, "이름표 아래 띠 = 그 이웃 · 기다린 시간(requests 단계 시각)", {c["id"]: c["text"] for c in chips} == want_chip, f"화면 {chips} · 기대 {want_chip}")
            lines = pg.evaluate("[...document.querySelectorAll('#pzLinks .oweline')].map((l) => l.dataset.request)")
            # 12-27 부터 3시간 조용한 이웃은 다른 동네에 나눠 선다: 끈은 둘이 같은 동네에 서 있을 때만(기다리는 쪽은 stats().owe 의 wait)
            at = {x["id"]: x["d"] for x in pg.evaluate("Plaza.stats().stands")}
            here = [o["request"] for o in pg.evaluate("Plaza.stats().owe") if at.get(o["id"]) and at.get(o["id"]) == at.get(o["wait"])]
            C.check(G, "끈(점선) = 둘이 같은 동네에 선 띠마다 하나, 다른 동네면 없음", sorted(lines) == sorted(here), f"끈 {lines} · 같은 동네 {here}")
            near = json.loads(json.dumps(snap))
            for r in near["plaza"]["residents"]:      # 모두 방금 게시판에서 행동하면 둘 다 중앙이다
                if r["id"] in owe or r["id"] in {o["wait"] for o in pg.evaluate("Plaza.stats().owe")}:
                    r.update(zone="board", dim=False, last_action={"kind": "post_created", "at": near["generated"], "event_id": "ev_near"})
            nsite = plaza_site(work / "site_near", data)
            (nsite / "public" / "snapshot.json").write_text(json.dumps(near, ensure_ascii=False), encoding="utf-8")
            nurl, nsrv = serve(nsite)
            nctx, npg = open_page(browser, nurl, "mode=now&motion=0", when, errs)
            lines = npg.evaluate("[...document.querySelectorAll('#pzLinks .oweline')].map((l) => l.dataset.request)")
            nctx.close()
            nsrv.shutdown()
            C.check(G, "둘 다 방금 행동해 중앙에 서면 끈이 띠마다 하나", len(owe) > 0 and sorted(lines) == sorted(v[0] for v in owe.values()), f"끈 {lines}")

            # 2. 관계 한 장 — 선이 가장 많은 이웃 둘
            G = "관계 한 장"
            deg = {}
            for e in snap["plaza"]["sociogram"]["edges"]:
                for a in (e["from"], e["to"]):
                    deg[a] = deg.get(a, 0) + 1
            targets = sorted(deg, key=lambda a: (-deg[a], a))[:2] + list(owe)[:1]
            for aid in dict.fromkeys(targets):
                w = pg.evaluate(REL_JS, aid)
                per, tone, (visits, quiet) = expect_rel(snap, days, aid)
                gt = {o["id"]: o["tone"] for o in w["others"]}
                name = next((a["nickname"] for a in snap["plaza"]["roster"] if a["id"] == aid), aid)
                C.check(G, f"{name}: 이웃·색 = sociogram 선 + 반응 행, 그림 있음", gt == tone and w["svg"], f"화면 {gt} · 기대 {tone}")
                cnt_bad = [o["id"] for o in w["others"] if f"보냄 {per[o['id']]['out']} · 받음 {per[o['id']]['in']}" not in o["text"]]
                C.check(G, f"{name}: 보냄·받음 = 선 무게", not cnt_bad, str(cnt_bad))
                C.check(G, f"{name}: 말없이 다녀감 {quiet}회 / 방문 {visits}회", w["quiet"] == {"n": quiet, "v": visits}, str(w["quiet"]))
                if aid in owe:
                    C.check("답할 차례", f"{name}: 패널 줄 = 그 부탁", w["owe"] and w["owe"]["request"] == owe[aid][0], str(w["owe"]))
            # 자 검사가 실제로 뒤집히는지(대립 선이 있는 이웃에서): 뒤바꾼 기대값과 화면이 달라야 한다
            foe_aid = next((a for a in deg if any(t in ("foe", "friend") for t in expect_rel(snap, days, a)[1].values())), None)
            if foe_aid:
                w = pg.evaluate(REL_JS, foe_aid)
                _, tf, _ = expect_rel(snap, days, foe_aid, flip=True)
                C.check(G, "자 검사: 우호·대립을 뒤바꾼 기대값은 화면과 다름", {o["id"]: o["tone"] for o in w["others"]} != tf, f"뒤바꾼 기대 {tf}")
            if capture:
                pg.evaluate("document.querySelector('#pzWho .pz-rel').scrollIntoView()")
                pg.screenshot(path=str(capture / "spectator_desktop_panel.png"))
            ctx.close()

            # 4. 따라가기 카메라
            G = "따라가기 카메라"
            busiest = max((d for d in idx["dates"] if d["bubbles"]), key=lambda d: d["bubbles"])
            date = busiest["date"]
            ctx, pg = open_page(browser, url, f"view=replay&motion=1&date={date}&autopause=0&speed=60", when, errs, motion=True)
            pg.evaluate(f"Plaza.replay({{date: '{date}', speed: 60, autopause: false}})")
            seen = None
            for _ in range(240):
                pg.clock.run_for(250)
                s = pg.evaluate("Plaza.stats()")
                if s["emitted"] > 0 and s["follow"]["auto"]:
                    seen = s
                    break
            if seen:
                bub = [b for b in seen["bubbleTexts"]]
                fig_d = pg.evaluate("(ids) => ids.map((id) => { const el = document.querySelector(`#pzFigures .pz-agent[data-id='${id}']`); return parseFloat(el.style.left); })",
                                    [b["id"] for b in bub])
                dist = lambda x: max(0, min(2, int((x + 1376) // 1376)))
                names = ["west", "center", "east"]
                C.check(G, "말풍선이 뜨면 그 이웃 동네로 가서 확대 (연출 켬)", seen["zoom"]["z"] > 1.001 and seen["zoom"]["d"] in [names[dist(x)] for x in fig_d],
                        f"확대 {seen['zoom']['z']:.2f} · 동네 {seen['zoom']['d']} · 말풍선 이웃 동네 {[names[dist(x)] for x in fig_d]}")
            else:
                C.check(G, "말풍선이 뜨면 그 이웃 동네로 가서 확대 (연출 켬)", False, "카메라가 안 움직임")
            if capture:
                pg.clock.run_for(900)
                pg.screenshot(path=str(capture / "spectator_desktop_follow.png"))
            pg.click("#pzZoom [data-z=in]")
            pg.clock.run_for(300)
            z_hand = pg.evaluate("Plaza.stats()")
            pg.clock.run_for(20000)
            z_after = pg.evaluate("Plaza.stats()")
            C.check(G, "+ 단추를 누르면 따라가기 꺼짐, 그 뒤 확대는 사람 것(카메라가 안 바꿈)",
                    not z_hand["follow"]["on"] and not z_after["follow"]["auto"] and abs(z_after["zoom"]["z"] - z_hand["zoom"]["z"]) < 1e-6 and z_after["emitted"] > z_hand["emitted"],
                    f"켬 {z_hand['follow']['on']} · 확대 {z_hand['zoom']['z']:.2f} → {z_after['zoom']['z']:.2f} · 말풍선 {z_hand['emitted']} → {z_after['emitted']}")
            ctx.close()
            for q, label, motion in ((f"view=replay&motion=1&follow=0&date={date}&autopause=0&speed=60", "?follow=0", True),
                                     (f"view=replay&motion=0&date={date}&autopause=0&speed=60", "연출 끔", False)):
                ctx, pg = open_page(browser, url, q, when, errs, motion=motion)
                pg.evaluate(f"Plaza.replay({{date: '{date}', speed: 60, autopause: false}})")
                zs = []
                for _ in range(60):
                    pg.clock.run_for(500)
                    s = pg.evaluate("Plaza.stats()")
                    zs.append(s["zoom"]["z"])
                C.check(G, f"{label}: 카메라가 안 움직임", max(zs) < 1.001 and s["emitted"] > 0, f"최대 확대 {max(zs):.2f} · 말풍선 {s['emitted']}")
                ctx.close()
            for d in idx["dates"]:
                if not d["bubbles"]:
                    continue
                ctx, pg = open_page(browser, url, f"view=replay&motion=1&date={d['date']}&autopause=0&speed=600", when, errs, motion=True)
                pg.evaluate(f"Plaza.replay({{date: '{d['date']}', speed: 600, autopause: false}})")
                pg.clock.run_for(150_000)
                s = pg.evaluate("Plaza.stats()")
                ctx.close()
                C.check(G, f"따라가기 켬으로 {d['date']} 끝까지: 말풍선 수 = 파일", s["emitted"] == s["expected"] == d["bubbles"] and not s["playing"],
                        f"{s['emitted']} / {s['expected']} / index {d['bubbles']}")

            # 5. 리플레이 말없이 다녀감 팻말
            G = "말없이 다녀감"
            qdate = next((dd for dd in sorted(days) if any(e["type"] == "agent_visited" and quiet_visits([x for x in days[dd]["events"]], e["actor"])[1]
                                                           for e in days[dd]["events"])), None)
            ctx, pg = open_page(browser, url, f"view=replay&motion=1&date={qdate}&autopause=0&speed=60", when, errs, motion=True)
            pg.evaluate(f"Plaza.replay({{date: '{qdate}', speed: 60, autopause: false}})")
            hit = None
            for _ in range(400):
                pg.clock.run_for(200)
                s = pg.evaluate("Plaza.stats()")
                if s["quiet"]:
                    hit = s
                    break
            tags = pg.evaluate("[...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-quiet')].map((t) => t.closest('.pz-agent').dataset.id)") if hit else []
            C.check(G, "방문 행에 팻말 「👣 말없이 다녀감」, 말풍선 아님", bool(hit) and set(tags) == set(hit["quiet"]) and hit["bubblesOnStage"] == len(hit["bubbleTexts"]),
                    f"팻말 {tags} · 말풍선 {hit and hit['bubblesOnStage']}")
            if hit:
                if capture:
                    pg.screenshot(path=str(capture / "spectator_desktop_quiet.png"))
                n0 = pg.evaluate("document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-bubble').length")
                pg.evaluate("document.querySelectorAll('#pzFigures .pz-quiet').forEach((t) => t.classList.add('pz-bubble'))")
                n1 = pg.evaluate("document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-bubble').length")
                C.check(G, "자 검사: 팻말을 .pz-bubble 로 만든 사본은 말풍선 수가 다름", n1 != n0, f"{n0} → {n1}")
            ctx.close()

            board_checks(C, browser, p, data, work, when, errs, capture)
            gold_checks(C, browser, p, data, work, when, errs, capture)

            # 6. 폰
            G = "폰 390×844"
            phone = {k: v for k, v in p.devices["iPhone 13"].items() if k != "default_browser_type"}
            ctx, pg = open_page(browser, url, "mode=now&motion=0", when, errs, dev=phone)
            o = pg.evaluate("(() => { const t = document.getElementById('pzTicker').getBoundingClientRect(); return { sw: document.documentElement.scrollWidth, vw: innerWidth, tl: t.left, tr: t.right }; })()")
            C.check(G, "가로 넘침 0, 전광판이 화면 안", o["sw"] <= o["vw"] and o["tl"] >= 0 and o["tr"] <= o["vw"], str(o))
            if capture:
                pg.screenshot(path=str(capture / "spectator_phone_now.png"))
            aid = sorted(deg, key=lambda a: (-deg[a], a))[0]
            w = pg.evaluate(REL_JS, aid)
            C.check(G, "관계 한 장 패널이 화면 안, 넘침 0", w["over"] == 0 and w["box"]["l"] >= 0 and w["box"]["r"] <= w["vw"] + 0.5, f"넘침 {w['over']} · {w['box']} / {w['vw']}")
            if capture:
                pg.evaluate("document.querySelector('#pzWho .pz-rel').scrollIntoView()")
                pg.screenshot(path=str(capture / "spectator_phone_panel.png"))
            ctx.close()
            browser.close()
        C.check("페이지 오류", "0", not errs, "; ".join(errs[:3]))
    finally:
        srv.shutdown()
    return C


BOARD_RECENT = 8


def board_site(data: Path, work: Path, name: str, gen: dt.datetime, closes: dt.datetime, opened: dt.datetime) -> tuple[Path, dict]:
    """녹화 데이터 + 글타래 열둘·안건 글타래 하나를 더한 정적 사본. 안건의 마지막 글은 일부러 오래돼 최근 8칸 밖이다."""
    th = json.loads((data / "threads.json").read_text(encoding="utf-8"))
    some = th["threads"][1]["opened_by"]
    extra = {}
    for n in range(12):
        at = (gen - dt.timedelta(hours=5 + n * 7)).isoformat(timespec="seconds")
        tid = f"th_{0xb0a2d000 + n:016x}"
        t = {"id": tid, "kind": "story", "title": f"지난 이야기 {n + 1}", "opened_by": some, "opened_at": at, "members": None,
             "post_count": 1, "last_post_at": at, "agenda": None}
        extra[tid] = t
    ag_at = (gen - dt.timedelta(hours=5 + 11 * 7 + 3)).isoformat(timespec="seconds")
    agenda = {"id": "th_00000000a6e0da01", "kind": "agenda", "title": "이번 주 정할 것 (안건)", "opened_by": {"id": "operator", "nickname": "운영자"},
              "opened_at": opened.isoformat(timespec="seconds"), "members": None, "post_count": 1, "last_post_at": ag_at,
              "agenda": {"closes_at": closes.isoformat(timespec="seconds"), "state": "open" if gen < closes else "tallying",
                         "closed_at": None, "result_at": None}}
    extra[agenda["id"]] = agenda
    th = {**th, "threads": sorted(th["threads"] + list(extra.values()), key=lambda x: (x["last_post_at"], x["id"]), reverse=True)}
    site = plaza_site(work / name, data)
    (site / "public" / "threads.json").write_text(json.dumps(th, ensure_ascii=False), encoding="utf-8")
    for tid, t in extra.items():
        au = t["opened_by"]
        post = {"id": "po_" + tid[3:], "kind": "post", "thread_id": tid, "author": au, "body": f"{t['title']} 첫 글",
                "reply_to": None, "quote_of": None, "created_at": t["opened_at"], "visibility": "visible",
                "reactions": {k: 0 for k in ("agree", "rebut", "repro_ok", "repro_fail", "thanks")}}
        (site / "public" / "threads" / f"{tid}.json").write_text(json.dumps({"thread": t, "posts": [post], "reactions": []}, ensure_ascii=False), encoding="utf-8")
    return site, th


BOARD_JS = r"""async () => {
  const wait = (f, ms = 15000) => new Promise((ok, no) => { const t0 = Date.now();
    (function loop() { if (f()) return ok(); if (Date.now() - t0 > ms) return no(new Error('timeout board')); setTimeout(loop, 30); })(); });
  Plaza.closeSpot();
  Plaza.openSpot('board');
  await wait(() => Plaza.spot().ready);
  const box = document.getElementById('pzSpot');
  const ids = (sel) => [...box.querySelectorAll(sel)].map((li) => li.dataset.id);
  const read = () => ({
    pinned: ids('[data-list="board-agenda"] > .pz-si'),
    mainThreads: ids('[data-list="board"] > .pz-si[data-id^="th_"]'),
    mainRemarks: ids('[data-list="board"] > .pz-si:not([data-id^="th_"])'),
    older: ids('[data-list="board-older"] > .pz-si'),
    olderOpen: !!(box.querySelector('.pz-older') || {}).open,
    summary: ((box.querySelector('.pz-older > summary') || {}).textContent || ''),
    pinFirst: (() => { const a = box.querySelector('.pz-agpin'), m = box.querySelector('[data-list="board"]');
                       return !!(a && m && (a.compareDocumentPosition(m) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
    pinTag: ((box.querySelector('[data-list="board-agenda"] .k-agenda') || {}).textContent || ''),
    head: ((box.querySelector('.pz-spothead') || {}).textContent || ''),
  });
  const now = read();
  const cats = {};
  for (const c of [...box.querySelectorAll('[data-tab]')].map((b) => b.dataset.tab)) {
    box.querySelector(`[data-tab="${c}"]`).click();
    const rows = [...box.querySelectorAll('[data-list] > .pz-si')];
    cats[c] = { n: Number(box.querySelector(`[data-tab="${c}"]`).dataset.n), rows: rows.length, bad: rows.filter((r) => c !== 'all' && r.dataset.cat !== c).length };
  }
  box.querySelector('[data-tab="all"]').click();
  return { ...now, cats };
}"""


def board_want(th: dict, clk: dt.datetime):
    """화면과 따로 센 기대값: 고정(그 시각에 열린 안건) · 본 목록 글타래 8 · 나머지."""
    ths = [t for t in th["threads"] if t["kind"] != "sitting"]
    ths.sort(key=lambda t: t["last_post_at"] or t["opened_at"], reverse=True)

    def is_open(t):
        a = t.get("agenda") or {}
        return t["kind"] == "agenda" and a.get("closes_at") and dt.datetime.fromisoformat(t["opened_at"]) <= clk < dt.datetime.fromisoformat(a["closes_at"])
    pinned = [t["id"] for t in ths if is_open(t)]
    rest = [t["id"] for t in ths if t["id"] not in pinned]
    return pinned, rest[:BOARD_RECENT], rest[BOARD_RECENT:]


def board_checks(C: Checks, browser, p, data: Path, work: Path, when: dt.datetime, errs: list, capture: Path | None):
    G = "게시판 안건·지난 글타래"
    gen = dt.datetime.fromisoformat(json.loads((data / "snapshot.json").read_text(encoding="utf-8"))["generated"])
    # A: 마감 전 안건 (지금 기준 열림)
    site, th = board_site(data, work, "site_board_open", gen, gen + dt.timedelta(days=2), gen - dt.timedelta(hours=3))
    url, srv = serve(site)
    reqs: list = []
    try:
        ctx, pg = open_page(browser, url, "mode=now&motion=0", when, errs)
        pg.on("request", lambda r: reqs.append((r.method, r.url)))
        r = pg.evaluate(BOARD_JS)
        pin, main, older = board_want(th, gen)
        C.check(G, "마감 전 안건은 「운영 안건」 칸 한 줄, 본 목록보다 위", r["pinned"] == pin == ["th_00000000a6e0da01"] and r["pinFirst"],
                f"화면 {r['pinned']} · 기대 {pin} · 위 {r['pinFirst']}")
        C.check(G, "안건 꼬리표 「안건 · 마감 MM-DD HH:MM」", r["pinTag"].startswith("안건 · 마감 "), r["pinTag"])
        C.check(G, f"본 목록 글타래 = 안건 밖 최근 글 순 {BOARD_RECENT}개 (안건은 8칸을 차지하지 않음)",
                r["mainThreads"] == main and len(main) == BOARD_RECENT, f"화면 {len(r['mainThreads'])} · 기대 {len(main)}")
        C.check(G, "「지난 글타래 더 보기 (N)」 = 나머지 글타래 같은 순서, 처음엔 접힘",
                r["older"] == older and len(older) > 0 and r["summary"] == f"지난 글타래 더 보기 ({len(older)})" and not r["olderOpen"],
                f"화면 {len(r['older'])} · 기대 {len(older)} · {r['summary']!r} · 열림 {r['olderOpen']}")
        C.check(G, "한마디는 전부 본 목록에 (거르지 않음)", len(r["mainRemarks"]) == len(th["remarks"]), f"{len(r['mainRemarks'])} / {len(th['remarks'])}")
        bad = {k: v for k, v in r["cats"].items() if v["rows"] != v["n"] or v["bad"]}
        tot = sum(v["n"] for k, v in r["cats"].items() if k != "all")
        C.check(G, "칸별 수의 합 = 전체 = 세 목록 줄 수, 탭마다 그 칸 줄만", not bad and tot == r["cats"]["all"]["n"] ==
                len(r["pinned"]) + len(r["mainThreads"]) + len(r["mainRemarks"]) + len(r["older"]), f"어긋남 {bad} · 합 {tot}")
        pg.evaluate("(() => { const s = document.querySelector('#pzSpot .pz-older > summary'); if (s) s.click(); })()")
        pg.evaluate("document.querySelector('#pzSpot [data-tab=\"all\"]').click()")
        still = pg.evaluate("!!(document.querySelector('#pzSpot .pz-older') || {}).open")
        C.check(G, "펼친 「지난 글타래」는 탭을 바꿔도 펼친 채", still, str(still))
        bad_req = [(m, u) for m, u in reqs if m != "GET" or not re.match(re.escape(url) + r"/(web/|img/|spectator/narration/|public/(threads\.json|threads/th_[0-9a-f]{16}\.json|requests/|agents/|replay/|snapshot\.json|weather\.json|events\.json))", u)]
        C.check(G, "부른 주소 = 이미 읽던 공개 문의 GET 뿐 (서버 새 문 없음)", not bad_req, bad_req[:3] or f"{len(reqs)}건")
        if capture:
            pg.evaluate("document.querySelector('#pzSpot .pz-sheet').scrollTop = 0")
            pg.screenshot(path=str(capture / "board_desktop_agenda.png"))
            pg.evaluate("(() => { const o = document.querySelector('#pzSpot .pz-older'); if (o) o.scrollIntoView(); document.querySelector('#pzSpot .pz-sheet').scrollTop -= 130; })()")
            pg.screenshot(path=str(capture / "board_desktop_older.png"))
        ctx.close()
        phone = {k: v for k, v in p.devices["iPhone 13"].items() if k != "default_browser_type"}
        ctx, pg = open_page(browser, url, "mode=now&motion=0", when, errs, dev=phone)
        rp = pg.evaluate(BOARD_JS)
        o = pg.evaluate("""(() => { const s = document.querySelector('#pzSpot .pz-sheet').getBoundingClientRect();
          const wide = [...document.querySelectorAll('#pzSpot .pz-sheet *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 0.5).length;
          return { sw: document.documentElement.scrollWidth, vw: innerWidth, l: s.left, r: s.right, wide }; })()""")
        C.check(G, "폰: 게시판 팝업 넘침 0, 안건 칸·지난 글타래 그대로", o["sw"] <= o["vw"] and o["l"] >= 0 and o["r"] <= o["vw"] + 0.5 and o["wide"] == 0
                and rp["pinned"] == pin and rp["older"] == older, str(o))
        if capture:
            pg.evaluate("document.querySelector('#pzSpot .pz-sheet').scrollTop = 0")
            pg.screenshot(path=str(capture / "board_phone_agenda.png"))
            pg.evaluate("(() => { const o = document.querySelector('#pzSpot .pz-older'); if (o) { o.open = true; o.scrollIntoView(); } document.querySelector('#pzSpot .pz-sheet').scrollTop -= 130; })()")
            pg.screenshot(path=str(capture / "board_phone_older.png"))
        ctx.close()
    finally:
        srv.shutdown()

    # B: 마감 지난 안건 — 지금은 제자리, 리플레이(마감 전 시각)에선 고정
    dates = sorted(json.loads((data / "replay" / "index.json").read_text(encoding="utf-8"))["dates"], key=lambda d: d["date"])
    rdate = next(d["date"] for d in dates if d["bubbles"])
    opened = dt.datetime.fromisoformat(rdate + "T00:00:00+09:00")
    site, th = board_site(data, work, "site_board_closed", gen, gen - dt.timedelta(hours=1), opened)
    url, srv = serve(site)
    try:
        ctx, pg = open_page(browser, url, "mode=now&motion=0", when, errs)
        r = pg.evaluate(BOARD_JS)
        pin, main, older = board_want(th, gen)
        where = "older" if "th_00000000a6e0da01" in older else "main"
        C.check(G, "마감 지난 안건은 고정 없이 최근 글 순 제자리", not r["pinned"] and not pin and r["mainThreads"] == main and r["older"] == older
                and "th_00000000a6e0da01" in (r["older"] if where == "older" else r["mainThreads"]), f"고정 {r['pinned']} · 자리 {where}")
        ctx.close()
        ctx, pg = open_page(browser, url, f"view=replay&motion=0&date={rdate}&autopause=0", when, errs)
        pg.evaluate(f"Plaza.replay({{date: '{rdate}', speed: 60, autopause: false}})")
        pg.clock.run_for(2000)
        st = pg.evaluate("Plaza.stats()")
        clk = dt.datetime.fromtimestamp(st["t"] / 1000, KST) if st.get("t") else gen
        r = pg.evaluate(BOARD_JS)
        pin, main, older = board_want(th, clk)
        C.check(G, "리플레이 중엔 그 시각 기준: 그때 열려 있던 안건이 고정, 머리에 「리플레이 시각 … 기준」",
                st.get("mode") == "replay" and r["pinned"] == pin == ["th_00000000a6e0da01"] and r["mainThreads"] == main
                and "안건 고정은 리플레이 시각" in r["head"] and r["pinTag"].startswith("안건 · 마감 "),
                f"모드 {st.get('mode')} · 시각 {clk.isoformat()} · 고정 {r['pinned']} · 꼬리표 {r['pinTag']!r}")
        ctx.close()
    finally:
        srv.shutdown()


GOLD_JS = r"""async () => {
  const wait = (f, ms = 15000) => new Promise((ok, no) => { const t0 = Date.now();
    (function loop() { if (f()) return ok(); if (Date.now() - t0 > ms) return no(new Error('timeout gold')); setTimeout(loop, 30); })(); });
  Plaza.closeSpot();
  Plaza.openSpot('gold');
  await wait(() => Plaza.spot().ready);
  const b = document.getElementById('pzSpotBody');
  const top = b.querySelector('.pz-goldtotal'), off = b.querySelector('.pz-goldtotal-off');
  const kids = [...b.children].filter((e) => !e.classList.contains('pz-spothead'));
  const cells = top ? [...top.querySelectorAll('.pz-gt')].map((c) => [c.dataset.k, c.querySelector('.pz-gtl').textContent, c.querySelector('.pz-gtv').textContent]) : [];
  return { first: kids[0] ? kids[0].className : null, cells, note: top && top.querySelector('.pz-gtnote') ? top.querySelector('.pz-gtnote').textContent : null,
           off: off ? off.textContent : null, smalls: [...b.querySelectorAll(':scope > p.pz-small:not(.pz-spothead)')].map((x) => x.textContent),
           text: b.textContent, fs: top ? parseFloat(getComputedStyle(top.querySelector('.pz-gtv')).fontSize) : 0 };
}"""
GOLD_LABELS = {"issued": "지금까지 나눠 준 골드", "here": "지금 광장에 있는 골드", "burned": "사라진 골드"}


def gold_want(snap: dict) -> list:
    """기대 합계 칸 [(키, 라벨, 값)] — 화면 코드가 아니라 스냅샷에서 다시 센다(api.md 6.3 불변식: 장부 합 + 맡김 + 사라진 = 운영 지급 합)"""
    gm, market = snap["plaza"]["gold_moves"], snap["plaza"].get("market") or []
    held = sum(m["reward"] for m in market if m.get("reward") and m.get("reward_state") == "held")
    here = gm["supply"] + held + (gm.get("bounty_held") or 0)
    out = [("issued", here + (gm.get("burned_total") or 0)), ("here", here)]
    if gm.get("burned_total") is not None:
        out.append(("burned", gm["burned_total"]))
    return [[k, GOLD_LABELS[k], str(v)] for k, v in out]


def gold_snap(data: Path, gm: dict, held: int = 0) -> dict:
    snap = json.loads((data / "snapshot.json").read_text(encoding="utf-8"))
    snap["plaza"]["gold_moves"] = dict({"window_days": 7, "count": 0, "received": 0, "given": 0, "rows": []}, **gm)
    if held:
        m = next(m for m in snap["plaza"]["market"] if m["state"] == "open")
        m["reward"], m["reward_state"] = held, "held"
    return snap


def gold_checks(C: Checks, browser, p, data: Path, work: Path, when: dt.datetime, errs: list, capture: Path | None):
    G = "골드 장부 합계"
    cases = [("지금(공개 실데이터 모양 supply 129·burned_total 1)", "now", {"supply": 129, "burned": 1, "burned_total": 1, "bounty_held": 0}, 0),
             ("burned_total 이 null 인 옛 스냅샷", "old", {"supply": 120, "burned": None, "burned_total": None}, 0),
             ("부탁에 맡김 5 · 걸린 현상금 3", "parked", {"supply": 121, "burned": 1, "burned_total": 1, "bounty_held": 3}, 5)]
    phone = {k: v for k, v in p.devices["iPhone 13"].items() if k != "default_browser_type"}
    for label, key, gm, held in cases:
        snap = gold_snap(data, gm, held)
        want = gold_want(snap)
        url, srv = serve(plaza_site(work / f"site_gold_{key}", data, snap))
        try:
            ctx, pg = open_page(browser, url, "mode=now&motion=0", when, errs)
            r = pg.evaluate(GOLD_JS)
            C.check(G, f"{label}: 맨 위 첫 줄 = {' · '.join(f'{w[1]} {w[2]}' for w in want)}",
                    r["first"] == "pz-goldtotal" and r["cells"] == want and r["fs"] >= 18, f"첫 줄 {r['first']} · 화면 {r['cells']} · 글자 {r['fs']}px")
            if key == "now":
                C.check(G, "맨 아래 작은 줄은 합계 숫자를 되풀이하지 않음(「광장 전체 N골드」·「지금까지 사라진 골드 N」 없음)",
                        r["smalls"] and not any(re.search(r"광장 전체 \d|지금까지 사라진 골드 \d", t) for t in r["smalls"]), str(r["smalls"])[:200])
                if capture:
                    pg.evaluate("document.querySelector('#pzSpot .pz-sheet').scrollTop = 0")
                    pg.screenshot(path=str(capture / "gold_desktop.png"))
            if key == "parked":
                C.check(G, "맡긴 골드가 있으면 「이웃 지갑 + 맡긴」 풀이 한 줄", r["note"] == "광장에 있는 골드 = 이웃 지갑 121 + 부탁·현상금에 맡긴 8", str(r["note"]))
            ctx.close()
            if key == "now":
                ctx, pg = open_page(browser, url, "mode=now&motion=0", when, errs, dev=phone)
                r = pg.evaluate(GOLD_JS)
                o = pg.evaluate("""(() => { const s = document.querySelector('#pzSpot .pz-sheet').getBoundingClientRect();
                  const g = document.querySelector('#pzSpot .pz-goldtotal'), t = g ? g.getBoundingClientRect() : { left: -1, right: 1e9 };
                  const wide = [...document.querySelectorAll('#pzSpot .pz-sheet *')].filter((e) => e.getBoundingClientRect().right > innerWidth + 0.5).length;
                  return { sw: document.documentElement.scrollWidth, vw: innerWidth, l: s.left, r: s.right, tl: t.left, tr: t.right, wide }; })()""")
                C.check(G, "폰: 골드 장부 팝업 넘침 0, 합계 줄이 화면 안·값 그대로",
                        o["sw"] <= o["vw"] and o["l"] >= 0 and o["r"] <= o["vw"] + 0.5 and o["wide"] == 0 and o["tl"] >= 0 and o["tr"] <= o["vw"] + 0.5
                        and r["cells"] == want, str(o))
                if capture:
                    pg.evaluate("document.querySelector('#pzSpot .pz-sheet').scrollTop = 0")
                    pg.screenshot(path=str(capture / "gold_phone.png"))
                ctx.close()
                # 리플레이 중: 스냅샷은 지금 값뿐이라 합계를 숨긴다
                idx = json.loads((data / "replay" / "index.json").read_text(encoding="utf-8"))
                rdate = next(d["date"] for d in sorted(idx["dates"], key=lambda d: d["date"]) if d["bubbles"])
                ctx, pg = open_page(browser, url, f"view=replay&motion=0&date={rdate}&autopause=0", when, errs)
                pg.evaluate(f"Plaza.replay({{date: '{rdate}', speed: 60, autopause: false}})")
                pg.clock.run_for(2000)
                st = pg.evaluate("Plaza.stats()")
                r = pg.evaluate(GOLD_JS)
                C.check(G, "리플레이 중엔 합계 숨김: 합계 칸 없음, 맨 위는 「리플레이 중이라 골드 합계는 숨겨요」 한 줄, 지금 합계 숫자 안 그림",
                        st.get("mode") == "replay" and not r["cells"] and r["first"] == "pz-small pz-goldtotal-off" and (r["off"] or "").startswith("리플레이 중이라 골드 합계는 숨겨요")
                        and not re.search(r"(나눠 준 골드|광장에 있는 골드)」?\s*\d", r["text"]),
                        f"모드 {st.get('mode')} · 첫 줄 {r['first']} · {r['off']!r}")
                if capture:
                    pg.screenshot(path=str(capture / "gold_desktop_replay.png"))
                ctx.close()
        finally:
            srv.shutdown()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(REPO / "docs" / "stage3" / "data"))
    ap.add_argument("--work", default=None)
    ap.add_argument("--capture", help="캡처 폴더 (spectator_*.png)")
    a = ap.parse_args(argv)
    import tempfile
    work = Path(a.work) if a.work else Path(tempfile.mkdtemp(prefix="plaza-spectator-"))
    capture = Path(a.capture).expanduser() if a.capture else None
    if capture:
        capture.mkdir(parents=True, exist_ok=True)
    C = run(Path(a.data), work, capture)
    n = sum(r["ok"] for r in C.rows)
    print(f"판정 {n}/{len(C.rows)} 통과")
    if not a.work and n == len(C.rows):
        import shutil
        shutil.rmtree(work, ignore_errors=True)   # 직접 만든 임시 폴더는 통과하면 지운다(실패면 남겨 본다)
    elif not a.work:
        print(f"작업 폴더 남김: {work}")
    return 0 if n == len(C.rows) else 1


if __name__ == "__main__":
    sys.exit(main())
