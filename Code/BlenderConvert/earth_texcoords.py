"""Per-pixel equirectangular texture coordinates for TheEarth1.blend (2026-11-08).

TheEarth1.blend's Surface and Clouds are 16-segment x 8-ring UV spheres. Each pole is a
fan of 16 triangles whose pole vertex is split in UV space (u = 1/32, 3/32, ...), so
inside the polar cap (|latitude| > 67.5 deg) longitude is interpolated linearly across
each triangle instead of following the sphere: the cloud and land textures shear into
wedges (south pole of the x = 3.484 Earth-chase still, fig_intro_2029_pass).

use_spherical_texcoords() feeds every image texture that read the mesh UV map from the
object-space direction instead:

    u = atan2(y, x) / 2pi + 0.5,   v = asin(z / |p|) / pi + 0.5

which reproduces the authored UV map exactly at its vertices (lon 0 -> u 0.5,
lat -45 deg -> v 0.25, checked against the mesh 2026-11-08), so map alignment and
earth_orientation.py are unchanged. The fix lives in material nodes, so a saved .blend
stays self-contained.
"""
import math

GROUP_NAME = 'EarthEquirectUV'


def _equirect_group(bpy):
    """Node group with one Vector output (u, v, 0) from Object coordinates. Reused if present."""
    group = bpy.data.node_groups.get(GROUP_NAME)
    if group is not None:
        return group
    group = bpy.data.node_groups.new(GROUP_NAME, 'ShaderNodeTree')
    group.interface.new_socket('UV', in_out='OUTPUT', socket_type='NodeSocketVector')
    n, link = group.nodes, group.links.new

    out = n.new('NodeGroupOutput')
    tc = n.new('ShaderNodeTexCoord')
    norm = n.new('ShaderNodeVectorMath')
    norm.operation = 'NORMALIZE'
    sep = n.new('ShaderNodeSeparateXYZ')
    lon = n.new('ShaderNodeMath')
    lon.operation = 'ARCTAN2'  # atan2(Value1 = y, Value2 = x)
    lat = n.new('ShaderNodeMath')
    lat.operation = 'ARCSINE'
    u = n.new('ShaderNodeMath')
    u.operation = 'MULTIPLY_ADD'
    u.inputs[1].default_value = 1.0 / (2.0 * math.pi)
    u.inputs[2].default_value = 0.5
    v = n.new('ShaderNodeMath')
    v.operation = 'MULTIPLY_ADD'
    v.inputs[1].default_value = 1.0 / math.pi
    v.inputs[2].default_value = 0.5
    comb = n.new('ShaderNodeCombineXYZ')

    link(tc.outputs['Object'], norm.inputs[0])
    link(norm.outputs['Vector'], sep.inputs['Vector'])
    link(sep.outputs['Y'], lon.inputs[0])
    link(sep.outputs['X'], lon.inputs[1])
    link(sep.outputs['Z'], lat.inputs[0])
    link(lon.outputs['Value'], u.inputs[0])
    link(lat.outputs['Value'], v.inputs[0])
    link(u.outputs['Value'], comb.inputs['X'])
    link(v.outputs['Value'], comb.inputs['Y'])
    link(comb.outputs['Vector'], out.inputs[0])
    return group


def use_spherical_texcoords(mesh_objs, parts=('Surface', 'Clouds')):
    """Relink every Texture Coordinate 'UV' output in the named parts' materials to the
    EarthEquirectUV group. Each material is patched once. Returns patched material names."""
    import re

    import bpy

    group = _equirect_group(bpy)
    patched, seen = [], set()
    for obj in mesh_objs:
        if re.sub(r'\.\d{3}$', '', obj.name) not in parts:
            continue
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or mat.name in seen or mat.node_tree is None:
                continue
            seen.add(mat.name)
            nt = mat.node_tree
            uv_links = [l for l in nt.links
                        if l.from_node.type == 'TEX_COORD' and l.from_socket.name == 'UV']
            if not uv_links:
                continue
            node = nt.nodes.new('ShaderNodeGroup')
            node.node_tree = group
            node.label = 'Equirect UV (no pole fan)'
            for l in uv_links:
                to_socket = l.to_socket
                nt.links.remove(l)
                nt.links.new(node.outputs['UV'], to_socket)
            patched.append(mat.name)
    return patched
