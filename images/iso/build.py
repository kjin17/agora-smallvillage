"""입체 광장 그림 묶기. 새 배경이나 새 캐릭터 조각이 오면 이것만 다시 돌린다.

  python3 images/iso/build.py --bg <배경 폴더> --cut <캐릭터 조각 폴더> [더할 조각 폴더 …] [--sprout <새싹 조각 폴더>] [--vendor <상인 조각 폴더>] [--final]
  python3 images/iso/build.py --umb <우산 조각 폴더> [더할 …]   비 오는 날 우산 든 모습(선 모습 한 칸, 걷기 여덟 칸)만. 뒤에 준 폴더의 같은 이름이 앞 것을 대신한다. 지도 줄과 다른 그림은 안 건드린다
  python3 images/iso/build.py --snack <물건 조각 폴더>       빵 가게 간식 셋(쿠키·붕어빵·조각 케이크)만 작은 그림으로. 지도 줄은 안 건드린다
  python3 images/iso/build.py --vendor <상인 조각 폴더>      노점 상인과 자리표(seats.json)만 새로 넣는다. 배경과 이웃 그림은 안 건드린다
  python3 images/iso/build.py --patrol <순찰대원 조각 폴더>    순찰대원만 새로 넣는다(선 모습, 걷기 여덟 칸, 동작 넷. --final 이면 다 있어야 한다). 다른 그림과 자리표는 안 건드린다
  python3 images/iso/build.py --seats                     자리표(seats.json)만 새로 넣는다. 그림은 하나도 안 건드린다

들어오는 것
  배경 폴더     <west|center|east>_<day|night|dusk|gray|snow|snow-night>.webp|png (layout/ 의 frame 전체). 없는 변형은 화면이 day 로 대신한다
  조각 폴더     여럿이면 차례로 더한다. MANIFEST.json 과 stand_<캐릭터>.png, walkf_<캐릭터>_0~3, walkb_<캐릭터>_0~3, act_<동작>_<캐릭터>_0~1, bard_<동작>[_n],
                roll_<캐릭터>_0~3(눈덩이를 미는 걸음, 조각마다 hand = 손이 공에 닿는 점), ball_0~3(굴러가는 눈덩이)
나가는 것 (images/gemini/iso/, 서버가 img/iso/ 로 낸다)
  bg/<동네>_<변형>.webp, bg/<동네>_<변형>_s.webp(폰 시작용)      배경. 물건까지 다 그려져 있다
  occ/<동네>_<변형>.webp                                        가림 조각: 배경에서 물건 마스크대로 오려 색이 늘 배경과 같다
  small/…                                                       명단·계기판 작은 그림(옛 그림을 160px 로)
  chars/<캐릭터>_s.webp(선 모습) _w.webp(걷기 여덟 칸) _a_<동작>.webp(동작 하나에 두 칸, 그 동작을 할 때 그 장만 받는다)
  chars/<캐릭터>_a_roll.webp, chars/snow_ball.webp                눈덩이를 미는 네 칸, 눈덩이 네 칸(굴릴 때만 받는다)
  chars/<캐릭터>_us.webp _uw.webp                               우산 든 선 모습, 우산 든 걷기 여덟 칸(비 오는 날 그 이웃이 화면에 있을 때만 받는다)
  chars/bard_a.webp                                             이야기꾼은 동작을 쉬지 않고 바꿔 한 장으로
  chars/patrol_s.webp _w.webp _a_<동작>.webp                   순찰대원(PATROL_ACTS)
  chars/vendor_<상인>_s.webp _a_<동작>.webp                     노점 상인(geo.VENDORS). 동작은 VENDOR_ACTS 만 묶는다
  web/plaza.js 의 <iso-map> 줄                                  자리표·조각 자리·캐릭터 칸. 손으로 고치지 않는다
  web/plaza.js 의 <iso-umb> 줄                                  우산 칸(--umb)
--final: 가입 목록(chars/pool.json) 캐릭터 가운데 선 모습이 없거나 동작 열 가지 두 칸이 모자라면 실패(종료 코드 1). 공개 전에 이걸로 잰다
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import geo

REPO = geo.HERE.parents[1]
OUT = REPO / "images" / "gemini" / "iso"
MOODS = ["day", "night", "dusk", "gray", "snow", "snow-night"]
CP = 124                       # 캐릭터 1 m 를 몇 px 로 담나: 1920 폭 PC(1 m = 60 px)의 두 배
UNIT = .00293 / 1.239          # 조각 1 px (scale 을 곱한 뒤) = 몇 m
SMALL = 1800                   # 폰 시작용 배경 폭
BG_MAX = 250_000
BALL_R = .45                   # 눈덩이를 반지름 몇 m 크기로 담나(가장 클 때)
DROP = {"snowball"}            # 제자리에서 굴리던 옛 눈뭉치 두 칸: 굴리며 나아가기(roll)가 대신한다


def webp(im, path, q, limit=None, alpha=88):
    path.parent.mkdir(parents=True, exist_ok=True)
    while True:
        im.save(path, "WEBP", quality=q, method=6, alpha_quality=alpha)
        if not limit or path.stat().st_size <= limit or q <= 60:
            return path.stat().st_size
        q -= 3


def backgrounds(d, src, L):
    """배경과 가림 조각. 조각 자리는 마스크에서 한 번 정하고 변형마다 같은 자리에서 오린다"""
    mask = np.asarray(Image.open(geo.HERE / "mask" / f"{d}.png")) // 12
    mh, mw = mask.shape
    boxes, x, y, rh, WID = {}, 0, 0, 0, 1024
    for n in sorted(range(1, len(L["items"]) + 1), key=lambda n: -int(np.ptp(np.nonzero(mask == n)[0]))):
        ys, xs = np.nonzero(mask == n)
        b = [max(0, int(xs.min()) - 2), max(0, int(ys.min()) - 2), min(mw, int(xs.max()) + 3), min(mh, int(ys.max()) + 3)]
        w, h = b[2] - b[0], b[3] - b[1]
        if x + w + 2 > WID:
            x, y, rh = 0, y + rh + 2, 0
        boxes[n] = (b, (x, y))
        x += w + 2
        rh = max(rh, h)
    size = (WID, y + rh)
    have, sizes = [], {}
    for m in MOODS:
        f = next((p for p in (src / f"{d}_{m}.png", src / f"{d}_{m}.webp") if p.exists()), None)
        if not f:
            continue
        im = Image.open(f).convert("RGB")
        if abs(im.width / im.height - mw / mh) > .002:
            sys.exit(f"{f.name}: 가로세로 비가 틀과 다름 {im.size} (바라는 비 {mw}x{mh})")
        full = im if im.size == (mw, mh) else im.resize((mw, mh), Image.LANCZOS)
        same = f.suffix == ".webp" and f.stat().st_size <= BG_MAX and im.size == (mw, mh)
        dst = OUT / "bg" / f"{d}_{m}.webp"
        dst.parent.mkdir(parents=True, exist_ok=True)
        if same:
            dst.write_bytes(f.read_bytes())
            sizes[f"{d}_{m}"] = dst.stat().st_size
        else:
            sizes[f"{d}_{m}"] = webp(full, dst, 84, BG_MAX)
        sizes[f"{d}_{m}_s"] = webp(full.resize((SMALL, round(mh * SMALL / mw)), Image.LANCZOS), OUT / "bg" / f"{d}_{m}_s.webp", 80)
        at, rgb = Image.new("RGBA", size), np.asarray(full)
        for n, (b, (ax, ay)) in boxes.items():
            c = Image.fromarray(rgb[b[1]:b[3], b[0]:b[2]]).convert("RGBA")
            c.putalpha(Image.fromarray(((mask[b[1]:b[3], b[0]:b[2]] == n) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)))
            at.paste(c, (ax, ay))
        sizes[f"occ {d}_{m}"] = webp(at, OUT / "occ" / f"{d}_{m}.webp", 84)
        have.append(m)
    if "day" not in have:
        sys.exit(f"{d}_day 배경이 없음")
    return have, size, boxes, (mw, mh), sizes


def clean(im):
    """가장자리 색 번짐을 안쪽 색으로 메운다(시안의 pack.py 와 같은 셈)"""
    a = np.asarray(im).astype(float).copy()
    al = a[..., 3]
    solid = np.asarray(im.getchannel("A").point(lambda v: 255 if v > 250 else 0).filter(ImageFilter.MinFilter(5))) > 0
    bl = lambda x: np.asarray(Image.fromarray(x.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2))).astype(float)
    w = bl(solid * 255.) / 255 + 1e-4
    src = np.stack([bl(a[..., c] * solid) / w for c in range(3)], -1).clip(0, 255)
    rim = (al > 0) & ~solid & (w > .02)
    a[rim, :3] = src[rim]
    return Image.fromarray(a.round().clip(0, 255).astype(np.uint8))


def sheet(M, names, dst, q, alpha=88):
    """조각들을 가로 한 줄로. 칸 = [x, y, 폭, 높이, 발 x, 발 y] (시트 px)"""
    cells, x, hh, top = {}, 0, 0, 0
    ims = []
    for pose, n in names:
        m = M[n]
        im = clean(Image.open(m["path"]).convert("RGBA"))
        an, r = list(m["anchor"]), m["scale"] * UNIT * CP
        if "left" in m.get("front", ""):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            an[0] = im.width - an[0]
        bb = im.getbbox()
        c = im.crop(bb).resize((max(1, round((bb[2] - bb[0]) * r)), max(1, round((bb[3] - bb[1]) * r))), Image.LANCZOS)
        cells[pose] = [x, 0, c.width, c.height, round((an[0] - bb[0]) * r, 1), round((an[1] - bb[1]) * r, 1)]
        ims.append((c, x))
        x += c.width + 2
        hh = max(hh, c.height)
        a = np.asarray(im.getchannel("A")) > 128
        top = max(top, (an[1] - np.nonzero(a.any(1))[0][0]) * m["scale"] * UNIT)
    sh = Image.new("RGBA", (x, hh))
    for c, cx in ims:
        sh.paste(c, (cx, 0))
    n = webp(sh, dst, q, alpha=alpha)
    return {"w": x, "h": hh, "p": cells}, n, top


def characters(cuts):
    M = {}
    for cut in cuts:
        P = json.loads((cut / "MANIFEST.json").read_text(encoding="utf-8"))["pieces"]
        new = {k: {**v, "path": cut / v.get("file", f"{k}.png")} for k, v in P.items()}
        new = {k: v for k, v in new.items() if v["path"].exists()}
        if twice := sorted(set(M) & set(new)):
            sys.exit(f"두 폴더에 같은 이름의 조각이 있음: {twice[:5]}")
        M.update(new)
    pool = json.loads((REPO / "images" / "gemini" / "chars" / "pool.json").read_text(encoding="utf-8"))["pool"]
    want = [p["id"] for p in pool]
    out, sizes = {}, {}
    for c in want + ["bard"]:
        if f"stand_{c}" not in M:
            continue
        s, n, tall = sheet(M, [("stand", f"stand_{c}")], OUT / "chars" / f"{c}_s.webp", 86)
        e = {"tall": round(tall, 3), "s": s}
        sizes[f"{c}_s"] = n
        walk = [(f"{k}_{i}", f"{k}_{c}_{i}") for k in ("walkf", "walkb") if all(f"{k}_{c}_{i}" in M for i in range(4)) for i in range(4)]
        if walk:
            e["w"], sizes[f"{c}_w"], _ = sheet(M, walk, OUT / "chars" / f"{c}_w.webp", 84)
        acts = []
        for k in sorted(M):
            m = re.fullmatch(rf"act_([a-z]+)_{c}_(\d)", k) or (re.fullmatch(r"bard_([a-z_]+?)(?:_(\d))?", k) if c == "bard" else None)
            if m and m.group(1) not in DROP:
                acts.append((f"{m.group(1)}_{m.group(2) or 0}", k))
        if acts and c == "bard":
            e["a"], sizes[f"{c}_a"], _ = sheet(M, acts, OUT / "chars" / f"{c}_a.webp", 84)
        elif acts:   # a.f = 동작마다 그 장의 [폭, 높이], a.p = 칸(자리는 그 장 안에서)
            e["a"] = {"f": {}, "p": {}}
            for act in sorted({p.rsplit("_", 1)[0] for p, _ in acts}):
                sh, n, _ = sheet(M, [x for x in acts if x[0].rsplit("_", 1)[0] == act], OUT / "chars" / f"{c}_a_{act}.webp", 84)
                e["a"]["f"][act] = [sh["w"], sh["h"]]
                e["a"]["p"].update(sh["p"])
                sizes[f"{c}_a"] = sizes.get(f"{c}_a", 0) + n
            roll = [f"roll_{c}_{i}" for i in range(4)]
            if all(k in M for k in roll):
                sh, sizes[f"{c}_a_roll"], _ = sheet(M, [(f"roll_{i}", k) for i, k in enumerate(roll)], OUT / "chars" / f"{c}_a_roll.webp", 84)
                e["a"]["f"]["roll"] = [sh["w"], sh["h"]]
                e["a"]["p"].update(sh["p"])
                hands = [[(M[k]["hand"][j] - M[k]["anchor"][j]) * M[k]["scale"] * UNIT for k in roll] for j in (0, 1)]   # 손: 발 자리에서 몇 m(화면 기준 오른쪽, 아래)
                if max(max(v) - min(v) for v in hands) > .04:
                    sys.exit(f"{c}: 미는 네 칸의 손 자리가 서로 너무 다름 {hands}")
                e["h"] = [round(sum(v) / 4, 2) for v in hands]
        out[c] = e
    ball = [M.get(f"ball_{i}") for i in range(4)]
    if all(ball):
        sizes["snow_ball"] = snow_ball(ball)
    else:
        for e in out.values():        # 공이 없으면 굴리지 않는다
            if e.pop("h", None):
                del e["a"]["f"]["roll"]
                e["a"]["p"] = {k: v for k, v in e["a"]["p"].items() if not k.startswith("roll_")}
    return out, sizes, [c for c in want if c not in out]


# 상인이 하는 동작. 건네기(give)와 고마워하기(thanks) 조각도 폴더에 있지만 안 묶는다: 실제 거래가 없는데 있었던 것처럼 보인다
VENDOR_ACTS = ["call", "show", "doze"]


# 순찰대원이 하는 동작: 지나가며 인사, 받아 적기, 둘러보기, 끄덕이기
PATROL_ACTS = ["salute", "write", "look", "nod"]
# 밤과 비의 걷기, 날씨 따라 섞는 동작. 없으면 화면이 평소 걷기와 있는 동작으로 대신한다. 손전등을 든 칸은 조각마다 lens(렌즈 가운데), aim(비추는 쪽, 도: 오른쪽이 0, 아래로 +), lens_visible(렌즈가 이쪽을 보나)
PATROL_MORE = {"walkflashf": 4, "walkflashb": 4, "flash": 2, "walkrainf": 4, "walkrainb": 4, "whistle": 2, "guide": 2, "stretch": 2, "cocoa": 2}


# 밤 차림은 걸음 두 장과 살펴보기 한 장을 다 받아야 해서, 셋이 60 KB 안이 되게 조금 더 눌러 담는다(12-29: 65.0 → 59.3 KB, 화질 차 1.3dB 안)
PATROL_Q = {"walkflashf": 75, "walkflashb": 75, "flash": 75}


def patrol(cut, final):
    """순찰대원: 상인처럼 이웃의 칸 줄과 따로 제 칸을 들고 있다. 아직 없는 걷기나 동작은 빼고 묶는다(화면은 선 모습으로 대신한다). --final 이면 하나라도 모자랄 때 멈춘다"""
    M = {k: {**v, "path": cut / v.get("file", f"{k}.png")} for k, v in json.loads((cut / "MANIFEST.json").read_text(encoding="utf-8"))["pieces"].items()}
    walk = [(f"{k}_{i}", f"{k}_patrol_{i}") for k in ("walkf", "walkb") for i in range(4)]
    acts = {a: [(f"{a}_{i}", f"act_{a}_patrol_{i}") for i in (0, 1)] for a in PATROL_ACTS}
    more = {a: [(f"{a}_{i}", f"{a}_patrol_{i}" if a.startswith("walk") else f"act_{a}_patrol_{i}") for i in range(n)] for a, n in PATROL_MORE.items()}
    miss = [n for n in ["stand_patrol"] + [n for _, n in walk] + [n for v in acts.values() for _, n in v] if n not in M or not M[n]["path"].exists()]
    if miss and (final or "stand_patrol" in miss):
        sys.exit(f"순찰대원 조각이 모자람: {miss}")
    print("아직 없는 조각:", miss or "없음")
    for f in (OUT / "chars").glob("patrol_*.webp"):
        f.unlink()
    sizes, e = {}, {"a": {"f": {}, "p": {}}}
    e["s"], sizes["s"], tall = sheet(M, [("stand", "stand_patrol")], OUT / "chars" / "patrol_s.webp", 86)
    e["tall"] = round(tall, 3)
    if not any(n in miss for _, n in walk):
        e["w"], sizes["w"], _ = sheet(M, walk, OUT / "chars" / "patrol_w.webp", 80)      # 걸음 한 장(선 모습과 합쳐 60 KB 안)
    gone = [a for a, v in more.items() if any(n not in M or not M[n]["path"].exists() for _, n in v)]
    print("아직 없는 덧모습:", gone or "없음")
    acts.update({a: v for a, v in more.items() if a not in gone})
    for a, names in acts.items():
        if any(n in miss for _, n in names):
            continue
        if any("lens" in M[n] for _, n in names):          # 렌즈: 발에서 몇 m(화면 기준 오른쪽, 아래)와 비추는 쪽
            if not all("lens" in M[n] and "aim" in M[n] for _, n in names):
                sys.exit(f"{a}: 칸마다 lens 와 aim 이 있어야 함")
            e.setdefault("l", {})[a] = [[round((M[n]["lens"][j] - M[n]["anchor"][j]) * M[n]["scale"] * UNIT, 3) for j in (0, 1)] + [M[n]["aim"], int(M[n].get("lens_visible", True))] for _, n in names]
        sh, sizes[f"a_{a}"], _ = sheet(M, names, OUT / "chars" / f"patrol_a_{a}.webp", PATROL_Q.get(a, 80))
        e["a"]["p"].update(sh["p"])
    return {**pack_vendor(e), **({"l": e["l"]} if "l" in e else {})}, sizes


def pack_vendor(e) -> dict:
    """상인은 이웃의 칸 줄(pack 의 cells)과 따로, 저마다 제 칸을 [폭, 높이, 발 x, 발 y] 로 이어 적는다: 상인만 다시 묶어도 이웃 칸이 안 바뀐다"""
    row, acts = lambda *cells: [v for q in cells for v in q[2:]], {}
    for k, q in e["a"]["p"].items():
        acts.setdefault(k.rsplit("_", 1)[0], []).append(q)
    return {"tall": e["tall"], "s": row(e["s"]["p"]["stand"]), **({"w": row(*e["w"]["p"].values())} if "w" in e else {}), "a": {n: row(*q) for n, q in acts.items()}}


def vendors(cut):
    """노점 상인: 선 모습과 동작(두 칸씩)을 이웃과 같은 배율로 묶고, 자리와 발자국을 적는다"""
    M = {k: {**v, "path": cut / v["file"]} for k, v in json.loads((cut / "MANIFEST.json").read_text(encoding="utf-8"))["pieces"].items()}
    for f in (OUT / "chars").glob("vendor_*.webp"):
        f.unlink()
    G, out, sizes, r1 = geo.load("west"), [], {}, lambda v: round(v, 1)
    for v in geo.vendors(G):
        c = f"vendor_{v['id']}"
        s, sizes[f"{c}_s"], tall = sheet(M, [("stand", f"stand_{c}")], OUT / "chars" / f"{c}_s.webp", 86)
        e = {"tall": round(tall, 3), "s": s, "a": {"f": {}, "p": {}}}
        for act in VENDOR_ACTS:
            sh, sizes[f"{c}_a_{act}"], _ = sheet(M, [(f"{act}_{i}", f"act_{act}_{c}_{i}") for i in (0, 1)], OUT / "chars" / f"{c}_a_{act}.webp", 84)
            e["a"]["f"][act] = [sh["w"], sh["h"]]
            e["a"]["p"].update(sh["p"])
        out.append({"id": v["id"], "at": [r1(q) for q in geo.px(G, *v["c"])], "foot": [[r1(q) for q in geo.px(G, *p)] for p in v["poly"]], "c": pack_vendor(e)})
    return out, sizes


# 골드 건네기를 보여 주는 빵 가게 간식(motion-and-map.md 6.8): 1골드 쿠키, 2골드 붕어빵, 3골드 이상 조각 케이크
SNACKS, SNACK_PX = ["cookies", "bungeoppang", "cake"], 96


def snacks(cut):
    """그림 둘레의 빈 데를 잘라 정사각 칸 바닥에 붙인다. 화면에서 바닥이 발끝 줄에 닿는다"""
    sizes = {}
    (OUT / "snack").mkdir(exist_ok=True)
    for n in SNACKS:
        im = Image.open(cut / f"item_bear_{n}.png").convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox())
        k = SNACK_PX / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        cell = Image.new("RGBA", (SNACK_PX, SNACK_PX))
        cell.paste(im, ((SNACK_PX - im.width) // 2, SNACK_PX - im.height))
        cell.save(OUT / "snack" / f"{n}.webp", quality=86, method=6)
        sizes[n] = (OUT / "snack" / f"{n}.webp").stat().st_size
    return sizes


# 우산 조각의 배율(이웃의 걷기 조각과 같다. 폴더의 MANIFEST 에는 scale 이 없다)
UMB_SCALE = .6195


def umbrellas(cuts):
    """비 오는 날 우산 든 모습: standumb_<누구>, walkumbf_<누구>_0~3, walkumbb_<누구>_0~3. 틀 크기와 발 자리는 조각마다 다르니 MANIFEST 를 따른다.
    이웃의 다른 칸과 따로 적는다(<iso-umb>): 우산만 다시 묶어도 지도 줄이 안 바뀐다. 칸은 캐릭터마다 선 모습, 앞걸음 넷, 뒷걸음 넷"""
    M = {}
    for cut in cuts:
        for k, v in json.loads((cut / "MANIFEST.json").read_text(encoding="utf-8"))["pieces"].items():
            if re.match(r"(standumb|walkumb[fb])_", k):
                M[k] = {"scale": UMB_SCALE, **v, "path": cut / v.get("file", f"{k}.png")}
    for f in (OUT / "chars").glob("*_u[sw].webp"):
        f.unlink()
    # 비 오는 날에만 더 받는 그림이라 다른 칸보다 조금 더 눌러 담는다(세 배로 키워 봐도 차이가 거의 안 보임)
    who, cells, sizes = sorted(k[9:] for k in M if k.startswith("standumb_")), [], {}
    for c in who:
        s, sizes[f"{c}_us"], tall = sheet(M, [("standumb", f"standumb_{c}")], OUT / "chars" / f"{c}_us.webp", 82, 80)
        w, sizes[f"{c}_uw"], high = sheet(M, [(f"{k}_{i}", f"{k}_{c}_{i}") for k in ("walkumbf", "walkumbb") for i in range(4)], OUT / "chars" / f"{c}_uw.webp", 76, 75)
        if abs(high - tall) > .03:
            sys.exit(f"{c}: 걷는 우산과 선 우산의 높이가 다름 {tall:.3f} {high:.3f}")
        cells += [*s["p"].values(), *w["p"].values()]
    return {"who": " ".join(who), "cells": columns(cells)}, sizes


def read_map() -> dict:
    m = re.search(r"// <iso-map>[^\n]*\n\s*const ISO_MAP = (.*);\n", (REPO / "web" / "plaza.js").read_text(encoding="utf-8"))
    return json.loads(m.group(1)) if m else {}


def write_map(doc, tag="iso-map", name="ISO_MAP") -> int:
    # 비밀 검사가 이중 대괄호를 위키 링크로 읽지 않게 사이를 띄운다
    js = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).replace("[[", "[ [").replace("]]", "] ]")
    P = REPO / "web" / "plaza.js"
    src, n = re.subn(rf"(// <{tag}>[^\n]*\n)[^\n]*\n", lambda m: m.group(1) + f"  const {name} = " + js + ";\n", P.read_text(encoding="utf-8"), count=1)
    if n != 1:
        sys.exit(f"web/plaza.js 에 <{tag}> 줄이 없음")
    P.write_text(src, encoding="utf-8")
    return len(js.encode())


def snow_ball(cells):
    """눈덩이 네 칸을 같은 크기로 한 줄에. 칸은 지름에 꼭 맞는 정사각형, 사이는 2px"""
    d = round(2 * BALL_R * CP)
    sh = Image.new("RGBA", (4 * d + 6, d))
    for i, m in enumerate(cells):
        im = clean(Image.open(m["path"]).convert("RGBA"))
        ys, xs = np.nonzero(np.asarray(im.getchannel("A")) > 128)
        sh.paste(im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)).resize((d, d), Image.LANCZOS), (i * (d + 2), 0))
    return webp(sh, OUT / "chars" / "snow_ball.webp", 86)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bg", type=Path)
    ap.add_argument("--cut", type=Path, nargs="+")
    ap.add_argument("--umb", type=Path, nargs="+")
    ap.add_argument("--sprout", type=Path)
    ap.add_argument("--vendor", type=Path)
    ap.add_argument("--snack", type=Path)
    ap.add_argument("--patrol", type=Path)
    ap.add_argument("--seats", action="store_true")
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()
    if a.snack:
        print("간식 B:", snacks(a.snack))
        if not (a.bg or a.cut or a.vendor):
            return
    if a.umb:
        doc, sz = umbrellas(a.umb)
        print("우산 KB:", {k: round(v / 1000, 1) for k, v in sz.items()}, "합", round(sum(sz.values()) / 1000, 1), "· 우산 줄", write_map(doc, "iso-umb", "ISO_UMB"), "B")
        if not (a.bg or a.cut or a.vendor or a.seats):
            return
    seats = json.loads((geo.HERE / "layout" / "seats.json").read_text(encoding="utf-8"))
    was = read_map()
    if a.patrol:
        was["patrol"], sz = patrol(a.patrol, a.final)
        print("순찰대원 KB:", {k: round(v / 1000, 1) for k, v in sz.items()}, "합", round(sum(sz.values()) / 1000, 1), "· 지도", write_map(was), "B")
        return
    if a.seats:
        for d, q in was["districts"].items():
            q.update(seats[d], free=runs(seats[d]["free"]))
        print("자리표만 넣음 · 지도", write_map(was), "B")
        return
    if a.vendor and not (a.bg or a.cut):
        for d, q in was["districts"].items():
            q.update(seats[d], free=runs(seats[d]["free"]))
        was["vendors"], sz = vendors(a.vendor)
        print("상인 KB:", {k: round(v / 1000, 1) for k, v in sz.items()}, "합", round(sum(sz.values()) / 1000, 1), "· 지도", write_map(was), "B")
        return
    if not (a.bg and a.cut):
        ap.error("--bg 와 --cut 을 함께 주거나, --vendor 만 준다")
    r1 = lambda v: round(v, 1)
    doc, sizes = {"cp": CP, "districts": {}}, {}
    for d in ("west", "center", "east"):
        G = geo.load(d)
        L, T, pw, ph = G["pic"]
        have, atlas, boxes, (mw, mh), sz = backgrounds(d, a.bg, {"items": G["items"]})
        sizes.update(sz)
        s = pw / mw                       # 마스크 px → 장면 px
        items = []
        for it in G["items"]:
            b, at = boxes[it["n"]]
            items.append({"t": it["t"], "zone": it["zone"], "at": [r1(v) for v in geo.px(G, *it["c"])],
                          "box": [r1(L + b[0] * s), r1(T + b[1] * s), r1((b[2] - b[0]) * s), r1((b[3] - b[1]) * s)], "cell": list(at),
                          "foot": [[r1(v) for v in geo.px(G, *p)] for p in it["poly"]]})
        st = G["start"]
        doc["districts"][d] = {"k": round(G["k"], 3), "pic": [r1(v) for v in G["pic"]], "moods": have, "atlas": list(atlas), "cell": round(s, 5),
                               "start": {"span": round(st["span"] * G["k"], 1), "top": r1((st["top"] - G["view"][1]) * G["k"]), "x": r1((st["u"] - G["view"][0]) * G["k"])},
                               "floor": [[r1(v) for v in geo.px(G, *p)] for p in geo.floor(d)], "items": items,
                               "doors": [o and [[r1(v) for v in geo.px(G, *p)] for p in o] for o in geo.DOORS[d]],
                               "signs": [o and [r1(v) for v in geo.px(G, *o)] for o in geo.SIGNS[d]], **seats[d], "free": runs(seats[d]["free"])}
        if d == "west":
            doc["enter"] = [[r1(v) for v in geo.px(G, *p)] for p in geo.ENTER]
    if a.sprout:
        doc["sprout"], sz = sprouts(a.sprout, doc["districts"]["east"])
        sizes.update(sz)
    sizes["작은 그림 전부"] = small()
    for f in (OUT / "chars").glob("*_a*.webp"):   # 앞서 묶은 동작 장이 남지 않게
        if not f.name.startswith("vendor_"):
            f.unlink()
    (OUT / "chars" / "snow_ball.webp").unlink(missing_ok=True)
    chars, sz, miss = characters(a.cut)
    sizes.update(sz)
    doc["card"] = geo.CARD
    doc.update(pack(chars))
    if a.vendor:
        doc["vendors"], sz = vendors(a.vendor)
        sizes.update(sz)
    elif was.get("vendors"):          # 상인 폴더를 안 주면 앞에 묶은 상인을 그대로 둔다
        doc["vendors"] = was["vendors"]
    if was.get("patrol"):             # 순찰대원은 --patrol 로만 바꾼다
        doc["patrol"] = was["patrol"]
    js = write_map(doc)
    keep = {p.name for p in OUT.rglob("*.webp")}
    print("배경·조각·캐릭터 KB:", {k: round(v / 1000) for k, v in sizes.items()})
    print("지도", js, "B · 그림", len(keep), "장", round(sum(p.stat().st_size for p in OUT.rglob("*.webp")) / 1e6, 2), "MB")
    print("변형:", {d: v["moods"] for d, v in doc["districts"].items()})
    print("걷기 없는 캐릭터:", [c for c, e in chars.items() if "w" not in e] or "없음", "· 동작 있는 캐릭터:", [c for c, e in chars.items() if "a" in e] or "없음")
    print("선 모습이 없는 캐릭터:", miss or "없음")
    # 동작 대조: 가입 목록 캐릭터마다 공통 여덟 + 개성 둘, 동작마다 두 칸
    short = {c: e for c in chars if c != "bard" and (e := act_gaps(chars[c]))}
    print("동작이 모자란 캐릭터:", short or "없음", "· 동작", sum(len(e["a"]["f"]) for c, e in chars.items() if c != "bard" and "a" in e), "가지")
    if (miss or short) and a.final:
        sys.exit(1)


def pack(chars) -> dict:
    """화면이 받는 글자를 줄인다. 캐릭터마다 이름만 남기고(tall 키, w 걷기 칸 수, a = 동작 이름과 칸 수 「cheer2 doze2 …」, 이야기꾼은 동작이 한 장이라 b, h = 눈덩이를 미는 손 자리),
    칸은 모두 한 줄로 이어 [폭, 높이, 발 x × 10, 칸 아래 끝에서 발까지 × 10] 네 줄에 앞 칸과의 차이로 적는다. 순서는 선 모습, 걷기 앞 넷·뒤 넷, 동작들.
    칸은 장마다 2px 씩 띄워 붙어 있으니 칸 x 와 장 크기는 화면(web/plaza.js)이 셈한다"""
    out, cells = {}, []
    for c, e in chars.items():
        o = {"tall": e["tall"]}
        cells.append(e["s"]["p"]["stand"])
        if "w" in e:
            if [k for k in e["w"]["p"]] != [f"walk{d}_{i}" for d in "fb" for i in range(4)]:
                sys.exit("걷기는 앞뒤 네 칸씩이어야 함")
            o["w"] = 8
            cells += e["w"]["p"].values()
        if "a" in e:
            acts = {}
            for k, q in e["a"]["p"].items():
                acts.setdefault(k.rsplit("_", 1)[0], []).append(q)
            o["a" if "f" in e["a"] else "b"] = " ".join(f"{n}{len(q)}" for n, q in acts.items())
            cells += [q for v in acts.values() for q in v]
        if "h" in e:
            o["h"] = e["h"]
        out[c] = o
    return {"chars": out, "cells": columns(cells)}


def columns(cells) -> list:
    """칸들 → 네 줄 [폭, 높이, 발 x × 10, 칸 아래 끝에서 발까지 × 10], 앞 칸과의 차이로"""
    cols = [[q[2] for q in cells], [q[3] for q in cells], [round(q[4] * 10) for q in cells], [round((q[3] - q[5]) * 10) for q in cells]]
    return [[b - a for a, b in zip([0] + v, v)] for v in cols]


def runs(cells) -> list:
    """설 수 있는 칸(가로 16·세로 12px 격자)을 [첫 칸의 y] 뒤에 [줄, 첫 x ÷ 8, 이어진 칸 수] 로 이어 적는다. 화면(web/plaza.js)이 같은 순서로 푼다"""
    out = []
    for x, y in cells:
        if out and out[-1][0] == y and out[-1][1] + 16 * out[-1][2] == x:
            out[-1][2] += 1
        else:
            out.append([y, x, 1])
    y0 = cells[0][1]
    if any((y - y0) % 12 or x % 8 for y, x, _ in out):
        sys.exit("설 자리 칸이 격자에서 벗어남")
    return [y0] + [v for y, x, n in out for v in ((y - y0) // 12, x // 8, n)]


COMMON = ["cheer", "doze", "sit", "talk", "thanks", "wave", "wonder", "write"]


def act_gaps(e) -> list:
    """그 캐릭터에 없는 것: 공통 여덟, 개성 둘, 두 칸"""
    have = e.get("a", {}).get("p", {})
    names = {k.rsplit("_", 1)[0] for k in have}
    return [n for n in COMMON if n not in names] + (["개성 둘"] if len(names - set(COMMON)) < 2 else []) + [f"{n} 두 칸" for n in names - {"roll"} if f"{n}_0" not in have or f"{n}_1" not in have]


def small():
    """명단·이야기·계기판의 작은 그림: 같은 그림을 긴 변 160px webp 로(화면에서는 20~50px)"""
    G, n = REPO / "images" / "gemini", 0
    for d in ("chars/out", "icons/actions", "icons/reactions", "icons/events", "icons/dashboard", "icons/elements"):
        for f in sorted((G / d).glob("*.png")):
            if not re.fullmatch(r"[a-z_]+", f.stem):
                continue
            im = Image.open(f).convert("RGBA")
            im.thumbnail((160, 160), Image.LANCZOS)
            n += webp(im, OUT / "small" / d / f"{f.stem}.webp", 84)
            if d in ("icons/actions", "icons/reactions"):          # 말풍선 몫(화면 20px)
                n += webp(im.resize((48, round(48 * im.height / im.width)), Image.LANCZOS), OUT / "small" / "bubble" / d[6:] / f"{f.stem}.webp", 88)
    return n


def sprouts(src, east):
    """씨앗함 앞 새싹 여섯 단계: 정원 배경에서 새싹 자리만 단계마다 다시 렌더한 네모. 변형 색은 배경의 그 자리 밝기 비로 맞춘다"""
    meta = json.loads((src / "sprout.json").read_text(encoding="utf-8"))
    fr, px = meta["rect"], meta["px"]                 # 화면 m 네모 [왼쪽, 위, 폭, 높이]
    full = {m: Image.open(OUT / "bg" / f"east_{m}.webp").convert("RGB") for m in east["moods"]}
    F, V, sizes = geo.load("east")["frame"], geo.load("east")["view"], {}
    names = ["seed", "sprout", "grown", "bloom", "rest", "wilt"]
    crop = {m: im.crop([round((fr[0] - F["lef"]) * 100), round((fr[1] - F["top"]) * 100), round((fr[0] - F["lef"] + fr[2]) * 100), round((fr[1] - F["top"] + fr[3]) * 100)]) for m, im in full.items()}
    w, h = crop["day"].size
    edge = Image.new("L", (w, h), 0)
    edge.paste(255, (5, 5, w - 5, h - 5))
    edge = edge.filter(ImageFilter.GaussianBlur(2.2))
    bl = lambda im: np.asarray(im.filter(ImageFilter.GaussianBlur(9))).astype(float) + 1
    for m, base in crop.items():
        at = Image.new("RGBA", (w * 6, h))
        for i, n in enumerate(names):
            p = Image.open(src / f"{n}.png").convert("RGB").resize((w, h), Image.LANCZOS)
            q = np.asarray(p).astype(float) * (bl(base) / bl(crop["day"]))
            c = Image.fromarray(q.clip(0, 255).astype(np.uint8)).convert("RGBA")
            c.putalpha(edge)
            at.paste(c, (i * w, 0))
        sizes[f"sprout {m}"] = webp(at, OUT / "occ" / f"sprout_{m}.webp", 88)
    k = geo.W / V[2]
    return {"names": names, "box": [round((fr[0] - V[0]) * k, 1), round((fr[1] - V[1]) * k, 1), round(fr[2] * k, 1), round(fr[3] * k, 1)]}, sizes


if __name__ == "__main__":
    main()
