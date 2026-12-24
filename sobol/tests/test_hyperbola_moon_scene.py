"""Real 2029 Moon in the shared Blender scene (DEMCinematicSetup.py), seen from the auto camera.

Each test builds a scene headless with ensure_sun_lamp / ensure_earth_placeholder /
ensure_moon / ensure_sun_visual / keyframe_bodies_and_earth (and, unless told not
to, setup_camera in auto mode) on one bodies dir, then checks the Moon against the
true km geometry from moon_geometry (pure Python) here.
"""
import json
import math
import shutil
import subprocess
import sys

import numpy as np
import pytest

from tests._paths import CODE
from tests.test_dem_headless_paths import BLENDERCONVERT_WIN, WIN_TEMP, WIN_TEMP_WIN, BLENDER_EXE
from tests.test_hyperbola_sun_scene import (
    EPHEMERIS_BODIES, MIA_BODIES, _csvs, _fresh_dir, _km, _rows, _win, _write_bodies, pytestmark,  # noqa: F401
)
from tests.test_sun_geometry import _synthetic

sys.path.insert(0, str(CODE / 'BlenderConvert'))
import moon_geometry as mg  # noqa: E402
import sun_geometry as sg  # noqa: E402

GRAIN_VIS_SCALE = 50.0
EARTH_VIS_SCALE = GRAIN_VIS_SCALE  # one scale since 2026-10-31
MOON_RADIUS_KM = 1737.53

_SCENE = '''
import json, sys, traceback
sys.path.insert(0, {bc!r})
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import DEMCinematicSetup as cin
try:
    bodies = {bodies!r}
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = {frame_count!r}
    has_solar = cin.detect_solar_system(bodies)
    cin.ensure_sun_lamp(has_solar, bodies)
    earth = cin.ensure_earth_placeholder(has_solar, bodies)
    cin.ensure_moon(has_solar, bodies)
    cin.ensure_sun_visual(has_solar, bodies)
    earth = cin.keyframe_bodies_and_earth(bodies, {frame_count!r}, has_solar, earth,
                                          start_index={start_index!r})
    cam = None
    if {camera!r}:
        cam = cin.setup_camera({frame_count!r}, lambda i: Vector((0.0, 0.0, 0.0)), earth, has_solar)
    moon = bpy.data.objects.get('Moon')
    mb = bpy.data.objects.get('Moon_Body')
    out = {{'has_moon': moon is not None, 'frames': {{}}}}
    if mb is not None:
        out['moon_radius'] = mb.dimensions.x / 2.0
    for f in {frames!r}:
        scene.frame_set(f)
        rec = {{}}
        if moon is not None:
            rec['moon'] = list(moon.matrix_world.translation)
        if earth is not None:
            rec['earth'] = list(earth.matrix_world.translation)
        if cam is not None:
            rec['cam'] = list(cam.matrix_world.translation)
            if moon is not None:
                rec['ndc'] = list(world_to_camera_view(scene, cam, moon.matrix_world.translation))
        out['frames'][str(f)] = rec
    print('SCENE_JSON:' + json.dumps(out))
except Exception:
    traceback.print_exc()
    sys.exit(1)
'''


def build_scene(name, bodies_dir, frames, frame_count, start_index=0, camera=True):
    """Build the scene in blender.exe; returns (parsed JSON, combined stdout+stderr)."""
    script = WIN_TEMP / f"hmoon_{name}.py"
    script.write_text(_SCENE.format(
        bc=BLENDERCONVERT_WIN, bodies=_win(bodies_dir), frames=list(frames),
        frame_count=frame_count, start_index=start_index, camera=camera,
    ), encoding="utf-8")
    result = subprocess.run(
        [str(BLENDER_EXE), "--background", "--factory-startup", "--python-exit-code", "1",
         "--python", f"{WIN_TEMP_WIN}/hmoon_{name}.py"],
        capture_output=True, text=True, check=False,
    )
    combined = (result.stdout or "") + (result.stderr or "")
    assert result.returncode == 0, combined[-3000:]
    line = next(ln for ln in combined.splitlines() if ln.startswith('SCENE_JSON:'))
    return json.loads(line[len('SCENE_JSON:'):]), combined


def _angle_deg(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return math.degrees(math.acos(np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), -1.0, 1.0)))


def _assert_camera_true(out, f, csv_path, frame):
    """Moon's angle from Earth and angular radius, seen from the camera, match the true km geometry."""
    rec = out['frames'][str(f)]
    rows = _rows(csv_path)
    earth_km = _km(rows['Earth']) - _km(rows['Apophis'])
    moon_km = earth_km + mg.moon_offset_scene_km(frame, float(rows['Apophis']['time_s']))
    cam = np.array(rec['cam'])
    cam_km = cam / GRAIN_VIS_SCALE
    want = _angle_deg(moon_km - cam_km, earth_km - cam_km)
    got = _angle_deg(np.array(rec['moon']) - cam, np.array(rec['earth']) - cam)
    assert got == pytest.approx(want, abs=1e-3)
    got_r = math.asin(out['moon_radius'] / np.linalg.norm(np.array(rec['moon']) - cam))
    want_r = math.asin(MOON_RADIUS_KM / np.linalg.norm(moon_km - cam_km))
    assert got_r == pytest.approx(want_r, rel=1e-4)


def _in_frame(ndc):
    return 0.0 < ndc[0] < 1.0 and 0.0 < ndc[1] < 1.0 and ndc[2] > 0.0


def test_moon_true_from_auto_camera():
    csvs = _csvs(MIA_BODIES)
    frame = sg.hyperbola_frame_from_bodies_dir(MIA_BODIES)
    last = len(csvs)
    out, combined = build_scene("auto_cam", MIA_BODIES, [1, 20, last], last)
    assert out['has_moon']
    assert out['moon_radius'] == pytest.approx(MOON_RADIUS_KM * EARTH_VIS_SCALE, rel=1e-3)
    for f in (1, 20, last):
        _assert_camera_true(out, f, csvs[f - 1], frame)
    assert "Moon: real 2029 position (hyperbola mapped to closest approach)" in combined


def test_moon_in_auto_frame_before_ca():
    last = len(_csvs(MIA_BODIES))
    out, _ = build_scene("auto_cam_view", MIA_BODIES, [1, last], last)
    assert _in_frame(out['frames']['1']['ndc'])
    assert not _in_frame(out['frames'][str(last)]['ndc'])


def test_moon_start_index_window():
    csvs = _csvs(MIA_BODIES)
    frame = sg.hyperbola_frame_from_bodies_dir(MIA_BODIES)
    out, _ = build_scene("start_index", MIA_BODIES, [1], len(csvs) - 30, start_index=30)
    assert out['has_moon']
    _assert_camera_true(out, 1, csvs[30], frame)


def test_ephemeris_moon_row_unchanged():
    csvs = _csvs(EPHEMERIS_BODIES)
    out, combined = build_scene("ephemeris", EPHEMERIS_BODIES, [1, 3], 3, camera=False)
    for f in (1, 3):
        rows = _rows(csvs[f - 1])
        want = (_km(rows['Moon']) - _km(rows['Apophis'])) * EARTH_VIS_SCALE
        np.testing.assert_allclose(out['frames'][str(f)]['moon'], want, rtol=1e-6)
    assert "Moon: real 2029" not in combined


def test_no_fit_no_moon():
    two = _fresh_dir("hmoon_two_frame_bodies")
    for src in _csvs(MIA_BODIES)[:2]:
        shutil.copy(src, two / src.name)
    out, _ = build_scene("two_frame", two, [1], 2, camera=False)
    assert not out['has_moon']
    solo = _fresh_dir("hmoon_apophis_only_bodies")
    for i in range(3):
        _write_bodies(solo / f"sobol_{i:05d}.csv",
                      [('Apophis', 100.0 * i, (10.0 * i, 0.0, 0.0), 2e-20)])
    out, _ = build_scene("apophis_only", solo, [1], 3, camera=False)
    assert not out['has_moon']


def test_times_outside_table_drop_moon():
    d = _fresh_dir("hmoon_long_run_bodies")
    mu = 3.0e-6 * sg.GM_SUN_KM3_S2
    times = np.linspace(-5 * 86400.0, 5 * 86400.0, 5)
    rel = _synthetic(38000.0, 5.9, mu, np.eye(3), times)
    for i, (t, r) in enumerate(zip(times, rel)):
        _write_bodies(d / f"sobol_{i:05d}.csv", [
            ('Earth', t, (0.0, 0.0, 0.0), 3.0e-6),
            ('Apophis', t, tuple(r), 2e-20),
        ])
    out, combined = build_scene("long_run", d, [1], 5, camera=False)
    assert not out['has_moon']
    assert "WARNING: hyperbola Moon: sim times outside moon_ephemeris_2029.csv; no Moon" in combined
