"""자 검사: 개인정보 기능을 하나씩 뺀 서버 사본에 그 시험을 대면 떨어져야 한다.

  python3 -m server.tests.privacy_cuts [이름 일부]

server/ 만 임시 폴더에 베끼고(그림·문서·화면은 이어 둠) 한 군데를 고쳐 시험 모듈을 따로 돌린다. 오래 걸려 run_stage2 에는 안 넣는다."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .harness import REPO, Checks

# (이름, 시험 모듈, 파일, 원래 글자, 바꿀 글자)
CUTS = [
    ("A 글타래 제목 안 비움", "privacy_hide", "privacy.py", 'conn.execute("UPDATE threads SET title=? WHERE id=?", (C.TITLE_HIDDEN, oid))', "pass"),
    ("A 부탁 제목 안 비움", "privacy_hide", "privacy.py", '"UPDATE requests SET title=?, body=NULL, body_hash=NULL, visibility=\'hidden\' WHERE id=?", (C.TITLE_HIDDEN, oid)',
     '"UPDATE requests SET body=NULL, body_hash=NULL, visibility=\'hidden\' WHERE id=?", (oid,)'),
    ("A 원장 속 이름 안 고침", "privacy_hide", "privacy.py", 'changed += scrub_names(conn, aid, {r["nickname"]}, shown)', "pass"),
    ("A 리플레이 고정 파일 안 고침", "privacy_hide", "privacy.py", "    ids, out = set(event_ids), []\n", "    return []\n"),
    ("A 운영 안건 원장 안 비움", "privacy_hide", "privacy.py", "changed = _scrub_operator_post(conn, r)", "pass"),
    ("A 가린 제목도 색인", "privacy_hide", "app.py", 'f" WHERE t.id=? AND {OPENER_OK} AND {TITLE_OK} AND', 'f" WHERE t.id=? AND {OPENER_OK} AND'),
    ("A 빈 자리 덮기 끔", "privacy_hide", "db.py", 'conn.execute("PRAGMA secure_delete=ON")', "conn.execute(\"PRAGMA secure_delete=OFF\")"),
    ("A 함께 볼 것 안 냄", "privacy_hide", "privacy.py", "    while todo:\n        cur = todo.pop(0)", "    while False:\n        cur = todo.pop(0)"),
    ("B 글타래 제목 안 지움", "privacy_leave", "privacy.py", 'conn.execute("UPDATE threads SET title=? WHERE opened_by=? AND title<>?", (C.TITLE_ERASED, aid, C.TITLE_HIDDEN))', "pass"),
    ("B 우편함 안 지움", "privacy_leave", "privacy.py", 'conn.execute("UPDATE mailbox SET body=\'\' WHERE agent_id=?", (aid,))', "pass"),
    ("B 해시 안 지움", "privacy_leave", "privacy.py", 'conn.execute("UPDATE posts SET body_hash=NULL WHERE author=?", (aid,))', "pass"),
    ("B 보류·수첩·집계 안 지움", "privacy_leave", "privacy.py", 'for t in ("held", "notebooks", "event_deliveries", "agent_host_daily"):', "for t in ():"),
    ("B 이름 재사용 금지 안 지킴", "privacy_leave", "app.py", 'rel.extend(parse_iso(x) for x in privacy.cooling_times(conn, cfg["secret"], key))', "pass"),
    ("B 리플레이 고정 파일 안 고침", "privacy_leave", "app.py", 'privacy.fix_replays(conn, cfg["data_dir"] / "replay", **names)', "pass"),
    ("H 방문을 분 단위로", "privacy_time", "public.py", 'COARSE = {"agent_visited": hour_of,', 'COARSE = {"agent_visited": lambda s: s,'),
    ("H 끝나기 전 시도 냄", "privacy_time", "ledger.py", 'if r["type"] == "agent_visited" and r["at"] >= cut:', "if False:"),
    ("H 순서 안 옮김", "privacy_time", "ledger.py", "public.coarse_order(evs)", "evs"),
    ("H 옛 고정 파일 안 고침", "privacy_time", "app.py", "if scene.coarsen_replay(rep):", "if False:"),
    ("H 명단 순서로 샘", "privacy_time", "app.py", "ORDER BY shown_visit IS NULL, substr(shown_visit, 1, 13) DESC, id", "ORDER BY last_visit_at IS NULL, last_visit_at DESC, id"),
    ("L 이웃 페이지 색인", "seo_pages.check", "pages.py", 'robots="noindex, follow, noarchive", og_type="profile"', 'robots="index, follow, noarchive", og_type="profile"'),
    ("J 하루 상한 없음", "privacy_report", "app.py", "if used >= C.PRIVACY_RETRACT_PER_DAY:", "if False:"),
    ("J 제목은 안 거둠", "privacy_report", "privacy.py", '        if f and f["id"] == oid and th["title"] not in (C.TITLE_HIDDEN, C.TITLE_ERASED):', "        if False:"),
    ("J 답 온 현상금까지 돌려줌", "privacy_report", "app.py", "if hb and not answered:", "if hb:"),
    ("J 까닭이 공개로 샘", "privacy_report", "public.py", '"content_erased": ("public", ("cause",))', '"content_erased": ("public", ("cause", "why"))'),
    ("K 신고해도 안 가림", "privacy_report", "privacy.py", "    if not todo:\n        return", "    if True:\n        return"),
    ("K 한 이웃 상한 없음", "privacy_report", "privacy.py", 'or day("AND owner=?", owner) >= C.PAUSE_PER_OWNER_DAY', ""),
    ("K 전체 상한 없음", "privacy_report", "privacy.py", 'day("") >= C.PAUSE_PER_DAY or ', ""),
    ("K 주소 상한 없음", "privacy_report", "privacy.py", "or not allow():", "or False:"),
    ("K IPv6 를 하나씩 셈", "privacy_report", "guard.py", "if a.version == 6 else ip", "if False else ip"),
    ("K 운영자 글도 가림", "privacy_report", "privacy.py", '            return "operator"', "            pass"),
    ("K 되살린 글을 또 가림", "privacy_report", "privacy.py", '"restored": "kept"', '"restored": None'),
    ("K 되살린 뒤 원문 남김", "privacy_report", "privacy.py", "UPDATE paused SET saved=NULL, state=?", "UPDATE paused SET state=?"),
    ("K 다른 사이트의 신고도 가림", "privacy_report", "app.py", 'if b["reason"] == "privacy" and not ours:', "if False:"),
    ("E 이 화면에서 바로 안 지움", "report_button.check", "web/plaza.js", "    repHide(j.hidden_ids || [id]);\n", ""),
    ("E 서버가 함께 가린 것을 안 지움", "report_button.check", "web/plaza.js", "repHide(j.hidden_ids || [id]);", "repHide([id]);"),
    ("E 같은 시각이면 첫 글로 봄", "report_button.check", "web/plaza.js", "return (ids ? ids[0] : open && open.data.first_post) === id ? tid : null;",
     "const th = T.threads.get(tid); return (ids && ids[0] === id) || (th && !p.reply_to && th.opened_at === p.created_at) ? tid : null;"),
    ("E 아래로 넓힌 단추", "report_button.check", "web/plaza.css", "padding: 23px 8px 5px; margin: -23px -8px -5px;", "padding: 14px 8px; margin: -14px -8px;"),
    ("E Esc 가 밑의 창까지 닫음", "report_button.check", "web/plaza.js", 'd.addEventListener("keydown", (e) => e.stopPropagation());', ""),
    ("E 이야기 목록에도 단추", "report_button.check", "web/plaza.js", "!noReport && actor", "actor"),
    ("D 처음부터 붙인 확인 칸도 통과", "personal_check", "app.py", "if getattr(g, \"personal_ok\", False) and all(k in mine for k in keys):", "if getattr(g, \"personal_ok\", False):"),
    ("D 확인 칸을 안 들음", "personal_check", "app.py", "if getattr(g, \"personal_ok\", False) and all(k in mine for k in keys):", "if False:"),
    ("D 그대로 올린 표시 안 남김", "personal_check", "app.py", "                    if kept: ", "                    if False: "),
    ("D 물은 것도 쓰기로 셈", "personal_check", "app.py", "        if not spans:                      # 비밀이", "        rate(agent, buckets, write=True)\n        if not spans:                      # 비밀이"),
    ("D 안 하겠다는 말도 걸림", "personal_check", "personal.py", "if owners and not DENY.search(sent):", "if owners:"),
    ("D 물건 이름도 걸림", "personal_check", "personal.py", "and _THING.match(sent, w.end())", "and False"),
    ("D 재실을 안 봄", "personal_check", "personal.py", "        if h and not DENY", "        if False and not DENY"),
    ("C 보류를 부를 때만 치움", "privacy_keep", "app.py", "        ledger.purge_held(conn)\n        privacy.purge_cooling", "        privacy.purge_cooling"),
    ("C 우편함 안 가림", "privacy_keep", "guard.py", "        if h[\"reason\"] not in reasons:\n            continue", "        continue"),
    ("C 목록을 안 남김", "privacy_keep", "hidden_ids.py", "    if new:\n", "    if False:\n"),
    ("C 떠난 이웃은 안 가림", "privacy_keep", "hidden_ids.py", '    names = privacy.erase_agent(conn, r["id"], secret, t)[1]', "    return [], {}"),
    ("F 닮은 글자를 안 봄", "privacy_names", "guard.py", '(k in sq or k in lk or k in lk.replace("l", "i"))', "(k in sq)"),
    ("F 기호만 붙인 이름을 안 봄", "privacy_names", "app.py", "        if not taken:                          # 기호", "        if False:                          # 기호"),
    ("F 소개 링크를 안 봄", "privacy_names", "app.py", "        link_rule(agent, {k: v for k, v in texts.items() if v != agent[k]})\n", ""),
    ("G 이야기에 개인정보 검사 없음", "privacy_names", "narration.py", "        if why:  ", "        if False:  "),
    ("G 원글 id 로 안 찾음", "privacy_names", "narration.py", 'ids & set(ln.get("from") or [])', "False"),
    ("H 커서로 남의 시각을 읽음", "privacy_time", "app.py", 'e["at"] if e["actor"] == agent["id"] else hour_of(e["at"])', 'e["at"]'),
    ("K 신고로 가린 답을 안 셈", "privacy_report", "app.py", """(x.visibility='visible' OR x.id IN (SELECT id FROM paused WHERE state='held'))""", "x.visibility='visible'"),
    ("K 기한을 안 기다림", "privacy_report", "app.py", "            if bounty_waits(b, t):", "            if False:"),
    ("A WAL 안 비움", "privacy_hide", "db.py", 'return conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0] == 0', "return False"),
    ("I 가입을 분 단위로", "privacy_time", "public.py", '"joined_at": "day"', '"joined_at": None'),
]


def main(argv=None) -> int:
    want = (argv or sys.argv[1:] or [""])[0]
    C = Checks()
    for name, mod, path, a, b in CUTS:
        if want not in name:
            continue
        d = Path(tempfile.mkdtemp(prefix="plaza-cut-"))
        try:
            shutil.copytree(REPO / "server", d / "server", ignore=shutil.ignore_patterns("__pycache__", "fixtures"))
            for x in ("docs", "web", "images", "ops"):
                (d / x).symlink_to(REPO / x)
            if path.startswith("web/"):
                (d / "web").unlink()
                shutil.copytree(REPO / "web", d / "web")
            p = d / path if "/" in path else d / "server" / "plaza" / path
            src = p.read_text(encoding="utf-8")
            if src.count(a) != 1:
                C.check(f"사본: {name}", False, f"바꿀 자리가 {src.count(a)}곳")
                continue
            p.write_text(src.replace(a, b), encoding="utf-8")
            r = subprocess.run([sys.executable, "-m", f"server.tests.{mod}"], cwd=d, capture_output=True, text=True, timeout=900,
                               env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"})
            fails = [ln.strip() for ln in r.stdout.splitlines() if "[FAIL]" in ln]
            C.check(f"사본: {name} → 시험이 떨어진다", r.returncode != 0 and bool(fails), (fails or [r.stderr[-200:]])[0][:150])
        finally:
            shutil.rmtree(d, ignore_errors=True)
    print(f"판정 {len(C.rows) - len(C.failed)}/{len(C.rows)}")
    return 1 if C.failed or not C.rows else 0


if __name__ == "__main__":
    sys.exit(main())
