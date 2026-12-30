"""
real_city_viewer
    - chapter 44: 3D view of a district of a real city (msg_real_city_map):
      every OpenStreetMap footprint raised to its height and shaded by the
      sun, water, parks, roads and railways on the ground, and everything the
      city viewer of chapters 12 to 17 draws on top (aircraft, trail, planned
      path, RRT trees, goals).

    What is real: the outlines of the buildings and of the ground features,
    and the heights that are tagged. What is not: buildings without a tagged
    height stand at a floor count times 3.2 m or at 12 m; every roof is flat;
    the ground is flat; colours are chosen by height, not from the place.
    Beyond the edge of the district nothing is known, and it is left bare.

    Rendering frame: x = east, y = north, z = up.
    © OpenStreetMap contributors, Open Database Licence.
"""
import numpy as np
import pyqtgraph.opengl as gl
from viewers.city_world_viewer import CityWorldViewer, SUN

GROUND = {0: (0.72, 0.71, 0.68), 1: (0.36, 0.52, 0.66), 2: (0.45, 0.63, 0.36), 3: (0.34, 0.35, 0.37), 4: (0.27, 0.28, 0.30), 5: (0.50, 0.44, 0.40)}      # paving, water, green, road, main road, railway
# facade colours by height (m): low stone and plaster, mid-rise concrete, towers of glass
FACADES = [(0.0, [(0.86, 0.82, 0.74), (0.80, 0.77, 0.71), (0.88, 0.85, 0.80), (0.74, 0.68, 0.60)]), (28.0, [(0.74, 0.74, 0.73), (0.66, 0.68, 0.70), (0.80, 0.78, 0.74)]),
           (75.0, [(0.50, 0.64, 0.78), (0.60, 0.71, 0.82), (0.42, 0.54, 0.68), (0.70, 0.76, 0.80), (0.56, 0.66, 0.70)])]


def triangulate(poly):
    """triangles (index triples) of a simple polygon, by clipping ears; a fan if that fails"""
    n = len(poly); area = 0.5 * float(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1])); idx = list(range(n)) if area > 0 else list(range(n))[::-1]; out = []
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); guard = 0
    while len(idx) > 3 and guard < 4 * n:
        guard += 1; m = len(idx)
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]; a, b, c = poly[i0], poly[i1], poly[i2]
            if cross(a, b, c) <= 1e-12: continue
            rest = [poly[j] for j in idx if j not in (i0, i1, i2)]
            if any(cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0 for p in rest): continue
            out.append((i0, i1, i2)); idx.pop(k); break
        else: break
    if len(idx) == 3: out.append(tuple(idx))
    elif len(idx) > 3: out += [(idx[0], idx[k], idx[k + 1]) for k in range(1, len(idx) - 1)]
    return out


class RealCityViewer(CityWorldViewer):
    def __init__(self, app, city, aircraft_colors, size=(1280, 720), plane_scale=5.0, title=None):
        super().__init__(app, city, aircraft_colors, size=size, plane_scale=plane_scale, title=title or f'{city.name} - footprints © OpenStreetMap contributors')

    def _add_ground(self, res=1.0):
        c = self.city; g = c.ground; rng = np.random.default_rng(7); img = np.zeros(g.shape + (3,))
        for k, col in GROUND.items(): img[g == k] = col
        img *= (1 + 0.025 * rng.standard_normal(g.shape))[..., None]
        ripple = 0.03 * np.sin(np.add.outer(np.arange(g.shape[0]) / 5.0, np.arange(g.shape[1]) / 9.0)); img[g == 1] *= (1 + ripple[g == 1])[:, None]
        rgba = np.concatenate((np.clip(img, 0, 1) * 255, 255 * np.ones(g.shape + (1,))), axis=2).astype(np.ubyte).transpose(1, 0, 2)          # image axes: east, north
        ground = gl.GLImageItem(rgba); ground.scale(res, res, 1); self.window.addItem(ground)
        W = c.city_width; far = 9000.0                                                                                                           # beyond the district: nothing known, a bare plate
        v = np.array([[-far, -far, -0.5], [W + far, -far, -0.5], [W + far, W + far, -0.5], [-far, W + far, -0.5]]); plate = gl.GLMeshItem(vertexes=v[[0, 1, 2, 0, 2, 3]].reshape(2, 3, 3), color=(0.80, 0.84, 0.87, 1.0), smooth=False, shader=None, glOptions='opaque')
        self.window.addItem(plate)

    def _add_buildings(self):
        c = self.city; rng = np.random.default_rng(3); tris, cols, lines = [], [], []; self.roof_heights = []
        for poly, h in zip(c.polygons, c.heights):
            pal = [p for lo, p in FACADES if h >= lo][-1]; base = np.array(pal[rng.integers(len(pal))]) * rng.uniform(0.93, 1.05); xy = poly[:, ::-1]                      # east, north
            a = xy; b = np.roll(xy, -1, axis=0); d = b - a; L = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9); area = 0.5 * float(np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])); sgn = 1.0 if area > 0 else -1.0
            nrm = sgn * np.column_stack((d[:, 1], -d[:, 0])) / L[:, None]; k = 0.62 + 0.46 * np.clip(nrm @ (SUN[:2] / np.hypot(*SUN[:2])), 0, 1) - 0.10 * np.clip(-(nrm @ (SUN[:2] / np.hypot(*SUN[:2]))), 0, 1)       # outward normals; lit on the sun's side, darker facing away
            for i in range(len(a)):
                top = np.clip(base * k[i], 0, 1); bot = top * 0.72                                                                                                   # darker towards the street
                p0, p1 = (a[i, 0], a[i, 1]), (b[i, 0], b[i, 1]); tris += [[(*p0, 0), (*p1, 0), (*p1, h)], [(*p0, 0), (*p1, h), (*p0, h)]]; cols += [[bot, bot, top], [bot, top, top]]
            roof = np.clip(np.array((0.60, 0.60, 0.61) if h >= 28 else (0.55, 0.50, 0.47)) * rng.uniform(0.92, 1.06) * (0.6 + 0.4 * SUN[2]) * 1.25, 0, 1)
            for t in triangulate(xy): tris.append([(xy[j, 0], xy[j, 1], h) for j in t]); cols.append([roof, roof, roof])
            self.roof_heights.append(h)
            if h >= 28:                                                                                                                                              # floor lines on the taller buildings
                ring = np.vstack((xy, xy[:1])); seg = np.repeat(ring, 2, axis=0)[1:-1]
                for z in np.arange(4.0, h - 1, 4.0): lines.append(np.column_stack((seg, np.full(len(seg), z))))
        V = np.array(tris, float); C = np.concatenate((np.array(cols, float), np.ones((len(cols), 3, 1))), axis=2)
        md = gl.MeshData(vertexes=V, vertexColors=C); self.window.addItem(gl.GLMeshItem(meshdata=md, smooth=False, shader=None, drawEdges=False, glOptions='opaque'))
        if lines:
            fl = gl.GLLinePlotItem(pos=np.vstack(lines), mode='lines', width=1, color=(0.16, 0.20, 0.26, 0.30), antialias=True); fl.setGLOptions('translucent'); self.window.addItem(fl)
        self.triangles = len(V)

    def _add_trees(self):
        pass
