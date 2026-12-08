"""Link budget, coverage / C-I maps and handover simulation."""
import numpy as np
from .antenna import gain_dbi
from .propagation import path_loss, max_range_km, cost231_urban


def _eirp_base(cfg):
    return cfg.bs_tx_dbm - cfg.combiner_loss_db - cfg.cable_loss_db


def rx_power(net, cfg, px, py, tilt, env="urban"):
    """Received DL power (dBm) of every sector (rows) at every point (cols), incl. antenna pattern."""
    dx, dy = px[None, :] - net.sx[:, None], py[None, :] - net.sy[:, None]
    dist = np.hypot(dx, dy)
    off = np.degrees(np.arctan2(dy, dx)) - net.az[:, None]
    depr = np.degrees(np.arctan2((cfg.hb_m - cfg.hm_m) / 1000.0, np.maximum(dist, 1e-3)))
    g = gain_dbi(off, depr, tilt, cfg)
    pl = path_loss(env, cfg.f_dl_mhz, cfg.hb_m, cfg.hm_m, dist)
    return _eirp_base(cfg) + g - pl - cfg.body_loss_db


def link_budget(cfg, R, tilt):
    """Edge-of-cell (far vertex, d = 2R, on boresight) DL/UL budget for each environment."""
    d = 2 * R
    depr = np.degrees(np.arctan((cfg.hb_m - cfg.hm_m) / (d * 1000)))
    g = float(gain_dbi(0.0, depr, tilt, cfg))
    max_pl = _eirp_base(cfg) + g - cfg.body_loss_db - cfg.dl_threshold_dbm
    rows = []
    for env in ("urban", "suburban", "open"):
        pl_dl = float(path_loss(env, cfg.f_dl_mhz, cfg.hb_m, cfg.hm_m, d))
        pl_ul = float(path_loss(env, cfg.f_ul_mhz, cfg.hb_m, cfg.hm_m, d))
        rx_dl = _eirp_base(cfg) + g - pl_dl - cfg.body_loss_db
        rx_ul = cfg.ms_tx_dbm - cfg.body_loss_db + g - cfg.cable_loss_db + cfg.div_gain_db - pl_ul
        mdl = rx_dl - cfg.dl_threshold_dbm
        mul = rx_ul - (cfg.bs_sens_dbm + cfg.shadow_margin_db)
        rows.append(dict(env=env, d_km=d, pl_dl=pl_dl, rx_dl=rx_dl, margin_dl=mdl, rx_ul=rx_ul, margin_ul=mul,
                         call_ok=bool(mdl > 0 and mul > 0), max_pl=max_pl,
                         range_km=max_range_km(env, cfg.f_dl_mhz, cfg.hb_m, cfg.hm_m, max_pl)))
    return rows, g


def umts_comparison(cfg, g):
    """Illustrative UMTS-2100 range (COST-231, -117 dBm sensitivity + 3 dB noise rise at 50 % load) vs GSM900 urban."""
    base = _eirp_base(cfg) + g - cfg.body_loss_db
    gsm = max_range_km("urban", cfg.f_dl_mhz, cfg.hb_m, cfg.hm_m, base - cfg.dl_threshold_dbm)
    umts = max_range_km("urban", 2140, cfg.hb_m, cfg.hm_m, base - (-117 + cfg.shadow_margin_db + 3.0), model=cost231_urban)
    return dict(gsm900_km=gsm, umts2100_km=umts)


def coverage_study(net, cfg, tilt, res=0.1):
    r = cfg.city_radius_km
    ax = np.arange(-r, r + res, res)
    gx, gy = np.meshgrid(ax, ax)
    mask = np.hypot(gx, gy) <= r
    px, py = gx[mask], gy[mask]
    rx = rx_power(net, cfg, px, py, tilt)
    cols = np.arange(px.size)
    best = rx.argmax(axis=0)
    c = rx[best, cols]
    pw = 10 ** (rx / 10)
    onehot = np.zeros((net.group.max() + 1, net.group.size))
    onehot[net.group, np.arange(net.group.size)] = 1
    interf = np.maximum((onehot @ pw)[net.group[best], cols] - pw[best, cols], 1e-18)
    ci = c - 10 * np.log10(interf)
    covered, ci_ok = c >= cfg.dl_threshold_dbm, ci >= cfg.ci_min_db
    rmap = np.full(mask.shape, np.nan); rmap[mask] = c
    imap = np.full(mask.shape, np.nan); imap[mask] = ci
    return dict(ax=ax, rssi=rmap, ci=imap, cov_pct=100 * covered.mean(), ci_pct=100 * ci_ok.mean(),
                both_pct=100 * (covered & ci_ok).mean(), indoor_pct=100 * (c >= cfg.dl_threshold_dbm + 12.0).mean(), ci_median=float(np.median(ci)),
                ci_p10=float(np.percentile(ci, 10)), rssi_median=float(np.median(c)),
                rssi_min=float(c.min()))


def simulate_handoff(net, cfg, tilt, margins=(0, 2, 4, 6, 8, 10), runs=20, speed_kmh=50.0):
    """Mobile drives a 6 km route; correlated shadowing; hysteresis-margin handover (SACCH period 0.48 s)."""
    step_km = speed_kmh / 3600 * 0.48
    n = int(6.0 / step_km)
    px, py = np.linspace(-3, 3, n), np.full(n, -0.5)
    base_all = rx_power(net, cfg, px, py, tilt)
    base = base_all[np.argsort(base_all.max(axis=1))[-9:]]
    rho = np.exp(-step_km * 1000 / 50.0)                 # 50 m shadowing decorrelation distance
    rng = np.random.default_rng(cfg.seed)
    stats = {h: dict(ho=[], pp=[], out=[]) for h in margins}
    sample = None
    for run in range(runs):
        sh = np.zeros_like(base)
        sh[:, 0] = rng.normal(0, cfg.shadow_sigma_db, base.shape[0])
        for t in range(1, n):
            sh[:, t] = rho * sh[:, t - 1] + np.sqrt(1 - rho ** 2) * rng.normal(0, cfg.shadow_sigma_db, base.shape[0])
        rx = base + sh
        k = 8                                            # L1 averaging: last 8 SACCH samples (~3.8 s)
        cs = np.cumsum(np.pad(rx, ((0, 0), (k, 0)), mode="edge"), axis=1)
        meas = (cs[:, k:] - cs[:, :-k]) / k
        if run == 0:
            sample = dict(t=np.arange(n) * 0.48, rx=rx, traces={}, events={})
        for h in margins:
            serv, prev, ho, pp, out = int(meas[:, 0].argmax()), None, 0, 0, 0
            trace, events = [], []
            for t in range(n):
                b = int(meas[:, t].argmax())
                if b != serv and meas[b, t] > meas[serv, t] + h:
                    if prev and prev[0] == b and t - prev[1] <= 10:
                        pp += 1
                    prev = (serv, t); serv = b; ho += 1; events.append(t)
                out += rx[serv, t] < cfg.ms_sens_dbm
                trace.append(rx[serv, t])
            stats[h]["ho"].append(ho); stats[h]["pp"].append(pp); stats[h]["out"].append(100 * out / n)
            if run == 0:
                sample["traces"][h] = np.array(trace); sample["events"][h] = events
    summary = [dict(margin=h, handovers=float(np.mean(v["ho"])), pingpong=float(np.mean(v["pp"])),
                    outage_pct=float(np.mean(v["out"]))) for h, v in stats.items()]
    best = min(summary, key=lambda s: s["handovers"] + 3 * s["pingpong"] + 1000 * s["outage_pct"])
    return dict(summary=summary, best_margin=best["margin"], sample=sample, route_km=6.0, speed_kmh=speed_kmh)
