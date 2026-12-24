"""Single-scale helpers (BlenderConvert/scene_scale.py).

The Earth asset is authored at 0.2 BU/km; at 50 BU/km it is appended ~250x larger,
so every world-unit length in its materials must follow (spec 2026-10-31).
"""
import json
import subprocess
import sys
from types import SimpleNamespace as NS

import pytest

from tests._paths import CODE, CODE_WIN, BLENDER_EXE
from tests.test_dem_headless_paths import BLENDERCONVERT_WIN, WIN_TEMP, WIN_TEMP_WIN

sys.path.insert(0, str(CODE / 'BlenderConvert'))
import DEMHeadlessRender as dhr  # noqa: E402
import scene_scale as ss  # noqa: E402


def _inp(name, value, linked=False):
    return NS(name=name, default_value=value, is_linked=linked)


def _node(kind, **inputs):
    return NS(type=kind, inputs={k: _inp(k, *v) if isinstance(v, tuple) else _inp(k, v)
                                 for k, v in inputs.items()})


def _mat(name, nodes, method='BOTH'):
    return NS(name=name, node_tree=NS(nodes=nodes), displacement_method=method)


def _obj(name, *mats):
    return NS(name=name, material_slots=[NS(material=m) for m in mats])


def _earth_stub(linked_density=False):
    atmo = _obj('Atmosphere', _mat('Material.002', [
        _node('VOLUME_SCATTER', Density=(0.05, linked_density)), _node('OUTPUT_MATERIAL')]))
    clouds = _obj('Clouds.001', _mat('Material.004', [
        _node('SUBSURFACE_SCATTERING', Scale=3.0), _node('BSDF_TRANSPARENT')]))
    surf = _obj('Surface', _mat('Material.001', [_node('BSDF_PRINCIPLED')]))
    return atmo, clouds, surf


def _density(obj):
    return obj.material_slots[0].material.node_tree.nodes[0].inputs['Density'].default_value


def _sss_scale(obj):
    return obj.material_slots[0].material.node_tree.nodes[0].inputs['Scale'].default_value


def test_rescale_divides_density_multiplies_sss_and_bumps_clouds_and_surface():
    atmo, clouds, surf = _earth_stub()
    out = ss.rescale_earth_materials([surf, atmo, clouds], 250.0)
    assert _density(atmo) == pytest.approx(0.05 / 250.0)
    assert _sss_scale(clouds) == pytest.approx(750.0)
    assert clouds.material_slots[0].material.displacement_method == 'BUMP'
    assert surf.material_slots[0].material.displacement_method == 'BUMP'
    assert atmo.material_slots[0].material.displacement_method == 'BOTH'
    assert out == {'density': ['Material.002'], 'sss': ['Material.004'],
                   'bump': ['Material.001', 'Material.004']}


def test_rescale_shared_material_patched_once():
    atmo, _, _ = _earth_stub()
    twin = _obj('Atmosphere.001', atmo.material_slots[0].material)
    out = ss.rescale_earth_materials([atmo, twin], 250.0)
    assert _density(atmo) == pytest.approx(0.05 / 250.0)
    assert out['density'] == ['Material.002']


def test_rescale_skips_missing_parts():
    _, _, surf = _earth_stub()
    empty_slot = NS(name='Surface.001', material_slots=[NS(material=None)])
    out = ss.rescale_earth_materials([surf, empty_slot], 250.0)
    assert out == {'density': [], 'sss': [], 'bump': ['Material.001']}


def test_rescale_rejects_linked_density():
    atmo, _, _ = _earth_stub(linked_density=True)
    with pytest.raises(ValueError, match='Material.002'):
        ss.rescale_earth_materials([atmo], 250.0)


_REAL_ASSET = r'''
import json, os, sys
sys.path.insert(0, r"{bc}")
sys.path.insert(0, r"{code}")
import bpy
import DEMCinematicSetup as cin
import scene_scale
if not os.path.isfile(cin.EARTH_MODEL_PATH):
    print("NO_ASSET"); sys.exit(0)
with bpy.data.libraries.load(cin.EARTH_MODEL_PATH, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in cin.EARTH_PART_NAMES]
objs = [o for o in dst.objects if o is not None]


def first(mat, kind, inp):
    return next(n for n in mat.node_tree.nodes if n.type == kind).inputs[inp].default_value


def mat_of(name):
    return next(o for o in objs if o.name == name).material_slots[0].material


before_surface = mat_of('Surface').displacement_method
out = scene_scale.rescale_earth_materials(objs, 250.0)
print("RESULT " + json.dumps({{
    "out": out,
    "density": first(mat_of('Atmosphere'), 'VOLUME_SCATTER', 'Density'),
    "sss": first(mat_of('Clouds'), 'SUBSURFACE_SCATTERING', 'Scale'),
    "clouds": mat_of('Clouds').displacement_method,
    "surface": [before_surface, mat_of('Surface').displacement_method, mat_of('Surface').name],
}}))
'''


@pytest.mark.skipif(not (BLENDER_EXE.is_file() and WIN_TEMP.is_dir()),
                    reason="blender.exe or Windows Temp missing")
def test_rescale_on_real_asset():
    (WIN_TEMP / "scene_scale_real_asset.py").write_text(
        _REAL_ASSET.format(bc=BLENDERCONVERT_WIN, code=CODE_WIN), encoding="utf-8")
    r = subprocess.run([str(BLENDER_EXE), "--background", "--factory-startup", "--python-exit-code", "1",
                        "--python", WIN_TEMP_WIN + "/scene_scale_real_asset.py"],
                       capture_output=True, text=True, check=False)
    out = (r.stdout or "") + (r.stderr or "")
    assert r.returncode == 0, out[-3000:]
    if "NO_ASSET" in out:
        pytest.skip("TheEarth1.blend not in the assets dir")
    res = json.loads(next(ln for ln in out.splitlines() if ln.startswith("RESULT "))[7:])
    assert res["density"] == pytest.approx(0.05 / 250.0, rel=1e-6)
    assert res["sss"] == pytest.approx(750.0, rel=1e-6)
    assert res["clouds"] == "BUMP"
    assert res["surface"] == ["BOTH", "BUMP", "Material.001"]
    assert res["out"]["density"] == ["Material.002"] and res["out"]["sss"] == ["Material.004"]
    assert sorted(res["out"]["bump"]) == ["Material.001", "Material.004"]
