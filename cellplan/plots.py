"""Dark-theme matplotlib figures used in the report."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
import numpy as np
from .antenna import horizontal_atten, vertical_atten, gain_dbi
from .network import GROUP_NAMES, HEX_AREA
from .propagation import path_loss

BG, PANEL, FG, GRID = "#0b1220", "#111a2e", "#e5e7eb", "#26334d"
CYAN, VIOLET, AMBER, ROSE, GREEN = "#22d3ee", "#a78bfa", "#fbbf24", "#fb7185", "#34d399"


def setup():
    plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": PANEL, "savefig.facecolor": BG,
                         "axes.edgecolor": GRID, "axes.labelcolor": FG, "text.color": FG, "xtick.color": FG,
                         "ytick.color": FG, "grid.color": GRID, "axes.grid": True, "grid.alpha": .6,
                         "font.size": 10, "axes.titleweight": "bold", "axes.titlesize": 12, "legend.facecolor": PANEL,
                         "legend.edgecolor": GRID, "figure.dpi": 110})


def _save(fig, path):
    fig.tight_layout(); fig.savefig(path, dpi=140); plt.close(fig)


def _city(ax, r):
    ax.add_patch(Circle((0, 0), r, fill=False, ec=AMBER, lw=1.6, ls="--"))
    ax.set_aspect("equal"); ax.set_xlabel("x (km)"); ax.set_ylabel("y (km)")


def fig_layout(net, cfg, path):
    fig, ax = plt.subplots(figsize=(8.2, 7.6))
    cols = plt.cm.tab20(np.linspace(0, 1, 20))[[0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 1, 3]]
    lim = cfg.city_radius_km + net.R * 1.5
    for i in np.where(np.hypot(net.cx, net.cy) <= lim)[0]:
        ang = np.radians(net.az[i] + 180 + 60 * np.arange(6))
        poly = np.c_[net.cx[i] + net.R * np.cos(ang), net.cy[i] + net.R * np.sin(ang)]
        ax.add_patch(Polygon(poly, fc=cols[net.group[i]], ec=BG, lw=1.2, alpha=.85 if net.in_city[i] else .3))
        if net.in_city[i]:
            ax.text(net.cx[i], net.cy[i], GROUP_NAMES[net.group[i]], ha="center", va="center",
                    fontsize=8, weight="bold", color="#0b1220")
    s = np.where(np.hypot(net.sx, net.sy) <= lim)[0]
    ax.plot(net.sx[s], net.sy[s], "^", color="white", ms=5, mec=BG)
    _city(ax, cfg.city_radius_km)
    ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.grid(False)
    ax.set_title(f"Hexagonal 3-sector layout, R = {net.R:.2f} km, 4/12 reuse  (▲ = BTS site)")
    _save(fig, path)


def fig_map(grid, key, title, label, cmap, vmin, vmax, path, cfg, contour=None):
    fig, ax = plt.subplots(figsize=(7.6, 6.6))
    r = cfg.city_radius_km
    im = ax.imshow(grid[key], extent=(-r, r, -r, r), origin="lower", cmap=cmap, vmin=vmin, vmax=vmax)
    if contour is not None:
        ax.contour(grid["ax"], grid["ax"], np.nan_to_num(grid[key], nan=-999), levels=[contour], colors="white", linewidths=1)
    cb = fig.colorbar(im, ax=ax, fraction=.046); cb.set_label(label)
    _city(ax, r); ax.grid(False); ax.set_title(title)
    _save(fig, path)


def fig_pathloss(cfg, R, max_pl, path):
    d = np.linspace(0.1, 5, 300)
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for env, c in zip(("urban", "suburban", "open"), (ROSE, AMBER, GREEN)):
        ax.plot(d, path_loss(env, cfg.f_dl_mhz, cfg.hb_m, cfg.hm_m, d), color=c, lw=2.2, label=f"Hata {env}")
    ax.axhline(max_pl, color=CYAN, ls="--", label=f"Max allowable PL = {max_pl:.1f} dB")
    ax.axvline(2 * R, color=VIOLET, ls=":", label=f"Cell edge (2R = {2*R:.1f} km)")
    ax.set_xlabel("Distance from BTS (km)"); ax.set_ylabel("Path loss (dB)"); ax.legend()
    ax.set_title("Okumura-Hata path loss vs. distance (947.5 MHz, hb = 30 m)")
    _save(fig, path)


def fig_antenna(cfg, tilt, R, path):
    fig = plt.figure(figsize=(13, 4.6))
    a1 = fig.add_subplot(131, projection="polar")
    th = np.radians(np.linspace(-180, 180, 721))
    a1.plot(th, cfg.bs_gain_dbi + horizontal_atten(np.degrees(th), cfg.h_beam_deg) + 30, color=CYAN, lw=2)
    a1.set_theta_zero_location("N"); a1.set_ylim(0, 50); a1.set_yticks([5, 15, 25, 35, 45])
    a1.set_yticklabels(["-25", "-15", "-5", "5", "15"]); a1.set_facecolor(PANEL)
    a1.set_title("Horizontal pattern (dBi)\n65° beamwidth", pad=14)
    a2 = fig.add_subplot(132)
    e = np.linspace(-10, 20, 400)
    a2.plot(e, cfg.bs_gain_dbi + vertical_atten(e, tilt, cfg.v_beam_deg), color=VIOLET, lw=2)
    a2.axvline(tilt, color=AMBER, ls="--", label=f"tilt = {tilt:.1f}°"); a2.legend()
    a2.set_xlabel("Depression angle (deg below horizon)"); a2.set_ylabel("Gain (dBi)")
    a2.set_title("Vertical pattern with down-tilt")
    a3 = fig.add_subplot(133)
    far = 2 * R * 1000; h = cfg.hb_m
    a3.plot([0, 0], [0, h], color="white", lw=4); a3.plot([-30, far * 1.1], [0, 0], color=GREEN, lw=2)
    for off, st, lab in ((0, "-", "boresight"), (cfg.v_beam_deg / 2, "--", "upper -3 dB"), (-cfg.v_beam_deg / 2, "--", "lower -3 dB")):
        ang = np.radians(tilt - off)
        x_end = min(far * 1.1, h / np.tan(ang)) if ang > 0 else far * 1.1
        a3.plot([0, x_end], [h, h - x_end * np.tan(ang)], st, color=CYAN, lw=1.6, label=lab)
    a3.plot([far], [0], "v", color=ROSE, ms=10, label="cell edge")
    a3.set_ylim(-2, h + 8); a3.set_xlabel("Ground distance (m)"); a3.set_ylabel("Height (m)")
    a3.legend(fontsize=8); a3.set_title(f"Side view: {cfg.hb_m:.0f} m mast")
    _save(fig, path)


def fig_capacity(cfg, rows_avg, rows_core, cap, path):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    r = [x["R"] for x in rows_avg]
    ax.plot(r, [x["demand"] for x in rows_avg], "o-", color=CYAN, lw=2, label=f"Demand @ {cfg.avg_users_km2:.0f} users/km²")
    ax.plot(r, [x["demand"] for x in rows_core], "s-", color=ROSE, lw=2, label=f"Demand @ {cfg.core_users_km2:.0f} users/km² (core)")
    ax.axhline(cap, color=AMBER, ls="--", label=f"Sector capacity @ {cfg.gos:.0%} GoS = {cap:.1f} Erl")
    ax.set_xlabel("Cell radius R (km)"); ax.set_ylabel("Offered traffic per sector (Erlang)"); ax.legend()
    ax.set_title("Capacity-driven cell radius selection")
    _save(fig, path)


def fig_handoff(res, cfg, path):
    s, sm = res["sample"], res["summary"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 4.6))
    t = s["t"]
    for k in np.argsort(s["rx"].max(axis=1))[-3:]:
        a.plot(t, s["rx"][k], color=GRID, lw=1)
    h0, hb = 0, res["best_margin"]
    a.plot(t, s["traces"][h0], color=ROSE, lw=1.4, alpha=.9, label=f"Serving, H = {h0} dB ({len(s['events'][h0])} HO)")
    a.plot(t, s["traces"][hb], color=CYAN, lw=1.8, label=f"Serving, H = {hb} dB ({len(s['events'][hb])} HO)")
    a.axhline(cfg.ms_sens_dbm, color=AMBER, ls="--", label="MS sensitivity")
    a.set_xlabel("Time (s)  -  50 km/h drive"); a.set_ylabel("RSSI (dBm)"); a.legend(fontsize=8)
    a.set_title("Handover behaviour on a drive route")
    x = np.arange(len(sm)); w = .38
    b.bar(x - w / 2, [m["handovers"] for m in sm], w, color=CYAN, label="Handovers / route")
    b.bar(x + w / 2, [m["pingpong"] for m in sm], w, color=ROSE, label="Ping-pongs / route")
    b.set_xticks(x); b.set_xticklabels([f"{m['margin']} dB" for m in sm]); b.set_xlabel("Hysteresis margin H")
    b.legend(); b.set_title("Hysteresis trade-off (mean of 20 runs)")
    _save(fig, path)
