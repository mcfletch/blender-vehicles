"""Run inside Blender: cross-sections of the generated mesh and of the built body at stations along the car, to out/sections.json."""
import json

import bmesh
import bpy

OUT = '/tmp/claude-1000/s/634035422282/scratchpad/blender/out/sections.json'
STATIONS = (120, 200, 300, 450, 600, 760, 880, 960)


def _y(px):
    return (522.5 - px) * 0.00415


def section(objects, y):
    dg = bpy.context.evaluated_depsgraph_get()
    segs = []
    for ob in objects:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(ob.matrix_world)
        cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
        for e in cut['geom_cut']:
            if isinstance(e, bmesh.types.BMEdge):
                a, b = e.verts
                segs.append([[round(a.co.x, 4), round(a.co.z, 4)], [round(b.co.x, 4), round(b.co.z, 4)]])
        bm.free()
        ev.to_mesh_clear()
    return segs


body = [bpy.data.objects[n] for n in ('coupe.tub', 'coupe.door.left', 'coupe.door.right') if n in bpy.data.objects]
gen = [bpy.data.objects['gen.full']]
json.dump({px: {'gen': section(gen, _y(px)), 'tub': section(body, _y(px))} for px in STATIONS}, open(OUT, 'w'))
