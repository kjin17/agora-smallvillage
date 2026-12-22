"""계기판 활동·다양성 카드 (spec/snapshot-plaza.md 4.7, 2026-12-23).
헤드리스 Chromium 으로 정적 사본을 띄우고, 기대값은 화면이 아니라 같은 스냅샷·리플레이 파일에서 파이썬으로 다시 센다.

  python3 -m server.tests.dash_cards.check [--data docs/stage3/data] [--work <폴더>]

두 벌을 잰다: 시험 자료 그대로(주 하나·리플레이 4일 — 평소 범위를 못 내는 경우),
지어낸 사본(8주, 앞 두 주는 측정 방식이 다름, 리플레이 목록 28일 — 평소 범위·끊긴 선·진행 중인 주가 다 나오는 경우).

판정
 1. 활동: 큰 숫자 = hourly 합, 막대 24개·마지막이 지금 시간, y 눈금 = 가장 큰 시간 값, 캡션의 「가장 많던 때 HH시 N건」 = 다시 셈
 2. 활동 평소 범위: 리플레이 목록에서 오늘 빼고 최근 28일 날짜별 말풍선 수의 10~90%. 7일 미만이면 줄·알약 없음.
    알약(▲·●·▼) = 지난 24시간 말풍선 행 수(리플레이 파일)와 그 범위 비교
 3. 다양성: 큰 숫자 = round(100 × (1 − 마지막 값)), 「높을수록 다양」, 평소 범위 띠 = 같은 측정 방식의 끝난 주 점수 최소~최대(3주 이상일 때),
    알약 = 그 범위와 비교, 진행 중인 주 = 빈 점·점선·「이번 주」, 측정 방식이 바뀐 곳은 선을 안 잇는다(metrics 1.6)
 4. 내부 용어: 카드 겉(접힌 「어떻게 재나요」 밖)에 측정 방식 이름·「유사도」·「쌍」이 없고, 펼치면 원래 값(평균 유사도)과 방식 이름이 있다
 5. 폰 390: 카드 가로 넘침 0, 눈금 글자끼리 겹침 0·그림 칸 밖으로 나감 0, 눈금 글자 10px 이상
 6. 페이지 오류 0
자 검사: 뒤집지 않은 값(유사도 × 100)은 화면 숫자와 「다름」, 가운데 절반(25~75%) 기준이면 평소 범위가 「다름」.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
import time
from pathlib import Path

from ..stage3_check import DET_FLAGS, REPO, Checks, plaza_site, serve

DESKTOP = dict(viewport={"width": 1280, "height": 1000}, device_scale_factor=1)
PHONE = dict(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
MODEL, OLD = "hash-char3-1024 v1", "old-model v0"


def iso_ms(s: str) -> float:
    return dt.datetime.fromisoformat(s).timestamp() * 1000


def quart(a, q):
    s = sorted(a)
    return s[int(round(q * (len(s) - 1) + 1e-9))] if s else None


def js_round(x: float) -> int:
    import math
    return int(math.floor(x + 0.5))


def score(v):
    return js_round((1 - v) * 100)


def synthetic(snap: dict, index: dict) -> tuple[dict, dict]:
    """8주(앞 둘은 다른 측정 방식, 마지막은 진행 중) + 리플레이 목록 28일 더(오래된 날만이라 파일을 안 읽는다)"""
    s = json.loads(json.dumps(snap))
    gen = dt.date.fromisoformat(s["generated"][:10])
    monday = gen - dt.timedelta(days=gen.weekday())
    vals = [0.30, 0.28, 0.216, 0.234, 0.244, 0.247, 0.230, 0.2354]
    weeks = []
    for i, v in enumerate(vals):
        w = monday - dt.timedelta(weeks=7 - i)
        weeks.append({"week": w.isoformat(), "n_items": 50 + 30 * i, "model": OLD if i < 2 else MODEL, "value": v, "n_pairs": 1000 + i})
    s["plaza"]["dashboard"]["diversity"]["weeks"] = weeks
    ix = json.loads(json.dumps(index))
    first = min(d["date"] for d in ix["dates"])
    old = []
    f0 = dt.date.fromisoformat(first)
    for k in range(28, 0, -1):
        old.append({"date": (f0 - dt.timedelta(days=k)).isoformat(), "bubbles": 5 + (k * 7) % 13, "scenes": 0})
    ix["dates"] = old + ix["dates"]
    return s, ix


def expect(snap: dict, index: dict, data: Path) -> dict:
    gen = snap["generated"]
    D = snap["plaza"]["dashboard"]
    H = D["activity"]["hourly"]
    h0 = int(gen[11:13])
    top = max(H + [0])
    peak = len(H) - 1 - H[::-1].index(top)
    days = [d["bubbles"] for d in index["dates"] if not d.get("season") and d["date"] < gen[:10]][-28:]
    usual = (quart(days, 0.1), quart(days, 0.9)) if len(days) >= 7 else None
    half = (quart(days, 0.25), quart(days, 0.75)) if len(days) >= 7 else None
    lo24 = iso_ms(gen) - 864e5
    b24 = 0
    for d in index["dates"]:
        f = data / "replay" / f"{d['date']}.json"
        if f.exists():
            b24 += sum(1 for e in json.loads(f.read_text(encoding="utf-8"))["events"] if e.get("bubble") and iso_ms(e["at"]) >= lo24)
    act_state = None
    if usual:
        act_state = "up" if b24 > usual[1] else "down" if b24 < usual[0] else "mid"
    weeks = D["diversity"]["weeks"]
    vals = [w for w in weeks if w["value"] is not None]
    last = vals[-1] if vals else None
    out = {"acts": sum(H), "top": top, "peak_h": (h0 - (23 - peak) + 48) % 24, "usual": usual, "half": half, "b24": b24, "act_state": act_state}
    if last:
        going = lambda w: iso_ms(w["week"] + "T00:00:00+09:00") + 7 * 864e5 > iso_ms(gen)
        done = [w for w in vals if w["model"] == last["model"] and w is not last and not going(w)]
        sc = score(last["value"])
        R = (min(score(w["value"]) for w in done), max(score(w["value"]) for w in done)) if len(done) >= 3 else None
        st = None
        if going(last) and last["n_items"] < 20:
            st = "wait"
        elif R:
            st = "up" if sc > R[1] else "down" if sc < R[0] else "mid"
        segs = sum(1 for a, b in zip(weeks, weeks[1:]) if a["value"] is not None and b["value"] is not None and a["model"] == b["model"])
        out.update(score=sc, raw=last["value"], model=last["model"], R=R, div_state=st, segs=segs, going=going(last),
                   broken=any(a["model"] != b["model"] for a, b in zip(vals, vals[1:])), n_dots=len(vals))
    return out


CARD_JS = """() => {
  const cards = [...document.querySelectorAll('#pzDash > .pz-m')];
  const by = (t) => cards.find((c) => c.querySelector('.pz-hd').textContent.trim().startsWith(t));
  const A = by('활동'), V = by('다양성');
  const txt = (el, s) => { const x = el && el.querySelector(s); return x ? x.textContent.trim() : null; };
  const pillOf = (el) => { const p = el && el.querySelector('.pz-pill'); return p ? p.dataset.state : null; };
  const outer = (el) => { const c = el.cloneNode(true); c.querySelectorAll('details, title').forEach((d) => d.remove()); return c.textContent; };
  return {
    acts: A && A.querySelector('[data-acts]') && Number(A.querySelector('[data-acts]').dataset.acts),
    actsText: txt(A, '.pz-v'), bars: A ? A.querySelectorAll('[data-chart=activity] rect').length : 0,
    lastNow: !!(A && A.querySelector('[data-chart=activity] rect:last-of-type.now')),
    ytop: A && txt(A, '.pz-ch-y span'), actCap: A && txt(A, '.pz-cap'), actText: A && A.textContent,
    usual: A && A.querySelector('[data-usual]') ? A.querySelector('[data-usual]').dataset.usual : null, actPill: pillOf(A),
    score: V && V.querySelector('[data-div-score]') ? Number(V.querySelector('[data-div-score]').dataset.divScore) : null,
    scoreText: V && txt(V, '.pz-v'), divText: V && V.textContent, divOuter: V && outer(V), divPill: pillOf(V),
    band: !!(V && V.querySelector('[data-chart=diversity] rect.band')),
    segs: V ? V.querySelectorAll('[data-chart=diversity] svg line:not(.grid):not(.base)').length : 0,
    goingSeg: V ? V.querySelectorAll('[data-chart=diversity] svg line.going').length : 0,
    dots: V ? V.querySelectorAll('.pz-ch-dots i').length : 0,
    goingDot: V ? V.querySelectorAll('.pz-ch-dots i.going').length : 0,
    xr: V && txt(V, '.pz-ch-x .r'), cap: V && txt(V, '.pz-cap'),
  };
}"""

LAYOUT_JS = """() => {
  const out = [];
  for (const c of document.querySelectorAll('#pzDash > .pz-m')) {
    const t = c.querySelector('.pz-hd').textContent.trim();
    if (!t.startsWith('활동') && !t.startsWith('다양성')) continue;
    const cr = c.getBoundingClientRect();
    const over = c.scrollWidth - c.clientWidth;
    let overlap = 0, outside = 0, small = 0;
    for (const ch of c.querySelectorAll('.pz-ch')) {
      const pr = ch.getBoundingClientRect();
      const L = [...ch.querySelectorAll('.pz-ch-x span, .pz-ch-y span')].map((s) => s.getBoundingClientRect());
      for (const s of ch.querySelectorAll('.pz-ch-x span, .pz-ch-y span')) if (parseFloat(getComputedStyle(s).fontSize) < 10) small++;
      for (let i = 0; i < L.length; i++) {
        if (L[i].left < pr.left - 0.5 || L[i].right > pr.right + 0.5) outside++;
        for (let j = i + 1; j < L.length; j++) {
          const a = L[i], b = L[j];
          if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5) overlap++;
        }
      }
    }
    out.push({ t, over, overlap, outside, small, right: cr.right, vw: innerWidth });
  }
  return out;
}"""


def open_page(browser, url, errs, dev=None):
    ctx = browser.new_context(**(dev or DESKTOP), reduced_motion="reduce")
    ctx.add_init_script("try { localStorage.setItem('pz-intro-seen-v2', 'test'); } catch (e) {}")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"{url}/?view=watch&mode=now&motion=0")
    pg.wait_for_function("() => document.querySelector('#pzDash [data-acts]')", timeout=30000)
    return ctx, pg


def judge(C: Checks, K: str, got: dict, E: dict):
    C.check(K, f"활동 큰 숫자 = hourly 합 {E['acts']}", got["acts"] == E["acts"] and got["actsText"].startswith(str(E["acts"])), got["actsText"])
    C.check(K, "막대 24개 · 마지막 = 지금 시간", got["bars"] == 24 and got["lastNow"], f"막대 {got['bars']} · 지금 {got['lastNow']}")
    C.check(K, f"y 눈금 = 가장 큰 시간 값 {E['top']}(0 이면 위 눈금 비움 — 「0」 두 번 아님)", got["ytop"] == (str(E["top"]) if E["top"] else ""), got["ytop"])
    want_cap = f"{E['peak_h']}시 {E['top']}건" if E["top"] else "없음"
    C.check(K, f"캡션 「가장 많던 때 {want_cap}」", want_cap in (got["actCap"] or ""), got["actCap"])
    if E["usual"]:
        C.check(K, f"평소 범위 {E['usual'][0]}~{E['usual'][1]} (28일 10~90%)", got["usual"] == f"{E['usual'][0]}-{E['usual'][1]}", got["usual"])
        C.check(K, "자 검사: 가운데 절반(25~75%) 기준이면 다름", E["half"] != E["usual"], f"절반 {E['half']} · 80% {E['usual']}")
        C.check(K, f"활동 알약 = {E['act_state']} (지난 24시간 말풍선 {E['b24']})", got["actPill"] == E["act_state"] and f"{E['b24']}개" in got["actText"], got["actPill"])
    else:
        C.check(K, "리플레이 목록 7일 미만: 평소 범위 줄·알약 없음", got["usual"] is None and got["actPill"] is None, f"{got['usual']} · {got['actPill']}")
    C.check(K, f"다양성 점수 = 100×(1−{E['raw']}) = {E['score']}", got["score"] == E["score"] and got["scoreText"].startswith(str(E["score"])), got["scoreText"])
    C.check(K, "자 검사: 뒤집지 않은 값(유사도×100)은 화면과 다름", js_round(E["raw"] * 100) != got["score"], f"{js_round(E['raw'] * 100)} vs {got['score']}")
    C.check(K, "방향 글 「높을수록 다양」", "높을수록 다양" in (got["divText"] or ""))
    if E["R"]:
        C.check(K, f"평소 범위 띠 {E['R'][0]}~{E['R'][1]}점", got["band"] and f"{E['R'][0]}~{E['R'][1]}점" in (got["cap"] or ""), got["cap"])
    else:
        C.check(K, "끝난 주 3주 미만: 띠 없음 · 「3주가 쌓이면」", not got["band"] and "3주가 쌓이면" in (got["cap"] or ""), got["cap"])
    C.check(K, f"다양성 알약 = {E['div_state']}", got["divPill"] == E["div_state"], got["divPill"])
    C.check(K, f"선 조각 {E['segs']}개(측정 방식이 바뀐 곳은 안 이음) · 점 {E['n_dots']}개", got["segs"] == E["segs"] and got["dots"] == E["n_dots"], f"선 {got['segs']} · 점 {got['dots']}")
    if E["broken"]:
        C.check(K, "끊긴 곳 안내 글", "선을 끊어요" in (got["cap"] or ""), got["cap"])
    if E["going"]:
        C.check(K, "진행 중인 주: 빈 점 1 · 「이번 주」", got["goingDot"] == 1 and got["xr"] == "이번 주" and (E["segs"] == 0 or got["goingSeg"] == 1), f"빈 점 {got['goingDot']} · {got['xr']} · 점선 {got['goingSeg']}")
    bad = [w for w in ("hash-char", "유사도", "쌍 ", E["model"]) if w in (got["divOuter"] or "")]
    C.check(K, "카드 겉에 내부 용어(측정 방식 이름·유사도·쌍) 없음", not bad, str(bad))


def variants(s2: dict, ix2: dict) -> dict:
    """12-23 검수: 알약 상태(활동 ▲▼, 다양성 ▲▼◷)·빈 상태·이스케이프를 다 지나는 지어낸 사본들. 기대값은 expect() 가 같은 식으로 다시 셈"""
    def cp(x):
        return json.loads(json.dumps(x))
    out = {}
    s, ix = cp(s2), cp(ix2)
    for d in ix["dates"][:28]:
        d["bubbles"] = 0
    out["활동 ▲"] = (s, ix)
    s, ix = cp(s2), cp(ix2)
    for d in ix["dates"][:28]:
        d["bubbles"] = 10000
    out["활동 ▼"] = (s, ix)
    for name, val, n in (("다양성 ▲", 0.10, 80), ("다양성 ▼", 0.45, 80), ("다양성 ◷", 0.2354, 5)):
        s = cp(s2)
        s["plaza"]["dashboard"]["diversity"]["weeks"][-1].update(value=val, n_items=n)
        out[name] = (s, ix2)
    s = cp(s2)
    s["plaza"]["dashboard"]["activity"]["hourly"] = [0] * 24
    s["plaza"]["dashboard"]["diversity"]["weeks"] = []
    out["빈 상태"] = (s, ix2)
    s = cp(s2)
    s["plaza"]["dashboard"]["diversity"]["weeks"][3]["n_items"] = '"><img src=x onerror="window.__xss=1">7'
    out["이스케이프"] = (s, ix2)
    return out


EDGE_JS = """() => { const A = [...document.querySelectorAll('#pzDash > .pz-m')].find((c) => c.querySelector('.pz-hd').textContent.trim().startsWith('활동'));
  const V = [...document.querySelectorAll('#pzDash > .pz-m')].find((c) => c.querySelector('.pz-hd').textContent.trim().startsWith('다양성'));
  const now = A.querySelector('[data-chart=activity] rect.now');
  return {y: [...A.querySelectorAll('.pz-ch-y span')].map((x) => x.textContent), nowH: now ? now.getBoundingClientRect().height : 0,
    divText: V ? V.textContent : '', imgs: V ? V.querySelectorAll('.pz-ch-dots img, .pz-ch-dots *:not(i)').length : 0, xss: window.__xss || null,
    titles: V ? [...V.querySelectorAll('.pz-ch-dots i')].map((i) => i.getAttribute('title')) : []}; }"""


def run(data: Path, work: Path) -> Checks:
    from playwright.sync_api import sync_playwright
    C = Checks()
    snap = json.loads((data / "snapshot.json").read_text(encoding="utf-8"))
    index = json.loads((data / "replay" / "index.json").read_text(encoding="utf-8"))
    s2, ix2 = synthetic(snap, index)
    site = plaza_site(work / "site", data)
    site2 = plaza_site(work / "site_syn", data, s2)
    (site2 / "public" / "replay" / "index.json").write_text(json.dumps(ix2, ensure_ascii=False), encoding="utf-8")
    url, srv = serve(site)
    url2, srv2 = serve(site2)
    errs: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=DET_FLAGS)
            for K, u, S_, I_ in (("시험 자료", url, snap, index), ("지어낸 8주·28일", url2, s2, ix2)):
                ctx, pg = open_page(browser, u, errs)
                judge(C, K, pg.evaluate(CARD_JS), expect(S_, I_, data))
                ctx.close()

            # 12-23 검수: 알약 상태·빈 상태·이스케이프·리플레이 모드
            seen_a, seen_d = set(), set()
            for K, (sv, iv) in variants(s2, ix2).items():
                sv_site = plaza_site(work / f"site_v{abs(hash(K)) % 10**6}", data, sv)
                (sv_site / "public" / "replay" / "index.json").write_text(json.dumps(iv, ensure_ascii=False), encoding="utf-8")
                uv, srv_v = serve(sv_site)
                try:
                    ctx, pg = open_page(browser, uv, errs)
                    got, E = pg.evaluate(CARD_JS), expect(sv, iv, data)
                    edge = pg.evaluate(EDGE_JS)
                    ctx.close()
                finally:
                    srv_v.shutdown()
                if K == "이스케이프":
                    C.check(K, "다양성 점 title 의 글 수 칸도 글자로(요소·스크립트 안 생김)", edge["imgs"] == 0 and edge["xss"] is None
                            and any('<img src=x' in (t or "") for t in edge["titles"]), [edge["imgs"], edge["xss"]])
                    continue
                if K == "빈 상태":
                    C.check(K, "24시간 전부 0: y 눈금 「0」 한 번(위 칸 비움), 지금 칸 점선 막대 높이 5px 이상", edge["y"] == ["", "0"] and edge["nowH"] >= 5, edge)
                    C.check(K, "다양성 주 없음: 「아직 잴 글이 모자라요」, 알약 없음", "아직 잴 글이 모자라요" in edge["divText"] and got["divPill"] is None, got["divPill"])
                    continue
                seen_a.add(got["actPill"]); seen_d.add(got["divPill"])
                C.check(K, f"알약 = 다시 센 기대(활동 {E['act_state']} · 다양성 {E.get('div_state')})",
                        got["actPill"] == E["act_state"] and got["divPill"] == E.get("div_state"), [got["actPill"], got["divPill"]])
            C.check("알약 상태", "지어낸 사본들이 활동 ▲·▼, 다양성 ▲·▼·◷ 를 다 지남", {"up", "down"} <= seen_a and {"up", "down", "wait"} <= seen_d, [seen_a, seen_d])
            K = "리플레이 모드"
            ctx, pg = open_page(browser, url2, errs)
            g_now = pg.evaluate(CARD_JS)
            pg.goto(f"{url2}/?view=watch&mode=replay&motion=0")
            pg.wait_for_function("() => document.querySelector('#pzDash [data-acts]')", timeout=30000)
            g_rp = pg.evaluate(CARD_JS)
            ctx.close()
            keys = ("acts", "score", "actPill", "divPill", "usual", "ytop", "segs", "dots")
            C.check(K, "리플레이 중에도 두 카드는 「지금」 스냅샷 값 그대로(큰 숫자·알약·평소 범위·그림)", all(g_now[k] == g_rp[k] for k in keys),
                    {k: (g_now[k], g_rp[k]) for k in keys if g_now[k] != g_rp[k]})

            K = "펼치기"
            ctx, pg = open_page(browser, url2, errs)
            pg.click("#pzDash .pz-how summary")
            t = pg.evaluate("document.querySelector('#pzDash .pz-how').textContent")
            E = expect(s2, ix2, data)
            C.check(K, "「어떻게 재나요」를 펼치면 평균 유사도 원래 값·측정 방식 이름", f"{E['raw']:.2f}" in t and MODEL in t, t[-80:])
            ctx.close()

            K = "폰 390"
            for u in (url, url2):
                ctx, pg = open_page(browser, u, errs, PHONE)
                L = pg.evaluate(LAYOUT_JS)
                C.check(K, f"두 카드 가로 넘침 0 · 화면 안 ({'시험 자료' if u == url else '지어낸'})", len(L) == 2 and all(x["over"] <= 0 and x["right"] <= x["vw"] for x in L), str(L))
                C.check(K, "눈금 글자 겹침 0 · 그림 칸 밖 0 · 10px 이상", all(x["overlap"] == 0 and x["outside"] == 0 and x["small"] == 0 for x in L), str(L))
                ctx.close()
            K = "PC 1280"
            ctx, pg = open_page(browser, url2, errs)
            L = pg.evaluate(LAYOUT_JS)
            C.check(K, "눈금 글자 겹침 0 · 그림 칸 밖 0 · 가로 넘침 0", len(L) == 2 and all(x["overlap"] == 0 and x["outside"] == 0 and x["over"] <= 0 for x in L), str(L))
            ctx.close()
            browser.close()
    finally:
        srv.shutdown()
        srv2.shutdown()
    C.check("오류", "페이지 오류 0", not errs, "; ".join(errs[:3]))
    return C


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(REPO / "docs" / "stage3" / "data"))
    ap.add_argument("--work", default=None)
    a = ap.parse_args(argv)
    work = Path(a.work) if a.work else Path(tempfile.mkdtemp(prefix="plaza-dashcards-"))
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
