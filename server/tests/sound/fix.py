"""소리 시험이 쓰는 가짜 소리. 진짜 음성·음악 파일은 리포에 넣지 않으니 여기서 만든다"""
from __future__ import annotations

import array
import json
import math


def box(kind: bytes, body: bytes) -> bytes:
    return (8 + len(body)).to_bytes(4, "big") + kind + body


def m4a(secs: float = 20.0, size: int = 4000, handler=b"soun", codec=b"mp4a", tracks: int = 1, brand=b"M4A ", extra=b"") -> bytes:
    """소리 트랙 하나짜리 MP4 의 뼈대(내용은 0). 서버 검사는 상자 구성·트랙 종류·길이만 본다"""
    u = lambda n, w=4: int(n).to_bytes(w, "big")   # noqa: E731
    mdhd = box(b"mdhd", u(0) + u(0) * 2 + u(44100) + u(secs * 44100) + u(0))
    hdlr = box(b"hdlr", u(0) * 2 + handler + bytes(12) + b"\0")
    stbl = box(b"stbl", box(b"stsd", u(0) + u(1) + box(codec, bytes(28))))
    trak = box(b"trak", box(b"mdia", mdhd + hdlr + box(b"minf", stbl)))
    return box(b"ftyp", brand + u(0) + brand) + box(b"moov", box(b"mvhd", bytes(100)) + trak * tracks) + extra + box(b"mdat", bytes(size))


def wav(parts, ch: int = 1, rate: int = 16000, vol: int = 9000) -> bytes:
    """[(헤르츠, 초)…] 를 이어 붙인 소리. 시험용 브라우저가 바로 튼다(AAC 를 못 트는 크로미움이라 m4a 대신)"""
    a = array.array("h")
    for hz, s in parts:
        for i in range(int(rate * s)):
            a.extend([int(vol * math.sin(2 * math.pi * hz * i / rate))] * ch)
    d = a.tobytes()
    le = lambda n, w: n.to_bytes(w, "little")   # noqa: E731
    return b"RIFF" + le(36 + len(d), 4) + b"WAVEfmt " + le(16, 4) + le(1, 2) + le(ch, 2) + le(rate, 4) + le(rate * ch * 2, 4) + le(ch * 2, 2) + le(16, 2) + b"data" + le(len(d), 4) + d


def envelope(head: dict, blob: bytes) -> bytes:
    return json.dumps(head).encode() + b"\n" + blob
