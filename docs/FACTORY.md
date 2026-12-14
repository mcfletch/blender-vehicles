# Building the library

How cars are made in numbers: who does what, what a car is held to, what the
first two cars got wrong and what catches it now, and what is still missing.

## Roles

A modeller takes one car, following `.claude/skills/build-car/SKILL.md`, and
checks its trace with `tools/trace.py` before building. There
are two kinds of job, by what the roster says the car needs.

A car the library can already build - the modeller writes only `cars/<name>/`
and `references/<name>/` (`.claude/agents/car-modeller.md`). Several run at once
without touching each other.

A car that needs new library parts - a modeller that may also change
`vehicles/`, `tools/`, `tests/` and `docs/`, writing each part's test first. It
works in a git worktree on a branch of its own, `factory/<name>`, and commits
there. The lead merges it and checks every car (`tools/check.py --all`) before
the next library job starts.

When a car is merged, the lead renders its picture and runs `tools/showcase.py`,
which writes the README's table; `tests/test_showcase.py` fails while a car is
missing from it.

A reviewer who did not build the car (`.claude/agents/car-reviewer.md`) then
answers a fixed set of questions from its pictures, numbered on contact sheets
by `tools/review.py`. A lead reads the answers and the pictures, turns each new
fault into a check or a library part, and merges.

A modeller's own reading of its pictures is not acceptance. In one trial a small
model reported nothing failing on a car with both headlamps buried in the nose
and two tail lamps hanging off the sides.

## Who builds

A car job is meant to be within reach of a small model, down to one run locally,
so that a game driven by a local model can make a vehicle it is missing from
this repository and the `build-car` skill, often with pictures of the car it
wants. Car jobs run on the smallest model
available (Haiku), with a brief that names the car and the skill and nothing
more. What a builder gets wrong for want of being told goes into the skill, a
library check or a library part.

## Derived and hand-drawn cars

A saloon, coupe, hatchback, estate or sport utility is derived:
`vehicles.derive` turns the traced side view and a `Choices` into the whole
`Spec` (the body kind and the year choose the period's lamps, grille, bumpers,
mirrors and trim; the year and power choose an electric car's closed nose, blade
lamps, light bar, flush handles, disc wheels and screens, `vehicles.era`; and a
utility has cladding, rails and alloy wheels), and
`vehicles.standard` gives it lamps and a fuel flap, so its module holds no
geometry. Fix a fault in such a car in the derivation, with a test, and every
derived car has the fix. Vans and open cars are drawn by hand.

## Running several at once

- Library jobs run one at a time, each in a worktree of its own, and are merged
  before the car jobs that need them start. Two at once conflict in the files
  every part touches.
- One writer in a tree at a time.
- The image service is reached only through `tools/refs.py`, which holds a lock
  for each request so that the service answers one build at a time.
- Each full check renders on the graphics card for a minute or more. Two or
  three at once fit; more contend.
- A wait loop must not look for its own command with `pgrep`: it matches itself
  and never ends.

## The gate

`python tools/check.py <name>` builds the car, renders it, and fails it on the
list below. `--quick` judges the same list without rendering the pictures, in
about 15 seconds against 100; `--view <picture>` renders one picture and judges
nothing; `--all` takes every car, three at once.

- a level of detail missing from any group, one heavier than the one before
  (or, above 500 triangles, no lighter), or more triangles than the budget at any distance
  (`vehicles/levels.py`): 450,000 near, 90,000 middle, 25,000 far and 8,000 at
  the furthest, where the cabin is not drawn;
- a coarser level that does not look like the full car: more than 1%, 1.5% or
  2.6% of its picture departing at levels 1 to 3, one patch over 0.15 m2, or a
  material showing over 25% more or less of itself
  (`vehicles/fidelity.py`, `docs/PROCESS.md` section 7);
- a required part that is missing (`vehicles/inventory.py`);
- an overall length, wheelbase or height more than a twentieth from the
  `SIZE` the car states for its type;
- a lamp that does not switch by itself, cannot be seen, or hangs off the
  body; no speed or fuel dial;
- a cockpit a body would not fit: seat backs not leaning back, the wheel not
  over the driver's lap or cutting the dash, a shallow footwell;
- a driver who cannot use it or a cabin that shows where it should not
  (`vehicles/fit.py`): anything but glass and a parked wiper in the look 12
  degrees either side, from 1 degree below level to 2 above; glazing that is
  not thin walled; anything inside standing through the glass or a door's skin;
  a rim against a thigh; a column short of the wheel; a pedal more than 11 cm
  from the driver's foot or 20 cm to its side;
- a controlling line not traced, or more than 4 cm from the build
  (`vehicles/contours.py`);
- metal that is not rounded: a flat roof, hood, lid or side, or a square nose
  or tail (`vehicles/roundness.py`);
- a way in that is blocked: anything of the tub, cabin or headliner across a
  door opening below the belt line on either side or behind barn doors, up to
  the top of a framed door, or no post between a front and a rear door;
- a side door more than 19 cm from its skin to its inner face anywhere;
- a framed door short of the top of its frame, a door panel that is not a closed
  solid, a sliding door that meets the body on its way back, or glass behind the
  bulkhead of a load bay;
- with a tailgate: anything standing in the way from the tail to the rear seats;
  the undercarriage, a wheel, the dark underside or a gap seen from inside the
  opening; a gate that is not a closed solid; a back window left on the body;
  and a gate that passes through the body as it swings;
- a shut line bridged anywhere round a door, a sliding door's handle off the
  height of the cab door's, or an open sliding door not held by its arms on
  their tracks at two heights or more;
- a door or pillar that is not solid: a door stopping short of the foot of its
  window anywhere from its front edge to its rear, the pillar between two doors broken anywhere from floor to roof, or a
  pillar that is a sheet;
- anything but the undercarriage, a wheel or dark underside seen from below,
  or an undercarriage over 500 triangles (`vehicles/chassis.py`);
- roof lining in the headliner's cloth below the belt;
- anything within 14 cm of the middle of the driver's head, which is where the
  cutaway's figure has it, with a folding top stowed, raised or between; and
  undercarriage reaching more than 8 cm under the body's bottom line beyond the
  wheel openings;
- a surface fault: back window or header out of shape, a kink in the fender
  line, a hole under the windows or beside the windshield's foot, an end panel twisted or folded, a trim strip
  buried, bumpers standing off, a cut edge shaded smooth
  (`vehicles/checks.py`);
- on a car with no roof (`Cabin.open_top`): a windshield frame that has open
  edges, is under 25 mm thick or stands off the body; a look rearward from the
  seats that leaves the cockpit; door glass running past its door; a seat
  standing through the side of where the top is; and, with a soft top, a raised
  top that stops short of the header, lets the sky in or has a headrest through
  it, a stowage well left open with the top up, or a stowed top that is not 10 cm
  behind the seat backs, down at the belt and below the header.

The end panels of a low nose or tail are checked for twist only below the roll
at their top.

## Faults found in review, and what catches each

| Fault | Cause | Caught by |
| --- | --- | --- |
| Box-shaped bodies | the side trace gives no curve across the car | roundness limits; `docs/PROCESS.md` 2c |
| Wrong windows and roof, found one at a time | controlling lines never listed | the traced lines |
| Lamps buried or hanging off the body | placed by numbers, never looked at | lamp visibility check |
| A back seat passenger's head through the rear window | a fastback's window over the back seat | the back seat head room check |
| A headrest against the roof, the driver's head in it | the figure's eye height shrunk to fit a low roof | the front head room check, with an adult's eye height |
| A level of detail over its budget on one run and under it on the next | mesh elements passed to Blender in set order, which follows memory addresses | the two-build test in `tests/test_build.py` |
| Upright seats, wheel in the dash, no room for feet | no figure in the cabin | cockpit checks; `cutaway` |
| A windshield full of the dash's reflection | a pane of one sheet rendered as the face of a solid block of glass | the sight check |
| Visors and the dash's cap standing through a wrapped windshield | set out straight across glass that runs back at its sides | the through-the-glass check |
| A rim in the driver's thigh, a column short of the hub, pedals in mid air | placed by numbers apart from the driver they are for | the wheel, column and pedal checks, against `vehicles/driver.py` |
| Door-card corners showing through the doors | a card as deep as the cabin's width where the skin rolls in | the through-a-door check |
| A driver looking along the top of the wheel | the eye set as low as the wheel's rim | the sight check |
| Bar across the doorway, no post behind a door, pillars as sheets, glass above its door | the body was only seen with its doors shut | doorway, door-top and pillar checks; `doors_open` |
| Trim showing through the skin, a blade of body in a shut line | the same | `doors_open` |
| Flat-looking glass | little swell, and a renderer that draws no reflections | curve test; Cycles studio |
| Open or painted underside | nobody turned a car over | underside check; `underside` |
| Instruments in miles an hour | not stated | the dials are km/h |
| A reference that is not the car people picture | the generated picture was taken as given | the hallmarks below |
| Open slot behind a convertible's seats, into the wheel arch | the cabin's cut was closed by the fixed roof and shelf | the closed-cockpit check |
| A folded top against the driver's head and the seat tops | the stack reached forward from the back window's foot | the head and stowed-top checks |
| A tank hanging under the tail | the floor's height was carried aft of the floor | the hanging check |
| Headrests through the raised top | seat backs sized for a closed cabin | the headrest check |
| An open recess in the deck with the top up, or its lid showing with the top down | a stowage well with nothing over it, or a lid dropped no lower than the well's floor | the well and lid checks |
| Seat corners standing out through a soft top | bucket seats sized for a closed cabin | the seats check |
| A game opens the file with the soft top up | new shape keys start at full weight | `tests/test_build.py` |
| A hole at the foot of the windshield, ahead of the front window | the top of a door ran only as far as its window | the door-top check, at both ends of each door |
| A pale sliver of headliner beside the end of the dash | the lining copied the greenhouse's skirt below the belt | the headliner check |
| Saw teeth in the paint under the nose and tail | the underside's material given face by face | `tests/test_build.py` |
| A wheel showing through the load floor | the wheel box sized from an opening the tyre stands above | the underside-through-the-tailgate check |
| A chassis rail standing above the cabin floor | the rail's height taken from the body's bottom line behind the cabin | the underside-through-the-tailgate check |
| A door whose origin is at the world's origin in the file | its pivot read before the scene was updated | `tests/test_build.py` |
| Grilles and interiors like a toy's | round tubes and slabs in flat colours | close-ups |
| Spikes at the arches, holes in roofs, black wedges over windows and crushed lamps at a distance | every part decimated to one share of its triangles, however thin or small | the likeness of each level |
| Headlamps that look stuck on the hood | plates laid over the paint, their edges across the hood's creases | `tests/test_blades.py` |
| A headlamp folding over the hood's crease | the opening started at the crease's top edge and ran down its step | `tests/test_blades.py` |
| A car over its distance budget after a small change elsewhere | two slivers at the tail took the whole of the reducer's allowance for folded faces, so no reduction of the body was accepted | `tests/test_levels.py` |
| A painted nose with a hollow and a kink at each traced point | the outline copied point to point | `tests/test_derive.py` |
| A ragged rim on a raked end | grid rows too coarse under the top | `tests/test_surface.py` |
| Whitewall tyres solid white from level 1 on | an edge collapse dragged the band's edge out to the tread | each material's share of each level's pictures |

## Built for North American roads

Every car is left-hand drive, whatever its type or where the type comes from,
and `tests/test_roster.py` holds it there. A reference picture showing the wheel
on the right is used for layout and materials only.

## What only eyes find

The gate measures what has already gone wrong once. Before a car is offered:

1. Write five or more hallmarks of its type and decade before drawing a
   reference: proportions, glass, trim, wheels, lamps. Reject a reference that
   misses one, however well it renders.
2. In every picture, look for gaps you can see through, parts that end in mid
   air, edges with no thickness, anything passing through anything else, and
   flat surfaces where the real part curves.
3. Look at `doors_open` edge by edge: the post, the top of each door, its glass,
   the sill and the shut line.
4. Look at `underside`.

A fault found this way goes into the table above, with a check where one can
measure it.

## Roster

Cars for modelling agents to take, one each. Every one is an original design of
its type, with no maker's name or badge. The last column is what the library has
to gain first: a lead adds that, then an agent builds the car.

| Name | Type | Character | Needs first |
| --- | --- | --- | --- |
| `saloon68` | grand touring saloon | long bonnet, upright dignity, four doors | nothing |
| `sport63` | sports coupe, 1960s | small, tight, rounded haunches | faired-in headlamps in the fenders |
| `tourer32` | luxury car of the 1930s | a land yacht: separate fenders, running boards, tall radiator | separate fenders and running boards, side-mounted spare, upright windshield on a scuttle |
| `citycar` | two-seat electric city runabout | tiny, tall, cheerful, nimble, a modern luxury finish | a body with almost no overhangs or bonnet, a hatch, a digital cluster |
| `ev_sedan` | modern electric saloon | smooth, slippery, futuristic | nothing: derived, `power='electric'` |
| `evluxury` | electric luxury saloon | long, quiet and formal, a modern luxury finish | the modern luxury finish |
| `evcabrio` | electric convertible | two doors, open top, a modern luxury finish | the modern luxury finish, an open body on the derived route |
| `ev_super` | modern electric supercar | low, angular, wide, mid-cabin | creased flat facets (an exception to the rounding minimums), scissor or butterfly doors, air intakes |
| `hatch79` | small hatchback | plain, upright, economical, two doors and a hatch | nothing |
| `compact84` | small four-door saloon | the ordinary family car, square-shouldered, modest chrome or black trim | plastic bumpers and trim |
| `suv90` | sport utility | tall, two-box, four doors, roof rails, high ground clearance | nothing: derived, body `utility` |
| `minivan88` | minivan | one-box, tall glass, three rows of seats | glazing in a sliding door |
| `cargovan75` | European cargo van | cab forward, short wheelbase, slab sided, blind load bay | built |
| `fullvan75` | American full-size cargo van | long wheelbase, tall roof, short sloped nose, blind load bay | built |
| `trail70` | off-road, open top | flat panels, separate fenders, spare on the back | separate fenders, a roll bar, a folding windshield |

The modern luxury finish of the electric cars: leather in two tones, wood or
brushed metal across the dash and doors, a wide glass display, ambient light
strips, a glass roof and flush, bright details.

Two seats, one door a side, four doors, sliding side doors, barn doors, a blind
load bay, a tailgate that opens and an open body with a folding soft top are
covered. A screen in place of dials still has to keep the manifest's
`instruments`, with speed in km/h and charge as the `fuel` dial. Every painted
part uses the car's `paint` material (or `roof`), so that a game recolours a car
by changing what the manifest's `paint` names.

## Not yet covered

In the order they are worth doing:

1. The parts the roster above waits for.
2. Close-up reference pictures. `tools/refs.py` draws a car's side,
   three-quarter, end and dashboard views; it does not draw a grille or a tail
   close up.
3. A parts library for grilles: flat-bladed slats, billet bars and mesh with a
   sectioned surround, chosen and sized per car.
4. More of the interior as shaped surfaces: dashboards from a section swept
   across the car; door cards with their own contours.
5. Textures and baked ambient occlusion: dial faces drawn as images, leather and
   cloth grain, shading in creases. Flat colour is most of what reads as toy.
6. Contour lines on the front and rear views, as the side has.
7. A studio with less exposure; pale paint and chrome wash out in the renders.
8. Coarse levels of the tub and the swept frames sampled from the profile
   functions, which would take fewer triangles than reducing them.

## Faults no check finds yet

- A gap at the foot of the windshield, where the cowl and the glass part.

## Limits of the checks

A traced line passes when some edge lies along it, which need not be the edge
it stands for. The surface checks were each written from a fault already seen
and find only those kinds. A car that passes the gate still needs its pictures
looked at.
