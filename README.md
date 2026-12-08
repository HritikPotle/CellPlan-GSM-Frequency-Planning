# 📡 CellPlan — Cellular Frequency Planning & Propagation Analysis

> RF-engineering study for a 5 km-radius city (Vasai-Virar): **GSM 900, 4/12 reuse, Okumura-Hata, sector-antenna tilt design and handover simulation** — fully reproducible Python, auto-generated HTML report.

![layout](outputs/figures/layout.png)

## ✨ What makes this different
| Typical submission | CellPlan |
|---|---|
| Hand-drawn hexagons, assumed radius | Radius **derived** from Erlang-B capacity (sweep + coverage check) |
| Frequency table in a document | **Programmatic ARFCN plan** with automatic verification (D/R = √(3N) = 6) |
| Single Hata number | Urban / suburban / open **DL + UL link budget** with shadowing margin |
| Antenna "described" | 3GPP-style pattern model, **optimised down-tilt**, side-view diagram |
| Handover as text | **Monte-Carlo drive-test simulation** of hysteresis vs ping-pong vs outage |
| Plain Word report | Dark-theme, print-ready **HTML report** with KPIs and 7 figures |

## 🚀 Run
```bash
pip install -r requirements.txt
python run.py            # prints results in the terminal AND opens the report in your browser (--no-open to skip)
python run.py --radius 0.5   # what-if: dense-urban microcells
python -m pytest -q
```
Open `outputs/report.html` (Ctrl+P → *Save as PDF* for a PDF copy).

## 🗂 Structure
```
cellplan/  config.py      all RF/traffic assumptions (single source of truth)
           propagation.py Okumura-Hata urban/suburban/open, COST-231
           antenna.py     horizontal/vertical pattern, optimal tilt
           network.py     hex layout, 4/12 ARFCN plan, Erlang-B, verification
           analysis.py    link budget, coverage & C/I maps, handover simulation
           plots.py / report.py / template.html   figures + HTML report
run.py     CLI entry point        tests/   unit tests
```

## 🧠 Method in one minute
1. **Capacity → radius:** 10 carriers/sector → 77 TCH → Erlang-B @ 2 % GoS; largest R that carries 1500 users/km² × 25 mE.
2. **Layout:** 3-sector sites on a triangular lattice (ISD = 3R), hexagon cells; dense core suggests R ≈ 0.5 km.
3. **Frequency plan:** ARFCN 1-120 split into 12 interleaved groups (A1…C4); co-channel distance verified numerically.
4. **Propagation:** Hata models → edge RSSI, DL/UL margins, max range per environment.
5. **Antenna:** 30 m mast, 17.5 dBi, 65°×7°, tilt = atan(hb/2R) + 3.5°.
6. **Interference & handover:** best-server C/I map; PBGT handover with hysteresis chosen by simulation.

## 📚 References
Hata (1980) · ETSI GSM 05.05 · 3GPP TR 36.814 antenna model · COST-231 · Rappaport, *Wireless Communications*.

*Author: Hritik Potle · T.Y.B.Sc. CS · VIVA College, Virar*
