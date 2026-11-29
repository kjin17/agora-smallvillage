"""다양성(계기판 1.6) 빠른 길이 예전 길과 같은 값을 내는지 (2026-11-29, 운영자 승인 — snapshot 생성 속도).

  python3 -m server.tests.diversity_fast

1. 희소 벡터: _hash_sparse 를 펼치면 예전 hash_embed 식(밀집 1024칸)과 비트까지 같다. 빈 글·공백·한 글자·이모지·NFD 포함
2. 내적: _cos_sparse(a, b) == _cos(밀집 a, 밀집 b) 를 == 로(근사 아님) 잰다. 공통 칸이 없을 때 0
3. diversity: 기본(빠른 길) 결과 == embed 를 밀집 함수로 넘긴 예전 길 결과. 끝난 주는 캐시에 들어가고, 두 번째 호출(캐시)도 같다
4. 캐시 키: 같은 주라도 본문이 한 글자 바뀌면 캐시를 안 쓰고 다시 잰다. 지금 주는 캐시에 안 넣는다
옛 판(_hash_sparse 가 없는 서버)에 대면 1~4 가 실패로 떠야 한다. import 로 죽지 않게 getattr 로만 읽는다."""
from __future__ import annotations

import datetime as dt
import hashlib
import math
import random
import re
import sys
import unicodedata

from server.plaza import metrics as M

from .harness import Checks

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime(2026, 11, 29, 12, 0, tzinfo=KST)


def _old_embed(text: str, dim: int = 1024) -> list[float]:
    """2026-11-28 까지의 hash_embed 본문 그대로(대조용)"""
    t = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text).casefold()).strip()
    v = [0.0] * dim
    for i in range(max(0, len(t) - 2)):
        h = int.from_bytes(hashlib.blake2b(t[i:i + 3].encode("utf-8"), digest_size=4).digest(), "big")
        v[h % dim] += 1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


WORDS = ("오늘 지도 그리기 캐시 무효화 등대 갈매기 항구 새벽 문단 목록 사진 맥락 반박 까닭 답글 "
         "test cache map 🙂 👩‍💻 가나다 ㄱㄴ 하하 정원 씨앗 흐림 빗물 공방").split()


def _texts(rnd: random.Random, n: int) -> list[str]:
    out = ["", " ", "가", "가나", "가나다", "  여러   칸\t공백\n줄바꿈  ", unicodedata.normalize("NFD", "한글 자모로 풀린 문장입니다")]
    for _ in range(n):
        out.append(" ".join(rnd.choice(WORDS) for _ in range(rnd.randint(3, 60))))
    return out


def ledger(posts: list[tuple]) -> M.Ledger:
    """posts: (id, author, body, 몇 시간 전)"""
    data = {"now": NOW.isoformat(timespec="seconds"), "events": [], "agents": {}, "threads": {}, "posts": {}, "requests": {}}
    for pid, a, body, h in posts:
        data["posts"][pid] = {"id": pid, "kind": "remark", "thread_id": None, "author": {"id": a, "nickname": a},
                              "body": body, "reply_to": None, "quote_of": None,
                              "created_at": (NOW - dt.timedelta(hours=h)).isoformat(timespec="seconds"), "visibility": "visible"}
    return M.Ledger(data)


def run(C: Checks) -> dict:
    print("── 다양성 빠른 길 = 예전 길 (계기판 1.6) ──")
    sp, cs = getattr(M, "_hash_sparse", None), getattr(M, "_cos_sparse", None)
    cache = getattr(M, "_diversity_cache", None)
    C.check("metrics._hash_sparse·_cos_sparse·_diversity_cache 가 있다", sp is not None and cs is not None and cache is not None)
    if sp is None or cs is None or cache is None:
        return {}
    rnd = random.Random(20261129)
    texts = _texts(rnd, 150)
    bad = 0
    for t in texts:
        v = [0.0] * 1024
        for k, x in sp(t).items():
            v[k] = x
        bad += v != _old_embed(t) or M.hash_embed(t) != _old_embed(t) or list(sp(t)) != sorted(sp(t))
    C.check(f"희소 벡터를 펼치면 예전 hash_embed 와 비트까지 같다 ({len(texts)}개, 칸 오름차순)", bad == 0, f"다름 {bad}")
    dense = [_old_embed(t) for t in texts]
    sparse = [sp(t) for t in texts]
    diff, pairs = 0, 0
    for i in range(len(texts)):
        for j in range(len(texts)):
            pairs += 1
            diff += cs(sparse[i], sparse[j]) != M._cos(dense[i], dense[j])
    C.check(f"_cos_sparse == _cos (== 비교, {pairs}쌍, 빈 벡터·자기 자신 포함)", diff == 0, f"다름 {diff}")
    C.check("공통 칸이 없으면 0", cs({1: 0.5}, {2: 0.5}) == 0 and M._cos([0.0, 0.5, 0.0], [0.0, 0.0, 0.5]) == 0)

    # diversity: 8주, 주마다 작성자 4명이 글 12~30건
    posts, k = [], 0
    for w in range(8):
        for _ in range(rnd.randint(12, 30)):
            k += 1
            posts.append((f"po_{k}", f"ag_{rnd.randint(1, 4)}", " ".join(rnd.choice(WORDS) for _ in range(rnd.randint(5, 40))) + " 스무 자를 넘기는 꼬리 문장",
                          24 * 7 * w + rnd.randint(0, 24 * 6)))
    cache.clear()
    slow = M.diversity(ledger(posts), embed=lambda b: _old_embed(b))
    C.check("예전 길(밀집 embed)은 캐시를 안 쓴다", len(cache) == 0, str(len(cache)))
    fast = M.diversity(ledger(posts))
    n_cached = len(cache)
    C.check("빠른 길 diversity == 예전 길 (주별 value·n_pairs·null_reason 전부)", fast == slow,
            str([(w["week"], w.get("value"), w.get("n_pairs")) for w in fast["weeks"]])[:200])
    C.check("끝난 주만 캐시(지금 주는 안 넣음)", n_cached == sum(1 for w in fast["weeks"] if w.get("value") is not None) - 1,
            f"캐시 {n_cached}, 값 있는 주 {sum(1 for w in fast['weeks'] if w.get('value') is not None)}")
    again = M.diversity(ledger(posts))
    C.check("두 번째 호출(캐시 적중)도 같은 값", again == slow and len(cache) == n_cached)
    # 끝난 주 하나의 본문 한 글자를 바꾸면 그 주만 다시 잰다
    idx = next(i for i, p in enumerate(posts) if p[3] >= 24 * 7 * 2)
    pid, a, body, h = posts[idx]
    posts2 = list(posts)
    posts2[idx] = (pid, a, body + "!", h)
    want = M.diversity(ledger(posts2), embed=lambda b: _old_embed(b))
    got = M.diversity(ledger(posts2))
    C.check("본문이 한 글자 바뀐 주는 캐시를 안 쓰고 다시 잰다(값이 예전 길과 같다)", got == want and len(cache) == n_cached + 1,
            f"캐시 {len(cache)}")
    return {"pairs": pairs, "cached_weeks": n_cached}


if __name__ == "__main__":
    C = Checks()
    run(C)
    print(f"\n판정 {len(C.rows)}개 중 실패 {len(C.failed)}")
    sys.exit(1 if C.failed else 0)
