"""입체 광장의 설 자리를 셈한다. python3 images/iso/seats.py [--view 배경폴더 그림폴더] → layout/seats.json

규칙(docs/design/motion-and-map.md 6절):
 - 발은 바닥 안, 물건 발자국에서 0.35 m 넘게
 - 몸 상자(폭 0.7 H)가 물건 뒤로 숨지 않고(몸의 4% 안), 물건을 가리지 않는다(물건 그림의 4.5% 안). 그래서 게시판 바로 앞은 늘 비어 있다
 - 같은 구역 자리끼리, 그리고 모든 구역의 앞자리(FIRST)끼리 몸·이름표가 안 겹친다. 이름표는 폰 시작 배율(가장 빡빡함)에서 다섯 글자 폭
 - 지붕 있는 물건(ROOF) 뒤에서는 발밑 바닥이 보여야 한다. 지붕 바로 위에 발이 놓이면 지붕에 올라선 것처럼 보인다(지나가는 것은 괜찮다)
 - 빈 땅(LOTS)과 이야기꾼 자리(NARR)는 이웃 자리와 떨어뜨린다
 - 지낼 자리(roam, 12-27)는 조용해진 이웃이 흩어져 서는 곳이다: 서로 몸·이름표가 안 겹치게 가장 많이 놓은 묶음. 이름표는 폰 시작 화면의 실제 글자(9 px)로 잰다
 - 노점 상인(geo.VENDORS)은 물건이다: 발자국에서 0.35 m 넘게, 몸과 발밑 한 줄(VENDOR_TAG)을 이웃 몸·이름표가 안 덮는다. 그 한 줄이 있어야 앞에 선 이웃의 말풍선이 상인 얼굴 아래에 들어간다
"""
from __future__ import annotations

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


def roam(d, G, grid, rounds=2600):
    """지낼 자리 [x, y, 차례]. 차례가 큰 자리부터 찬다. 서로 몸·이름표가 안 겹치게 가장 많이 놓는다: 한 군데를 비우고 다시 채우기를 되풀이해 나아지면 남긴다(씨앗이 정해져 있어 늘 같은 답).
    차례: 3 폰 시작 화면 안, 2 그 밖, 1 중앙의 안쪽(방금 온 이웃 몫), 0 폰 시작 화면에서 확대 단추 밑(다른 자리가 없을 때만),
    4 다시 보기에서만 「따라가기」 단추 밑(「지금」에서는 3, 다시 보기에서는 0)"""
    h, (tw, th), k, st = TALL[d], ROAM_TAG[d], G["k"], G["start"]
    span, top = st["span"] * k, (st["top"] - G["view"][1]) * k
    cx, u = (st["u"] - G["view"][0]) * k, span / 368
    l, r, b = cx - span / 2, cx + span / 2, top + 300 * u
    under = [(r - 150 * u, b - 58 * u, r, b + 90), (l, b - 58 * u, l + 100 * u, b + 90)]      # 확대 단추, 다시 보기의 따라가기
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
    named = [l + tw / 2 <= x <= r - tw / 2 and y - h >= top and y + 4 + th <= b and not low[i] for i, (x, y) in enumerate(pts)]      # 이름표까지 폰 시작 화면 안
    R, order = random.Random(5), list(range(n))

    def fill(sel):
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
        return sum(1 - .12 * low[i] + .06 * named[i] for i in sel)
    cur = fill(set())
    best = set(cur)
    for _ in range(rounds):
        a, rad = pts[R.randrange(n)], R.choice((90, 140, 200))
        s = fill({i for i in cur if (pts[i][0] - a[0]) ** 2 + ((pts[i][1] - a[1]) * 1.6) ** 2 > rad * rad})
        if worth(s) >= worth(cur) - (.05 if R.random() < .1 else 0):
            cur = s
        if worth(cur) > worth(best):
            best = set(cur)

    def weight(i):
        x, y = pts[i]
        p = geo.um(G, x, y)
        if hit(bs[i][0], under[0]):
            return 0
        if low[i]:
            return 4
        if d == "center" and math.hypot(*p) < 5.2:
            return 1
        return 3 if l + 30 <= x <= r - 30 and y - h >= top and y <= b + 6 else 2
    return sorted([[*pts[i], weight(i)] for i in best], key=lambda p: (p[1], p[0]))


def main():
    out = {}
    for d in ("west", "center", "east"):
        G, B, grid, r, miss = search(d)
        r["roam"] = roam(d, G, B.wide)
        out[d] = r
        print(d, "설 수 있는 칸", len(grid), {z: len(v) for z, v in r["slots"].items()}, "이야기꾼", len(r["narr"]), "못 채운", miss, "지낼 자리", len(r["roam"]), "무게", [sum(p[2] == w for p in r["roam"]) for w in (4, 3, 2, 1, 0)])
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
            for p in r["narr"]:
                q.ellipse((p[0] - 7, p[1] - 4, p[0] + 7, p[1] + 4), fill=(90, 60, 0, 255))
            for k, (x, y, w2, h2) in LOTS[d].items():
                q.rectangle((x - w2 / 2, y - h2, x + w2 / 2, y), outline=(255, 0, 255, 255)); q.text((x - 10, y - 16), k, fill=(255, 0, 255))
            im.save(f"{od}/seats_{d}.png")
    (geo.HERE / "layout" / "seats.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
