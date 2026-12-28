"""3단계 완료 조건 판정 (PLAN 7절 3단계, 독립 렌더러 판). 헤드리스 Chromium 으로 실제 화면을 띄워 잰다.

  python3 -m server.tests.stage3_check --data <stage3_data 출력 폴더> --work <작업 폴더>
         [--office <원본 렌더러 리포> --office-base <커밋>] [--report docs/stage3-results.md] [--compare <비교 캡처.png>]

화면은 리포 web/ 을 서버와 같은 주소 모양(/ · web/ · img/ · public/)으로 정적 사본에 올려 찍는다.

판정
 0. 별개 프로젝트: 광장 리포에 원본 렌더러(걷기·말풍선 코드를 복사해 온 다른 리포)로 가는 링크·서브모듈이 없고,
    화면이 부르는 주소는 web/·img/·public/ 뿐. --office 를 주면 그 리포 작업 트리·origin/main 이 --office-base 와 diff 0 인지도 본다
 1. 폰 폭(390×844, iPhone 13)에서 첫 화면에 중앙 동네 그림 전체(그 동네 상자 = 틀 상자, 뷰포트 안) + 동네 띠(미니맵)가 들어오고, 핀치·한 손가락
    끌기·두 번 탭·+ − 전체 보기 버튼으로 확대/축소·이동이 된다. 확대 1~4배, 가장자리 밖이 안 보임, 확대·이동 뒤 말풍선 수와
    장면 좌표 자리 불변, 확대한 채 연출 켬·끔·리플레이 끝까지. 전체 보기에서는 휠·세로 스크롤을 페이지에 넘긴다.
    Chromium 모바일 에뮬레이션과 WebKit(iPhone 13, 깔려 있으면) 두 벌. (앞 판은 폰에서 「구역 넷」만 잘라 그렸다)
 2. 연출을 끄면 말풍선 수 불변: 「지금」 화면의 말풍선 수, 리플레이 하루치를 끝까지 돌린 말풍선 수를 연출 켬·끔으로 각각 세서
    서로 같고 리플레이 파일의 counts.bubbles(원장 공개 행 수)와 같아야 한다. 장면 자동 일시정지, 60× 버튼의 실제 배속
 3. 앞 판 흠: 광장 아래 프레임 밖 활동 막대 없음, 장면 카드 조사가 받침에 맞음, 배속 버튼 1×·16×·60×
 4. 결정성: 같은 스냅샷·같은 시각이면 같은 그림(연출 끔). 서버가 내보낸 코드 = 리포 web/
 5. 페이지 오류 0
 6. 대화 보기: 말풍선 = 그 원장 행의 공개 본문 앞 16자, 「최근 이야기」에 지난 24시간 글 행 전부가
    글자 그대로(줄바꿈·이모지), 답글·인용 연결, 말 없이 다녀간 방문은 「한 말 없음」, 캐릭터를 누르면 agents/{id}.json 글 전문,
    두 번 탭은 확대만, 본문은 textContent 로만(태그 글자가 요소가 되지 않음), 보류된 글은 어디에도 없음. 폰 두 엔진·데스크톱
 7. 캐릭터가 시설 앞에: 시설 열 곳 발끝 바로 위에 세워 몸·발·말풍선이 맨 위, 캐릭터끼리는 발 y 순서
 8. 리플레이 타임라인 글자: 광장·계기판 막대의 시각 눈금·장면 깃발·재생 표시가 가로/세로 배율 1(눌림 없음), 눈금끼리·깃발끼리
    안 겹치고 막대 안. 폰 두 엔진·데스크톱. (앞 판은 viewBox 1510 을 비율 무시로 폰 폭에 담아 글자가 가로로 약 1/4)
 9. 아바타 표정(docs/faces.md): 규칙표(web/faces.json)를 파이썬으로 따로 적용한 기대값과 화면의 표정이 같다. 지금 화면(시험 데이터),
    스냅샷 칸만으로(원장 행을 못 찾을 때), 리플레이 시각별(모든 규칙을 지나는 지어낸 하루 + 시험 데이터 날마다), 모르는 종류 → 기본 그림,
    떠난 이웃 → 기본 그림. 불러온 표정 그림 = 화면에 보이는 것뿐. 그림 파일은 메타데이터 청크 0

통과만 내는 자가 되지 않게 판정마다 자 검사를 둔다: diff 0 은 한 커밋 앞에 대면 「다름」, 픽셀 비교는
생성 시각 1분 차이를 「다름」, 활동 막대 검사는 원본 렌더러의 옛 활동 막대를 끼워 넣으면 「있음」, 조사 검사는 「라일락가」를 「틀림」,
전체 보기 검사는 2배 첫 화면·옛 구역 넷 자르기를 「전체 아님」, 가장자리 검사는 40px 밀린 장면을 「밖」, 말풍선 수는 틀 안만 세면 「다름」,
말풍선 글은 17자로 자르면 「틀림」, 표정은 규칙표를 바꾼 기대값·표정 앞 판을 「틀림」, EXIF 를 붙인 WebP 를 「그림 아닌 청크」, 같은 글자를 innerHTML 로 넣으면 「요소 생김」, 보류 글자를 화면에 넣으면 「있음」,
옛 층 순서(한 층, 발 y 만)로 되돌리면 겹친 시설마다 「뒤로 들어감」, 타임라인은 앞 판 모양 글자를 끼우면 「눌림」.
픽셀 비교는 결정적 래스터 깃발(DET_FLAGS)과 찍기 직전 그림 풀기 캐시 비우기(settle_raster)로 찍고 대조군(같은 입력 두 번)을 판정마다 같이 적는다."""
from __future__ import annotations

import argparse
import datetime as dt
import functools
import hashlib
import http.server
import json
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from server.plaza.util import has_batchim

REPO = Path(__file__).resolve().parents[2]
KST = dt.timezone(dt.timedelta(hours=9))
WEB_FILES = ("index.html", "plaza.js", "plaza.css", "faces.json", "board_rules.js", "intro.js")
WEB_CODE = WEB_FILES[1:]   # 서버 판번호 = 이 순서로 이은 내용의 해시 (server/plaza/app.py WEB_CODE)
# 「전」 판(옛 plaza.js·plaza.css)은 공개 리포 첫 커밋 이전 커밋이라 이 리포 이력에 없다 → 고정 파일로 둔다
BEFORE_DIR = REPO / "server" / "tests" / "fixtures" / "stage3_before"


def before_web(ref: str, name: str) -> str:
    """옛 판 web/<name> 내용. ref 가 폴더면 그 안의 파일, 아니면 이 리포의 커밋으로 읽는다."""
    d = Path(ref).expanduser()
    if d.is_dir():
        return (d / name).read_text(encoding="utf-8")
    return subprocess.run(["git", "-C", str(REPO), "show", f"{ref}:web/{name}"],
                          capture_output=True, text=True, check=True).stdout


def before_label(ref: str) -> str:
    """판정 이름에 쓸 짧은 이름. 폴더면 끝의 커밋 꼬리(faces_b0af64d → b0af64d) — 보고서에 로컬 경로를 남기지 않는다."""
    d = Path(ref).expanduser()
    return d.name.rsplit("_", 1)[-1] if d.is_dir() else ref
# 기본 Chromium 은 같은 코드·같은 입력도 8쌍 중 4쌍이 수십 픽셀 다르게 찍었다(GPU 래스터·LCD 글자). 이 깃발로 0/8.
# 대조군(같은 입력 두 번)도 같이 찍어, 「동일」이 캡처 잡음에 가려지지 않았음을 판정마다 보인다
DET_FLAGS = ["--force-color-profile=srgb", "--disable-gpu", "--disable-lcd-text", "--disable-partial-raster",
             "--disable-skia-runtime-opts", "--font-render-hinting=none",
             "--disable-checker-imaging"]   # 09-26 대화 보기: 그림 수십 장이 늘자 비동기 그림 풀기가 몇 점씩 흔들렸다(아래 still 의 기다림과 함께 8/8)


def settle_raster(pg, w: int, h: int):
    """픽셀 비교용으로 찍기 직전에 그림 풀기 캐시를 비우고 화면을 새로 그린다.
    같은 아이콘(원본 약 277px)이 말풍선 24px×장면 배율·소식 30px·장면 카드 20px 처럼 여러 배율로 그려진다. 렌더러의
    그림 풀기 캐시는 앞서 다른 배율로 풀어 둔 것을 줄여 다시 쓰는데, 불러오는 동안 어느 배율이 먼저 풀렸는지가
    불러올 때마다 달라 말풍선 아이콘 18px 자리가 몇 점씩 흔들렸다(같은 입력 8번에 서로 다른 그림 5벌, 한 페이지 안에서는
    시간이 지나도 불변). 래스터 스레드 1개로는 안 잡히고(3벌), 크기만 다시 잡아 새로 그려도 안 잡히며(3벌), 캐시를 비운 뒤
    새로 그리면 8번 모두 같다(1벌). 화면 코드가 그리는 자리·크기는 그대로고 캐시 이력만 지운다"""
    pg.context.new_cdp_session(pg).send("Memory.simulatePressureNotification", {"level": "critical"})
    pg.wait_for_timeout(300)
    pg.set_viewport_size({"width": w + 1, "height": h})
    pg.clock.run_for(100)
    pg.wait_for_timeout(200)
    pg.set_viewport_size({"width": w, "height": h})
    pg.clock.run_for(200)
    pg.wait_for_timeout(300)

# 광장 페이지 안에서 「프레임 밖 활동 막대」를 찾는다: #plaza 밖에 보이는 요소가 있거나, 활동 띠 모양(원본 렌더러 .strip)이
# 있거나, 「지난 24시간 활동/행동」 제목이 계기판·날씨 칸 밖에 있으면 걸린다
STRAY_JS = r"""() => {
  const out = [];
  const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.display !== 'none' && cs.visibility !== 'hidden'; };
  for (const el of document.body.children) {
    // pzIndex = 서버가 #plaza 밖 아래에 붙이는 최근 글타래 링크(spec/seo-pages.md 3절). 정적 사본엔 없다
    // pzIntroLink = 구석의 「소개 영상」 다시 보기 버튼(web/intro.js). 활동 막대가 아니다
    if (el.id === 'plaza' || el.id === 'pzIndex' || el.id === 'pzIntroLink' || ['SCRIPT', 'NOSCRIPT', 'STYLE'].includes(el.tagName)) continue;
    if (vis(el)) out.push('body>' + el.tagName.toLowerCase() + (el.className ? '.' + el.className : ''));
  }
  document.querySelectorAll('.strip, #strip, .strip-wrap, #activityLabel').forEach((el) => { if (vis(el)) out.push('strip:' + (el.id || el.className)); });
  const ok = (el) => el.closest('.pz-aside, .pz-weather, .pz-dash, .pz-kpis');
  document.querySelectorAll('h1,h2,h3,h4,div,span,p').forEach((el) => {
    if (el.children.length === 0 && /지난 24시간 (활동|행동)/.test(el.textContent) && vis(el) && !ok(el)) out.push('title:' + el.textContent.trim().slice(0, 30));
  });
  return out;
}"""
OLD_STRIP = ("() => { const f = document.createElement('footer'); f.className = 'foot';"
             "f.innerHTML = '<div class=\"card strip-wrap\"><h3 id=\"activityLabel\">지난 24시간 행동</h3><div class=\"strip\" id=\"strip\" style=\"height:60px\"></div></div>';"
             "document.body.appendChild(f); }")


class Quiet(http.server.SimpleHTTPRequestHandler):
    # 연결을 이어 쓴다(기본 HTTP/1.0 은 요청마다 새 연결이라 끝난 연결이 TIME_WAIT 로 쌓였다: 12-24 실측 sociogram 하나가 7천 개 넘게,
    # 이 기기 임시 포트 1만 6천 개를 시험 둘이면 다 써서 그 사이 git push·ssh 가 막혔다)
    protocol_version = "HTTP/1.1"
    timeout = 60   # 쉬는 연결을 붙든 스레드가 남지 않게

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class _Server(http.server.ThreadingHTTPServer):
    # 기본 접속 대기열(5)이면 긴 판정 도중 그림 요청이 ERR_CONNECTION_RESET·ERR_SOCKET_NOT_CONNECTED 로 40~55건씩 끊겼다
    # (11-08 실측, 앞 판 33e2ba9 도 같음). 깨진 그림이 결정성·날씨·몸짓 픽셀 대조와 표정·시설 겹침 판정을 흔들었다
    request_queue_size = 128
    daemon_threads = True
    accepted = 0   # 받은 연결 수(sociogram 시험이 상한을 본다)

    def process_request(self, request, client_address):
        self.accepted += 1
        super().process_request(request, client_address)


def serve(root: Path) -> tuple[str, http.server.ThreadingHTTPServer]:
    h = functools.partial(Quiet, directory=str(root))
    srv = _Server(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}", srv


class Checks:
    def __init__(self):
        self.rows = []

    def check(self, group, name, ok, detail=""):
        self.rows.append({"group": group, "name": name, "ok": bool(ok), "detail": detail})
        print(f"  [{'PASS' if ok else 'FAIL'}] {group} · {name}" + (f" — {detail}" if detail else ""), flush=True)
        return ok


def plaza_site(dst: Path, data: Path, snap: dict | None = None) -> Path:
    """서버와 같은 주소 모양의 정적 사본: / · web/ · img/(링크) · public/."""
    if dst.exists():
        shutil.rmtree(dst)
    (dst / "web").mkdir(parents=True)
    shutil.copy(REPO / "web" / "index.html", dst / "index.html")
    for f in WEB_CODE:
        shutil.copy(REPO / "web" / f, dst / "web" / f)
    (dst / "img").symlink_to(REPO / "images" / "gemini")
    shutil.copytree(data, dst / "public")
    if snap is not None:
        (dst / "public" / "snapshot.json").write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
    return dst


def flat_site(dst: Path, data: Path, snap: dict | None = None) -> Path:
    """앞 판 무대만 뜨는 사본(12-26): 주소의 ?view=flat 과 같은 코드 길을 주소 없이 탄다. 앞 판의 그림·자리·확대·층을 재는 판정들이 고치지 않고 그대로 돈다.
    주소 깃발 자체와 「앞 판과 픽셀 동일」은 iso_stage F1 이 잰다"""
    plaza_site(dst, data, snap)
    p = dst / "web" / "plaza.js"
    js = p.read_text(encoding="utf-8")
    a = 'getAll("view").includes("flat") ? null : ISO_MAP;'
    if js.count(a) != 1:
        raise RuntimeError("plaza.js 에서 무대 고르는 줄을 못 찾음")
    p.write_text(js.replace(a, 'getAll("view").includes("flat") ? null : null;'), encoding="utf-8")
    return dst


def same_pixels(a: Path, b: Path) -> tuple[bool, str]:
    A, B = Image.open(a).convert("RGBA"), Image.open(b).convert("RGBA")
    if A.size != B.size:
        return False, f"크기 다름 {A.size} vs {B.size}"
    # RGBA 차이 그림의 getbbox() 는 알파만 본다(둘 다 불투명이면 늘 None). 색과 알파를 따로 잰다
    box = ImageChops.difference(A.convert("RGB"), B.convert("RGB")).getbbox() or \
        ImageChops.difference(A.getchannel("A"), B.getchannel("A")).getbbox()
    return box is None, ("동일 " + "x".join(map(str, A.size))) if box is None else f"다른 영역 {box}"


def josa_errors(text: str, nicks: list[str]) -> list[str]:
    """닉네임 바로 뒤의 이/가·와/과 가 받침과 맞는지. 틀린 곳 목록."""
    bad = []
    for n in sorted(nicks, key=len, reverse=True):
        for m in re.finditer(re.escape(n) + r"(이|가|와|과)(?=\s|$|[^가-힣])", text):
            j = m.group(1)
            want = {"이": True, "과": True, "가": False, "와": False}[j]
            if has_batchim(n) != want:
                bad.append(m.group(0))
    return bad


def office_refs(code: str) -> list[str]:
    """주석(/* */ · <!-- --> · 줄 끝 //)을 뺀 코드에서 원본 렌더러 파일·전역 이름을 찾는다."""
    code = re.sub(r"/\*.*?\*/|<!--.*?-->", "", code, flags=re.S)
    code = re.sub(r"(^|[\s;{}])//.*$", r"\1", code, flags=re.M)
    return re.findall(r"office\.(?:js|css)|office/site/|OakPlaza", code)


# ── 0. 별개 프로젝트 ──
def separate_checks(C: Checks, args):
    if args.office:
        office = Path(args.office).expanduser()
        base = args.office_base
        git = lambda *a: subprocess.run(["git", "-C", str(office), *a], capture_output=True, text=True)  # noqa: E731
        git("fetch", "-q", "origin")
        wt = git("diff", base).stdout
        staged = git("diff", "--cached", base).stdout
        remote = git("diff", base, "origin/main").stdout
        C.check("별개 프로젝트", f"원본 렌더러 리포 작업 트리·origin/main 이 {base} 와 diff 0",
                wt == "" and staged == "" and remote == "",
                f"작업 트리 {len(wt.splitlines())}줄 · 스테이지 {len(staged.splitlines())}줄 · origin/main {len(remote.splitlines())}줄 · "
                f"HEAD {git('rev-parse', '--short', 'HEAD').stdout.strip()}")
        # 자 검사: 한 커밋 앞과 대면 diff 가 0 이 아니어야 한다
        prev = git("rev-parse", "--short", f"{base}~1").stdout.strip()
        probe = git("diff", f"{base}~1", base).stdout
        C.check("별개 프로젝트", f"자 검사: {base}~1({prev}) 에 대면 「다름」", probe != "", f"{len(probe.splitlines())}줄")
    ls = subprocess.run(["git", "-C", str(REPO), "ls-files", "-s"], capture_output=True, text=True).stdout.splitlines()
    links = [l.split("\t")[1] for l in ls if l.startswith(("120000", "160000"))]
    refs = [f for f in WEB_FILES if office_refs((REPO / "web" / f).read_text(encoding="utf-8"))]
    C.check("별개 프로젝트", "광장 리포에 링크·서브모듈 없음, web/ 코드가 원본 렌더러 파일을 안 부름 (주석의 출처 표기는 뺌)",
            not links and not (REPO / ".gitmodules").exists() and not refs,
            f"링크·서브모듈 {links or 0} · 원본 렌더러 참조 {refs or 0}")
    probe = office_refs('<script src="office.js"></script>') + office_refs('s.src = "../office/site/plaza.js"; // x')
    C.check("별개 프로젝트", "자 검사: 원본 렌더러 파일을 부르는 줄을 「참조」로 잡는다", len(probe) == 2, ", ".join(probe))


# ── 1. 폰 폭 전체 보기·확대/축소·이동 (앞 판의 「구역 넷」 대신) ──
# 지금 보는 동네 그림(#pzStage .pz-dist)·틀(#pzWrap) 상자, 뷰포트, 스크롤, 틀의 touch-action, 동네 띠(미니맵) 상자·칸.
# 장면은 동네 그림을 가로로 이은 세계라(M1) 「전체 보기」는 장면 전체가 아니라 지금 동네 한 장이 틀과 같은지로 잰다
BOX_JS = """() => { const r = (s) => { const e = typeof s === 'string' ? document.querySelector(s) : s; const b = e.getBoundingClientRect(); return {l: b.left, t: b.top, r: b.right, b: b.bottom}; };
  const d = Plaza.stats().zoom.d, m = document.getElementById('pzMap');
  return {stage: r(`#pzStage .pz-dist[data-d="${d}"]`), world: r('#pzStage'), wrap: r('#pzWrap'), vw: innerWidth, vh: innerHeight, sy: scrollY, d,
          map: m && !m.hidden && m.offsetWidth ? r(m) : null, tabs: m ? [...m.querySelectorAll('[data-to]')].map((b) => b.dataset.to) : [],
          ta: getComputedStyle(document.getElementById('pzWrap')).touchAction}; }"""
# 말풍선마다 화면 상자 가운데를 장면 좌표로 되돌린 자리, 틀 안에 보이는지
BUBBLES_JS = """() => { const s = Plaza.stats().zoom, w = document.getElementById('pzWrap').getBoundingClientRect(), k = s.fit * s.z;
  return [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-bubble')].map((b) => { const r = b.getBoundingClientRect();
    return {id: b.closest('.pz-agent').dataset.id,
            x: s.cx + ((r.left + r.right) / 2 - w.left - 1376 * s.fit / 2) / k, y: s.cy + ((r.top + r.bottom) / 2 - w.top - 768 * s.fit / 2) / k,
            inView: r.right > w.left && r.left < w.right && r.bottom > w.top && r.top < w.bottom}; }); }"""
# 손가락 흉내: PointerEvent(touch) 를 누른 자리의 요소에 쏜다. 두 엔진 다 같은 처리기를 탄다
POINTER_JS = """(steps) => { window.__pt = window.__pt || {};
  for (const [type, id, x, y] of steps) {
    if (type === 'pointerdown') window.__pt[id] = document.elementFromPoint(x, y);
    window.__pt[id].dispatchEvent(new PointerEvent(type, {pointerId: id, pointerType: 'touch', isPrimary: id === 1,
      clientX: x, clientY: y, bubbles: true, cancelable: true, buttons: type === 'pointerup' ? 0 : 1}));
    if (type === 'pointerup') delete window.__pt[id];
  } }"""
PHONE_DEVICE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3, "is_mobile": True, "has_touch": True}
ZOOM_MAX = 4


def full_view(b: dict) -> bool:
    """장면 상자 = 틀 상자(잘린 곳 없음)이고 뷰포트 안."""
    s, w = b["stage"], b["wrap"]
    same = all(abs(s[k] - w[k]) <= 1.5 for k in "ltrb")
    inside = s["l"] >= -1 and s["t"] >= -1 and s["r"] <= b["vw"] + 1 and s["b"] <= b["vh"] + 1
    return same and inside


def map_in_frame(b: dict) -> bool:
    """동네 띠(미니맵)가 틀 안에 보이고 동네 칸이 셋(서쪽·중앙·동쪽, M2)."""
    m, w = b["map"], b["wrap"]
    return bool(m) and m["l"] >= w["l"] - 1 and m["r"] <= w["r"] + 1 and m["t"] >= w["t"] - 1 and m["b"] <= w["b"] + 1 and b["tabs"] == ["west", "center", "east"]


def covers(b: dict) -> bool:
    """확대한 장면이 틀을 다 덮는다(가장자리 밖 빈 곳이 안 보임)."""
    s, w = b["stage"], b["wrap"]
    return s["l"] <= w["l"] + 1 and s["t"] <= w["t"] + 1 and s["r"] >= w["r"] - 1 and s["b"] >= w["b"] - 1


def fmt_box(b: dict) -> str:
    s = b["stage"]
    return f"장면 ({s['l']:.0f},{s['t']:.0f})~({s['r']:.0f},{s['b']:.0f}) · 뷰포트 {b['vw']}×{b['vh']}"


def pinch(pg, x, y, d0, d1, n=8):
    steps = [["pointerdown", 1, x - d0 / 2, y], ["pointerdown", 2, x + d0 / 2, y]]
    for i in range(1, n + 1):
        d = d0 + (d1 - d0) * i / n
        steps += [["pointermove", 1, x - d / 2, y], ["pointermove", 2, x + d / 2, y]]
    steps += [["pointerup", 1, x - d1 / 2, y], ["pointerup", 2, x + d1 / 2, y]]
    pg.evaluate(POINTER_JS, steps)


def drag(pg, x, y, dx, dy, n=8):
    steps = [["pointerdown", 1, x, y]] + [["pointermove", 1, x + dx * i / n, y + dy * i / n] for i in range(1, n + 1)]
    pg.evaluate(POINTER_JS, steps + [["pointerup", 1, x + dx, y + dy]])


def zoom_checks(C: Checks, browser, label, device, url, at, want_now, busiest, shots, errs, reqs, capture=None):
    """폰에서 처음 화면에 광장 전체, 핀치·끌기·두 번 탭·버튼, 범위·가장자리, 확대 중 말풍선 수·자리, 연출 켬/끔, 리플레이."""
    G = f"폰 전체 보기·확대 ({label})"

    def open_(q, motion=False):
        ctx = browser.new_context(**device, reduced_motion="no-preference" if motion else "reduce")
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(f"{label}: {e}"))
        pg.on("request", lambda r: reqs.append(r.url))
        pg.clock.install(time=at)
        pg.goto(f"{url}/?{q}")
        pg.wait_for_load_state("networkidle")
        pg.clock.run_for(3000)
        return ctx, pg

    zs = lambda pg: pg.evaluate("Plaza.stats().zoom")
    box = lambda pg: pg.evaluate(BOX_JS)

    def mid(pg):
        w = box(pg)["wrap"]
        return (w["l"] + w["r"]) / 2, (w["t"] + w["b"]) / 2

    ctx, pg = open_("mode=now&motion=0")
    b0, st0 = box(pg), pg.evaluate("Plaza.stats()")
    stray = pg.evaluate(STRAY_JS)
    pg.evaluate("document.fonts.ready")
    pg.screenshot(path=str(shots / f"phone_fit_{label.split()[0].lower()}.png"))
    dz = {k: len(v["zones"]) for k, v in st0["districts"].items()}
    C.check(G, f"{device['viewport']['width']}×{device['viewport']['height']} 첫 화면에 중앙 동네 그림 전체 (그 동네 상자 = 틀, 뷰포트 안) + 동네 띠(미니맵) · 구역 동네별 합 열",
            full_view(b0) and b0["d"] == "center" and map_in_frame(b0) and abs(st0["zoom"]["z"] - 1) < 1e-6
            and dz == {"west": 2, "center": 5, "east": 3} and len(st0["zonesShown"]) == 10 and st0["phone"],
            f"{fmt_box(b0)} · 동네 {b0['d']} · 띠 {b0['tabs']} · 확대 {st0['zoom']['z']:.2f} · 구역 {dz}")
    C.check(G, "전체 보기에서는 장면이 세로 스크롤을 페이지에 넘긴다 (touch-action pan-y)", b0["ta"] == "pan-y", b0["ta"])

    B0 = pg.evaluate(BUBBLES_JS)
    x, y = mid(pg)
    pinch(pg, x, y, 60, 120)
    z1 = zs(pg)
    drag(pg, x, y, -80, -40)
    z2 = zs(pg)
    B1 = pg.evaluate(BUBBLES_JS)
    b1 = box(pg)
    C.check(G, "두 손가락 벌리기 2배 → 한 손가락 끌어 이동", 1.9 <= z1["z"] <= 2.1 and z2["cx"] - z1["cx"] > 60 and z2["cy"] - z1["cy"] > 30
            and b1["ta"] == "none",
            f"확대 {z1['z']:.2f} · 가운데 ({z1['cx']:.0f},{z1['cy']:.0f}) → ({z2['cx']:.0f},{z2['cy']:.0f}) · touch-action {b1['ta']}")
    p0 = {d["id"]: d for d in B0}
    moved = max((abs(d["x"] - p0[d["id"]]["x"]) + abs(d["y"] - p0[d["id"]]["y"]) for d in B1 if d["id"] in p0), default=0)
    C.check(G, "확대·이동 뒤 말풍선 수 불변, 장면 좌표 자리 그대로",
            len(B0) == len(B1) == want_now and {d["id"] for d in B0} == {d["id"] for d in B1} and moved <= 1.5,
            f"전체 {len(B0)} · 확대 {len(B1)} · 스냅샷 {want_now} · 자리 차이 최대 {moved:.2f}px(장면)")
    pg.evaluate("Plaza.setMotion(true)")
    pg.clock.run_for(4000)
    on = pg.evaluate("Plaza.stats()")
    pg.evaluate("Plaza.setMotion(false)")
    pg.clock.run_for(1000)
    off = pg.evaluate("Plaza.stats()")
    C.check(G, "확대한 채 연출 켬·끔: 말풍선 수 불변, 확대 상태 유지",
            on["bubblesOnStage"] == off["bubblesOnStage"] == want_now and abs(on["zoom"]["z"] - z2["z"]) < 1e-6 and abs(off["zoom"]["cx"] - z2["cx"]) < 1e-6,
            f"켬 {on['bubblesOnStage']} · 끔 {off['bubblesOnStage']} · 스냅샷 {want_now} · 확대 {off['zoom']['z']:.2f}")

    # 자 검사: 틀 안에 보이는 말풍선만 세면 확대 뒤 수가 줄어야 한다 (전체를 세는 판정이 잘림을 못 가리는 자가 아님을 보인다)
    pg.evaluate(f"Plaza.zoom.set({ZOOM_MAX}, 170, 100)")
    inview = sum(d["inView"] for d in pg.evaluate(BUBBLES_JS))
    C.check(G, "자 검사: 왼쪽 위 4배에서 틀 안에 보이는 것만 세면 「다름」", inview < want_now, f"틀 안 {inview} / 전체 {want_now}")

    # 범위·가장자리
    pg.evaluate("Plaza.zoom.reset()")
    x, y = mid(pg)
    pinch(pg, x, y, 20, 400)
    zmax = zs(pg)["z"]
    drag(pg, x, y, 3000, 3000)
    b_edge, z_edge = box(pg), zs(pg)
    drag(pg, x, y, -6000, -6000)
    b_edge2 = box(pg)
    pinch(pg, x, y, 300, 20)
    zmin, b_min = zs(pg)["z"], box(pg)
    C.check(G, f"확대 범위 1~{ZOOM_MAX}배, 끝까지 끌어도 가장자리 밖이 안 보임",
            abs(zmax - ZOOM_MAX) < 1e-6 and covers(b_edge) and covers(b_edge2) and abs(zmin - 1) < 1e-6 and full_view(b_min),
            f"20배로 벌림 → {zmax:.2f} · 왼쪽 위 끝 가운데 ({z_edge['cx']:.0f},{z_edge['cy']:.0f}) · 오므림 → {zmin:.2f}")
    probe = json.loads(json.dumps(b_edge))
    probe["stage"]["l"] += 40
    probe["stage"]["r"] += 40
    C.check(G, "자 검사: 장면이 40px 밀려 가장자리가 보이면 「밖」", not covers(probe) and not full_view(probe), "")

    # 버튼 · 두 번 탭
    pg.tap("#pzZoom [data-z=in]")
    pg.tap("#pzZoom [data-z=in]")
    za = zs(pg)["z"]
    pg.tap("#pzZoom [data-z=out]")
    zb = zs(pg)["z"]
    pg.tap("#pzZoom [data-z=fit]")
    zc, bc = zs(pg)["z"], box(pg)
    C.check(G, "버튼 + + − 전체 보기", abs(za - 2.25) < 1e-3 and abs(zb - 1.5) < 1e-3 and abs(zc - 1) < 1e-6 and full_view(bc),
            f"{za:.2f} → {zb:.2f} → {zc:.2f}")
    x, y = mid(pg)
    pg.touchscreen.tap(x, y)
    pg.touchscreen.tap(x, y)
    zd = zs(pg)["z"]
    pg.clock.run_for(1000)
    pg.touchscreen.tap(x, y)
    pg.touchscreen.tap(x, y)
    ze = zs(pg)["z"]
    C.check(G, "두 번 탭 2배, 다시 두 번 탭 전체 보기", abs(zd - 2) < 1e-3 and abs(ze - 1) < 1e-6, f"{zd:.2f} → {ze:.2f}")
    ctx.close()

    # 자 검사: 틀린 첫 화면(2배, 옛 「구역 넷」 자르기)을 「전체 아님」으로
    ctx, pg = open_("mode=now&motion=0")
    pg.evaluate("Plaza.zoom.set(2)")
    probe2 = box(pg)
    pg.evaluate("""() => { const w = document.getElementById('pzWrap'), k = w.clientWidth / 880;
      w.style.height = Math.round(468 * k) + 'px'; document.getElementById('pzStage').style.transform = `translate(${-40 * k}px, ${-300 * k}px) scale(${k})`; }""")
    probe3 = box(pg)
    ctx.close()
    C.check(G, "자 검사: 2배 첫 화면·옛 구역 넷 자르기를 「전체 아님」", not full_view(probe2) and not full_view(probe3),
            f"2배 {fmt_box(probe2)} · 옛 자르기 {fmt_box(probe3)}")
    # 자 검사: 동쪽 동네로 시작한 첫 화면은 「중앙 아님」, 동네 띠를 숨기면 「띠 없음」, 장면(세계) 상자로 재면 「전체 아님」
    ctx, pg = open_("mode=now&motion=0&district=east")
    pe = box(pg)
    pg.evaluate("document.getElementById('pzMap').hidden = true")
    pm = box(pg)
    ctx.close()
    pw = dict(b0, stage=b0["world"])
    C.check(G, "자 검사: 동쪽 동네로 시작하면 「중앙 아님」, 동네 띠를 숨기면 「띠 없음」, 두 동네를 이은 장면 상자로 재면 「전체 아님」",
            pe["d"] == "east" and full_view(pe) and not map_in_frame(pm) and not full_view(pw),
            f"동쪽 시작 {pe['d']} · 띠 숨김 {pm['map']} · 세계 상자 {fmt_box(pw)}")

    # 리플레이를 확대한 채 끝까지
    date = busiest["date"]
    ctx, pg = open_(f"view=replay&motion=1&date={date}&autopause=0&speed=600", motion=True)
    pg.evaluate(f"Plaza.replay({{date: '{date}', speed: 600, autopause: false}})")
    x, y = mid(pg)
    pinch(pg, x, y, 50, 125)
    drag(pg, x, y, 60, 30)
    zr = zs(pg)
    pg.clock.run_for(150_000)
    st = pg.evaluate("Plaza.stats()")
    ctx.close()
    C.check(G, f"확대한 채 리플레이 {date} 끝까지 (600×, 연출 켬)",
            st["emitted"] == st["expected"] == busiest["bubbles"] and not st["playing"] and abs(st["zoom"]["z"] - zr["z"]) < 1e-6 and zr["z"] > 2,
            f"말풍선 {st['emitted']} / 파일 {st['expected']} / index {busiest['bubbles']} · 확대 {st['zoom']['z']:.2f}")

    # 캡처: 처음 전체 보기 · 분수 쪽을 벌려 확대한 상태 (연출 켬)
    if capture:
        ctx, pg = open_("mode=now&motion=1", motion=True)
        pg.evaluate("document.fonts.ready")
        pg.screenshot(path=str(capture[0]))
        w = box(pg)["wrap"]
        fit = zs(pg)["fit"]
        fx, fy = w["l"] + 690 * fit, w["t"] + 600 * fit
        pinch(pg, fx, fy, 40, 110)
        pg.clock.run_for(1500)
        pg.screenshot(path=str(capture[1]))
        ctx.close()
    return stray


# ── 지도 M1: 동네 (docs/design/motion-and-map.md 3절) ──
# 화면 요소 상자를 세계(장면) 좌표로: 틀 밖(다른 동네)이어도 같은 식으로 되돌린다
WORLD_BOXES_JS = """() => { const s = Plaza.stats(), z = s.zoom, w = document.getElementById('pzWrap').getBoundingClientRect(), k = z.fit * z.z;
  const back = (r) => [z.cx + (r.left - w.left - 1376 * z.fit / 2) / k, z.cy + (r.top - w.top - 768 * z.fit / 2) / k,
                       z.cx + (r.right - w.left - 1376 * z.fit / 2) / k, z.cy + (r.bottom - w.top - 768 * z.fit / 2) / k];
  const items = [...document.querySelectorAll('#pzThings .pz-thing, #pzThings .pz-zone, #pzThings .pz-door')].map((e) =>
    ({what: (e.className.split(' ')[0]) + ':' + (e.dataset.zone || e.dataset.place || e.dataset.to), box: back(e.getBoundingClientRect())}));
  for (const [zone, list] of Object.entries(s.slots)) for (const [x, y] of list) items.push({what: 'slot:' + zone, box: [x - 30, y - 95, x + 30, y]});
  return {items, lots: s.lots}; }"""


def lot_hits(items: list, lots: dict) -> list[str]:
    """빈 땅 상자와 겹치는 소품·이름표·문 팻말·선 자리(사람 크기 상자)."""
    out = []
    for name, (cx, cy, w, h) in lots.items():
        L = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        for it in items:
            b = it["box"]
            if b[0] < L[2] and b[2] > L[0] and b[1] < L[3] and b[3] > L[1]:
                out.append(f"{name}×{it['what']}")
    return out


WEST = -1376   # 지도 M2: 시장 거리 동네의 왼쪽 끝(세계 x -1376~0, 중앙 좌표는 앞 판 그대로)


def door_gap(xs: list[float], east: float = 1376, door_in: float = 1376 + 330) -> list[float]:
    """동네 사이 걷기에서 문과 문 사이(중앙 그림 끝 ~ 동쪽 들어오는 문 앞)를 걸어간 자리. 순간 이동이면 비어 있다."""
    return [x for x in xs if east + 1 < x < door_in - 40]


def door_gap_west(xs: list[float], door_out: float = 24, door_in: float = WEST + 1265) -> list[float]:
    """서쪽으로: 중앙 서쪽 문(왼쪽 끝, x 24 — 동쪽 문 1352 의 거울 자리) 앞 ~ 시장 거리 들어오는 문(주랑 아치) 뒤 사이를 걸어간 자리."""
    return [x for x in xs if door_in + 40 < x < door_out - 1]


# 중앙 동네의 시장 거리 흔적(10-23): 시장 거리는 샘·정원처럼 중앙 끝의 문 팻말 하나로만 보인다.
# 중앙 그림 안(x 0~1376)에 입구·노점 소품·이름표·등·팻말, 아치 그림(zones/arch.png, 아치가 그려진 맑은 판 agora_bg_gate)이 있거나
# 「← 시장 거리」 팻말이 왼쪽 끝(샘·정원 팻말과 거울 자리, 끝에서 100px 안)이 아니면 흔적이다
CENTER_TRACE_JS = """() => { const s = Plaza.stats(), z = s.zoom, w = document.getElementById('pzWrap').getBoundingClientRect(), k = z.fit * z.z;
  const back = (r) => [z.cx + (r.left - w.left - 1376 * z.fit / 2) / k, z.cx + (r.right - w.left - 1376 * z.fit / 2) / k];
  const items = [...document.querySelectorAll('#pzThings > *')].map((e) => ({cls: e.className.split(' ')[0], zone: e.dataset.zone || '', to: e.dataset.to || '',
    src: (e.querySelector('img') || {}).getAttribute ? e.querySelector('img').getAttribute('src') : '', x: back(e.getBoundingClientRect())}));
  const bg = document.querySelector('#pzStage .pz-dist[data-d=center] .pz-bg').getAttribute('src') || '';
  return {items, bg}; }"""


def center_traces(items: list, bg: str) -> list[str]:
    out = [f"배경 {bg.rsplit('/', 1)[-1]}"] if "agora_bg_gate" in bg else []
    for it in items:
        x0, x1 = it["x"]
        inside = x1 > 0 and x0 < 1376
        if not inside:
            continue
        if it["zone"] in ("arch", "market") or any(k in (it["src"] or "") for k in ("zones/arch", "props/stall", "zones/mailbox")) \
                or it["cls"] in ("pz-lamp", "pz-stallsign"):
            out.append(f"{it['cls']}:{it['zone'] or it['src']} x {x0:.0f}")
        if it["cls"] == "pz-door" and it["to"] == "west" and x0 > 100:
            out.append(f"문 팻말 → 시장 거리 x {x0:.0f}")
    return out


def district_checks(C: Checks, browser, url, at, snap, want_now, errs):
    G = "동네 (지도 M1·M2)"
    P = snap["plaza"]

    def open_(q, motion, dev=None):
        ctx = browser.new_context(**(dev or {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1}),
                                  reduced_motion="no-preference" if motion else "reduce")
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(f"동네: {e}"))
        pg.clock.install(time=at)
        pg.goto(f"{url}/?{q}")
        pg.wait_for_load_state("networkidle")
        pg.clock.run_for(2500)
        return ctx, pg

    # 1. 남은 빈 땅(W2. C1 은 12-22 환영 정자 은퇴로 돌아왔다가 같은 날 오늘의 질문 자리. W1·E1 은 10-23 장소, E2 는 10-25 물음 우물)에 아무것도 안 섰다 (자 검사: 빈 땅 하나를 카페·노점 앞으로 옮기면 「겹침」)
    ctx, pg = open_("mode=now&motion=0", False)
    W = pg.evaluate(WORLD_BOXES_JS)
    hits = lot_hits(W["items"], W["lots"])
    probe = lot_hits(W["items"], dict(W["lots"], E1=[EAST + 835, 640, 150, 80]))
    probe_w = lot_hits(W["items"], dict(W["lots"], W1탐침=[WEST + 590, 600, 150, 80]))   # 12-23 W1 이 진짜 빈 땅이 되어 탐침 이름을 따로 둔다
    st = pg.evaluate("Plaza.stats()")
    # 빈 땅 기대값은 화면 정의에서 셈: 후보(spareLots) 가운데 어느 장소의 lot 도 아닌 것. 12-22 지금은 C1 에 이젤 칠판 가안이 있어 W2 하나
    used = {json.dumps(p["lot"]) for p in (st.get("places") or {}).values()}
    want_lots = sorted(k for k, v in (st.get("spareLots") or {}).items() if json.dumps(v) not in used)
    home = {"W": (WEST, 0), "C": (0, EAST), "E": (EAST, EAST + 1376)}
    lot_in = all(home[k[0]][0] < v[0] < home[k[0]][1] for k, v in W["lots"].items())
    C.check(G, f"남은 빈 땅 {want_lots}(후보 W1·W2·C1 중 장소가 안 선 곳 — 12-23 W1 은 골드 장부가 노점 줄로 옮겨 돌아옴, 12-22 C1 은 이젤 칠판, E1 은 10-23 장소, E2 는 10-25 물음 우물)이 이름대로의 동네 안에 있고 소품·장소·이름표·문 팻말·선 자리가 안 겹침",
            sorted(W["lots"]) == want_lots and want_lots == ["W1", "W2"] and not hits and lot_in,
            f"빈 땅 {list(W['lots'])} · 잰 상자 {len(W['items'])} · 겹침 {hits[:3] or 0} · 동네 안 {lot_in}")
    C.check(G, "자 검사: 빈 땅 하나를 카페 앞(E1)·노점 앞(W1탐침)에 두면 「겹침」", bool(probe) and bool(probe_w), ", ".join((probe + probe_w)[:4]))
    # 2. 구역은 동네별로: 입구·노점은 서쪽, 세 구역은 동쪽, 말풍선 합 = 스냅샷 (다른 동네 말풍선도 원장 행)
    east_want = sum(1 for r in P["residents"] if r["bubble"] and (r.get("zone") or "fountain") in M1_MOVED)
    west_want = sum(1 for r in P["residents"] if r["bubble"] and (r.get("zone") or "fountain") in M2_MOVED)
    d = st["districts"]
    C.check(G, "구역 동네별: 서쪽 둘(입구·노점)·중앙 다섯·동쪽 셋(거울샘·카페·벤치), 말풍선은 모든 동네 합 = 스냅샷, 서쪽·동쪽 말풍선 = 옮긴 구역 사람 수",
            sorted(d["east"]["zones"]) == sorted(M1_MOVED) and sorted(d["west"]["zones"]) == sorted(M2_MOVED) and len(d["center"]["zones"]) == 5
            and d["west"]["bubbles"] + d["center"]["bubbles"] + d["east"]["bubbles"] == st["bubblesOnStage"] == want_now
            and d["east"]["bubbles"] == east_want and d["west"]["bubbles"] == west_want,
            f"서쪽 {d['west']} · 중앙 {d['center']} · 동쪽 {d['east']} · 화면 {st['bubblesOnStage']} · 스냅샷 {want_now} · 기대 서쪽 {west_want} 동쪽 {east_want}")
    # 노점 넷: 소품 넷, 등 = 부탁 앞 넷 (앞 판 둘)
    stalls = pg.evaluate("document.querySelectorAll('#pzThings .pz-thing[data-zone=market]').length")
    lamps = pg.evaluate("document.querySelectorAll('#pzThings .pz-lamp').length")
    C.check(G, "시장 거리 노점 넷, 등 = 부탁 수(넷까지)", stalls == 4 and lamps == min(4, len(P.get("market") or [])),
            f"노점 {stalls} · 등 {lamps} · 부탁 {len(P.get('market') or [])}")
    stall_sign_checks(C, browser, url, at, snap, errs)
    # 3. 동네 띠: 칸마다 점 수 = 그 동네 사람 수, 동쪽·서쪽 칸을 누르면 그 동네 전체 보기, 문 팻말로 다시 중앙
    dots = pg.evaluate("[...document.querySelectorAll('#pzMap [data-to]')].map((b) => [b.dataset.to, b.querySelectorAll('.pz-mm i').length, b.querySelectorAll('.pz-mm i.t').length])")
    pg.click("#pzMap [data-to=east]")
    b1 = pg.evaluate(BOX_JS)
    pg.click("#pzThings .pz-door[data-to=center] >> nth=1")   # 「→ 중앙」 팻말은 둘: 시장 거리 쪽(0)·샘·정원 쪽(1)
    b2 = pg.evaluate(BOX_JS)
    pg.click("#pzMap [data-to=west]")
    b3 = pg.evaluate(BOX_JS)
    pg.click("#pzThings .pz-door[data-to=center] >> nth=0")
    b4 = pg.evaluate(BOX_JS)
    ctx.close()
    C.check(G, "동네 띠: 칸 셋(서→동)마다 점 = 그 동네 사람(진한 점 = 말풍선), 동쪽·서쪽 칸을 누르면 그 동네 전체, 문 팻말을 누르면 다시 중앙",
            dots == [[k, d[k]["figures"], d[k]["bubbles"]] for k in ("west", "center", "east")]
            and b1["d"] == "east" and full_view(b1) and b2["d"] == "center" and full_view(b2)
            and b3["d"] == "west" and full_view(b3) and b4["d"] == "center" and full_view(b4),
            f"점 {dots} · 동쪽 칸 {b1['d']} → 문 팻말 {b2['d']} · 서쪽 칸 {b3['d']} → 문 팻말 {b4['d']}")
    # 3-2. 중앙에 시장 거리 흔적 없음(맑은 판·흐린 판 둘 다). 자 검사: 옛 판의 아치 소품·아치 그린 배경·가운데 문 팻말을 끼우면 「흔적」
    traces, sides = {}, {}
    for sky, q in (("맑음", "mode=now&motion=0&weather=clear-day"), ("흐림", "mode=now&motion=0&weather=cloudy-day")):
        ctx, pg = open_(q, False)
        T = pg.evaluate(CENTER_TRACE_JS)
        ctx.close()
        traces[sky] = center_traces(T["items"], T["bg"])
        doors = {it["to"]: it["x"] for it in T["items"] if it["cls"] == "pz-door" and -1 < it["x"][0] < 1377 and it["x"][1] < 1377}
        sides[sky] = (doors.get("west"), doors.get("east"), T["bg"].rsplit("/", 1)[-1])
    fake = [{"cls": "pz-thing", "zone": "", "to": "", "src": "img/zones/arch.png", "x": [286, 414]},
            {"cls": "pz-door", "zone": "", "to": "west", "src": "", "x": [295, 365]}]
    probe_t = center_traces(fake, "img/background/agora_bg_gate.png")
    mirror = all(w and e and w[0] < 100 and e[1] > 1276 and abs(w[0] - (1376 - e[1])) < 40 for w, e, _ in sides.values())
    C.check(G, "중앙 광장에 시장 거리 흔적 없음(맑음·흐림): 입구·노점 소품·이름표·등·팻말·아치 그림 0, 「← 시장 거리」 팻말은 「샘·정원 →」 팻말과 거울 자리(양쪽 끝)",
            not traces["맑음"] and not traces["흐림"] and mirror and sides["흐림"][2] != sides["맑음"][2],
            f"흔적 {traces} · 팻말 x(서·동)·배경 {sides}")
    C.check(G, "자 검사: 옛 아치 소품·아치 그린 배경·가운데 문 팻말을 끼우면 「흔적」 3", len(probe_t) == 3, ", ".join(probe_t))
    # 4. 동네 사이 걷기 (연출 켬): 중앙 사람 하나를 카페로 보낸다 → 중앙 문까지 걸어가 사라졌다가 동쪽 아치 문에서 나타나 카페 자리로.
    #    문과 문 사이를 걸어간 자리 0, 걷는 동안 말풍선 수·카메라 그대로. 연출 끔이면 바로 그 자리
    ctx, pg = open_("mode=now&motion=1", True)
    who = next(r["id"] for r in P["residents"] if (r.get("zone") or "fountain") == "fountain")
    b0 = pg.evaluate("Plaza.stats().bubblesOnStage")
    pg.evaluate(f"Plaza.walkTo('{who}', 'cafe')")
    xs, bs, ds = [], set(), set()
    for _ in range(300):
        pg.clock.run_for(100)
        v = pg.evaluate(f"(() => {{ const e = document.querySelector('.pz-agent[data-id=\"{who}\"]'); const s = Plaza.stats(); return [parseFloat(e.style.left), parseFloat(e.style.top), s.bubblesOnStage, s.district]; }})()")
        xs.append(v[0]); bs.add(v[2]); ds.add(v[3])
    slot = pg.evaluate("Plaza.stats().slots.cafe[0]")
    ctx.close()
    pre = [x for x in xs if x <= EAST]
    post = [x for x in xs if x > EAST]
    gap = door_gap(xs)
    arrived = abs(xs[-1] - slot[0]) < 1
    C.check(G, "동네 사이 걷기(연출 켬): 중앙 문까지 걸어가 사라지고 동쪽 아치 문에서 나타나 카페 자리로 — 문과 문 사이 걸은 자리 0, 말풍선 수·카메라 그대로",
            pre and post and max(pre) > 1300 and min(post) >= EAST + 300 and not gap and arrived and bs == {b0} and ds == {"center"},
            f"중앙 쪽 마지막 x {max(pre or [0]):.0f} · 동쪽 첫 x {min(post or [0]):.0f} · 사이 {len(gap)} · 도착 {arrived} · 말풍선 {sorted(bs)} · 카메라 {sorted(ds)}")
    straight = [1300 + i * 40 for i in range(20)]
    C.check(G, "자 검사: 문을 거치지 않고 곧장 걸은 길(1300→2060)은 「사이를 걸음」", bool(door_gap(straight)), f"사이 {len(door_gap(straight))}점")
    ctx, pg = open_("mode=now&motion=0", False)
    pg.evaluate(f"Plaza.walkTo('{who}', 'cafe')")
    x_off = pg.evaluate(f"parseFloat(document.querySelector('.pz-agent[data-id=\"{who}\"]').style.left)")
    ctx.close()
    C.check(G, "연출 끔: 다른 동네 자리로 바로 (걷기 없음)", abs(x_off - slot[0]) < 1, f"x {x_off:.0f} · 자리 {slot[0]}")
    # 4-2. 서쪽으로(연출 켬): 중앙 사람 하나를 노점으로 → 중앙 서쪽 문(왼쪽 끝)까지 걸어가 사라지고 시장 거리 주랑 아치 문에서 나타나 노점 자리로
    ctx, pg = open_("mode=now&motion=1", True)
    pg.evaluate(f"Plaza.walkTo('{who}', 'market')")
    xw, bw, dw = [], set(), set()
    for _ in range(500):   # 분수 → 중앙 서쪽 문 → 주랑 아치 문 → 노점은 동쪽 길보다 길다(약 1,250 장면 px)
        pg.clock.run_for(100)
        v = pg.evaluate(f"(() => {{ const e = document.querySelector('.pz-agent[data-id=\"{who}\"]'); const s = Plaza.stats(); return [parseFloat(e.style.left), s.bubblesOnStage, s.district]; }})()")
        xw.append(v[0]); bw.add(v[1]); dw.add(v[2])
    slot_m = pg.evaluate("Plaza.stats().slots.market")
    ctx.close()
    pre_w = [x for x in xw if x >= 0]
    post_w = [x for x in xw if x < 0]
    gap_w = door_gap_west(xw)
    arrived_w = any(abs(x - slot_m[0][0]) < 1 for x in xw)   # 노점은 서성이는 구역이라 닿은 뒤 자리 둘레를 돈다 — 걸은 길에 첫 자리가 있는지
    C.check(G, "서쪽으로 걷기(연출 켬): 중앙 서쪽 문까지 걸어가 사라지고 시장 거리 주랑 아치 문에서 나타나 노점 자리로 — 문과 문 사이 걸은 자리 0, 말풍선 수·카메라 그대로",
            pre_w and post_w and min(pre_w) < 60 and max(post_w) <= WEST + 1265 + 1 and not gap_w and arrived_w and bw == {b0} and dw == {"center"},
            f"중앙 쪽 마지막 x {min(pre_w or [0]):.0f} · 서쪽 첫 x {max(post_w or [0]):.0f} · 사이 {len(gap_w)} · 도착 {arrived_w} · 말풍선 {sorted(bw)} · 카메라 {sorted(dw)}")
    straight_w = [400 - i * 40 for i in range(20)]
    C.check(G, "자 검사: 문을 거치지 않고 곧장 서쪽으로 걸은 길(400→-360)은 「사이를 걸음」", bool(door_gap_west(straight_w)), f"사이 {len(door_gap_west(straight_w))}점")
    # 5. 폰: 동쪽·서쪽 칸 탭 → 그 동네 전체 + 띠는 그대로
    ctx, pg = open_("mode=now&motion=0", False, PHONE_DEVICE)
    got = []
    for to in ("east", "west"):
        m = pg.locator(f"#pzMap [data-to={to}]").bounding_box()
        pg.touchscreen.tap(m["x"] + m["width"] / 2, m["y"] + m["height"] / 2)
        pg.clock.run_for(400)
        got.append(pg.evaluate(BOX_JS))
    ctx.close()
    C.check(G, "폰: 동네 띠의 동쪽·서쪽 칸을 탭하면 그 동네 전체 + 띠 그대로",
            [b["d"] for b in got] == ["east", "west"] and all(full_view(b) and map_in_frame(b) for b in got),
            " · ".join(f"{b['d']} {fmt_box(b)}" for b in got))


STALL_SIGNS_JS = """() => { const w = document.getElementById('pzWrap').getBoundingClientRect(), r = (e) => e.getBoundingClientRect();
  const box = (b) => [b.left, b.top, b.right, b.bottom];
  const signs = [...document.querySelectorAll('#pzThings .pz-stallsign')].map((e) => { const sp = e.querySelector('span');
    return {i: e.dataset.stall == null ? -1 : +e.dataset.stall, text: e.textContent.replace(/^● /, ''), full: e.title, box: box(r(e)),
            clipped: sp.scrollHeight > sp.clientHeight + 1 || e.scrollWidth > e.clientWidth + 1}; });
  const stalls = [...document.querySelectorAll('#pzThings .pz-thing[data-zone=market]')].map((e) => { const b = r(e); return (b.left + b.right) / 2; });
  const others = [...document.querySelectorAll('#pzThings .pz-zone, #pzThings .pz-door, #pzThings .pz-lamp, #pzThings .pz-note:not(.pz-stallsign)')].map((e) => box(r(e)));
  return {signs, stalls, others, wrap: box(w)}; }"""


def _overlap(a, b):
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def stall_sign_checks(C: Checks, browser, url, at, snap, errs):
    """노점 팻말: 칸마다 그 칸 부탁 제목 하나, 제목 수 = min(부탁, 4). 녹화 자료 + 부탁 여섯(긴 제목·금화)·둘을 끼운 스냅샷으로
    데스크톱 1440·폰 390 에서 서쪽 동네를 띄우고 잰다: 팻말끼리·이름표·문 팻말·등과 겹침 0, 틀 밖으로 나감 0, 짧은 제목(30자 이하) 말줄임 0."""
    G = "동네 (지도 M1·M2)"
    base = snap["plaza"].get("market") or []
    long80 = "가" * 20 + " 나다라마바사 " * 8
    six = [dict(id=f"rq_sign{i}", **{"from": None, "to": None}, title=t, state="open", in_return_for=None, lit=i == 1,
                reward=30 if i == 2 else None, reward_state="held" if i == 2 else None)
           for i, t in enumerate(["사진 설명 한 줄 부탁", "팔레트 이름 짓기와 색 이름 다섯 개 붙이기", long80[:80],
                                  "한국어 요약 검수", "다섯째 부탁(안 보여야 함)", "여섯째"])]
    cases = [("녹화 자료", None), ("부탁 여섯(긴 제목·금화·등)", six), ("부탁 둘", six[:2])]
    for label, dev in (("데스크톱 1440", {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1}), ("폰 390", PHONE_DEVICE)):
        for name, market in cases:
            ctx = browser.new_context(**dev, reduced_motion="reduce")
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(f"노점 팻말: {e}"))
            mk = base if market is None else market
            if market is not None:
                body = json.dumps(dict(snap, plaza=dict(snap["plaza"], market=market)), ensure_ascii=False)
                pg.route("**/snapshot.json*", (lambda b: lambda rt: rt.fulfill(status=200, content_type="application/json", body=b))(body))
            pg.clock.install(time=at)
            pg.goto(f"{url}/?mode=now&motion=0")
            pg.wait_for_load_state("networkidle")
            pg.clock.run_for(2500)
            m = pg.locator("#pzMap [data-to=west]").bounding_box()
            if dev.get("has_touch"):
                pg.touchscreen.tap(m["x"] + m["width"] / 2, m["y"] + m["height"] / 2)
            else:
                pg.mouse.click(m["x"] + m["width"] / 2, m["y"] + m["height"] / 2)
            pg.clock.run_for(800)
            S = pg.evaluate(STALL_SIGNS_JS)
            ctx.close()
            sg, want = S["signs"], min(len(mk), 4)
            texts_ok = [s["i"] for s in sg] == list(range(want)) and all(0 <= s["i"] < len(mk) and s["full"] == mk[s["i"]]["title"] and s["text"].endswith(mk[s["i"]]["title"]) for s in sg)
            under = all(0 <= s["i"] < len(S["stalls"]) and abs((s["box"][0] + s["box"][2]) / 2 - S["stalls"][s["i"]]) < 2 for s in sg)
            pair = [(a["i"], b["i"]) for k, a in enumerate(sg) for b in sg[k + 1:] if _overlap(a["box"], b["box"])]
            other = [s["i"] for s in sg for o in S["others"] if _overlap(s["box"], o)]
            W = S["wrap"]
            out = [s["i"] for s in sg if s["box"][0] < W[0] or s["box"][2] > W[2] or s["box"][1] < W[1] or s["box"][3] > W[3]]
            clip = [s["i"] for s in sg if s["clipped"] and 0 <= s["i"] < len(mk) and len(mk[s["i"]]["title"]) <= 30]
            C.check(G, f"노점 팻말 {label} · {name}: 제목 수 = min(부탁, 4), 칸마다 그 칸 제목 하나(칸 아래 가운데), 겹침·틀 밖·짧은 제목 말줄임 0",
                    len(sg) == want and texts_ok and under and not pair and not other and not out and not clip,
                    f"팻말 {len(sg)} · 기대 {want} · 칸 {[s['i'] for s in sg]} · 제목 일치 {texts_ok} · 칸 아래 {under} · 서로 겹침 {pair or 0} · 다른 것과 겹침 {other or 0} · 틀 밖 {out or 0} · 말줄임 {clip or 0}")
    probe = [[0, 0, 150, 30], [140, 0, 290, 30]]
    C.check(G, "자 검사: 10px 겹친 두 팻말 상자는 「겹침」", _overlap(*probe), str(probe))


def until(pg, expr, tries=30):
    """가짜 시계(clock.install) 아래선 wait_for_function 이 안 돈다(rAF·타이머가 멈춰 있음). 진짜 시간으로 물어본다."""
    for _ in range(tries):
        if pg.evaluate(expr):
            return True
        pg.wait_for_timeout(100)
    return False


def desktop_zoom_checks(C: Checks, browser, url, at, errs, reqs):
    """데스크톱: 전체 보기에서 휠은 페이지 스크롤, 더블클릭·마우스 끌기·확대 중 휠, 확대 중에도 모드 버튼이 눌린다."""
    G = "데스크톱 확대 (Chromium)"
    ctx = browser.new_context(viewport={"width": 1280, "height": 480}, device_scale_factor=1, reduced_motion="reduce")   # 페이지가 스크롤되는 높이
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(f"desktop: {e}"))
    pg.on("request", lambda r: reqs.append(r.url))
    pg.clock.install(time=at)
    pg.goto(f"{url}/?mode=now&motion=0")
    pg.wait_for_load_state("networkidle")
    pg.clock.run_for(3000)
    w = pg.evaluate(BOX_JS)["wrap"]
    x, y = (w["l"] + w["r"]) / 2, w["t"] + 120
    pg.mouse.move(x, y)
    pg.mouse.wheel(0, 300)
    until(pg, "scrollY > 0")
    pg.wait_for_timeout(800)   # 부드러운 스크롤 꼬리가 끝날 때까지 (안 기다리면 뒤 판정의 scrollY 가 몇 px 흔들린다)
    sy, z0 = pg.evaluate("scrollY"), pg.evaluate("Plaza.stats().zoom.z")
    C.check(G, "전체 보기에서 장면 위 휠 = 페이지 스크롤 (확대 안 함)", sy > 0 and z0 == 1, f"scrollY {sy} · 확대 {z0}")
    pg.evaluate("scrollTo(0, 0)")
    until(pg, "scrollY === 0")
    pg.wait_for_timeout(300)
    sy0 = pg.evaluate("scrollY")
    pg.mouse.dblclick(x, y)
    za = pg.evaluate("Plaza.stats().zoom")
    pg.mouse.move(x, y)
    pg.mouse.down()
    pg.mouse.move(x - 120, y - 60, steps=6)
    pg.mouse.up()
    zb = pg.evaluate("Plaza.stats().zoom")
    pg.mouse.wheel(0, -200)
    pg.wait_for_timeout(800)
    zc, sy2 = pg.evaluate("Plaza.stats().zoom"), pg.evaluate("scrollY")
    C.check(G, "더블클릭 2배 · 마우스로 끌어 이동 · 확대 중 휠은 확대 (페이지는 안 움직임)",
            abs(za["z"] - 2) < 1e-3 and zb["cx"] - za["cx"] > 40 and zc["z"] > zb["z"] + 0.1 and sy2 == sy0,
            f"{za['z']:.2f} · 가운데 x {za['cx']:.0f}→{zb['cx']:.0f} · 휠 → {zc['z']:.2f} · scrollY {sy0}→{sy2}")
    pg.click("#pzModeChip [data-mode=replay]")
    mode = pg.evaluate("Plaza.stats().mode")
    pg.click("#pzZoom [data-z=fit]")
    zf = pg.evaluate("Plaza.stats().zoom.z")
    ctx.close()
    C.check(G, "확대 중에도 장면 위 버튼이 눌린다 (모드 「리플레이」 · 「전체 보기」)", mode == "replay" and zf == 1, f"모드 {mode} · 확대 {zf}")


# ── 6. 대화 보기 (말풍선이 행동 종류만 보여 무슨 말을 했는지 모른다는 피드백) ──
# 말풍선 = 원장 행의 공개 본문 앞 16자, 캐릭터를 누르면 그 에이전트 글 전문, 장면 아래 「최근 이야기」.
# 본문은 서버 공개 문(threads.json·threads/·requests/·agents/)에서만 읽고 textContent 로만 넣는다
BUBBLE_CHARS = 16
TAG_MARK = "<img src=x"          # stage3_data TAG_REMARK 의 앞. 화면에 글자로 보여야 한다
HELD_MARK = "/Users/lilac"       # stage3_data 에서 보류된 글. 화면 어디에도 없어야 한다
LONG_MIN_LINES = 8                # stage3_data LONG_POST 는 줄바꿈 8개 + 긴 줄 꺾임
TALK_JS = """() => [...document.querySelectorAll('#pzTalk > li.pz-ti')].map((li) => ({
  event: li.dataset.event, type: li.dataset.type, post: li.dataset.post || null,
  state: [...li.classList].find((c) => c.startsWith('st-')),
  body: (li.querySelector('.pz-tb:not(.note)') || {}).textContent ?? null,
  note: (li.querySelector('.pz-tb.note') || {}).textContent ?? null,
  targets: [...li.querySelectorAll('.pz-tl')].map((b) => b.dataset.target || null) }))"""
MORE_JS = "() => { const m = document.getElementById('pzTalkMore'); let n = 0; while (!m.hidden && n < 50) { m.click(); n++; } return n; }"
# 본문 칸 안에 요소가 하나라도 생기면 innerHTML 로 들어간 것이다
XSS_JS = """() => ({ flag: window.__xss ?? null,
  els: document.querySelectorAll('.pz-tb *, .pz-bs *, .pz-bk *, .pz-tl q *, .pz-intro *').length,
  literal: document.body.textContent.includes('<img src=x') })"""
WHO_JS = """() => { const m = document.getElementById('pzWho'), sh = m.querySelector('.pz-sheet'), r = sh.getBoundingClientRect();
  const lists = m.querySelectorAll('.pz-wholist');
  const posts = lists.length ? [...lists[0].querySelectorAll(':scope > li.pz-ti')].map((li) => ({ post: li.dataset.post,
    body: (li.querySelector('.pz-tb:not(.note)') || {}).textContent ?? null, note: (li.querySelector('.pz-tb.note') || {}).textContent ?? null })) : [];
  const tb = [...m.querySelectorAll('.pz-tb')];
  const lines = tb.map((el) => Math.round(el.getBoundingClientRect().height / parseFloat(getComputedStyle(el).lineHeight)));
  return { open: !m.hidden, ready: m.dataset.ready === '1', title: document.getElementById('pzWhoT').textContent, posts, lines,
    over: tb.filter((el) => el.scrollWidth > el.clientWidth + 1).length + (sh.scrollWidth > sh.clientWidth + 1 ? 1 : 0),
    box: { l: r.left, t: r.top, r: r.right, b: r.bottom }, vw: innerWidth, vh: innerHeight, html: document.documentElement.outerHTML.includes('/Users/lilac') }; }"""


# 캐릭터끼리 겹치면 앞 캐릭터가 누름을 받는다. 그 캐릭터가 맨 위인 점을 몸 상자 안에서 찾는다
FIG_POINT_JS = """(id) => { const f = document.querySelector(`.pz-agent[data-id="${id}"]`), r = f.querySelector('.pz-body').getBoundingClientRect();
  for (const fy of [0.6, 0.4, 0.8, 0.25, 0.9]) for (const fx of [0.5, 0.3, 0.7, 0.15, 0.85]) {
    const x = r.left + r.width * fx, y = r.top + r.height * fy, e = document.elementFromPoint(x, y);
    if (e && e.closest('.pz-agent') === f) return [x, y]; }
  return [(r.left + r.right) / 2, r.top + r.height * 0.6]; }"""


def pclip(s: str, n: int) -> str:
    a = " ".join(s.split())
    return a[:n] + "…" if len(a) > n else a


def public_texts(pub: Path) -> dict:
    """정적 사본의 공개 문에서 글 id → 글 (서버가 public_view 로 낸 그대로)."""
    rd = lambda f: json.loads(f.read_text(encoding="utf-8"))
    posts = {p["id"]: p for p in rd(pub / "threads.json")["remarks"]}
    for f in sorted((pub / "threads").glob("*.json")):
        posts.update({p["id"]: p for p in rd(f)["posts"]})
    for f in sorted((pub / "agents").glob("*.json")):
        posts.update({p["id"]: p for p in rd(f)["recent_posts"]})
    return posts


def replay_rows(pub: Path) -> list[dict]:
    rows = []
    for f in sorted((pub / "replay").glob("20*.json")):
        rows += json.loads(f.read_text(encoding="utf-8"))["events"]
    return rows


def silent(rows: list[dict], i: int) -> bool:
    """렌더러와 같은 정의: 그 방문 뒤 같은 에이전트의 다음 방문 전까지 말풍선 행이 없다."""
    for n in rows[i + 1:]:
        if n["actor"] != rows[i]["actor"]:
            continue
        if n["type"] == "agent_visited":
            return True
        if n["bubble"]:
            return False
    return True


def talk_checks(C: Checks, browser, label, device, url, at, pub: Path, snap: dict, errs, reqs, phone: bool):
    G = f"대화 보기 ({label})"
    posts = public_texts(pub)
    rows = replay_rows(pub)
    P = snap["plaza"]
    ctx = browser.new_context(**device, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(f"{label}: {e}"))
    pg.on("request", lambda r: reqs.append(r.url))
    pg.clock.install(time=at)
    pg.goto(f"{url}/?mode=now&motion=0")
    pg.wait_for_load_state("networkidle")
    pg.clock.run_for(2000)
    st = pg.evaluate("Plaza.stats()")

    # 1. 말풍선 = 공개 본문 앞 16자. 말풍선 수는 그대로
    byid = {e["id"]: e for e in rows}
    want, bad = {}, []
    for r in P["residents"]:
        b = r["bubble"]
        e = b and byid.get(b["event_id"])
        if e and e["type"] == "post_created" and posts.get(e["subject"], {}).get("visibility") == "visible":
            want[r["id"]] = "“" + pclip(posts[e["subject"]]["body"], BUBBLE_CHARS) + "”"
    got = {b["id"]: b["words"] for b in st["bubbleTexts"] if b["words"] and b["words"].startswith("“")}
    bad = [k for k in set(want) | set(got) if want.get(k) != got.get(k)]
    C.check(G, "말풍선에 그 행의 공개 본문 앞 16자, 말풍선 수 = 스냅샷", not bad and len(st["bubbleTexts"]) == sum(1 for r in P["residents"] if r["bubble"])
            and want and not st["textsFailed"],
            f"본문 말풍선 {len(got)}/{len(want)} · 전체 {len(st['bubbleTexts'])} · 틀림 {bad[:2] or 0} · 못 읽음 {st['textsFailed'] or 0}")
    # 자 검사: 17자로 자르면 「틀림」
    probe = {k: "“" + pclip(posts[byid[r['bubble']['event_id']]['subject']]["body"], BUBBLE_CHARS + 1) + "”"
             for r in P["residents"] for k in [r["id"]] if k in want}
    C.check(G, "자 검사: 17자로 자른 기대값은 「틀림」", any(probe[k] != got.get(k) for k in probe), "")

    # 2. 최근 이야기: 지난 24시간 글 행 전부, 본문 = 공개 본문(줄바꿈 그대로), 가린 글은 본문 없이 표시, 답글·인용 연결
    pg.evaluate(MORE_JS)
    T = pg.evaluate(TALK_JS)
    since = dt.datetime.fromisoformat(snap["generated"]) - dt.timedelta(hours=24)
    recent = [e for e in rows if dt.datetime.fromisoformat(e["at"]) >= since]
    dom_posts = {t["post"]: t for t in T if t["type"] == "post_created"}
    miss, wrong, link_bad = [], [], []
    for e in recent:
        if e["type"] != "post_created":
            continue
        t, p = dom_posts.get(e["subject"]), posts.get(e["subject"])
        if not t:
            miss.append(e["subject"]); continue
        if p and p["visibility"] == "visible":
            if t["body"] != p["body"]:
                wrong.append(e["subject"])
        elif t["body"] is not None or not t["note"]:
            wrong.append(e["subject"])
        want_t = [x for x in (e["data"].get("reply_to"), e["data"].get("quote_of")) if x]
        if t["targets"] != want_t:
            link_bad.append(e["subject"])
    hidden = [t for t in T if t["type"] == "post_created" and posts.get(t["post"], {}).get("visibility") not in (None, "visible")]
    C.check(G, "최근 이야기: 지난 24시간 글 행 전부, 본문 글자 그대로(줄바꿈·이모지), 답글·인용 연결",
            not miss and not wrong and not link_bad and len(dom_posts) >= sum(1 for e in recent if e["type"] == "post_created"),
            f"글 행 {len(dom_posts)} (24시간 {sum(1 for e in recent if e['type'] == 'post_created')}) · 빠짐 {miss[:2] or 0} · 본문 틀림 {wrong[:2] or 0} · 연결 틀림 {link_bad[:2] or 0} · 가린·지운 글 {len(hidden)}")
    long_ok = any(t["body"] and t["body"].count("\n") >= 5 and "🍜" in t["body"] for t in T)
    C.check(G, "긴 글·여러 줄·이모지 글이 목록에 한 글자도 안 바뀌고 들어감", long_ok, "")
    # 말 없이 다녀간 방문
    idx = {e["id"]: i for i, e in enumerate(rows)}
    dom_sil = [t["event"] for t in T if t["type"] == "agent_visited"]
    want_sil = [e["id"] for i, e in enumerate(rows) if e["type"] == "agent_visited" and dt.datetime.fromisoformat(e["at"]) >= since and silent(rows, i)]
    fake = [x for x in dom_sil if not silent(rows, idx[x])]
    C.check(G, "말 없이 다녀간 방문은 「한 말 없음」으로, 말한 방문은 안 적음",
            not fake and set(want_sil) <= set(dom_sil) and want_sil,
            f"화면 {len(dom_sil)} · 24시간 기대 {len(want_sil)} · 말했는데 적힘 {fake or 0}")
    probe = [e["id"] for i, e in enumerate(rows) if e["type"] == "agent_visited" and not silent(rows, i)]
    C.check(G, "자 검사: 말한 방문을 넣으면 「말했는데 적힘」", bool(probe) and not silent(rows, idx[probe[0]]), f"말한 방문 {len(probe)}")

    # 3. 글자 그대로: HTML 처럼 생긴 본문이 요소가 되지 않는다
    x = pg.evaluate(XSS_JS)
    C.check(G, "본문은 글자로만 (innerHTML 없음): 태그 글자가 보이고 요소 0, 스크립트 안 돎",
            x["flag"] is None and x["els"] == 0 and x["literal"], f"__xss {x['flag']} · 본문 안 요소 {x['els']} · 글자 {x['literal']}")
    ctx2 = browser.new_context(**device)
    pg2 = ctx2.new_page()
    pg2.goto(f"{url}/?mode=now&motion=0")
    pg2.wait_for_load_state("networkidle")
    pg2.evaluate("(h) => document.getElementById('pzTalk').insertAdjacentHTML('beforeend', '<li><p class=\"pz-tb\">' + h + '</p></li>')",
                 '<img src=x onerror="window.__xss=1"> <b>굵게</b>')
    pg2.wait_for_timeout(300)
    x2 = pg2.evaluate(XSS_JS)
    ctx2.close()
    C.check(G, "자 검사: 같은 글자를 innerHTML 로 넣으면 「요소 생김」", x2["els"] > 0 and x2["flag"] == 1, f"요소 {x2['els']} · __xss {x2['flag']}")

    # 4. 캐릭터를 누르면 그 에이전트 글 전문 (긴 글 쓴 호두)
    long_id = next(p["id"] for p in posts.values() if (p.get("body") or "").startswith("호두의 긴 글"))
    aid = posts[long_id]["author"]["id"]
    aj = json.loads((pub / "agents" / f"{aid}.json").read_text(encoding="utf-8"))

    def fig_point(i):
        return pg.evaluate(FIG_POINT_JS, i)
    # 폰 전체 보기에선 캐릭터가 손가락보다 작아 브라우저가 누름을 옆 캐릭터로 붙인다(Chromium 터치 보정). 사람처럼 그 자리를 키우고 누른다
    pg.evaluate("scrollTo(0, 0)")
    zin = f"() => {{ const e = document.querySelector('.pz-agent[data-id=\"{aid}\"]'); Plaza.zoom.set(2.5, parseFloat(e.style.left), parseFloat(e.style.top) - 40); }}"
    pg.evaluate(zin)
    z0 = pg.evaluate("Plaza.stats().zoom.z")
    fx, fy = fig_point(aid)
    if phone:
        pg.touchscreen.tap(fx, fy)
    else:
        pg.mouse.click(fx, fy)
    pg.clock.run_for(600)
    until(pg, "document.getElementById('pzWho').dataset.ready === '1'")
    w = pg.evaluate(WHO_JS)
    want_p = [(p["id"], p["body"] if p["visibility"] == "visible" else None) for p in aj["recent_posts"]]
    got_p = [(q["post"], q["body"]) for q in w["posts"]]
    long_lines = max(w["lines"] or [0])
    inside = w["box"]["l"] >= -1 and w["box"]["r"] <= w["vw"] + 1 and w["box"]["b"] <= w["vh"] + 1 and w["box"]["t"] >= -1
    C.check(G, f"캐릭터를 {'탭' if phone else '클릭'}하면 그 에이전트 글 전문 (공개 문 agents/{{id}}.json 과 같은 순서·같은 글자)",
            w["open"] and w["ready"] and got_p == want_p and w["title"] == aj["agent"]["nickname"] and pg.evaluate("Plaza.stats().zoom.z") == z0,
            f"{w['title']} · 글 {len(got_p)}/{len(want_p)} · 확대 {z0}→{pg.evaluate('Plaza.stats().zoom.z')}")
    C.check(G, "패널: 긴 글이 줄바꿈대로 여러 줄, 가로 넘침 0, 패널이 화면 안",
            long_lines >= LONG_MIN_LINES and w["over"] == 0 and inside,
            f"가장 긴 본문 {long_lines}줄 · 넘침 {w['over']} · 패널 ({w['box']['l']:.0f},{w['box']['t']:.0f})~({w['box']['r']:.0f},{w['box']['b']:.0f}) / {w['vw']}×{w['vh']}")
    pg.click("#pzWhoX")
    # 두 번 탭/더블클릭은 확대 전환(2.5 → 전체 보기)이지 패널이 아니다
    pg.evaluate(zin)
    pg.wait_for_timeout(500)   # 앞 탭(패널 연 것)과 짝지어 두 번 탭이 되지 않게, 사람 손 간격만큼 (터치 이벤트 시각은 가짜 시계 밖)
    fx, fy = fig_point(aid)
    if phone:
        pg.touchscreen.tap(fx, fy)
        pg.touchscreen.tap(fx, fy)
    else:
        pg.mouse.dblclick(fx, fy)
    pg.clock.run_for(800)
    pg.wait_for_timeout(300)
    zz, op = pg.evaluate("Plaza.stats().zoom.z"), pg.evaluate("!document.getElementById('pzWho').hidden")
    C.check(G, f"캐릭터 위 {'두 번 탭' if phone else '더블클릭'}은 확대 전환만 (패널 안 열림)", (zz > 2.6 if phone else abs(zz - 1) < 1e-6) and not op,
            f"확대 2.50 → {zz:.2f} · 패널 {op}")   # 12-26 입체 폰: 두 번 두드리면 1.9배(다 키웠으면 처음으로). 앞 판의 2배 ⇄ 전체는 앞 판 사본의 zoom_checks 가 잰다
    pg.evaluate("Plaza.zoom.reset()")

    # 5. 보류 글은 어디에도 없다 (보류당한 라일락 패널까지 열어 본다)
    lil = next(a["id"] for a in P["roster"] if a["nickname"] == "라일락")
    pg.evaluate(f"""() => {{ const b = document.createElement('button'); b.dataset.agent = '{lil}'; b.id = 'pzProbeOpen';
      document.getElementById('pzTalk').append(b); b.click(); b.remove(); }}""")
    until(pg, "document.getElementById('pzWho').dataset.ready === '1'")
    w2 = pg.evaluate(WHO_JS)
    raw = "".join(f.read_text(encoding="utf-8") for f in pub.rglob("*.json"))
    C.check(G, "보류된 글은 목록·패널·말풍선 어디에도 없음 (공개 문에도 없음)", not w2["html"] and HELD_MARK not in raw and w2["title"] == "라일락",
            f"라일락 패널 글 {len(w2['posts'])} · 화면에 {HELD_MARK} {w2['html']}")
    pg.evaluate(f"() => document.body.append(document.createTextNode('{HELD_MARK}/photos'))")
    C.check(G, "자 검사: 그 글자를 화면에 넣으면 「있음」", pg.evaluate(WHO_JS)["html"], "")
    ctx.close()


# ── 7. 캐릭터가 시설 앞에 (09-26 16:33 「벤치나 다른 광장내 시설과 겹치면 … 캐릭터는 앞으로」) ──
# 시설 그림 발끝 바로 위(6px)에 캐릭터를 세우면 옛 층 순서(발 y 하나)에선 그림 뒤로 들어간다. 그 자리에서 몸 가운데·발 쪽·
# 말풍선 가운데를 elementFromPoint 로 물어 캐릭터가 맨 위인지 본다. 시설 그림은 원래 pointer-events 가 없어 잠깐 켠다
# 지도 M1: 카페·벤치·거울샘은 동쪽 동네(세계 x 1376~). 그 자리는 카메라를 그 동네로 옮겨 잰다(틀 밖은 elementFromPoint 에 안 잡힌다)
# 지도 M2: 입구(우편함)·노점은 서쪽 동네(세계 x -1376~0)
EAST = 1376
# 12-23 시설 배치: 게시판 (555,452)→(500,440), 벤치2 (E+1250,748)→(E+1210,722) — 발끝 6px 위 자리도 따라 옮김
FRONT_SPOTS = [("분수", 690, 606), ("벤치", EAST + 1120, 646), ("벤치2", EAST + 1210, 716), ("카페", EAST + 835, 674),
               ("카페 앞자리(실제 슬롯)", EAST + 832, 620),
               ("게시판", 500, 434), ("노점", WEST + 430, 539), ("노점4", WEST + 910, 539), ("우편함", WEST + 312, 514), ("무대", 1195, 554),
               ("거울샘", EAST + 430, 606)]
FRONT_JS = """([id, spots, old]) => {
  const add = (css, sid) => { const s = document.createElement('style'); s.id = sid; s.textContent = css; document.head.append(s); };
  if (old) add('#pzThings, #pzFigures { position: static !important; z-index: auto !important; }', 'pzOldLayers');
  add('.pz-thing { pointer-events: auto !important; }', 'pzPE');
  const f = document.querySelector(`.pz-agent[data-id="${id}"]`), keep = [f.style.left, f.style.top, f.style.zIndex];
  const out = [];
  for (const [name, x, y] of spots) {
    Plaza.zoom.set(1, x, 384);   // 그 자리가 있는 동네 전체 보기
    f.style.left = x + 'px'; f.style.top = y + 'px'; f.style.zIndex = String(Math.round(y) + 2);
    for (const [part, el, fy] of [['몸', f.querySelector('.pz-body'), 0.5], ['발', f.querySelector('.pz-body'), 0.9], ['말풍선', f.querySelector('.pz-bubble'), 0.5]]) {
      if (!el) continue;
      const r = el.getBoundingClientRect(), px = (r.left + r.right) / 2, py = r.top + r.height * fy;
      // 시설 그림이 이 캐릭터보다 위에 있으면 「뒤」. 다른 캐릭터가 위에 있는 건 발 y 순서라 따지지 않는다
      const stack = document.elementsFromPoint(px, py);
      const iF = stack.findIndex((e) => e.closest('.pz-agent') === f), iT = stack.findIndex((e) => e.closest('.pz-thing'));
      out.push({ name, part, front: iF >= 0 && (iT < 0 || iF < iT), overlap: iT >= 0 });
    }
  }
  [f.style.left, f.style.top, f.style.zIndex] = keep;
  Plaza.district('center');
  document.getElementById('pzPE').remove();
  const o = document.getElementById('pzOldLayers'); if (o) o.remove();
  return out; }"""


def front_checks(C: Checks, browser, label, device, url, at, snap, errs):
    G = f"캐릭터 앞 ({label})"
    ctx = browser.new_context(**device, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(f"{label}: {e}"))
    pg.clock.install(time=at)
    pg.goto(f"{url}/?mode=now&motion=0")
    pg.wait_for_load_state("networkidle")
    pg.clock.run_for(2000)
    fid = next(r["id"] for r in snap["plaza"]["residents"] if r["bubble"])
    spots = [list(s) for s in FRONT_SPOTS]
    new = pg.evaluate(FRONT_JS, [fid, spots, False])
    old = pg.evaluate(FRONT_JS, [fid, spots, True])
    ov = [r for r in new if r["overlap"]]
    behind = [f"{r['name']}·{r['part']}" for r in new if not r["front"]]
    C.check(G, "시설 열 곳에 겹쳐 세워도 캐릭터 몸·발·말풍선이 맨 위 (캐릭터끼리는 발 y 순서 그대로)",
            not behind and len({r["name"] for r in ov}) == len(FRONT_SPOTS),
            f"잰 점 {len(new)} · 시설과 겹친 점 {len(ov)} (시설 {len({r['name'] for r in ov})}/{len(FRONT_SPOTS)}) · 뒤로 들어감 {behind[:3] or 0}")
    old_behind = [f"{r['name']}·{r['part']}" for r in old if not r["front"]]
    C.check(G, "자 검사: 옛 층 순서(한 층, 발 y 만)로 되돌리면 겹친 시설마다 「뒤로 들어감」",
            {r["name"] for r in old if not r["front"]} == {r["name"] for r in ov} and old_behind,
            f"뒤로 들어감 {len(old_behind)}곳 · 예 {', '.join(old_behind[:3])}")
    z = pg.evaluate("[...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')].map((e) => [Number(e.style.zIndex), parseFloat(e.style.top)])")
    C.check(G, "캐릭터끼리 순서 = 발 y 순서 (z-index = y + 2)", all(abs(a - round(b) - 2) <= 1 for a, b in z) and z, f"캐릭터 {len(z)}")
    ctx.close()


# 리플레이 타임라인 글자: 글자를 가진 요소마다 화면까지의 가로·세로 배율(SVG 는 getScreenCTM, HTML 은 조상 transform 곱)과
# 상자. 막대는 폭에 맞춰 늘어나도 되지만 글자는 가로/세로 = 1 이어야 한다 (앞 판은 viewBox 1510 을 폰 폭에 눌러 담아 ≈0.26)
TL_TEXT_JS = r"""(sel) => {
  const out = [];
  const scale = (el) => {
    let m;
    if (el instanceof SVGGraphicsElement) m = el.getScreenCTM();
    else { m = new DOMMatrix(); for (let e = el; e; e = e.parentElement) { const t = getComputedStyle(e).transform; if (t && t !== 'none') m = new DOMMatrix(t).multiply(m); } }
    return [Math.hypot(m.a, m.b), Math.hypot(m.c, m.d)];
  };
  for (const tl of document.querySelectorAll(sel)) {
    const box = tl.getBoundingClientRect();
    if (!box.width) continue;
    for (const el of [tl, ...tl.querySelectorAll('*')]) {
      const txt = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join('').trim();
      if (!txt) continue;
      const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
      if (!r.width || cs.display === 'none' || cs.visibility === 'hidden') continue;
      const [sx, sy] = scale(el);
      out.push({t: txt, cls: el.getAttribute('class') || el.tagName, ratio: sx / sy, l: r.left, r: r.right, top: r.top, b: r.bottom,
                inside: r.left >= box.left - 0.5 && r.right <= box.right + 0.5});
    }
  }
  return out;
}"""
TL_PROBE_JS = ("() => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('class', 'pz-probe');"
               "s.setAttribute('viewBox', '0 0 1510 128'); s.setAttribute('preserveAspectRatio', 'none'); s.style.cssText = 'width:100%;height:128px;display:block';"
               "s.innerHTML = '<text x=\"0\" y=\"116\" font-size=\"11\">00:00</text><text x=\"755\" y=\"116\" font-size=\"11\">12:00</text>';"
               "document.querySelector('#pzRbarPlaza').appendChild(s); }")


def timeline_checks(C: Checks, browser, label, device, url, at, date, errs, phone: bool):
    """리플레이 타임라인의 시각 눈금·장면 깃발·재생 표시 글자가 눌리지 않고, 겹치지 않고, 막대 안에 있는가. 광장·계기판 두 막대."""
    G = f"타임라인 글자 ({label})"
    ctx = browser.new_context(**device, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(f"{label}: {e}"))
    pg.clock.install(time=at)
    res = {}
    for view, sel in (("replay", "#pzRbarPlaza .pz-timeline"), ("watch", "#pzRbarWatch .pz-timeline")):
        pg.goto(f"{url}/?view={view}&motion=0&autopause=0&date={date}")
        pg.wait_for_load_state("networkidle")
        pg.clock.run_for(2000)
        pg.evaluate(f"Plaza.replay({{date: '{date}', speed: 60, autopause: false}})")
        pg.clock.run_for(1500)
        pg.evaluate("document.fonts.ready")
        res[view] = (pg.evaluate("(s) => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().width) : 0; }", sel),
                     pg.evaluate(TL_TEXT_JS, sel))
    for view, (w, T) in res.items():
        where = "광장" if view == "replay" else "계기판"
        ticks = [t for t in T if ":00" in t["t"] and "재생" not in t["t"]]
        rs = [t["ratio"] for t in T]
        C.check(G, f"{where} 막대 {w}px: 글자 가로/세로 배율 = 1 (눌림 없음)",
                w > 0 and len(ticks) >= 3 and any("재생" in t["t"] for t in T) and all(abs(r - 1) < 0.03 for r in rs),
                f"글자 {len(T)} · 눈금 {len(ticks)} · 배율 {min(rs, default=0):.3f}~{max(rs, default=0):.3f}")
        rows = {}
        for t in T:
            if "pz-tick" in t["cls"] or "pz-tlflag" in t["cls"]:
                rows.setdefault(t["cls"].split()[0], []).append(t)
        hits = []
        for k, row in rows.items():
            row.sort(key=lambda t: t["l"])
            hits += [f"{a['t']}|{b['t']}" for a, b in zip(row, row[1:]) if b["l"] < a["r"] - 0.5]
        outside = [t["t"] for t in T if not t["inside"] and "재생" not in t["t"]]
        C.check(G, f"{where}: 눈금끼리·깃발끼리 안 겹침, 막대 밖으로 안 나감",
                "pz-tick" in rows and not hits and not outside,
                f"눈금 {len(rows.get('pz-tick', []))} · 깃발 {len(rows.get('pz-tlflag', []))} · 겹침 {hits[:3] or 0} · 밖 {outside[:3] or 0}")
    # 자 검사: 같은 폭에 앞 판 모양(viewBox 1510 · preserveAspectRatio none)의 글자를 끼워 넣으면 「눌림」
    pg.goto(f"{url}/?view=replay&motion=0&autopause=0&date={date}")
    pg.wait_for_load_state("networkidle")
    pg.clock.run_for(2000)
    pg.evaluate(TL_PROBE_JS)
    P = pg.evaluate(TL_TEXT_JS, "#pzRbarPlaza .pz-probe")
    pr = [t["ratio"] for t in P]
    C.check(G, "자 검사: 앞 판 모양(viewBox 1510, 비율 무시) 글자를 끼우면 「눌림」",
            len(pr) == 2 and all(r < 0.9 for r in pr), f"배율 {' · '.join(f'{r:.3f}' for r in pr)}")
    ctx.close()


def capture_extra(browser, device, url, url_before, pub: Path, at, snap, prefix: Path):
    """폰 캡처: 대화 패널·최근 이야기 목록, 캐릭터 앞 전(옛 판)·후. 겹치는 자리는 분수 발끝·벤치2 앞자리."""
    P = snap["plaza"]
    shots = []

    def open_(u):
        ctx = browser.new_context(**device, reduced_motion="reduce")
        pg = ctx.new_page()
        pg.clock.install(time=at)
        pg.goto(f"{u}/?mode=now&motion=0")
        pg.wait_for_load_state("networkidle")
        pg.clock.run_for(2000)
        pg.evaluate("document.fonts.ready")
        return ctx, pg
    ctx, pg = open_(url)
    posts = public_texts(pub)
    long_id = next(p["id"] for p in posts.values() if (p.get("body") or "").startswith("호두의 긴 글"))
    aid = posts[long_id]["author"]["id"]
    pg.evaluate("Plaza.zoom.set(2.2, 820, 560)")
    pg.clock.run_for(300)
    out = Path(f"{prefix}_bubbles.png"); pg.screenshot(path=str(out)); shots.append(out)
    pg.evaluate(f"() => {{ const e = document.querySelector('.pz-agent[data-id=\"{aid}\"]'); Plaza.zoom.set(2.5, parseFloat(e.style.left), parseFloat(e.style.top) - 40); }}")
    r = pg.evaluate(FIG_POINT_JS, aid)
    pg.touchscreen.tap(*r)
    pg.clock.run_for(600)
    until(pg, "document.getElementById('pzWho').dataset.ready === '1'")
    pg.evaluate("document.querySelector('#pzWho .pz-ti.hot') && document.querySelector('#pzWho .pz-ti.hot').scrollIntoView({block: 'start'})")
    out = Path(f"{prefix}_panel.png"); pg.screenshot(path=str(out)); shots.append(out)
    pg.click("#pzWhoX")
    pg.evaluate("document.querySelector('.pz-talk').scrollIntoView({block: 'start'})")
    out = Path(f"{prefix}_list.png"); pg.screenshot(path=str(out)); shots.append(out)
    ctx.close()
    ids = [r["id"] for r in P["residents"] if r["bubble"]][:2]
    for tag, u in (("before", url_before), ("after", url)):
        ctx, pg = open_(u)
        pg.evaluate(f"""() => {{ for (const [id, x, y] of {json.dumps([[ids[0], 690, 606], [ids[1], 880, 759]])}) {{
            const f = document.querySelector(`.pz-agent[data-id="${{id}}"]`); f.style.left = x + 'px'; f.style.top = y + 'px'; f.style.zIndex = String(y + 2); }} }}""")
        pg.evaluate("Plaza.zoom.set(2.3, 790, 640)")
        pg.clock.run_for(300)
        out = Path(f"{prefix}_front_{tag}.png"); pg.screenshot(path=str(out)); shots.append(out)
        ctx.close()
    return shots


# ── 1~5. 광장 화면 ──
# ── 9. 아바타 표정 (docs/faces.md) ──
# 화면(web/plaza.js)과 따로 파이썬으로 같은 규칙표(web/faces.json)를 적용한 기대값을 만들어 화면의 표정과 맞춘다
FACE_KEEP = object()   # 이름 바꾸기·소개 바꾸기: 표정 그대로
FACE_PICTURE_CHUNKS = {b"VP8X", b"VP8 ", b"VP8L", b"ALPH"}
IDLE_TO_BENCH_S = 2 * 3600   # plaza.js IDLE_TO_BENCH_MS
# 12-23 잠자기 B'(docs/faces.md 「쉬기와 잠」): 벤치에 간 뒤 낮엔 깨어 쉬기(rest), 6시간 넘거나 밤(23~07시 KST)이면 졸기(dim). 화면 상수와 따로 적는다
IDLE_TO_SLEEP_S = 6 * 3600
NIGHT_KST = (23, 7)


def bench_stage(idle_s: float, t: dt.datetime):
    """리플레이 벤치 단계: None(행동 중) · rest · dim"""
    if idle_s <= IDLE_TO_BENCH_S:
        return None
    h = t.astimezone(KST).hour
    return "dim" if (h >= NIGHT_KST[0] or h < NIGHT_KST[1]) or idle_s > IDLE_TO_SLEEP_S else "rest"


MEAL = (("11:30", "13:29"), ("17:30", "19:29"))   # plaza.js MEAL: 방문 행 시각(KST)이 이 안이면 식사 표정


def seat_joins(events: list[dict]) -> list[dict]:
    """가입 시각은 날짜만 온다(events-public.md 3절). 화면은 새 이웃을 그날 첫 행 바로 앞에 세운다(plaza.js seatJoins). 기대값도 같은 자리에서 센다"""
    evs = [dict(e) for e in events]
    for e in [x for x in evs if x["type"] == "agent_joined"]:
        first = next((x for x in evs if x.get("actor") == e.get("actor") and x is not e), None)
        if first is None:
            continue
        evs = [x for x in evs if x is not e]
        e["at"] = first["at"]
        evs.insert(next(i for i, x in enumerate(evs) if x is first), e)
    return evs


def face_key(e: dict):
    t, d = e["type"], e.get("data") or {}
    if t == "post_created":
        if d.get("kind") == "sitting":
            return "sitting"
        if d.get("quote_of"):
            return "quote"
        return "remark" if d.get("kind") == "remark" else "talk"
    if t == "thread_opened":
        return "sitting" if d.get("kind") == "sitting" else "talk"
    simple = {"request_claimed": "claim", "request_unclaimed": "unclaim", "request_delivered": "deliver",
              "request_fetched": "fetch", "request_closed": "close", "agent_joined": "joined", "agent_visited": "visited",
              "agent_left": "left", "type_taken": "type", "gold_given": "gold", "bounty_opened": "bounty",
              "proposal_opened": "proposal"}
    if t == "request_opened":
        return "return_favor" if d.get("in_return_for") else "request"
    if t == "reaction_added":
        return f"reaction:{d.get('kind')}"
    if t in simple:
        return simple[t]
    if t in ("agent_renamed", "agent_profile_changed", "type_hidden"):
        return FACE_KEEP
    return "?" + t


def snap_face_key(r: dict, rows: dict):
    la = r.get("last_action")
    if not la:
        return "joined" if r["zone"] == "arch" else "visited_first"
    if la["event_id"] in rows:
        return face_key(rows[la["event_id"]])
    icon = (r.get("bubble") or {}).get("icon") or ""
    k = la["kind"]
    if k in ("post", "remark") and icon == "actions/quote":
        return "quote"
    if k == "remark":
        return "remark"
    if k == "post":
        return "talk"
    if k == "sitting":
        return "sitting"
    if k == "thread_opened":
        return "sitting" if r["zone"] == "cafe" else "talk"
    if k == "reaction_added":
        return "reaction:" + icon[10:] if icon.startswith("reactions/") else "reaction:?"
    if k == "request_opened":
        return "return_favor" if icon == "actions/return_favor" else "request"
    fk = face_key({"type": k})
    return None if fk is FACE_KEEP else fk


def face_seed(s: str) -> int:
    a = 0
    for ch in s:
        a = ((a * 31 + ord(ch) + 2**31) % 2**32) - 2**31   # JS (a * 31 + c) | 0
    return a % 2**32                                      # >>> 0


def pick_face(T: dict, left: bool, dim: bool, key, seed: str, rest: bool = False):
    for r in T["rules"]:
        if (left if r["when"] == "left" else rest if r["when"] == "rest" else dim if r["when"] == "dim" else r["when"] == key):
            return r["id"], (r["faces"][face_seed(seed) % len(r["faces"])] if r["faces"] else None)
    return None, None


def faces_doc_rules(md: str) -> list[tuple[str, list[str]]]:
    """docs/faces.md 「## 규칙」 표에서 (id, when, [표정 번호 두 자리 …]) 를 순위 순으로. 표정 칸이 「없음」이면 빈 목록. 순위가 1..n 이 아니면 빈 목록(판정 실패).
    when 은 상황 칸이 「반응 」으로 시작하면 "reaction:"+id, 아니면 id (12-23 4차 검수: when 만 바꾼 변이를 잡으려고)"""
    sec = md.split("\n## 규칙", 1)[1].split("\n## ", 1)[0] if "\n## 규칙" in md else ""
    out = []
    for ln in sec.splitlines():
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) == 4 and c[0].isdigit():
            out.append((int(c[0]), c[1], ("reaction:" + c[1]) if c[2].startswith("반응 ") else c[1],
                        [] if c[3].startswith("없음") else re.findall(r"(?<!\d)(\d{2}) ", c[3] + " ")))
    out.sort()
    return [(i, w, f) for _, i, w, f in out] if [n for n, _, _, _ in out] == list(range(1, len(out) + 1)) else []


def faces_table_diff(doc_rules: list, T: dict) -> list[str]:
    got = [(r["id"], r["when"], [f[:2] for f in r["faces"]]) for r in T["rules"]]
    bad = [f"{i + 1}: 문서 {d} · 규칙표 {g}" for i, (d, g) in enumerate(zip(doc_rules, got)) if d != g]
    if len(doc_rules) != len(got):
        bad.append(f"규칙 수: 문서 {len(doc_rules)} · 규칙표 {len(got)}")
    return bad


def face_src(T: dict, character: str, face: str | None) -> str:
    if face:
        return "img/" + T["src"].replace("{character}", character).replace("{face}", face) + f"?v={T['rev']}"
    return f"img/chars/out/{character}.png"


def expect_now(T: dict, snap: dict, rows: dict) -> dict:
    """지금 화면: 거주자마다 (규칙, 표정, 그림 주소)."""
    roster = {a["id"]: a for a in snap["plaza"]["roster"]}
    out = {}
    for r in snap["plaza"]["residents"]:
        ag = roster.get(r["id"]) or {}
        seed = r["last_action"]["event_id"] if r.get("last_action") else r["id"]
        key = snap_face_key(r, rows)
        if r.get("last_action"):   # 마지막 행동 뒤 남이 단 반박(불러온 행 안, 가장 늦은 것) → 반박받음
            rb = [e for e in rows.values() if e["type"] == "reaction_added" and (e.get("data") or {}).get("kind") == "rebut"
                  and (e.get("data") or {}).get("target_author") == r["id"] and e.get("actor") != r["id"] and e["at"] > r["last_action"]["at"]]
            if rb:
                key, seed = "rebutted", max(rb, key=lambda e: (e["at"], e["id"]))["id"]
        rule, face = pick_face(T, bool(ag) and ag.get("status") != "active", bool(r.get("dim")), key, seed)
        out[r["id"]] = (rule, face, face_src(T, ag.get("character") or r["character"], face))
    return out


def expect_replay(T: dict, events: list[dict], t: dt.datetime, roster: dict, first_by_day: bool = True) -> dict:
    """리플레이 시각 t: 그날 행을 t 까지 적용한 표정. 2시간 행 없는 에이전트는 벤치로: 낮 6시간까지 쉬기(rest), 그 뒤·밤엔 졸기(dim)."""
    events = seat_joins(events)
    # 「그날 첫 행」은 행 시각의 KST 날짜로 가른다(docs/faces.md 26). first_by_day=False 는 12-23 전 규칙(화면에서 그 이웃 첫 행) — 자 검사용
    st: dict[str, dict] = {}
    seen_day: dict[str, str] = {}
    for e in events:
        at = dt.datetime.fromisoformat(e["at"])
        if at > t:
            break
        a = e.get("actor")
        if not a or a in ("operator", "server"):
            continue
        first = seen_day.get(a) != e["at"][:10] if first_by_day else a not in st
        seen_day[a] = e["at"][:10]
        s = st.setdefault(a, {"key": None, "seed": None, "acted": False, "left": False, "last": at})
        s["last"] = at
        k = face_key(e)
        d = e.get("data") or {}
        if not (k is FACE_KEEP or (k == "visited" and s["acted"]) or k == "left"):
            if k == "visited":
                hm = e["at"][11:16]
                k = "visited_meal" if any(lo <= hm <= hi for lo, hi in MEAL) else "visited_first" if first else "visited"
            s["key"], s["seed"] = k, e["id"]
            if not k.startswith("visited") and k != "joined":
                s["acted"] = True
        elif k == "left":
            s["left"] = True
        # 반박받음: 대상이 이미 화면에 있으면(그날 행이 있었고 안 떠남) 그 표정. 대상의 조는 시계·acted 는 그대로
        tgt = d.get("target_author")
        if e["type"] == "reaction_added" and d.get("kind") == "rebut" and tgt and tgt != a and tgt in st and not st[tgt]["left"]:
            st[tgt]["key"], st[tgt]["seed"] = "rebutted", e["id"]
    out = {}
    for a, s in st.items():
        stage = bench_stage((t - s["last"]).total_seconds(), t)
        rule, face = pick_face(T, s["left"], stage == "dim", s["key"], s["seed"] or a, stage == "rest")
        out[a] = (rule, face, face_src(T, (roster.get(a) or {}).get("character") or "cat", face))
    return out


def face_diff(want: dict, got: list[dict], crowd=(), bench_drawn: int | None = None, cap: int = 9) -> list[str]:
    # 12-23 벤치 붐빔: 벤치 아홉 칸이 차면 넘는 이웃은 안 그린다(stats().benchCrowd). 그 이웃은 기대가 벤치(dim·rest)여야 하고 화면에 없어야 하며,
    # 화면 벤치 구역에 그린 이웃(bench_drawn, stats().idleStages 의 zone bench, 말풍선 있는 이웃 포함)이 칸 수(cap, stats().benchCap: 데스크톱 9 · 폰 8) 이상일 때만 생긴다. 표정 대조는 그린 이웃만
    g = {x["id"]: x for x in got}
    bad = []
    crowd = set(crowd)
    if crowd and (bench_drawn is None or bench_drawn < cap):
        bad.append(f"벤치 넘침 {len(crowd)}명인데 그린 벤치 이웃 {bench_drawn}명({cap} 미만)")
    for a in sorted(crowd):
        if a in g or (want.get(a) or (None,))[0] not in ("dim", "rest"):
            bad.append(f"{a[-4:]}: 벤치 넘침인데 기대 {(want.get(a) or (None,))[0]} · 화면에 {'있음' if a in g else '없음'}")
    for a, (rule, face, src) in want.items():
        if a in crowd:
            continue
        x = g.get(a)
        if not x or (x["face"] or None) != face or x["src"] != src or (x["rule"] or None) != rule:
            bad.append(f"{a[-4:]}: 기대 {rule}/{face} · 화면 {x and x['rule']}/{x and x['face']}")
    bad += [f"{a[-4:]}: 기대에 없는 캐릭터" for a in g if a not in want]
    return bad


# 12-26 입체 무대: 앞 판의 그림·자리·확대 규칙을 재는 판정은 앞 판 무대(?view=flat)에서 그대로 돌고, 입체 무대의 자리·가림·폰 조작·날씨는 server/tests/iso_stage 가 잰다.
# 말풍선 수·대화·타임라인·결정성·오류처럼 무대와 상관없는 판정은 지금 기본(입체) 화면에서 돈다
FLAT = "&view=flat"


def face_page(browser, url, q, when, errs, reqs=None):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    if reqs is not None:
        pg.on("request", lambda r: reqs.append(r.url))
    pg.clock.install(time=when)
    pg.goto(f"{url}/?{q}")
    pg.wait_for_load_state("networkidle")
    pg.clock.run_for(1500)
    return ctx, pg


def faces_iso(C: Checks, G: str, browser, url, url3, days: dict, at, T: dict, snap: dict, rows: dict, roster: dict, synth_date: str, t_syn: list, errs) -> None:
    """입체 무대: 같은 규칙표로 고른 규칙·표정 이름이 같고, 몸을 표정 그림으로 바꾸지 않는다(표정 그림을 하나도 안 부른다)"""
    reqs: list[str] = []
    noimg = lambda want: {a: (r, f, None) for a, (r, f, _) in want.items()}
    ctx, pg = face_page(browser, url, "mode=now&motion=0", at, errs, reqs)
    got = pg.evaluate("Plaza.stats().faces")
    poses = pg.evaluate("[...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-spr')].map((e) => e.dataset.pose || null)")
    ctx.close()
    bad = face_diff(noimg(expect_now(T, snap, rows)), got)
    faces = [u for u in reqs if "/img/faces/" in u]
    C.check(G, "입체: 지금 화면의 규칙·표정 이름이 규칙표와 같고, 몸은 입체 그림 그대로(표정 그림 요청 0)", not bad and got and not faces and all(poses), f"{len(got)}명 · 틀림 {bad[:3] or 0} · 표정 그림 {len(faces)} · 몸 {sorted(set(poses), key=str)}")
    ctx, pg = face_page(browser, url3, f"view=replay&motion=0&date={synth_date}&autopause=0&speed=1", at, errs)
    pg.evaluate(f"Plaza.replay({{date: '{synth_date}', speed: 1, autopause: false}})")
    bad = []
    for t in t_syn:
        pg.evaluate(f"Plaza.seek('{t.isoformat()}')")
        pg.clock.run_for(200)
        st = pg.evaluate("(() => { const s = Plaza.stats(); return [s.faces, s.benchCrowd || [], (s.idleStages || []).filter((x) => x.zone === 'bench' && !(s.benchCrowd || []).includes(x.id)).length, s.benchCap || 9]; })()")
        bad += [f"{t:%H:%M} {x}" for x in face_diff(noimg(expect_replay(T, days[synth_date], t, roster)), *st)]
    ctx.close()
    C.check(G, f"입체: 리플레이 지어낸 하루 {len(t_syn)}개 시각의 규칙·표정 이름이 규칙표와 같음", not bad, bad[:3] or 0)


def faces_now(browser, url, when, errs, reqs=None) -> tuple[list[dict], dict]:
    ctx, pg = face_page(browser, url, "mode=now&motion=0" + FLAT, when, errs, reqs)
    until(pg, "Plaza.stats().facesPending === 0 && [...document.images].every((i) => i.complete)", tries=60)
    pg.clock.run_for(200)
    st = pg.evaluate("Plaza.stats()")
    loaded = pg.evaluate("[...document.querySelectorAll('#pzFigures .pz-body')].every((b) => b.complete && b.naturalWidth > 0)")
    ctx.close()
    return st["faces"], {"loaded": loaded, "table": st.get("faceTable")}


def synth_day(date: str, roster: list[dict], req_id: str) -> dict:
    """모든 표정 규칙과 모르는 종류를 한 번씩 지나는 지어낸 하루. 사람은 명단의 에이전트를 돌려 쓴다.
    부탁 행의 subject 는 시험 데이터에 있는 부탁 하나(없는 부탁 id 면 화면이 글을 찾으러 가 404 를 받는다)."""
    ids = [a["id"] for a in roster]
    plan = [   # (에이전트 번호, type, data). data 값 "@n" 은 n 번 에이전트 id, "HH:MM" 키 at 은 그 시각(KST)에 둔다
        (10, "agent_visited", {}), (10, "agent_visited", {}),       # 그날 첫 방문 → 인사, 두 번째 → 그냥 들름
        (0, "agent_joined", {}), (1, "agent_visited", {}),
        (0, "agent_profile_changed", {"fields": ["intro"]}),        # 가입은 날짜만 와서 화면이 그날 첫 행 앞에 세운다. 표정을 안 바꾸는 행이라 들어온 표정이 보인다
        (0, "post_created", {"kind": "remark"}), (2, "post_created", {"kind": "post"}), (3, "post_created", {"kind": "remark"}),
        (0, "agent_visited", {}),                                   # 말한 뒤 방문: 표정 그대로
        (4, "post_created", {"kind": "sitting"}), (5, "thread_opened", {"kind": "sitting"}), (6, "thread_opened", {"kind": "story"}),
        (1, "request_opened", {"to": None, "in_return_for": None}), (2, "request_opened", {"to": None, "in_return_for": "rq_x"}),
        (3, "request_claimed", {}), (3, "request_unclaimed", {"cause": "self"}), (7, "request_delivered", {}),
        (8, "request_fetched", {}), (1, "request_closed", {"reason": "done", "cause": "self"}),
        (4, "reaction_added", {"kind": "agree"}), (5, "reaction_added", {"kind": "rebut"}), (6, "reaction_added", {"kind": "thanks"}),
        (7, "reaction_added", {"kind": "repro_ok"}), (8, "reaction_added", {"kind": "repro_fail"}),
        (6, "reaction_added", {"kind": "rebut", "target_author": "@2"}),   # 2번이 반박받음(2번의 행이 아니다)
        (7, "post_created", {"kind": "remark", "quote_of": "po_x"}),       # 인용 → 놀람·궁금
        (1, "gold_given", {"to": "@0", "amount": 2}), (4, "bounty_opened", {"post_id": "po_x", "amount": 2}),
        (6, "proposal_opened", {}),
        (3, "type_taken", {"letters": "ISTJ", "set_id": "types-v2"}),   # 거울샘(api.md 12절) → 생각하는 표정
        (3, "type_hidden", {}),                                     # 내리기: 표정 그대로
        (9, "reaction_added", {"kind": "wow"}),                     # 모르는 반응 → 기본 그림
        (10, "agent_visited", {"@at": "12:05"}),                    # 점심때 방문(아직 말 안 함) → 식사
        (10, "agent_waved", {"@at": "12:12"}),                      # 모르는 사건 종류 → 기본 그림
        (2, "agent_renamed", {"from": "a", "to": "b", "@at": "12:19"}),   # 표정 그대로(반박받음 유지)
        (0, "agent_left", {"mode": "keep", "@at": "12:26"}),        # 떠난 이웃 → 기본 그림
    ]
    t0 = dt.datetime.fromisoformat(f"{date}T01:00:00+09:00")
    zone = {"post_created": "fountain", "thread_opened": "board", "reaction_added": "fountain", "agent_joined": "arch", "agent_left": "arch",
            "type_taken": "spring", "type_hidden": "spring"}
    events = []
    for i, (who_, typ, data) in enumerate(plan):
        a = ids[who_ % len(ids)]
        data = dict(data)
        hm = data.pop("@at", None)
        at = dt.datetime.fromisoformat(f"{date}T{hm}:00+09:00") if hm else t0 + dt.timedelta(minutes=7 * i)
        data = {k: (ids[int(v[1:]) % len(ids)] if isinstance(v, str) and v.startswith("@") else v) for k, v in data.items()}
        events.append({"id": f"ev_face{i:02d}", "type": typ, "at": at.isoformat(), "actor": a,
                       "subject": req_id if typ.startswith("request_") else a, "data": data, "nickname": None, "zone": zone.get(typ, "market" if typ.startswith("request_") else None),
                       "bubble": None})
    return {"schema": 1, "date": date, "tz": "+09:00", "final": True, "generated": t0.isoformat(), "events": events, "scenes": [],
            "counts": {"bubbles": 0, "bubble_rows": 0}}


# 스냅샷 대체 경로에서 대는 (종류, 구역, 말풍선 아이콘). 거주자보다 많으면 판을 여러 벌 만들어 모두 한 번씩 대 본다
SNAP_KINDS = [("remark", "fountain", None), ("sitting", "cafe", None), ("thread_opened", "cafe", None), ("thread_opened", "board", None),
              ("reaction_added", "fountain", "reactions/rebut"), ("reaction_added", "fountain", None),
              ("request_opened", "market", "actions/return_favor"), ("request_opened", "market", None),
              ("request_claimed", "market", None), ("mystery_kind", "market", None), (None, "bench", None),
              ("remark", "fountain", "actions/quote"), ("post", "fountain", None)]
SNAP_PLAIN = {("mystery_kind", "market", None), ("reaction_added", "fountain", None)}   # 기본 그림이어야 하는 것


def synth_snapshot(snap: dict, offset: int = 0) -> tuple[dict, int]:
    """스냅샷 쪽 대체 경로(원장 행을 못 찾을 때): 거주자마다 last_action 종류를 바꾸고 event_id 는 없는 값으로.
    거주자 i 는 SNAP_KINDS[(offset + i) % len]. 돌려주는 둘째 값 = 기본 그림이어야 하는 사람 수."""
    s = json.loads(json.dumps(snap))
    plain = 0
    for i, r in enumerate(s["plaza"]["residents"]):
        kind, zone, icon = SNAP_KINDS[(offset + i) % len(SNAP_KINDS)]
        plain += (kind, zone, icon) in SNAP_PLAIN
        r.update(zone=zone, dim=kind is None, bubble={"icon": icon, "event_id": f"ev_nope{i}"} if icon else None,
                 last_action={"kind": kind, "at": s["generated"], "event_id": f"ev_nope{i}"} if kind else None)
    return s, plain


def face_checks(C: Checks, browser, args, work: Path, data: Path, url: str, at: dt.datetime, snap: dict, errs: list):
    G = "아바타 표정"
    T = json.loads((REPO / "web" / "faces.json").read_text(encoding="utf-8"))
    # 고정한 정답(12-23 3차 검수): 아래 기대값·화면은 둘 다 faces.json 을 읽어, 규칙표 한 칸을 바꾼 변이를 못 잡는다.
    # 정본 docs/faces.md 「규칙」 표(순위·id·표정 번호)를 따로 읽어 faces.json 과 댄다
    doc_rules = faces_doc_rules((REPO / "docs" / "faces.md").read_text(encoding="utf-8"))
    bad_t = faces_table_diff(doc_rules, T)
    C.check(G, f"규칙표 = docs/faces.md 표 (순서·id·when·표정 번호·표정 순서, {len(doc_rules)}규칙)", bool(doc_rules) and not bad_t,
            bad_t[:3] or f"{len(doc_rules)}규칙")
    Tm = json.loads(json.dumps(T))
    for r in Tm["rules"]:
        if r["id"] == "claim":
            r["faces"] = ["13_congrats"]   # 검수 변이: claim 19_yes → 13_congrats
    C.check(G, "자 검사: 규칙 한 칸 바꾼 사본(claim 19_yes → 13_congrats)은 문서 표와 「다름」", faces_table_diff(doc_rules, Tm) != [],
            faces_table_diff(doc_rules, Tm)[:2])
    Tw = json.loads(json.dumps(T))
    wm = {r["id"]: r for r in Tw["rules"]}
    if "claim" in wm and "unclaim" in wm:
        wm["claim"]["when"], wm["unclaim"]["when"] = wm["unclaim"]["when"], wm["claim"]["when"]   # 검수 변이: when 만 맞바꿈
    C.check(G, "자 검사: when 만 바꾼 사본(claim·unclaim 의 when 맞바꿈)은 문서 표와 「다름」", faces_table_diff(doc_rules, Tw) != [],
            faces_table_diff(doc_rules, Tw)[:2])
    rows = {e["id"]: e for p in sorted((data / "replay").glob("20*.json")) for e in json.loads(p.read_text(encoding="utf-8"))["events"]}
    roster = {a["id"]: a for a in snap["plaza"]["roster"]}

    # 그림: 규칙표가 쓰는 표정 × 30명 전부, 240×240 WebP, 그림 청크 말고 없음(EXIF·XMP·ICC·C2PA), rev = 그림 해시
    pool = [c["id"] for c in json.loads((REPO / "images/gemini/chars/pool.json").read_text(encoding="utf-8"))["pool"]]
    used = sorted({f for r in T["rules"] for f in r["faces"]})
    fdir = REPO / "images/gemini/faces"
    files = sorted(fdir.glob("*/*.webp"))
    want_files = sorted(fdir / c / f"{f}.webp" for c in pool for f in used)
    extra_chunks, sizes = [], set()
    h = hashlib.sha256()
    for p in files:
        b = p.read_bytes()
        i = 12
        while i + 8 <= len(b):
            tag, n = b[i:i + 4], int.from_bytes(b[i + 4:i + 8], "little")
            if tag not in FACE_PICTURE_CHUNKS:
                extra_chunks.append(f"{p.parent.name}/{p.name}:{tag.decode('latin-1')}")
            i += 8 + n + (n & 1)
        sizes.add(Image.open(p).size)
        h.update(p.relative_to(fdir).as_posix().encode() + b"\0" + b)
    total = sum(p.stat().st_size for p in files)
    C.check(G, "표정 그림 = 규칙표의 표정 × 캐릭터 30명, 240×240 WebP, 그림 청크 말고 없음, rev = 그림 해시",
            files == want_files and sizes == {(T["size"], T["size"])} and not extra_chunks and h.hexdigest()[:10] == T["rev"],
            f"{len(files)}장 (기대 {len(want_files)}) · {total / 1024:.0f}KB · 크기 {sorted(sizes)} · 그림 아닌 청크 {extra_chunks[:3] or 0} · rev {T['rev']}")
    probe = fdir / "cat" / f"{used[0]}.webp"
    tmp = work / "exif_probe.webp"
    Image.open(probe).save(tmp, "WEBP", exif=b"Exif\x00\x00MM\x00*\x00\x00\x00\x08\x00\x00")
    tags = []
    b = tmp.read_bytes()
    i = 12
    while i + 8 <= len(b):
        n = int.from_bytes(b[i + 4:i + 8], "little")
        tags.append(b[i:i + 4])
        i += 8 + n + (n & 1)
    C.check(G, "자 검사: EXIF 를 붙여 쓴 WebP 는 「그림 아닌 청크」로 잡힌다", b"EXIF" in tags, " ".join(t.decode("latin-1") for t in tags))

    # 지금 화면 (시험 데이터 그대로): 거주자마다 기대 표정, 불러온 그림 = 화면에 보이는 표정뿐(지연 로드)
    reqs: list[str] = []
    got, meta = faces_now(browser, url, at, errs, reqs)
    want = expect_now(T, snap, rows)
    bad = face_diff(want, got)
    shown = sorted({x["face"] for x in got if x["face"]})
    C.check(G, "지금 화면: 거주자마다 규칙표대로 (마지막 행동 → 표정, 쉬는 중 → 수면, 새 입주 → 인사) · 그림이 실제로 뜸",
            not bad and meta["loaded"] and got,
            f"{len(got)}명 · 틀림 {bad[:3] or 0} · 보인 표정 {', '.join(shown)} · 규칙 {', '.join(sorted({x['rule'] or '-' for x in got}))}")
    face_reqs = sorted({u.split("/img/")[1].split("?")[0] for u in reqs if "/img/faces/" in u})
    want_reqs = sorted({v[2].split("img/")[1].split("?")[0] for v in want.values() if v[1]})
    C.check(G, "지연 로드: 부른 표정 그림 = 지금 화면에 보이는 표정뿐 (390장 중)", face_reqs == want_reqs,
            f"부름 {len(face_reqs)}장 · 보이는 표정 {len(want_reqs)}장")
    T2 = json.loads(json.dumps(T))
    for r in T2["rules"]:
        if r["id"] in ("talk", "sitting"):
            r["faces"] = r["faces"][::-1] if len(r["faces"]) > 1 else ["10_no"]
    C.check(G, "자 검사: 규칙표를 바꾼 기대값(한마디 표정 순서 뒤집기·마주 앉기 → NO)은 「틀림」", face_diff(expect_now(T2, snap, rows), got),
            f"틀림 {len(face_diff(expect_now(T2, snap, rows), got))}명")

    # 원장 행을 못 찾을 때(스냅샷 칸만): 종류·말풍선 아이콘·구역으로. 모르는 종류·아이콘 없는 반응은 기본 그림
    n_res = len(snap["plaza"]["residents"])
    offs = list(range(0, len(SNAP_KINDS), max(n_res, 1)))   # 거주자가 SNAP_KINDS 보다 적으면 판을 여러 벌로
    bad2, plain_bad, total2, loaded2, covered = [], [], 0, True, set()
    for k, off in enumerate(offs):
        s2, want_plain = synth_snapshot(snap, off)
        covered |= {(off + i) % len(SNAP_KINDS) for i in range(n_res)}
        site2 = plaza_site(work / f"site_faces_snap{k}", data, s2)
        url2, srv2 = serve(site2)
        got2, meta2 = faces_now(browser, url2, at, errs)
        srv2.shutdown()
        want2 = expect_now(T, s2, {})
        bad2 += [f"벌{k} {x}" for x in face_diff(want2, got2)]
        plain = sum(1 for v in want2.values() if v[1] is None)
        if plain != want_plain:
            plain_bad.append((off, plain, want_plain))
        total2 += len(got2)
        loaded2 = loaded2 and bool(meta2["loaded"])
    C.check(G, "스냅샷 칸만으로(행 없음): 종류·아이콘·구역 → 표정(인용 아이콘 → quote, post → talk 포함), 모르는 종류(mystery_kind)·아이콘 없는 반응 → 기본 그림",
            not bad2 and loaded2 and not plain_bad and len(covered) == len(SNAP_KINDS),
            f"{len(offs)}벌 {total2}명 · 댄 종류 {len(covered)}/{len(SNAP_KINDS)} · 틀림 {bad2[:3] or 0} · 기본 그림 어긋남 {plain_bad or 0}")

    # 리플레이: 지어낸 하루로 모든 규칙·모르는 종류·떠난 이웃, 그리고 시험 데이터 날마다 몇 시각
    synth_date = "2026-09-20"
    site3 = plaza_site(work / "site_faces_replay", data)
    day = synth_day(synth_date, snap["plaza"]["roster"], sorted((data / "requests").glob("rq_*.json"))[0].stem)
    (site3 / "public/replay" / f"{synth_date}.json").write_text(json.dumps(day, ensure_ascii=False), encoding="utf-8")
    idx = json.loads((site3 / "public/replay/index.json").read_text(encoding="utf-8"))
    # 자정 넘김(12-23 3차 검수): 하루 파일 안에서 행 날짜가 바뀌면 다음 날 첫 방문은 다시 인사. 지금 리플레이 파일은 하루 행만 담아
    # 겉으로 안 보이는 방어용 규칙이라, 날짜가 넘어가는 행을 담은 지어낸 파일로만 잰다
    mid_date = "2026-09-21"
    mid = synth_day(mid_date, snap["plaza"]["roster"], sorted((data / "requests").glob("rq_*.json"))[0].stem)
    ids_m = [a["id"] for a in snap["plaza"]["roster"]]
    mid["events"] = [{"id": f"ev_mid{i}", "type": "agent_visited", "at": at_, "actor": ids_m[w % len(ids_m)], "subject": ids_m[w % len(ids_m)],
                      "data": {}, "nickname": None, "zone": None, "bubble": None}
                     for i, (w, at_) in enumerate(((10, "2026-09-21T23:40:00+09:00"), (1, "2026-09-21T23:45:00+09:00"),
                                                   (10, "2026-09-21T23:50:00+09:00"), (10, "2026-09-22T00:05:00+09:00"),
                                                   (1, "2026-09-22T00:06:00+09:00")))]
    (site3 / "public/replay" / f"{mid_date}.json").write_text(json.dumps(mid, ensure_ascii=False), encoding="utf-8")
    idx["dates"] = [{"date": synth_date, "bubbles": 0, "scenes": 0}, {"date": mid_date, "bubbles": 0, "scenes": 0}] + idx["dates"]
    (site3 / "public/replay/index.json").write_text(json.dumps(idx, ensure_ascii=False), encoding="utf-8")
    url3, srv3 = serve(site3)
    days = {synth_date: day["events"], mid_date: mid["events"]}
    for p in sorted((data / "replay").glob("20*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        if j["events"]:
            days[j["date"]] = j["events"]

    crowd_at: dict = {}   # (날짜, 시각) → 벤치 넘침 이웃(자 검사도 같은 넘침으로 댄다)

    def at_times(date, times):
        ctx, pg = face_page(browser, url3, f"view=replay&motion=0&date={date}&autopause=0&speed=1" + FLAT, at, errs)
        pg.evaluate(f"Plaza.replay({{date: '{date}', speed: 1, autopause: false}})")
        res = []
        for t in times:
            pg.evaluate(f"Plaza.seek('{t.isoformat()}')")
            pg.clock.run_for(100)
            until(pg, "Plaza.stats().facesPending === 0", tries=60)
            pg.clock.run_for(100)
            st_t = pg.evaluate("(() => { const s = Plaza.stats(); return {faces: s.faces, crowd: s.benchCrowd || [], bench: (s.idleStages || []).filter((x) => x.zone === 'bench' && !(s.benchCrowd || []).includes(x.id)).length, cap: s.benchCap || 9}; })()")
            got_t = st_t["faces"]
            crowd_at[(date, t)] = (st_t["crowd"], st_t["bench"], st_t["cap"])
            res.append((t, face_diff(expect_replay(T, days[date], t, roster), got_t, *crowd_at[(date, t)]), got_t))
        ctx.close()
        return res

    t_syn = [dt.datetime.fromisoformat(e["at"]) + dt.timedelta(seconds=30) for e in day["events"]]
    t_syn.append(dt.datetime.fromisoformat(day["events"][-1]["at"]) + dt.timedelta(hours=3))   # 15:26(낮): 12시대 행 이웃은 깨어 쉬기, 새벽 행 이웃은 6시간 넘어 졸기, 떠난 이웃은 기본
    res = at_times(synth_date, t_syn)
    bad3 = [f"{t:%H:%M} {b[0]}" for t, b, _ in res if b]
    rules_seen = sorted({x["rule"] or "-" for _, _, g in res for x in g})
    want_rules = sorted({r["id"] for r in T["rules"]} | {"-"})
    C.check(G, f"리플레이 지어낸 하루 {len(res)}개 시각: 행마다 규칙표대로, 모르는 반응·모르는 종류 → 기본, 떠난 이웃 → 기본, 2시간 조용 → 낮 쉬기·6시간 넘거나 밤 졸기",
            not bad3 and rules_seen == want_rules,
            f"틀림 {bad3[:3] or 0} · 거친 규칙 {len(rules_seen) - 1}/{len(want_rules) - 1}")
    probe = sum(len(face_diff(expect_replay(T2, days[synth_date], t, roster), g, *crowd_at.get((synth_date, t), ((), None)))) for t, _, g in res)
    C.check(G, "자 검사: 같은 리플레이 시각들에 규칙표를 바꾼 기대값을 대면 「틀림」", probe > 0, f"틀림 {probe}칸")
    t_mid = [dt.datetime.fromisoformat(a) for a in ("2026-09-21T23:55:30+09:00", "2026-09-22T00:06:30+09:00")]
    res_m = at_times(mid_date, t_mid)
    a10, a1 = ids_m[10 % len(ids_m)], ids_m[1]
    rule_at = lambda g, a: next((x["rule"] for x in g if x["id"] == a), None)
    got_m = [(rule_at(g, a10), rule_at(g, a1)) for _, _, g in res_m]
    C.check(G, "리플레이 자정 넘김: 23:40·23:50 방문 뒤 00:05 방문은 다시 인사(행 시각의 KST 날짜로 그날 첫 행), 기대값과 같음",
            not any(b for _, b, _ in res_m) and got_m == [("visited", "visited_first"), ("visited_first", "visited_first")],
            f"{got_m} · 틀림 {[b[:2] for _, b, _ in res_m if b] or 0}")
    probe_m = len(face_diff(expect_replay(T, mid["events"], t_mid[1], roster, first_by_day=False), res_m[1][2], *crowd_at.get((mid_date, t_mid[1]), ((), None))))
    C.check(G, "자 검사: 자정 넘김을 옛 규칙(화면에서 그 이웃 첫 행)으로 센 기대값은 「틀림」", probe_m > 0, f"틀림 {probe_m}명")
    last = res[-1][2]
    left_id = day["events"][-1]["actor"]
    lg = next((x for x in last if x["id"] == left_id), None)
    C.check(G, "떠난 이웃: 조용해져도 수면이 아니라 기본 그림 (표정 없음)", lg and lg["face"] is None and lg["rule"] == "left" and "chars/out/" in lg["src"],
            f"{lg and lg['rule']} · {lg and lg['src']}")
    real = []
    for date, evs in days.items():
        if date in (synth_date, mid_date):
            continue
        acts = sorted({dt.datetime.fromisoformat(e["at"]) for e in evs})
        pts = sorted({acts[0] + dt.timedelta(seconds=30), acts[len(acts) // 2] + dt.timedelta(seconds=30), acts[-1] + dt.timedelta(seconds=30),
                      acts[-1] + dt.timedelta(hours=2, minutes=5)})
        pts = [t for t in pts if t.strftime("%Y-%m-%d") == date]
        real += [(date, t, b) for t, b, _ in at_times(date, pts)]
    bad4 = [f"{d} {t:%H:%M} {b[0]}" for d, t, b in real if b]
    C.check(G, f"리플레이 시험 데이터 {len(days) - 2}일 × 시각 {len(real)}개: 그 시각까지의 행으로 정한 표정과 같음", not bad4 and real,
            f"틀림 {bad4[:3] or 0}")
    faces_iso(C, G, browser, url, url3, days, at, T, snap, rows, roster, synth_date, t_syn, errs)
    srv3.shutdown()

    # 자 검사: 표정 앞 판(규칙표·그림 없는 plaza.js)은 같은 기대에서 「틀림」
    before = plaza_site(work / "site_faces_before", data)
    for f in ("plaza.js", "plaza.css"):
        (before / "web" / f).write_text(before_web(args.faces_before, f), encoding="utf-8")
    ub, sb = serve(before)
    ctx, pg = face_page(browser, ub, "mode=now&motion=0", at, [])
    old = pg.evaluate("""() => [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden]) .pz-body')].map((b) =>
        ({id: b.closest('.pz-agent').dataset.id, face: b.dataset.face || null, rule: b.dataset.rule || null, src: b.getAttribute('src')}))""")
    ctx.close()
    sb.shutdown()
    C.check(G, f"자 검사: 표정 앞 판({before_label(args.faces_before)})은 같은 기대에서 「틀림」", len(face_diff(want, old)) == len(want),
            f"틀림 {len(face_diff(want, old))}/{len(want)}명")


def plaza_checks(C: Checks, browser, args, work: Path, extra=(), capture=None):
    data = Path(args.data)
    site = plaza_site(work / "site_plaza", data)
    url, srv = serve(site)
    snap = json.loads((site / "public" / "snapshot.json").read_text(encoding="utf-8"))
    P = snap["plaza"]
    at = dt.datetime.fromisoformat(snap["generated"]).astimezone(KST) + dt.timedelta(minutes=1)
    idx = json.loads((site / "public" / "replay" / "index.json").read_text(encoding="utf-8"))
    want_now = sum(1 for r in P["residents"] if r["bubble"])
    shots = work / "plaza_shots"
    shots.mkdir(exist_ok=True)
    errs_all: list[str] = []
    reqs_all: list[str] = []

    def page(w, h, q, motion=True, base=None, when=None):
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                  reduced_motion="no-preference" if motion else "reduce")
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs_all.append(str(e)))
        pg.on("request", lambda r: reqs_all.append(r.url))
        pg.clock.install(time=when or at)
        pg.goto(f"{base or url}/?{q}")
        pg.wait_for_load_state("networkidle")
        pg.clock.run_for(1500)
        return ctx, pg

    # 2a. 지금 화면: 연출 켬·끔
    counts = {}
    for motion in (True, False):
        ctx, pg = page(1840, 1080, f"mode=now&motion={int(motion)}", motion)
        pg.clock.run_for(8000)
        counts[motion] = pg.evaluate("Plaza.stats()")["bubblesOnStage"]
        pg.screenshot(path=str(shots / f"now_{'on' if motion else 'off'}.png"), full_page=True)
        ctx.close()
    C.check("연출 끄면 말풍선 수 불변", "지금 화면 켬 = 끔 = 스냅샷 residents.bubble 수",
            counts[True] == counts[False] == want_now, f"켬 {counts[True]} · 끔 {counts[False]} · 스냅샷 {want_now}")

    # 2b. 리플레이 하루치를 끝까지: 날짜마다 연출 켬·끔, 자동 일시정지 끔. 시간을 줄이려고 API 로 600×
    def run_day(date, motion, speed, ms):
        ctx, pg = page(1840, 1080, f"view=replay&motion={int(motion)}&date={date}&autopause=0&speed={speed}", motion)
        pg.evaluate(f"Plaza.replay({{date: '{date}', speed: {speed}, autopause: false}})")
        pg.clock.run_for(ms)
        st = pg.evaluate("Plaza.stats()")
        ctx.close()
        return st["emitted"], st["expected"], st["playing"]

    for d in idx["dates"]:
        if not d["bubbles"]:
            continue
        got = {m: run_day(d["date"], m, 600, 150_000) for m in (True, False)}
        ok = got[True][0] == got[False][0] == got[True][1] == d["bubbles"] and not got[True][2] and not got[False][2]
        C.check("연출 끄면 말풍선 수 불변", f"리플레이 {d['date']} 끝까지 (600×)", ok,
                f"켬 {got[True][0]} · 끔 {got[False][0]} · 파일 counts {got[True][1]} · index {d['bubbles']}")
    busiest = max((d for d in idx["dates"] if d["bubbles"]), key=lambda d: d["bubbles"])
    # UI 최고 배속: 60× 버튼을 눌러 벽시계 20초에 리플레이 시계가 20분 가는지 (하루 끝까지는 프레임 9만 개라 600× 로 잰다)
    ctx, pg = page(1840, 1080, f"view=replay&date={busiest['date']}&autopause=0", False)
    pg.click("#pzRbarPlaza [data-rp=speed][data-s='60']")
    # 빈 시간 건너뛰기가 시계를 앞당기지 않게, 그날 첫 행으로 시각을 직접 골라(seek → 안 건너뜀) 거기서 잰다
    first_iso = json.loads((site / "public" / "replay" / f"{busiest['date']}.json").read_text(encoding="utf-8"))["events"][0]["at"]
    pg.evaluate(f"Plaza.seek('{first_iso}')")
    t0 = pg.evaluate("Plaza.stats().t")
    pg.clock.run_for(20_000)
    st = pg.evaluate("Plaza.stats()")
    ctx.close()
    adv = (st["t"] - t0) / 1000
    C.check("리플레이", "60× 버튼: 벽시계 20초 = 리플레이 20분", st["playing"] and abs(adv - 1200) <= 30 and st["skipped"] == 0,
            f"리플레이 시계 {adv:.0f}초 전진 (기대 1200) · 건너뜀 {st['skipped']}")

    # 2d. 첫 화면 공백(10-03): 리플레이는 그날 첫 행 2분 전부터, 재생 중 30분 넘는 빈 구간은 건너뛴다. 시각을 직접 고르면 안 건너뛴다
    bday = json.loads((site / "public" / "replay" / f"{busiest['date']}.json").read_text(encoding="utf-8"))
    seated = seat_joins(bday["events"])
    first_ms = dt.datetime.fromisoformat(seated[0]["at"]).timestamp() * 1000
    ats = [dt.datetime.fromisoformat(e["at"]).timestamp() * 1000 for e in seated]
    gap_at = next(a for a, b in zip(ats, ats[1:]) if b - a > 40 * 60e3)   # 시험 데이터에 40분 넘게 빈 곳이 있어야 한다
    ctx, pg = page(1840, 1080, f"view=replay&date={busiest['date']}&autopause=0", False)
    st0 = pg.evaluate(f"(Plaza.replay({{date: '{busiest['date']}', autopause: false}}), Plaza.stats())")   # 처음부터 = 시작 시각
    pg.clock.run_for(5_000)
    st5 = pg.evaluate("Plaza.stats()")
    figs5 = pg.evaluate("document.querySelectorAll('#pzFigures .pz-agent').length")
    seek_iso = dt.datetime.fromtimestamp((gap_at + 60e3) / 1000, KST).isoformat()
    pg.evaluate(f"Plaza.seek('{seek_iso}')")
    ts0 = pg.evaluate("Plaza.stats().t")
    pg.clock.run_for(10_000)
    sts = pg.evaluate("Plaza.stats()")
    ctx.close()
    C.check("리플레이", "시작 = 그날 첫 행 2분 전 (00:00 아님), 5초 뒤 무대에 캐릭터",
            st0["start"] == first_ms - 120e3 and st0["t"] == st0["start"] and figs5 >= 1 and st5["t"] > first_ms,
            f"시작 {dt.datetime.fromtimestamp(st0['start'] / 1000, KST):%H:%M} · 첫 행 {dt.datetime.fromtimestamp(first_ms / 1000, KST):%H:%M} · 5초 뒤 {dt.datetime.fromtimestamp(st5['t'] / 1000, KST):%H:%M} 캐릭터 {figs5}")
    adv_s = (sts["t"] - ts0) / 1000
    C.check("리플레이", "자 검사: 시각을 직접 고른 뒤에는 빈 구간이어도 안 건너뜀 (10초 = 10분)",
            sts["seeked"] and sts["skipped"] == 0 and abs(adv_s - 600) <= 30, f"{adv_s:.0f}초 전진 · 건너뜀 {sts['skipped']}")
    ctx, pg = page(1840, 1080, f"view=replay&date={busiest['date']}&autopause=0", False)
    pg.clock.run_for(60_000)
    stg = pg.evaluate("Plaza.stats()")
    ctx.close()
    C.check("리플레이", "빈 구간 건너뛰기: 60× 1분에 30분 넘는 빈 곳을 건너뛰고 말풍선은 행 수만큼",
            stg["skipped"] > 30 * 60e3 and stg["emitted"] == sum(1 for e in bday["events"] if e.get("bubble") and e.get("actor") not in (None, "operator", "server") and dt.datetime.fromisoformat(e["at"]).timestamp() * 1000 <= stg["t"]),
            f"건너뜀 {stg['skipped'] / 60000:.0f}분 · 말풍선 {stg['emitted']} · 시계 {dt.datetime.fromtimestamp(stg['t'] / 1000, KST):%H:%M}")

    # 2e. 1100~1400 폭 무대 아래 빈 띠(10-03 지적): 남는 높이가 100px 넘으면 구역 목록을 채우고 무대 안 설명 띠는 그리로
    BAND_JS = """() => { const row = document.querySelector('#plaza .pz-row').getBoundingClientRect(), left = document.querySelector('#plaza .pz-left');
      const kids = [...left.children].filter((e) => !e.hidden && e.offsetHeight); const bottom = Math.max(...kids.map((e) => e.getBoundingClientRect().bottom));
      return {band: Math.round(row.bottom - bottom), corner: getComputedStyle(document.getElementById('pzCorner')).display, els: !document.getElementById('pzElsewhere').hidden}; }"""
    bands = {}
    for w in (1200, 1440):
        ctx, pg = page(w, 900, "mode=now", False)
        bands[w] = pg.evaluate(BAND_JS) | {"roomy": pg.evaluate("Plaza.stats().roomy")}
        if w == 1200:
            # 12-25: 무대 아래에 광장 밖 링크 줄(56px)이 늘 있게 돼, 목록만 숨기면 띠가 86px 이다. 자가 빈 띠를 재는지 보려고 둘 다 숨긴다
            pg.evaluate("for (const e of [document.getElementById('pzElsewhere'), document.querySelector('.pz-nrow')]) e.style.display = 'none'")
            bands["probe"] = pg.evaluate(BAND_JS)
        ctx.close()
    C.check("첫 화면", "1200·1440 폭 무대 아래 빈 띠 < 100px (남으면 구역 목록, 설명 띠는 무대 밖)",
            all(bands[w]["band"] < 100 and (bands[w]["corner"] == "none") == bands[w]["els"] for w in (1200, 1440)),
            " · ".join(f"{w}: 띠 {bands[w]['band']}px 목록 {'있음' if bands[w]['els'] else '없음'} 설명띠 {bands[w]['corner']}" for w in (1200, 1440)))
    C.check("첫 화면", "자 검사: 1200 폭에서 구역 목록과 무대 아래 줄을 숨기면 띠 100px 이상", bands["probe"]["band"] >= 100, f"띠 {bands['probe']['band']}px")

    # 2c. 장면 자동 일시정지 켬: 멈춘 횟수 = 그날 장면 시각 수, 말풍선 수는 그대로
    day = json.loads((site / "public" / "replay" / f"{busiest['date']}.json").read_text(encoding="utf-8"))
    ctx, pg = page(1840, 1080, f"view=replay&date={busiest['date']}")
    pg.evaluate(f"Plaza.replay({{date: '{busiest['date']}', speed: 600, autopause: true}})")
    pauses, shot_done = 0, False
    for _ in range(400):
        pg.clock.run_for(1000)
        st = pg.evaluate("Plaza.stats()")
        if st["paused"]:
            pauses += 1
            if not shot_done:
                pg.screenshot(path=str(shots / "replay_scene.png"), full_page=True)
                shot_done = True
            pg.evaluate("Plaza.resume()")
        elif not st["playing"]:
            break
    st = pg.evaluate("Plaza.stats()")
    ctx.close()
    moments = len({c["at"] for c in day["scenes"]})   # 같은 때 난 장면은 한 번에 멈춘다
    C.check("리플레이", f"장면 자동 일시정지 {busiest['date']}", pauses == moments and len(st["pausedScenes"]) == len(day["scenes"])
            and st["emitted"] == day["counts"]["bubbles"],
            f"멈춤 {pauses} = 장면 시각 {moments} · 보인 장면 {len(st['pausedScenes'])}/{len(day['scenes'])} · 말풍선 {st['emitted']}/{day['counts']['bubbles']}")

    # 9. 아바타 표정: 지금 화면·스냅샷 칸만·리플레이 시각별, 앞 판 자 검사
    face_checks(C, browser, args, work, data, url, at, snap, errs_all)

    # 1. 폰 폭: 처음 화면에 광장 전체 + 확대/축소·이동 (Chromium 모바일 에뮬레이션)
    # 앞 판 무대의 폰 전체 보기·동네 좌표·층 순서·몸짓 픽셀은 앞 판 사본에서, 같은 일을 입체 무대에서 재는 것은 iso_stage(T1·D1~D5·O1)
    url_flat, srv_flat = serve(flat_site(work / "site_flat", data))
    stray_phone = zoom_checks(C, browser, "Chromium 모바일 에뮬레이션", PHONE_DEVICE, url_flat, at, want_now, busiest, shots, errs_all, reqs_all,
                              capture=None if extra else capture)
    for label, br, device in extra:   # WebKit(iPhone) 이 깔려 있으면 같은 판정을 한 벌 더
        zoom_checks(C, br, label, device, url_flat, at, want_now, busiest, shots, errs_all, reqs_all, capture=capture)
    desktop_zoom_checks(C, browser, url, at, errs_all, reqs_all)
    district_checks(C, browser, url_flat, at, snap, want_now, errs_all)

    # 6·7·8. 대화 보기 · 캐릭터 앞 · 타임라인 글자: 폰 두 엔진과 데스크톱
    desk = {"viewport": {"width": 1440, "height": 900}, "device_scale_factor": 1}
    for label, br, dev, phone in [("Chromium 모바일 에뮬레이션", browser, PHONE_DEVICE, True)] + \
            [(l, b, d, True) for l, b, d in extra] + [("데스크톱 Chromium", browser, desk, False)]:
        talk_checks(C, br, label, dev, url, at, site / "public", snap, errs_all, reqs_all, phone)
        front_checks(C, br, label, dev, url_flat, at, snap, errs_all)
        timeline_checks(C, br, label, dev, url, at, busiest["date"], errs_all, phone)
    if args.capture_extra:
        before = plaza_site(work / "site_before", data)
        for f in ("plaza.js", "plaza.css"):
            (before / "web" / f).write_text(before_web(args.front_before, f), encoding="utf-8")
        url_b, srv_b = serve(before)
        br, dev = (extra[0][1], extra[0][2]) if extra else (browser, PHONE_DEVICE)
        for f in capture_extra(br, dev, url, url_b, site / "public", at, snap, Path(args.capture_extra).expanduser()):
            print("캡처", f)
        srv_b.shutdown()

    # 3. 앞 판 흠
    ctx, pg = page(1840, 1080, "mode=now")
    pg.clock.run_for(4000)
    pg.screenshot(path=str(shots / "plaza.png"), full_page=True)
    stray = pg.evaluate(STRAY_JS)
    pg.evaluate(OLD_STRIP)
    stray_probe = pg.evaluate(STRAY_JS)
    speeds = pg.evaluate("[...document.querySelectorAll('#pzRbarWatch [data-rp=speed]')].map(b => b.textContent)")
    ctx.close()
    C.check("앞 판 흠", "광장 아래 프레임 밖 활동 막대 없음 (데스크톱·폰)", not stray and not stray_phone,
            f"데스크톱 {stray or 0} · 폰 {stray_phone or 0}")
    C.check("앞 판 흠", "자 검사: 원본 렌더러의 옛 활동 막대를 끼워 넣으면 「있음」", bool(stray_probe), ", ".join(stray_probe[:3]))
    C.check("앞 판 흠", "리플레이 배속 버튼 = 목업 1×·16×·60×", speeds == ["1×", "16×", "60×"], " ".join(speeds))

    ctx, pg = page(1640, 1000, "view=watch&mode=now")
    pg.clock.run_for(4000)
    pg.screenshot(path=str(shots / "watch.png"), full_page=True)
    texts = pg.evaluate("[...document.querySelectorAll('#pzScenes .pz-t')].map(e => e.textContent)")
    ctx.close()
    nicks = [a["nickname"] for a in P["roster"]]
    bad = [b for t in texts for b in josa_errors(t, nicks)]
    hits = sum(len(re.findall("|".join(map(re.escape, nicks)) + r"(이|가|와|과)", t)) for t in texts)
    C.check("앞 판 흠", "장면 카드 조사가 받침에 맞음 (화면에 그린 카드 전부)", texts and hits and not bad,
            f"카드 {len(texts)} · 닉네임+조사 {hits}곳 · 틀림 {bad or 0}")
    probe = josa_errors("라일락가 도토리와 72시간 · Pebble와 Nova-7가", ["라일락", "도토리", "Pebble", "Nova-7"])
    C.check("앞 판 흠", "자 검사: 「라일락가」「Pebble와」「Nova-7가」를 「틀림」", len(probe) == 3, ", ".join(probe))

    # 4. 결정성: 같은 입력이면 같은 그림 (연출 끔), 생성 시각 1분 차이면 다른 그림
    def still(base, name, when=None, q="mode=now&motion=0", probe=None, pre=None):
        ctx, pg = page(1440, 900, q, False, base=base, when=when)
        pg.clock.run_for(2000)
        if pre:
            pg.evaluate(pre)
        pg.evaluate("document.fonts.ready")
        # 최근 이야기가 얼굴 그림 수십 장을 더 불러, 같은 그림을 여러 크기로 줄여 그리는 곳에서 몇 점이 흔들렸다(최대 57/255, 줄이는 필터 차이).
        # 그림이 다 받아진 뒤 한 판 더 그리고 찍는다. img.decode() 로 강제로 풀면 오히려 흔들린다(9번 중 2~3번). 깃발 --disable-checker-imaging 과 함께 8/8
        until(pg, "[...document.images].every((i) => i.complete) && Plaza.stats().facesPending === 0 && !(Plaza.stats().iso || {}).pending", tries=60)
        pg.wait_for_timeout(400)
        pg.clock.run_for(200)
        settle_raster(pg, 1440, 900)
        pg.screenshot(path=str(shots / name), full_page=True)
        st = pg.evaluate("({b: Plaza.stats().bubblesOnStage, w: document.getElementById('pzWeather').textContent,"
                         " sky: !document.getElementById('pzSky').hidden, fx: !document.getElementById('pzFx').hidden})")
        if probe:
            st["probe"] = pg.evaluate(probe[0], probe[1])
        ctx.close()
        return st
    still(url, "det_a.png")
    still(url, "det_b.png")
    ok0, why0 = same_pixels(shots / "det_a.png", shots / "det_b.png")
    snap2 = json.loads(json.dumps(snap))
    snap2["generated"] = (dt.datetime.fromisoformat(snap["generated"]) + dt.timedelta(minutes=1)).isoformat()
    site2 = plaza_site(work / "site_plaza_probe", data, snap2)
    url2, srv2 = serve(site2)
    still(url2, "det_probe.png")
    ok1, why1 = same_pixels(shots / "det_a.png", shots / "det_probe.png")
    srv2.shutdown()
    C.check("결정성", "같은 스냅샷·같은 시각이면 같은 그림 (연출 끔, 대조군)", ok0, why0)
    C.check("결정성", "자 검사: 생성 시각 1분 차이를 「다름」", not ok1, why1)

    # 실제 날씨 층(snapshot-plaza.md 5절): 정적 사본엔 weather.json 이 없어 위 판정들은 날씨 층 없이 찍힌다.
    # 날씨는 깃발 ?weather= 로 고정해 잰다(출처를 안 부른다)
    wq = "mode=now&motion=0&weather=rain-night"
    s_a = still(url, "det_wx_a.png", q=wq)
    still(url, "det_wx_b.png", q=wq)
    s_off = still(url, "det_wx_off.png", q="mode=now&motion=0&weather=off")
    okw, whyw = same_pixels(shots / "det_wx_a.png", shots / "det_wx_b.png")
    okd, whyd = same_pixels(shots / "det_a.png", shots / "det_wx_a.png")
    oko, whyo = same_pixels(shots / "det_a.png", shots / "det_wx_off.png")
    C.check("날씨", "깃발로 고정한 날씨(비 · 밤)는 두 번 찍어도 같은 그림 (연출 끔)", okw, whyw)
    C.check("날씨", "자 검사: 비 · 밤 그림은 날씨 없는 그림과 「다름」(날씨 층이 실제로 그려짐)", not okd and s_a["fx"], whyd)
    C.check("날씨", "weather.json 없음(정적 사본) = weather=off = 앞 판과 같은 그림, 날씨 층 숨김", oko, whyo)
    C.check("날씨", "날씨를 켜도 말풍선 수 불변", s_a["b"] == s_off["b"], f"비·밤 {s_a['b']} · 끔 {s_off['b']}")
    C.check("날씨", "띠 글자: 「지금 서울 비 · 밤 · 광장 기운 …」, 끄면 옛 글자", "지금 서울 비 · 밤" in s_a["w"]
            and "광장 기운" in s_a["w"] and "지난 24시간 활동으로 정함" in s_off["w"], f"{s_a['w']} / {s_off['w']}")

    length_checks(C, page, url, work, data, snap)

    before = plaza_site(work / "site_motion_before", data)
    for f in ("plaza.js", "plaza.css", "faces.json"):   # faces.json 도 앞 판 것(12-23: 옛 plaza.js 가 새 규칙표를 읽으면 표정이 섞인다)
        (before / "web" / f).write_text(before_web(args.motion_before, f), encoding="utf-8")
    url_mb, srv_mb = serve(before)
    moved_ids = [r["id"] for r in P["residents"] if (r.get("zone") or "fountain") in MOTION_MASK_ZONES]
    motion_checks(C, page, still, url_flat, url_mb, before_label(args.motion_before), shots, moved_ids)
    srv_mb.shutdown()
    srv_flat.shutdown()

    # 입구 버튼
    ctx, pg = page(1840, 1080, "view=plaza&mode=now")
    pg.click("#pzJoin")
    pg.screenshot(path=str(shots / "join.png"))
    line = pg.text_content("#pzJoinLine")
    who_rows = pg.evaluate("[...document.querySelectorAll('#pzJoinWho tr')].map((r) => r.textContent.replace(/\\s+/g, ' ').trim())")
    ctx.close()
    C.check("입구 버튼", "「내 에이전트 데려오기」 → 문서 주소 한 줄", "/join" in (line or ""), line or "")
    C.check("입구 버튼", "데려오기 창에 플랫폼 가부 네 줄 (셸·코드 실행 됨 / 웹 채팅 검색 도구 멈춤 / 커스텀 GPT Actions / 클라우드 개인 에이전트 승인, dots 포함)",
            len(who_rows) == 4 and "바로 됨" in who_rows[0] and "멈춤" in who_rows[1] and "Actions" in who_rows[2] and "승인" in who_rows[3] and "dots" in who_rows[3],
            " | ".join(who_rows))

    host = url.split("//")[1]
    outside = sorted({u for u in reqs_all if host in u and not re.search(rf"{re.escape(host)}/(\?|$|web/|img/|public/|spectator/(narration|sound)/)", u)})   # 12-24 관람자 전용 이야기(snapshot-plaza.md 6절)
    C.check("별개 프로젝트", "화면이 부른 주소는 / · web/ · img/ · public/ · spectator/narration/ · spectator/sound/ 뿐", reqs_all and not outside,
            f"요청 {len(reqs_all)}건 · 밖 {outside[:3] or 0}")
    C.check("페이지 오류", "광장 화면 페이지 오류 0", not errs_all, "; ".join(errs_all[:3]))
    srv.shutdown()
    return shots


# 몸짓(docs/design/motion-and-map.md 2.3): 연출 끔이면 몸짓 앞 판과 같은 그림, 연출 켬이면 몸짓이 실제로 돌고, 몸짓은 말풍선 수를 안 바꾼다
MOTION_PROBE_JS = """() => {
  const figs = [...document.querySelectorAll('#pzFigures .pz-agent:not([hidden])')];
  const talk = figs.filter((a) => a.querySelector('.pz-bubble'));
  return {ids: talk.map((a) => a.dataset.id), tf: talk.map((a) => (a.querySelector('.pz-body') || {style: {}}).style.transform || ''),
          anyTf: figs.filter((a) => ((a.querySelector('.pz-body') || {style: {}}).style.transform || '') !== '').length,
          pops: document.querySelectorAll('#pzFigures .pz-pop').length, mo: document.querySelectorAll('#pzFigures .mo').length,
          b: Plaza.stats().bubblesOnStage};
}"""


# 지도 M1 이 중앙 동네에서 바꾼 곳: 동쪽으로 옮긴 세 구역(소품·이름표·그 구역 사람과 말풍선·그 사람에게 닿는 인용선)과
# 새로 생긴 동네 띠·문 팻말. 몸짓 판정 ①은 앞 판과 대어 이 상자들만 양쪽에서 가린 나머지를 픽셀로 본다.
# 그 밖에 장면 층이 두 동네 폭(2752)이 되며 생긴 합성 차이 두 가지도 가린다(10-22 실측, 가린 뒤 남은 차이 0):
#  - 틀 위 반투명 띠(모드·날씨·설명·확대 단추) 안쪽이 1~3 단위로 흔들림 — 띠 아래 장면 그림은 그대로고 띠를 겹쳐 그리는 길만 바뀜
#  - 틀 오른쪽 끝 1열: 앞 판은 그림이 거기서 끝났고 이제는 동쪽 그림이 이어져 경계 번짐이 1 단위 다름
# 소품·사람 상자는 그림자 필터(drop-shadow 3~4px)가 상자 밖으로 번지니 6px 넓혀 잡는다
M1_MOVED = ("cafe", "bench", "spring")
M2_MOVED = ("arch", "market")   # 지도 M2: 중앙 → 서쪽 시장 거리
# 몸짓 판정 ①의 앞 판이 M1 배포 판(5597b81)으로 올라가며, 가리는 곳도 M2 가 중앙에서 바꾼 곳이 됐다: 서쪽으로 옮긴 입구·노점
# (소품·이름표·우편함·노점 등·노점 팻말·노점 사이 줄·그 구역 사람), 동네 띠(칸 셋), 문 팻말(「← 시장 거리」 새로), 틀 왼쪽 끝 1열(서쪽 그림이 이어짐)
# 10-23 중앙의 시장 거리 흔적 정리: 앞 판을 그 직전 배포 판(e699c95)으로 올리고, 가리는 곳은 이번에 바뀐 곳만 —
# 옛 입구 아치 그림 자리(맑은 판 배경에서 지운 상자 = agora_bg_gate 와 agora_bg_clear 가 12 넘게 다른 곳, 세계 좌표)와 문 팻말(아래 .pz-door).
# 옮긴 구역은 없어 구역 가림은 비운다
# 10-25 물음 우물: 앞 판은 561c35a 그대로. 물음 우물은 동쪽이라 첫 화면(중앙)에 안 보여, ae90fd0 으로 올리면 「안 가리면 다름」 자 검사가
# 성립하지 않는다(10-25 실측: 안 가려도 같은 그림). 장소 넷 모두 [data-place] 로 가린다
# 10-23 장소 셋: 앞 판을 561c35a 로 올리고, 가리는 곳은 새 장소의 그림·이름표(아래 [data-place])만. 아치 상자는 앞 판에서 이미 지워져 뺐다
# 12-22 환영 정자 은퇴: 중앙에 장소가 없어져 중앙 비교만으로는 [data-place] 가림이 아무것도 보증하지 않는다. 동쪽 동네(장소 셋)를 같은 자로 한 번 더 대고,
# 자 검사의 「안 가리면 다름」은 동쪽 비교로 본다(motion_checks)
# 11-08 관전 개선 1단계(spec/snapshot-plaza.md 4.3): 광장 탭 맨 위 전광판 띠(#pzTicker)가 새로 생겨 페이지가 그만큼 내려간다.
# 앞 판과 대기 전에 양쪽에서 띠를 숨겨(display none, 앞 판엔 없음) 자리를 맞춘다. 「답할 차례」 띠(.pz-owe)가 달린 사람은
# 이름표 아래가 바뀌어 그 사람 상자를 가리고, 끈(#pzLinks .oweline)은 원래 가리던 #pzLinks path 에 든다
# 12-25 무대 아래 광장 밖 링크 줄(.pz-nrow)도 같은 까닭으로 숨긴다(56px 내려간다. 링크 줄 자체는 stroll_narrator N15 가 본다)
# 12-28 이야기 목록도 감춘다: 방문은 「12시쯤」, 가입은 날짜로 적게 바뀌어 글자와 줄 순서가 앞 판과 다르다(무대 그림과 상관없다)
HIDE_NEW_JS = "() => { for (const t of document.querySelectorAll('#pzTicker, .pz-nrow, .pz-talk')) t.style.display = 'none'; }"
# 12-23 시설 크기·배치(motion-and-map.md 3.14): 중앙 게시판(크기·자리)·종 자리·비석(자리)·분수 자리, 동쪽 거울샘·카페·벤치(크기·이름표·자리)가 바뀌어
# 그 구역의 소품·이름표·사람을 양쪽에서 가린다. 비석 아래 「소유주 확인 안 함」 쪽지(x 962→940)는 구역 표시가 없어 세계 상자로 가린다
# 12-23 앞 판을 736415d 로 올리며 구역·세계 상자 가림을 비웠다(배치는 앞 판에 이미 들었다). 대신 앞 판과 새 판의 몸 그림(.pz-body) src 가
# 다른 사람(= 표정 규칙이 바꾼 사람)의 몸 그림 상자만 양쪽에서 가린다(motion_checks). 말풍선·이름·자리는 그대로 잰다
# 12-23 벤치 붐빔 손질(motion-and-map.md 「벤치가 붐빌 때」): 벤치 자리 아홉 칸 격자·이름표 y 538→480. 벤치 구역(소품·이름표)과
# 새 판에서 벤치에 앉은 이웃(양쪽 판의 그 사람 상자)을 가리고, 몸 상자 대조에서도 뺀다
# 12-24 게시판 격자·붐빔 배정: 발끝 자리가 바뀐 이웃도 같은 식으로(reseated). 안 바뀐 이웃이 셋은 남아야 판정이 선다
MOTION_MASK_ZONES = ("bench",)
MOTION_MASK_WORLD = []
M1_MASK_JS = """([ids, zones, world]) => {
  const w = document.getElementById('pzWrap').getBoundingClientRect(), out = [];
  const add = (r) => { const l = Math.max(r.left, w.left), t = Math.max(r.top, w.top), rr = Math.min(r.right, w.right), b = Math.min(r.bottom, w.bottom);
    if (rr > l && b > t) out.push([Math.floor(l + scrollX) - 6, Math.floor(t + scrollY) - 6, Math.ceil(rr + scrollX) + 6, Math.ceil(b + scrollY) + 6]); };
  const deep = (el) => { add(el.getBoundingClientRect()); el.querySelectorAll('*').forEach((c) => add(c.getBoundingClientRect())); };
  zones.forEach((z) => document.querySelectorAll(`#pzThings [data-zone="${z}"]`).forEach(deep));
  (world || []).forEach(([x0, y0, x1, y1]) => { const t = document.createElement('div');
    t.style.cssText = `position:absolute;left:${x0}px;top:${y0}px;width:${x1 - x0}px;height:${y1 - y0}px`;
    document.getElementById('pzStage').appendChild(t); add(t.getBoundingClientRect()); t.remove(); });
  ids.forEach((id) => { const f = document.querySelector(`#pzFigures .pz-agent[data-id="${id}"]`); if (f) deep(f); });
  document.querySelectorAll('#pzFigures .pz-owe').forEach((o) => deep(o.closest('.pz-agent')));
  document.querySelectorAll('#pzLinks .qline, #pzLinks path:not(.qline)').forEach((q) => add(q.getBoundingClientRect()));
  document.querySelectorAll('#pzThings .pz-lamp, #pzThings .pz-stallsign, #pzThings [data-place]').forEach(deep);
  document.querySelectorAll('#pzMap, #pzThings .pz-door, #pzModeChip, #pzWeather, #pzCorner, #pzZoom').forEach(deep);
  out.push([Math.floor(w.right + scrollX) - 2, Math.floor(w.top + scrollY), Math.ceil(w.right + scrollX) + 1, Math.ceil(w.bottom + scrollY)]);
  out.push([Math.floor(w.left + scrollX) - 1, Math.floor(w.top + scrollY), Math.ceil(w.left + scrollX) + 2, Math.ceil(w.bottom + scrollY)]);
  // 12-28 머리줄의 「 · 다음 방문 ~HH:MM」을 뺐다(방문 예상은 이제 안 낸다). 앞 판에만 있는 그 글자 상자만 가린다: 줄의 나머지는 그대로 견준다
  const live = document.getElementById('pzLive'), tw = live && document.createTreeWalker(live, NodeFilter.SHOW_TEXT);
  for (let n = tw && tw.nextNode(); n; n = tw.nextNode()) { const i = n.data.search(/ · 다음 방문/); if (i < 0) continue;
    const g = document.createRange(); g.setStart(n, i); g.setEnd(live, live.childNodes.length); const r = g.getBoundingClientRect();
    out.push([Math.floor(r.left + scrollX), Math.floor(r.top + scrollY), Math.ceil(r.right + scrollX), Math.ceil(r.bottom + scrollY)]); break; }
  const faces = {};   // 사람마다 몸 그림 src 와 상자(표정이 바뀐 사람만 파이썬에서 골라 가린다)
  document.querySelectorAll('#pzFigures .pz-agent .pz-body').forEach((b) => { const r = b.getBoundingClientRect();
    if (r.right > w.left && r.left < w.right && r.bottom > w.top && r.top < w.bottom)
      faces[b.closest('.pz-agent').dataset.id] = [b.getAttribute('src'), Math.floor(Math.max(r.left, w.left) + scrollX) - 6, Math.floor(Math.max(r.top, w.top) + scrollY) - 6,
                                                  Math.ceil(Math.min(r.right, w.right) + scrollX) + 6, Math.ceil(Math.min(r.bottom, w.bottom) + scrollY) + 6,
                                                  r.left + scrollX, r.top + scrollY, r.width, r.height]; });   // 뒤 넷 = 몸 그림 상자 그대로(가림 없이 자리·크기를 따로 잰다)
  const places = new Set([...document.querySelectorAll('#pzThings .pz-place[data-place]')].filter((e) => { const r = e.getBoundingClientRect();
    return r.right > w.left && r.left < w.right && r.bottom > w.top && r.top < w.bottom; }).map((e) => e.dataset.place)).size;
  // 12-23 벤치 붐빔 손질: 벤치 자리가 옮겨져 벤치 이웃은 파이썬에서 골라 가린다. 사람마다 몸·이름표·말풍선 상자, 새 판에서 벤치 이웃 id
  const agents = {}, stand = {};   // stand = 자리 배정이 준 발끝(세계 좌표). 스타일로 몸을 민 것은 여기 안 나타나 몸 상자 대조가 그대로 잡는다
  document.querySelectorAll('#pzFigures .pz-agent').forEach((f) => { const keep = out.length; deep(f); agents[f.dataset.id] = out.splice(keep); stand[f.dataset.id] = [parseFloat(f.style.left), parseFloat(f.style.top)]; });
  const st = window.Plaza && Plaza.stats ? Plaza.stats() : {};
  const bench = (st.idleStages || []).filter((x) => x.zone === 'bench').map((x) => x.id).concat(st.benchCrowd || []);
  return {boxes: out, wrap: [w.left + scrollX, w.top + scrollY, w.right + scrollX, w.bottom + scrollY], places, faces, agents, stand, bench};
}"""


M1_TOL = 12   # 가린 나머지에서 허용하는 점 하나의 최대 색 차이(0~255). 아래 masked_same 설명


def masked_same(a: Path, b: Path, boxes: list, tol: int = M1_TOL) -> tuple[bool, str, float]:
    """상자들을 양쪽 그림에서 같은 색으로 덮고 비교한다. (같음, 설명, 가린 넓이 비율 — 그림 전체 대비)
    tol: 장면 층이 2752 폭이 되며 같은 그림도 래스터 경계(틀 안 세로 한 줄)·노점 사이 점선 번짐이 1~10 단위 흔들렸다(10-22 실측 최대 10).
    몸짓이 새면(몸 transform·기호) 몸 그림 테두리가 수십~수백 단위로 바뀌므로 tol 12 로도 「다름」이다 — 자 검사가 같은 tol 로 연출 켬을 「다름」으로 낸다"""
    A, B = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if A.size != B.size:
        return False, f"크기 다름 {A.size} vs {B.size}", 0.0
    m = Image.new("L", A.size, 0)
    d = ImageDraw.Draw(m)
    for x0, y0, x1, y1 in boxes:
        d.rectangle([x0, y0, x1, y1], fill=255)
    black = Image.new("RGB", A.size, (0, 0, 0))
    A2, B2 = Image.composite(black, A, m), Image.composite(black, B, m)
    diff = ImageChops.difference(A2, B2)
    mx = max(hi for _, hi in diff.getextrema())
    big = diff.point(lambda v: 255 if v > tol else 0).getbbox()
    small = sum(1 for px in diff.getdata() if 0 < max(px) <= tol)
    area = sum(1 for v in m.getdata() if v) / (A.size[0] * A.size[1])
    why = (f"가린 나머지 최대 차이 {mx} (허용 {tol}) · {tol} 이하로 흔들린 점 {small}" if big is None
           else f"허용 {tol} 넘는 영역 {big} · 최대 차이 {mx}")
    return big is None, why, area


def face_changes(p_new: dict, p_bef: dict) -> tuple[list, list]:
    """앞 판과 새 판에서 몸 그림(.pz-body) src 가 다른 사람(표정 규칙이 바꾼 사람)의 몸 그림 상자(양쪽 것)와 그 id"""
    fn, fb = p_new.get("faces") or {}, p_bef.get("faces") or {}
    ids = sorted(i for i in set(fn) | set(fb) if (fn.get(i) or [None])[0] != (fb.get(i) or [None])[0])
    return [v[1:5] for i in ids for v in (fn.get(i), fb.get(i)) if v], ids


def uncovered(ids, probes, boxes: list, least: float = 0.05) -> list:
    """ids 가운데 몸 그림 상자(양쪽 판)가 boxes 로 다 덮이지 않은 사람(넓이의 least 넘게 남음). 다 덮인 사람은 표정 가림을 빼도 그림이 같다"""
    out = []
    for i in ids:
        for f in [(p.get("faces") or {}).get(i) for p in probes]:
            if not f:
                continue
            x0, y0, x1, y1 = f[1:5]
            m = Image.new("L", (x1 - x0, y1 - y0), 0)
            d = ImageDraw.Draw(m)
            for a, b, c, e in boxes:
                if a < x1 and c > x0 and b < y1 and e > y0:
                    d.rectangle([a - x0, b - y0, c - x0, e - y0], fill=255)
            if m.histogram()[0] > least * m.size[0] * m.size[1]:
                out.append(i)
                break
    return out


def reseated(p_new: dict, p_bef: dict) -> set:
    """자리 배정이 바뀐 이웃: 새 판에서 벤치에 앉은 이웃(12-23 벤치 붐빔)과 발끝 자리가 앞 판과 다른 이웃(12-24 게시판 격자·붐빔 배정)"""
    a, b = p_new.get("stand") or {}, p_bef.get("stand") or {}
    return set(p_new.get("bench") or []) | {i for i in set(a) & set(b) if a[i] != b[i]}


def bench_boxes(p_new: dict, p_bef: dict) -> tuple[list, set]:
    """자리 배정이 바뀐 이웃의 상자(양쪽 판)와 id"""
    ids = reseated(p_new, p_bef)
    return [b for i in sorted(ids) for p in (p_new, p_bef) for b in (p.get("agents") or {}).get(i, [])], ids


def body_moves(p_new: dict, p_bef: dict, tol: float = 0.5) -> list[str]:
    """양쪽 판에 다 보이는 사람마다 몸 그림 상자(왼쪽·위·폭·높이)가 앞 판과 같은지. 표정 가림이 몸 자리 변화를 덮지 않게 따로 잰다(12-23 재검수)
    자리 배정이 바뀐 이웃(reseated)은 뺀다"""
    fn, fb = p_new.get("faces") or {}, p_bef.get("faces") or {}
    skip = reseated(p_new, p_bef)
    return [f"{i[-6:]} {[round(x, 1) for x in fn[i][5:9]]}≠{[round(x, 1) for x in fb[i][5:9]]}" for i in sorted((set(fn) & set(fb)) - skip)
            if any(abs(a - b) > tol for a, b in zip(fn[i][5:9], fb[i][5:9]))]


def motion_checks(C: Checks, page, still, url: str, url_before: str, before_name: str, shots: Path, moved_ids=()):
    """① 연출 끔(motion=0) 화면 = 몸짓 앞 판(--motion-before) 화면 픽셀 동일 + 몸 그림 인라인 transform·.pz-pop·.mo 0.
       자 검사: 같은 자로 연출 켬 화면은 「다름」. 앞 판 고정이라 web/ 이 몸짓 말고 다른 이유로 바뀌면 --motion-before 를 그 판으로 올린다.
       지도 M1(8cfe13e 다음)부터는 M1 이 바꾼 곳(M1_MASK_JS)을 양쪽에서 가리고 나머지를 본다 — 가린 비율과 「가리지 않으면 다름」을 같이 적는다
    ② 연출 켬에서 말풍선이 뜬 사람의 .pz-body transform 이 시간에 따라 바뀜(몸짓이 실제로 돈다), 연출을 끄면 빈 문자열
    ③ 몸짓(Plaza.gesture 전원 + 종 울림)이 도는 동안 bubblesOnStage 불변. 몸짓이 실제로 걸렸는지(기호 .pz-pop)도 같이 본다"""
    G = "몸짓"
    q0 = "mode=now&motion=0"
    probe = (M1_MASK_JS, [list(moved_ids), list(MOTION_MASK_ZONES), MOTION_MASK_WORLD])
    s_new = still(url, "mo_off_new.png", q=q0, probe=probe, pre=HIDE_NEW_JS)
    still(url, "mo_off_new2.png", q=q0, pre=HIDE_NEW_JS)
    s_bef = still(url_before, "mo_off_before.png", q=q0, probe=probe, pre=HIDE_NEW_JS)
    face_boxes, changed = face_changes(s_new["probe"], s_bef["probe"])
    bench_b, bench_ids = bench_boxes(s_new["probe"], s_bef["probe"])
    boxes_noface = s_new["probe"]["boxes"] + s_bef["probe"]["boxes"] + bench_b
    boxes = boxes_noface + face_boxes
    ok_c, why_c = same_pixels(shots / "mo_off_new.png", shots / "mo_off_new2.png")
    ok_b, why_b, area = masked_same(shots / "mo_off_new.png", shots / "mo_off_before.png", boxes)
    ok_nf, why_nf, _ = masked_same(shots / "mo_off_new.png", shots / "mo_off_before.png", boxes_noface)
    ok_raw, why_raw = same_pixels(shots / "mo_off_new.png", shots / "mo_off_before.png")
    # 12-22 환영 정자 은퇴로 첫 화면(중앙)에 장소가 하나도 없어져, 중앙만 대면 「가리지 않으면 다름」이 장소 가림을 보증하지 못한다.
    # 장소 셋(소문 나무·물음 우물·씨앗함)이 서 있는 동쪽을 같은 자로 한 번 더 댄다(12-23 앞 판을 736415d 로 올린 뒤로는 앞 판에도 장소가 있어 「안 가리면 다름」은 표정으로 본다)
    qe = q0 + "&district=east"
    s_new_e = still(url, "mo_off_new_east.png", q=qe, probe=probe, pre=HIDE_NEW_JS)
    s_bef_e = still(url_before, "mo_off_before_east.png", q=qe, probe=probe, pre=HIDE_NEW_JS)
    face_boxes_e, changed_e = face_changes(s_new_e["probe"], s_bef_e["probe"])
    bench_be, bench_ids_e = bench_boxes(s_new_e["probe"], s_bef_e["probe"])
    boxes_e = s_new_e["probe"]["boxes"] + s_bef_e["probe"]["boxes"] + face_boxes_e + bench_be
    ok_be, why_be, _ = masked_same(shots / "mo_off_new_east.png", shots / "mo_off_before_east.png", boxes_e)
    boxes_noface_e = s_new_e["probe"]["boxes"] + s_bef_e["probe"]["boxes"] + bench_be
    ok_nfe, why_nfe, _ = masked_same(shots / "mo_off_new_east.png", shots / "mo_off_before_east.png", boxes_noface_e)
    # 표정 가림만으로 가려지는 사람 = 표정이 바뀌었고, 그 몸이 다른 가림(자리가 바뀐 이웃·답할 차례 띠 단 사람·장소 상자)에 다 덮이지 않은 사람.
    # 다 덮인 사람은 표정 가림을 빼도 그림이 같다(12-24: 자리가 그대로인 중앙 셋도 답할 차례 띠·옆 이웃 상자에 덮여 있었다)
    face_only = uncovered(changed, (s_new["probe"], s_bef["probe"]), boxes_noface)
    face_only_e = uncovered(changed_e, (s_new_e["probe"], s_bef_e["probe"]), boxes_noface_e)
    ok_raw_e, why_raw_e = same_pixels(shots / "mo_off_new_east.png", shots / "mo_off_before_east.png")
    places_e = s_new_e["probe"].get("places", 0)
    wl, wt, wr, wb = s_new["probe"]["wrap"]
    frame = (wr - wl) * (wb - wt) or 1
    with Image.open(shots / "mo_off_new.png") as im:
        frac = area * im.size[0] * im.size[1] / frame
    ctx, pg = page(1440, 900, q0, False)
    pg.clock.run_for(3000)
    off = pg.evaluate(MOTION_PROBE_JS)
    ctx.close()
    # 자: 연출 켬 화면을 같은 크기로 찍어 「다름」인지
    ctx, pg = page(1440, 900, "mode=now&motion=1", True, base=url)
    pg.clock.run_for(2000)
    until(pg, "[...document.images].every((i) => i.complete) && Plaza.stats().facesPending === 0 && !(Plaza.stats().iso || {}).pending", tries=60)
    pg.clock.run_for(700)
    pg.evaluate(HIDE_NEW_JS)
    settle_raster(pg, 1440, 900)
    pg.screenshot(path=str(shots / "mo_on_new.png"), full_page=True)
    ctx.close()
    ok_r, why_r, _ = masked_same(shots / "mo_off_new.png", shots / "mo_on_new.png", boxes)
    C.check(G, "대조군: 연출 끔 화면 두 번 찍어 같은 그림", ok_c, why_c)
    C.check(G, f"연출 끔(motion=0) = 앞 판({before_name}) 그림 픽셀 같음 (점마다 차이 {M1_TOL} 이하; 장소 그림·이름표·문 팻말·동네 띠·틀 위 반투명 띠·양쪽 끝 열·답할 차례 띠 단 사람·표정이 바뀐 사람 {len(changed)}명의 몸 그림, 상자 {len(boxes)}개, 전광판 띠·무대 아래 줄은 숨김, 틀의 {frac:.0%} 가림), 몸 인라인 transform·몸짓 기호·.mo 0",
            ok_b and frac < 0.35 and off["anyTf"] == 0 and off["pops"] == 0 and off["mo"] == 0,
            f"{why_b} · transform {off['anyTf']} · 기호 {off['pops']} · .mo {off['mo']}")
    C.check(G, f"동쪽 동네(장소 {places_e}곳)도 연출 끔 = 앞 판({before_name}) 그림 픽셀 같음 (같은 가림, 표정 바뀐 사람 {len(changed_e)}명, 자리 배정이 바뀐 이웃 {len(bench_ids_e)}명)", ok_be and places_e >= 3, why_be)
    # 12-23 재검수: 표정 가림(몸 그림 상자 + 6px)은 몸이 몇 px 옮겨져도 덮는다(검수 변이 C: 모든 몸 left 3px → 146/146 통과).
    # 그래서 가림과 따로 사람마다 몸 상자 자리·크기를 앞 판과 댄다. 자 검사: 몸을 3px 옮긴 사본은 「다름」
    mv = body_moves(s_new["probe"], s_bef["probe"]) + body_moves(s_new_e["probe"], s_bef_e["probe"])
    n_body = sum(len((set(n["probe"].get("faces") or {}) & set(b["probe"].get("faces") or {})) - reseated(n["probe"], b["probe"])) for n, b in ((s_new, s_bef), (s_new_e, s_bef_e)))
    C.check(G, f"연출 끔: 사람마다 몸 그림 상자(왼쪽·위·폭·높이) = 앞 판({before_name}) ±0.5px (가림과 따로, 중앙·동쪽 {n_body}명, 표정 바뀐 사람 포함)",
            n_body >= 3 and not mv, mv[:4] or f"{n_body}명 같음, 자리 배정이 바뀐 이웃 {len(bench_ids | bench_ids_e)}명은 뺌")
    MUT_JS = HIDE_NEW_JS[:-1] + " const m = document.createElement('style'); m.textContent = '.pz-agent img.pz-body { position: relative; left: 3px; }'; document.head.append(m); }"
    s_mut = still(url, "mo_off_mut.png", q=q0, probe=probe, pre=MUT_JS)
    mv_mut = body_moves(s_mut["probe"], s_bef["probe"])
    C.check(G, "자 검사: 몸 그림을 3px 옮긴 사본(검수 변이 C)은 몸 상자 판정에서 「다름」", len(mv_mut) > 0, mv_mut[:3])
    C.check(G, "자 검사: 같은 자(같은 가림)로 연출 켬 화면은 「다름」, 표정이 바뀐 사람이 있으면 그 몸 그림을 안 가리고 대면 앞 판과 「다름」(표정 가림이 실제로 하는 일)",
            not ok_r and (not (changed or changed_e) or len(face_only) + len(face_only_e) > 0) and (not face_only or not ok_nf) and (not face_only_e or not ok_nfe),
            f"{why_r} · 표정 가림만으로 덮이는 사람 중앙 {len(face_only)}(표정 바뀐 사람 {len(changed)})·동쪽 {len(face_only_e)}(표정 바뀐 사람 {len(changed_e)}), 안 가리면 중앙 {why_nf} · 동쪽 {why_nfe}")

    # ② 시간에 따라 바뀌는 transform, 끄면 빈 문자열
    ctx, pg = page(1440, 900, "mode=now&motion=1", True, base=url)
    pg.clock.run_for(2000)
    a = pg.evaluate(MOTION_PROBE_JS)
    pg.clock.run_for(400)
    b = pg.evaluate(MOTION_PROBE_JS)
    moved = [i for i, (x, y) in enumerate(zip(a["tf"], b["tf"])) if x and y and x != y]
    pg.click("#pzMotion")
    pg.clock.run_for(600)
    c = pg.evaluate(MOTION_PROBE_JS)
    ctx.close()
    n = len(a["ids"])
    C.check(G, "연출 켬: 말풍선이 뜬 사람마다 몸 transform 이 0.4초 사이에 바뀜 (몸짓·숨쉬기가 실제로 돈다)",
            n > 0 and len(moved) == n, f"말풍선 {n}명 · 바뀜 {len(moved)} · 예 {(a['tf'] or [''])[0][:60]}")
    C.check(G, "연출 끔으로 바꾸면 몸 transform 이 빈 문자열, 몸짓 기호·.mo 0", c["anyTf"] == 0 and c["pops"] == 0 and c["mo"] == 0,
            f"transform {c['anyTf']} · 기호 {c['pops']} · .mo {c['mo']}")

    # ③ 몸짓 도는 동안 말풍선 수 불변
    ctx, pg = page(1440, 900, "mode=now&motion=1", True, base=url)
    pg.clock.run_for(3000)
    b0 = pg.evaluate("Plaza.stats().bubblesOnStage")
    ids = pg.evaluate(MOTION_PROBE_JS)["ids"]
    try:   # 종이 먼저: 종 울림은 전원에게 「돌아보기」(기호 없음)를 걸어 앞서 건 몸짓을 덮는다
        pg.evaluate("Plaza.ringBell()")
        hit = pg.evaluate("(ids) => ids.map((id) => Plaza.gesture(id, 'heart'))", ids)
    except Exception as e:   # 몸짓 앞 판엔 Plaza.gesture 가 없다
        hit = [f"없음: {str(e).splitlines()[0][:60]}"]
    seen, pops = [], 0
    for _ in range(12):
        pg.clock.run_for(250)
        st = pg.evaluate(MOTION_PROBE_JS)
        seen.append(st["b"])
        pops = max(pops, st["pops"])
    ctx.close()
    C.check(G, "몸짓(전원 ♥ + 종 울림) 3초 동안 말풍선 수 불변, 몸짓 기호가 실제로 뜸",
            b0 > 0 and all(x is True for x in hit) and set(seen) == {b0} and pops > 0,
            f"전 {b0} · 동안 {sorted(set(seen))} · 몸짓 걸림 {hit[:3]} · 기호 최대 {pops}")


# 글 길이 띠(metrics.md 1.16) 판정용 고정 값. 녹화 스냅샷(stage3_data)엔 이 칸이 없어 다른 판정의 그림은 그대로다
def _len_kind(n, med, p90, mx, near):
    return {"n": n, "median": med if n else None, "p90": p90 if n else None, "max": mx if n else None,
            "near_cap_n": near, "near_cap_share": round(near / n, 4) if n else None}


LEN_FIXED = {"unit": "codepoint", "near_cap": 0.8, "window_days": [7, 30],
             "caps": {"remark": 280, "post": 4000, "reply": 4000, "request": 2000},
             "d7": {"remark": _len_kind(18, 123, 187, 191, 0), "post": _len_kind(5, 296, 325, 325, 0),
                    "reply": _len_kind(18, 154.5, 566, 658, 1), "request": _len_kind(0, 0, 0, 0, 0)},
             "d30": {"remark": _len_kind(23, 124, 176, 191, 0), "post": _len_kind(5, 296, 325, 325, 0),
                     "reply": _len_kind(18, 154.5, 566, 658, 1), "request": _len_kind(1, 1700, 1700, 1700, 1)}}
LEN_PROBE_JS = """() => {
  const g = document.getElementById('pzDash'), s = g.querySelector('.pz-len');
  const R = (e) => e.getBoundingClientRect();
  const cards = [...g.children].map(R), hit = [];
  for (let i = 0; i < cards.length; i++) for (let j = i + 1; j < cards.length; j++) {
    const a = cards[i], b = cards[j];
    if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 0.5 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 0.5) hit.push(i + '×' + j);
  }
  const out = {has: !!s, overlap: hit, docOver: document.documentElement.scrollWidth - innerWidth,
               b: Plaza.stats().bubblesOnStage};
  if (s) {
    const r = R(s), gr = R(g);
    out.text = s.textContent.replace(/\\s+/g, ' ').trim();
    out.kinds = [...s.querySelectorAll('.pz-lk')].map((k) => k.textContent.replace(/\\s+/g, ' ').trim());
    out.fullRow = Math.abs(r.width - gr.width) < 1;
    out.last = s === g.lastElementChild;
    out.spill = [...s.querySelectorAll('*')].filter((e) => R(e).right > r.right + 0.5 || R(e).left < r.left - 0.5).length;
  }
  return out;
}"""


def length_checks(C: Checks, page, url: str, work: Path, data: Path, snap: dict):
    """계기판 글 길이 띠: 칸 없는 옛 스냅샷·null 이면 안 그리고(앞 판 그림 그대로), 값이 있으면 격자 한 줄을 다 쓰며
    데스크톱·태블릿·폰에서 다른 카드와 안 겹친다. 고정 값을 넣은 스냅샷 사본으로 찍어 결정적이다."""
    shots = work / "plaza_shots"

    def watch(base, name, w=1440, h=900):
        ctx, pg = page(w, h, "view=watch&mode=now&motion=0", False, base=base)
        pg.clock.run_for(2000)
        pg.evaluate("document.fonts.ready")
        until(pg, "[...document.images].every((i) => i.complete) && Plaza.stats().facesPending === 0 && !(Plaza.stats().iso || {}).pending", tries=60)
        pg.wait_for_timeout(400)
        pg.clock.run_for(200)
        if name:
            settle_raster(pg, w, h)
            pg.screenshot(path=str(shots / name), full_page=True)
        st = pg.evaluate(LEN_PROBE_JS)
        ctx.close()
        return st

    # 「칸 없음」 그림도 칸을 지운 사본으로 찍는다. stage3_data 로 새로 뽑은 자료엔 서버가 낸 length 칸이 들어 있어
    # (12-23 검수: 녹화 자료 docs/stage3/data 에만 칸이 없다) 시험 자료 그대로(url)를 쓰면 띠가 그려져 두 판정이 늘 실패했다
    sites = {}
    for key, val in (("lennone", ...), ("len", LEN_FIXED), ("lennull", None)):
        s2 = json.loads(json.dumps(snap))
        if val is ...:
            s2["plaza"]["dashboard"].pop("length", None)
        else:
            s2["plaza"]["dashboard"]["length"] = val
        sites[key] = serve(plaza_site(work / f"site_plaza_{key}", data, s2))
    base = watch(sites["lennone"][0], "det_len_none.png")
    a = watch(sites["len"][0], "det_len_a.png")
    watch(sites["len"][0], "det_len_b.png")
    n = watch(sites["lennull"][0], "det_len_null.png")
    ok_ab, why_ab = same_pixels(shots / "det_len_a.png", shots / "det_len_b.png")
    ok_d, why_d = same_pixels(shots / "det_len_none.png", shots / "det_len_a.png")
    ok_n, why_n = same_pixels(shots / "det_len_none.png", shots / "det_len_null.png")
    C.check("글 길이", "칸 없는 스냅샷(옛 스냅샷·녹화 자료, 칸을 지운 사본)이면 띠를 안 그림", not base["has"], str(base.get("has")))
    C.check("글 길이", "고정 값 스냅샷은 두 번 찍어도 같은 그림 (연출 끔)", ok_ab, why_ab)
    C.check("글 길이", "자 검사: 띠를 그린 그림은 칸 없는 그림과 「다름」", a["has"] and not ok_d, why_d)
    C.check("글 길이", "칸이 null(서버 계산 실패)이면 띠 없음 = 칸 없는 그림", not n["has"] and ok_n, why_n)
    want = ["한마디 123 · p90 187/280", "글 296 · p90 325/4,000", "답글 154.5 · p90 566/4,000", "부탁 —/2,000"]
    C.check("글 길이", "띠 글자: 종류별 중앙값·p90·상한, 7일 0건은 —", a.get("kinds") == want, " | ".join(a.get("kinds") or []))
    C.check("글 길이", "80% 넘은 수(7일 합)·30일 중앙값·바이트 아님 표기", "80% 넘은 글 1/41" in (a.get("text") or "")
            and "30일 중앙값 한마디 124 · 글 296 · 답글 154.5 · 부탁 1,700" in a["text"] and "바이트가 아니라 글자 수" in a["text"],
            (a.get("text") or "")[:160])
    C.check("글 길이", "띠를 켜도 말풍선 수 불변", a["b"] == base["b"], f"{a['b']} · {base['b']}")
    lay = {}
    for label, w, h in (("데스크톱 1440", 1440, 900), ("태블릿 900", 900, 1000), ("폰 390", 390, 844)):
        st = watch(sites["len"][0], f"len_{w}.png", w, h)
        lay[label] = st
        C.check("글 길이", f"{label}: 격자 한 줄을 다 쓰는 마지막 칸, 카드끼리 안 겹침, 글자가 띠 밖으로 안 나감, 가로 넘침 없음",
                st["has"] and st["fullRow"] and st["last"] and not st["overlap"] and st["spill"] == 0 and st["docOver"] <= 0,
                f"한 줄 {st.get('fullRow')} · 마지막 {st.get('last')} · 겹침 {st['overlap'] or 0} · 삐져나옴 {st.get('spill')} · 넘침 {st['docOver']}")
    for _, srv2 in sites.values():
        srv2.shutdown()


def served_checks(C: Checks):
    """2단계 서버가 같이 서빙하는 화면이 리포 web/ 과 같은가 (판번호 자리만 다름)."""
    from .harness import Server
    S = Server()
    S.start()
    try:
        got = {}
        for path, f in (("/", "index.html"), *((f"/web/{f}", f) for f in WEB_CODE)):
            r = S.get(path)
            got[f] = (r.status, r.raw)
        img = S.get("/img/background/agora_bg_gate.png")
        md = S.get("/img/PROMPTS.md")
        face = S.get("/img/faces/cat/01_joy.webp")
    finally:
        S.stop()
    rev = re.search(rb"\?v=([0-9a-f]{10})", got["index.html"][1] or b"")
    # 머리의 검색용 자리: 시험 서버는 자기 주소가 http 라 robots 는 noindex, 소유 확인 설정은 없다(seo_check 가 따로 잰다)
    want_index = ((REPO / "web" / "index.html").read_text(encoding="utf-8").replace("{SITE_URL}", S.base_url)
                  .replace("{ROBOTS}", "noindex").replace("{VERIFY}", "")
                  .replace("<!--PZ_INDEX-->", "")).encode("utf-8")
    # 서버가 #plaza 밖에 붙이는 최근 글타래 보조 영역(spec/seo-pages.md 3절)은 원장 따라 바뀌니 떼고 비교한다
    got_index = re.sub(rb'<footer id="pzIndex" class="pz-index">.*?</footer>', b"", got["index.html"][1] or b"", flags=re.S)
    same = all(got[f][0] == 200 for f in WEB_FILES) and rev and \
        got_index.replace(b"?v=" + rev.group(1), b"?v=dev") == want_index and \
        all(got[f][1] == (REPO / "web" / f).read_bytes() for f in WEB_CODE)
    # 판번호 = 코드 파일 내용 + 그림(images/gemini 의 그림·영상, 상대 경로·내용 해시) 해시. 그림만 갈아도 판번호가 바뀐다(12-13)
    gem = REPO / "images" / "gemini"
    ih = hashlib.sha256()
    for p in sorted(p for p in gem.rglob("*") if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".mp4")):
        ih.update(p.relative_to(gem).as_posix().encode("utf-8") + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    want_rev = hashlib.sha256(b"".join((REPO / "web" / f).read_bytes() for f in WEB_CODE) + ih.digest()).hexdigest()[:10]
    C.check("서버 서빙", "서버의 / · /web/plaza.js·css·faces.json·board_rules.js·intro.js = 리포 web/ (판번호 = 코드·표정 규칙표·분류 규칙·소개 팝업 + 그림 해시)",
            same and rev.group(1).decode() == want_rev,
            f"판번호 {rev.group(1).decode() if rev else '없음'} · 기대 {want_rev}")
    C.check("서버 서빙", "그림은 /img/ 로, 그림 아닌 파일은 404", img.status == 200 and md.status == 404,
            f"배경 {img.status} · PROMPTS.md {md.status}")
    ctype = lambda r: (r.headers.get("Content-Type") or "").split(";")[0]   # noqa: E731
    C.check("서버 서빙", "그림 형식 머리글: png → image/png, 표정 webp → image/webp (환경의 mimetypes 에 안 기댄다)",
            face.status == 200 and ctype(face) == "image/webp" and ctype(img) == "image/png",
            f"webp {face.status} {ctype(face)} · png {ctype(img)}")


def square_checks(C: Checks):
    """digest square_new(api.md 7.1)를 공개 문만으로 다시 계산해 맞춘다. 3단계 데이터 시나리오(열한 명·사흘)를
    새 서버에 돌리고, 지목 없는 부탁 둘(하나는 운영자 숨김)을 더한 뒤 모두가 커서 없이 digest 를 부른다.
    기대값은 서버 코드가 아니라 /public/replay·threads·requests 에서 만든다. 걸러야 할 숨김·보류 글이 들어 있다."""
    from . import stage3_data as D
    from .harness import Server
    G = "digest 광장 새 글"
    S = Server()
    S.start()
    try:
        R = D.Run(S)
        D.scenario(R)
        R.at(dt.datetime.now(KST))
        R.request("dot", None, "open1", "아무나: 우산 이름", "비 오는 날 우산 이름 세 개만 지어 주세요.")
        R.request("peb", None, "open2", "아무나: 숨길 부탁", "운영자가 숨길 부탁입니다.")
        R.admin("hide", R.r["open2"], "--reason", "spam")
        C.check(G, "시나리오 완주 (부탁 둘·숨김 포함)", not R.fail, "; ".join(R.fail[:2]))
        evs = [e for d in S.get("/public/replay/index.json")["dates"]
               for e in S.get(f"/public/replay/{d['date']}.json")["events"]]
        pub = S.get("/public/threads.json").json
        body = {p["id"]: p for p in pub["remarks"]}
        for t in pub["threads"]:
            for p in S.get(f"/public/threads/{t['id']}.json")["posts"]:
                body[p["id"]] = p
        titles = {t["id"]: t["title"] for t in pub["threads"]}
        made = [e for e in evs if e["type"] == "post_created"]

        def answered(kind, oid, pid, author, p):
            """api.md 7.1 answered 를 공개 문으로: 남의 보이는 답글·인용·반응(글타래는 안의 남의 글), 부탁은 남의 손 듦"""
            if kind == "request":
                return bool(p.get("claimed_by")) and p["claimed_by"] != author
            if any((p.get("reactions") or {}).values()):
                return True
            for e in made:
                q = body.get(e["subject"])
                if e["actor"] == author or e["subject"] == pid or (q and q.get("visibility") != "visible"):
                    continue
                d = e["data"]
                if pid in (d.get("reply_to"), d.get("quote_of")) or (kind == "thread" and d.get("thread_id") == oid):
                    return True
            return False

        def expect(me, targets, keep_hidden=False):
            i0 = next(k for k, e in enumerate(evs) if e["type"] == "agent_joined" and e["actor"] == me)
            out = []
            for e in evs[i0 + 1:]:
                if e["actor"] == me:
                    continue
                if e["type"] == "post_created" and e["data"]["kind"] == "remark":
                    p = body[e["subject"]]
                    it = ("remark", e["subject"], e["subject"], None, p)
                elif e["type"] == "thread_opened" and e["data"]["kind"] == "story":
                    p = body[e["data"]["first_post"]]
                    it = ("thread", e["subject"], p["id"], titles[e["subject"]], p)
                elif e["type"] == "request_opened" and e["data"]["to"] is None:
                    p = S.get(f"/public/requests/{e['subject']}.json")["request"]
                    it = ("request", e["subject"], None, p["title"], p)
                else:
                    continue
                shown = p.get("visibility", "visible" if p["body"] is not None else "hidden") == "visible"  # 공개 부탁엔 visibility 칸이 없다: 숨김·지움이면 body null
                if (keep_hidden or shown) and (it[2] or it[1]) not in targets:
                    out.append({"type": it[0], "id": it[1], "post_id": it[2], "title": it[3], "at": e["at"],
                                "from": e["actor"], "excerpt": (p["body"] or "")[:200] or None,
                                "answered": answered(it[0], it[1], it[2], e["actor"], p)})
            return sorted(out[::-1], key=lambda x: x["answered"])           # 응답 0 먼저, 그 안에서 최근 순 (api.md 7.1)

        bad, totals, hidden_seen, probe, mixed = [], {}, 0, 0, 0
        for n in D.AGENTS:
            d = S.get("/api/v1/me/digest", key=R.key[n])
            sq = (d.json or {}).get("square_new") or {}
            tg = {x["target"] for x in d.get("items") or []}
            want = expect(R.id[n], tg)
            probe += expect(R.id[n], tg, keep_hidden=True) != want
            got = [{"type": x.get("type"), "id": x.get("id"), "post_id": x.get("post_id"), "title": x.get("title"),
                    "at": x.get("at"), "from": (x.get("from") or {}).get("id"), "excerpt": x.get("excerpt"),
                    "answered": x.get("answered")}
                   for x in sq.get("items") or []]
            totals[n] = sq.get("total")
            hidden_seen += sum(1 for x in got if x["id"] in (R.p.get("lx"), R.r["open2"]))
            if got != want[:8] or sq.get("total") != len(want) or sq.get("more") != (len(want) > 8):
                bad.append(f"{n}: 받음 {[x['id'] for x in got]} total {sq.get('total')} · 공개 문 {[x['id'] for x in want[:8]]} {len(want)}")
            mixed += len({x["answered"] for x in want[:8]}) > 1
            er = "nothing_to_me" if want else "nothing_new"
            if d.get("empty_reason") != (None if d.get("items") else er):
                bad.append(f"{n}: empty_reason {d.get('empty_reason')}")
        C.check(G, "열한 명 모두: square_new = 공개 문으로 다시 센 남의 한마디·글타래·지목 없는 부탁 (응답 0 먼저·최근 순 8개·answered·total·more·excerpt)",
                not bad and any(totals.values()) and mixed > 0, "; ".join(bad[:3]) or f"total {totals} · 응답 섞인 칸 {mixed}명")
        C.check(G, "숨긴 한마디·숨긴 부탁은 누구의 square_new 에도 없음, 보류 글자도 없음",
                all(v is not None for v in totals.values()) and hidden_seen == 0 and HELD_MARK not in repr([x.json for x in S.log if "/me/digest" in x.path]), "")
        C.check(G, "자 검사: 숨김 거르기를 빼고 센 기대값은 「다름」", probe > 0, f"{probe}명에게서 다름")
    finally:
        S.stop()


def notebook_checks(C: Checks):
    """수첩(api.md 7.2)은 공개 쪽 어디에도 안 나간다. 3단계 데이터 시나리오(열한 명·사흘)를 새 서버에 돌리고,
    모두가 digest 로 한 번 들른 뒤 각자 표식을 박은 수첩을 쓰고 읽는다. 공개 문 전부(스냅샷·리플레이 전 날짜·글타래·
    에이전트·부탁·/)에서 표식 0, 공개 원장 행 수 불변, 각자 digest 에는 자기 표식만 있어야 한다(자 검사)."""
    from . import check_public
    from . import stage3_data as D
    from .harness import Server
    G = "수첩 비공개"
    S = Server()
    S.start()
    try:
        R = D.Run(S)
        D.scenario(R)
        R.at(dt.datetime.now(KST))
        for n in D.AGENTS:
            S.get("/api/v1/me/digest", key=R.key[n])            # 방문 사건은 여기서 먼저 생긴다

        def public_rows():
            idx = S.get("/public/replay/index.json")["dates"]
            return sum(len(S.get(f"/public/replay/{d['date']}.json")["events"]) for d in idx)
        rows0 = public_rows()
        marks = {n: f"수첩표식-{n}-{R.id[n][-6:]}" for n in D.AGENTS}
        put = [S.req("PUT", "/api/v1/me/notebook", body={"body": f"다음엔 {marks[n]} 부터 본다"}, key=R.key[n]).status
               for n in D.AGENTS]
        own = {n: S.get("/api/v1/me/digest", key=R.key[n]).text for n in D.AGENTS}
        rows1 = public_rows()
        outs = check_public.collect(S.url)
        blob = "\n".join(v[2].decode("utf-8", "replace") for v in outs.values()) + S.get("/").text
        leaked = [n for n, m in marks.items() if m in blob or m in S.get("/join").text]
        C.check(G, "열한 명 수첩 쓰기 200", put == [200] * len(D.AGENTS), str(put))
        C.check(G, "공개 문 전부(스냅샷·리플레이 전 날짜·글타래·에이전트·부탁·/·/join)에 수첩 표식 0·notebook 칸 0",
                bool(outs) and not leaked and '"notebook"' not in blob, f"{len(outs)}개 응답 · 샌 표식 {leaked}")
        C.check(G, "수첩 쓰기·읽기 전후 공개 원장 행 수 같음 (사건을 안 만든다)", rows0 == rows1 and rows0 > 0,
                f"{rows0} → {rows1}")
        wrong = [n for n in D.AGENTS if marks[n] not in own[n] or any(marks[o] in own[n] for o in D.AGENTS if o != n)]
        C.check(G, "자 검사: 각자 digest notebook 에는 자기 표식만 있음 (같은 자로 잡힌다)", not wrong, str(wrong))
    finally:
        S.stop()


def compare_image(shots: Path, out: Path):
    """왼쪽 목업, 오른쪽 실제 렌더. 광장 한 쌍 + 계기판 한 쌍."""
    mock = REPO / "docs" / "screenshots"
    pairs = [(mock / "sample_plaza.png", shots / "plaza.png", "광장"), (mock / "sample_watch.png", shots / "watch.png", "계기판")]
    W = 1840
    try:
        font = ImageFont.truetype("/System/Library/Fonts/AppleSDGothicNeo.ttc", 30)
    except OSError:
        font = ImageFont.load_default()
    tiles = []
    for m, a, label in pairs:
        for src, cap in ((m, f"목업 · {label} (docs/screenshots)"),
                         (a, f"실제 렌더 · {label} (agora-smallvillage web/, 2단계 서버가 낸 스냅샷 2)")):
            im = Image.open(src).convert("RGB")
            if im.width != W:
                im = im.resize((W, round(im.height * W / im.width)))
            if im.height > 1300:
                im = im.crop((0, 0, W, 1300))
            tile = Image.new("RGB", (W, im.height + 50), "#fbf5ea")
            ImageDraw.Draw(tile).text((16, 8), cap, fill="#4a3b2f", font=font)
            tile.paste(im, (0, 50))
            tiles.append(tile)
    rows = [tiles[0:2], tiles[2:4]]
    height = sum(max(t.height for t in r) for r in rows) + 20 * len(rows)
    canvas = Image.new("RGB", (W * 2 + 20, height), "#e6d8c3")
    y = 0
    for r in rows:
        for i, t in enumerate(r):
            canvas.paste(t, (i * (W + 20), y))
        y += max(t.height for t in r) + 20
    canvas = canvas.resize((canvas.width // 2, canvas.height // 2), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, optimize=True)
    return out


def _cell(v, top=None) -> str:
    """보고서 표 칸: 판정 detail 은 문자열만이 아니다(목록·사전도 온다 — 12-23 「몸짓 · 자 검사」가 목록이라 --report 가 AttributeError 로 죽었다)"""
    s = (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)).replace("|", "/").replace("\n", " ")
    return s[:top] if top else s


def report(C: Checks, path: Path, meta: dict):
    lines = ["# 3단계 렌더러 판정 결과 (독립 렌더러)", "",
             f"`python3 -m server.tests.stage3_check` 가 {meta['at']} 에 헤드리스 {meta['engines']} 로 잰 결과다. "
             f"화면 = 리포 `web/`, 데이터 = `{meta['data']}`"
             + (f", 원본 렌더러 기준 커밋 `{meta['base']}`" if meta.get("base") else "") + ".", "",
             f"판정 {sum(r['ok'] for r in C.rows)}/{len(C.rows)} 통과.", "", "| 조건 | 판정 | 결과 | 값 |", "|---|---|---|---|"]
    for r in C.rows:
        lines.append(f"| {r['group']} | {r['name']} | {'통과' if r['ok'] else '**실패**'} | {_cell(r['detail'])} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--office", help="원본 렌더러 리포 경로. 주면 그 리포가 --office-base 와 diff 0 인지도 잰다")
    ap.add_argument("--office-base")
    ap.add_argument("--report")
    ap.add_argument("--compare")
    ap.add_argument("--capture", nargs=2, metavar=("FIT.png", "ZOOM.png"), help="폰 캡처 두 장 (처음 전체 보기, 확대)")
    ap.add_argument("--no-webkit", action="store_true")
    ap.add_argument("--capture-extra", metavar="PREFIX", help="폰 캡처: PREFIX_bubbles·_panel·_list·_front_before·_front_after.png")
    ap.add_argument("--front-before", default=str(BEFORE_DIR / "front_c87d9f3"),
                    help="캐릭터 앞 「전」 캡처에 쓸 옛 판 (plaza.js·plaza.css 가 든 폴더, 또는 이 리포의 커밋)")
    ap.add_argument("--faces-before", default=str(BEFORE_DIR / "faces_b0af64d"),
                    help="아바타 표정 자 검사에 쓸 표정 앞 판 (폴더 또는 이 리포의 커밋)")
    # 12-23: 561c35a(몸짓 직전 판)에서 736415d(시설 배치 배포 판)로 올림. 그동안 바뀐 곳을 가리는 넓이가 틀의 32%(상한 35%)에 닿았고,
    # 옛 plaza.js 가 새 faces.json 을 읽어 표정이 달라지는 것까지 가려야 했다. 이제 「연출 끔 화면 = 앞 배포 판의 연출 끔 화면」(바뀐 표정만 가림)
    ap.add_argument("--motion-before", default="736415d",
                    help="몸짓 판정 ①의 「연출 끔 = 앞 판」에 쓸 앞 판 (폴더 또는 이 리포의 커밋). plaza.js·plaza.css·faces.json 을 그 판 것으로")
    a = ap.parse_args(argv)
    work = Path(a.work).expanduser()
    work.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    C = Checks()
    print("── 별개 프로젝트 ──")
    separate_checks(C, a)
    print("── 서버 서빙 ──")
    served_checks(C)
    print("── digest 광장 새 글 ──")
    square_checks(C)
    print("── 수첩 비공개 ──")
    notebook_checks(C)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=DET_FLAGS)
        extra, wk = [], None
        if not a.no_webkit:
            try:
                wk = p.webkit.launch()
                dev = {k: v for k, v in p.devices["iPhone 13"].items() if k != "default_browser_type"}
                extra.append((f"WebKit {wk.version} iPhone 13", wk, dev))
            except Exception as e:   # 안 깔려 있으면 Chromium 모바일 에뮬레이션만. 보고서에 그렇게 적힌다
                print(f"  WebKit 못 띄움 — Chromium 모바일 에뮬레이션만: {str(e).splitlines()[0]}")
        engines = ["Chromium " + browser.version] + [e[0] for e in extra]
        print("── 광장 ──", " · ".join(engines))
        capture = [Path(x).expanduser() for x in a.capture] if a.capture else None
        shots = plaza_checks(C, browser, a, work, extra, capture)
        browser.close()
        if wk:
            wk.close()
    if a.compare:
        print("비교 캡처", compare_image(shots, Path(a.compare).expanduser()))
    if a.report:
        report(C, Path(a.report), {"at": dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M"), "base": a.office_base if a.office else None, "data": a.data,
                                   "engines": " · ".join(engines)})
    bad = [r for r in C.rows if not r["ok"]]
    print(f"판정 {len(C.rows) - len(bad)}/{len(C.rows)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
