---
name: build-car
description: Build one car model in blender-vehicles from pictures of it, until tools/check.py passes. Use for adding a car to the library or fixing one that fails the gate.
---

# Build a car

A saloon, coupe, hatchback or estate is **derived**: you trace its side picture
and state a few choices, and the library draws the car. A sport utility or a
minivan with a tailgate is an estate, and a small city car is a hatchback. For a
van or an open car, or to add parts to the library, read by-hand.md instead.

You write two things, in `cars/<name>/` and `references/<name>/`. Change nothing
else.

```bash
export BLENDER=$HOME/opt/blender-5.3.1-linux-x64/blender
PY=/workspaces/OpenGL-dev/.venv/bin/python
```

Run every command in the foreground with a ten-minute timeout and wait for it.
Never run two copies of the gate at once.

## 1. Start the car

`$PY tools/new_car.py <name>`. A name is what the car is and its year:
`hatch79`, `cab58`. The design is original: no maker's name or badge.

## 2. Get the pictures

Where you were given pictures, copy them into `references/<name>/`. You need
one **side view**, square to the car, facing left. Where there is none, draw it:

```bash
$PY tools/refs.py <name> "<kind, year, doors, paint, trim>" --only side
```

Look at it. Count the doors. Try another `--seed` until it shows the car asked
for. Reach the image service only through `tools/refs.py`.

## 3. State what the car is

In `cars/<name>/__init__.py`:

- the docstring: five or more things that mark the type and its decade;
- `SIZE`: length, wheelbase and height of the type, in metres;
- `CHOICES`: `body` (saloon, coupe, hatchback, estate), `doors` (2 or 4),
  `year`, `paint` as `'#rrggbb'`, `headlamps` (round, rectangular), `tail_lamps`
  (upright, wide), `gearbox`, and `dear` or `sporting` where the car is.

Add no other numbers.

## 4. Trace the side view

Write `references/<name>/contours.json`, in the picture's pixels:

```json
{"picture": "<name>.view1.png", "mpp": 0.00415, "nose_px": 46, "ground_py": 709,
 "lines": {"roof": [[402, 338], [470, 330]]}}
```

`mpp` is metres per pixel: the wheelbase divided by the pixels between the two
wheel centres. `nose_px` is the x of the frontmost point, `ground_py` the y the
tyres stand on. Open `trace-example.jpg`, beside this file, to see each line
drawn. Enlarge crops of your picture with Pillow and read the pixels; do not
guess them from the whole.

| Line | Follows |
| --- | --- |
| `roof` | the top of the roof, from the windshield's top to the back window's top |
| `windshield` | the glass's front edge, bottom to top |
| `backlight` | the back window's edge, bottom to top |
| `side window` | the top and ends of the side glass |
| `belt` | the bottom of the side glass |
| `hood` | the top of the hood, nose to windshield |
| `deck` | a saloon's boot lid; a hatchback's slope from roof to tail; not on an estate |
| `nose` | the body's front, down to the top of the bumper |
| `tail` | the body's back, down to the top of the bumper |
| `sill` | the bottom of the body between the wheels |
| `fender line` | the crease or crown running along the side |
| `front arch`, `rear arch` | the wheel openings, one end over to the other |
| `front bumper`, `rear bumper` | along the top or down the face, out to its furthest point |

## 5. Check the trace

```bash
$PY tools/trace.py <name>
```

It takes seconds. Correct each thing it says, look at `out/<name>/trace.jpg`,
and run it again until it says `nothing to correct`. A line it calls off its
edge, that `trace.jpg` shows lying on the right edge, may stay. Where it says to
change `mpp` or `SIZE`, do that: the picture wins over the figures.

## 6. Build and judge

```bash
$PY tools/check.py <name> --quick
```

The last line says how many checks fail, and `out/<name>/check.md` lists them.

- A `line:` check: that line is traced wrong. Correct the trace (step 5).
- Any other check: the library's fault. Do not change your numbers or traces to
  get round it. Put it in your report.

When the quick gate says 0, run `$PY tools/check.py <name>` and open
`out/<name>/sheet.jpg` beside your pictures. Write down each way the model
differs from them: stance, wheels, nose, lamps, glass, trim. A car that passes
and does not look like its pictures is not finished. review.md has the full
checklist.

## 7. Test and commit

```bash
$PY -m pytest -q -k "<name> and not readme"
/workspaces/OpenGL-dev/.venv/bin/ruff check cars/<name>
```

Commit `cars/<name>/` and `references/<name>/` only when the gate says 0 checks
fail, the tests pass and the model looks like its pictures. Otherwise commit
nothing. A short subject, point-form bullets, no attribution lines.

## 8. Report

The car's name; the gate's last line; each check that fails; each way it differs
from its pictures; the commit hash, or "not committed".
