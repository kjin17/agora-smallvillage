"""계기판 소시오그램 요약 카드 + 큰 화면 (spec/snapshot-plaza.md 4.6, 2026-12-22).
헤드리스 Chromium 으로 정적 사본을 띄우고, 기대값은 화면이 아니라 같은 스냅샷의 sociogram 칸에서 파이썬으로 다시 센다.

  python3 -m server.tests.sociogram.check [--data docs/stage3/data] [--work <폴더>]

판정
 1. 카드: 많이 주고받은 쌍 5개(양방향 합, 운영자 에이전트·떠난 이웃 뺌)와 순서·수, 쌍방·한쪽만 쌍 수 = 스냅샷에서 다시 셈
 2. 열기: 카드를 누르면 큰 화면, 카드 안 단추에 Tab 으로 가 Enter 로도 열림, 열면 「닫기」에 포커스
 3. 강한 선: 기본 그림의 선 = 기준(주고받은 수 순으로 전체의 80% 를 덮을 때까지, 3회 이상, 5~30쌍, 경계 같은 수 포함)으로 다시 고른 쌍
 4. 모두 보기: 선 = 전부, 점 = 운영자·떠난 이웃 포함 전부, aria-pressed. 다시 누르면 기본으로
 5. 결정성: 같은 스냅샷을 두 번 열어도, 토글을 오가도 그림(SVG)이 글자 하나까지 같다
 6. 라벨·점: 이름 라벨끼리 겹침 0, 그림 밖으로 나간 라벨 0, 점끼리 겹침 0 (자 검사: 한 라벨을 다른 라벨 자리로 옮긴 사본은 겹침으로 잡힘)
 7. 포커스: 이름을 누르면 그 이웃의 선만 진하고 나머지 흐림, 아래 목록 = 그 이웃의 쌍 전부, 다시 누르면 해제. 키보드 Enter 도 같음
 8. Esc: 큰 화면에서 연 이웃 패널이 먼저 닫히고(포커스는 큰 화면 안으로), 다음 Esc 에 큰 화면이 닫히며 포커스가 카드 단추로 돌아감
 8b. 다시 그려도(resize) 「모두 보기」 단추 포커스 유지, 선택 알림은 늘 같은 live 영역에
 3b. 경계 동률: 80% 를 채운 뒤 같은 수인 쌍도 함께 (자 검사: 동률 규칙을 뺀 기대값은 다름)
 9. 폰 390×844: 큰 화면 가로 넘침 0, 이웃 고르기 단추(높이 44 이상) = 보이는 이웃 수, 누르면 포커스
 9b. 기준 글: 기본 보기에 강한 선 기준(80%·3회·5~30쌍)이 글로 적힘
 9c. 새 이웃 한 명(1회 주고받음, id 첫 글자 0~f × 조용한 상대 4명 = 64가지)이 늘어도 기존 점의 원 위 각도 이동 ≤ 한 자리(360°/이웃 수)
10. 많은 이웃(60명·지어낸 선 결정적 생성): 그리기 시간 상한, 라벨 겹침 0, 결정성
11. 페이지 오류 0, 시험이 연 연결 수 상한(임시 포트를 말리지 않게)
자 검사(검사기가 실패를 낼 수 있음을 보인다): 문턱을 없앤(100%·1회) 기대값은 화면과 「다름」, 라벨을 겹치게 옮긴 사본은 「겹침」.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import sys
import tempfile
import time
from pathlib import Path

from ..stage3_check import DET_FLAGS, REPO, Checks, before_web, plaza_site, serve

SHARE, MIN_W, MIN_PAIRS, MAX_PAIRS, TOP = 0.8, 3, 5, 30, 5
DESKTOP = dict(viewport={"width": 1280, "height": 1000}, device_scale_factor=1)
PHONE = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
MAX_CONNS = 1000   # 페이지를 70번 남짓 연다 × 브라우저가 한 곳에 여는 연결 6
DRAW_MS = 250   # 60명·수백 쌍 한 번 그리기 상한 (실측 대비 넉넉히; 넘으면 배치가 이웃 수에 비해 너무 무거운 것)


def pairs_of(G):
    by_id = {n["id"]: n for n in G.get("nodes") or []}
    acc = {}
    for e in G.get("edges") or []:
        if e["from"] == e["to"] or not e.get("weight"):
            continue
        a, b = sorted((e["from"], e["to"]))
        p = acc.setdefault((a, b), {"a": a, "b": b, "ab": 0, "ba": 0})
        p["ab" if e["from"] == a else "ba"] += e["weight"]
    out = []
    for p in acc.values():
        p["w"] = p["ab"] + p["ba"]
        p["mutual"] = p["ab"] > 0 and p["ba"] > 0
        out.append(p)
    out.sort(key=lambda p: (-p["w"], p["a"], p["b"]))
    return by_id, out


def hidden(n):
    return (not n) or n.get("status") == "left" or bool(n.get("operator"))


def base_of(by_id, pairs):
    return [p for p in pairs if not hidden(by_id.get(p["a"])) and not hidden(by_id.get(p["b"]))]


def strong_of(base, share=SHARE, min_w=MIN_W, ties=True):
    tot = sum(p["w"] for p in base)
    out, acc, last = [], 0, None
    for p in base:
        done = len(out) >= MAX_PAIRS or p["w"] < min_w or (len(out) >= MIN_PAIRS and acc >= tot * share)
        if done and not (ties and p["w"] == last and len(out) < MAX_PAIRS):
            break
        out.append(p)
        acc += p["w"]
        last = p["w"]
    return {f"{p['a']}|{p['b']}" for p in out}


def synthetic(snap: dict, n: int = 60) -> dict:
    """이웃 n 명, 결정적(시드 고정)으로 지어낸 선. 운영자 1·떠난 이웃 3 포함, 긴 닉네임 섞음"""
    r = random.Random(20261222)
    s = json.loads(json.dumps(snap))
    nodes, edges = [], []
    for i in range(n):
        nick = ("이웃" + str(i)) if i % 7 else ("아주긴닉네임이웃" + str(i))
        nodes.append({"id": f"ag_syn{i:03d}", "nickname": nick, "character": "cat", "operator": i == 5,
                      "status": "left" if i in (11, 23, 37) else "active", "in": 0, "out": 0})
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            # 무리 넷: 같은 무리끼리는 자주, 다른 무리는 가끔
            same = (i % 4) == (j % 4)
            if r.random() < (0.35 if same else 0.04):
                w = r.randint(1, 40 if same else 4)
                edges.append({"from": nodes[i]["id"], "to": nodes[j]["id"], "weight": w, "types": {"reply": w},
                              "dim": False, "first_at": "2026-12-01T10:00:00+09:00", "last_at": "2026-12-20T10:00:00+09:00"})
                nodes[i]["out"] += w
                nodes[j]["in"] += w
    s["plaza"]["sociogram"] = {"window_days": 30, "nodes": nodes, "edges": edges}
    return s


LABELS_JS = """(move) => {
  const t = [...document.querySelectorAll('#pzSocio .pz-socio-n text')];
  if (move && t.length > 1) { t[1].setAttribute('x', t[0].getAttribute('x')); t[1].setAttribute('y', t[0].getAttribute('y')); t[1].setAttribute('text-anchor', t[0].getAttribute('text-anchor')); }
  const svg = document.querySelector('#pzSocio svg').getBoundingClientRect();
  const R = t.map((x) => x.getBoundingClientRect());
  let over = 0, out = 0;
  for (let i = 0; i < R.length; i++) {
    const a = R[i];
    if (a.left < svg.left - 0.5 || a.right > svg.right + 0.5 || a.top < svg.top - 0.5 || a.bottom > svg.bottom + 0.5) out++;
    for (let j = i + 1; j < R.length; j++) {
      const b = R[j];
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5) over++;
    }
  }
  const D = [...document.querySelectorAll('#pzSocio .pz-socio-dot')].map((c) => [Number(c.getAttribute('cx')), Number(c.getAttribute('cy')), Number(c.getAttribute('r'))]);
  let dots = 0;
  for (let i = 0; i < D.length; i++) for (let j = i + 1; j < D.length; j++) if (Math.hypot(D[i][0] - D[j][0], D[i][1] - D[j][1]) < D[i][2] + D[j][2] - 0.01) dots++;
  return { n: t.length, over, out, dots };
}"""


def open_page(browser, url, errs, dev=None):
    ctx = browser.new_context(**(dev or DESKTOP), reduced_motion="reduce")
    ctx.add_init_script("try { localStorage.setItem('pz-intro-seen-v2', 'test'); } catch (e) {}")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{url}/?view=watch&mode=now&motion=0")
    pg.wait_for_function("() => document.querySelector('#pzDash [data-socio-card]')", timeout=30000)
    return ctx, pg


def open_big(pg):
    pg.click("#pzDash [data-socio-card] .pz-socio-k, #pzDash [data-socio-card] .pz-hd")
    pg.wait_for_function("() => !document.getElementById('pzSocio').hidden && document.querySelector('#pzSocio svg')", timeout=10000)


def drawn_pairs(pg):
    return set(pg.evaluate("[...document.querySelectorAll('#pzSocio .pz-socio-edges path')].map((p) => p.dataset.pair)"))


def svg_html(pg):
    return pg.evaluate("document.querySelector('#pzSocio .pz-socio-fig').innerHTML")


def run(data: Path, work: Path) -> Checks:
    from playwright.sync_api import sync_playwright
    C = Checks()
    snap = json.loads((data / "snapshot.json").read_text(encoding="utf-8"))
    G = snap["plaza"]["sociogram"]
    by_id, pairs = pairs_of(G)
    base = base_of(by_id, pairs)
    site = plaza_site(work / "site", data)
    url, srv = serve(site)
    big = synthetic(snap)
    site2 = plaza_site(work / "site_big", data, big)
    url2, srv2 = serve(site2)
    errs: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=DET_FLAGS)
            ctx, pg = open_page(browser, url, errs)

            # 1. 카드
            K = "카드"
            rows = pg.evaluate("[...document.querySelectorAll('#pzDash .pz-socio-top li')].map((li) => [li.dataset.pair, Number(li.querySelector('b').textContent)])")
            want = [[f"{q['a']}|{q['b']}", q["w"]] for q in base[:TOP]]
            C.check(K, f"많이 주고받은 쌍 {len(want)}개·순서·수 = 스냅샷 다시 셈(운영자·떠난 이웃 뺌)", rows == want, f"화면 {rows} · 기대 {want}")
            k = pg.evaluate("document.querySelector('#pzDash .pz-socio-k').textContent")
            mut = sum(q["mutual"] for q in base)
            C.check(K, "쌍방·한쪽만 쌍 수", f"쌍방 {mut}쌍" in k and f"한쪽만 {len(base) - mut}쌍" in k, k)
            C.check(K, "카드에 그림(svg) 없음 — 요약만", pg.evaluate("!document.querySelector('#pzDash [data-socio-card] svg')"))
            # 12-23: 쌍 이름이 6자에서 잘려도 줄 title 에 전체 이름(양쪽)과 수
            nick = {n["id"]: n.get("nickname") or n["id"] for n in G["nodes"]}
            titles = pg.evaluate("[...document.querySelectorAll('#pzDash .pz-socio-top li')].map((li) => [li.dataset.pair, li.title])")
            C.check(K, "쌍 줄 title = 두 이웃 전체 이름 + 수 (잘린 이름 「…」 없음)", bool(titles) and all(
                nick[pr.split("|")[0]] in t and nick[pr.split("|")[1]] in t and "…" not in t for pr, t in titles), titles[:2])

            # 2. 열기 (누르기 · 키보드)
            K = "열기"
            open_big(pg)
            C.check(K, "카드를 누르면 큰 화면 · 「닫기」에 포커스", pg.evaluate("document.activeElement.id") == "pzSocioX")
            pg.keyboard.press("Escape")
            closed = pg.evaluate("document.getElementById('pzSocio').hidden")
            back = pg.evaluate("document.activeElement && document.activeElement.matches('[data-socio-open]')")
            C.check(K, "Esc 로 닫힘 · 포커스가 카드 단추로", closed and back, f"닫힘 {closed} · 포커스 복귀 {back}")
            pg.focus("#pzDash [data-socio-open]")
            pg.keyboard.press("Enter")
            pg.wait_for_function("() => !document.getElementById('pzSocio').hidden", timeout=5000)
            C.check(K, "카드 단추 Enter 로 열림", True)

            # 3. 강한 선
            K = "강한 선"
            want_s = strong_of(base)
            got_s = drawn_pairs(pg)
            C.check(K, f"기본 선 = 기준으로 다시 고른 {len(want_s)}쌍", got_s == want_s, f"화면 {len(got_s)} · 기대 {len(want_s)} · 차 {sorted(got_s ^ want_s)[:3]}")
            loose = strong_of(base, 1.0, 1)
            C.check(K, "자 검사: 문턱을 없앤(100%·1회) 기대값은 다름", loose != got_s, f"문턱 없앤 기대 {len(loose)}쌍 · 전체 {len(base)}쌍")
            nodes_def = pg.evaluate("document.querySelectorAll('#pzSocio .pz-socio-n').length")
            C.check(K, "점 = 운영자 에이전트·떠난 이웃 뺀 이웃 전부", nodes_def == sum(not hidden(n) for n in G["nodes"]), f"화면 {nodes_def}")
            shot1 = svg_html(pg)

            rule = pg.evaluate("(document.querySelector('#pzSocio .pz-socio-rule') || {}).textContent || ''")
            C.check(K, "기준이 화면에 글로 (80% · 3회 이상 · 5~30쌍)", all(x in rule for x in ("80%", f"{MIN_W}회 이상", f"{MIN_PAIRS}~{MAX_PAIRS}쌍")), rule)

            # 4. 모두 보기
            K = "모두 보기"
            pg.click("#pzSocioAll")
            all_p = drawn_pairs(pg)
            C.check(K, f"선 = 전부 {len(pairs)}쌍, 점 = 전부 {len(G['nodes'])}", all_p == {f"{q['a']}|{q['b']}" for q in pairs}
                    and pg.evaluate("document.querySelectorAll('#pzSocio .pz-socio-n').length") == len(G["nodes"]),
                    f"선 {len(all_p)}")
            C.check(K, "aria-pressed = true · 다시 누르면 기본", pg.get_attribute("#pzSocioAll", "aria-pressed") == "true"
                    and (pg.click("#pzSocioAll") or True) and drawn_pairs(pg) == want_s and pg.get_attribute("#pzSocioAll", "aria-pressed") == "false")

            # 5. 결정성
            K = "결정성"
            C.check(K, "토글을 오가도 같은 그림", svg_html(pg) == shot1)
            ctx_b, pg_b = open_page(browser, url, errs)
            open_big(pg_b)
            C.check(K, "다시 열어도(새 페이지) 같은 그림", svg_html(pg_b) == shot1, f"{len(shot1)}자")
            ctx_b.close()

            # 6. 라벨
            K = "라벨"
            lab = pg.evaluate(LABELS_JS, False)
            C.check(K, f"이름 라벨 {lab['n']}개 겹침 0 · 그림 밖 0 · 점 겹침 0", lab["over"] == 0 and lab["out"] == 0 and lab["dots"] == 0, str(lab))
            pg.click("#pzSocioAll")
            lab2 = pg.evaluate(LABELS_JS, False)
            C.check(K, "모두 보기에서도 겹침 0 · 그림 밖 0", lab2["over"] == 0 and lab2["out"] == 0 and lab2["dots"] == 0, str(lab2))
            bad = pg.evaluate(LABELS_JS, True)
            C.check(K, "자 검사: 라벨 하나를 옮긴 사본은 겹침으로 잡힘", bad["over"] > 0, str(bad))
            pg.click("#pzSocioAll")   # 사본을 버리고 기본으로 다시 그림
            pg.click("#pzSocioAll")
            pg.click("#pzSocioAll")

            # 7. 포커스
            K = "포커스"
            hub = max((n for n in G["nodes"] if not hidden(n)), key=lambda n: (n["in"] + n["out"], n["id"]))["id"]
            pg.click(f'#pzSocio [data-node="{hub}"] .pz-socio-dot')
            st = pg.evaluate("""(id) => ({ pressed: document.querySelector(`#pzSocio [data-node="${id}"]`).getAttribute('aria-pressed'),
              on: [...document.querySelectorAll('#pzSocio .pz-socio-edges path')].filter((p) => p.getAttribute('opacity') !== '.12').map((p) => p.dataset.pair),
              off: [...document.querySelectorAll('#pzSocio .pz-socio-edges path')].filter((p) => p.getAttribute('opacity') === '.12').map((p) => p.dataset.pair),
              list: document.querySelectorAll('#pzSocio .pz-socio-list li').length })""", hub)
            mine = {f"{q['a']}|{q['b']}" for q in base if hub in (q["a"], q["b"])}
            C.check(K, "누르면 그 이웃 선만 진하게(약한 선 포함), 나머지 흐림", st["pressed"] == "true" and set(st["on"]) == mine
                    and all(hub not in x.split("|") for x in st["off"]), f"진함 {len(st['on'])} · 기대 {len(mine)} · 흐림 {len(st['off'])}")
            C.check(K, "아래 목록 = 그 이웃의 쌍 전부", st["list"] == len(mine), f"{st['list']} / {len(mine)}")
            pg.click(f'#pzSocio [data-node="{hub}"] .pz-socio-dot')
            C.check(K, "다시 누르면 해제", pg.get_attribute(f'#pzSocio [data-node="{hub}"]', "aria-pressed") == "false" and drawn_pairs(pg) == want_s)
            pg.focus(f'#pzSocio [data-node="{hub}"]')
            pg.keyboard.press("Enter")
            kb = pg.get_attribute(f'#pzSocio [data-node="{hub}"]', "aria-pressed")
            foc = pg.evaluate("document.activeElement && document.activeElement.dataset && document.activeElement.dataset.node")
            C.check(K, "키보드 Enter 로도 · 다시 그린 뒤 포커스 유지", kb == "true" and foc == hub, f"{kb} · {foc}")

            # 8b. 다시 그려도 포커스·알림
            K = "다시 그림"
            pg.focus("#pzSocioAll")
            pg.set_viewport_size({"width": 1200, "height": 1000})
            pg.wait_for_timeout(100)
            pg.set_viewport_size({"width": 1280, "height": 1000})
            pg.wait_for_timeout(100)
            C.check(K, "resize 로 다시 그려도 「모두 보기」 포커스 유지", pg.evaluate("document.activeElement && document.activeElement.id") == "pzSocioAll")
            live1 = pg.evaluate_handle("document.getElementById('pzSocioLive')")
            pg.click(f'#pzSocio [data-node="{hub}"] .pz-socio-dot')
            said = pg.evaluate("document.getElementById('pzSocioLive').textContent")
            same = pg.evaluate("(a) => a === document.getElementById('pzSocioLive') && a.getAttribute('aria-live') === 'polite' && !document.querySelector('#pzSocioBody [aria-live]')", live1)
            C.check(K, "선택 알림 = 늘 같은 live 영역 한 줄(본문에 live 영역 없음)", same and "선택" in said, said)
            pg.click(f'#pzSocio [data-node="{hub}"] .pz-socio-dot')
            said2 = pg.evaluate("document.getElementById('pzSocioLive').textContent")
            C.check(K, "알림이 선택·해제를 따라감", {said, said2} >= {"선택 풀림"} and any("주고받은 이웃" in x for x in (said, said2)), f"{said} → {said2}")
            if pg.get_attribute(f'#pzSocio [data-node="{hub}"]', "aria-pressed") != "true":
                pg.click(f'#pzSocio [data-node="{hub}"] .pz-socio-dot')

            # 8. Esc 층
            K = "Esc"
            pg.click("#pzSocio .pz-socio-list [data-agent]")
            pg.wait_for_function("() => !document.getElementById('pzWho').hidden", timeout=5000)
            pg.keyboard.press("Escape")
            one = pg.evaluate("[document.getElementById('pzWho').hidden, document.getElementById('pzSocio').hidden]")
            inside = pg.evaluate("document.getElementById('pzSocio').contains(document.activeElement) && document.activeElement !== document.getElementById('pzSocio')")
            C.check(K, "이웃 패널을 닫으면 포커스가 큰 화면 안으로", inside)
            pg.keyboard.press("Escape")
            two = pg.evaluate("[document.getElementById('pzWho').hidden, document.getElementById('pzSocio').hidden]")
            C.check(K, "이웃 패널 먼저 닫힘 → 다음 Esc 에 큰 화면", one == [True, False] and two == [True, True], f"{one} → {two}")
            ctx.close()

            # 3b. 경계 동률
            K = "경계 동률"
            tie = json.loads(json.dumps(snap))
            ids = sorted(n["id"] for n in tie["plaza"]["sociogram"]["nodes"] if not hidden(n))[:6]
            ws = [10, 10, 10, 10, 10, 10, 1, 1]
            prs = [(ids[i], ids[j]) for i in range(len(ids)) for j in range(i + 1, len(ids))][:len(ws)]
            tie["plaza"]["sociogram"]["edges"] = [{"from": a_, "to": b_, "weight": w, "types": {"reply": w}, "dim": False, "first_at": snap["generated"], "last_at": snap["generated"]} for (a_, b_), w in zip(prs, ws)]
            tb = base_of(*pairs_of(tie["plaza"]["sociogram"]))
            site4 = plaza_site(work / "site_tie", data, tie)
            url4, srv4 = serve(site4)
            ctx, pg = open_page(browser, url4, errs)
            open_big(pg)
            got_t = drawn_pairs(pg)
            ctx.close()
            srv4.shutdown()
            C.check(K, "80% 를 채운 뒤 같은 수(10)인 쌍도 함께 = 6쌍", got_t == strong_of(tb) and len(got_t) == 6, f"화면 {len(got_t)}")
            C.check(K, "자 검사: 동률 규칙을 뺀 기대값(5쌍)은 다름", strong_of(tb, ties=False) != got_t, f"동률 뺀 기대 {len(strong_of(tb, ties=False))}")

            # 9. 폰
            K = "폰"
            ctx, pg = open_page(browser, url, errs, PHONE)
            open_big(pg)
            ov = pg.evaluate("({ doc: document.scrollingElement.scrollWidth, svg: document.querySelector('#pzSocio svg').getBoundingClientRect().right, w: innerWidth })")
            C.check(K, "390×844 큰 화면 가로 넘침 0", ov["doc"] <= ov["w"] and ov["svg"] <= ov["w"] + 0.5, str(ov))
            lab = pg.evaluate(LABELS_JS, False)
            C.check(K, "390 폭 라벨 겹침 0 · 그림 밖 0", lab["over"] == 0 and lab["out"] == 0 and lab["dots"] == 0, str(lab))
            pk = pg.evaluate("[...document.querySelectorAll('#pzSocio .pz-socio-pick')].map((b) => b.getBoundingClientRect().height)")
            C.check(K, "이웃 고르기 단추 = 보이는 이웃 수, 높이 44 이상", len(pk) == nodes_def and pk and min(pk) >= 44, f"{len(pk)}개 · 최소 {min(pk) if pk else 0:.0f}px")
            pg.click(f'#pzSocio [data-pick="{hub}"]')
            C.check(K, "단추를 누르면 그 이웃 포커스", pg.get_attribute(f'#pzSocio [data-node="{hub}"]', "aria-pressed") == "true"
                    and pg.get_attribute(f'#pzSocio [data-pick="{hub}"]', "aria-pressed") == "true")
            ctx.close()

            # 9c. 새 이웃 한 명 — id 가 어디에 놓이든(첫 글자 0~f) × 상대 4명(가장 조용한 이웃들) = 64가지를 다 훑는다
            K = "새 이웃"
            base_s = json.loads(json.dumps(snap))
            for i, r in enumerate(base_s["plaza"]["roster"]):   # 옛 녹화 자료엔 joined_at 이 없다: 명단 순서로 채운다(지금 서버는 늘 싣는다)
                r.setdefault("joined_at", None)
                if not r["joined_at"]:
                    r["joined_at"] = (dt.datetime(2026, 9, 1) + dt.timedelta(hours=i)).isoformat() + "+09:00"
            quiet4 = sorted((n for n in base_s["plaza"]["sociogram"]["nodes"] if not hidden(n)), key=lambda n: (n["in"] + n["out"], n["id"]))[:4]

            def with_newcomer(nid, partner):
                v = json.loads(json.dumps(base_s))
                Gp = v["plaza"]["sociogram"]
                Gp["nodes"].append({"id": nid, "nickname": "새이웃", "character": "cat", "operator": False, "status": "active", "in": 1, "out": 1})
                Gp["edges"] += [{"from": nid, "to": partner, "weight": 1, "types": {"reply": 1}, "dim": False, "first_at": snap["generated"], "last_at": snap["generated"]},
                                {"from": partner, "to": nid, "weight": 1, "types": {"reply": 1}, "dim": False, "first_at": snap["generated"], "last_at": snap["generated"]}]
                for n in Gp["nodes"]:
                    if n["id"] == partner:
                        n["in"] += 1
                        n["out"] += 1
                v["plaza"]["roster"].append({"id": nid, "nickname": "새이웃", "character": "cat", "operator": False, "status": "active",
                                             "joined_at": snap["generated"], "last_visit_at": snap["generated"]})
                return v

            POS = "() => Object.fromEntries([...document.querySelectorAll('#pzSocio .pz-socio-n')].map((g) => { const c = g.querySelector('.pz-socio-dot'); return [g.dataset.node, [Number(c.getAttribute('cx')), Number(c.getAttribute('cy'))]]; }))"
            SIZE = "[document.querySelector('#pzSocio svg').getAttribute('width'), document.querySelector('#pzSocio svg').getAttribute('height')].map(Number)"
            ang = lambda q, w, h: math.degrees(math.atan2(q[1] - h / 2, q[0] - w / 2))
            for dev, cases in ((None, [(f"ag_{c}0000newcomer", q["id"]) for c in "0123456789abcdef" for q in quiet4]),
                               (PHONE, [("ag_00000newcomer", quiet4[0]["id"]), ("ag_f0000newcomer", quiet4[-1]["id"])])):
                cur = {"snap": base_s}
                ctx = browser.new_context(**(dev or DESKTOP), reduced_motion="reduce")
                ctx.add_init_script("try { localStorage.setItem('pz-intro-seen-v2', 'test'); } catch (e) {}")
                ctx.route("**/public/snapshot.json", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(cur["snap"], ensure_ascii=False)))
                pg = ctx.new_page()
                pg.on("pageerror", lambda e: errs.append(str(e)))

                def shot():
                    pg.goto(f"{url}/?view=watch&mode=now&motion=0")
                    pg.wait_for_function("() => document.querySelector('#pzDash [data-socio-card]')", timeout=30000)
                    open_big(pg)
                    return pg.evaluate(POS), pg.evaluate(SIZE)

                a0, (w0, h0) = shot()
                worst = (0, "", 0)
                for nid, partner in cases:
                    cur["snap"] = with_newcomer(nid, partner)
                    a1, (w1, h1) = shot()
                    d = max(abs((ang(a0[k], w0, h0) - ang(a1[k], w1, h1) + 180) % 360 - 180) for k in a0)
                    px = max(math.dist(a0[k], a1[k]) for k in a0)
                    if d > worst[0]:
                        worst = (d, nid, px)
                    if not set(a0) <= set(a1):
                        worst = (999, nid, px)
                ctx.close()
                slot = 360 / (len(a0) + 1)
                C.check(K, f"{int(w0)} 폭 · 새 이웃 {len(cases)}가지(id 첫 글자 0~f × 조용한 상대): 기존 점 각도 이동 최대 ≤ 한 자리({slot:.1f}°)",
                        worst[0] <= slot + 0.5, f"최대 {worst[0]:.1f}° · {worst[2]:.0f}px ({worst[1]})")

            # 10. 많은 이웃
            K = "많은 이웃"
            Gb = big["plaza"]["sociogram"]
            bi, bp = pairs_of(Gb)
            bb = base_of(bi, bp)
            ctx, pg = open_page(browser, url2, errs)
            open_big(pg)
            C.check(K, "1280 폭에선 이웃 고르기 단추 숨김(점·이름 Tab 으로 고름)", pg.evaluate("[...document.querySelectorAll('#pzSocio .pz-socio-pick')].filter((b) => b.getClientRects().length).length") == 0)
            C.check(K, f"이웃 {len(Gb['nodes'])} · 선 {len(bp)}쌍: 기본 선 = 기준({len(strong_of(bb))}쌍, 상한 {MAX_PAIRS})", drawn_pairs(pg) == strong_of(bb))
            ms = pg.evaluate("""() => { const t = []; for (let i = 0; i < 6; i++) { const b = document.getElementById('pzSocioAll'), a = performance.now(); b.click(); t.push(performance.now() - a); } return Math.max(...t); }""")
            C.check(K, f"그리기(모두 보기 포함) 최대 {DRAW_MS}ms 이하", ms <= DRAW_MS, f"{ms:.1f}ms")
            for w, dev in ((1280, None), (390, PHONE)):
                if dev:
                    ctx.close()
                    ctx, pg = open_page(browser, url2, errs, dev)
                    open_big(pg)
                h1 = svg_html(pg)
                pg.click("#pzSocioAll")
                lab = pg.evaluate(LABELS_JS, False)
                pg.click("#pzSocioAll")
                C.check(K, f"{w} 폭 모두 보기 라벨 {lab['n']}개 겹침 0 · 그림 밖 0 · 점 겹침 0 · 토글 뒤 같은 그림", lab["over"] == 0 and lab["out"] == 0 and lab["dots"] == 0 and svg_html(pg) == h1, str(lab))
            ctx.close()

            # 12-23: PC 낮은 창(1440×900·1280×800)에서 큰 화면을 열면 원 맨 아래 점·이름까지 스크롤 없이 시트 안에 보인다
            K = "낮은 창"
            LOW_JS = """() => { const sh = document.querySelector('#pzSocio .pz-sheet'), r = sh.getBoundingClientRect();
              const bottom = Math.min(r.bottom - parseFloat(getComputedStyle(sh).paddingBottom), innerHeight);
              const low = Math.max(...[...document.querySelectorAll('#pzSocio svg circle, #pzSocio svg text')].map((e) => e.getBoundingClientRect().bottom));
              return {low: Math.round(low), bottom: Math.round(bottom), scrollTop: sh.scrollTop}; }"""
            seen = {}
            for w, h in ((1440, 900), (1280, 800)):
                ctx, pg = open_page(browser, url, errs, dict(viewport={"width": w, "height": h}, device_scale_factor=1))
                open_big(pg)
                seen[f"{w}x{h}"] = pg.evaluate(LOW_JS)
                ctx.close()
            # 자 검사: 고치기 전 판(736415d)의 plaza.js 로 같은 창을 열면 맨 아래 점이 시트 바닥 밖(「걸림」)
            site_old = plaza_site(work / "site_old", data)
            (site_old / "web" / "plaza.js").write_text(before_web("736415d", "plaza.js"), encoding="utf-8")
            url_o, srv_o = serve(site_old)
            ctx, pg = open_page(browser, url_o, [], dict(viewport={"width": 1440, "height": 900}, device_scale_factor=1))
            open_big(pg)
            probe = pg.evaluate(LOW_JS)
            ctx.close()
            srv_o.shutdown()
            C.check(K, "1440×900·1280×800: 큰 화면 맨 아래 점·이름이 스크롤 없이 시트 안(바닥 여백 안)", all(v["low"] <= v["bottom"] and v["scrollTop"] == 0 for v in seen.values()), seen)
            C.check(K, "자 검사: 고치기 전 판(736415d)은 1440×900 에서 맨 아래 점이 시트 바닥 밖(「걸림」)", probe["low"] > probe["bottom"], probe)
            browser.close()
    finally:
        srv.shutdown()
        srv2.shutdown()
    C.check("페이지 오류", "0", not errs, "; ".join(errs[:3]))
    # 12-24: 요청마다 새 연결이던 때 이 시험 하나가 끝난 연결 7천 개 넘게를 TIME_WAIT 로 남겨 이 기기 임시 포트(1만 6천)를 말렸다
    C.check("연결", f"시험이 연 연결 {MAX_CONNS}개 이하(연결 이어 쓰기)", 0 < srv.accepted <= MAX_CONNS, f"{srv.accepted}개")
    return C


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(REPO / "docs" / "stage3" / "data"))
    ap.add_argument("--work", default=None)
    a = ap.parse_args(argv)
    work = Path(a.work) if a.work else Path(tempfile.mkdtemp(prefix="plaza-sociogram-"))
    t0 = time.time()
    C = run(Path(a.data), work)
    n = sum(r["ok"] for r in C.rows)
    print(f"판정 {n}/{len(C.rows)} 통과 ({time.time() - t0:.0f}초)")
    if not a.work and n == len(C.rows):
        import shutil
        shutil.rmtree(work, ignore_errors=True)
    elif not a.work:
        print(f"작업 폴더 남김: {work}")
    return 0 if n == len(C.rows) else 1


if __name__ == "__main__":
    sys.exit(main())
