"""입체 광장의 설 자리를 셈한다. python3 images/iso/seats.py [--view 배경폴더 그림폴더] → layout/seats.json

규칙(docs/design/motion-and-map.md 6절):
 - 발은 바닥 안, 물건 발자국에서 0.35 m 넘게
 - 몸 상자(폭 0.7 H)가 물건 뒤로 숨지 않고(몸의 4% 안), 물건을 가리지 않는다(물건 그림의 4.5% 안). 그래서 게시판 바로 앞은 늘 비어 있다
 - 같은 구역 자리끼리, 그리고 모든 구역의 앞자리(FIRST)끼리 몸·이름표가 안 겹친다. 이름표는 폰 시작 배율(가장 빡빡함)에서 다섯 글자 폭
 - 지붕 있는 물건(ROOF) 뒤에서는 발밑 바닥이 보여야 한다. 지붕 바로 위에 발이 놓이면 지붕에 올라선 것처럼 보인다(지나가는 것은 괜찮다)
 - 빈 땅(LOTS)과 이야기꾼 자리(NARR)는 이웃 자리와 떨어뜨린다
 - 지낼 자리(roam, 12-27)는 조용해진 이웃이 흩어져 서는 곳이다: 서로 몸·이름표가 안 겹치게 가장 많이 놓은 묶음. 이름표는 폰 시작 화면의 실제 글자(9 px)로 잰다
 - 지낼 자리는 물건 이름표(SIGN) 둘레를 비운다(12-28). 이름표 자리를 화면이 이웃보다 나중에 고르기 때문에, 옆에 서면 이름표가 꺼진다. 가리는 자리는 멀쩡한 자리가 다 찬 뒤에만 쓴다(차례 1)
 - 노점 상인(geo.VENDORS)은 물건이다: 발자국에서 0.35 m 넘게, 몸과 발밑 한 줄(VENDOR_TAG)을 이웃 몸·이름표가 안 덮는다. 그 한 줄이 있어야 앞에 선 이웃의 말풍선이 상인 얼굴 아래에 들어간다
"""
from __future__ import annotations

import itertools
import json
import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

import geo

TALL = {"west": 93, "center": 84, "east": 93}          # 1.46 m
TAG = {"west": (150, 38), "center": (128, 33), "east": (150, 38)}   # 폰 시작 배율에서 11 px 글자 다섯 + 여백
# 빈 땅 [발끝 가운데 x, 발끝 y, 폭, 높이]. W1 은 눈사람(폭 130, 높이 125 안팎)이 들어올 자리
# 지붕·파라솔·차양이 있는 물건: 그 뒤에서 발밑 바닥이 안 보이면 지붕 위에 선 것처럼 읽힌다
ROAM_TAG = {"west": (128, 32), "center": (109, 27), "east": (128, 32)}   # 지낼 자리의 이름표: 폰 시작 화면 9 px 글자 다섯 + 여백
ROOF = {"spring", "cafe", "well", "seed", "stall", "gold", "doorway"}
VENDOR_TAG = (100, 26)
# 물건 이름표(열여섯 곳): 구역·장소 → (물건, 꼭대기에서 위로 몇 px, 이름만 적은 폭 화면 px). 자리는 web/plaza.js 의 isoTop·ZONES.*.at 과 같다(시험 Z10 이 화면과 견준다)
SIGN = {"west": {"arch": ("arch", 6, 47), "market": ("stall", 6, 47), "gold": ("ledger", 6, 69), "doorway": ("entry", 6, 57)},
        "center": {"board": ("board", 6, 57), "bell": ("bell", 6, 38), "stele": ("stele", 6, 47), "fountain": ("fountain", 6, 47), "stage": ("stage", 6, 47), "daily_q": ("easel", 6, 69)},
        "east": {"spring": ("spring", 6, 57), "cafe": ("cafe", -26, 47), "bench": ("bench", 2, 47), "rumor": ("tree", 6, 69), "well": ("well", 6, 69), "seedbox": ("seed", 6, 57)}}
EASE = {"west": 7, "center": 16, "east": 13}      # web/plaza.js 의 ROAM_EASE: 여기까지 차도 이야기꾼이 다녀야 한다(시험 N25)
LANE = 25                        # 이야기꾼이 이어 다니는 칸이 이만큼은 남아야 한다. 시장 거리의 27칸이면 3분 내내 걸었고 샘과 정원의 네 칸이면 갇혔다
BUBBLE, LIFT = (140, 46), 26     # 폰의 두 줄 말풍선(화면 px). 자리가 막히면 12·26 px 위로 간다(isoLabels. 44 px 까지 가는 일은 드물어 안 친다)
SIGN_H, SIGN_TALL = 17, 1.2      # 이름표 높이(화면 px), 가장 큰 캐릭터(모자·귀까지)의 키 / TALL
LOTS = {"west": {"W1": (452, 706, 150, 130), "W2": (1092, 734, 150, 130)}, "center": {}, "east": {}}
# 구역: (가까이 서고 싶은 곳들 (u, w), 자리 수, 앞자리 수). 앞자리는 폰 시작 화면(중앙 x 316~1060, y ~593) 안쪽을 먼저 본다
WANT = {
    "center": {"bell": ([(-.9, -4.4)], 2, 1), "stele": ([(3.3, -3.4), (5.0, -3.0)], 3, 2), "board": ([(-4.0, -1.9)], 10, 6),
               "stage": ([(4.0, .6), (6.0, 1.6)], 4, 2), "fountain": ([(-2.7, .9), (2.7, .9), (-.6, 2.7), (1.6, 2.7)], 8, 4)},
    "west": {"arch": ([(-4.9, 5.2), (-8.3, 6.4), (-8.6, 4.6)], 4, 2), "market": ([(-1.8, 7.2), (.5, 7.2), (2.9, 7.2), (5.3, 6.9), (7.9, 6.4)], 8, 5)},
    "east": {"spring": ([(-4.3, 8.4), (-6.6, 6.4), (-2.3, 6.6)], 4, 2), "cafe": ([(-1.5, 8.2), (1.7, 8.2)], 4, 2),
             "bench": ([(5.0, 8.4), (6.6, 7.6), (3.4, 8.8), (4.3, 5.2)], 9, 4), "rumor": ([(-1.4, 3.2), (1.6, 3.4)], 2, 2)},
}
# 이야기꾼이 서는 곳: 씨앗이 될 자리들 (u, w). 이웃 자리에서 떨어진 가장 가까운 곳으로 옮긴다
NARR = {
    "center": [(-7.2, 1.0), (-6.4, 3.8), (-5.0, 5.4), (-3.4, 6.8), (-1.2, 7.4), (1.2, 7.4), (3.2, 7.0), (5.6, 5.0), (7.2, 3.0), (7.4, .6), (2.6, 4.8), (-2.4, 4.4)],
    "west": [(-8.6, 8.4), (-6.6, 9.6), (-1.6, 9.8), (.4, 9.8), (2.4, 9.8), (7.6, 7.6), (9.4, 7.2), (9.6, 9.0), (8.0, 6.2), (-9.4, 6.6), (6.4, 9.6)],
    "east": [(-6.4, 4.0), (-6.8, 6.4), (-6.0, 8.6), (-2.2, 1.6), (-3.2, .4), (-1.4, 5.6), (2.6, 4.4), (3.0, 9.6), (-3.4, 10.0), (2.4, 6.2)],
}


def boxes(d, x, y):
    h, (tw, th) = TALL[d], TAG[d]
    return (x - .35 * h, y - h, x + .35 * h, y), (x - tw / 2, y + 3, x + tw / 2, y + 3 + th)


def hit(a, b, g=0):
    return a[0] < b[2] + g and b[0] < a[2] + g and a[1] < b[3] + g and b[1] < a[3] + g


class Board:
    """물건 마스크를 장면 px(2 px 칸)로 줄여 겹침을 센다"""

    def __init__(self, G):
        self.G, d = G, G["id"]
        m = Image.open(geo.HERE / "mask" / f"{d}.png")
        L, T, w, h = G["pic"]
        # 장면 틀 0..W, 0..H 를 2px 칸으로
        s = m.width / w
        im = m.crop((round(-L * s), round(-T * s), round((-L + geo.W) * s), round((-T + geo.H) * s))).resize((geo.W // 2, geo.H // 2), Image.NEAREST)
        self.ids = np.asarray(im) // 12
        self.sum = {it["n"]: np.pad((self.ids == it["n"]).cumsum(0).cumsum(1), ((1, 0), (1, 0))) for it in G["items"]}
        self.floor = geo.floor(d)
        self.vendors = geo.vendors(G)

    def count(self, n, b):
        x0, y0, x1, y1 = (int(max(0, min(lim, round(v / 2)))) for v, lim in zip(b, (688, 384, 688, 384)))
        s = self.sum[n]
        return int(s[y1, x1] - s[y0, x1] - s[y1, x0] + s[y0, x0])

    def ok(self, x, y, pad=.35):
        G, d = self.G, self.G["id"]
        p = geo.um(G, x, y)
        if not geo.inside(p, self.floor) or geo.edge_dist(p, self.floor) < .2:
            return False
        b, t = boxes(d, x, y)
        if t[3] > geo.H - 2 or b[0] < 8 or b[2] > geo.W - 8:
            return False
        if any(geo.inside(p, v["poly"]) or geo.edge_dist(p, v["poly"]) < pad for v in self.vendors):
            return False
        area = (b[2] - b[0]) * (b[3] - b[1]) / 4
        for it in G["items"]:
            if geo.inside(p, it["poly"]) or geo.edge_dist(p, it["poly"]) < pad:
                return False
            if it["t"] in ROOF and behind(p, it) and self.count(it["n"], under(d, x, y)):
                return False
            c = self.count(it["n"], b)
            if not c:
                continue
            if behind(p, it):
                if c > area * .04:
                    return False
            elif it["zone"] and c > max(15, self.sum[it["n"]][-1, -1] * .045):
                return False
        return True


def signs(B):
    """물건 이름표의 네모 {구역: [왼쪽, 위, 오른쪽, 아래]} 장면 px: 폰 시작 배율에서 이름만 적은 꼴. PC 는 글자가 장면에 견주어 작아 이 안에 든다"""
    G, out = B.G, {}
    u = G["start"]["span"] * G["k"] / 368
    for z, (t, up, w) in SIGN[G["id"]].items():
        bs = []
        for it in G["items"]:
            if it["t"] == t:
                ys, xs = np.nonzero(B.ids == it["n"])
                bs.append((xs.min() * 2, ys.min() * 2, xs.max() * 2 + 2, ys.max() * 2 + 2, it))
        if t == "stall":                                  # 노점 이름표는 가운데 두 노점 사이, 가장 높은 차양 위
            x, y = (geo.px(G, *bs[1][4]["c"])[0] + geo.px(G, *bs[2][4]["c"])[0]) / 2, min(b[1] for b in bs) - up
        else:
            b = max(bs, key=lambda b: geo.px(G, *b[4]["c"])[1])
            x, y = (b[0] + b[2]) / 2, b[1] - up
        out[z] = [round(x - w * u / 2), round(y - SIGN_H * u), round(x + w * u / 2), round(y)]
    return out


def hides(d, x, y, S):
    """여기 서면 물건 이름표가 꺼지나: 몸(isoLabels 의 still, 가장 큰 캐릭터까지)이나 다섯 글자 이름표가 그 네모에 닿는다"""
    h, (tw, th) = TALL[d], TAG[d]
    body, tag = (x - .36 * h * SIGN_TALL, y - h * SIGN_TALL - 4, x + .36 * h * SIGN_TALL, y + 8), (x - tw / 2, y + 4, x + tw / 2, y + 7 + th)
    return [z for z, s in S.items() if hit(body, s, 3) or hit(tag, s, 3)]


def sways(d, x, y, S):
    """발밑이 막혀 이름표가 머리 위나 옆으로 가면(isoLabels 의 tagAt) 물건 이름표에 닿나. 그런 자리는 발밑을 키 큰 이웃의 모자까지 비워 둔다"""
    h, (tw, th) = TALL[d], TAG[d]
    r, m = h * .33 * SIGN_TALL + 3, y - .3 * h
    side = (x - r - tw, m - th / 2, x + r + tw, m + th / 2)
    up = (x - tw / 2, y - h * SIGN_TALL - 4 - th, x + tw / 2, y)
    return any(hit(side, s, 3) or hit(up, s, 3) for s in S.values())


def lifts(G, x, y, S, slots):
    """기록 자리에서 말하는 이웃의 머리 바로 위(말풍선 자리)를 몸으로 막아, 말풍선이 위로 밀려 물건 이름표를 덮게 하나"""
    d, u = G["id"], G["start"]["span"] * G["k"] / 368
    h, (bw, bh) = TALL[d], BUBBLE
    body = (x - .34 * h, y - h * SIGN_TALL, x + .34 * h, y)
    for z, ps in slots.items():
        for px, py in ps[:min(2, WANT[d][z][2])]:      # 먼저 차는 둘
            b = (px - bw * u / 2, py - h - (9 + bh) * u, px + bw * u / 2, py - h - 9 * u)
            if hit(body, b) and not any(hit(b, s) for s in S.values()) and any(hit((b[0], b[1] - LIFT * u, b[2], b[3]), s) for s in S.values()):
                return True
    return False


def under(d, x, y):
    """발과 발밑 바닥(이름표가 놓이는 데까지)"""
    h = TALL[d]
    return x - .3 * h, y - .12 * h, x + .3 * h, y + .4 * h


def behind(p, it):
    """p 가 물건 뒤에 있나: 그 u 에서 물건 발자국의 가운데 w 보다 뒤"""
    us = [q[0] for q in it["poly"]]
    u = max(min(us) + .02, min(max(us) - .02, p[0]))
    ws = []
    n = len(it["poly"])
    for i in range(n):
        (a, b), (c, e) = it["poly"][i], it["poly"][(i + 1) % n]
        if (a - u) * (c - u) <= 0 and a != c:
            ws.append(b + (e - b) * (u - a) / (c - a))
    return p[1] < (min(ws) + max(ws)) / 2


def search(d):
    G = geo.load(d)
    B = Board(G)
    lots = [(x - w / 2, y - h, x + w / 2, y) for x, y, w, h in LOTS[d].values()]
    grid = [(x, y) for y in range(330, 736, 6) for x in range(24, 1354, 8) if B.ok(x, y)]
    line = []                                             # 상인 발밑 한 줄: 앞에 선 이웃의 말풍선 몫. 지낼 자리의 이웃은 말풍선이 없어 안 비운다
    for v in B.vendors:
        x, y = geo.px(G, *v["c"])
        lots.append(boxes(d, x, y)[0])
        line.append((x - VENDOR_TAG[0] / 2, y + 3, x + VENDOR_TAG[0] / 2, y + 3 + VENDOR_TAG[1]))
    if d == "center":
        x, y, w, h = geo.CARD
        lots.append((x, y - h, x + w, geo.H))
    for o in geo.SIGNS[d]:                                # 동네 문 팻말도 안 가린다
        if o:
            x, y = geo.px(G, *o)
            x = max(75, min(geo.W - 75, x))
            lots.append((x - 70, y - 44, x + 70, y + 2))
    B.wide = grid = [p for p in grid if not any(hit(b, L, 4) for L in lots for b in boxes(d, *p))]
    grid = [p for p in grid if not any(hit(b, L, 4) for L in line for b in boxes(d, *p))]
    got, first = {z: [] for z in WANT[d]}, []

    def take(z, among):
        us = WANT[d][z][0]
        q = geo.px(G, *us[len(got[z]) % len(us)])
        best = None
        for p in grid:
            c = math.hypot(p[0] - q[0], (p[1] - q[1]) * 1.5)
            if best and c >= best[0]:
                continue
            bs = boxes(d, *p)
            if any(hit(a, b) for o in among for a in bs for b in boxes(d, *o)):
                continue
            best = (c, p)
        if best:
            got[z].append(list(best[1]))
        return best and best[1]

    for r in range(12):
        for z, (_, n, f) in WANT[d].items():
            if r < f:
                p = take(z, first)
                if p:
                    first.append(p)
    miss = {}
    for z, (_, n, f) in WANT[d].items():
        while len(got[z]) < n:
            if not take(z, got[z]):
                miss[z] = n - len(got[z])
                break
    if "bench" in got:                                   # 벤치는 벤치에 가까운 자리부터 찬다
        q = geo.px(G, 5.4, 7.4)
        got["bench"].sort(key=lambda p: math.hypot(p[0] - q[0], (p[1] - q[1]) * 1.5))
    seats = [p for z in got for p in got[z]]
    narr = []
    for q in NARR[d]:
        x, y = geo.px(G, *q)
        c = [p for p in grid if all(math.hypot(p[0] - s[0], p[1] - s[1]) >= 70 for s in seats) and all(math.hypot(p[0] - s[0], p[1] - s[1]) >= 60 for s in narr)]
        if c:
            p = min(c, key=lambda p: math.hypot(p[0] - x, p[1] - y))
            if math.hypot(p[0] - x, p[1] - y) < 110:
                narr.append(list(p))
    free = [list(p) for p in grid if (p[0] - 24) % 16 == 0 and (p[1] - 330) % 12 == 0]      # 넘친 이웃과 산책이 고르는 칸
    return G, B, grid, {"slots": got, "free": free, "narr": narr, "lots": {k: [x, y - 40, w, 80] for k, (x, y, w, h) in LOTS[d].items()}, "lotRoom": LOTS[d]}, miss


def roam(d, G, grid, S, slots, rounds=5000):
    """지낼 자리 [x, y, 차례]. 차례가 큰 자리부터 찬다. 서로 몸·이름표가 안 겹치게 가장 많이 놓는다: 한 군데를 비우고 다시 채우기를 되풀이해 나아지면 남긴다(씨앗이 정해져 있어 늘 같은 답).
    차례: 3 폰 시작 화면 안, 2 그 밖, 1 물건 이름표를 가리는 자리, 0 폰 시작 화면에서 확대 단추 밑(몸이 가려진다, 시험 K3), -1 이야기꾼의 길을 막는 자리(yields 가 고른다),
    4 다시 보기에서만 「따라가기」 단추 밑(「지금」에서는 3, 다시 보기에서는 0). S = signs()"""
    h, (tw, th), k, st = TALL[d], ROAM_TAG[d], G["k"], G["start"]
    span, top = st["span"] * k, (st["top"] - G["view"][1]) * k
    cx, u = (st["u"] - G["view"][0]) * k, span / 368
    l, r, b = cx - span / 2, cx + span / 2, top + 300 * u
    under = [(r - 150 * u, b - 58 * u, r, b + 16 * u), (l, b - 58 * u, l + 100 * u, b + 16 * u)]      # 확대 단추, 다시 보기의 따라가기
    gates = [geo.px(G, *p) for o in geo.DOORS[d] if o for p in o]
    # 문 앞은 비우고, 이름표가 그림 양 끝에 걸리는 칸은 안 쓴다
    pts = [p for p in grid if all(math.hypot(p[0] - x, (p[1] - y) * 1.5) > 70 for x, y in gates) and tw / 2 + 12 <= p[0] <= geo.W - tw / 2 - 12]
    bs = [((x - .35 * h, y - h, x + .35 * h, y), (x - tw / 2, y + 4, x + tw / 2, y + 4 + th)) for x, y in pts]
    n = len(pts)
    clash = [0] * n
    for i in range(n):
        for j in range(i):
            if any(hit(a, c) for a in bs[i] for c in bs[j]):
                clash[i] |= 1 << j
                clash[j] |= 1 << i
    low = [any(hit(bs[i][0], q) for q in under) for i in range(n)]
    named = [l + tw / 2 <= x <= r - tw / 2 and y - h >= top and y + 4 + th + 4 * u <= b and not low[i] for i, (x, y) in enumerate(pts)]      # 이름표까지 폰 시작 화면 안
    veil = [bool(hides(d, *p, S)) or lifts(G, *p, S, slots) for p in pts]
    sway = [not v and sways(d, *p, S) for v, p in zip(veil, pts)]
    head = [(x - .34 * h * SIGN_TALL, y - h * SIGN_TALL, x + .34 * h * SIGN_TALL, y) for x, y in pts]
    for i in range(n):
        for j in range(n):
            if (sway[i] or named[i]) and i != j and hit(bs[i][1], head[j]):
                clash[i] |= 1 << j
                clash[j] |= 1 << i
    seen = [l + 30 <= x <= r - 30 and y - h >= top and y <= b + 6 and not low[i] and not veil[i] for i, (x, y) in enumerate(pts)]      # 몸이 폰 시작 화면 안
    lost = [seen[i] and hit(bs[i][1], under[0], 6) for i in range(n)]      # 몸은 보이는데 이름표가 확대 단추에 걸린다
    order = list(range(n))

    def fill(sel, R):
        m = 0
        for i in sel:
            m |= clash[i] | 1 << i
        R.shuffle(order)
        for i in order:
            if not m >> i & 1:
                sel.add(i)
                m |= clash[i] | 1 << i
        return sel

    def worth(sel):
        return sum(1 - .12 * low[i] + .3 * named[i] + .06 * (seen[i] and not lost[i]) - .45 * veil[i] for i in sel)
    best = set()
    for seed in (2, 5, 7):                                # 세 번 따로 찾아 가장 나은 것
        R = random.Random(seed)
        order.sort()
        cur = fill(set(), R)
        for _ in range(rounds):
            a, rad = pts[R.randrange(n)], R.choice((90, 140, 200))
            s = fill({i for i in cur if (pts[i][0] - a[0]) ** 2 + ((pts[i][1] - a[1]) * 1.6) ** 2 > rad * rad}, R)
            if worth(s) >= worth(cur) - (.05 if R.random() < .1 else 0):
                cur = s
            if worth(cur) > worth(best):
                best = set(cur)

    def weight(i):
        x, y = pts[i]
        if hit(bs[i][0], under[0]):          # 이름표도 가리고 단추 밑이기도 하면 단추 밑으로 친다(더 뒤)
            return 0
        if veil[i]:
            return 1
        if low[i]:
            return 4
        return 3 if seen[i] and not lost[i] else 2
    return sorted([[*pts[i], weight(i)] for i in best], key=lambda p: (p[1], p[0]))


def lane(G, folk, cells):
    """이웃이 folk 자리에 섰을 때 이야기꾼이 곧은 걸음으로 이어 다니는 가장 큰 덩이의 칸 수. web/plaza.js isoNarrCells 의 셈(PC 1440 에서 잰 이름표 크기)을 옮겼다"""
    h, u, g = TALL[G["id"]], 1.573, 12
    B = np.array([b for x, y in folk for b in ((x - .35 * h, y - h, x + .35 * h, y), (x - 21.5 * u, y + 4, x + 21.5 * u, y + 4 + 16 * u))], float)

    def clear(P):
        P, ok = np.asarray(P, float), True
        for l, t, w, b in ((.3 * h, h, .3 * h, 0), (58, -4, 58, 39)):                   # 몸, 「이야기꾼」 이름표
            q = np.stack([P[:, 0] - l, P[:, 1] - t, P[:, 0] + w, P[:, 1] + b], 1)[:, None]
            ok = ok & ~((q[..., 0] < B[:, 2] + g) & (B[:, 0] < q[..., 2] + g) & (q[..., 1] < B[:, 3] + g) & (B[:, 1] < q[..., 3] + g)).any(1)
        return ok
    solid = []
    for it in G["items"]:
        if it["t"] not in ("arch", "mound"):
            x, y = geo.px(G, *it["c"])
            solid.append((x, y * 2, 14 + max(math.hypot(a - x, (b - y) * 2) for a, b in (geo.px(G, *q) for q in it["poly"]))))

    def way(a, b):
        n = math.ceil(math.dist(a, b) / 36)
        if n > 1 and not clear([a + (b - a) * i / n for i in range(1, n)]).all():
            return False
        ax, ay, dx, dy = a[0], a[1] * 2, b[0] - a[0], (b[1] - a[1]) * 2
        for x, y, r in solid:
            r, t = min(r, math.hypot(ax - x, ay - y) - 1, math.hypot(ax + dx - x, ay + dy - y) - 1), ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)
            if r > 0 and 0 < t < 1 and math.hypot(ax + dx * t - x, ay + dy * t - y) < r - .5:
                return False
        return True
    P = np.array(cells, float)
    P = P[clear(P)]
    best, left = 0, set(range(len(P)))
    while left:
        todo, n = [left.pop()], 1
        while todo:
            a = P[todo.pop()]
            near = [j for j in left if 22 <= math.dist(a, P[j]) < 240 and way(a, P[j])]
            left -= set(near)
            todo += near
            n += len(near)
        best = max(best, n)
    return best


def yields(G, seats, cells):
    """이야기꾼이 다닐 수가 남는 수(EASE)만큼 차례대로 찼을 때 길이 막히면(LANE 칸 미만), 길을 막는 자리들을 맨 끝(-1)으로 보낸다. 확대 단추 밑이 적고, 이름표를 덜 가리고, 폰 화면에 많이 보이는 묶음 가운데 길이 가장 트인 것"""
    n, line = EASE[G["id"]], sorted(seats, key=lambda p: -(2.5 if p[2] == 4 else p[2]))
    if len(seats) <= n or lane(G, [p[:2] for p in line[:n]], cells) >= LANE:
        return seats
    best = None
    for drop in itertools.combinations(range(len(seats)), len(seats) - n):
        keep = [p for i, p in enumerate(seats) if i not in drop]
        open_ = lane(G, [p[:2] for p in keep], cells)
        rank = (open_ >= LANE, *((sum(p[2] >= 1 for p in keep), sum(p[2] >= 2 for p in keep), sum(p[2] >= 3 for p in keep)) if open_ >= LANE else (0, 0, 0)), open_)
        if best is None or rank > best[0]:
            best = rank, drop
    return [[x, y, -1 if i in best[1] else w] for i, (x, y, w) in enumerate(seats)]


def main():
    out = {}
    for d in ("west", "center", "east"):
        G, B, grid, r, miss = search(d)
        r["roam"] = yields(G, roam(d, G, B.wide, signs(B), r["slots"]), r["free"] + r["narr"])
        out[d] = r
        print(d, "설 수 있는 칸", len(grid), {z: len(v) for z, v in r["slots"].items()}, "이야기꾼", len(r["narr"]), "못 채운", miss, "지낼 자리", len(r["roam"]), "무게", [sum(p[2] == w for p in r["roam"]) for w in (4, 3, 2, 1, 0, -1)])
        if "--view" in sys.argv:
            i = sys.argv.index("--view")
            bg, od = sys.argv[i + 1], sys.argv[i + 2]
            L, T, w, h = G["pic"]
            im = Image.open(f"{bg}/{d}_day.webp").convert("RGB")
            s = im.width / w
            im = im.crop((round(-L * s), round(-T * s), round((-L + geo.W) * s), round((-T + geo.H) * s))).resize((geo.W, geo.H), Image.LANCZOS)
            q = ImageDraw.Draw(im, "RGBA")
            for p in grid:
                q.point(p, fill=(0, 90, 200, 160))
            q.polygon([geo.px(G, *p) for p in B.floor], outline=(0, 0, 255, 255))
            for it in G["items"]:
                q.polygon([geo.px(G, *p) for p in it["poly"]], outline=(255, 0, 0, 255), fill=(255, 0, 0, 60))
            for (z, ps), c in zip(r["slots"].items(), [(200, 40, 40), (40, 120, 40), (40, 60, 200), (170, 90, 0), (120, 0, 140)]):
                for n, p in enumerate(ps):
                    b, t = boxes(d, *p)
                    q.rectangle(b, outline=c + (255,), fill=c + (36,)); q.rectangle(t, outline=c + (255,)); q.text((t[0] + 4, t[1] + 6), f"{z}{n}", fill=c)
            for v in B.vendors:
                x, y = geo.px(G, *v["c"])
                q.rectangle(boxes(d, x, y)[0], outline=(0, 0, 0, 255), fill=(0, 0, 0, 60)); q.text((x - 20, y - 50), v["id"], fill=(255, 255, 255))
            for x, y, w in r["roam"]:
                h, (tw, th) = TALL[d], ROAM_TAG[d]
                q.rectangle((x - .35 * h, y - h, x + .35 * h, y), outline=(0, 0, 0, 255), width=3); q.rectangle((x - tw / 2, y + 4, x + tw / 2, y + 4 + th), outline=(0, 0, 0, 255)); q.text((x - 4, y - h + 6), str(w), fill=(0, 0, 0))
            for x0, y0, x1, y1 in signs(B).values():
                q.rectangle((x0, y0, x1, y1), outline=(200, 0, 120, 255), fill=(200, 0, 120, 70))
            for p in r["narr"]:
                q.ellipse((p[0] - 7, p[1] - 4, p[0] + 7, p[1] + 4), fill=(90, 60, 0, 255))
            for k, (x, y, w2, h2) in LOTS[d].items():
                q.rectangle((x - w2 / 2, y - h2, x + w2 / 2, y), outline=(255, 0, 255, 255)); q.text((x - 10, y - 16), k, fill=(255, 0, 255))
            im.save(f"{od}/seats_{d}.png")
    (geo.HERE / "layout" / "seats.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
