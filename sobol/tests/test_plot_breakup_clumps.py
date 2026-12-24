"""Analysis/plot_breakup_clumps.py finds Earth in both kinds of run."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "Analysis"))
import plot_breakup_clumps as pbc

FIX = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("run, row, rp_km", [
    ("particle_flyby_np300", 0, 38000),  # hyperbola: Earth is the only sink
    ("particle_np300", 3, 33877),        # solar system: after the Sun, Mercury and Venus; two-body estimate
])
def test_earth_is_found_without_a_flag(run, row, rp_km):
    dump = FIX / run / "sobol_00000"
    assert pbc.find_earth_row(dump) == row
    assert pbc.pericentre_from_orbit(dump, pbc.find_earth_row(dump))[1] == pytest.approx(rp_km, rel=1e-3)
