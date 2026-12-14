"""The build's place in Blender: its collection, its materials and the studio it is rendered in."""
from __future__ import annotations

from typing import Any

import bpy
import numpy as np

from vehicles.grain import TILE, box_uv, normal_map
from vehicles.spec import RGBA, Spec

__all__ = ['Build', 'LIT', 'MATERIALS', 'UPHOLSTERY', 'studio']

#: The emission strength a game gives each function when it switches it on.
LIT = {'headlamp': 6.0, 'tail': 1.5, 'turn': 4.0, 'reverse': 3.0, 'brake': 4.0}

#: Each material's base colour, roughness and the rest, before a car's ``colours`` replace base colours.
MATERIALS: dict[str, dict[str, Any]] = {
    'paint': dict(colour=(0.14, 0.31, 0.19, 1), rough=0.3, coat=1.0),
    'roof': dict(colour=(0.54, 0.48, 0.35, 1), rough=0.3, coat=1.0),
    'chrome': dict(colour=(0.95, 0.95, 0.95, 1), rough=0.06, metal=1.0),
    'glass': dict(colour=(0.86, 0.95, 0.92, 1), rough=0.0, transmission=1.0),
    'well': dict(colour=(0.01, 0.01, 0.01, 1), rough=0.9),
    'rubber': dict(colour=(0.02, 0.02, 0.02, 1), rough=0.8),
    'whitewall': dict(colour=(0.85, 0.83, 0.76, 1), rough=0.6),
    'underside': dict(colour=(0.012, 0.012, 0.012, 1), rough=0.85),
    'dark': dict(colour=(0.015, 0.015, 0.015, 1), rough=0.7),
    'steel': dict(colour=(0.25, 0.25, 0.26, 1), rough=0.35, metal=1.0),
    'screen': dict(colour=(0.02, 0.03, 0.05, 1), rough=0.1, emission=(0.2, 0.35, 0.55, 1), strength=1.0),
    'lens_clear': dict(colour=(0.9, 0.92, 0.95, 1), rough=0.02, alpha=0.35, emission=(1.0, 0.92, 0.8, 1)),
    'housing': dict(colour=(0.015, 0.015, 0.015, 1), rough=0.45),              # a lamp's recess
    'lens_smoke': dict(colour=(0.08, 0.1, 0.13, 1), rough=0.02, alpha=0.3, emission=(1.0, 0.92, 0.8, 1)),
    'lens_red': dict(colour=(0.55, 0.02, 0.02, 1), rough=0.08, alpha=0.85, emission=(1.0, 0.05, 0.02, 1)),
    'lens_amber': dict(colour=(0.9, 0.45, 0.05, 1), rough=0.08, alpha=0.85, emission=(1.0, 0.5, 0.05, 1)),
    'reflector': dict(colour=(0.9, 0.9, 0.9, 1), rough=0.12, metal=1.0),
    'seat': dict(colour=(0.62, 0.52, 0.38, 1), rough=0.5),                  # its surface is UPHOLSTERY's
    'interior': dict(colour=(0.16, 0.24, 0.20, 1), rough=0.65),
    'headliner': dict(colour=(0.72, 0.68, 0.58, 1), rough=0.9),
    'carpet': dict(colour=(0.05, 0.06, 0.055, 1), rough=0.95),
    'deck': dict(colour=(0.11, 0.11, 0.115, 1), rough=0.55),          # a load bay's floor
    'canvas': dict(colour=(0.04, 0.036, 0.032, 1), rough=0.85),     # a convertible's soft top
    'plastic': dict(colour=(0.03, 0.03, 0.03, 1), rough=0.35),
    'ivory': dict(colour=(0.82, 0.78, 0.66, 1), rough=0.25),
    'trim': dict(colour=(0.07, 0.075, 0.082, 1), rough=0.6),         # a modern car's moulded grey plastic
    'alloy': dict(colour=(0.55, 0.56, 0.58, 1), rough=0.32, metal=1.0),
    'dial': dict(colour=(0.05, 0.05, 0.05, 1), rough=0.3),
    # the gauges' faces glow: their colour comes from the car's interior.gauge_colour
    'gauge': dict(colour=(0.08, 0.1, 0.09, 1), rough=0.3, emission=(0.62, 1.0, 0.78, 1), strength=3.0),
    'needle': dict(colour=(0.9, 0.25, 0.05, 1), rough=0.3, emission=(1.0, 0.3, 0.05, 1), strength=2.0),
}


#: How each kind of seat covering takes the light: ``Interior.upholstery``.
UPHOLSTERY: dict[str, dict[str, float]] = {
    'vinyl': dict(rough=0.3),
    'cloth': dict(rough=0.92),
    'leather': dict(rough=0.42, coat=0.15),
}


class Build:
    """One car being built: its spec, its collection and its materials. Every builder takes one."""

    def __init__(self, spec: Spec) -> None:
        self.spec = spec
        self.mat: dict[str, bpy.types.Material] = {}
        self.log: list[tuple] = []
        #: Each switchable lamp by name: its material, the colour it lights and the strength it lights at.
        self.lights: dict[str, dict[str, Any]] = {}
        #: The instruments' texture, size and dials, once the dash is built.
        self.instruments: dict[str, Any] = {}
        #: The origin of each moving group that is not placed by the spec alone.
        self.pivots: dict[str, Any] = {}
        #: The deck over a soft top's well, rows along the car of points across it, ``(x, s, z)``, taken before the well was cut.
        self.deck: Any = None

    def y(self, s: float) -> float:
        return self.spec.y(s)

    def name(self, *parts: str) -> str:
        """An object's name: the car's prefix and ``parts``, dotted."""
        return '.'.join((self.spec.prefix, *parts))

    @property
    def collection(self) -> bpy.types.Collection:
        col = bpy.data.collections.get(self.spec.name)
        if col is None:
            col = bpy.data.collections.new(self.spec.name)
            bpy.context.scene.collection.children.link(col)
        return col

    def link(self, ob: bpy.types.Object, hidden: bool = False) -> bpy.types.Object:
        """``ob`` put in the car's collection; a hidden object is neither drawn nor exported."""
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        self.collection.objects.link(ob)
        if hidden:
            ob.hide_render = True
            ob.hide_viewport = True
        return ob

    def clear(self) -> None:
        """Remove everything a previous build of this car left."""
        for ob in list(self.collection.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for store in (bpy.data.meshes, bpy.data.curves):
            for data in list(store):
                if data.users == 0:
                    store.remove(data)

    def materials(self) -> None:
        """Make the car's materials, its own colours and finishes replacing the defaults'."""
        colours = dict(self.spec.colours)
        colours.setdefault('gauge_glow', self.spec.interior.gauge_colour)
        for key, kw in MATERIALS.items():
            kw = dict(kw)
            if key in colours:
                kw['colour'] = colours[key]
            if key == 'seat':
                kw.update(UPHOLSTERY[self.spec.interior.upholstery])
            kw.update(self.spec.finishes.get(key, {}))
            if key == 'gauge':
                kw['emission'] = colours['gauge_glow']
            self.mat[key] = _principled(self.name(key), **kw)
        _relief(self.mat['seat'], self.spec.interior.upholstery)

    def lay_grain(self) -> None:
        """Give every face covered in the seat's material its place on the grain, one repeat per :data:`~vehicles.grain.TILE`."""
        seat = self.mat['seat']
        for ob in self.collection.objects:
            if ob.type != 'MESH':
                continue
            covered = [f for f in ob.data.polygons if f.material_index < len(ob.data.materials)
                       and ob.data.materials[f.material_index] == seat]
            if not covered:
                continue
            uv = ob.data.uv_layers.get('UVMap') or ob.data.uv_layers.new(name='UVMap')
            for face in covered:
                for loop in face.loop_indices:
                    u, v = box_uv(ob.data.vertices[ob.data.loops[loop].vertex_index].co, face.normal)
                    uv.data[loop].uv = (u / TILE, v / TILE)

    def light(self, ident: str, lens: str) -> str:
        """The key in ``mat`` of the material of lamp ``ident``, such as ``turn.front.left``: a ``lens`` of its own, unlit until
        a game gives it emission."""
        key = 'light.' + ident
        if key not in self.mat:
            kw = dict(MATERIALS[lens])
            kw['colour'] = self.spec.colours.get(lens, kw['colour'])
            self.mat[key] = _principled(self.name(key), **kw)
            self.lights[ident] = {'material': self.mat[key].name, 'color': [round(c, 3) for c in kw['emission'][:3]],
                                  'strength': LIT[ident.split('.')[0]]}
        return key

    def visible(self) -> list[bpy.types.Object]:
        return [ob for ob in self.collection.objects if not ob.hide_render]


def _relief(material: bpy.types.Material, kind: str) -> None:
    """Put the grain of covering ``kind`` on ``material`` as its normal map."""
    name = 'grain.' + kind
    image = bpy.data.images.get(name)
    if image is None:
        normals = normal_map(kind)
        image = bpy.data.images.new(name, normals.shape[1], normals.shape[0])
        image.colorspace_settings.name = 'Non-Color'
        image.pixels.foreach_set(np.dstack([normals, np.ones(normals.shape[:2])]).astype(np.float32).ravel())
        image.pack()
    nodes = material.node_tree.nodes
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    bend = next((n for n in nodes if n.type == 'NORMAL_MAP'), None) or nodes.new('ShaderNodeNormalMap')
    picture = next((n for n in nodes if n.type == 'TEX_IMAGE'), None) or nodes.new('ShaderNodeTexImage')
    picture.image = image
    material.node_tree.links.new(picture.outputs['Color'], bend.inputs['Color'])
    material.node_tree.links.new(bend.outputs['Normal'], shader.inputs['Normal'])


def _principled(name: str, colour: RGBA, rough: float, metal: float = 0.0, coat: float = 0.0, alpha: float = 1.0,
                emission: RGBA | None = None, strength: float = 0.0, transmission: float = 0.0) -> bpy.types.Material:
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = colour
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.03
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Transmission Weight'].default_value = transmission
    if emission is not None:
        b.inputs['Emission Color'].default_value = emission
        b.inputs['Emission Strength'].default_value = strength
    m.surface_render_method = 'BLENDED' if alpha < 1 else 'DITHERED'
    m.use_backface_culling = False
    if transmission > 0:
        # glass transmits: KHR_materials_transmission in the export, drawn as glass over the opaque picture by the engine.
        # Each pane is one sheet, so it is thin walled, as glTF has transmission with no volume: a sheet taken for the face
        # of a block of glass mirrors the dash at a driver who looks through a raked windshield. EEVEE shows what is behind
        # it only by tracing.
        b.inputs['Thin Wall'].default_value = True
        b.inputs['IOR'].default_value = 1.5
        m.use_raytrace_refraction = True
        m.thickness_mode = 'SLAB'
    return m


def _on_the_gpu(scene: bpy.types.Scene) -> None:
    """Render ``scene`` on the first kind of graphics device this machine offers Cycles, or on the processor."""
    preferences = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try:
            preferences.compute_device_type = kind
        except TypeError:
            continue
        preferences.get_devices()
        devices = [d for d in preferences.devices if d.type == kind]
        if devices:
            for device in preferences.devices:
                device.use = device.type == kind
            scene.cycles.device = 'GPU'
            return


def studio() -> None:
    """A studio for the comparison renders: three soft boxes, and a world of a pale floor, a dark band at the horizon, bright
    bands above it and a dark ring overhead, so chrome shows the light and dark it reflects. The view transform is Khronos PBR
    Neutral, the engine's."""
    scene = bpy.context.scene
    w = scene.world or bpy.data.worlds.new('studio')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(coord.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    # the ramp reads the direction's height: 0 at the horizon to 1 overhead; everything below the horizon is the floor
    stops = [(0.0, (0.80, 0.80, 0.80)), (0.012, (0.03, 0.03, 0.035)), (0.07, (0.05, 0.05, 0.06)), (0.12, (1.6, 1.6, 1.65)),
             (0.30, (1.4, 1.4, 1.45)), (0.38, (0.10, 0.10, 0.11)), (0.62, (0.10, 0.10, 0.11)), (0.72, (1.3, 1.3, 1.35)),
             (1.0, (0.9, 0.92, 0.98))]
    elements = ramp.color_ramp.elements
    elements[0].position, elements[0].color = 0.0, (*stops[0][1], 1)
    elements[1].position, elements[1].color = 1.0, (*stops[-1][1], 1)
    for pos, rgb in stops[1:-1]:
        elements.new(pos).color = (*rgb, 1)
    bg.inputs[1].default_value = 0.8
    for name in ('Khronos PBR Neutral', 'Standard'):    # the transforms on offer are the configuration's, found by trying
        try:
            scene.view_settings.view_transform = name
            scene.view_settings.exposure = -0.55                 # pale paint keeps its shading, which is what shows a curve
            break
        except TypeError:
            continue
    # path traced: a rasteriser draws the glass without what it reflects, which is what shows a window's curve
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    _on_the_gpu(scene)
    # three soft boxes: a key over the front left, a fill from the rear right and one overhead (watts, metres)
    for name, energy, location, rotation, size in (('key', 900.0, (-3.0, 3.0, 4.0), (0.873, 0.0, -2.356), 3.0),
                                                   ('fill', 300.0, (4.0, -2.0, 2.5), (1.134, 0.0, 1.047), 4.0),
                                                   ('top', 500.0, (0.0, 0.0, 5.0), (0.0, 0.0, 0.0), 5.0)):
        light = bpy.data.lights.get('studio.' + name) or bpy.data.lights.new('studio.' + name, 'AREA')
        light.energy, light.size = energy, size
        ob = bpy.data.objects.get('studio.' + name) or bpy.data.objects.new('studio.' + name, light)
        if ob.name not in scene.collection.objects:
            scene.collection.objects.link(ob)
        ob.location, ob.rotation_euler = location, rotation
