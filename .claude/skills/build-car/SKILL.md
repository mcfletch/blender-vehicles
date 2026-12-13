---
name: build-car
description: Build or correct one car model in blender-vehicles until tools/check.py passes and its close-ups have been reviewed. Use for adding a car to the library or fixing one that fails the gate.
---

# Build a car

One car, start to finish, in `cars/<name>/` and `references/<name>/`. A car is
numbers and its own fittings; the geometry is the library's.

Set up once a session:

```bash
export BLENDER=$HOME/opt/blender-5.3.1-linux-x64/blender
PY=/workspaces/OpenGL-dev/.venv/bin/python
```

## What you may change

- `cars/<name>/` and `references/<name>/`.
- `vehicles/`, `tools/`, `tests/` and `docs/` only when your brief says the car
  needs new library parts, and then only in the worktree the brief names. Write
  each part's test first and see it fail. A new part is general: sized by the
  spec, named for what it is, with nothing of your car written into it. Every
  other car must still pass the gate.
- Without that, when the car needs geometry the library cannot make, or a check
  looks wrong, finish what you can and say so in your report: what you needed,
  on which car, with the picture.
- Never loosen a limit, add to `WAIVED` for a part the real car has, or move a
  traced line so a check passes. A traced line moves only when the overlay on
  the reference shows the trace itself is off.

## What kind of job this is

A car job writes only `cars/<name>/` and `references/<name>/`, and takes a car
the roster says needs nothing from the library. A library job adds parts in
`vehicles/` for a car that needs them. Library jobs run one at a time and are
merged before car jobs start; car jobs run several at once.

A small model should be able to follow this from start to finish: do one step at
a time, and take what the gate and the pictures say over what you expect. You
must be able to open the pictures.

Run the gate in the foreground, with the longest timeout your shell allows (a
full run is two minutes, more on a busy machine), and wait for it. Never start a
second copy while one is running. Do not end your turn while anything you started
is still running.

## Which route

A saloon, coupe, hatchback, estate or sport utility is **derived** (a minivan
with a tailgate is an estate, and a small city car is a hatchback): you trace its side picture
and state a few choices, and the library draws the rest. Use this route. A car
copied and drawn by hand (`--from`, steps 1 to 5 below) is for vans, open cars
and shapes the derivation cannot make.

### A derived car

1. `$PY tools/new_car.py <name>` writes `cars/<name>/`. Names are what it is and
   its year: `hatch79`, `cab58`. The design is original: no maker's name or badge.
2. Get the pictures, as step 2 under Steps says, and write the hallmarks into the
   module's docstring.
3. Trace `references/<name>/contours.json`, as step 3 says. Beyond the named
   lines, take care that:
   - `front bumper` and `rear bumper` run along each bumper's top or down its
     face, and reach its outermost point;
   - `nose` and `tail` follow the body behind the bumper, not the bumper;
   - `tail` on a car with a tailgate runs from the rear end of the roof down to
     the bumper: the back window stands on this line;
   - `front arch` and `rear arch` are the edge of the opening the tyre stands
     in, the inner edge of any cladding round it;
   - `sill` is the foot of the body's side, or of the cladding along it;
   - `deck` is the slope from the roof to the tail on a hatchback or estate.
4. State `SIZE` and `CHOICES` in the module. Add no other numbers. `SIZE`'s
   height is to the roof panel; roof rails may stand up to 8 cm over it.

   | Choice | Values | Left unsaid |
   | --- | --- | --- |
   | `body` | `saloon`, `coupe`, `hatchback`, `estate`, `utility` (a sport utility) | required |
   | `doors`, `year`, `paint` | 2 or 4; the model year; `'#rrggbb'` | required |
   | `headlamps` | `round`, `rectangular` | `round` |
   | `tail_lamps` | `upright`, `wide` | `upright` |
   | `bumpers` | `chrome`, `plastic` | chrome before 1975, then plastic |
   | `gearbox` | `automatic`, `manual` | `automatic` |
   | `dear`, `sporting` | leather; bucket seats and a sports wheel | off |
   | `cladding` | flares round the wheels and a band along the sides | on for a `utility` |
   | `rails` | roof rails | on for a `utility` |
   | `wheels` | `bowl`, `dish`, `wire`, `alloy` | `alloy` on a utility from 1980; else `bowl` before 1975, then `dish` |
   | `trim` | `'#rrggbb'` of the bumpers, cladding and rails | dark grey with cladding, else near black |

   The year sets the rest. From 1985 a car has black handles and wipers, black
   round the glass, box mirrors, a moulded dash, a grille of dark bars between
   lamps level with it, deep moulded plastic bumpers and grey cloth; an estate's or a utility's
   tail lamps (`upright`) stand tall from the bumper to the belt. Earlier cars
   have chrome.
5. Run the gate as steps 6 to 9 say. A failing `line:` check means that line is
   traced wrong: look at `contours.jpg` and correct the trace. Any other failure
   is the library's: report it, do not work round it. Where the car comes out
   shorter or lower than its type, change `mpp` in the trace: a picture's
   proportions are rarely exact.
6. Commit and report, as steps 10 and Report say.

## Steps (a car drawn by hand)

1. Start from the car nearest in shape:
   `$PY tools/new_car.py <name> --from <car>`. Names are what it is and its
   year: `wagon64`, `cab58`. The car is an original design; do not name or badge
   it for a real maker. Every car is
   left-hand drive (`Interior.driver_x` below zero).
   The copy does not build until you have stated, for your car's type and year,
   `Interior`'s `seat_style`, `upholstery`, `headrests`, `wheel_style`,
   `shifter` and `pedals`, and `SIZE`:

   | | to 1959 | 1960s | 1970s on |
   | --- | --- | --- | --- |
   | `wheel_style` | `classic` | `sport` in a sports or muscle car; else `classic` to 1966, `padded` from 1967 | `padded`, or `sport` |
   | `headrests` | off | off, or on in a sports car | on; off in a van or off-roader |
   | `upholstery` | `leather` if dear, else `cloth` | `vinyl`; `leather` if dear | `vinyl` or `cloth`; `leather` if dear |
   | `seat_style` | `bench` | `bench`; `bucket` in a sports car | `bucket`; `bench` in a large saloon or pickup |

   `SIZE = dict(length=, wheelbase=, height=)` is the overall size of the type
   in metres, written down before a reference is drawn. The type is the
   North American one unless the brief says otherwise. The gate holds the built
   car to within a twentieth of each figure.

   The table is the usual car of the decade. Where the reference picture shows
   otherwise and it fits the year, follow the picture.
2. References. First write five or more hallmarks of the type and decade
   (proportions, glass, trim, wheels, lamps) into the car module's docstring,
   and reject any picture that misses one.

   Where the brief comes with pictures of the car, copy them into
   `references/<name>/` and use them: they say what the car looks like, and the
   hallmarks and `SIZE` are read from them. Tracing needs a side view square to
   the car. If the pictures have none, draw one to match them; where there is no
   image service either, set `NO_REFERENCE` as below and judge your renders
   against the pictures by eye. Leave off any maker's name or badge they show.

   Draw what is missing. Reach the image service only through
   `tools/refs.py`, which makes builds take turns. Put a side picture, square
   to the car, in `references/<name>/`.
   `$PY tools/refs.py <name> "<kind, year, doors, paint, trim>" --only side`
   draws one where `$IMAGE_SERVICE` is set; look at it, try another `--seed`
   until it shows the car asked for (count the doors), then run it without
   `--only` for the other views.
   With no picture, set `NO_REFERENCE = '<why>'` in the car's module and say in
   the report that its shape was not compared with anything.
3. Trace `references/<name>/contours.json` before touching numbers:

   ```json
   {"picture": "<name>.view1.png", "mpp": 0.00415, "nose_px": 46, "ground_py": 709,
    "lines": {"roof": [[402, 338], [470, 330]]}}
   ```

   Trace every name in `vehicles.contours.LINES`, in the picture's pixels. `mpp`
   comes from a known length such as the wheelbase; a reference's proportions
   are rarely exact, so any scale between what the wheelbase and the height
   imply will do. Enlarge crops of the
   picture with Pillow to read the pixels; do not guess them from the whole.
4. Lamps and dials, which games switch and drive. In the car's fittings, give
   each lamp's lens `car.light(name, lens)` for every name in
   `vehicles.inventory.LIGHTS`; lamps that switch separately never share a
   lens. In `Interior.gauges` give each dial its kind, with at least `speed` and
   `fuel`. A fuel flap is `vehicles.parts.fuel_flap`, one, on the driver's side.
5. Set the numbers from the traced lines (`docs/PROCESS.md`, sections 2 to 2c):
   body length and width, wheels, then the profile lines, then the greenhouse,
   windows first. Then round it: the side trace gives no curve across the car,
   so read section 2c, leave `Body`'s rounding at its defaults unless the
   reference is rounder, and crown the hood, lid and roof. Never set
   `end_round`, `plan_round`, `end_bow` or `shoulder_radius` to 0. A windshield
   wraps: put the A pillar's top and foot well behind the windshield's header and
   foot (`coupe50` has 0.25 m) and lower `header_plan` and `foot_plan` for a
   rounder one.
6. While fixing numbers, run the quick gate: `$PY tools/check.py <name>
   --quick`. It takes about 15 seconds, judges everything the full gate judges
   and renders no pictures.
7. Read `out/<name>/check.md`, fix one group of failures, run again. In order:
   required parts, contour lines, then the surface checks. Each line of the file
   says what to change. To look at one thing while fixing it, render that
   picture alone: `$PY tools/check.py <name> --view close_seats`.
8. When the quick gate passes, run the full one, `$PY tools/check.py <name>`
   (about 90 seconds), and look at its pictures: `sheet.jpg` and
   `closeups.jpg` (which includes `doors_open` and `underside`), `cockpit.png`,
   `level1.png` to `level3.png`, and with references `contours.jpg`
   (and `compare.jpg`, where `tools/camfit.py` has made the car a
   `cameras.json`). Without
   references, judge against what a real car of the kind has. For each
   checklist item write what you see in the picture, then pass or fail; "nothing
   wrong" is not an answer. Count the headlamps and tail lamps in the pictures
   and find each one. Look for dark gaps between panels, at the foot of the
   windshield and under the tail, and for parts hanging past the body's edge.
9. Run `$PY -m pytest -q` and `/workspaces/OpenGL-dev/.venv/bin/ruff check .`.
10. Commit, with a short subject and point-form bullets, no attribution lines:
    a car job its two folders, a library job everything it changed.

## Body kinds

`cars/wagon79` is the worked example of a four-door estate. `docs/PROCESS.md`,
section 2d, has the parts: rear doors (`Doors.second`), painted posts between
the side windows (`Cabin.pillars`), woodgrain, chrome mouldings, a roof rack
and wire wheels. A tailgate or hatch that opens, with the load area behind it,
is `Doors.tailgate` (section 2f), as the wagon has it. `cars/cargovan75` and `cars/fullvan75`
are the worked examples of a van: section 2e has the cab-forward body, framed, sliding and barn doors,
the rounded blind back and the load bay. `docs/FACTORY.md` lists the roster of
cars wanted and what each needs from the library first.

## Reading contours.jpg

Top: your trace on the reference. Bottom: the same lines on the build. Green is
within 4 cm. Check the top first: a red line that misses its edge on the
reference is a bad trace. A green line can still be wrong where another edge
happens to run near it, so follow each line by eye too.

## Checklist the gate cannot judge

Doors and underside (`closeups.jpg`):

- With the doors open, nothing crosses the way in; the post runs unbroken from
  sill to roof; each door's glass stands on the door; every edge has thickness;
  no trim card or strip shows through a skin.
- From below, only undercarriage, wheels and dark underside show.

Paint:

- Every painted part uses `car.mat['paint']` or `car.mat['roof']`; none has a
  material of its own in the body's colour.

Nose and tail (`closeups.jpg`, `sheet.jpg`):

- Lamps sit in housings or bezels, none floating or half buried.
- The grille has a surround with depth, a dark space behind, and bars in the
  reference's pattern and spacing.
- The end has the reference's breaks: a lid seam, a lamp panel or recess, a
  lip, a valance. A plain flat panel fails.
- The corners are rounded as far as the reference's are.

Body (`sheet.jpg`, `compare.jpg`):

- Nothing reads as a box. Each panel curves, each corner is rounded, and the
  highlights slide across the paint instead of stopping at an edge. Where one
  does not, use the second table in `docs/PROCESS.md`, section 2c.
- Each long line (roof, fender, belt) runs smoothly from end to end.
- No dents, creases, ripples or dark patches that the reference does not have.
- Window shapes match, and the windshield's rake suits the kind of car.

Levels of detail (`level0.png` to `level3.png`):

- Levels 1 to 3 read as the same car: no spikes, holes, dark wedges or parts
  showing through, and each tyre keeps its whitewall and black rubber. Level 3 is
  drawn a few dozen pixels high, and its flats and corners are expected.

Cockpit (`closeups.jpg`, the `cutaway` above all):

- The seat backs lean rearward, the wheel sits over the driver's lap, and there
  is room for both pairs of feet under the dash.

- The dash has the reference's shape and instrument layout.
- Seats, wheel and pedals are where a driver could use them, and nothing passes
  through anything else.
- In `cockpit.png` the driver sees the road through the windshield. A driver
  who looks into the dash or the header wants a different `eye_height`,
  `seat_height`, `dash_z` or `wheel_z`.
- From outside, nothing of the interior stands through the glass or the body,
  least of all at the windshield's corners.

Levels of detail (`level1.png` to `level3.png`):

- The car keeps its shape at each: no holes, fins, black patches or panels
  through a wheel. These come from the library, so report them.

## Report

Your pictures are reviewed again by someone who did not build the car. Say: the
car, the gate's last line, each checklist item that fails with the
picture that shows it, what the library could not do, and the commit hash. Do
not describe a car as finished while an item fails.
