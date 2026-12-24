"""Where the tests find the code, and the Windows tools that some of them drive."""
import os
import subprocess
from pathlib import Path

import pytest

from honours_code import CODE_DIR, paths as _paths

CODE = CODE_DIR
# Windows programs reach WSL files through this share.
CODE_WIN = _paths.to_windows_path(CODE)

# Blender integration tests drive a Windows blender.exe through WIN_TEMP. A native
# (non-.exe) Blender gives a path that never exists, so they skip.
BLENDER_EXE = (Path(_paths.blender_exe()) if _paths.is_windows_tool(_paths.blender_exe())
               else Path("/nonexistent/blender.exe"))


def _windows_temp() -> Path:
    """The Windows temporary folder as WSL sees it; a missing path without Windows."""
    if os.environ.get("HONOURS_WIN_TEMP"):
        return Path(os.environ["HONOURS_WIN_TEMP"])
    cmd = Path("/mnt/c/Windows/System32/cmd.exe")
    if cmd.is_file():
        try:
            r = subprocess.run([str(cmd), "/c", "echo %TEMP%"], capture_output=True, text=True,
                               errors="replace", timeout=30, cwd="/mnt/c")
            temp = r.stdout.strip()
            if temp[1:3] == ":\\":
                return Path(_paths._from_windows_drive(temp))
        except (OSError, subprocess.TimeoutExpired):
            pass
    return Path("/nonexistent/windows-temp")


WIN_TEMP = _windows_temp()
WIN_TEMP_WIN = _paths.to_windows_path(WIN_TEMP)

# Two earlier campaign runs that are too large to publish. Their owners can run
# these checks by pointing HONOURS_DATA_DIR at the folder that holds DEMCSVs/.
DATA = Path(_paths.data_dir())
FIXTURE_RUN = DATA / "DEMCSVs/_verify_lattice_fix/sobol_20260705_131545_baseline_58deg"
FIXTURE_RUN_WIN = _paths.to_windows_path(FIXTURE_RUN)
MIA_BODIES = DATA / "DEMCSVs/mia_full_B_s1_cb_x0.7/run_0001_bodies_output"
needs_fixture_run = pytest.mark.skipif(not FIXTURE_RUN.is_dir(), reason="needs an unpublished campaign run")
needs_mia_bodies = pytest.mark.skipif(not MIA_BODIES.is_dir(), reason="needs an unpublished campaign run")
