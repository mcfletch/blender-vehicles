# exec in Blender: rebuild the coupe keeping gen.full, render the fitted views as out/<view>-<TAG>.png
import bpy, json, math
from mathutils import Matrix, Vector, Quaternion
gme = next(m for m in bpy.data.meshes if len(m.polygons) > 500000)
gme.use_fake_user = True
g = bpy.data.objects.get('gen.full')
if g:
    bpy.data.objects.remove(g)
exec(open('/tmp/claude-1000/s/634035422282/scratchpad/blender/coupe50.py').read())
g = bpy.data.objects.new('gen.full', gme); bpy.context.scene.collection.objects.link(g)
g.rotation_mode = 'QUATERNION'; g.rotation_quaternion = Quaternion((0, 0, 1), math.pi); g.scale = (4.054,) * 3
g.location = (0, 0.01, 0.847); g.hide_render = True; g.hide_viewport = True
cams = json.load(open('/tmp/claude-1000/s/634035422282/scratchpad/blender/fit/cams.json'))
sc = bpy.context.scene; o = '/tmp/claude-1000/s/634035422282/scratchpad/blender/out/'
sc.render.film_transparent = True
for v, name in (('0', 'cam.view0'), ('2', 'cam.view2')):
    c = bpy.data.objects[name]; d = cams[v]
    c.matrix_world = Matrix.Translation(Vector(d['loc'])) @ Matrix(d['rot']).to_4x4(); c.data.lens = d['lens']; c.data.shift_x = c.data.shift_y = 0
    sc.camera = c; sc.render.filepath = o + 'v%s-%s.png' % (v, TAG); bpy.ops.render.render(write_still=True)
cl = bpy.data.objects['cam.left']; cl.location.z = (709 - 512) * 0.00415
sc.camera = cl; sc.render.filepath = o + 'side-%s.png' % TAG; bpy.ops.render.render(write_still=True)
