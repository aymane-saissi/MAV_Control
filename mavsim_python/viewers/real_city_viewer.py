"""
real_city_viewer
    - chapter 44: 3D view of a district of a real city (msg_real_city_map):
      every OpenStreetMap footprint raised to its height and shaded by the
      sun, water, parks, roads and railways on the ground, and everything the
      city viewer of chapters 12 to 17 draws on top (aircraft, trail, planned
      path, RRT trees, goals).

    What is real: the outlines of the buildings and of the ground features,
    and the heights that are tagged. What is not: buildings without a tagged
    height stand at a floor count times 3.2 m or at 12 m; the ground is flat.
    Everything that makes a building look like one is drawn by rule, not
    taken from the place: the windows (a grid by storey and bay), the colours
    (by height and by city), the shape of small roofs (hipped, with the peak
    at the building's height, never above it), the trees (scattered inside
    the real outlines of parks). Shadows fall on the ground only. Beyond the
    edge of the district nothing is known, and it is left in haze.

    Rendering frame: x = east, y = north, z = up.
    © OpenStreetMap contributors, Open Database Licence.
"""
import numpy as np
import pyqtgraph.opengl as gl
from pyqtgraph.opengl.GLGraphicsItem import GLGraphicsItem
from OpenGL import GL
from OpenGL.GL import shaders as glsl
from PIL import Image, ImageDraw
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


HAZE = (0.80, 0.85, 0.90)
VERT = """
varying vec3 wpos; varying vec3 nrm; varying vec4 tc; varying float dist;
void main() { wpos = gl_Vertex.xyz; nrm = gl_Normal; tc = gl_MultiTexCoord0; gl_FrontColor = gl_Color; dist = length((gl_ModelViewMatrix * gl_Vertex).xyz); gl_Position = ftransform(); }
"""
FRAG = """
varying vec3 wpos; varying vec3 nrm; varying vec4 tc; varying float dist;
uniform vec3 sun; uniform vec3 haze;
float hash(vec2 v) { return fract(sin(dot(v, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec3 base = gl_Color.rgb; float kind = tc.w, u = tc.x, h = tc.y, seed = tc.z, z = wpos.z; vec3 n = normalize(nrm); vec3 col = base;
  float lit = 0.50 + 0.68 * max(dot(n, sun), 0.0) - 0.06 * max(-dot(n.xy, normalize(sun.xy)), 0.0);
  vec3 sky = mix(vec3(0.78, 0.85, 0.93), vec3(0.42, 0.62, 0.90), clamp(z / 220.0, 0.0, 1.0));
  if (kind < 1.5) {                                   // masonry: a window in every bay of every storey, a shop front at street level, a cornice
    float fh = kind < 0.5 ? 3.1 : 3.4, bw = kind < 0.5 ? 2.4 : 3.0; float su = u / bw, sz = z / fh; float fx = fract(su), fy = fract(sz); vec2 cell = floor(vec2(su, sz)) + seed * 91.0;
    float fade = clamp(1.4 - 1.6 * max(fwidth(su), fwidth(sz)), 0.0, 1.0); float r = hash(cell);
    float win = step(0.24, fx) * step(fx, 0.76) * step(0.26, fy) * step(fy, 0.82) * step(z, h - 0.9) * step(fh, z);
    vec3 glass = mix(vec3(0.13, 0.16, 0.21), sky, 0.22 + 0.2 * r); if (r > 0.93) glass = vec3(0.95, 0.80, 0.52); if (r < 0.10) glass = vec3(0.80, 0.79, 0.74);
    float bar = win * (1.0 - step(0.015, abs(fx - 0.5))) * 0.6;                      // the bar down the middle of a casement
    col = mix(col, mix(glass, base * 1.08, bar), win * fade); col = mix(col, base * 0.72, step(0.24, fx) * step(fx, 0.76) * step(0.21, fy) * step(fy, 0.26) * step(fh, z) * fade);   // and the sill under it col = mix(col, base * 0.80, (1.0 - fade) * 0.45);
    if (z < fh) { float shop = step(0.08, fx) * step(fx, 0.92) * step(0.10, z / fh) * step(z / fh, 0.80); col = mix(col * 0.82, mix(vec3(0.12, 0.14, 0.17), sky, 0.25), shop * fade * 0.9); }
    if (z > h - 0.7) col = base * 1.10; col *= 0.985 + 0.03 * hash(floor(vec2(u / 6.0, z / fh)) + seed);
  } else if (kind < 2.5) {                            // curtain wall: glass panels between mullions, a spandrel at every floor, the sky in the glass
    float fh = 3.9, bw = 1.5; float su = u / bw, sz = z / fh; float fx = fract(su), fy = fract(sz); vec2 cell = floor(vec2(su, sz)) + seed * 57.0; float fade = clamp(1.4 - 1.6 * max(fwidth(su), fwidth(sz)), 0.0, 1.0); float r = hash(cell);
    vec3 glass = mix(base * 0.55, sky, 0.30 + 0.30 * clamp(z / max(h, 1.0), 0.0, 1.0)) * (0.90 + 0.18 * r); if (r > 0.965) glass = mix(glass, vec3(0.98, 0.86, 0.60), 0.7);
    float mull = 1.0 - step(0.07, fx) * step(fx, 0.93); float span = 1.0 - step(0.20, fy);
    col = mix(mix(glass, base * 0.55, 0.5), glass, fade); col = mix(col, base * 0.50, span * fade * 0.8); col = mix(col, vec3(0.80, 0.82, 0.84), mull * fade * 0.55);
    if (z > h - 1.2) col = vec3(0.78, 0.80, 0.82); if (z < 5.0) col *= 0.75;
    lit += 0.25 * pow(max(dot(reflect(-sun, n), normalize(vec3(0.3, 0.3, 0.9))), 0.0), 6.0);
  } else if (kind < 3.5) {                            // a flat roof: gravel, darker towards a parapet we cannot place, stains
    col = base * (0.97 + 0.05 * hash(floor(wpos.xy / 2.5))) * (0.95 + 0.08 * hash(floor(wpos.xy / 9.0) + seed)); lit = 0.74 + 0.40 * sun.z;
    vec2 g = wpos.xy / 6.5; vec2 cell = floor(g) + seed * 13.0; vec2 f = fract(g); float r = hash(cell); float fade = clamp(1.4 - 1.6 * max(fwidth(g.x), fwidth(g.y)), 0.0, 1.0);      // roof plant, by rule: units, skylights, a darker patch beside each as its shadow
    float sx = 0.25 + 0.3 * hash(cell + 3.1), sy = 0.25 + 0.3 * hash(cell + 7.7); float box = step(0.5 - sx * 0.5, f.x) * step(f.x, 0.5 + sx * 0.5) * step(0.5 - sy * 0.5, f.y) * step(f.y, 0.5 + sy * 0.5);
    float shd = step(0.5 - sx * 0.5 + 0.10, f.x) * step(f.x, 0.5 + sx * 0.5 + 0.10) * step(0.5 - sy * 0.5 + 0.12, f.y) * step(f.y, 0.5 + sy * 0.5 + 0.12);
    if (r > 0.72) { col = mix(col, col * 0.62, shd * fade); col = mix(col, r > 0.90 ? vec3(0.55, 0.66, 0.74) : (r > 0.81 ? vec3(0.80, 0.80, 0.78) : vec3(0.42, 0.43, 0.45)), box * fade); }
  } else if (kind < 4.5) {                            // a pitched roof: courses of slate or tile
    col = base * (0.90 + 0.12 * hash(floor(vec2(u * 2.0, z * 3.0)))) * (0.95 + 0.08 * fract(z * 2.2)); lit = 0.52 + 0.62 * max(dot(n, sun), 0.0);
  } else { col = base * (0.85 + 0.30 * hash(floor(wpos.xy * 1.5) + floor(z))); lit = 0.60 + 0.50 * max(dot(n, sun), 0.0); }
  if (kind < 2.5) lit *= 0.80 + 0.20 * smoothstep(0.0, 14.0, z);              // darker towards the street
  col *= lit; float f = 1.0 - exp(-dist / 9500.0); gl_FragColor = vec4(mix(col, haze, clamp(f, 0.0, 0.85)), 1.0);
}
"""


class CityMesh(GLGraphicsItem):
    """triangles with a position, a normal, a colour and four numbers for the shader (distance along the wall, the building's height, its seed, what kind of surface)"""
    def __init__(self, verts, normals, colors, tex):
        super().__init__(); self.v = np.ascontiguousarray(verts, np.float32); self.n = np.ascontiguousarray(normals, np.float32); self.c = np.ascontiguousarray(colors, np.float32); self.t = np.ascontiguousarray(tex, np.float32); self.prog = None; self.setGLOptions('opaque')

    def paint(self):
        self.setupGLState()
        if self.prog is None: self.prog = glsl.compileProgram(glsl.compileShader(VERT, GL.GL_VERTEX_SHADER), glsl.compileShader(FRAG, GL.GL_FRAGMENT_SHADER))
        GL.glUseProgram(self.prog); GL.glUniform3f(GL.glGetUniformLocation(self.prog, 'sun'), *[float(x) for x in SUN]); GL.glUniform3f(GL.glGetUniformLocation(self.prog, 'haze'), *HAZE); GL.glDisable(GL.GL_CULL_FACE)
        for state in (GL.GL_VERTEX_ARRAY, GL.GL_NORMAL_ARRAY, GL.GL_COLOR_ARRAY, GL.GL_TEXTURE_COORD_ARRAY): GL.glEnableClientState(state)
        try: GL.glVertexPointer(3, GL.GL_FLOAT, 0, self.v); GL.glNormalPointer(GL.GL_FLOAT, 0, self.n); GL.glColorPointer(3, GL.GL_FLOAT, 0, self.c); GL.glTexCoordPointer(4, GL.GL_FLOAT, 0, self.t); GL.glDrawArrays(GL.GL_TRIANGLES, 0, len(self.v))
        finally:
            for state in (GL.GL_VERTEX_ARRAY, GL.GL_NORMAL_ARRAY, GL.GL_COLOR_ARRAY, GL.GL_TEXTURE_COORD_ARRAY): GL.glDisableClientState(state)
            GL.glUseProgram(0)


# by city: the walls of low buildings, their pitched roofs
LOOK = dict(paris_la_defense=dict(low=[(0.90, 0.84, 0.70), (0.86, 0.80, 0.68), (0.93, 0.89, 0.78), (0.82, 0.74, 0.60)], roof=[(0.46, 0.50, 0.56), (0.50, 0.53, 0.58), (0.40, 0.43, 0.48)]),
            london_city=dict(low=[(0.70, 0.52, 0.40), (0.78, 0.74, 0.66), (0.62, 0.46, 0.36), (0.84, 0.82, 0.78), (0.72, 0.66, 0.56)], roof=[(0.33, 0.35, 0.38), (0.44, 0.34, 0.28), (0.38, 0.40, 0.42)]),
            tokyo_shinjuku=dict(low=[(0.84, 0.84, 0.82), (0.76, 0.76, 0.74), (0.88, 0.86, 0.80), (0.70, 0.72, 0.74), (0.80, 0.74, 0.66)], roof=[(0.36, 0.40, 0.48), (0.42, 0.42, 0.44), (0.48, 0.38, 0.32), (0.30, 0.42, 0.40)]))
MID = [(0.76, 0.76, 0.74), (0.68, 0.70, 0.72), (0.82, 0.80, 0.76), (0.72, 0.68, 0.62)]
GLASS = [(0.30, 0.50, 0.72), (0.42, 0.62, 0.80), (0.22, 0.36, 0.54), (0.58, 0.70, 0.76), (0.30, 0.56, 0.58), (0.20, 0.26, 0.34), (0.50, 0.44, 0.36)]


class RealCityViewer(CityWorldViewer):
    def __init__(self, app, city, aircraft_colors, size=(1280, 720), plane_scale=5.0, title=None):
        super().__init__(app, city, aircraft_colors, size=size, plane_scale=plane_scale, title=title or f'{city.name} - footprints © OpenStreetMap contributors')

    def _add_sky(self):
        md = gl.MeshData.sphere(rows=90, cols=180, radius=30000.); v = md.vertexes(); z = np.clip(v[:, 2] / 30000., 0, 1)
        colors = np.array(HAZE + (1,)) + (np.array([0.27, 0.50, 0.86, 1]) - np.array(HAZE + (1,))) * (z[:, None] ** 0.55)
        d = v / 30000.0; x, y = d[:, 0] / (d[:, 2] + 0.18), d[:, 1] / (d[:, 2] + 0.18); n = np.zeros(len(v)); rng = np.random.default_rng(11)                # clouds: a few octaves of waves on a flat layer overhead
        for k in range(1, 7): ph = rng.uniform(0, 6.28, 4); n += (np.sin(1.3 * k * x + ph[0] + 1.7 * np.sin(0.9 * k * y + ph[1])) * np.sin(1.1 * k * y + ph[2] + 1.3 * np.sin(0.7 * k * x + ph[3]))) / k
        cloud = np.clip((n - 0.25) * 1.6, 0, 1) * np.clip((z - 0.03) * 9.0, 0, 1) * np.clip(1.6 - 1.2 * z, 0.35, 1); colors[:, :3] = colors[:, :3] * (1 - 0.85 * cloud[:, None]) + 0.85 * cloud[:, None] * np.array([0.98, 0.98, 0.99]) * (0.90 + 0.10 * np.clip(n, 0, 1))[:, None]
        colors[v[:, 2] < 0] = HAZE + (1,); md.setVertexColors(colors)
        sky = gl.GLMeshItem(meshdata=md, smooth=True, shader=None, glOptions='opaque'); sky.translate(self.city.city_width / 2, self.city.city_width / 2, -50); self.window.addItem(sky)

    def _add_ground(self, res=1.0):
        c = self.city; g = c.ground; rng = np.random.default_rng(7); img = np.zeros(g.shape + (3,)); N = g.shape[0]
        for k, col in GROUND.items(): img[g == k] = col
        ii, jj = np.indices(g.shape)
        img[g == 0] *= (0.985 + 0.03 * (((ii // 2 + jj // 2) % 2)[g == 0]))[:, None]                                                                    # paving slabs
        centre = (g == 4) & ((ii + jj) % 9 < 4) & (rng.random(g.shape) < 0.10); img[centre] = (0.80, 0.80, 0.76)                                          # worn road markings
        img[g == 2] *= (0.88 + 0.24 * rng.random(g.shape)[g == 2])[:, None]
        ripple = 0.05 * np.sin(np.add.outer(np.arange(N) / 4.0, np.arange(N) / 9.0)) + 0.03 * rng.standard_normal(g.shape); img[g == 1] *= (1 + ripple[g == 1])[:, None]
        img *= (1 + 0.02 * rng.standard_normal(g.shape))[..., None]
        # shadows on the ground: every footprint pushed away from the sun by its height
        sh = Image.new('L', (N, N), 0); d = ImageDraw.Draw(sh); off = -np.array([SUN[1], SUN[0]]) / SUN[2]                                               # (north, east) per metre of height
        for poly, h in zip(c.polygons, c.heights):
            q = poly + off * h; a = poly; b = np.roll(poly, -1, axis=0); qa = q; qb = np.roll(q, -1, axis=0)
            d.polygon([(float(e), float(n)) for n, e in q], fill=255)
            for k in range(len(a)): d.polygon([(a[k, 1], a[k, 0]), (b[k, 1], b[k, 0]), (qb[k, 1], qb[k, 0]), (qa[k, 1], qa[k, 0])], fill=255)
        shade = np.array(sh.filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(1.2)), float) / 255.0; img *= (1 - 0.42 * shade)[..., None]; self.shadow = shade
        rgba = np.concatenate((np.clip(img, 0, 1) * 255, 255 * np.ones(g.shape + (1,))), axis=2).astype(np.ubyte).transpose(1, 0, 2)          # image axes: east, north
        ground = gl.GLImageItem(rgba); ground.scale(res, res, 1); self.window.addItem(ground)
        W = c.city_width; far = 12000.0                                                                                                          # beyond the district: nothing known, left in haze
        v = np.array([[-far, -far, -0.5], [W + far, -far, -0.5], [W + far, W + far, -0.5], [-far, W + far, -0.5]]); plate = gl.GLMeshItem(vertexes=v[[0, 1, 2, 0, 2, 3]].reshape(2, 3, 3), color=HAZE + (1.0,), smooth=False, shader=None, glOptions='opaque')
        self.window.addItem(plate)

    def _add_buildings(self):
        c = self.city; rng = np.random.default_rng(3); look = LOOK.get(c.key, LOOK['london_city']); V, Nn, C, T = [], [], [], []; self.roof_heights = []; self.pitched = 0

        def tri(p, n, col, t):
            V.extend(p); Nn.extend([n] * 3 if np.ndim(n) == 1 else n); C.extend([col] * 3); T.extend(t)

        for poly, h in zip(c.polygons, c.heights):
            xy = poly[:, ::-1]; a = xy; b = np.roll(xy, -1, axis=0); d = b - a; L = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9); area = 0.5 * float(np.sum(a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1])); sgn = 1.0 if area > 0 else -1.0; area = abs(area)
            kind = 2.0 if h >= 60 else (1.0 if h >= 26 else 0.0); pal = GLASS if kind == 2 else (MID if kind == 1 else look['low']); base = tuple(np.clip(np.array(pal[rng.integers(len(pal))]) * rng.uniform(0.94, 1.05), 0, 1)); seed = float(rng.random())
            nrm = sgn * np.column_stack((d[:, 1], -d[:, 0], np.zeros(len(d)))) / L[:, None]; u = np.concatenate(([0.0], np.cumsum(L)))
            cen = xy.mean(axis=0); rh = 0.0
            if kind == 0 and 3 <= len(xy) <= 10 and 30.0 <= area <= 900.0 and h >= 6.0:                       # a small building gets a hipped roof if every wall can be seen from its middle
                if np.all(sgn * ((a[:, 0] - cen[0]) * (b[:, 1] - cen[1]) - (a[:, 1] - cen[1]) * (b[:, 0] - cen[0])) > 1e-6): rh = min(4.0, 0.22 * np.sqrt(area), 0.45 * h)
            top = h - rh                                                                                      # the peak is at the building's height, never above it
            for i in range(len(a)):
                p0, p1 = a[i], b[i]; n = tuple(nrm[i]); t0, t1 = (u[i], h, seed, kind), (u[i + 1], h, seed, kind)
                tri([(p0[0], p0[1], 0), (p1[0], p1[1], 0), (p1[0], p1[1], top)], n, base, [t0, t1, t1]); tri([(p0[0], p0[1], 0), (p1[0], p1[1], top), (p0[0], p0[1], top)], n, base, [t0, t1, t0])
            if rh > 0:
                rc = tuple(np.array(look['roof'][rng.integers(len(look['roof']))]) * rng.uniform(0.92, 1.06)); self.pitched += 1
                for i in range(len(a)):
                    p0, p1 = np.array([a[i, 0], a[i, 1], top]), np.array([b[i, 0], b[i, 1], top]); ap = np.array([cen[0], cen[1], h]); n = np.cross(p1 - p0, ap - p0); n = n / (np.linalg.norm(n) + 1e-12); n = n if n[2] > 0 else -n
                    tri([tuple(p0), tuple(p1), tuple(ap)], tuple(n), rc, [(u[i], h, seed, 4.0), (u[i + 1], h, seed, 4.0), (0.5 * (u[i] + u[i + 1]), h, seed, 4.0)])
            else:
                rc = tuple(np.clip(np.array((0.62, 0.62, 0.63) if kind > 0 else (0.56, 0.54, 0.52)) * rng.uniform(0.90, 1.08), 0, 1))
                for t in triangulate(xy): tri([(xy[j, 0], xy[j, 1], h) for j in t], (0.0, 0.0, 1.0), rc, [(0.0, h, seed, 3.0)] * 3)
            self.roof_heights.append(h)
        # trees, for the look only: scattered inside the real outlines of parks and gardens (their places are invented)
        g = c.ground; ii, jj = np.where((g == 2) & (c.H == 0)); k = rng.choice(len(ii), min(len(ii) // 90, 7000), replace=False) if len(ii) else []; ang = np.linspace(0, 2 * np.pi, 7)[:-1]; self.trees_drawn = len(k)
        for n_, e_ in zip(ii[k] + rng.random(len(k)), jj[k] + rng.random(len(k))):
            th = rng.uniform(7, 14); r = 0.46 * th; col = tuple(np.array((0.22, 0.42, 0.18)) * rng.uniform(0.75, 1.25)); ring = [(e_ + r * np.cos(t), n_ + r * np.sin(t), 0.55 * th) for t in ang]; topp = (e_, n_, th); low = (e_, n_, 0.22 * th)
            for q in range(6):
                p0, p1 = ring[q], ring[(q + 1) % 6]; m = np.array([(p0[0] + p1[0]) / 2 - e_, (p0[1] + p1[1]) / 2 - n_, 0.0]); m /= np.linalg.norm(m) + 1e-12
                tri([p0, p1, topp], (0.8 * m[0], 0.8 * m[1], 0.6), col, [(0, th, 0, 5.0)] * 3); tri([p0, p1, low], (0.8 * m[0], 0.8 * m[1], -0.3), tuple(np.array(col) * 0.7), [(0, th, 0, 5.0)] * 3)
        self.mesh = CityMesh(np.array(V), np.array(Nn), np.array(C), np.array(T)); self.window.addItem(self.mesh); self.triangles = len(V) // 3

    def _add_trees(self):
        pass
