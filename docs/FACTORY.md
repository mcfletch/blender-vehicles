# Building the library

How cars are made in numbers: who does what, what a car is held to, what the
first two cars got wrong and what catches it now, and what is still missing.

## Roles

A modelling agent takes one car (`.claude/agents/car-modeller.md`, following
`.claude/skills/build-car/SKILL.md`). It writes only `cars/<name>/` and
`references/<name>/`, so several run at once without touching each other.

A lead owns `vehicles/`, `tools/` and `tests/`: looks at each car's pictures,
whatever its report says, and turns each new fault into a check or a library
part.

In the first trial a Haiku agent took a two-door wagon from scratch to a passing
gate in seven minutes and reported no failing item. The car had both headlamps
buried in the nose and two tail lamps hanging off the sides. The gate now checks
both. A modelling agent's own reading of its pictures is not acceptance.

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
  door opening below the belt line, or no post between a front and a rear door;
- a door or pillar that is not solid: a door stopping short of the foot of its
  window, the pillar between two doors broken anywhere from floor to roof, or a
  pillar that is a sheet;
- anything but the undercarriage, a wheel or dark underside seen from below,
  or an undercarriage over 500 triangles (`vehicles/chassis.py`);
- a surface fault: back window or header out of shape, a kink in the fender
  line, a hole under the windows, an end panel twisted or folded, a trim strip
  buried, bumpers standing off, a cut edge shaded smooth
  (`vehicles/checks.py`).

## Faults of the first two cars

Rear ends like a toy's - nothing said what a tail must carry, and each car's
fittings were written by hand. Plates, badges, exhaust and wipers are now
standard trim on every car (`Spec.trim`), the inventory fails a car without
them, and `closeups.jpg` shows the tail at a size where a bare panel is plain.

Boxy bodies, on all three cars - the outline was traced from the side and
nothing set the curves across the car, whose defaults were square. The defaults
are now rounded, each curve has a least (`docs/PROCESS.md`, section 2c), and the
gate fails a car under it.

Contour faults found by the reviewer, one at a time - the lines that control
the shape were never listed, and renders were compared side by side by eye,
white roof on white paper. The lines are now a fixed list traced per car and
measured against a flat-colour render in which every part has its own edge.

Grilles and interiors like a toy's - they are built from round tubes, rounded
boxes and discs, in flat colours, and were only seen small. The close-ups show
them; nothing in the gate measures them yet.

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
| `minivan88` | minivan | one-box, tall glass, three rows of seats | a sliding rear door, a tailgate that opens |
| `cargovan75` | cargo van | slab sided, cab forward, blind load bay | a cab-forward body, sliding and barn doors, a bulkhead |
| `trail70` | off-road, open top | flat panels, separate fenders, spare on the back | separate fenders, an open body with a roll bar, a folding windshield |

Two seats, one door a side and four doors are covered. A tailgate is shut
bodywork and does not open. A screen in place of dials still has to keep the
manifest's `instruments`, with speed in km/h and charge as the `fuel` dial.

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
