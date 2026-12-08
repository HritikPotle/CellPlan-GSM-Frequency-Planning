import numpy as np
import pytest
from cellplan.config import Config
from cellplan.network import build_network, erlang_b, verify_plan
from cellplan.propagation import hata_urban, hata_suburban, hata_open

CFG = Config()


def test_hata_urban_reference():
    assert hata_urban(947.5, 30, 1.5, 1.0) == pytest.approx(127.0, abs=0.2)


def test_environment_ordering():
    u, s, o = (f(947.5, 30, 1.5, 2.0) for f in (hata_urban, hata_suburban, hata_open))
    assert u > s > o


def test_erlang_b_table_value():
    assert erlang_b(10, 15) == pytest.approx(0.0365, abs=1e-3)


def test_frequency_plan_is_valid():
    v = verify_plan(build_network(CFG, 0.8), CFG)
    assert v["all_arfcn_used_once"]
    assert v["min_cochannel_D_over_R"] == pytest.approx(6.0, abs=1e-6)   # sqrt(3*12)
