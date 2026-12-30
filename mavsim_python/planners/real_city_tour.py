"""
real_city_tour
    - chapter 44: the chapter 12 tour (Dubins airplane RRT) in a district of a
      real city (message_types/msg_real_city_map). Only the goals differ from
      tour_planner_3d: they are found from the map, not typed in.

    The tour: start low over the open ground furthest from the tallest tower,
    climb to pass over that tower, come down for a low pass over the nearest
    open ground that can be reached, and fly back to where it started.
"""
import numpy as np
from planners.tour_planner_3d import TourPlanner3D


class RealCityTour(TourPlanner3D):
    EDGE = 350.0          # the tower must be this far inside the district (m)

    def _roofs_near(self, n, e, reach):
        c = self.city; i0, i1 = int(max(0, n - reach)), int(min(c.N, n + reach)); j0, j1 = int(max(0, e - reach)), int(min(c.N, e + reach)); h = c.H[i0:i1, j0:j1]; h = h[h > 0]
        return float(np.percentile(h, 95)) if h.size else 0.0

    def _make_goals(self):
        c = self.city; W = c.city_width; mid = 0.5 * (c.b_min[:, :2] + c.b_max[:, :2]); ok = np.all((mid > self.EDGE) & (mid < W - self.EDGE), axis=1); top = int(np.argmax(np.where(ok, c.heights, -1.0)))
        tower, h_top = mid[top], float(c.heights[top]); sites = c.emergency_sites; far = lambda s: float(np.hypot(s['n'] - tower[0], s['e'] - tower[1]))
        start = max(sites, key=far); others = sorted([s for s in sites if np.hypot(s['n'] - start['n'], s['e'] - start['e']) > 500.0 and far(s) > 250.0], key=far); self.low_sites = others; low = others[min(getattr(self, 'low_choice', 0), len(others) - 1)]
        h_start = max(40.0, self._roofs_near(start['n'], start['e'], 400.0) + 25.0); h_low = 35.0                 # over ground with no building within the site's radius
        goals = [(start['n'], start['e'], h_start, 'open ground (start)'), (tower[0], tower[1], h_top + 25.0, 'tallest tower'), (low['n'], low['e'], h_low, 'open ground (low pass)'), (start['n'], start['e'], h_start + 20.0, 'home')]
        self.tower = (tower, h_top); self.park = low; self.start_site = start; out = []
        for i, (n, e, h, label) in enumerate(goals):
            if i == 0: d = np.array(goals[1][0:2]) - np.array([n, e])
            elif i == len(goals) - 1: d = np.array([n, e]) - np.array(goals[i - 1][0:2])
            else: d = np.array(goals[i + 1][0:2]) - np.array(goals[i - 1][0:2])
            out.append(dict(ned=np.array([[n], [e], [-h]]), chi=float(np.arctan2(d[1], d[0])), label=label))
        return out

    def plan(self, seed=None, h_min=25.0, h_max=None, tries=5):
        """the open ground nearest the tower may be walled in by towers. The sites are tried in order of nearness until the whole tour can be planned; which one was used is kept (low_choice)."""
        last = None
        for k in range(min(tries, len(self.low_sites))):
            self.low_choice = k; self.goals = self._make_goals()
            try: return super().plan(seed=seed, h_min=h_min, h_max=h_max)
            except RuntimeError as e: last = e
        raise last
