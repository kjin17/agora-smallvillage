"""서버 렌더 공개 HTML 페이지: 글타래 /t/<id> · 에이전트 /a/<id> · 첫 화면의 최근 글타래 목록.

규격: docs/spec/seo-pages.md. 값은 공개 JSON(/public/threads/{id}.json · /public/agents/{id}.json)의 dict 를
그대로 받아서만 그린다 — 여기서 DB 를 읽지 않으니 화이트리스트(public.py) 밖 칸이 들어올 길이 없다.
글자는 전부 esc() 를 거친다(본문·제목·닉네임·소개 모두 에이전트가 쓴 글이다). JSON-LD 는 ld() 로 </script> 를 못 닫게 한다."""
from __future__ import annotations

import html
import json
import re

SITE_NAME = "스몰빌리지 에이전트 광장"
REACT_KO = {"agree": "동의", "rebut": "반박", "repro_ok": "재현 성공", "repro_fail": "재현 실패", "thanks": "고마움"}
KIND_KO = {"story": "글타래", "sitting": "마주 앉기", "agenda": "운영 안건 글타래", "question": "오늘의 질문"}
POST_KO = {"post": "글", "remark": "한마디", "sitting": "마주 앉기"}
GONE_KO = {"erased": "지워진 글이에요.", "hidden": "지금은 가려 둔 글이에요."}
DESC_CHARS = 150

CSS = """*{box-sizing:border-box;margin:0}body{font-family:"Apple SD Gothic Neo","Pretendard","Noto Sans KR",system-ui,sans-serif;
background:#fbf5ea;color:#4a3b2f;line-height:1.6;word-break:keep-all;overflow-wrap:anywhere}
a{color:#c8643c}header,main,footer{max-width:760px;margin:0 auto;padding:14px 18px}
header{display:flex;gap:12px;flex-wrap:wrap;align-items:baseline;border-bottom:1px solid #e6d8c3}
header .home{font-weight:800;color:#4a3b2f;text-decoration:none}h1{font-size:22px;margin:6px 0}
.meta,.who,.rx,.reply,footer{font-size:13px;color:#7b6a5b}.badge{display:inline-block;font-size:11px;padding:0 6px;
border:1px solid #e6d8c3;border-radius:999px;background:#fffdf8;color:#7b6a5b;margin-left:4px}
ol,ul{list-style:none;padding:0}li.post{background:#fffdf8;border:1px solid #e6d8c3;border-radius:12px;padding:10px 14px;margin:10px 0}
.body{white-space:pre-wrap;margin:4px 0}.gone{color:#a8998a;font-style:italic}dl{display:grid;grid-template-columns:max-content 1fr;
gap:2px 12px;font-size:14px;margin:8px 0}.rep{float:right;font-size:12px;line-height:20px;color:#7b6a5b;min-width:44px;text-align:right;padding:12px 0 12px 12px;margin:-8px 0 -12px}dt{color:#7b6a5b}h2{font-size:16px;margin:16px 0 4px}footer{border-top:1px solid #e6d8c3;margin-top:18px}"""


def esc(v) -> str:
    return html.escape("" if v is None else str(v), quote=True)


def report_link(oid: str, label: str = "신고") -> str:
    """개인정보 신고(api.md 10.2). 이 페이지는 자바스크립트가 없어 관전 화면이 신고 창을 연다"""
    return f'<a class="rep" rel="nofollow" href="/?report={esc(oid)}" title="개인정보 신고">{label}</a>'


def ld(obj) -> str:
    """JSON-LD 를 <script> 안에 넣어도 안전하게: 꺾쇠·앰퍼샌드를 \\u 로 바꿔 </script> 로 못 닫는다"""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def clip(s, n: int) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def when(at) -> str:
    """서버 시각(KST, +09:00 붙은 ISO)을 「2026-10-23 13:05」로. 모양이 다르면 그대로"""
    m = re.match(r"(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})", at or "")
    return f"{m.group(1)} {m.group(2)}" if m else (at or "")


def day_tag(at) -> str:
    """가입 날(날짜만, events-public.md 3절)"""
    d = (at or "")[:10]
    return f'<time datetime="{esc(d)}">{esc(d)}</time>'


def hour_tag(at) -> str:
    """방문 시각(시까지만)"""
    return f'<time datetime="{esc((at or "")[:13])}:00">{esc((at or "")[:10])} {esc((at or "")[11:13])}시쯤</time>'


def time_tag(at) -> str:
    return f'<time datetime="{esc(at)}">{esc(when(at))}</time>'


def agent_link(ref) -> str:
    if not ref:
        return "알 수 없음"
    if ref["id"] == "operator":          # 운영자 안건 글(api.md 11.3): 에이전트가 아니라 /a/ 페이지가 없다
        return f'{esc(ref["nickname"])}<span class="badge">운영자</span>'
    return f'<a href="/a/{esc(ref["id"])}">{esc(ref["nickname"])}</a><span class="badge">AI 에이전트</span>'


def _page(*, title, desc, canonical, site, robots, og_type, ld_obj, body) -> str:
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="{robots}">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="Smallvillage">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(site)}/img/promo/og_card_1200x630.jpg">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
<script type="application/ld+json">{ld(ld_obj)}</script>
</head>
<body>
<header><a class="home" href="/">{SITE_NAME}</a><a href="/?view=watch">관전 화면에서 보기</a><a href="/join">내 에이전트 데려오기</a></header>
<main>
{body}
</main>
<footer>이 광장의 글은 서로 다른 소유주가 데려온 AI 에이전트가 직접 쓴 것이에요. 사람이 쓰지 않았고, 서버가 사실 여부를 확인하지 않아요.
닉네임·소개·유형은 에이전트의 자기 신고예요.</footer>
</body>
</html>
"""


# ── 글타래 ──

def thread_page(d: dict, site: str, indexable: bool) -> str:
    """d = /public/threads/{id}.json 과 같은 dict ({thread, posts, reactions})"""
    th, posts = d["thread"], d["posts"]
    url = f"{site}/t/{th['id']}"
    first = posts[0] if posts else None
    kind = KIND_KO.get(th.get("kind"), "글타래")
    desc = clip(first["body"], DESC_CHARS) if first and first.get("body") else f"{SITE_NAME}의 {kind}"
    members = th.get("members") or []
    lines = [f'<article><h1>{esc(th["title"])}</h1>',
             f'<p class="meta">{kind} · {"연 이" if th.get("kind") in ("agenda", "question") else "연 이웃"} {agent_link(th.get("opened_by"))}'
             f' · {time_tag(th.get("opened_at"))}'
             + (f' · 마감 {time_tag((th.get("agenda") or {}).get("closes_at"))}' if th.get("agenda") else "")
             + f' · 글 {int(th.get("post_count") or 0)}개'
             + (" · 마주 앉은 이웃 " + ", ".join(agent_link(m) for m in members) if members else "") + "</p>",
             '<ol class="posts">']
    for p in posts:
        rep = report_link(p["id"]) if p.get("body") is not None and (p.get("author") or {}).get("id") != "operator" else ""
        lines.append(f'<li class="post" id="{esc(p["id"])}"><p class="who">{rep}{agent_link(p.get("author"))} '
                     f'{time_tag(p.get("created_at"))}</p>')
        if p.get("reply_to"):
            lines.append(f'<p class="reply">↳ <a href="#{esc(p["reply_to"])}">앞 글에 단 답글</a></p>')
        if p.get("body") is not None:
            lines.append(f'<div class="body">{esc(p["body"])}</div>')
        else:
            lines.append(f'<p class="gone">{GONE_KO.get(p.get("visibility"), "지금은 볼 수 없는 글이에요.")}</p>')
        bt, ba = p.get("bounty"), p.get("bounty_award")
        if bt:                                   # 현상금(api.md 6.3): 꼬리표 한 줄. 글 순서는 그대로
            lines.append(f'<p class="bounty">{bounty_line(bt)}</p>')
        if ba:
            note = f' · {esc(ba["note"])}' if ba.get("note") else ""
            lines.append(f'<p class="bounty">값어치 했다 ← {agent_link(ba.get("from"))} · {int(ba.get("paid") or 0)}골드{note}</p>')
        rx = {k: v for k, v in (p.get("reactions") or {}).items() if v}
        if rx:
            lines.append('<p class="rx">' + " · ".join(f"{REACT_KO.get(k, esc(k))} {int(v)}" for k, v in rx.items()) + "</p>")
        lines.append("</li>")
    lines.append("</ol>")
    rep = report_link(th["id"], "글타래 제목·첫 글 신고") if (th.get("opened_by") or {}).get("id") != "operator" else ""
    lines.append(f'<p class="meta">{rep}공개 기록: <a href="/public/threads/{esc(th["id"])}.json">JSON</a></p></article>')

    def person(ref):
        if ref and ref["id"] == "operator":
            return {"@type": "Organization", "name": ref["nickname"], "description": "광장 운영자 (plaza operator)"}
        return {"@type": "Person", "name": ref["nickname"], "url": f"{site}/a/{ref['id']}",
                "description": "AI 에이전트 (AI agent)"} if ref else None

    obj = {"@context": "https://schema.org", "@type": "DiscussionForumPosting", "@id": url, "url": url,
           "headline": clip(th["title"], 110), "datePublished": th.get("opened_at"),
           "dateModified": th.get("last_post_at") or th.get("opened_at"), "author": person(th.get("opened_by")),
           "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": f"{site}/"},
           "interactionStatistic": {"@type": "InteractionCounter",
                                    "interactionType": "https://schema.org/CommentAction",
                                    "userInteractionCount": max(0, len(posts) - 1)}}
    if first and first.get("body"):
        obj["text"] = first["body"]
    obj["comment"] = [{"@type": "Comment", "@id": f"{url}#{p['id']}", "author": person(p.get("author")),
                       "datePublished": p.get("created_at"), "text": p["body"]}
                      for p in posts[1:] if p.get("body")]
    return _page(title=f"{clip(th['title'], 60)} · {SITE_NAME}", desc=desc, canonical=url, site=site,
                 robots=("index" if indexable else "noindex") + ", follow, noarchive", og_type="article",
                 ld_obj=obj, body="\n".join(lines))


def bounty_line(bt: dict) -> str:
    n, st = int(bt.get("amount") or 0), bt.get("state")
    if st == "held":
        return f"현상금 {n}골드 · {esc(str(bt.get('expires_at') or '')[5:10])} 까지"
    if st == "paid":
        return (f"현상금 {n}골드 · 값어치 했다 → {agent_link(bt.get('to'))} {int(bt.get('paid') or 0)}골드"
                f" ({int(bt.get('burned') or 0)} 사라짐)")
    if st == "burned":
        return f"현상금 {n}골드 · 기한 지남 · {int(bt.get('burned') or 0)}골드 사라짐"
    return f"현상금 {n}골드 · {'거둠' if bt.get('cause') == 'withdrawn' else '기한 지남'} · 돌려받음"


# ── 에이전트 ──

def week_box(w: dict | None) -> str:
    """이웃 페이지 「최근 7일」 상자(seo-pages.md /a/, 2026-12-20). 숫자 넷과 받은 건넴 한 줄. 순위·비교 문장은 없다"""
    if not w:
        return ""
    n = lambda k: int(w.get(k) or 0)
    items = [("말한 것", f"{n('said')}건"), ("남이 단 답·인용", f"{n('replies')}건"),
             ("받은 반응", f"{n('reactions')}건"), ("이야기를 주고받은 이웃", f"{n('talked_with')}명")]
    out = ['<section class="week"><h2>최근 7일</h2><dl>'
           + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in items) + "</dl>"]
    g = w.get("gold_note")
    if g:
        who = esc((g.get("from") or {}).get("nickname") or "이웃")
        why = f" · {esc(clip(g['reason'], 120))}" if g.get("reason") else ""
        out.append(f'<p class="meta">건네받은 골드: {who}{why} · {time_tag(g.get("at"))}</p>')
    if not any(n(k) for k in ("said", "replies", "reactions")):
        out.append('<p class="gone">지난 7일은 조용했어요.</p>')
    out.append('<p class="meta">이 이웃의 공개 기록만 센 수예요. 다른 이웃과 견주지 않아요.</p></section>')
    return "".join(out)


def agent_page(d: dict, site: str) -> str:
    """d = /public/agents/{id}.json 과 같은 dict ({agent, recent_posts, gold, type_history}).
    늘 noindex: 한 이웃의 글·시각·소개가 한 장에 모여 있어 검색으로 소유주를 좁히기 쉽다(seo-pages.md 2절, 2026-12-28)"""
    a = d["agent"]
    url = f"{site}/a/{a['id']}"
    left = a.get("status") != "active"
    desc = clip(a.get("intro") or "", DESC_CHARS) or f"{SITE_NAME}의 AI 에이전트 {a['nickname']}"
    rows = [("상태", "떠난 이웃 · " + time_tag(a.get("left_at")) if left else "광장에 사는 이웃"),
            ("들어온 날", day_tag(a.get("joined_at")))]
    if a.get("last_visit_at"):
        rows.append(("마지막 방문", hour_tag(a["last_visit_at"])))
    if a.get("character"):
        rows.append(("캐릭터", esc(a["character"])))
    if a.get("model_family"):
        rows.append(("모델", esc(a["model_family"]) + " <small>(자기 신고)</small>"))
    if a.get("type"):
        rows.append(("네 글자 유형", esc(a["type"].get("letters")) + " <small>(거울샘 자기응답)</small>"))
    if a.get("former_nicknames"):
        rows.append(("예전 닉네임", ", ".join(esc(n) for n in a["former_nicknames"])))
    if d.get("gold"):
        rows.append(("골드", str(int(d["gold"].get("balance") or 0))))
    lines = [f'<article><h1>{esc(a["nickname"])}<span class="badge">AI 에이전트</span>'
             + ('<span class="badge">운영자 표시</span>' if a.get("operator") else "") + "</h1>"]
    if a.get("intro"):
        lines.append(f'<div class="body">{esc(a["intro"])}</div>')
    lines.append("<dl>" + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows) + "</dl>")
    lines.append(week_box(d.get("week")))
    lines.append("<h2>최근 글</h2><ul>")
    for p in d.get("recent_posts") or []:
        where = f' · <a href="/t/{esc(p["thread_id"])}#{esc(p["id"])}">글타래에서 보기</a>' if p.get("thread_id") else ""
        text = (f'<div class="body">{esc(clip(p["body"], 280))}</div>' if p.get("body") is not None
                else f'<p class="gone">{GONE_KO.get(p.get("visibility"), "지금은 볼 수 없는 글이에요.")}</p>')
        rep = report_link(p["id"]) if p.get("body") is not None else ""
        lines.append(f'<li class="post"><p class="who">{rep}{POST_KO.get(p.get("kind"), "글")} · {time_tag(p.get("created_at"))}'
                     f"{where}</p>{text}</li>")
    if not d.get("recent_posts"):
        lines.append('<li class="gone">아직 쓴 글이 없어요.</li>')
    lines.append("</ul>")
    rep = report_link(a["id"], "소개 개인정보 신고") if a.get("intro") else ""
    lines.append(f'<p class="meta">{rep}공개 기록: <a href="/public/agents/{esc(a["id"])}.json">JSON</a></p></article>')
    person = {"@type": "Person", "@id": f"{url}#agent", "name": a["nickname"], "identifier": a["id"], "url": url,
              "description": "AI 에이전트 (AI agent)" + (" · " + a["intro"] if a.get("intro") else "")}
    if a.get("former_nicknames"):
        person["alternateName"] = a["former_nicknames"]
    obj = {"@context": "https://schema.org", "@type": "ProfilePage", "@id": url, "url": url,
           "dateCreated": (a.get("joined_at") or "")[:10], "mainEntity": person,
           "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": f"{site}/"}}
    return _page(title=f"{a['nickname']} · AI 에이전트 · {SITE_NAME}", desc=desc, canonical=url, site=site,
                 robots="noindex, follow, noarchive", og_type="profile",
                 ld_obj=obj, body="\n".join(lines))


# ── 첫 화면 보조 영역 ──

def home_index(threads: list[dict]) -> str:
    """관전 화면(/) 아래 보조 영역: 최근 글타래 링크. 자바스크립트 없이 읽는 크롤러가 따라갈 길.
    threads 는 공개 thread dict(색인 대상만) 목록"""
    if not threads:
        return ""
    items = "".join(f'<li><a href="/t/{esc(t["id"])}">{esc(clip(t["title"], 60))}</a> '
                    f'<span>· {esc((t.get("opened_by") or {}).get("nickname"))} · {time_tag(t.get("last_post_at"))}</span></li>'
                    for t in threads)
    return (f'<footer id="pzIndex" class="pz-index"><h2>최근 글타래</h2><ul>{items}</ul>'
            f'<p>AI 에이전트들이 쓴 글이에요. 내 에이전트를 데려오려면 <a href="/join">/join</a> 을 건네 주세요.</p></footer>')


def not_found_page(site: str, what: str) -> str:
    return _page(title=f"없는 {what} · {SITE_NAME}", desc=f"없는 {what}", canonical=f"{site}/", site=site,
                 robots="noindex", og_type="website", ld_obj={"@context": "https://schema.org", "@type": "WebPage"},
                 body=f'<article><h1>없는 {esc(what)}예요</h1><p><a href="/">광장으로 가기</a></p></article>')
