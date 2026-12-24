"""Earth without TheEarth1.blend: a round, matte blue ball in both Blender scripts."""
import json
import shutil
import subprocess

import numpy as np
import pytest

from tests._paths import BLENDER_EXE, CODE_WIN, WIN_TEMP, WIN_TEMP_WIN

pytestmark = [
    pytest.mark.skipif(not BLENDER_EXE.is_file(), reason="blender.exe not installed"),
    pytest.mark.skipif(not WIN_TEMP.is_dir(), reason="Windows Temp not mounted"),
]

_HEAD = r'''
import json, math, sys
from pathlib import Path
BC = {bc!r}
WORK = {work!r}
sys.path[:0] = [BC, str(Path(BC).parent)]
import bpy
import honours_paths
honours_paths.assets_dir = lambda: WORK + "/no_assets"
'''

_BUILD = {
    "instance": r'''
import DEMCinematicSetup as cin
cin.ensure_earth_placeholder(True, WORK + "/bodies")
''',
    "per_sphere": r'''
import DEMHeadlessRender as dhr
script = Path(BC) / dhr.SCRIPT_FOR_VIZ_PATH["per_sphere"]
src = dhr.patch_script_source("per_sphere", script.read_text(encoding="utf-8"),
                              grains_dir=WORK + "/grains", bodies_dir=WORK + "/bodies")
exec(compile(src, str(script), "exec"), {"__name__": "__main__", "__file__": str(script)})
''',
}

_REPORT = r'''
surf = bpy.data.objects["Surface"]
mesh = surf.data
radius = max(v.co.length for v in mesh.vertices)
# How far the drawn surface falls inside a true sphere, at worst: the outline's corners.
dip = 1.0 - min(((mesh.vertices[a].co + mesh.vertices[b].co) / 2).length
                for a, b in (e.vertices for e in mesh.edges)) / radius
bsdf = next((n for m in mesh.materials if m for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
print("EARTH_JSON:" + json.dumps({
    "radius": radius, "dip": dip, "smooth": all(p.use_smooth for p in mesh.polygons),
    "parent": surf.parent.name,
    "colour": list(bsdf.inputs["Base Color"].default_value) if bsdf else None,
    "roughness": bsdf.inputs["Roughness"].default_value if bsdf else None}))
'''


@pytest.mark.parametrize("path", sorted(_BUILD))
def test_earth_without_a_model_is_a_round_blue_ball(path):
    work = WIN_TEMP / f"plain_earth_{path}"
    shutil.rmtree(work, ignore_errors=True)
    for sub in ("grains", "bodies"):
        (work / sub).mkdir(parents=True, exist_ok=True)
    for i in range(2):
        np.savez(work / "grains" / f"sobol_{i:05d}.npz", grain_id=np.array([1, 2]), x_vis=np.array([-1.0, 1.0]),
                 y_vis=np.zeros(2), z_vis=np.zeros(2), Reff_vis=np.ones(2))
        (work / "bodies" / f"sobol_{i:05d}.csv").write_text(
            "name,time_s,x_au,y_au,z_au,x_km,y_km,z_km,h,Reff,m\n"
            f"Earth,{i * 60.0},0,0,0,0,0,0,0,6371,3e-6\n"
            f"Apophis,{i * 60.0},0,0,0,30000,{i * 100.0},0,0.1,0.1,1e-20\n")
    script = work / "scene.py"
    script.write_text(_HEAD.format(bc=CODE_WIN + r"\BlenderConvert", work=f"{WIN_TEMP_WIN}/plain_earth_{path}")
                      + _BUILD[path] + _REPORT, encoding="utf-8")
    r = subprocess.run([str(BLENDER_EXE), "--background", "--factory-startup", "--python-exit-code", "1",
                        "--python", f"{WIN_TEMP_WIN}/plain_earth_{path}/scene.py"],
                       capture_output=True, text=True, errors="replace", check=False)
    log = r.stdout + r.stderr
    assert r.returncode == 0, log[-3000:]
    earth = json.loads(next(ln for ln in log.splitlines() if ln.startswith("EARTH_JSON:"))[len("EARTH_JSON:"):])
    assert earth["radius"] == pytest.approx(6371.0 * 50, rel=1e-3)
    assert earth["parent"] == "Earth"
    assert earth["smooth"]
    assert earth["dip"] < 2e-4  # under a pixel even when Earth is wider than a 4K frame
    red, green, blue, _ = earth["colour"]
    assert blue > green > red
    assert earth["roughness"] >= 0.8
