"""Earth for a render without TheEarth1.blend: a round, matte blue ball."""
import bpy

SEGMENTS, RINGS = 256, 128  # the outline stays under a pixel from a circle, even close up
COLOUR = (0.05, 0.15, 0.40, 1.0)
MATERIAL_NAME = 'Earth_Plain'


def add_plain_earth(radius_bu):
    """Add the ball at the origin as an object named 'Surface' and return it."""
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius_bu, segments=SEGMENTS, ring_count=RINGS, location=(0.0, 0.0, 0.0)
    )
    surf = bpy.context.object
    surf.name = 'Surface'
    surf.data.shade_smooth()
    mat = bpy.data.materials.get(MATERIAL_NAME)
    if mat is None:
        mat = bpy.data.materials.new(MATERIAL_NAME)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = COLOUR
        bsdf.inputs['Roughness'].default_value = 0.9
    surf.data.materials.append(mat)
    return surf
