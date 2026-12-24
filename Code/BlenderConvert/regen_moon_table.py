"""Regenerate moon_ephemeris_2029.csv (the real 2029 Moon for moon_geometry.py) from JPL Horizons.

Stdlib + numpy (via regen_sun_constants). Queries Horizons VECTORS for the Moon
(301) with the same settings as regen_sun_constants.py: geocentric
(CENTER='500@399'), ecliptic of J2000, km, TDB, 10-minute steps over
2029-04-10 21:46 to 2029-04-16 21:46 (closest approach +- 3 days).
Writes dt_s (seconds after sun_geometry.CA_EPOCH_TDB) and x, y, z in km.

Needs network access. Run: python3 regen_moon_table.py
"""

import datetime
import os

import moon_geometry
import regen_sun_constants
import sun_geometry

START, STOP, STEP = '2029-04-10 21:46', '2029-04-16 21:46', '10 min'


def main():
    rows = regen_sun_constants.fetch_rows('301', start=START, stop=STOP, step=STEP)
    ca = datetime.datetime.strptime(sun_geometry.CA_EPOCH_TDB, '%Y-%m-%d %H:%M:%S')
    path = moon_geometry.MOON_TABLE_PATH
    with open(path, 'w', newline='') as f:
        f.write('# Moon (301), JPL Horizons API VECTORS, CENTER=500@399, REF_PLANE=ECLIPTIC, '
                f'REF_SYSTEM=ICRF, TDB, km; queried {datetime.date.today():%Y-%m-%d}\n')
        f.write(f'# {START} to {STOP} TDB, step {STEP}; dt_s = seconds after {sun_geometry.CA_EPOCH_TDB} TDB\n')
        f.write('dt_s,x_km,y_km,z_km\n')
        for when, state in rows:
            t = datetime.datetime.strptime(when.replace('A.D. ', '').split('.')[0], '%Y-%b-%d %H:%M:%S')
            x, y, z = state[:3]
            f.write(f'{(t - ca).total_seconds():.1f},{x:.6f},{y:.6f},{z:.6f}\n')
    print(f'wrote {len(rows)} rows to {os.path.basename(path)}')


if __name__ == '__main__':
    main()
