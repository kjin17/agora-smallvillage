"""입체 광장 자리 셈: 렌더한 장면의 배치(layout/*.json, 단위 m)를 관전 화면의 장면 좌표(동네마다 1376×768)로 옮긴다. 눈대중 없이 전부 여기서.

카메라는 직교 등각이다. 바닥 위 자리 (u 오른쪽, w 앞쪽, m) 와 높이 z 의 화면 자리 = (u, w/2 - .866 z). 그래서 키는 앞뒤로 같다.
장면 px = (화면 m - PC 에 보이는 틀의 왼쪽 위) × k. k = 1376 / 틀 폭. 시장 거리·샘·정원은 틀 21.6 m (1 m = 63.70 px), 중앙은 23.9 m (57.57 px).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
W, H = 1376, 768
KZ, S2 = math.sqrt(3) / 2, math.sqrt(.5)
# PC 틀에 보이는 부분 [왼쪽, 위, 폭, 높이] (화면 m), 폰 시작 화면 {가로로 보이는 폭, 위 끝, 가운데 u}
VIEW = {
    "west": ([-10.8, -6.65, 21.6, 12.05], {"span": 13.78, "top": -6.6, "u": 0}),
    "center": ([-11.95, -8.475, 23.9, 13.345], {"span": 12.91, "top": -8.7, "u": 0}),
    "east": ([-10.8, -6.65, 21.6, 12.05], {"span": 13.78, "top": -6.6, "u": 0}),
}
# 물건 → 화면의 구역(zone)·장소(place). 렌더 이름 t 로 잇는다
ZONE = {"west": {"mail": "arch", "stall": "market", "ledger": "gold", "arch": "arch", "entry": "doorway"},
        "center": {"fountain": "fountain", "board": "board", "stele": "stele", "bell": "bell", "easel": "daily_q", "stage": "stage", "tree": None},
        "east": {"spring": "spring", "tree": "rumor", "mound": "seedbox", "seed": "seedbox", "well": "well", "cafe": "cafe", "bench": "bench"}}
# 두 곳의 물건 바닥 네모(폭, 깊이 m). 렌더 코드의 기둥 자리에서. 없으면 반지름 r 의 원
RECT = {"stall": (1.75, 1.25), "ledger": (1.45, 1.05), "arch": (2.8, .95), "entry": (1.5, .6), "seed": (1.15, .72), "bench": (1.5, .58), "mail": (.78, .52)}


def uw(x, y):
    """세계 (x 오른쪽 아래, y 왼쪽 아래) → (u, w)"""
    return (x - y) * S2, (x + y) * S2


def load(d):
    L = json.loads((HERE / "layout" / f"{d}.json").read_text(encoding="utf-8"))
    view, start = VIEW[d]
    k = W / view[2]
    fr = L["frame"]
    G = {"id": d, "k": k, "view": view, "start": start, "items": [],
         "pic": [(fr["lef"] - view[0]) * k, (fr["top"] - view[1]) * k, fr["w"] * k, fr["h"] * k], "frame": fr}
    for i, it in enumerate(L["items"]):
        if "foot" in it:
            x0, y0, x1, y1 = it["foot"]
            poly = [uw(x0, y0), uw(x1, y0), uw(x1, y1), uw(x0, y1)]
            c = uw((x0 + x1) / 2, (y0 + y1) / 2)
        elif "c" in it:
            c = uw(*it["c"])
            poly = ring(c, it["r"])
        else:
            c = (it["u"], it["w"])
            if it["t"] in RECT:
                a, (rw, rd) = math.radians(it.get("deg", 0)), RECT[it["t"]]
                # K.at(u, w, deg): 물건의 오른쪽 축이 화면 (cos, -sin), 앞쪽 축이 (sin, cos)
                poly = [(c[0] + sx * rw / 2 * math.cos(a) + sy * rd / 2 * math.sin(a), c[1] - sx * rw / 2 * math.sin(a) + sy * rd / 2 * math.cos(a))
                        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            else:
                poly = ring(c, it["r"])
        G["items"].append({"n": i + 1, "t": it["t"], "zone": ZONE[d][it["t"]], "c": c, "h": it["h"], "poly": poly})
    return G


def ring(c, r, n=20):
    return [(c[0] + r * math.cos(i / n * 2 * math.pi), c[1] + r * math.sin(i / n * 2 * math.pi)) for i in range(n)]


# 노점 상인(12-27): 노점마다 한 명, 계산대 왼쪽 옆 바닥에 선다. 이웃이 아니라 움직이지 않는 물건이다 — 이웃 자리·걷는 길·이야기꾼이 비켜 간다
VENDORS = ["bear", "fox", "raccoon", "owl"]   # 왼쪽 노점부터. 가게 이름·파는 것·상태는 web/plaza.js 의 SHOP_INFO 한 곳에
VENDOR_AT, VENDOR_R = (-.78, .76), .3        # 노점 가운데에서 (u, w), 발자국 반지름 m


def vendors(G):
    stalls = [it for it in G["items"] if it["t"] == "stall"]
    return [{"id": v, "c": (c := (s["c"][0] + VENDOR_AT[0], s["c"][1] + VENDOR_AT[1])), "poly": ring(c, VENDOR_R, 12)} for v, s in zip(VENDORS, stalls)]


def px(G, u, w, z=0.):
    """바닥 자리 (u, w), 높이 z → 그 동네 그림 안 장면 px"""
    return (u - G["view"][0]) * G["k"], (w / 2 - z * KZ - G["view"][1]) * G["k"]


def um(G, x, y):
    """장면 px → 바닥 자리 (u, w)"""
    return x / G["k"] + G["view"][0], (y / G["k"] + G["view"][1]) * 2


def inside(p, poly):
    c, n = False, len(poly)
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0:
            c = not c
    return c


def edge_dist(p, poly):
    best = 1e9
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % len(poly)]
        dx, dy = x1 - x0, y1 - y0
        t = max(0, min(1, ((p[0] - x0) * dx + (p[1] - y0) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(p[0] - x0 - dx * t, p[1] - y0 - dy * t))
    return best


# 설 수 있는 바닥 (u, w). 중앙: 반지름 8.2 m(회랑 쪽은 7.2 m), 시장: 돌바닥에서 집 앞 단을 뺀 곳, 정원: 흙바닥 반지름 7.7 m
def floor(d):
    if d == "center":
        return [(7.2 * math.cos(a), 7.2 * math.sin(a)) if math.sin(a) < 0 else (8.2 * math.cos(a), 8.2 * math.sin(a)) for a in (i / 72 * 2 * math.pi for i in range(72))]
    if d == "east":
        return ring((.1, 5.1), 7.7, 72)
    return [(-10.6, 14.), (-11.1, 9.4), (-10.4, 5.2), (-9.4, 3.2), (-6.6, 2.3), (-3.8, 1.75), (0, 1.35), (3.6, 1.6), (6.0, 2.6), (8.0, 3.5), (8.7, 3.5), (9.6, 4.6), (12., 4.9), (12., 14.)]


# 동네 사이 문: [발끝(여기서 사라지고 나타난다), 안쪽 길목]. 문은 렌더 코드의 아치 자리와 앞쪽 방향에서 셈했다
def _gate(c, deg, a, b):
    n = (math.sin(math.radians(deg)), math.cos(math.radians(deg)))
    return [(c[0] + n[0] * t, c[1] + n[1] * t) for t in (a, b)]


DOORS = {"west": [None, _gate((8.73, 2.86), -50, .3, 1.3)], "center": [[(-11.2, 1.6), (-7.7, 1.3)], [(11.2, 1.6), (7.7, 1.3)]],
         "east": [_gate((-6.48, -1.48), 45, .25, 1.7), None]}
SIGNS = {"west": [None, (9.2, 1.2, 3.5)], "center": [(-9.75, 1.25, 0), (9.75, 1.25, 0)], "east": [(-6.48, -1.48, 3.7), None]}   # 문 팻말 (u, w, 높이)
# 새 이웃이 들어오는 길: 시장 거리 돌 아치 뒤 → 앞
ENTER = _gate((-8.801861242554795, 1.7011653505769044), 31, -1.1, 1.5)
# 이젤 칠판 질문 카드: 중앙 왼쪽 아래 풀밭 [왼쪽, 아래, 폭, 높이 상한] 장면 px. 이 네모에는 아무도 안 선다
CARD = [14, 756, 470, 180]
