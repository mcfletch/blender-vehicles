# blender-vehicles

Drivable cars for games on OpenGLContext, built in Blender from scripts and
exported as glTF binaries. Each car has `MSFT_lod` levels, wheels, doors and a
steering wheel that turn on their own nodes, a full interior with a glowing
instrument cluster at the finest level, and a `vehicle` manifest in the root
node's extras naming what a game drives.

## The cars

Each picture is a ray-traced (Cycles) render of the model. "Turn it" opens the
shape in GitHub's 3D viewer, which shows STL: no colour and no glass.

<!-- cars: written by tools/showcase.py -->
| Picture | Car | Size, m (long, wheelbase, high) | 3D |
| --- | --- | --- | --- |
| ![cargovan75](docs/cars/cargovan75.jpg) | `cargovan75`, a mid-1970s European cab-forward cargo van with a blind load bay | 4.14, 2.42, 2.15 | [turn it](docs/cars/cargovan75.stl) |
| ![coupe50](docs/cars/coupe50.jpg) | `coupe50`, a 1950s two-tone hardtop coupe | 4.12, 2.41, 1.58 | [turn it](docs/cars/coupe50.stl) |
| ![fullvan75](docs/cars/fullvan75.jpg) | `fullvan75`, a mid-1970s American full-size cargo van with a blind load bay | 5.10, 3.14, 2.15 | [turn it](docs/cars/fullvan75.stl) |
| ![muscle68](docs/cars/muscle68.jpg) | `muscle68`, a late-1960s two-door fastback | 4.94, 2.74, 1.35 | [turn it](docs/cars/muscle68.stl) |
| ![roadster66](docs/cars/roadster66.jpg) | `roadster66`, a 1960s two-seat open sports car | 3.60, 2.24, 1.33 | [turn it](docs/cars/roadster66.stl) |
| ![wagon79](docs/cars/wagon79.jpg) | `wagon79`, a late-1970s full-size four-door estate wagon with woodgrain sides | 5.18, 2.95, 1.60 | [turn it](docs/cars/wagon79.stl) |
<!-- cars: end -->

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
