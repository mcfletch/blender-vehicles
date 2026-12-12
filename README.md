# blender-vehicles

Drivable cars for games on OpenGLContext, built in Blender from scripts and
exported as glTF binaries. Each car has `MSFT_lod` levels, wheels, doors and a
steering wheel that turn on their own nodes, a full interior with a glowing
instrument cluster at the finest level, and a `vehicle` manifest in the root
node's extras naming what a game drives.

## Licences

The scripts use Blender's Python API and are GPL-3.0-or-later (`LICENSE`), like
Blender. The car models they export, the `.glb` files and the textures in them,
are dedicated to the public domain under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) (`CC0-1.0`), and
each file says so in `asset.copyright`. Only the models go into the games.

## Layout

- `vehicles/` - the library every car is built with. `profile`, `spec`,
  `surface`, `greenhouse`, `openings`, `bay`, `softtop`, `roundness`, `upholstery`, `grain`, `wood` and `glb` are NumPy or the standard library alone
  and are tested outside Blender; the rest build geometry with `bpy`.
- `cars/<name>/` - one package a car: its `SPEC` in `__init__.py`, and its own
  lamps, badges and trim in `fittings.py`.
- `references/<name>/` - the pictures a car was traced from, the camera of
  each (`cameras.json`) and, where there is one, a generated mesh of the same
  car (`generated.ply`, not committed) for cross sections.
- `tools/` - `run.py` builds, renders and exports a car; `sections.py` cuts
  it against its generated mesh; `sheet.py` lays the renders out for review;
  `check.py` is the gate a car passes; `new_car.py` starts one from another;
  `refs.py` makes a car's reference pictures with an image service.
- `docs/PROCESS.md` - how a car is made, step by step.
- `docs/FACTORY.md` - making cars in numbers: roles, the gate, what is missing.
- `.claude/` - the `build-car` skill and the `car-modeller` agent.

## Use

Blender 5.3 or later, run headless:

```bash
python tools/check.py coupe50         # the gate; BLENDER=/path/to/blender
blender -b --factory-startup -P tools/run.py -- coupe50 --render --export
python tools/sheet.py coupe50
blender -b --factory-startup -P tools/sections.py -- coupe50
python tools/sections.py coupe50
```

Everything lands in `out/<name>/`: `<name>.glb`, the renders, `report.json`
with timings, booleans and triangle counts, and the sheets.

## Tests

```bash
python -m pytest                      # BLENDER=/path/to/blender for the build tests
```

The tests marked `blender` build cars in a headless Blender (about 30 s each)
and check the levels, the manifest, the materials and a convertible's morph
targets in the glB.
