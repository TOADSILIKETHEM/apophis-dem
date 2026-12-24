"""Code/blender_locate.py: find Blender installs and rank them."""
import pytest

import honours_code  # noqa: F401  (puts Code/ on sys.path)
import blender_locate as bl


def _install(tmp_path, rel, version=None):
    """An executable that answers --version like Blender does."""
    exe = tmp_path / rel
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_text(f'#!/bin/sh\necho "Blender {version}"\n' if version else "#!/bin/sh\nexit 3\n")
    exe.chmod(0o755)
    return exe


def test_version_from_path():
    v = bl.version_from_path
    assert v("/mnt/c/Program Files/Blender Foundation/Blender 5.3/blender.exe") == (5, 3)
    assert v("/home/jane/blender-5.2.1-linux-x64/blender") == (5, 2, 1)
    assert v("/usr/bin/blender") is None


def test_probe_version(tmp_path):
    assert bl.probe_version(str(_install(tmp_path, "a/blender", "5.3.0 LTS"))) == (5, 3, 0)
    assert bl.probe_version(str(_install(tmp_path, "b/blender"))) is None
    assert bl.probe_version(str(tmp_path / "missing")) is None


def test_newest_wins_without_path_entry(tmp_path):
    for d in ("blender-5.2.1-linux-x64", "blender-5.10.0-linux-x64", "blender-5.3.0-linux-x64"):
        _install(tmp_path, f"{d}/blender")
    found = bl.find_blenders(patterns=[f"{tmp_path}/blender*/blender"], which=lambda n: None)
    assert [b.version for b in found] == [(5, 10, 0), (5, 3, 0), (5, 2, 1)]


def test_supported_path_entry_beats_newer_install(tmp_path):
    on_path = _install(tmp_path, "bin/blender", "5.2.1")
    _install(tmp_path, "blender-5.3.0-linux-x64/blender")
    found = bl.find_blenders(probe=True, patterns=[f"{tmp_path}/blender*/blender"],
                             which=lambda n: str(on_path) if n == "blender" else None)
    assert found[0].path == str(on_path) and found[0].on_path


def test_old_blender_on_path_loses(tmp_path):
    # also without probe=True: Ubuntu's own old package is the common trap
    old = _install(tmp_path, "bin/blender", "4.0.2")
    _install(tmp_path, "blender-5.3.0-linux-x64/blender")
    for probe in (True, False):
        found = bl.find_blenders(probe=probe, patterns=[f"{tmp_path}/blender*/blender"],
                                 which=lambda n: str(old) if n == "blender" else None)
        assert found[0].version == (5, 3, 0) and found[-1].version == (4, 0, 2)


def test_symlink_is_listed_once(tmp_path):
    real = _install(tmp_path, "blender-5.3.0-linux-x64/blender")
    link = tmp_path / "bin" / "blender"
    link.parent.mkdir()
    link.symlink_to(real)
    found = bl.find_blenders(patterns=[f"{tmp_path}/blender*/blender"],
                             which=lambda n: str(link) if n == "blender" else None)
    assert len(found) == 1 and found[0].on_path


def test_nothing_found(tmp_path):
    assert bl.find_blenders(patterns=[f"{tmp_path}/none*"], which=lambda n: None) == []


def test_unknown_version_ranks_between_supported_and_old(tmp_path):
    _install(tmp_path, "Blender/blender.exe")  # Steam: no version in the path
    _install(tmp_path, "Blender 4.2/blender.exe")
    _install(tmp_path, "Blender 5.2/blender.exe")
    found = bl.find_blenders(patterns=[f"{tmp_path}/Blender*/blender.exe"], which=lambda n: None)
    assert [b.version for b in found] == [(5, 2), None, (4, 2)]
    assert [bl.is_supported(b) for b in found] == [True, None, False]


def test_windows_blender_beats_linux_one_of_the_same_version(tmp_path):
    _install(tmp_path, "blender-5.3.0-linux-x64/blender")
    win = _install(tmp_path, "Blender 5.3/blender.exe")
    found = bl.find_blenders(patterns=[f"{tmp_path}/blender*/blender", f"{tmp_path}/Blender*/blender.exe"],
                             which=lambda n: None)
    assert found[0].path == str(win) and len(found) == 2


@pytest.mark.parametrize("where", ["/mnt/[a-z]/Program Files/Blender Foundation", "/Applications", "/opt", "/snap/bin"])
def test_default_patterns_cover_the_usual_places(where):
    assert any(p.startswith(where) for p in bl.default_patterns())
