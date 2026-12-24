"""Code/BlenderConvert/bodies_csv.py: bodies rows without pandas, which Blender lacks."""
import ast
import math
import sys

import pytest

from tests._paths import CODE

sys.path.insert(0, str(CODE / "BlenderConvert"))
import bodies_csv  # noqa: E402


def _csv(tmp_path, text):
    p = tmp_path / "b.csv"
    p.write_bytes(text.encode())
    return p


def test_rows_by_name_first_row_wins(tmp_path):
    p = _csv(tmp_path, "name,time_s,x_km\r\nEarth,60.5,-1e-10\r\nApophis,60.5,4.25\r\nApophis,60.5,9\r\n")
    rows = bodies_csv.read_bodies(p)
    assert list(rows) == ["Earth", "Apophis"]
    assert rows["Apophis"] == {"time_s": 60.5, "x_km": 4.25}
    assert rows["Earth"]["x_km"] == -1e-10


def test_blank_cell_is_nan_and_missing_column_is_absent(tmp_path):
    rows = bodies_csv.read_bodies(_csv(tmp_path, "name,time_s\nEarth,\n"))
    assert math.isnan(rows["Earth"]["time_s"]) and "x_km" not in rows["Earth"]


def test_file_without_names_is_a_value_error(tmp_path):
    for text in ("", "x_km\n1\n"):
        with pytest.raises(ValueError, match="name"):
            bodies_csv.read_bodies(_csv(tmp_path, text))


def test_matches_pandas_on_a_converted_dump(tmp_path):
    # the preprocess writes these files with pandas
    import pandas as pd
    df = pd.DataFrame({"name": ["Earth", "Apophis"], "time_s": [23488.96442234444] * 2,
                       "x_km": [0.1 + 0.2, -46730.100466637836]})
    df.to_csv(tmp_path / "c.csv", index=False)
    rows = bodies_csv.read_bodies(tmp_path / "c.csv")
    assert rows == {n: {"time_s": t, "x_km": x} for n, t, x in df.itertuples(index=False)}


def test_blender_scripts_import_only_what_blender_ships():
    banned = {"pandas", "scipy", "skimage", "sarracen"}
    for path in [*(CODE / "BlenderConvert").glob("*.py"), CODE / "viz" / "viz_preprocess_lite.py"]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            assert not banned & {n.split(".")[0] for n in names}, f"{path.name}:{node.lineno}"
