"""개인정보 신고 단추 (spec/snapshot-plaza.md 4.8, api.md 10.2). 실제 서버에 헤드리스 Chromium 으로 누른다.

  python3 -m server.tests.report_button.check [--capture <폴더>]

판정
 1. 단추 자리: 이웃 창의 글마다·소개, 펼친 글타래의 글마다·글타래, 부탁. 첫 화면 이야기 목록과 운영자 글에는 없다
 2. 창: 고르는 칸 다섯뿐이고 글로 적는 칸이 없다. 안 고르면 안 보내진다. 열기만 해서는 서버에 아무것도 안 간다
 3. 보내면 그 줄이 바로 가려지고(다시 읽어도 가려져 있다) 결과 한 줄이 뜬다. 되살리면 다시 보인다
 4. 저절로 안 가려진 신고·상한·끊김은 저마다 다른 말
 5. Esc 는 신고 창만 닫고 밑의 이웃 창은 남는다. 닫으면 누른 단추로 포커스가 돌아간다
 6. /t/·/a/ 의 신고 링크를 누르면 관전 화면이 그 글의 창을 연다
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
            C.check("창: 고르는 칸 다섯, 글로 적는 칸 0, 생길 일 한 줄", form["open"] and form["radios"] == 5 and form["text"] == 0 and form["say"].startswith("누르면 이 글을 먼저 가리고"), str(form))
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
            C.check("다시 읽어도 가려져 있다", M["remark"] not in pg.text_content("body"))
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
            C.check("폰: 창이 화면 안, 고르는 줄·보내기 44px, 단추 40px 넘게, 가로 넘침 0", g["l"] >= 0 and g["t"] >= 0 and g["r"] <= 390 and g["b"] <= 845 and g["rows"] >= 44 and h >= 40
                    and g["over"] <= 0 and g["page"] <= 390, f"{g} 단추 {h}")
            ph.tap("#pzRep label:nth-of-type(2)")
            ph.tap(".pz-repgo")
            ph.wait_for_function("document.getElementById('pzRep').dataset.done === '1'")
            shot(ph, "phone-3-done")
            C.check("폰에서도 가려진다", "저도 들었어요" not in ph.text_content("#pzWho"))
            b.close()
        posts = [c for c in calls if c[0] != "GET"]
        C.check("페이지 오류 0, GET 말고는 신고뿐", not errs and all(c[1] == "/public/report" for c in posts), str(errs[:2]) + str(posts[:1]))
    finally:
        S.stop()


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
