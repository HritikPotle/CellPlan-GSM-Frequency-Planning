"""3GPP-style sector antenna model (horizontal + vertical pattern, electrical down-tilt)."""
import numpy as np


def horizontal_atten(off_deg, bw):
    off = (np.asarray(off_deg, float) + 180.0) % 360.0 - 180.0
    return -np.minimum(12.0 * (off / bw) ** 2, 25.0)


def vertical_atten(depr_deg, tilt_deg, bw):
    return -np.minimum(12.0 * ((np.asarray(depr_deg, float) - tilt_deg) / bw) ** 2, 20.0)


def gain_dbi(off_deg, depr_deg, tilt_deg, cfg):
    rel = horizontal_atten(off_deg, cfg.h_beam_deg) + vertical_atten(depr_deg, tilt_deg, cfg.v_beam_deg)
    return cfg.bs_gain_dbi - np.minimum(-rel, 25.0)


def optimal_tilt(cfg, radius_km):
    """Tilt so the lower half-power point of the beam lands on the far cell vertex (2R)."""
    far_m = 2 * radius_km * 1000
    return float(np.degrees(np.arctan((cfg.hb_m - cfg.hm_m) / far_m)) + cfg.v_beam_deg / 2)
