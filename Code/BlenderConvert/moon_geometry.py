"""Real 2029 Moon position for hyperbola flyby renders (pure Python + numpy, no bpy).

Imported by DEMCinematicSetup.py, which keys the Moon in hyperbola runs (bodies
CSV = Earth + Apophis only), tested by sobol/tests/test_moon_geometry.py.
Regenerate the table with regen_moon_table.py.

Frames: as sun_geometry.py. The table is geocentric, J2000 ecliptic; a
HyperbolaFrame's ``rotation`` carries it into the scene and its ``t_ca_sim_s``
maps sim time onto the real closest approach (sun_geometry.CA_EPOCH_TDB).

Provenance: JPL Horizons API, VECTORS, COMMAND='301', CENTER='500@399',
REF_PLANE='ECLIPTIC', km, TDB, queried 2026-10-30. 10-minute steps over
closest approach +- 3 days; linear interpolation errs by about 0.13 km
(chord sag of the Moon's orbit over one step).
"""

import functools
import os

import numpy as np

MOON_TABLE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'moon_ephemeris_2029.csv')


@functools.lru_cache(maxsize=None)
def _table(path):
    data = np.loadtxt(path, delimiter=',', comments='#', skiprows=3)
    return data[:, 0], data[:, 1:4]


def load_moon_table(path=MOON_TABLE_PATH):
    """``(dt_s (n,), xyz_km (n, 3))``: geocentric Moon, seconds after closest approach."""
    dt, xyz = _table(path)
    return dt.copy(), xyz.copy()


def moon_geocentric_j2000(dt_s):
    """Geocentric Moon (km, J2000 ecliptic) ``dt_s`` seconds after closest approach; None outside the table."""
    dt, xyz = _table(MOON_TABLE_PATH)
    if not dt[0] <= dt_s <= dt[-1]:
        return None
    return np.array([np.interp(dt_s, dt, xyz[:, k]) for k in range(3)])


def moon_offset_scene_km(frame, time_s):
    """Earth-to-Moon vector (km, scene axes) at sim time ``time_s``; None outside the table."""
    m = moon_geocentric_j2000(time_s - frame.t_ca_sim_s)
    return None if m is None else frame.rotation @ m


def moon_covers(frame, times_s):
    """True when every sim time in ``times_s`` falls inside the table."""
    dt, _ = _table(MOON_TABLE_PATH)
    return all(dt[0] <= t - frame.t_ca_sim_s <= dt[-1] for t in times_s)
