"""Okumura-Hata (and COST-231 Hata) empirical path-loss models. d in km, f in MHz."""
import numpy as np


def _a_hm(f, hm):
    lf = np.log10(f)
    return (1.1 * lf - 0.7) * hm - (1.56 * lf - 0.8)      # small/medium city


def hata_urban(f, hb, hm, d):
    d = np.asarray(d, float)
    return (69.55 + 26.16 * np.log10(f) - 13.82 * np.log10(hb) - _a_hm(f, hm)
            + (44.9 - 6.55 * np.log10(hb)) * np.log10(d))


def hata_suburban(f, hb, hm, d):
    return hata_urban(f, hb, hm, d) - 2 * np.log10(f / 28) ** 2 - 5.4


def hata_open(f, hb, hm, d):
    lf = np.log10(f)
    return hata_urban(f, hb, hm, d) - 4.78 * lf ** 2 + 18.33 * lf - 40.94


def cost231_urban(f, hb, hm, d, cm=3.0):
    """COST-231 extension (1.5-2 GHz) - used only for the UMTS-2100 comparison."""
    d = np.asarray(d, float)
    return (46.3 + 33.9 * np.log10(f) - 13.82 * np.log10(hb) - _a_hm(f, hm)
            + (44.9 - 6.55 * np.log10(hb)) * np.log10(d) + cm)


ENVIRONMENTS = {"urban": hata_urban, "suburban": hata_suburban, "open": hata_open}


def path_loss(env, f, hb, hm, d):
    """Path loss in dB; distance floored at 50 m (model is formally valid for 1-20 km)."""
    return ENVIRONMENTS[env](f, hb, hm, np.maximum(d, 0.05))


def max_range_km(env, f, hb, hm, max_pl, model=None):
    """Invert the log-distance law for the distance at which PL == max_pl."""
    fn = model or ENVIRONMENTS[env]
    pl1 = float(fn(f, hb, hm, 1.0))
    slope = 44.9 - 6.55 * np.log10(hb)
    return float(10 ** ((max_pl - pl1) / slope))
