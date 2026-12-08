"""Hexagonal 3-sector layout, 4/12 frequency plan, Erlang-B capacity dimensioning."""
from dataclasses import dataclass
import numpy as np

SECTOR_AZ = (0.0, 120.0, 240.0)                      # degrees, counter-clockwise from +x
GROUP_NAMES = [f"{s}{n}" for n in range(1, 5) for s in "ABC"]   # A1 B1 C1 A2 ... C4
HEX_AREA = 3 * np.sqrt(3) / 2                        # hexagon area = 2.598 R^2


# ---------------------------------------------------------------- capacity
def erlang_b(a, n):
    b = 1.0
    for k in range(1, n + 1):
        b = a * b / (k + a * b)
    return b


def erlang_capacity(n, gos):
    lo, hi = 0.0, 2.0 * n
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if erlang_b(mid, n) < gos else (lo, mid)
    return lo


def tch_per_sector(cfg):
    return (cfg.n_arfcn // cfg.n_groups) * 8 - cfg.signalling_ts


def radius_sweep(cfg, users_km2, radii):
    cap = erlang_capacity(tch_per_sector(cfg), cfg.gos)
    rows = []
    for r in radii:
        area = HEX_AREA * r * r
        demand = users_km2 * cfg.erl_per_user * area
        rows.append(dict(R=r, area=area, demand=demand, capacity=cap, ok=demand <= cap))
    return rows


def choose_radius(rows):
    ok = [r["R"] for r in rows if r["ok"]]
    return max(ok) if ok else min(r["R"] for r in rows)


# ---------------------------------------------------------------- layout
@dataclass
class Network:
    R: float
    isd: float
    sx: np.ndarray
    sy: np.ndarray
    cx: np.ndarray
    cy: np.ndarray
    az: np.ndarray
    site: np.ndarray
    group: np.ndarray
    in_city: np.ndarray


def build_network(cfg, R):
    """Triangular site lattice (ISD = 3R). Site (i,j) -> cluster slot (i%2)+2*(j%2) => 4 sites x 3 sectors."""
    isd = 3 * R
    ext = cfg.city_radius_km + 4.5 * isd                 # extra tiers so co-channel interferers exist
    n = int(np.ceil(ext / isd)) + 2
    sx, sy, az, site, grp = [], [], [], [], []
    sid = 0
    for j in range(-2 * n, 2 * n + 1):
        for i in range(-2 * n, 2 * n + 1):
            x, y = isd * (i + 0.5 * j), isd * (np.sqrt(3) / 2) * j
            if np.hypot(x, y) > ext:
                continue
            g = (i % 2) + 2 * (j % 2)
            for t, a in enumerate(SECTOR_AZ):
                sx.append(x); sy.append(y); az.append(a); site.append(sid); grp.append(3 * g + t)
            sid += 1
    sx, sy, az = map(np.array, (sx, sy, az))
    cx, cy = sx + R * np.cos(np.radians(az)), sy + R * np.sin(np.radians(az))
    return Network(R, isd, sx, sy, cx, cy, az, np.array(site), np.array(grp),
                   np.hypot(cx, cy) <= cfg.city_radius_km)


def arfcns(group, cfg):
    """Interleaved allocation: group k owns ARFCN k+1, k+13, ... (12-channel spacing, no adjacent carriers)."""
    return list(range(group + 1, cfg.n_arfcn + 1, cfg.n_groups))


def verify_plan(net, cfg):
    allocated = sorted(c for g in range(cfg.n_groups) for c in arfcns(g, cfg))
    disjoint = allocated == list(range(1, cfg.n_arfcn + 1))
    best = np.inf
    for g in range(cfg.n_groups):
        idx = np.where(net.group == g)[0]
        pts = np.c_[net.cx[idx], net.cy[idx]]
        dist = np.hypot(*(pts[:, None, :] - pts[None, :, :]).transpose(2, 0, 1))
        dist[dist == 0] = np.inf
        best = min(best, dist.min())
    return dict(all_arfcn_used_once=disjoint, min_cochannel_D_over_R=float(best / net.R),
                cells_in_city=int(net.in_city.sum()), sites_in_city=int(len(set(net.site[net.in_city]))),
                channels_per_cell=len(arfcns(0, cfg)))
