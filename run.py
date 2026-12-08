#!/usr/bin/env python3
"""CellPlan - run the whole study:  python run.py [--radius KM] [--out DIR]"""
import argparse, json, csv, webbrowser
from pathlib import Path
import numpy as np
from cellplan import analysis, plots
from cellplan.antenna import optimal_tilt
from cellplan.config import Config
from cellplan.network import (GROUP_NAMES, arfcns, build_network, choose_radius, erlang_capacity,
                              radius_sweep, tch_per_sector, verify_plan)
from cellplan.report import build

RADII = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.25, 1.5, 2.0]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--radius", type=float, help="override cell radius (km)")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--no-open", action="store_true", help="do not open the report in the browser")
    a = ap.parse_args()
    cfg, out = Config(), Path(a.out)
    fig = out / "figures"; fig.mkdir(parents=True, exist_ok=True)
    plots.setup()

    sw_avg, sw_core = radius_sweep(cfg, cfg.avg_users_km2, RADII), radius_sweep(cfg, cfg.core_users_km2, RADII)
    R, core_R = a.radius or choose_radius(sw_avg), choose_radius(sw_core)
    cap = erlang_capacity(tch_per_sector(cfg), cfg.gos)
    net, tilt = build_network(cfg, R), optimal_tilt(cfg, R)
    verify = verify_plan(net, cfg)
    budget, edge_gain = analysis.link_budget(cfg, R, tilt)
    cov = analysis.coverage_study(net, cfg, tilt)
    ho = analysis.simulate_handoff(net, cfg, tilt)
    umts = analysis.umts_comparison(cfg, edge_gain)

    plots.fig_layout(net, cfg, fig / "layout.png")
    plots.fig_capacity(cfg, sw_avg, sw_core, cap, fig / "capacity.png")
    plots.fig_pathloss(cfg, R, budget[0]["max_pl"], fig / "pathloss.png")
    plots.fig_antenna(cfg, tilt, R, fig / "antenna.png")
    plots.fig_map(cov, "rssi", "Best-server signal level (urban Hata)", "RSSI (dBm)", "turbo", -100, -40, fig / "coverage_rssi.png", cfg, cfg.dl_threshold_dbm)
    plots.fig_map(cov, "ci", "Carrier-to-interference ratio (4/12 reuse)", "C/I (dB)", "viridis", 0, 40, fig / "coverage_ci.png", cfg, cfg.ci_min_db)
    plots.fig_handoff(ho, cfg, fig / "handoff.png")

    ctx = dict(cfg=cfg, R=R, tilt=tilt, capacity=cap, tch=tch_per_sector(cfg), sweep_avg=sw_avg, sweep_core=sw_core,
               core_R=core_R, verify=verify, budget=budget, edge_gain=edge_gain, cov=cov, ho=ho, umts=umts)
    build(ctx, fig, out / "report.html")

    with open(out / "frequency_plan.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["group", "arfcns"])
        for k in range(cfg.n_groups):
            w.writerow([GROUP_NAMES[k], " ".join(map(str, arfcns(k, cfg)))])
    summary = dict(radius_km=R, dense_core_radius_km=core_R, tilt_deg=round(tilt, 2), plan_check=verify,
                   link_budget=budget, coverage={k: round(float(v), 2) for k, v in cov.items() if np.isscalar(v)},
                   handoff=ho["summary"], best_hysteresis_db=ho["best_margin"], umts_vs_gsm=umts)
    (out / "results.json").write_text(json.dumps(summary, indent=2, default=float))
    line = "=" * 74
    print(f"\n{line}\n  CELLPLAN - GSM900 Frequency Planning | {cfg.city} ({cfg.city_radius_km:.0f} km radius)\n{line}")
    print(f"  Cell radius R      : {R} km (dense core: {core_R} km)   ISD: {3*R:.1f} km")
    print(f"  Cells / sites      : {verify['cells_in_city']} / {verify['sites_in_city']}   reuse 4/12   D/R = {verify['min_cochannel_D_over_R']:.2f}")
    print(f"  Capacity / sector  : {cap:.1f} Erlang @ {cfg.gos:.0%} GoS ({tch_per_sector(cfg)} TCH)")
    print(f"  Antenna            : {cfg.hb_m:.0f} m, {cfg.bs_gain_dbi} dBi, down-tilt {tilt:.2f} deg\n")
    print("  FREQUENCY PLAN (ARFCN)")
    for k in range(cfg.n_groups):
        print(f"   {GROUP_NAMES[k]:>3}: {' '.join(f'{c:>3}' for c in arfcns(k, cfg))}")
    print("\n  LINK BUDGET AT CELL EDGE")
    print(f"   {'Env':<9}{'PathLoss':>10}{'RSSI':>11}{'DL margin':>11}{'UL margin':>11}{'Call':>7}{'Range':>9}")
    for b in budget:
        print(f"   {b['env']:<9}{b['pl_dl']:>8.1f}dB{b['rx_dl']:>8.1f}dBm{b['margin_dl']:>+9.1f}dB{b['margin_ul']:>+9.1f}dB{'  OK' if b['call_ok'] else ' DROP':>7}{b['range_km']:>7.1f}km")
    print(f"\n  COVERAGE : signal {cov['cov_pct']:.1f}% | C/I>=12 dB {cov['ci_pct']:.1f}% | median C/I {cov['ci_median']:.1f} dB | indoor {cov['indoor_pct']:.1f}%")
    print("\n  HANDOVER (hysteresis)  HO/route  ping-pong  outage")
    for h in ho["summary"]:
        print(f"   {h['margin']:>2} dB{' *' if h['margin']==ho['best_margin'] else '  '}              {h['handovers']:>6.1f}  {h['pingpong']:>8.1f}  {h['outage_pct']:>6.2f}%")
    print(f"\n  Recommended hysteresis: {ho['best_margin']} dB\n  Report : {(out/'report.html').resolve()}\n{line}")
    if not a.no_open:
        webbrowser.open((out / "report.html").resolve().as_uri())


if __name__ == "__main__":
    main()
