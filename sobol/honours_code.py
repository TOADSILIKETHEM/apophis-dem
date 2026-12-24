"""Find the sibling Code/ folder and import its path resolver.

HONOURS_CODE_DIR overrides; otherwise Code/ is the folder beside sobol/.
"""
import os
import sys
from pathlib import Path

if os.environ.get("HONOURS_CODE_DIR"):
    # absolute for children too: they run with cwd=CODE_DIR and inherit this env var
    CODE_DIR = Path(os.environ["HONOURS_CODE_DIR"]).expanduser().absolute()
    os.environ["HONOURS_CODE_DIR"] = str(CODE_DIR)
else:
    CODE_DIR = Path(__file__).resolve().parent.parent / "Code"
if not (CODE_DIR / "honours_paths.py").is_file():
    sys.exit(f"Code folder not found at {CODE_DIR} (set HONOURS_CODE_DIR to the Code folder of apophis-dem).")
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

import honours_paths as paths  # noqa: E402,F401
