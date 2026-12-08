"""Builds the self-contained HTML report (print-ready; images embedded)."""
import base64
from pathlib import Path
from string import Template
from .network import GROUP_NAMES, arfcns

CSS = """
:root{--bg:#0b1220;--card:#111a2e;--line:#26334d;--fg:#e5e7eb;--mut:#94a3b8;--c:#22d3ee;--v:#a78bfa;--a:#fbbf24}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(1200px 600px at 10% -10%,#1e1b4b 0,transparent 60%),var(--bg);
color:var(--fg);font:15px/1.65 'Segoe UI',system-ui,sans-serif}
.wrap{max-width:1040px;margin:auto;padding:0 22px 60px}
.hero{padding:70px 0 34px}.tag{color:var(--c);letter-spacing:.2em;font-size:12px;text-transform:uppercase}
h1{font-size:42px;line-height:1.1;margin:.3em 0;background:linear-gradient(90deg,var(--c),var(--v));-webkit-background-clip:text;color:transparent}
h2{margin-top:52px;font-size:26px}h2 span{color:var(--c);margin-right:10px}h3{color:var(--v);margin-top:26px}
.sub{color:var(--mut);max-width:760px}.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin:30px 0}
.kpi{background:linear-gradient(160deg,#16223d,var(--card));border:1px solid var(--line);border-radius:14px;padding:16px}
.kpi b{display:block;font-size:26px;color:var(--c)}.kpi small{color:var(--mut)}
table{width:100%;border-collapse:collapse;margin:16px 0;background:var(--card);border-radius:12px;overflow:hidden;font-size:14px}
th{background:#16223d;color:var(--c);text-align:left}th,td{padding:9px 12px;border-bottom:1px solid var(--line)}
img{width:100%;border-radius:12px;border:1px solid var(--line);margin:12px 0}
code,pre{background:#0a0f1c;border:1px solid var(--line);border-radius:8px;color:#bae6fd;font-family:Consolas,monospace}
code{padding:1px 6px}pre{padding:14px;overflow:auto}.ok{color:#34d399}.bad{color:#fb7185}
.note{border-left:4px solid var(--a);background:#1c1a12;padding:10px 16px;border-radius:0 10px 10px 0;margin:16px 0}
footer{margin-top:60px;color:var(--mut);border-top:1px solid var(--line);padding-top:18px;font-size:13px}
@media print{body{background:#fff;color:#000}.kpi,table,.note{background:#fff}h1{color:#06b}}
"""

ASCII = """   BTS mast (30 m)             beam centre  -> tilt 4.9 deg
      |\\___ upper -3 dB  ___ _ _ _ _ _ _ _ _ _ _ _ _
      |    \\___ boresight ________
      |         \\___ lower -3 dB ____________ \\ 
     ===                                       v  cell edge (2R)
 ----------------------------------------------------------- ground"""


def _img(p):
    return f'<img alt="{Path(p).stem}" src="data:image/png;base64,{base64.b64encode(Path(p).read_bytes()).decode()}">'


def _table(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


def build(ctx, fig_dir, out_file):
    cfg, R, tilt = ctx["cfg"], ctx["R"], ctx["tilt"]
    fig = lambda n: _img(Path(fig_dir) / n)
    cap = ctx["capacity"]
    sweep = _table(["R (km)", "Sector area (km²)", f"Demand @ {cfg.avg_users_km2:.0f}/km² (Erl)",
                    f"Demand @ {cfg.core_users_km2:.0f}/km² (Erl)", "Fits capacity?"],
                   [[f"{a['R']:.2f}", f"{a['area']:.2f}", f"{a['demand']:.1f}", f"{c['demand']:.1f}",
                     ("<span class=ok>avg ✔</span> " if a["ok"] else "<span class=bad>avg ✘</span> ") +
                     ("<span class=ok>core ✔</span>" if c["ok"] else "<span class=bad>core ✘</span>")]
                    for a, c in zip(ctx["sweep_avg"], ctx["sweep_core"])])
    plan = _table(["Group", "Sector", "ARFCNs (10 per sector)"],
                  [[GROUP_NAMES[k], "ABC"[k % 3] + f" of site-type {k // 3 + 1}", ", ".join(map(str, arfcns(k, cfg)))] for k in range(12)])
    lb = _table(["Environment", "Distance", "Path loss DL", "RSSI at edge", "DL margin", "UL margin", "Call holds?", "Max range"],
                [[r["env"].title(), f"{r['d_km']:.2f} km", f"{r['pl_dl']:.1f} dB", f"{r['rx_dl']:.1f} dBm",
                  f"{r['margin_dl']:+.1f} dB", f"{r['margin_ul']:+.1f} dB",
                  "<span class=ok>YES</span>" if r["call_ok"] else "<span class=bad>NO</span>", f"{r['range_km']:.1f} km"]
                 for r in ctx["budget"]])
    ho = _table(["Margin H", "Handovers / route", "Ping-pongs / route", "Outage time"],
                [[f"{s['margin']} dB" + (" ★" if s["margin"] == ctx["ho"]["best_margin"] else ""), f"{s['handovers']:.1f}",
                  f"{s['pingpong']:.1f}", f"{s['outage_pct']:.2f} %"] for s in ctx["ho"]["summary"]])
    cv, v, u = ctx["cov"], ctx["verify"], ctx["umts"]
    kpis = [(f"{v['cells_in_city']}", "cells (sectors)"), (f"{v['sites_in_city']}", "BTS sites"), (f"{R:.2f} km", "cell radius"),
            ("4 / 12", "reuse pattern"), (f"{v['min_cochannel_D_over_R']:.1f}", "D / R"), (f"{cv['cov_pct']:.1f} %", "area covered"),
            (f"{cv['ci_median']:.1f} dB", "median C/I"), (f"{tilt:.1f}°", "down-tilt")]
    k = "".join(f"<div class=kpi><b>{a}</b><small>{b}</small></div>" for a, b in kpis)
    body = Template(open(Path(__file__).with_name("template.html")).read()).safe_substitute(
        CSS=CSS, CITY=cfg.city, AUTHOR=cfg.author, ROLL=cfg.roll, KPIS=k, R=f"{R:.2f}", ISD=f"{3*R:.1f}", SWEEP=sweep,
        PLAN=plan, LB=lb, HO=ho, ASCII=ASCII.replace("4.9", f"{tilt:.1f}"), TILT=f"{tilt:.1f}",
        CAP=f"{cap:.1f}", TCH=ctx["tch"], COVPCT=f"{cv['cov_pct']:.1f}", CIPCT=f"{cv['ci_pct']:.1f}", BOTH=f"{cv['both_pct']:.1f}",
        CIMED=f"{cv['ci_median']:.1f}", CIP10=f"{cv['ci_p10']:.1f}", INDOOR=f"{cv['indoor_pct']:.1f}", RSSIMIN=f"{cv['rssi_min']:.1f}", RSSIMED=f"{cv['rssi_median']:.1f}", MARGIN=f"{cfg.shadow_margin_db:.1f}",
        THR=f"{cfg.dl_threshold_dbm:.1f}", BEST=ctx["ho"]["best_margin"], GSMKM=f"{u['gsm900_km']:.1f}", UMTSKM=f"{u['umts2100_km']:.1f}",
        CORE_R=f"{ctx['core_R']:.2f}", EIRP=f"{cfg.bs_tx_dbm-cfg.combiner_loss_db-cfg.cable_loss_db+cfg.bs_gain_dbi:.1f}",
        GAIN=f"{ctx['edge_gain']:.1f}", DR=f"{v['min_cochannel_D_over_R']:.1f}",
        F_LAYOUT=fig("layout.png"), F_CAP=fig("capacity.png"), F_PL=fig("pathloss.png"), F_ANT=fig("antenna.png"),
        F_RSSI=fig("coverage_rssi.png"), F_CI=fig("coverage_ci.png"), F_HO=fig("handoff.png"))
    Path(out_file).write_text(body, encoding="utf-8")
