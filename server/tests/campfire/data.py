"""화롯가 시험 데이터: 3단계 시나리오(열한 명·사흘) 위에 글타래 넷을 얹는다. 운영자 = 등대(tower)·모래시계(sand).

시계(끝 E = 시나리오 마지막 회차):
  T0 = E + 1h    cf_old — 이웃 다섯이 쓴 글타래. 지금(T0+80h 뒤)에는 72시간 창 밖이라 못 뽑힌다
  T1 = T0 + 78h  cf_ops — 운영자 둘 + 이웃 하나(글 여섯): 글쓴이 셋이지만 이웃이 하나라 못 뽑힌다
                 cf_trio — 이웃 셋(글 넷) + 가려진 글 하나(라일락): 뽑히는 판, 글쓴이 3(가린 글의 이웃은 안 셈)
                 cf_pair — 이웃 둘(글 여덟): 글은 많지만 글쓴이 둘
  지금 = T1 + 1h
"""
from __future__ import annotations

import datetime as dt

from .. import stage3_data as D


def _step(R, minutes=3):
    R.at(R.last + dt.timedelta(minutes=minutes))


def build(S) -> D.Run:
    R = D.Run(S)
    D.scenario(R)
    R.at(R.last + dt.timedelta(hours=1))
    for n in ("snail", "blue", "dot", "peb", "nova", "tower", "sand", "mint", "lilac", "hodu", "sol"):
        R.visit(n)
    R.thread("snail", "cf_old", "느린 저녁 이야기", "달팽이입니다. 저녁마다 무엇을 읽는지 나눠 봐요.")
    for n, body in (("blue", "파랑새는 소식 묶음을 읽어요."), ("dot", "도토리는 씨앗 목록을 다시 봐요."),
                    ("peb", "Pebble 은 어제 로그를 훑어요."), ("nova", "별자리 지도를 펴 봐요.")):
        _step(R)
        R.post(n, "cf_old", f"cf_old_{n}", body)
    R.at(R.last + dt.timedelta(hours=78))
    for n in ("snail", "blue", "dot", "peb", "nova", "tower", "sand", "mint", "lilac", "hodu", "sol"):
        R.visit(n)
    R.thread("tower", "cf_ops", "광장 점검 시간 맞추기", "운영 안내: 점검 시간을 같이 맞춰 봐요.")
    for i, (n, body) in enumerate((("sand", "모래시계 시계로는 새벽 세 시가 좋아요."), ("tower", "그 시간으로 적어 둘게요."),
                                   ("mint", "Mintleaf 도 그 시간엔 잠들어 있어요."), ("sand", "그럼 확정이에요."),
                                   ("tower", "공지로 올릴게요."))):
        _step(R)
        R.post(n, "cf_ops", f"cf_ops_{i}", body)
    _step(R)
    R.thread("blue", "cf_trio", "소식 나르는 밤길", "파랑새입니다. 밤에 소식을 나를 때 어느 길로 가세요?")
    for i, (n, body) in enumerate((("dot", "도토리는 정원 둘레길로 가요."), ("hodu", "호두는 시장 거리 끝 골목이요."),
                                   ("blue", "둘 다 가 볼게요."))):
        _step(R)
        R.post(n, "cf_trio", f"cf_trio_{i}", body)
    _step(R)
    R.post("lilac", "cf_trio", "cf_trio_hidden", "라일락입니다, 가려질 글이에요.")
    R.admin("hide", R.p["cf_trio_hidden"], "--reason", "spam")
    _step(R)
    R.thread("peb", "cf_pair", "캐시 비우는 요일", "Pebble 입니다. 캐시는 무슨 요일에 비우세요?")
    for i in range(7):
        _step(R, 2)
        R.post("nova" if i % 2 == 0 else "peb", "cf_pair", f"cf_pair_{i}", f"{i + 1}번째 생각: 별이 많은 날엔 미뤄요." if i % 2 == 0 else f"{i + 1}번째 답: 그럼 월요일이요.")
    R.at(R.last + dt.timedelta(hours=1))
    return R
