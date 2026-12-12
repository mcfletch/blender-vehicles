# Building the library

How cars are made in numbers: who does what, what a car is held to, what the
first two cars got wrong and what catches it now, and what is still missing.

## Roles

A modeller takes one car, following `.claude/skills/build-car/SKILL.md`. There
are two kinds of job, by what the roster says the car needs.

A car the library can already build - the modeller writes only `cars/<name>/`
and `references/<name>/` (`.claude/agents/car-modeller.md`). Several run at once
without touching each other.

A car that needs new library parts - a modeller that may also change
`vehicles/`, `tools/`, `tests/` and `docs/`, writing each part's test first. Each
works in a git worktree on a branch of its own, `factory/<name>`, and commits
there. The lead merges the branches one at a time, building every car after each.

A lead looks at each car's pictures whatever its report says, turns each new
fault into a check or a library part, and merges.

A modeller's own reading of its pictures is not acceptance. In one trial a small
model reported nothing failing on a car with both headlamps buried in the nose
and two tail lamps hanging off the sides.

## Running several at once

- One worktree for each modeller that changes the library; never two writers in
  one tree.
- The image service is reached only through `tools/refs.py`, which holds a lock
  for each request so that the service answers one build at a time.
- Each check renders on the graphics card for about a minute. Two or three at
  once fit; more contend.
- A wait loop must not look for its own command with `pgrep`: it matches itself
  and never ends.

## The gate

`python tools/check.py <name>` builds the car, renders it, and fails it on:

- a required part that is missing (`vehicles/inventory.py`);
- a lamp that does not switch by itself, cannot be seen, or hangs off the
  body; no speed or fuel dial;
- a cockpit a body would not fit: seat backs not leaning back, the wheel not
  over the driver's lap or cutting the dash, a shallow footwell;
- a controlling line not traced, or more than 4 cm from the build
  (`vehicles/contours.py`);
- metal that is not rounded: a flat roof, hood, lid or side, or a square nose
  or tail (`vehicles/roundness.py`);
- a way in that is blocked: anything of the tub, cabin or headliner across a
  door opening below the belt line on either side or behind barn doors, up to
  the top of a framed door, or no post between a front and a rear door;
- a framed door short of the top of its frame, a door panel that is not a closed
  solid, a sliding door that meets the body on its way back, or glass behind the
  bulkhead of a load bay;
- a shut line bridged anywhere round a door, a sliding door's handle off the
  height of the cab door's, or an open sliding door not held by its arms on
  their tracks at two heights or more;
- a door or pillar that is not solid: a door stopping short of the foot of its
  window, the pillar between two doors broken anywhere from floor to roof, or a
  pillar that is a sheet;
- anything but the undercarriage, a wheel or dark underside seen from below,
  or an undercarriage over 500 triangles (`vehicles/chassis.py`);
- a surface fault: back window or header out of shape, a kink in the fender
  line, a hole under the windows, an end panel twisted or folded, a trim strip
  buried, bumpers standing off, a cut edge shaded smooth
  (`vehicles/checks.py`).

## Faults found in review, and what catches each

| Fault | Cause | Caught by |
| --- | --- | --- |
| Box-shaped bodies | the side trace gives no curve across the car | roundness limits; `docs/PROCESS.md` 2c |
| Wrong windows and roof, found one at a time | controlling lines never listed | the traced lines |
| Lamps buried or hanging off the body | placed by numbers, never looked at | lamp visibility check |
| Upright seats, wheel in the dash, no room for feet | no figure in the cabin | cockpit checks; `cutaway` |
| Bar across the doorway, no post behind a door, pillars as sheets, glass above its door | the body was only seen with its doors shut | doorway, door-top and pillar checks; `doors_open` |
| Trim showing through the skin, a blade of body in a shut line | the same | `doors_open` |
| Flat-looking glass | little swell, and a renderer that draws no reflections | curve test; Cycles studio |
| Open or painted underside | nobody turned a car over | underside check; `underside` |
| Instruments in miles an hour | not stated | the dials are km/h |
| A reference that is not the car people picture | the generated picture was taken as given | the hallmarks below |
| Grilles and interiors like a toy's | round tubes and slabs in flat colours | close-ups |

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
| `roadster66` | two-seat convertible, 1960s | low, long bonnet, short tail, open to the sky | an open body, a windshield frame that stands alone, a folding soft top a game can raise and lower, stowed behind the seats |
| `tourer32` | luxury car of the 1930s | a land yacht: separate fenders, running boards, tall radiator | separate fenders and running boards, side-mounted spare, upright windshield on a scuttle |
| `citycar` | two-seat electric city car | tiny, tall, cheerful, nimble | a body with almost no overhangs or bonnet, a hatch, a digital cluster |
| `ev_sedan` | modern electric saloon | smooth, slippery, futuristic | flush glass and handles, light bars, screens in place of dials |
| `ev_super` | modern electric supercar | low, angular, wide, mid-cabin | creased flat facets (an exception to the rounding minimums), scissor or butterfly doors, air intakes |
| `hatch79` | small hatchback | plain, upright, economical, two doors and a hatch | a tailgate that opens |
| `compact84` | small four-door saloon | the ordinary family car, square-shouldered, modest chrome or black trim | plastic bumpers and trim |
| `suv90` | sport utility | tall, two-box, four doors, roof rails, high ground clearance | a tailgate that opens, wheel-arch cladding |
| `minivan88` | minivan | one-box, tall glass, three rows of seats | glazing in a sliding door, a tailgate that opens |
| `cargovan75` | European cargo van | cab forward, short wheelbase, slab sided, blind load bay | built |
| `fullvan75` | American full-size cargo van | long wheelbase, tall roof, short sloped nose, blind load bay | built |
| `trail70` | off-road, open top | flat panels, separate fenders, spare on the back | separate fenders, an open body with a roll bar, a folding windshield |

Two seats, one door a side, four doors, sliding side doors, barn doors and a
blind load bay are covered. A tailgate is shut bodywork and does not open. A screen in place of dials still has to keep the
manifest's `instruments`, with speed in km/h and charge as the `fuel` dial.
Every painted part uses the car's `paint` material (or `roof`), so that a game
recolours a car by changing what the manifest's `paint` names.

## Not yet covered

In the order they are worth doing:

1. The parts the roster above waits for.
2. Close-up reference pictures. `tools/refs.py` draws a car's side,
   three-quarter, end and dashboard views; it does not draw a grille or a tail
   close up.
3. A parts library for grilles: flat-bladed slats, billet bars and mesh with a
   sectioned surround, chosen and sized per car.
4. A parts library for interiors: seats lofted with bolsters, piping and sewn
   pleats in place of slabs with strips on top; dashboards from a section swept
   across the car; steering wheels by period.
5. Textures and baked ambient occlusion: dial faces drawn as images, leather and
   cloth grain, shading in creases. Flat colour is most of what reads as toy.
6. Contour lines on the front and rear views, as the side has.
7. A studio with less exposure; pale paint and chrome wash out in the renders.
8. Levels of detail sampled from the profile functions instead of decimated.

## Faults no check finds yet

- A gap at the foot of the windshield, where the cowl and the glass part.

## Limits of the checks

A traced line passes when some edge lies along it, which need not be the edge
it stands for. The surface checks were each written from a fault already seen
and find only those kinds. A car that passes the gate still needs its pictures
looked at.
