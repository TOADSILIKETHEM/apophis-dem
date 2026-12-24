"""Inputs required by a fresh source checkout must travel with the repository."""
from pathlib import Path

import run_mass_sobol_phantom as runner


def test_default_shape_is_bundled_and_stages_its_mesh(tmp_path):
    repo = Path(runner.__file__).resolve().parent
    shape = runner.resolve_default_shape_file()
    assert shape.is_relative_to(repo), "Default shape depends on files outside the repository"
    staged = runner.stage_shape_assets(shape, tmp_path)
    assert staged == "apophis.shape"
    assert (tmp_path / staged).read_text().splitlines()[-1] == "mesh apophis_v233s7.obj 0.170"
    assert (tmp_path / "apophis_v233s7.obj").stat().st_size > 0
