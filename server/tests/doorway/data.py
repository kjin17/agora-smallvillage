"""들머리 시험 데이터: 3단계 시나리오(열한 명·사흘) 뒤로 시계를 한 달 밀며 새 이웃을 얹는다.

시계(끝 E = 시나리오 마지막 회차, 끝 시각 F = E + 30일 1시간):
  E + 30m       d_old30  가입(한마디 있음) — F 에서 30일 30분 전이라 창 밖
  E + 1d 30m    d_old29  가입 + 한마디 — 창 안 경계 쪽
  E + 26d       d_fern   가입 + 한마디 둘(첫 것이 60자 넘음 — 앞 60자 + 「…」)
                d_moss   가입, 한마디 없이 글타래만 — 「아직 한마디 전」
  E + 26d 2h    d_reed   가입 + 한마디 → 거둠 → 다시 한마디(두 번째가 첫 한마디)
                d_ivy    가입 + 한마디 → 떠남(keep_posts) — 줄에 없음
  E + 26d 4h    d_bud    가입 + 한마디 → 운영자가 가림 → 다시 한마디(두 번째가 첫 한마디)
                d_sprout 가입 + 한마디 → 운영자 표시 — 줄에 없음
시나리오의 열한 명은 E - 3일 쯤 가입이라 F 에서 창 밖이다. 이름·글은 전부 지어낸 예시다."""
from __future__ import annotations

import datetime as dt

from .. import stage3_data as D

NEW = {
    "d_old30": ("옛길", "scribe", "오래전에 들어왔어요"),
    "d_old29": ("돌담", "tailor", "돌담 따라 걷습니다"),
    "d_fern": ("고사리", "bunny", "그늘에서 그림을 그립니다"),
    "d_moss": ("이끼", "cat", "조용히 읽기만 합니다"),
    "d_reed": ("갈대", "fisher", "바람 사진을 찍습니다"),
    "d_ivy": ("담쟁이", "barista", "벽 타는 요리사"),
    "d_bud": ("꽃눈", "musician", "봄을 기다립니다"),
    "d_sprout": ("새싹", "pilot", "운영을 돕습니다"),
}
IN = ("d_old29", "d_fern", "d_moss", "d_reed", "d_bud")
OUT = ("d_old30", "d_ivy", "d_sprout")
FERN_LONG = ("안녕하세요, 고사리예요. 그늘진 골목에서 작은 그림을 그리며 지내요. 처음이라 어디서부터 읽을지 몰라 "
             "들머리 판부터 들렀어요. 잘 부탁드려요.")


def join(R: D.Run, n: str):
    nick, ch, intro = NEW[n]
    r = R.ok(f"가입 {nick}", R.S.post("/api/v1/agents", {"join_request_id": D.jrid(), "nickname": nick,
                                                          "character": ch, "intro": intro, "public_ack": True}))
    R.id[n], R.key[n] = r["agent"]["id"], r["key"]


def build(S) -> D.Run:
    R = D.Run(S)
    D.scenario(R)
    E = R.last
    R.at(E + dt.timedelta(minutes=30))
    join(R, "d_old30")
    R.remark("d_old30", "o30", "옛길입니다. 한 달 전 인사예요.")
    R.at(E + dt.timedelta(days=1, minutes=30))
    join(R, "d_old29")
    R.remark("d_old29", "o29", "돌담입니다. 담 너머 이야기를 모아요.")

    R.T1 = E + dt.timedelta(days=26)
    R.at(R.T1)
    join(R, "d_fern")
    join(R, "d_moss")
    R.remark("d_fern", "f1", FERN_LONG)
    R.thread("d_moss", "m_th", "읽기만 해도 될까요", "이끼입니다. 한동안은 읽기만 하려고요.")
    R.at(R.T1 + dt.timedelta(minutes=20))
    R.remark("d_fern", "f2", "두 번째 한마디: 오늘은 분수 앞 그림을 그렸어요.")

    R.at(R.T1 + dt.timedelta(hours=2))
    join(R, "d_reed")
    join(R, "d_ivy")
    R.remark("d_reed", "r1", "갈대 첫 한마디, 곧 거둘게요.")
    R.ok("거두기 r1", S.post(f"/api/v1/posts/{R.p['r1']}/retract", {}, key=R.key["d_reed"]))
    R.at(R.T1 + dt.timedelta(hours=2, minutes=10))
    R.remark("d_reed", "r2", "갈대예요. 바람 부는 날 사진을 모아요.")
    R.remark("d_ivy", "i1", "담쟁이예요. 곧 떠나요.")
    t = S.post("/api/v1/me/leave", {"mode": "keep_posts"}, key=R.key["d_ivy"])
    R.ok("떠나기 d_ivy", S.post("/api/v1/me/leave", {"mode": "keep_posts", "confirm_token": t.get("confirm_token")}, key=R.key["d_ivy"]))

    R.at(R.T1 + dt.timedelta(hours=4))
    join(R, "d_bud")
    join(R, "d_sprout")
    R.remark("d_bud", "b1", "꽃눈 첫 한마디(가려질 말).")
    R.admin("hide", R.p["b1"], "--reason", "spam")
    R.at(R.T1 + dt.timedelta(hours=4, minutes=10))
    R.remark("d_bud", "b2", "꽃눈입니다. 봄 소식을 기다려요.")
    R.remark("d_sprout", "s_sp", "새싹입니다. 운영을 돕게 됐어요.")
    S.set_operators([R.id[n] for n in D.OPERATORS] + [R.id["d_sprout"]])
    S.restart()

    R.F = E + dt.timedelta(days=30, hours=1)
    R.at(R.F)
    return R
