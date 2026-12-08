"""Central, immutable configuration for the study (all RF assumptions live here)."""
from dataclasses import dataclass
from statistics import NormalDist


@dataclass(frozen=True)
class Config:
    # --- study area -------------------------------------------------------
    city: str = "Vasai-Virar"
    author: str = "Hritik Potle"
    roll: str = "80"
    city_radius_km: float = 5.0
    # --- radio ------------------------------------------------------------
    f_dl_mhz: float = 947.5          # GSM900 downlink mid-band (935-960 MHz)
    f_ul_mhz: float = 902.5          # GSM900 uplink mid-band   (890-915 MHz)
    hb_m: float = 30.0               # base-station antenna height
    hm_m: float = 1.5                # mobile antenna height
    bs_tx_dbm: float = 43.0          # 20 W per carrier
    combiner_loss_db: float = 3.0
    cable_loss_db: float = 2.0
    bs_gain_dbi: float = 17.5        # 65 deg sector panel
    ms_tx_dbm: float = 33.0          # GSM900 class 4 handset
    ms_sens_dbm: float = -102.0      # GSM 05.05 reference sensitivity
    bs_sens_dbm: float = -110.0
    body_loss_db: float = 3.0
    div_gain_db: float = 3.0         # BTS receive diversity
    shadow_sigma_db: float = 8.0     # log-normal shadowing (urban)
    edge_prob: float = 0.90          # cell-edge location probability
    ci_min_db: float = 12.0          # GSM 9 dB + 3 dB margin
    # --- traffic ----------------------------------------------------------
    avg_users_km2: float = 1500.0    # busy-hour active subscribers per km2
    core_users_km2: float = 4000.0   # dense urban core
    erl_per_user: float = 0.025      # 25 mE
    gos: float = 0.02                # 2 % blocking
    # --- frequency plan ---------------------------------------------------
    n_arfcn: int = 120               # ARFCN 1-120 (121-124 kept as guard)
    n_groups: int = 12               # 4/12 reuse -> 12 groups
    signalling_ts: int = 3           # BCCH + SDCCH overhead per sector
    # --- antenna ----------------------------------------------------------
    h_beam_deg: float = 65.0
    v_beam_deg: float = 7.0
    seed: int = 7

    @property
    def shadow_margin_db(self) -> float:
        return NormalDist().inv_cdf(self.edge_prob) * self.shadow_sigma_db

    @property
    def dl_threshold_dbm(self) -> float:
        """Mean signal needed at the cell edge for the target edge probability."""
        return self.ms_sens_dbm + self.shadow_margin_db
