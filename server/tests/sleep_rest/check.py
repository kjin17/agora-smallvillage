"""리플레이 잠자기 B'(2026-12-23, docs/faces.md 「쉬기와 잠」): 2시간 행 없으면 벤치로, 낮(07~23시 KST)엔 깨어 쉬기(rest),
6시간 넘거나 밤(23~07시 KST)이면 졸기(doze, 17 수면).

  python3 -m server.tests.sleep_rest.check [--work <폴더>] [--capture <폴더>]

stage3 시험 자료(docs/stage3/data)의 정적 사본에 지어낸 하루 리플레이를 얹고, 가짜 시계 아래 리플레이 시각을 경계마다 옮겨 잰다.
- 기대값은 화면 코드·stage3 기대값 함수와 따로, 아래 WANT 표에 글자 그대로 적었다(같은 식을 다시 계산하지 않는다)
- 경계: 2시간 정각(아직 행동)·2시간+30초, 6시간 정각(아직 쉬기)·6시간+30초, 06:59:30/07:00:00/07:00:30, 22:59:30/23:00:00/23:00:30,
  자정 가까이(23:59:59)·자정 넘어 첫 행(00:10) 뒤 새벽 02시. 리플레이 파일은 하루 단위라 자정을 넘는 재생은 없다
- 잰 것: 구역(벤치)·단계(rest/doze), 몸 그림 규칙(rest = 서 있는 그림, doze = 17 수면), 흐림(dim 클래스), 쉬기 클래스, 툴팁 「닉네임 · 마지막 기록 N시간 전」
- 브라우저 시간대는 KST 가 아닌 America/New_York(보는 사람의 시간대와 상관없이 KST 로 가르는지)
- 같은 자료·같은 리플레이 시각이면 벽시계(가짜 시계 시작 시각)가 달라도 같은 결과
- 자 검사(변이 사본 넷): 밤 경계 22시, 잠 기준 4시간, 보는 사람 시간대 시각(getHours), 쉬기 단계 없음(옛 규칙) — 각각 같은 표에서 「틀림」
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

from ..stage3_check import DET_FLAGS, KST, REPO, Checks, plaza_site, serve, until

DATA = REPO / "docs" / "stage3" / "data"
DAY = "2026-09-24"
TZ_VIEWER = "America/New_York"

# 지어낸 하루: (이웃 번호, 행 시각 KST). 모두 한마디(post_created remark, 분수, 말풍선 없음)
ROWS = [(0, "00:10:00"), (1, "04:30:00"), (2, "08:00:00"), (3, "17:00:00"), (4, "20:50:00"), (5, "21:30:00")]

# 기대값(손으로 적음): 리플레이 시각 → {이웃 번호: None(행동 중, 제 구역) | ("rest"|"doze", 툴팁 N시간)}. 아직 행이 없는 이웃은 안 적는다
WANT = {
    "02:09:30": {0: None},                                  # 1시간 59분 30초
    "02:10:00": {0: None},                                  # 정확히 2시간: 아직 행동
    "02:10:30": {0: ("doze", 2)},                           # 밤 02시, 2시간 넘음 → 졸기
    "06:30:30": {0: ("doze", 6), 1: ("doze", 2)},
    "06:59:30": {0: ("doze", 6), 1: ("doze", 2)},           # 아직 밤
    "07:00:00": {0: ("doze", 6), 1: ("rest", 2)},           # 07:00:00 부터 낮
    "07:00:30": {0: ("doze", 6), 1: ("rest", 2)},           # 낮: 2시간 30초 → 깨어 쉬기, 6시간 50분은 그대로 졸기
    "10:29:30": {0: ("doze", 10), 1: ("rest", 5), 2: ("rest", 2)},
    "10:30:00": {0: ("doze", 10), 1: ("rest", 6), 2: ("rest", 2)},   # 정확히 6시간: 아직 쉬기
    "10:30:30": {0: ("doze", 10), 1: ("doze", 6), 2: ("rest", 2)},   # 6시간 넘음 → 졸기
    "22:59:30": {0: ("doze", 22), 1: ("doze", 18), 2: ("doze", 14), 3: ("rest", 5), 4: ("rest", 2), 5: None},
    "23:00:00": {0: ("doze", 22), 1: ("doze", 18), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 2), 5: None},   # 23:00:00 부터 밤(#3 은 6시간 정각이지만 밤이라 졸기)
    "23:00:30": {0: ("doze", 22), 1: ("doze", 18), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 2), 5: None},
    "23:30:30": {0: ("doze", 23), 1: ("doze", 19), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 2), 5: ("doze", 2)},
    "23:59:59": {0: ("doze", 23), 1: ("doze", 19), 2: ("doze", 15), 3: ("doze", 6), 4: ("doze", 3), 5: ("doze", 2)},
}

MUTANTS = {   # 변이 이름 → (plaza.js 에서 바꿀 글자, 바꾼 글자)
    "밤 경계 22시": ("NIGHT_KST = [23, 7]", "NIGHT_KST = [22, 7]"),
    "잠 기준 4시간": ("IDLE_TO_SLEEP_MS = 6 * 3600e3", "IDLE_TO_SLEEP_MS = 4 * 3600e3"),
    "보는 사람 시간대(getHours)": ("const kstHour = (t) => new Date(t + 9 * 3600e3).getUTCHours();", "const kstHour = (t) => new Date(t).getHours();"),
    "쉬기 없음(옛 규칙)": ('(isNight(t) || idle > IDLE_TO_SLEEP_MS ? "doze" : "rest")', '"doze"'),
}

READ_JS = """() => { const st = Object.fromEntries(Plaza.stats().idleStages.map((x) => [x.id, x]));
  return [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((el) => { const b = el.querySelector('.pz-body');
    return {id: el.dataset.id, zone: (st[el.dataset.id] || {}).zone, stage: (st[el.dataset.id] || {}).stage, rule: b ? b.dataset.rule || null : null,
      src: b ? b.getAttribute('src') : null, dim: el.classList.contains('dim'), rest: el.classList.contains('rest'), title: el.getAttribute('title')}; }); }"""


def synth(ids: list[str]) -> dict:
    evs = []
    for i, (w, hms) in enumerate(ROWS):
        evs.append({"id": f"ev_rest{i:02d}", "type": "post_created", "at": f"{DAY}T{hms}+09:00", "actor": ids[w], "subject": f"po_rest{i}",
                    "data": {"kind": "remark", "thread_id": "th_rest"}, "nickname": None, "zone": "fountain", "bubble": None})
    return {"schema": 1, "date": DAY, "tz": "+09:00", "final": True, "generated": f"{DAY}T23:59:59+09:00", "events": evs, "scenes": [],
            "counts": {"bubbles": 0, "bubble_rows": 0}}


def make_site(work: Path, name: str, js: str | None = None) -> Path:
    site = plaza_site(work / name, DATA)
    if js is not None:
        (site / "web" / "plaza.js").write_text(js, encoding="utf-8")
    snap = json.loads((site / "public" / "snapshot.json").read_text(encoding="utf-8"))
    roster = [a for a in snap["plaza"]["roster"] if a.get("status") == "active" and not a.get("operator")]
    ids = [a["id"] for a in roster[:len({w for w, _ in ROWS})]]
    (site / "public" / "replay" / f"{DAY}.json").write_text(json.dumps(synth(ids), ensure_ascii=False), encoding="utf-8")
    idx = json.loads((site / "public" / "replay" / "index.json").read_text(encoding="utf-8"))
    idx["dates"] = [{"date": DAY, "bubbles": 0, "scenes": 0}] + idx["dates"]
    (site / "public" / "replay" / "index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    return site


def roster_of(site: Path) -> tuple[list[str], dict]:
    snap = json.loads((site / "public" / "snapshot.json").read_text(encoding="utf-8"))
    roster = [a for a in snap["plaza"]["roster"] if a.get("status") == "active" and not a.get("operator")]
    return [a["id"] for a in roster[:6]], {a["id"]: a for a in snap["plaza"]["roster"]}, snap


def measure(browser, site: Path, wall: dt.datetime, errs: list, capture: Path | None = None) -> dict:
    url, srv = serve(site)
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, reduced_motion="reduce", timezone_id=TZ_VIEWER)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.clock.install(time=wall)
    pg.goto(f"{url}/?view=replay&motion=0&date={DAY}&autopause=0&speed=1")
    pg.wait_for_load_state("load")
    pg.clock.run_for(1500)
    until(pg, "!!(window.Plaza && Plaza.stats && Plaza.stats().faceTable)", tries=100)
    pg.evaluate(f"Plaza.replay({{date: '{DAY}', speed: 1, autopause: false}})")
    pg.clock.run_for(300)
    pg.click('[data-rp="play"]')   # 멈춤: 옮긴 시각 그대로 재야 2시간·6시간 정각을 잴 수 있다(재생 중이면 0.1초씩 흐른다)
    pg.clock.run_for(300)
    out = {}
    try:
        for hms in WANT:
            pg.evaluate(f"Plaza.seek('{DAY}T{hms}+09:00')")
            pg.clock.run_for(100)
            until(pg, "Plaza.stats().facesPending === 0", tries=60)
            pg.clock.run_for(100)
            out[hms] = pg.evaluate(READ_JS)
            if capture and hms in ("10:29:30", "23:00:30"):
                pg.screenshot(path=str(capture / f"sleep-{hms.replace(':', '')}.png"))
    finally:
        ctx.close()
        srv.shutdown()
    return out


def diff(got: dict, ids: list[str], roster: dict) -> list[str]:
    bad = []
    for hms, want in WANT.items():
        g = {x["id"]: x for x in got.get(hms, [])}
        if set(g) != {ids[w] for w in want}:
            bad.append(f"{hms} 화면에 선 이웃 {len(g)}명 ≠ 기대 {len(want)}명")
        for w, exp in want.items():
            x = g.get(ids[w])
            if not x:
                continue
            nick = (roster.get(ids[w]) or {}).get("nickname", "")
            if exp is None:
                ok = x["stage"] is None and x["zone"] == "fountain" and not x["dim"] and not x["rest"] and x["title"] is None and x["rule"] == "remark"
            else:
                stage, hrs = exp
                ok = (x["stage"] == stage and x["zone"] == "bench" and x["dim"] and x["rest"] == (stage == "rest")
                      and x["rule"] == ("rest" if stage == "rest" else "dim") and x["title"] == f"{nick} · 마지막 기록 {hrs}시간 전"
                      and (("chars/out/" in (x["src"] or "")) if stage == "rest" else ("17_sleepy" in (x["src"] or "") or x["rule"] == "dim")))
            if not ok:
                bad.append(f"{hms} #{w}: 기대 {exp} · 화면 {x['stage']}/{x['zone']}/{x['rule']}/dim {x['dim']}/rest {x['rest']}/{x['title']}")
    return bad


def run(C: Checks, work: Path, capture: Path | None) -> None:
    from playwright.sync_api import sync_playwright
    G = "잠자기 B'"
    site = make_site(work, "site")
    ids, roster, snap = roster_of(site)
    wall = dt.datetime.fromisoformat(snap["generated"]).astimezone(KST) + dt.timedelta(minutes=1)
    errs: list[str] = []
    with sync_playwright() as p:
        br = p.chromium.launch(args=DET_FLAGS)
        try:
            got = measure(br, site, wall, errs, capture)
            bad = diff(got, ids, roster)
            C.check(G, f"경계 시각 {len(WANT)}개(2시간·6시간 정각과 ±30초, 06:59:30/07:00:00/07:00:30, 22:59:30/23:00:00/23:00:30, 새벽 02시, 23:59:59) × 이웃 여섯: "
                       "구역·단계·그림 규칙·흐림·쉬기 클래스·툴팁이 손으로 적은 표와 같음(브라우저 시간대 America/New_York)",
                    not bad and len(got) == len(WANT), f"틀림 {len(bad)} {bad[:3]}")
            rest_seen = sum(1 for v in got.values() for x in v if x["stage"] == "rest")
            doze_seen = sum(1 for v in got.values() for x in v if x["stage"] == "doze")
            C.check(G, "쉬기·졸기 둘 다 나옴(표가 한쪽만 재지 않음)", rest_seen >= 8 and doze_seen >= 20, f"쉬기 {rest_seen} · 졸기 {doze_seen}")
            got2 = measure(br, site, wall + dt.timedelta(hours=13, minutes=17), errs)
            C.check(G, "같은 자료·같은 리플레이 시각이면 벽시계가 13시간 17분 달라도 같은 결과(시계·무작위 없음)", got2 == got,
                    f"다른 시각 {[h for h in WANT if got2.get(h) != got.get(h)][:3]}")
            js = (REPO / "web" / "plaza.js").read_text(encoding="utf-8")
            res = {}
            for name, (a, b) in MUTANTS.items():
                if js.count(a) != 1:
                    res[name] = "바꿀 글자 없음"
                    continue
                ms = make_site(work, "mut", js.replace(a, b))
                res[name] = len(diff(measure(br, ms, wall, []), ids, roster))
            C.check(G, f"자 검사: 변이 사본 {len(MUTANTS)}개({' · '.join(MUTANTS)})가 각각 같은 표에서 「틀림」",
                    all(isinstance(v, int) and v > 0 for v in res.values()), res)
            C.check(G, "페이지 오류 0", not errs, errs[:2])
        finally:
            br.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work")
    ap.add_argument("--capture")
    a = ap.parse_args(argv)
    work = Path(a.work).expanduser() if a.work else Path(tempfile.mkdtemp(prefix="plaza-sleep-"))
    work.mkdir(parents=True, exist_ok=True)
    cap = Path(a.capture).expanduser() if a.capture else None
    if cap:
        cap.mkdir(parents=True, exist_ok=True)
    C = Checks()
    try:
        run(C, work, cap)
    except Exception as e:
        import traceback; traceback.print_exc()
        C.check("잠자기 B'", "완주", False, f"{type(e).__name__}: {e}"[:300])
    bad = [r for r in C.rows if not r["ok"]]
    print(f"\n잠자기 B': {len(C.rows) - len(bad)}/{len(C.rows)} 통과")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
