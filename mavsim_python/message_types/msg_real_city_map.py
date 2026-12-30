"""
msg_real_city_map
    - chapter 44: a district of a real city, from the building footprints of
      OpenStreetMap (worlds/<key>.npz, made once by tools/make_real_city.py;
      nothing is fetched here). It answers the same questions as the invented
      city (msg_city_map), so the planners and missions run on it unchanged.

    Coordinates are north-east (m) from the south-west corner of the district.
    The ground is flat and every roof is flat.

    Two descriptions of the same buildings are kept:
      - the footprints themselves (polygons with a height): what is drawn, and
        what a flight is judged against (exact_height, clearance);
      - a 1 m grid of roof heights made from them: what the planner reads
        (height_at, max_height_along). A cell is as high as the highest
        footprint that touches it, so the grid is never lower than the
        footprints and at most one cell fatter.

    © OpenStreetMap contributors, Open Database Licence.
"""
import json
from pathlib import Path
import numpy as np
from scipy import ndimage

WORLDS = Path(__file__).resolve().parents[1] / 'worlds'
CELL = 1.0


def _inside(n, e, poly):
    """which of the points (n, e) are inside the polygon (rows of north, east)"""
    pn, pe = poly[:, 0], poly[:, 1]; qn, qe = np.roll(pn, -1), np.roll(pe, -1); n = np.asarray(n, float)[..., None]; e = np.asarray(e, float)[..., None]
    with np.errstate(divide='ignore', invalid='ignore'):
        cross = ((pe > e) != (qe > e)) & (n < (qn - pn) * (e - pe) / (qe - pe) + pn)
    return cross.sum(axis=-1) % 2 == 1


def _distance(n, e, poly):
    """horizontal distance from the point to the polygon's edge (m)"""
    a = poly; b = np.roll(poly, -1, axis=0); d = b - a; L2 = np.maximum((d ** 2).sum(axis=1), 1e-12); t = np.clip(((n - a[:, 0]) * d[:, 0] + (e - a[:, 1]) * d[:, 1]) / L2, 0.0, 1.0)
    return float(np.sqrt(((a[:, 0] + t * d[:, 0] - n) ** 2 + (a[:, 1] + t * d[:, 1] - e) ** 2).min()))


class MsgRealCityMap:
    def __init__(self, key, default_m=None):
        """default_m: stand the buildings without a tagged height or floor count at this height instead of 12 m (to see how much rests on that guess)"""
        z = np.load(WORLDS / f'{key}.npz'); self.meta = json.load(open(WORLDS / f'{key}.json', encoding='utf-8')); self.key = key; self.name = self.meta['name']; self.credit = self.meta['credit']
        xy, n = z['xy'].astype(float), z['n']                                                    # each read once: the file is compressed
        cut = np.concatenate(([0], np.cumsum(n))); self.polygons = [xy[cut[i]:cut[i + 1]] for i in range(len(n))]; self.heights = z['h'].astype(float); self.height_source = z['src']
        if default_m is not None: self.heights[self.height_source == 2] = float(default_m)
        M = int(round(float(self.meta['side_m']))); self.ground = np.zeros((M, M), np.uint8)                                                    # for the picture only: 1 water, 2 green, 3 road, 4 main road, 5 railway
        for kind, name in ((2, 'green'), (3, 'road'), (4, 'main_road'), (5, 'rail'), (1, 'water')): self.ground[np.unpackbits(z[name])[:M * M].reshape(M, M).astype(bool)] = kind
        self.city_width = float(self.meta['side_m']); self.block = 250.0; self.street = self.street_width = 20.0; self.farm_margin = 0.0; self.num_city_blocks = int(self.city_width / self.block)
        lo = np.array([p.min(axis=0) for p in self.polygons]); hi = np.array([p.max(axis=0) for p in self.polygons])
        self.b_min = np.column_stack((lo, np.zeros(len(lo)))); self.b_max = np.column_stack((hi, self.heights)); self.building_max_height = float(self.heights.max())
        self.trees = np.zeros((0, 3)); cache = WORLDS / 'cache' / f'{key}_grid.npy'                # the grid takes up to a minute to make: kept beside the data, not in the repository
        if default_m is not None: self._grid()
        elif cache.exists() and cache.stat().st_mtime >= (WORLDS / f'{key}.npz').stat().st_mtime: self.H = np.load(cache); self.N = self.H.shape[0]
        else: self._grid(); cache.parent.mkdir(exist_ok=True); np.save(cache, self.H)
        self._index(); self._dilated = {}; self.emergency_sites = self._open_ground()

    # ------------------------------------------------------------------ the grid the planner reads
    def _grid(self):
        N = int(round(self.city_width / CELL)); H = np.zeros((N, N), np.float32); self.N = N
        for poly, h in zip(self.polygons, self.heights):
            i0, j0 = np.maximum(np.floor(poly.min(axis=0) / CELL).astype(int), 0); i1, j1 = np.minimum(np.floor(poly.max(axis=0) / CELL).astype(int), N - 1)
            if i1 < i0 or j1 < j0: continue
            ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing='ij'); m = _inside((ii + 0.5) * CELL, (jj + 0.5) * CELL, poly)          # cells whose centre is inside
            a = poly / CELL; b = np.roll(a, -1, axis=0)
            for (x0, y0), (x1, y1) in zip(a, b):                                                                                                          # and every cell an edge passes through
                ts = [np.array([0.0, 1.0])]
                if x1 != x0: g = np.arange(np.floor(min(x0, x1)) + 1, np.ceil(max(x0, x1))); ts.append((g - x0) / (x1 - x0))
                if y1 != y0: g = np.arange(np.floor(min(y0, y1)) + 1, np.ceil(max(y0, y1))); ts.append((g - y0) / (y1 - y0))
                t = np.sort(np.clip(np.concatenate(ts), 0.0, 1.0)); t = np.concatenate((t, 0.5 * (t[1:] + t[:-1]))); ci = np.floor(x0 + t * (x1 - x0)).astype(int) - i0; cj = np.floor(y0 + t * (y1 - y0)).astype(int) - j0
                ok = (ci >= 0) & (ci <= i1 - i0) & (cj >= 0) & (cj <= j1 - j0); m[ci[ok], cj[ok]] = True
            view = H[i0:i1 + 1, j0:j1 + 1]; np.maximum(view, np.where(m, h, 0.0).astype(np.float32), out=view)
        self.H = H

    def _index(self, size=50.0):
        """which footprints lie near each 50 m square, for the exact questions"""
        self._bucket = size; n = int(np.ceil(self.city_width / size)); self._cells = [[[] for _ in range(n)] for _ in range(n)]
        for k in range(len(self.polygons)):
            a = np.clip(np.floor(self.b_min[k, :2] / size).astype(int), 0, n - 1); b = np.clip(np.floor(self.b_max[k, :2] / size).astype(int), 0, n - 1)
            for i in range(a[0], b[0] + 1):
                for j in range(a[1], b[1] + 1): self._cells[i][j].append(k)

    def _near(self, n, e, reach):
        s = self._bucket; m = len(self._cells); out = set()
        for i in range(max(0, int((n - reach) // s)), min(m - 1, int((n + reach) // s)) + 1):
            for j in range(max(0, int((e - reach) // s)), min(m - 1, int((e + reach) // s)) + 1): out.update(self._cells[i][j])
        return out

    def _open_ground(self, least_radius=45.0, most=12):
        """the largest clear discs: no building within the radius. Greedy, largest first, not overlapping."""
        d = ndimage.distance_transform_edt(self.H <= 0.0) * CELL; edge = np.ones_like(d, bool); r0 = int(least_radius / CELL); edge[r0:-r0, r0:-r0] = False; d[edge] = 0.0; sites = []
        while len(sites) < most:
            i, j = np.unravel_index(int(np.argmax(d)), d.shape); r = float(d[i, j])
            if r < least_radius: break
            n, e = (i + 0.5) * CELL, (j + 0.5) * CELL; water = self.ground[i, j] == 1
            sites.append(dict(n=n, e=e, half_n=r * 0.7, half_e=r * 0.7, radius=r, kind='park', water=bool(water)))
            ii, jj = np.ogrid[:d.shape[0], :d.shape[1]]; d[(ii - i) ** 2 + (jj - j) ** 2 <= (2.0 * r / CELL) ** 2] = 0.0
        return sites

    # ------------------------------------------------------------------ the questions the planners ask
    def height_at(self, n, e):
        i, j = int(np.floor(n / CELL)), int(np.floor(e / CELL))
        return float(self.H[i, j]) if 0 <= i < self.N and 0 <= j < self.N else 0.0

    def _raised(self, margin):
        """the grid with every building made `margin` fatter (a square, so a little more than a disc)"""
        k = int(np.ceil(margin / CELL))
        if k not in self._dilated: self._dilated[k] = ndimage.maximum_filter(self.H, size=2 * k + 1, mode='constant', cval=0.0) if k > 0 else self.H
        return self._dilated[k]

    def max_height_along(self, p0_ne, p1_ne, margin=10.0):
        """highest roof within `margin` of the ground track p0 -> p1 (north, east)"""
        a = np.asarray(p0_ne, float); b = np.asarray(p1_ne, float); G = self._raised(margin); L = float(np.linalg.norm(b - a)); pts = a + np.outer(np.linspace(0.0, 1.0, max(1, int(L / CELL)) + 1), b - a)
        i = np.floor(pts[:, 0] / CELL).astype(int); j = np.floor(pts[:, 1] / CELL).astype(int); ok = (i >= 0) & (i < self.N) & (j >= 0) & (j < self.N)
        return float(G[i[ok], j[ok]].max()) if ok.any() else 0.0

    def in_building(self, n, e, up):
        return up < self.height_at(n, e)

    def segment_hits(self, p0, p1, margin=0.0):
        """True if the straight segment p0 -> p1 (NED) passes through a building made `margin` fatter and higher"""
        a = np.array([p0[0], p0[1], -p0[2]], float); b = np.array([p1[0], p1[1], -p1[2]], float); G = self._raised(margin); L = float(np.linalg.norm(b - a)); pts = a + np.outer(np.linspace(0.0, 1.0, max(1, int(L / CELL)) + 1), b - a)
        i = np.floor(pts[:, 0] / CELL).astype(int); j = np.floor(pts[:, 1] / CELL).astype(int); ok = (i >= 0) & (i < self.N) & (j >= 0) & (j < self.N)
        return bool(np.any(pts[ok, 2] < G[i[ok], j[ok]] + margin * (G[i[ok], j[ok]] > 0)))

    # ------------------------------------------------------------------ the exact questions, on the footprints (for judging and drawing)
    def exact_height(self, n, e):
        h = 0.0
        for k in self._near(n, e, 0.0):
            if self.heights[k] > h and self.b_min[k, 0] <= n <= self.b_max[k, 0] and self.b_min[k, 1] <= e <= self.b_max[k, 1] and _inside(n, e, self.polygons[k]): h = self.heights[k]
        return float(h)

    def clearance(self, n, e, up, reach=60.0):
        """distance from the point to the nearest building (m): to its wall if the point is below its roof, to its roof edge or roof if above; 0 inside one. At most `reach`; the ground counts (height above it)."""
        best = min(reach, max(up, 0.0))
        for k in self._near(n, e, reach):
            h = self.heights[k]; lo, hi = self.b_min[k, :2], self.b_max[k, :2]
            if n < lo[0] - best or n > hi[0] + best or e < lo[1] - best or e > hi[1] + best: continue
            d = 0.0 if _inside(n, e, self.polygons[k]) else _distance(n, e, self.polygons[k]); v = max(0.0, up - h); best = min(best, float(np.hypot(d, v)))
        return best

    def street_open(self, a, b):
        return False
