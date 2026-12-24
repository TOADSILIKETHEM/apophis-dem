"""Read one bodies CSV (written by viz/dump_frames.py) with the standard library.

Blender's bundled Python has numpy but no pandas.
"""
import csv


def read_bodies(path) -> "dict[str, dict[str, float]]":
    """{body name: {column: value}}, in file order; the first row of a name wins.
    A blank cell is nan; a column the file lacks is absent."""
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if "name" not in (reader.fieldnames or ()):
            raise ValueError(f"{path}: no 'name' column")
        rows = {}
        for row in reader:
            name = row.pop("name")
            if name not in rows:
                rows[name] = {k: float(v) if v else float("nan") for k, v in row.items()}
    return rows
