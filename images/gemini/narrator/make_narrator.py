"""이야기꾼 동작 그림 만들기: 원본(360×360 투명 PNG, 리포 밖)을 관전 화면 크기로 줄여 WebP 로 넣는다.

  python3 images/gemini/narrator/make_narrator.py --src <원본 out 폴더>

- 원본은 읽기만 한다. 넣는 것은 아래 POSES 여섯. 언제 어느 그림인지는 docs/spec/snapshot-plaza.md 6절 표
- **발끝 맞추기.** 원본은 음표·펼친 팔까지 넣어 가운데를 잡아서 발 자리가 그림마다 옆으로 21px(360 기준)까지 다르다. 그대로 바꿔 끼우면
  몸이 옆으로 튄다. 몸(가장 큰 덩어리)의 발(아래 6%) 가운데를 캔버스 가운데(180)로, 발바닥을 348(= 360 − 여백 12)로 옮긴 뒤 줄인다
- 크기 240×240(이웃 표정과 같음. 화면의 서 있는 키가 최대 약 110px 이라 2배 기준). 메타데이터는 안 싣고, 다 쓴 뒤 RIFF 청크를 다시 읽어 확인한다
- 주소의 ?v= 는 서버 판번호(코드 + images/gemini 전체 해시)라 그림을 갈면 저절로 바뀐다
"""
from __future__ import annotations

import argparse
import struct
import sys
from collections import deque
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
POSES = ("n1_sing", "n2_sing_big", "n3_hum", "n4_tell", "n5_whisper", "n6_wow")
CANVAS, PAD, SIZE, QUALITY = 360, 12, 240, 82
PICTURE_CHUNKS = {b"VP8X", b"VP8 ", b"VP8L", b"ALPH"}


def riff_chunks(p: Path) -> list[bytes]:
    b = p.read_bytes()
    if b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        raise ValueError(f"{p}: WebP 아님")
    out, i = [], 12
    while i + 8 <= len(b):
        tag, n = b[i:i + 4], struct.unpack("<I", b[i + 4:i + 8])[0]
        out.append(tag)
        i += 8 + n + (n & 1)
    return out


def body_box(im: Image.Image, cut: int = 60) -> tuple[set, tuple[int, int, int, int]]:
    """가장 큰 덩어리(몸)의 점들과 상자. 떨어진 음표·반짝이는 빠진다"""
    a, (w, h) = im.getchannel("A").load(), im.size
    left, best = {(x, y) for y in range(h) for x in range(w) if a[x, y] > cut}, set()
    while left:
        q = deque([left.pop()])
        got = {q[0]}
        while q:
            x, y = q.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in left:
                    left.remove(n)
                    got.add(n)
                    q.append(n)
        best = max(best, got, key=len)
    xs, ys = [p[0] for p in best], [p[1] for p in best]
    return best, (min(xs), min(ys), max(xs) + 1, max(ys) + 1)


def feet(im: Image.Image) -> tuple[float, int, int]:
    """(발 가운데 x, 발바닥 y, 몸 높이)"""
    pts, (_, y0, _, y1) = body_box(im)
    xs = [x for x, y in pts if y >= y1 - (y1 - y0) * 0.06]
    return (min(xs) + max(xs) + 1) / 2, y1, y1 - y0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="원본 폴더(n1_sing.png …)")
    src = Path(ap.parse_args(argv).src).expanduser()
    total = 0
    for name in POSES:
        im = Image.open(src / f"{name}.png").convert("RGBA")
        if im.size != (CANVAS, CANVAS):
            print(f"{name}: 캔버스 {im.size} ≠ {CANVAS}", file=sys.stderr)
            return 1
        fx, fy, h = feet(im)
        dx, dy = round(CANVAS / 2 - fx), CANVAS - PAD - fy
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        if x0 + dx < 0 or y0 + dy < 0 or x1 + dx > CANVAS or y1 + dy > CANVAS:
            print(f"{name}: 옮기면 잘린다 ({dx}, {dy})", file=sys.stderr)
            return 1
        moved = Image.new("RGBA", im.size, (0, 0, 0, 0))
        moved.paste(im, (dx, dy))
        # 투명 가장자리가 검게 번지지 않게 알파를 곱한 채로 줄인다
        small = moved.convert("RGBa").resize((SIZE, SIZE), Image.LANCZOS).convert("RGBA")
        out = HERE / f"{name}.webp"
        small.save(out, "WEBP", quality=QUALITY, method=6, alpha_quality=90, exif=b"", icc_profile=None)
        extra = [t.decode("latin-1") for t in riff_chunks(out) if t not in PICTURE_CHUNKS]
        if extra:
            print(f"{out}: 그림 아닌 청크 {extra}", file=sys.stderr)
            return 1
        total += out.stat().st_size
        print(f"{name}: 발 ({fx}, {fy}) 몸 높이 {h} → 옮김 ({dx}, {dy}) · {out.stat().st_size / 1024:.1f}KB")
    print(f"{len(POSES)}장 · {total / 1024:.0f}KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
