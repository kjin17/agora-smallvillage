"""입체 무대(2026-12-26)에서 다른 시험들이 같이 쓰는 도구.

폰의 시작 화면은 동네 전체가 아니라 가운데 13 m 쯤이다(이름표 11px 가 읽히게). 그래서 「폰에서 그 자리를 한 번 두드린다」 시험은
관람자가 하듯 그 자리로 화면을 옮겨 키운 다음, 보이는 이름표(없으면 물건 그림)를 두드린다. 두드린 뒤 열리는 창의 판정은 앞 판 그대로다."""

REVEAL_JS = """(k) => { const its = Plaza.stats().iso.items.filter((i) => i.zone === k), it = its[its.length - 1], [l, t, w, h] = it.box;
  Plaza.zoom.set(1.7, l + w / 2, t + h / 2 - 20); }"""
POINT_JS = """(k) => { const wr = document.getElementById('pzWrap').getBoundingClientRect(), out = [];
  for (const sel of ['.pz-zone', '.pz-occ']) for (const e of document.querySelectorAll(`#pzThings ${sel}[data-zone="${k}"], #pzThings ${sel}[data-place="${k}"]`)) {
    if (getComputedStyle(e).visibility === 'hidden') continue; const r = e.getBoundingClientRect();
    for (const [fx, fy] of [[.5, .5], [.3, .5], [.7, .5], [.5, .3], [.5, .75]]) { const x = r.left + r.width * fx, y = r.top + r.height * fy;
      if (x < wr.left + 4 || x > wr.right - 4 || y < wr.top + 4 || y > wr.bottom - 4) continue; const q = document.elementFromPoint(x, y);
      if (q && q.closest(`[data-zone="${k}"], [data-place="${k}"]`)) return [x, y, sel]; } }
  return null; }"""


_MASKS: dict = {}


def covered(item: str, d: str, box) -> float:
    """세계 좌표 네모가 그 물건의 보이는 그림(마스크)을 얼마나 덮나, 0~1. item = 렌더 이름(arch, tree …), 같은 이름이 여럿이면 가장 많이 덮인 것"""
    import importlib.util

    import numpy as np
    from PIL import Image

    from ..harness import REPO
    if d not in _MASKS:
        spec = importlib.util.spec_from_file_location("iso_geo", REPO / "images" / "iso" / "geo.py")
        geo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(geo)
        _MASKS[d] = (geo.load(d), np.asarray(Image.open(geo.HERE / "mask" / f"{d}.png")) // 12)
    G, m = _MASKS[d]
    s, x0 = m.shape[1] / G["pic"][2], {"west": -1376, "center": 0, "east": 1376}[d]
    a, b, c, e = [max(0, round(v * s)) for v in (box[0] - x0 - G["pic"][0], box[1] - G["pic"][1], box[2] - x0 - G["pic"][0], box[3] - G["pic"][1])]
    return max((float((m[b:e, a:c] == it["n"]).sum() / (m == it["n"]).sum()) for it in G["items"] if it["t"] == item), default=0.)


def reveal(pg, key):
    """그 구역·장소로 화면을 옮기고 두드릴 화면 자리 [x, y, 무엇] 을 준다. 없으면 None"""
    pg.evaluate(REVEAL_JS, key)
    pg.wait_for_timeout(500)
    return pg.evaluate(POINT_JS, key)


def tap(pg, key) -> bool:
    p = reveal(pg, key)
    if p:
        pg.touchscreen.tap(p[0], p[1])
    return bool(p)


def occ_ready(pg, d: str) -> list:
    """그 동네 배경과 가림 조각 그림이 실제로 읽히나: [배경 폭, 조각 폭]"""
    return pg.evaluate(r"""async (d) => { const bg = document.querySelector(`#pzStage .pz-dist[data-d="${d}"] .pz-bg`), u = getComputedStyle(document.getElementById('pzStage')).getPropertyValue(`--occ-${d}`).match(/url\("?([^")]+)/);
      const w = u && await new Promise((ok) => { const i = new Image(); i.onload = () => ok(i.naturalWidth); i.onerror = () => ok(0); i.src = u[1]; }); return [bg.complete ? bg.naturalWidth : 0, w || 0]; }""", d)
