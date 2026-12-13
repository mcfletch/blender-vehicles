# blender-vehicles

Drivable cars for games on OpenGLContext, built in Blender from scripts and
exported as glTF binaries. Each car has `MSFT_lod` levels, wheels, doors and a
steering wheel that turn on their own nodes, a full interior with a glowing
instrument cluster at the finest level, and a `vehicle` manifest in the root
node's extras naming what a game drives.

## The cars

Every car is a glTF 2.0 binary (`.glb`), CC0, left-hand drive, with the cabin,
dash and underside modelled. Its manifest names the wheels, doors, steering
wheel, lamps, gauge needles and the paint material, so a game can turn, open,
light and repaint them.

Triangles are what the whole car draws at each level of detail. The levels
change as the car's height on screen falls below a quarter of the window, then
8% and 2.5%; the last one has no cabin.

The pictures are ray-traced (Cycles) renders.

<!-- cars: written by tools/showcase.py -->
| Picture | Car | Length × width × height, m | LODs | Triangles, near to far | glB | Seats and moving parts |
| --- | --- | --- | --- | --- | --- | --- |
| <img src="docs/cars/cargovan75.jpg" width="320" alt="cargovan75"> | a mid-1970s European cab-forward cargo van with a blind load bay<br>`cargovan75` | 3.94 × 2.15 × 2.15<br>wheelbase 2.42 | 4 | 352k<br>38k<br>13k<br>6.4k | 13 MB<br>33 materials<br>2 textures | 5 doors (1 sliding), 2 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/compact84.jpg" width="320" alt="compact84"> | a compact four-door family saloon of 1984<br>`compact84` | 4.11 × 1.95 × 1.41<br>wheelbase 2.58 | 4 | 334k<br>36k<br>12k<br>5.5k | 13 MB<br>31 materials<br>2 textures | 4 doors, 4 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/coupe50.jpg" width="320" alt="coupe50"> | a 1950s two-tone hardtop coupe<br>`coupe50` | 3.95 × 1.80 × 1.58<br>wheelbase 2.41 | 4 | 317k<br>41k<br>13k<br>6.6k | 13 MB<br>30 materials<br>2 textures | 2 doors, 4 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/coupe72.jpg" width="320" alt="coupe72"> | a 1972 two-door sporting coupe with a sloping fastback roof<br>`coupe72` | 4.11 × 1.95 × 1.38<br>wheelbase 2.50 | 4 | 310k<br>27k<br>9.9k<br>4.5k | 12 MB<br>31 materials<br>2 textures | 2 doors, 2 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/evsedan24.jpg" width="320" alt="evsedan24"> | an electric four-door saloon of 2024<br>`evsedan24` | 4.26 × 2.04 × 1.50<br>wheelbase 2.78 | 4 | 274k<br>33k<br>15k<br>7.2k | 11 MB<br>33 materials<br>2 textures | 4 doors, 4 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/fullvan75.jpg" width="320" alt="fullvan75"> | a mid-1970s American full-size cargo van with a blind load bay<br>`fullvan75` | 4.75 × 2.24 × 2.15<br>wheelbase 3.14 | 4 | 342k<br>39k<br>13k<br>5.7k | 13 MB<br>33 materials<br>2 textures | 5 doors (1 sliding), 2 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/hatch79.jpg" width="320" alt="hatch79"> | a small two-door hatchback of 1979<br>`hatch79` | 3.47 × 1.85 × 1.34<br>wheelbase 2.35 | 4 | 322k<br>43k<br>12k<br>4.4k | 12 MB<br>32 materials<br>2 textures | 2 doors, tailgate, 4 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/muscle68.jpg" width="320" alt="muscle68"> | a late-1960s two-door fastback<br>`muscle68` | 4.78 × 2.09 × 1.36<br>wheelbase 2.74 | 4 | 339k<br>33k<br>13k<br>6.0k | 13 MB<br>34 materials<br>2 textures | 2 doors, 4 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/roadster66.jpg" width="320" alt="roadster66"> | a 1960s two-seat open sports car<br>`roadster66` | 3.51 × 1.75 × 1.33<br>wheelbase 2.24 | 4 | 269k<br>37k<br>11k<br>5.6k | 11 MB<br>29 materials<br>2 textures | 2 doors, 2 seats, 4 wheels, steering wheel, 4 dials, soft top |
| <img src="docs/cars/saloon68.jpg" width="320" alt="saloon68"> | a 1968 British grand touring saloon with four doors<br>`saloon68` | 4.65 × 1.92 × 1.56<br>wheelbase 2.87 | 4 | 346k<br>33k<br>17k<br>5.7k | 13 MB<br>30 materials<br>2 textures | 4 doors, 4 seats, 4 wheels, steering wheel, 4 dials |
| <img src="docs/cars/sedan76.jpg" width="320" alt="sedan76"> | a mid-1970s full-size American four-door saloon<br>`sedan76` | 4.90 × 2.08 × 1.58<br>wheelbase 2.95 | 4 | 338k<br>36k<br>11k<br>5.0k | 13 MB<br>31 materials<br>2 textures | 4 doors, 4 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/suv90.jpg" width="320" alt="suv90"> | a 1990 four-door sport utility<br>`suv90` | 4.47 × 2.08 × 1.76<br>wheelbase 2.79 | 4 | 362k<br>38k<br>15k<br>6.6k | 14 MB<br>33 materials<br>2 textures | 4 doors, tailgate, 4 seats, 4 wheels, steering wheel, 3 dials |
| <img src="docs/cars/wagon79.jpg" width="320" alt="wagon79"> | a late-1970s full-size four-door estate wagon with woodgrain sides<br>`wagon79` | 4.86 × 2.15 × 1.61<br>wheelbase 2.95 | 4 | 421k<br>42k<br>16k<br>7.5k | 16 MB<br>34 materials<br>3 textures | 4 doors, tailgate, 4 seats, 4 wheels, steering wheel, 3 dials |
<!-- cars: end -->

## Sitting in a car

Each place in a car is a node carrying
[`OMI_seat`](https://github.com/omigroup/gltf-extensions/tree/main/extensions/2.0/OMI_seat),
named `<prefix>.seat.driver`, `.seat.front_passenger` and, in a car with a second
row, `.seat.rear_left` and `.seat.rear_right`. The node sits where the hips go.
Its `back`, `knee` and `foot` points, in metres from the node, say where the rest
of the avatar goes, facing from `back` to `knee`, and `angle` is between the
spine and that line. The points fit an adult with a 0.45 m thigh and lower leg.

`OMI_seat` does not say which seat drives, so the manifest's `seats` lists each
node with its `role` and the `door` it is reached by.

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
python tools/check.py coupe50         # the gate; finds Blender, or BLENDER=/path/to/blender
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
