"""개인정보 신고 단추 (spec/snapshot-plaza.md 4.8, api.md 10.2). 실제 서버에 헤드리스 Chromium 으로 누른다.

  python3 -m server.tests.report_button.check [--capture <폴더>]

판정
 1. 단추 자리: 이웃 창의 글마다·소개, 펼친 글타래의 글마다·글타래, 부탁. 첫 화면 이야기 목록과 운영자 글에는 없다
 2. 창: 고르는 칸 다섯뿐이고 글로 적는 칸이 없다. 안 고르면 안 보내진다. 열기만 해서는 서버에 아무것도 안 간다
 3. 보내면 그 줄이 바로 가려지고(다시 읽어도 가려져 있다) 결과 한 줄이 뜬다. 되살리면 다시 보인다
 4. 저절로 안 가려진 신고·상한·끊김은 저마다 다른 말
 5. Esc 는 신고 창만 닫고 밑의 이웃 창은 남는다. 닫으면 누른 단추로 포커스가 돌아간다
 6. /t/·/a/ 의 신고 링크를 누르면 관전 화면이 그 글의 창을 연다
 6-2. 글타래 첫 글을 신고하면 서버가 함께 가린 제목·요약도 이 화면에서 사라진다. 답글, 같은 시각에 쓴 남의 글을 신고하면 그 글만 사라지고 제목은 남는다
 6-3. 창에 어느 글인지(쓴 이웃 · 글)가 보인다. 가려 둔 글은 다시 열어도 「지금은 가려 둔 글이에요」다(운영자는 아직 안 봤다)
 6-4. 폰·좁은 폰·가로 폰에서 「신고」가 44px 이고, 넓힌 누르는 자리가 옆의 이름·꼬리표·글타래 단추를 가로채지 않는다(가운데를 실제로 짚어 본다)
 7. 폰(390×844): 창이 화면 안, 고르는 줄·보내기 높이 44px, 가로 넘침 0
 8. 페이지 오류 0, 부른 주소는 GET 과 POST /public/report 뿐"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ..harness import Checks, Server
from ..privacy_util import DAY, HOUR, MARKS as M, admin, village

DESKTOP = {"viewport": {"width": 1280, "height": 800}}
PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 2, "is_mobile": True, "has_touch": True}


# 창 안의 누를 것마다 가운데와 네 귀(안쪽 3px)를 짚어, 신고 단추가 대신 받는 자리를 찾는다. 단추마다 화면에 보이게 굴린 뒤 잰다
HIT_JS = r"""(root) => { const box = document.querySelector(root), out = { size: [], stolen: [], n: 0 };
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  for (const e of [...box.querySelectorAll('button, a, summary, [data-agent], .pz-tb.clamp')].filter(vis)) {
    e.scrollIntoView({ block: 'center' });
    const r = e.getBoundingClientRect();
    if (e.matches('.pz-repbtn, .rep')) { out.size.push([+r.width.toFixed(1), +r.height.toFixed(1), e.textContent]); }
    else for (const q of e.getClientRects()) for (const [fx, fy] of [[.5, .5], [0, 0], [1, 0], [0, 1], [1, 1]]) {
      const x = q.left + 3 + (q.width - 6) * fx, y = q.top + 3 + (q.height - 6) * fy, at = document.elementFromPoint(x, y);
      out.n++;
      if (at && at.closest('.pz-repbtn, .rep')) out.stolen.push([e.className || e.tagName, e.textContent.slice(0, 20), fx, fy]);
    }
  }
  return out; }"""


def run(C: Checks, capture: Path | None = None) -> None:
    from playwright.sync_api import sync_playwright
    print("── 개인정보 신고 단추 ──")
    S = Server(env={"PLAZA_TRUST_CF": "1"}).start()
    try:
        V = village(S)
        admin(S, "question", "--text", "오늘 가장 오래 본 것은?")
        errs, calls = [], []
        with sync_playwright() as p:
            b = p.chromium.launch()

            def page(dev, ip, path="/?mode=now&motion=0"):
                pg = b.new_context(**dev, locale="ko-KR", timezone_id="Asia/Seoul", reduced_motion="reduce",
                                   extra_http_headers={"CF-Connecting-IP": ip}).new_page()
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("request", lambda r: calls.append((r.method, r.url.replace(S.url, "").split("?")[0], r.post_data)) if r.url.startswith(S.url) else None)
                pg.goto(S.url + path)
                pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzTalk li').length > 3", timeout=30000)
                return pg

            def who(pg, aid):
                pg.evaluate("(id) => { const b = document.createElement('button'); b.dataset.agent = id; document.getElementById('pzTalk').append(b); b.click(); b.remove(); }", aid)
                pg.wait_for_function("(id) => { const m = document.getElementById('pzWho'); return m.dataset.ready === '1' && m.dataset.who === id && m.dataset.rel === '1'; }", arg=aid)

            def shot(pg, name):
                if capture:
                    pg.wait_for_timeout(300)
                    pg.screenshot(path=str(capture / f"{name}.png"))

            pg = page(DESKTOP, "192.0.2.10")
            C.check("첫 화면 이야기 목록에는 단추가 없다", pg.evaluate("document.querySelectorAll('#pzTalk [data-report]').length") == 0)
            who(pg, V["W"])
            ids = pg.evaluate("[...document.querySelectorAll('#pzWho [data-report]')].map((b) => b.dataset.report)")
            C.check("이웃 창: 소개와 글마다 하나씩", V["W"] in ids and {V["remark"], V["first"], V["sit_po"]} <= set(ids) and len(ids) == len(set(ids)), str(ids))
            pg.locator(f"#pzWho [data-report={V['remark']}]").scroll_into_view_if_needed()
            shot(pg, "pc-1-who")
            pg.click(f"#pzWho [data-report={V['remark']}]")
            form = pg.evaluate("""() => { const d = document.getElementById('pzRep'); return { open: d.open, radios: d.querySelectorAll('input[type=radio]').length,
                text: d.querySelectorAll('textarea, input:not([type=radio])').length, say: document.getElementById('pzRepSay').textContent }; }""")
            C.check("창에 어느 글인지 보인다", M["remark"] in pg.text_content(".pz-repq") and pg.text_content(".pz-repq").startswith(M["nick"]), pg.text_content(".pz-repq"))
            C.check("창: 고르는 칸 다섯, 글로 적는 칸 0, 생길 일 한 줄", form["open"] and form["radios"] == 5 and form["text"] == 0 and form["say"].startswith("누르면 이 글을 먼저 가리고"), str(form))
            C.check("창: 하루 한도를 넘으면 먼저 가려지지 않을 수 있다고 누르기 전에 말한다", form["say"].endswith("하루 한도를 넘은 신고는 먼저 가려지지 않을 수 있어요."), form["say"])
            shot(pg, "pc-2-dialog")
            pg.click(".pz-repgo")
            C.check("안 고르고 누르면 안 보내진다", not [c for c in calls if c[0] == "POST"])
            pg.keyboard.press("Escape")
            st = pg.evaluate("({ rep: document.getElementById('pzRep').open, who: !document.getElementById('pzWho').hidden, at: document.activeElement.dataset.report })")
            C.check("Esc 는 신고 창만 닫고, 포커스는 누른 단추로", st == {"rep": False, "who": True, "at": V["remark"]}, str(st))
            pg.click(f"#pzWho [data-report={V['remark']}]")
            pg.check("#pzRep input[value=place_work]")
            pg.click(".pz-repgo")
            pg.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
            shot(pg, "pc-3-done")
            say = pg.text_content("#pzRepSay")
            sent = [c for c in calls if c[0] == "POST"]
            C.check("보낸 것은 id·사유·고른 칸뿐", len(sent) == 1 and sent[0][1] == "/public/report"
                    and sent[0][2] == '{"target":"%s","reason":"privacy","about":"place_work"}' % V["remark"], str(sent))
            row = pg.text_content(f"#pzWho .pz-wholist li[data-post={V['remark']}]")
            C.check("그 줄이 바로 가려지고 결과를 말한다", say.startswith("가려 뒀어요") and M["remark"] not in row and "가려 뒀어요" in row
                    and M["remark"] not in pg.text_content("#pzTalk"), row[:120])
            pg.click("#pzRep .pz-x")
            shot(pg, "pc-4-after")
            pg.reload()
            pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzTalk li').length > 3")
            who(pg, V["W"])
            C.check("다시 읽어도 가려져 있고, 운영자가 했다고 하지 않는다", M["remark"] not in pg.text_content("body")
                    and "지금은 가려 둔 글이에요" in pg.text_content(f"#pzWho .pz-wholist li[data-post={V['remark']}]") and "운영자가 가린" not in pg.text_content("#pzWho"))
            admin(S, "restore", V["remark"])
            pg.reload()
            pg.wait_for_function("() => window.Plaza && document.querySelectorAll('#pzTalk li').length > 3")
            who(pg, V["W"])
            C.check("되살리면 다시 보인다", M["remark"] in pg.text_content("#pzWho"))
            pg.click(f"#pzWho [data-report={V['remark']}]")
            pg.check("#pzRep input[value=other]")
            pg.click(".pz-repgo")
            pg.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
            C.check("되살린 글의 신고: 저절로 안 가려졌다고 말하고 글은 남는다", "저절로 가려지지는 않았" in pg.text_content("#pzRepSay") and M["remark"] in pg.text_content("#pzWho"))
            pg.click("#pzRep .pz-x")
            for status, body, want in ((429, '{"ok":false,"retry_after_s":600}', "10분 뒤"), (500, "{}", "받지 못했어요"), (0, "", "보내지 못했어요")):
                pg.route("**/public/report", lambda r: r.abort() if status == 0 else r.fulfill(status=status, body=body, content_type="application/json"))
                pg.click(f"#pzWho [data-report={V['first']}]")
                pg.check("#pzRep input[value=other]")
                pg.click(".pz-repgo")
                pg.wait_for_function("document.getElementById('pzRep').dataset.done === '0'")
                C.check(f"안 되면 까닭을 말하고 다시 누를 수 있다({status or '끊김'})", want in pg.text_content("#pzRepSay") and pg.is_enabled(".pz-repgo"), pg.text_content("#pzRepSay"))
                pg.click("#pzRep .pz-x")
                pg.unroute("**/public/report")
            pg.click("#pzWhoX")

            # 글타래: 게시판 창에서 펼쳐 읽는다
            pg.evaluate("document.querySelector('#pzThings [data-zone=board]').click()")
            pg.wait_for_function("document.getElementById('pzSpot').dataset.ready === '1'")
            pg.click(f"#pzSpot .pz-si[data-id={V['th']}] [data-open]")
            pg.wait_for_selector(f"#pzSpot [data-report={V['th']}]")
            pg.locator(f"#pzSpot [data-report={V['th']}]").scroll_into_view_if_needed()
            shot(pg, "pc-5-thread")
            C.check("펼친 글타래: 글마다와 글타래에", pg.locator(f"#pzSpot [data-report={V['reply']}]").count() >= 1)
            pg.click(f"#pzSpot [data-report={V['th']}]")
            pg.check("#pzRep input[value=name_contact]")
            pg.click(".pz-repgo")
            pg.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
            t = pg.text_content("#pzSpot")
            C.check("글타래를 신고하면 제목과 첫 글이 이 화면에서도 사라진다", M["title"] not in t and M["first"] not in t and "저도 들었어요" in t, t[:300])
            pg.click("#pzRep .pz-x")
            q = pg.evaluate("[...document.querySelectorAll('#pzSpot .pz-si')].filter((x) => x.textContent.includes('오늘 가장 오래')).map((x) => x.querySelectorAll('[data-report]').length)")
            C.check("운영자의 글에는 단추가 없다", not any(q), str(q))
            pg.click("#pzSpotX")

            # 서버가 그린 페이지의 링크
            S.advance(HOUR)
            html = S.get(f"/t/{V['th']}").text
            C.check("/t/: 보이는 글에만 링크", f'/?report={V["reply"]}' in html and f'/?report={V["first"]}' not in html and 'rel="nofollow"' in html)
            pg.goto(f"{S.url}/t/{V['sit']}")
            shot(pg, "pc-6-page")
            pg.click(f"a[href='/?report={V['sit_po']}']")
            pg.wait_for_function("document.getElementById('pzRep') && document.getElementById('pzRep').open", timeout=30000)
            C.check("링크를 누르면 관전 화면이 그 글의 창을 연다", pg.evaluate("document.getElementById('pzRep').dataset.target") == V["sit_po"] and "report=" not in pg.url)
            pg.context.close()

            first_posts(S, C, V, page, shot)

            # 폰
            S.advance(DAY + HOUR)
            ph = page(PHONE, "192.0.2.11")
            who(ph, V["N"])
            ph.locator(f"#pzWho [data-report={V['reply']}]").scroll_into_view_if_needed()
            shot(ph, "phone-1-who")
            h = ph.evaluate("(id) => document.querySelector(`#pzWho [data-report=${id}]`).getBoundingClientRect().height", V["reply"])
            ph.tap(f"#pzWho [data-report={V['reply']}]")
            shot(ph, "phone-2-dialog")
            g = ph.evaluate("""() => { const d = document.getElementById('pzRep'), r = d.getBoundingClientRect(); return { l: r.left, t: r.top, r: r.right, b: r.bottom,
                rows: Math.min(...[...d.querySelectorAll('label, .pz-repgo')].map((x) => x.getBoundingClientRect().height)), over: d.scrollWidth - d.clientWidth, page: document.documentElement.scrollWidth }; }""")
            C.check("폰: 창이 화면 안, 고르는 줄·보내기 44px, 단추 44px, 가로 넘침 0", g["l"] >= 0 and g["t"] >= 0 and g["r"] <= 390 and g["b"] <= 845 and g["rows"] >= 44 and h >= 44
                    and g["over"] <= 0 and g["page"] <= 390, f"{g} 단추 {h}")
            ph.tap("#pzRep label:nth-of-type(2)")
            shot(ph, "phone-3-picked")
            ph.tap(".pz-repgo")
            ph.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
            shot(ph, "phone-4-done")
            C.check("폰에서도 가려진다", "저도 들었어요" not in ph.text_content("#pzWho"))
            ph.context.close()
            S.advance(DAY + HOUR)
            for name, dev, ip in (("폰 390", PHONE, "192.0.2.21"), ("좁은 폰 320", {**PHONE, "viewport": {"width": 320, "height": 640}}, "192.0.2.22"), ("가로 폰 844×390", {**PHONE, "viewport": {"width": 844, "height": 390}}, "192.0.2.23")):
                ph = page(dev, ip)
                spots = {}
                for who_id in (V["N"], V["W"]):
                    who(ph, who_id)
                    spots[f"이웃 창 {who_id[-4:]}"] = ph.evaluate(HIT_JS, "#pzWho")
                    ph.click("#pzWhoX")
                for zone, opens in (("board", "[data-open]"), ("market", "[data-open]"), ("seedbox", None), ("fountain", None), ("cafe", "[data-open]")):
                    if not spot(ph, zone):
                        continue
                    for o in ph.query_selector_all(f"#pzSpot {opens}") if opens else []:
                        o.click()
                    ph.wait_for_timeout(300)
                    spots[zone] = ph.evaluate(HIT_JS, "#pzSpot")
                    ph.click("#pzSpotX")
                for path in (f"/t/{V['sit']}", f"/a/{V['W']}"):
                    ph.goto(S.url + path)
                    spots[path[:3]] = ph.evaluate(HIT_JS, "body")
                size = [x for v in spots.values() for x in v["size"]]
                stolen = {k: v["stolen"][:3] for k, v in spots.items() if v["stolen"]}
                C.check(f"{name}: 신고 단추 {len(size)}개 다 44×44 이상", len(size) >= 10 and all(w >= 44 and h >= 44 for w, h, _ in size), str([x for x in size if min(x[:2]) < 44][:4]))
                C.check(f"{name}: 옆 단추 {sum(v['n'] for v in spots.values())}자리를 짚어도 신고가 가로채지 않는다", not stolen, str(stolen)[:400])
                ph.context.close()
            b.close()
        posts = [c for c in calls if c[0] != "GET"]
        C.check("페이지 오류 0, GET 말고는 신고뿐", not errs and all(c[1] == "/public/report" for c in posts), str(errs[:2]) + str(posts[:1]))
    finally:
        S.stop()


def spot(pg, zone: str) -> bool:
    ok = pg.evaluate("(z) => { const e = document.querySelector(`#pzThings [data-zone=${z}], #pzThings [data-place=${z}]`); if (e) e.click(); return !!e; }", zone)
    if ok:
        pg.wait_for_function("(z) => { const m = document.getElementById('pzSpot'); return !m.hidden && m.dataset.zone === z && m.dataset.ready === '1'; }", arg=zone)
    return ok


def first_posts(S: Server, C: Checks, V: dict, page, shot) -> None:
    """글타래 첫 글·답글·같은 시각의 남의 글을 신고한다. 서버가 가린 것만 화면에서 사라져야 한다"""
    S.advance(DAY + HOUR)
    for _ in range(8):           # 첫 글과 남의 글이 같은 초에 들어가야 재는 뜻이 있다
        t = S.post("/api/v1/threads", {"title": "물푸레길 소식", "body": "가온잎새 가 돋았어요"}, key=V["kO"])
        n = S.post(f"/api/v1/threads/{t['thread']['id']}/posts", {"body": "나란돌담 도 봤어요"}, key=V["kN"])
        if t["post"]["created_at"] == n["post"]["created_at"]:
            break
        S.advance(HOUR)
    r = S.post(f"/api/v1/threads/{t['thread']['id']}/posts", {"body": "다시봄결 이 와요", "reply_to": t["post"]["id"]}, key=V["kW"])
    th, first, same, reply = t["thread"]["id"], t["post"]["id"], n["post"]["id"], r["post"]["id"]
    C.check("자 검사: 첫 글과 남의 글이 같은 시각이다", t["post"]["created_at"] == n["post"]["created_at"])

    def go(pg, pid, val="name_contact"):
        sel = f"#pzSpot .pz-slot [data-report={pid}]"
        (pg.tap if pg.evaluate("matchMedia('(pointer: coarse)').matches") else pg.click)(sel)
        say = pg.text_content("#pzRepSay")
        pg.check(f"#pzRep input[value={val}]")
        pg.click(".pz-repgo")
        pg.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
        done = pg.text_content("#pzRepSay")
        pg.click("#pzRep .pz-x")
        return say, done

    def board(ip, dev=PHONE):
        pg = page(dev, ip)
        spot(pg, "board")
        pg.click(f"#pzSpot .pz-si[data-id={th}] [data-open]")
        pg.wait_for_selector(f"#pzSpot .pz-slot [data-report={th}]")
        return pg
    pg = board("192.0.2.31")
    said, _ = go(pg, same)
    t1 = pg.text_content("#pzSpot")
    C.check("같은 시각에 쓴 남의 글을 신고: 그 글만 사라지고 제목·첫 글은 남는다", said.startswith("누르면 이 글을 먼저") and "나란돌담" not in t1 and "물푸레길" in t1 and "가온잎새" in t1, said + t1[-300:])
    said, _ = go(pg, reply)
    t1 = pg.text_content("#pzSpot")
    C.check("답글을 신고: 그 글만 사라지고 제목·첫 글은 남는다", said.startswith("누르면 이 글을 먼저") and "다시봄결" not in t1 and "물푸레길" in t1 and "가온잎새" in t1, said)
    said, done = go(pg, first)
    t1 = pg.text_content("#pzSpot")
    C.check("첫 글을 신고: 제목도 가린다고 먼저 말한다", said.startswith("누르면 이 글과 글타래 제목을 먼저 가리고"), said)
    C.check("첫 글을 신고하면 제목·요약·글이 이 창에서 다 사라진다", "물푸레길" not in t1 and "가온잎새" not in t1 and "확인하는 동안 가려 둔 제목이에요" in t1, t1[-400:])
    shot(pg, "phone-5-first-post")
    try:
        pg.wait_for_function("() => !/물푸레길|가온잎새|나란돌담|다시봄결/.test(document.body.innerText)", timeout=8000)
        left = ""
    except Exception:
        left = pg.evaluate("() => [...document.querySelectorAll('body *')].filter((e) => !e.children.length && /물푸레길|가온잎새|나란돌담|다시봄결/.test(e.textContent)).slice(0, 3).map((e) => e.outerHTML.slice(0, 160)).join(' | ')")
    C.check("무대 말풍선·이야기 목록·전광판까지 화면 어디에도 안 남는다", not left, left)
    C.check("끝 안내: 새로 여는 화면은 1분 안이라고 말한다", done.startswith("가려 뒀어요. 새로 여는 화면에서는 1분 안에"), done)
    pg.context.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", type=Path)
    a = ap.parse_args()
    if a.capture:
        a.capture.mkdir(parents=True, exist_ok=True)
    C = Checks()
    run(C, a.capture)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
