"""Runner: one all-fixed run (num_samples 1) and SOBOL_REPORT_BATCH_DIR."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import params_schema as ps
import run_mass_sobol_phantom as runner

FIXED = ["--use-dem-fixed", "true", "--np-apophis", "300", "--spin-period-fixed", "30"]


def test_single_run_needs_no_dimension():
    runner.validate_args(runner.parse_args(FIXED + ["--num-samples", "1"]))


def test_zero_dims_still_rejected_for_sweeps():
    with pytest.raises(ValueError, match="No varying dimensions"):
        runner.validate_args(runner.parse_args(FIXED))  # num_samples defaults to 8


def test_zero_dims_still_rejected_with_saltelli():
    with pytest.raises(ValueError):
        runner.validate_args(runner.parse_args(FIXED + ["--num-samples", "1", "--saltelli-n", "4"]))


def test_single_mode_form_passes_check():
    fv = ps.from_argv(FIXED)
    assert ps.check(ps.to_argv(ps.apply_mode(fv, "single"))).error is None


def test_report_batch_dir(tmp_path, monkeypatch):
    report = tmp_path / "batch_dir.txt"
    monkeypatch.setenv(runner.REPORT_BATCH_DIR_ENV, str(report))
    monkeypatch.setattr(sys, "argv", ["run_mass_sobol_phantom.py", "--output-root", str(tmp_path / "out"),
                                      *FIXED, "--num-samples", "1"])

    def stop(*_a, **_k):
        raise RuntimeError("stop after report")

    monkeypatch.setattr(runner, "preflight", stop)
    assert runner.main() == 1
    batch = Path(report.read_text(encoding="utf-8").strip())
    assert batch.parent == (tmp_path / "out").resolve()
    assert batch.name.startswith("sobol_")


def test_no_report_without_env(tmp_path, monkeypatch):
    monkeypatch.delenv(runner.REPORT_BATCH_DIR_ENV, raising=False)
    runner._report_batch_dir(tmp_path / "x")  # no file named anywhere, no error
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("extra", [[], ["--body-source", "settled", "--encounter", "hyperbola", "--flyby-rp-km", "7800",
                                        "--flyby-vinf-kms", "5.9", "--tmax-hours", "40", "--dtmax-hours", "0.5"]])
def test_missing_phantom_programs_give_the_build_command(tmp_path, extra):
    import subprocess
    sobol = Path(runner.__file__).parent
    fixed = FIXED[:4] if extra else FIXED
    r = subprocess.run([sys.executable, str(sobol / "run_mass_sobol_phantom.py"), "--base-dir", str(sobol), "--prefix", "sobol",
                        "--phantom-dir", str(tmp_path / "empty"), "--output-root", str(tmp_path / "out"),
                        "--num-samples", "1", *fixed, *extra], capture_output=True, text=True, timeout=60)
    out = r.stdout + r.stderr
    assert r.returncode != 0 and "Traceback" not in out, out
    assert "phantomsetup" in out and "README.md" in out and "make -C sobol" in out, out


def test_relative_phantom_dir_works_from_a_run_folder(tmp_path, monkeypatch):
    # settling and the flyby start the programs with another working directory
    for name in ("phantom", "phantomsetup"):
        (tmp_path / "progs").mkdir(exist_ok=True)
        (tmp_path / "progs" / name).write_text("")
    monkeypatch.chdir(tmp_path)
    base = Path(runner.__file__).parent
    args = runner.parse_args(FIXED + ["--num-samples", "1", "--phantom-dir", "progs"])
    _, _, setup_bin, phantom_bin = runner.preflight(args, base, tmp_path / "out")
    assert setup_bin == tmp_path / "progs" / "phantomsetup" and phantom_bin == tmp_path / "progs" / "phantom"


def test_shape_file_without_a_crop_is_refused():
    # A lattice body is a sphere unless the crop is on; the mesh was ignored without a word.
    shape = ["--shape-file", str(runner.resolve_default_shape_file()), "--num-samples", "1"]
    with pytest.raises(ValueError, match="--use-shape-crop-fixed true"):
        runner.validate_args(runner.parse_args(FIXED + shape))
    runner.validate_args(runner.parse_args(FIXED + shape + ["--use-shape-crop-fixed", "true"]))


def test_shape_file_is_accepted_for_settled_bodies():
    runner.validate_args(runner.parse_args(FIXED + [
        "--num-samples", "1", "--body-source", "settled",
        "--shape-file", str(runner.resolve_default_shape_file())]))
