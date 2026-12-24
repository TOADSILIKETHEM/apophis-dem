"""One scene scale (50 BU/km) for grains, body, camera, Earth and Moon: Blender-side fixes.

TheEarth1.blend is authored at 0.2 BU/km, so DEMCinematicSetup appends it about 250x
larger. Cycles geometry scales by itself, but world-unit lengths in the materials do
not. rescale_earth_materials() keeps them fixed in km. In isolated test renders of the
Earth alone (Clouds diced at 4 px) the patched Earth at x250 matched the
0.2 BU/km Earth within render noise; the full-scene render gate is still pending.

pin_sun_visual_to_camera() keeps the Sun visual a fixed distance from the camera, so it
shows no parallax in any camera mode and stays beyond Earth and the Moon.

Works on the objects passed in and imports no bpy, so the logic is testable without
Blender.
"""
import re


def _base_name(name):
    """'Clouds.001' -> 'Clouds' (as DEMCinematicSetup._object_base_name)."""
    return re.sub(r'\.\d{3}$', '', name)


def rescale_earth_materials(mesh_objs, scale_factor):
    """Make the Earth materials' world-unit lengths follow the model's ``scale_factor``.

    Volume Scatter Density / scale_factor (the atmosphere's optical depth per km is
    unchanged), Subsurface Scattering Scale x scale_factor, and the Clouds and Surface
    materials bump-only. True displacement is not scale-invariant in Cycles 5.2.1: at
    x250 the clouds break up, and the Surface gains relief that at 0.2 BU/km rendered
    as bump-only did (terminator ice sheet at x = 3.484: patch peak 181 -> 226 /255;
    bump-only 183, whole disc within noise, 2026-11-04). Each material is patched once.

    Returns {'density': [...], 'sss': [...], 'bump': [...]} material names.
    Raises ValueError when a Density input is linked (a procedural density would need
    its own rescale).
    """
    out = {'density': [], 'sss': [], 'bump': []}
    seen = set()
    for obj in mesh_objs:
        bump_only = _base_name(obj.name) in ('Clouds', 'Surface')
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or mat.name in seen or mat.node_tree is None:
                continue
            seen.add(mat.name)
            for node in mat.node_tree.nodes:
                if node.type == 'VOLUME_SCATTER':
                    density = node.inputs['Density']
                    if density.is_linked:
                        raise ValueError(f'{mat.name}: Density is linked')
                    density.default_value /= scale_factor
                    out['density'].append(mat.name)
                elif node.type == 'SUBSURFACE_SCATTERING':
                    node.inputs['Scale'].default_value *= scale_factor
                    out['sss'].append(mat.name)
            if bump_only:
                mat.displacement_method = 'BUMP'
                out['bump'].append(mat.name)
    return out


SUN_PIN_NAME = 'DEM_SunWithCamera'


def pin_sun_visual_to_camera(sun_empty, cam_obj):
    """Copy Location (with offset) from ``cam_obj`` onto ``sun_empty``: the Sun visual's
    keyed location (SUN_VISUAL_DISTANCE_BU x direction) becomes an offset from the camera.

    Reuses the one constraint on a re-run, retargeted to the current camera. None = no-op.
    """
    if sun_empty is None:
        return
    con = sun_empty.constraints.get(SUN_PIN_NAME) or sun_empty.constraints.new('COPY_LOCATION')
    con.name = SUN_PIN_NAME
    con.target = cam_obj
    con.use_offset = True
    con.target_space = 'WORLD'
    con.owner_space = 'WORLD'
