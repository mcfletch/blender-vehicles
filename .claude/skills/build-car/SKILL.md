---
name: build-car
description: Build one car model in blender-vehicles from pictures of it, until tools/check.py passes. Use for adding a car to the library or fixing one that fails the gate.
---

# Build a car

A saloon, coupe, hatchback, estate or sport utility is **derived**: you trace its side picture
and state a few choices, and the library draws the car. A minivan with a
tailgate is an estate, and a small city car is a hatchback. For a van or an open
car, or to add parts to the library, read by-hand.md instead.

You write two things, in `cars/<name>/` and `references/<name>/`. Change nothing
else.

In the commands below `$PY` stands for `/workspaces/OpenGL-dev/.venv/bin/python`.
Write the path out: a variable set in one command is gone in the next. The tools
find Blender themselves.

Run every command in the foreground with a timeout of 600000 ms and wait for
it. Never run two copies of the gate at once.

## 1. Start the car

`$PY tools/new_car.py <name>`. A name is what the car is and its year:
`hatch79`, `cab58`. The design is original: no maker's name or badge.

## 2. Get the pictures

Where you were given pictures, copy them into `references/<name>/`. A derived
car needs only the **side view**, square to the car, facing left. Where there is none, draw it:

```bash
$PY tools/refs.py <name> "<kind, year, doors, paint, trim>" --only side
```

Look at it. Count the doors. Try another `--seed` until it shows the car asked
for, at the proportions of its type. Reach the image service only through
`tools/refs.py`, with `--url <address>` where `$IMAGE_SERVICE` is not set.

## 3. State what the car is

In `cars/<name>/__init__.py`:

- the docstring: five or more things that mark the type and its decade;
- `SIZE`: length, wheelbase and height of the type, in metres, the height to
  the roof panel (roof rails may stand up to 8 cm over it);
- `CHOICES`: `body` (saloon, coupe, hatchback, estate, or `utility` for a sport
  utility), `doors` (2 or 4),
  `year`, `paint` as `'#rrggbb'`, `headlamps` (round, rectangular, blade),
  `tail_lamps` (upright, wide, bar), `gearbox`, `power='electric'` for an
  electric car, `roof='#rrggbb'` where the roof is a colour of its own, and `dear=True` or `sporting=True` where the car
  is (both are False otherwise). Take `paint` from a flat, lit panel of the side
  picture, clear of highlights and shadow. A car before 1975 gets chrome
  bumpers and one before 1970 whitewall tyres; where the picture differs, say
  so with `bumpers` ('chrome', 'plastic') and `whitewalls` (True, False).

A `utility` has `cladding` (flares and a band along the sides) and roof `rails`;
either can be given as True or False, as can `wheels` ('bowl', 'dish', 'wire',
'alloy', 'aero', a flat disc) and `trim` ('#rrggbb', the bumpers, cladding and
rails). From 1985 the year gives black trim, box mirrors, a moulded dash and
grey cloth.

The year and power choose each part you leave out, so leave them out unless the
picture differs: from 1995 rectangular lamps, pod mirrors, wide low tyres and
painted ends with no separate bumpers; from 2012 slim blade headlamps; from 2015
a light bar across the tail; from 2018 screens for a dash. An electric car has a
closed nose and no exhaust, and from 2015 disc wheels, flush handles and no
badges. `handles` ('bar', 'flush'), `mirrors` ('round', 'box', 'pod') and `dash`
('dials', 'screens') can be stated too.

Leave out any choice that neither your brief nor the picture settles, such as
`gearbox`: its default is the usual one. Add no other numbers.

## 4. Trace the side view

Write `references/<name>/contours.json`, in the picture's pixels:

```json
{"picture": "<name>.view1.png", "mpp": 0.00415, "nose_px": 46, "ground_py": 709,
 "lines": {"roof": [[402, 338], [470, 330]]}}
```

`mpp` is metres per pixel: `SIZE`'s wheelbase, a figure of the type, divided by
the pixels between the picture's two wheel centres. `nose_px` is the x of the frontmost point, `ground_py` the y the
tyres stand on. Open `trace-example.jpg`, beside this file, to see each line
drawn. Enlarge crops of your picture with Pillow and read the pixels; do not
guess them from the whole.

| Line | Follows |
| --- | --- |
| `roof` | the top of the roof, from the windshield's top to the back window's top |
| `windshield` | the glass's front edge, bottom to top |
| `backlight` | the rear glass as the side view shows it, bottom to top; on a saloon or coupe its foot is where the boot lid starts |
| `side window` | the top and ends of the side glass |
| `belt` | the bottom of the side glass |
| `hood` | the top of the hood, nose to windshield |
| `deck` | a saloon's or coupe's boot lid, from the back window's foot to the tail; a hatchback's slope from roof to tail; not on an estate |
| `nose` | the body's front, down to the top of the bumper |
| `tail` | the body's back, down to the top of the bumper |
| `sill` | the bottom of the body between the wheels |
| `fender line` | the ridge along the top of the fenders, just under the side windows, or a crease pressed lower in the side; a chrome strip is neither |
| `front arch`, `rear arch` | the wheel openings, one end over to the other |
| `front bumper`, `rear bumper` | along the top or down the face, out to its furthest point |

Where the ends are painted and there is no separate bumper, trace `front bumper`
and `rear bumper` over the lowest part of each end, and end `nose` and `tail`
where they begin.

## 5. Check the trace

```bash
$PY tools/trace.py <name>
```

It takes seconds. Correct each thing it says, look at `out/<name>/trace.jpg`,
and run it again until it says `nothing to correct`. A line it calls off its
edge, that `trace.jpg` shows lying on the right edge, may stay. Where it says to
change `mpp` or `SIZE`, do that and run it again: the picture wins over the
figures. A picture far from its type's proportions is better drawn again with
another `--seed`, and traced again.

On a car with a tailgate, `tail` follows the body behind the bumper and may run
from the roof's end down; a wheel arch is the edge of the opening the tyre
stands in, inside any cladding; `sill` is the foot of the side, or of the
cladding along it.

A trace with nothing to correct can still fail a `line:` check in step 6, which
holds each line to the built car.

The hood's pressing follows the year. Where your pictures show otherwise, set
`hood=` in the car's `Choices`: `'creased'` (a raised centre panel, the look of
1955 to 2009), `'flat'` (nearly flat with light folds, the look of a small
hatchback of those years), `'ridged'` (a wide centre ridge the grille picks up) or
`'curved'` (one rounded surface).

## 6. Build and judge

```bash
$PY tools/check.py <name> --quick
```

The last line says how many checks fail, and `out/<name>/check.md` lists them.

- A `line:` check: that line is traced wrong. Correct the trace (step 5).
- Any other check: the library's fault. Do not change your numbers or traces to
  get round it. Run the full gate, look at the pictures, and report it (step 8):
  that completes your job, with the car uncommitted.

When the quick gate says 0, run `$PY tools/check.py <name>` and open
`out/<name>/sheet.jpg` beside your pictures, and `contours.jpg`, the traced
lines on the built car (`trace.jpg` is the trace on the picture alone). Write down each way the model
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
