"""Earth-fixed camera framing (Code/viz/camera_framing.py)."""
import math
import sys

import numpy as np
import pytest

from tests._paths import CODE

sys.path.insert(0, str(CODE))
from viz import camera_framing as cf  # noqa: E402

R = 1274.0  # Earth radius in BU (6371 km x 0.2; any R works for the framing maths)
FOV = math.radians(70.0)


def _hyperbola_earth_pos(rp=1600.0, n=60):
    """Earth positions in the Apophis-centred scene for a hyperbolic pass (Apophis = -earth_pos)."""
    t = np.linspace(-3.0, 3.0, n)
    apo = np.column_stack([rp * np.cosh(t) - 1.5 * rp, 2.0 * rp * np.sinh(t), 0.3 * rp * np.sinh(t)])
    return -apo


def _project(pts, offset, right, up):
    """Image-plane tangents (x / depth, y / depth) of world points seen from Earth + offset."""
    back = np.cross(right, up)
    rel = np.asarray(pts) - offset
    depth = -(rel @ back)
    return (rel @ right) / depth, (rel @ up) / depth, depth


def test_whole_path_and_earth_fit_the_frame():
    earth_pos = _hyperbola_earth_pos()
    offset, right, up = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9, window_ca_factor=None)
    path = -earth_pos
    limb = np.array([R * right, -R * right, R * up, -R * up])
    x, y, depth = _project(np.vstack([path, limb]), offset, right, up)
    assert (depth > 0).all()
    assert np.abs(x).max() <= math.tan(FOV / 2) + 1e-9
    assert np.abs(y).max() <= math.tan(FOV / 2) * 9 / 16 + 1e-9


def test_axes_are_orthonormal_and_right_handed():
    offset, right, up = cf.earth_fixed_pose(_hyperbola_earth_pos(), R, FOV, 16 / 9)
    assert np.dot(right, up) == pytest.approx(0.0, abs=1e-12)
    assert np.linalg.norm(right) == pytest.approx(1.0)
    assert np.linalg.norm(up) == pytest.approx(1.0)
    back = np.cross(right, up)
    # camera sits on the +back side and looks along -back, so the scene is in front of it
    assert np.dot(offset, back) > 0


def test_tilt_puts_the_camera_on_the_closest_approach_side():
    earth_pos = _hyperbola_earth_pos()
    path = -earth_pos
    ca = path[np.argmin(np.linalg.norm(path, axis=1))]
    ca_dir = ca / np.linalg.norm(ca)
    _, right, up = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9, tilt_deg=30.0)
    assert np.dot(np.cross(right, up), ca_dir) == pytest.approx(math.sin(math.radians(30.0)))
    _, right, up = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9, tilt_deg=0.0)
    assert np.dot(np.cross(right, up), ca_dir) == pytest.approx(0.0, abs=1e-9)


def test_window_frames_a_tighter_shot():
    earth_pos = _hyperbola_earth_pos()
    wide, _, _ = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9, window_ca_factor=None)
    tight, _, _ = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9, window_bu=4000.0)
    assert np.linalg.norm(tight) < 0.5 * np.linalg.norm(wide)


def test_default_window_is_three_times_closest_approach():
    earth_pos = _hyperbola_earth_pos()
    dist = np.linalg.norm(earth_pos, axis=1)
    path = cf.apophis_path(earth_pos, window_ca_factor=3.0)
    assert len(path) == (dist <= 3.0 * dist.min()).sum() < len(earth_pos)
    default = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9)
    explicit = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9, window_bu=3.0 * dist.min())
    assert np.allclose(default[0], explicit[0])


def test_window_always_keeps_closest_approach():
    path = cf.apophis_path(_hyperbola_earth_pos(), window_bu=1.0)
    assert len(path) == 1


def test_degenerate_paths_still_give_a_pose():
    for earth_pos in ([[5000.0, 0.0, 0.0]], [[5000.0, 0.0, 0.0], [4000.0, 0.0, 0.0]],
                      [[0.0, 0.0, 5000.0], [0.0, 0.0, 4000.0]]):
        offset, right, up = cf.earth_fixed_pose(earth_pos, R, FOV, 16 / 9)
        assert np.isfinite(offset).all() and np.isfinite(right).all() and np.isfinite(up).all()
        assert np.linalg.norm(offset) >= 2 * R


def test_no_earth_positions_is_an_error():
    with pytest.raises(ValueError, match="Earth"):
        cf.earth_fixed_pose(np.zeros((0, 3)), R, FOV, 16 / 9)


def _chase(fov_deg, earth_pos=None, cores=None):
    earth_pos = _hyperbola_earth_pos() if earth_pos is None else earth_pos
    cores = np.zeros_like(earth_pos) if cores is None else cores
    return cf.earth_chase_offsets(cores, earth_pos, math.radians(fov_deg), 16 / 9,
                                  ref_fov_rad=FOV, ref_dist_bu=150.0)


def test_chase_puts_apophis_on_the_lower_third_line_aimed_at_earth():
    earth_pos = _hyperbola_earth_pos()
    for fov in (70.0, 20.0):
        offsets, up = _chase(fov, earth_pos)
        tan_y = math.tan(math.radians(fov) / 2) * 9 / 16
        for off, e in zip(offsets, earth_pos):
            axis = (e - off) / np.linalg.norm(e - off)  # camera at core + off looks at Earth
            to_core = -off / np.linalg.norm(off)
            below = math.atan2(-np.dot(to_core, up - axis * np.dot(axis, up)) /
                               np.linalg.norm(up - axis * np.dot(axis, up)), np.dot(to_core, axis))
            assert math.tan(below) / tan_y == pytest.approx(1 / 3, abs=1e-6)


def test_chase_distance_keeps_apophis_size_across_lenses():
    wide, _ = _chase(70.0)
    tele, _ = _chase(20.0)
    ratio = np.linalg.norm(wide, axis=1) / np.linalg.norm(tele, axis=1)
    assert ratio == pytest.approx(math.tan(math.radians(10)) / math.tan(math.radians(35)))


def test_chase_up_is_the_orbit_normal_and_follows_the_core():
    earth_pos = _hyperbola_earth_pos()
    cores = np.tile([3.0, -2.0, 1.0], (len(earth_pos), 1))
    offsets, up = _chase(70.0, earth_pos)
    moved, up2 = _chase(70.0, earth_pos + cores, cores)
    assert np.allclose(up, up2) and np.allclose(offsets, moved)  # depends only on Earth - core
    rel = earth_pos
    assert np.allclose(rel @ up, 0.0, atol=1e-6 * np.linalg.norm(rel, axis=1).max())


def _td(earth_pos, fov=FOV):
    cores = np.zeros((len(earth_pos), 3))
    return cf.top_down_pose(cores, earth_pos, fov, ref_fov_rad=FOV, ref_dist_bu=150.0)


def test_top_down_looks_down_the_orbit_normal():
    earth_pos = _hyperbola_earth_pos()
    offset, right, up = _td(earth_pos)
    assert np.allclose(offset / np.linalg.norm(offset), cf.orbit_normal(earth_pos))
    assert np.isclose(np.linalg.norm(offset), 150.0)


def test_top_down_axes_orthonormal_right_handed():
    earth_pos = _hyperbola_earth_pos()
    _, right, up = _td(earth_pos)
    assert np.isclose(right @ up, 0.0) and np.isclose(np.linalg.norm(right), 1.0)
    assert np.isclose(np.linalg.norm(up), 1.0)
    assert np.allclose(np.cross(right, up), cf.orbit_normal(earth_pos))


def test_top_down_screen_up_points_at_earth_at_closest_approach():
    earth_pos = _hyperbola_earth_pos()
    _, right, up = _td(earth_pos)
    ca = earth_pos[np.argmin(np.linalg.norm(earth_pos, axis=1))]
    n = cf.orbit_normal(earth_pos)
    ca_in_plane = ca - (ca @ n) * n
    assert np.allclose(up, ca_in_plane / np.linalg.norm(ca_in_plane))


def test_top_down_narrow_fov_keeps_apophis_size():
    earth_pos = _hyperbola_earth_pos()
    d70 = np.linalg.norm(_td(earth_pos)[0])
    d20 = np.linalg.norm(_td(earth_pos, math.radians(20.0))[0])
    assert np.isclose(d20 * math.tan(math.radians(10.0)), d70 * math.tan(FOV / 2))


def test_top_down_without_earth_falls_back_to_world_z():
    offset, right, up = cf.top_down_pose(np.zeros((3, 3)), None, FOV, ref_fov_rad=FOV, ref_dist_bu=150.0)
    assert np.allclose(offset, [0.0, 0.0, 150.0])
    assert np.allclose(up, [0.0, 1.0, 0.0]) and np.allclose(right, [1.0, 0.0, 0.0])


@pytest.mark.parametrize("earth_pos", [
    np.array([[1000.0, 0.0, 0.0]]),
    np.array([[float(k), 0.0, 0.0] for k in range(1000, 5000, 500)]),
    np.array([[0.0, 0.0, 1000.0], [0.0, 0.0, 2000.0]]),
])
def test_top_down_degenerate_paths_still_give_orthonormal_axes(earth_pos):
    offset, right, up = _td(earth_pos)
    back = offset / np.linalg.norm(offset)
    assert np.isclose(right @ up, 0.0) and np.isclose(right @ back, 0.0) and np.isclose(up @ back, 0.0)
    assert np.allclose(np.cross(right, up), back)


_RIGHT, _UP = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
_ASPECT = 16 / 9


def _fits(pts, core, dist, fov=FOV, aspect=_ASPECT):
    """Fraction of pts inside the frame of a camera at core + z * dist looking down -z."""
    tan_x, tan_y = math.tan(fov / 2), math.tan(fov / 2) / aspect
    rel = pts - core
    depth = dist - rel[:, 2]
    return float(np.mean((np.abs(rel[:, 0]) <= tan_x * depth) & (np.abs(rel[:, 1]) <= tan_y * depth)))


def _ring(radius, n=500, z=0.0):
    a = np.linspace(0.0, 2 * math.pi, n, endpoint=False)
    return np.column_stack([radius * np.cos(a), radius * np.sin(a), np.full(n, z)])


def test_top_down_zoom_keeps_compact_body_at_min_distance():
    d = cf.top_down_distances([np.zeros(3)], [_ring(5.0)], _RIGHT, _UP, FOV, _ASPECT, min_dist=150.0)
    assert np.allclose(d, [150.0])


def test_top_down_zoom_pulls_back_to_fit_spread():
    pts = _ring(400.0)
    d = cf.top_down_distances([np.zeros(3)], [pts], _RIGHT, _UP, FOV, _ASPECT, min_dist=150.0)
    assert d[0] > 150.0 and _fits(pts, np.zeros(3), d[0]) >= 0.98


def test_top_down_zoom_never_moves_back_in():
    clouds = [_ring(5.0), _ring(400.0), _ring(50.0)]
    d = cf.top_down_distances([np.zeros(3)] * 3, clouds, _RIGHT, _UP, FOV, _ASPECT, min_dist=150.0)
    assert d[0] == 150.0 and d[1] > 150.0 and d[2] == d[1]


def test_top_down_zoom_ignores_a_few_far_stragglers():
    pts = np.vstack([_ring(5.0, n=995), _ring(1e5, n=5)])
    d = cf.top_down_distances([np.zeros(3)], [pts], _RIGHT, _UP, FOV, _ASPECT, min_dist=150.0)
    assert np.allclose(d, [150.0])


def test_top_down_zoom_uses_the_wide_side_of_the_frame():
    along_right = np.column_stack([np.linspace(-400, 400, 500), np.zeros(500), np.zeros(500)])
    along_up = along_right[:, [1, 0, 2]]
    dr = cf.top_down_distances([np.zeros(3)], [along_right], _RIGHT, _UP, FOV, _ASPECT, min_dist=1.0)
    du = cf.top_down_distances([np.zeros(3)], [along_up], _RIGHT, _UP, FOV, _ASPECT, min_dist=1.0)
    assert du[0] > 1.5 * dr[0]


def test_top_down_zoom_measures_from_the_core():
    core = np.array([1000.0, -500.0, 3.0])
    d0 = cf.top_down_distances([np.zeros(3)], [_ring(400.0)], _RIGHT, _UP, FOV, _ASPECT, min_dist=150.0)
    d1 = cf.top_down_distances([core], [_ring(400.0) + core], _RIGHT, _UP, FOV, _ASPECT, min_dist=150.0)
    assert np.allclose(d0, d1)


def test_top_down_zoom_empty_frame_keeps_previous_distance():
    d = cf.top_down_distances([np.zeros(3)] * 2, [_ring(400.0), np.zeros((0, 3))], _RIGHT, _UP, FOV,
                              _ASPECT, min_dist=150.0)
    assert d[1] == d[0]
