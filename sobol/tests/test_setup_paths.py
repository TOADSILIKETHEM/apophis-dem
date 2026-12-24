"""sobol/setup_paths.py: write Code/local_paths.json and check the install."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import setup_paths as sp  # noqa: E402
from honours_code import paths as hp  # noqa: E402
from blender_locate import BlenderInstall  # noqa: E402


@pytest.fixture
def cfgfile(tmp_path, monkeypatch):
    f = tmp_path / "local_paths.json"
    monkeypatch.setenv("HONOURS_PATHS_FILE", str(f))
    for k in ("HONOURS_DATA_DIR", "HONOURS_BLENDER_ASSETS_DIR", "HONOURS_BLENDER_EXE",
              "HONOURS_PREPROCESS_PYTHON", "HONOURS_CYCLES_DEVICE"):
        monkeypatch.delenv(k, raising=False)
    hp.load(reload=True)
    yield f
    monkeypatch.delenv("HONOURS_PATHS_FILE")
    hp.load(reload=True)


def test_flags_write_config(cfgfile, tmp_path):
    rc = sp.main(["--data-dir", str(tmp_path), "--blender", "/usr/bin/blender",
                  "--python", sys.executable, "--device", "cpu"])
    assert rc == 0
    data = json.loads(cfgfile.read_text())
    assert data["data_dir"] == str(tmp_path) and data["cycles_device"] == "cpu"
    assert hp.blender_exe() == "/usr/bin/blender"


def test_flags_merge_into_existing_file(cfgfile, tmp_path):
    sp.main(["--data-dir", str(tmp_path)])
    sp.main(["--device", "cpu"])
    data = json.loads(cfgfile.read_text())
    assert data["data_dir"] == str(tmp_path) and data["cycles_device"] == "cpu"


def test_bad_device_rejected_before_writing(cfgfile):
    with pytest.raises(SystemExit):
        sp.main(["--device", "tpu"])
    assert not cfgfile.exists()


def test_check_reports_missing_things(cfgfile, tmp_path):
    sp.main(["--data-dir", str(tmp_path / "nope"), "--blender", str(tmp_path / "noblender"),
             "--python", sys.executable])
    rows = {item: ok for item, ok, _, _ in sp.check()}
    assert rows["data_dir"] is False
    assert rows["blender_exe"] is False
    assert rows["preprocess_python"] is True


def test_check_says_how_to_fix_a_missing_data_folder(cfgfile, tmp_path, capsys):
    gone = tmp_path / "nope"
    sp.main(["--data-dir", str(gone), "--python", sys.executable])
    detail = {item: d for item, _, _, d in sp.check()}["data_dir"]
    assert detail.startswith(f"no folder at {gone}")
    assert "Create it" in detail and "setup_paths.py --data-dir <path>" in detail


def test_missing_assets_are_optional(cfgfile, tmp_path):
    # The repository has no .blend/HDRI: renders fall back, so --check passes without them.
    sp.main(["--data-dir", str(tmp_path), "--python", sys.executable])
    rows = {item: (ok, required) for item, ok, required, _ in sp.check()}
    assert rows["asset:Blenders/11.blend"] == (False, False)
    assert rows["asset:TheEarth1.blend"] == (False, False)


def test_check_exit_code_ignores_optional_rows(cfgfile, tmp_path, monkeypatch):
    monkeypatch.setattr(sp, "check", lambda: [("data_dir", True, True, ""), ("asset:x", False, False, "")])
    assert sp.main(["--check"]) == 0
    monkeypatch.setattr(sp, "check", lambda: [("data_dir", False, True, "")])
    assert sp.main(["--check"]) == 1


def _fake_blender(tmp_path, version="5.3.0"):
    """Answers the version probe; logs each start to <tmp>/blender_calls."""
    exe = tmp_path / "blender"
    exe.write_text(f'#!/bin/sh\necho x >> "{tmp_path}/blender_calls"\necho "BLENDER_VERSION {version} LTS"\n')
    exe.chmod(0o755)
    return exe


def _rows():
    return {item: (ok, required, detail) for item, ok, required, detail in sp.check()}


def test_check_starts_blender_once(cfgfile, tmp_path):
    sp.main(["--data-dir", str(tmp_path), "--blender", str(_fake_blender(tmp_path))])
    assert _rows()["blender_version"] == (True, True, "Blender 5.3.0")
    assert (tmp_path / "blender_calls").read_text().count("x") == 1


@pytest.mark.parametrize("version,ok,required", [("4.0.2", False, True), ("5.2.1", False, False), ("5.4.0", False, False)])
def test_check_grades_other_blender_versions(cfgfile, tmp_path, version, ok, required):
    # too old = failure; another supported version = warning
    sp.main(["--data-dir", str(tmp_path), "--blender", str(_fake_blender(tmp_path, version))])
    row = _rows()["blender_version"]
    assert row[:2] == (ok, required) and version in row[2]
    assert ("5.2" if required else "5.3.0") in row[2]


def test_check_reports_blender_that_cannot_start(cfgfile, tmp_path):
    exe = tmp_path / "blender"
    exe.write_text("not a program")  # a file, but not executable
    sp.main(["--data-dir", str(tmp_path), "--blender", str(exe)])
    row = _rows()["blender_version"]
    assert row[:2] == (False, True) and "could not run" in row[2]


def test_check_reports_hung_blender(cfgfile, tmp_path, monkeypatch):
    import subprocess
    sp.main(["--data-dir", str(tmp_path), "--blender", str(_fake_blender(tmp_path))])
    real = subprocess.run

    def run(cmd, *a, **kw):
        if "blender" in str(cmd[0]):
            raise subprocess.TimeoutExpired(cmd, kw.get("timeout"))
        return real(cmd, *a, **kw)
    monkeypatch.setattr(sp.subprocess, "run", run)
    row = _rows()["blender_version"]
    assert row[:2] == (False, True) and "timed out" in row[2]


def test_check_says_how_blender_was_chosen(cfgfile, tmp_path, found):
    exe = _fake_blender(tmp_path)
    found([BlenderInstall(str(exe), (5, 3, 0))])
    rows = {i: (ok, d) for i, ok, _, d in sp.check()}
    assert rows["blender_exe"] == (True, f"{exe} (automatic)")


def test_check_reports_a_vanished_blender(cfgfile, tmp_path, found):
    found([BlenderInstall("/opt/blender-5.3.0/blender", (5, 3, 0))])
    sp.main(["--data-dir", str(tmp_path), "--blender", "/gone/blender"])
    ok, required, detail = _rows()["blender_exe"]
    assert not ok and required and "/gone/blender" in detail and "--blender auto" in detail


def test_check_creates_the_default_data_dir_only(cfgfile, tmp_path, found, monkeypatch):
    found([])
    monkeypatch.setattr(hp, "DEFAULT_DATA_DIR", str(tmp_path / "data"))
    assert _rows()["data_dir"] == (True, True, str(tmp_path / "data"))
    assert (tmp_path / "data").is_dir()
    sp.main(["--data-dir", str(tmp_path / "typo")])
    assert _rows()["data_dir"][0] is False and not (tmp_path / "typo").exists()


def test_blender_auto_removes_saved_path(cfgfile, tmp_path):
    sp.main(["--blender", "/opt/old/blender"])
    sp.main(["--blender", "auto"])
    assert "blender_exe" not in json.loads(cfgfile.read_text())


# -- final-review fixes (2026-10-10) --

def test_relative_and_home_paths_are_stored_absolute(cfgfile, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    sp.main(["--data-dir", "pack/data", "--assets-dir", "~/assets", "--python", "venv/bin/python",
             "--blender", "blender"])
    data = json.loads(cfgfile.read_text())
    assert data["data_dir"] == str(tmp_path / "pack" / "data")
    assert data["assets_dir"] == str(tmp_path / "home" / "assets")
    assert data["preprocess_python"] == str(tmp_path / "venv" / "bin" / "python")
    assert data["blender_exe"] == "blender"  # bare name on PATH stays a name


def test_broken_config_check_is_one_clean_line(cfgfile, capsys):
    cfgfile.write_text("{not json", encoding="utf-8")
    assert sp.main(["--check"]) == 1
    err = capsys.readouterr()
    assert "local_paths.json" in err.out + err.err
    assert "Traceback" not in err.out + err.err


def test_broken_config_can_be_rewritten(cfgfile, tmp_path):
    cfgfile.write_text("{not json", encoding="utf-8")
    assert sp.main(["--data-dir", str(tmp_path)]) == 0
    assert json.loads(cfgfile.read_text())["data_dir"] == str(tmp_path)


def _answers(monkeypatch, *replies):
    it = iter(replies)
    monkeypatch.setattr("builtins.input", lambda prompt="": next(it))


def test_prompt_enter_lets_derived_paths_follow_new_data_dir(cfgfile, tmp_path, monkeypatch):
    # data_dir, assets_dir, blender_exe, preprocess_python, cycles_device
    _answers(monkeypatch, str(tmp_path / "viz"), "", "/usr/bin/blender", "", "")
    assert sp.main([]) == 0
    data = json.loads(cfgfile.read_text())
    assert "assets_dir" not in data and "preprocess_python" not in data
    assert hp.assets_dir() == str(tmp_path / "viz") + "/BlenderConvert"


def test_prompt_enter_keeps_paths_the_file_already_set(cfgfile, tmp_path, monkeypatch):
    sp.main(["--assets-dir", str(tmp_path / "pack")])
    _answers(monkeypatch, str(tmp_path / "viz"), "", "", "", "")
    assert sp.main([]) == 0
    assert json.loads(cfgfile.read_text())["assets_dir"] == str(tmp_path / "pack")


def test_prompt_enter_on_broken_config_writes_no_blank_paths(cfgfile, tmp_path, monkeypatch):
    cfgfile.write_text("{not json", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    _answers(monkeypatch, str(tmp_path / "viz"), "", "", "", "")
    assert sp.main([]) == 0
    data = json.loads(cfgfile.read_text())
    assert "assets_dir" not in data and "preprocess_python" not in data
    assert hp.preprocess_python() == sys.executable


def test_prompt_accepts_a_number(cfgfile, tmp_path, monkeypatch, found):
    found([BlenderInstall("/a/blender", (5, 3, 0)), BlenderInstall("/b/blender", (5, 2, 1))])
    _answers(monkeypatch, str(tmp_path), "", "2", "", "")
    assert sp.main([]) == 0
    assert json.loads(cfgfile.read_text())["blender_exe"] == "/b/blender"


def test_prompt_lists_installs_and_asks_again_for_a_number_outside(cfgfile, tmp_path, monkeypatch, found, capsys):
    found([BlenderInstall("/a/blender", (5, 3, 0)), BlenderInstall("/b/blender", (4, 0, 2))])
    _answers(monkeypatch, str(tmp_path), "", "3", "0", "1", "", "")
    assert sp.main([]) == 0
    assert json.loads(cfgfile.read_text())["blender_exe"] == "/a/blender"
    out = capsys.readouterr().out
    assert "1. 5.3.0" in out and "/a/blender" in out and "2. 4.0.2" in out and "too old" in out


def test_prompt_enter_stays_automatic(cfgfile, tmp_path, monkeypatch, found):
    found([BlenderInstall("/a/blender", (5, 3, 0))])
    _answers(monkeypatch, str(tmp_path), "", "", "", "")
    sp.main([])
    assert "blender_exe" not in json.loads(cfgfile.read_text())


def test_prompt_auto_forgets_a_saved_path(cfgfile, tmp_path, monkeypatch, found):
    found([BlenderInstall("/a/blender", (5, 3, 0))])
    sp.main(["--blender", "/opt/old/blender"])
    _answers(monkeypatch, str(tmp_path), "", "auto", "", "")
    sp.main([])
    assert "blender_exe" not in json.loads(cfgfile.read_text())


# -- PHANTOM programs (needed to simulate, not to render) --

def test_check_names_missing_phantom_programs(cfgfile, tmp_path, found, monkeypatch):
    found([])
    monkeypatch.setattr(sp, "SOBOL_DIR", tmp_path)
    (tmp_path / "phantom").write_text("")
    ok, required, detail = _rows()["phantom programs"]
    assert (ok, required) == (False, False)
    assert "phantomsetup" in detail and "phantomflyby" in detail and "make -C sobol" in detail and "demtools" in detail
    assert "phantom," not in detail
    for name in sp.PHANTOM_PROGRAMS:
        (tmp_path / name).write_text("")
    assert _rows()["phantom programs"] == (True, False, str(tmp_path))
