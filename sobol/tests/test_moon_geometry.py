"""Real 2029 Moon geometry (Code/BlenderConvert/moon_geometry.py, pure Python).

Reference values: JPL Horizons, geocentric ecliptic J2000, queried 2026-10-30.
"""

import math
import sys

import numpy as np
import pytest

from tests._paths import CODE
from tests.test_sun_geometry import _rotation_about

sys.path.insert(0, str(CODE / 'BlenderConvert'))
import moon_geometry as mg  # noqa: E402
import sun_geometry as sg  # noqa: E402


def test_table_spans_flyby():
    dt, xyz = mg.load_moon_table()
    assert len(dt) == 865
    assert dt[0] == pytest.approx(-3 * 86400.0) and dt[-1] == pytest.approx(3 * 86400.0)
    assert np.diff(dt) == pytest.approx(np.full(864, 600.0))
    r = np.linalg.norm(xyz, axis=1)
    assert r.min() > 356000.0 and r.max() < 407000.0


def test_moon_at_closest_approach_matches_horizons():
    m = mg.moon_geocentric_j2000(0.0)
    assert np.linalg.norm(m) == pytest.approx(406369.0, abs=2.0)
    apo = np.array(sg.R_CA_KM)
    to_e, to_m = -apo / np.linalg.norm(apo), (m - apo) / np.linalg.norm(m - apo)
    assert math.degrees(math.acos(to_e @ to_m)) == pytest.approx(78.7, abs=0.1)
    assert np.linalg.norm(mg.moon_geocentric_j2000(86400.0)) == pytest.approx(405411.0, abs=2.0)


def test_outside_table_is_none():
    assert mg.moon_geocentric_j2000(3 * 86400.0 + 1.0) is None
    assert mg.moon_geocentric_j2000(-3 * 86400.0 - 1.0) is None


def test_offset_rotates_with_frame():
    R = _rotation_about((1, 2, 3), 0.7)
    fr = sg.HyperbolaFrame(rotation=R, t_ca_sim_s=1000.0, rp_km=8000.0, ecc=1.5)
    np.testing.assert_allclose(mg.moon_offset_scene_km(fr, 4600.0),
                               R @ mg.moon_geocentric_j2000(3600.0), rtol=1e-12)
    assert mg.moon_covers(fr, [1000.0 - 86400.0, 1000.0 + 86400.0])
    assert not mg.moon_covers(fr, [1000.0, 1000.0 + 4 * 86400.0])
