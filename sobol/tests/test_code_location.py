"""The scripts for pasting into Blender find the Code folder."""
from pathlib import Path

from tests._paths import CODE


def test_gui_fallback_dir_uses_configured_code_checkout(monkeypatch):
    # Exercise the actual bootstrap without requiring Blender imports.
    import ast
    import os
    from types import SimpleNamespace

    monkeypatch.setenv("HONOURS_CODE_DIR", str(CODE))
    for name in ("DEMBulkInstanceBlender.py", "DEMBulkVizBlender.py"):
        src = (CODE / "BlenderConvert" / name).read_text(encoding="utf-8")
        tree = ast.parse(src)
        first = next(i for i, node in enumerate(tree.body)
                     if isinstance(node, ast.Assign) and any(
                         isinstance(t, ast.Name) and t.id == "_DEFAULT_BLENDER_CONVERT_DIR"
                         for t in node.targets))
        last = next(i for i, node in enumerate(tree.body)
                    if isinstance(node, ast.Import) and any(a.name == "DEMCinematicSetup" for a in node.names))
        bootstrap = ast.Module(body=tree.body[first:last], type_ignores=[])
        namespace = {"os": os, "sys": SimpleNamespace(path=[])}
        exec(compile(bootstrap, name, "exec"), namespace)
        assert Path(namespace["BLENDER_CONVERT_DIR"]) == CODE / "BlenderConvert"
        assert (Path(namespace["BLENDER_CONVERT_DIR"]) / "DEMCinematicSetup.py").is_file()
