# Making a car

A car is a package in `cars/` holding numbers: profile lines and tables in
metres, a few dimensions, and the car's own fittings. The library in
`vehicles/` turns those into a body, a greenhouse with glass, an interior,
wheels, doors and levels of detail, all in one headless Blender run of about
30 seconds. A car is made by repeating one loop: change the numbers, run, read
the comparison sheets and the section differences, change the numbers again.

The coupe (`cars/coupe50`) is the worked example: about 100 lines of numbers
and 80 of fittings, over a library of about 2,500.

## 1. Reference material

Each car starts from pictures of the same car, in `references/<car>/`:

- a side view, square to the car, the one everything is traced from
  (`view1.png` for the coupe);
- two three-quarter views, front and rear (`view0.png`, `view2.png`);
- optionally a front or rear view;
- optionally a generated mesh of the same car, `generated.ply`.

`tools/refs.py` makes these from a description, using an image service that
answers in the form of OpenAI's images API, one request at a time across
every build on the machine:

```bash
export IMAGE_SERVICE=http://<host>:8000
python tools/refs.py wagon64 "a two-door 1964 American station wagon, pale green, chrome trim"
```

It draws the side view first and every other view (both three-quarters, front,
rear and dashboard) as an edit of it, and records the prompts and the seed in
`refs.json`. A convertible needs a second side view with its soft top raised,
which `--only topup` draws from the same side picture. `--only side` draws the side alone, so that it can be judged and
redrawn with another `--seed` before the rest are made from it. Check each
picture against the description: a generator may draw four doors when asked for
two. Its views disagree in detail and none is to scale, so trace from the side
and read the others for what a part looks like.

The pictures fix the outline. They cannot fix a contour across the car: how
far a fender crown stands above the hood, how a roof falls off at its edges,
how the cowl runs under the windshield. The generated mesh gives those
(section 5). It is rough in its details and its proportions can disagree with
the pictures, so the pictures win where both show the same line.

The mesh is stored in the build's axes, ground at z 0, nose to +Y, in metres.
A mesh exported with an object transform still on it has to have that
transform applied before it is saved, or every section of it comes out at the
wrong scale and place.

A car with no pictures skips sections 2, 3 and 5 and is drawn in metres
directly from typical dimensions of its type (section 2a).

## 2. Tracing the side view

`vehicles.profile.Picture(mpp, nose_px, ground_py)` converts the side
picture's pixels: `P.s(px)` is metres behind the nose, `P.z(py)` metres above
the ground, `P.line([...])` a traced line and `P.table([...])` a table of
other values against the picture column. The scale comes from a known length:
the coupe's 4.15 mm a pixel makes its wheelbase 2.41 m and its tyre 0.68 m.

Every line of the body is a list of `(px, py)` points read off the picture:
crown, fender crest, shoulder, sill, sweep and wheel openings, and for the
greenhouse the outlines in section 4a. Tables (`at()` reads them with a monotone cubic, so they
do not overshoot) give widths and shares against the column. Comments in the
car's file say what each line follows on the car, because the numbers alone
do not.

## 2a. Drawing from dimensions

`cars/muscle68` is drawn this way: length, wheelbase, width, roof height,
overhangs and ground clearance first, then each line as `(s, z)` points in
metres. `vehicles.profile.arch(s, z, radius, foot)` draws a round wheel
opening. `Spec.colours` replaces materials' base colours and `Spec.finishes`
their other settings, such as a vinyl roof's roughness and no clear coat. Without pictures to compare, the shape is judged on the standard
views in `sheet.jpg`.

`tests/test_cars.py` holds every car in `cars/` to a few checks before it is
built: the driver's eye at least 0.15 m below the roof line, the tyres inside
the body's width, the openings spanning their axles and clearing most of the
tyre, and the sides standing well above the sill.

## 2b. The greenhouse: windows first

`Cabin` draws the glass first and lets the roof follow it:

- the windshield and the back window, each by its foot and header on the centre
  line;
- the side window by its top, and the A pillar by its foot and top;
- the `eave`, the roof's side edge, from the A pillar's top to the back
  window's top corner;
- the `roof_line`, the roof's middle on the side view.

`vehicles/greenhouse.py` turns these into surfaces that share their edges: a
wall each side from the belt to the eave, split into glass and pillar; the two
end windows, ruled from foot to header; and one roof spanning both headers and
both eaves. Over `Cabin.brow` (10 cm) behind each header the roof curves down
into its window. Nothing is cut out of a roof to make a window, so a window's
edge is the line that was drawn.

The header must be a little higher in the middle than the eave's end at its
corners, and the belt a centimetre above the body's top along the doors, with
the body there at least 2 cm outside the foot of the glass. `test_greenhouse.py`
checks the clearance; without it the cut under the greenhouse shaves the door.

## 2c. Rounded metal

Pressed panels curve. A roof falls to its edges, a hood and a trunk lid are
higher in the middle than at the sides, a side leans in towards the shoulder
and tucks under at the sill, and both ends are rounded seen from above and from
the side. Flat faces that meet at hard corners read as a box, however correct
the outline is from the side.

The side picture shows none of this. A car is traced from its side and the
curves across it come from these numbers, so they have to be set on purpose.
`Body`'s defaults are a rounded car. `vehicles/roundness.py` measures each
curve from the spec and holds a car to the least of each:

| Curve | Least | What sets it |
| --- | --- | --- |
| roof fall, middle to edge | 5 cm | `Cabin.eave` lower, or `Cabin.roof_line` higher |
| hood crown | 3.5 cm | `Body.crown` above `Body.fender` along the hood |
| lid crown, where there is a lid | 3.5 cm | `Body.crown` above `Body.fender` along it |
| side lean above | 9 cm | `Body.shoulder_radius`, the second number of `Body.tumble` |
| side tuck below | 3 cm | the third number of `Body.tumble` |
| nose and tail corners | 10 cm | `Body.plan_round` |
| nose bow, tail bow | 2.5 cm, 2 cm | `Body.end_bow` |
| nose and tail top roll | 5 cm | `Body.end_round` |

These are the least. Read the close-ups and take more where the car still looks
square:

| What it looks like | Number to change |
| --- | --- |
| a slab side with a sharp top edge | `shoulder_radius` 0.06 to 0.10; `tumble` roll-in 0.10 to 0.14 |
| the side drops straight to the sill | `tumble` tuck 0.15 to 0.20 |
| a nose or tail like the end of a crate | `plan_round` 0.14 to 0.22 and `end_bow` 0.04 to 0.07 |
| a hood or deck like a table top | `crown` 4 to 6 cm above `fender` |
| a roof like a lid | the `eave` 6 to 9 cm below the `roof_line` |
| a sharp ridge round an end face | `cap_crease` 0, `end_round` 0.08 to 0.12 |

A lamp, strip or badge on a nose or tail cannot be placed at the car's length:
the surface there is set back by the rounding and the bow, more towards the
corners. `vehicles.surface.face(body, x, z, tail)` answers where the end stands
at that point. A straight bar across an end follows it point by point.

A rounder body moves surfaces that other parts rest on. Three rules keep them
apart, each with a test:

- The body stands at least 2.2 cm outside the foot of the side glass. A larger
  `shoulder_radius` draws the body in: narrow `belt_half_width` or raise
  `fender`.
- The hood and deck stay below the foot of the windshield and the back window.
  After raising `crown`, raise the window's foot (and `Cabin.foot_z` and the A
  pillar's foot for its corners), or keep the crown low next to the glass.
- The end windows stand above the fenders at their corners, by the same means.

`Body.nose_rake` and `tail_rake` set the body back under a bumper below the
grille and the lamps, as `(z, setback)` pairs, and `Bumper.reach` says how far
the bar then stands past the end. Each end is closed by a level grid inside the
end section, so the section must not cross itself: the shoulder is held 35 mm
under the fender crest for the crest's lip. The
grid's rows on an end that is its own bumper are 5 mm within 60 mm of the top,
where a raked end curves fastest.

A car whose ends are its bumpers takes its rake from the traced outlines
(`vehicles.modernise.end_profile`): a hollow in the outline is bridged and the
corners between its points are rounded off. Its light bar and dark panels are
thin plates laid on the body (`vehicles.blades`).

A blade headlamp is an opening in the hood (`vehicles.blades.headlamp_opening`),
bounded by the hood's own lines: the foot of the pressed crease on the inner side and the
shut line on the outer (`vehicles.surface.hood_patch`). The skin inside is cut
away into a recess, which holds the projectors, and closed by a cover flush with
the metal, shaped from the same surface (`vehicles.modern.headlamp`). The
cover's front is amber and is the turn signal. The body needs a pressed hood
(`Body.hood_form`) for the lines to exist.

## 2d. Four doors, estates and trim

`cars/wagon79` uses all of these.

- `Doors.second` is a `RearDoor`: its outline on the side view (it usually
  curves round the rear arch), its hinge and its handle. It ships as
  `<car>.door.rear_left` and `rear_right`.
- `Cabin.pillars` are painted posts across the side window, each its front and
  back edge at the belt and again at the window's top, so a post can lean. The
  first window goes with the front door and the second with the rear door.
  Without pillars one window is split at the door's rear edge.
- `Spec.woodgrain` is a band by its top and bottom lines, framed in chrome,
  lifted over the wheel arches and carried across the tail.
- `Spec.mouldings` are chrome strips by their lines on the side view. Woodgrain
  and mouldings are parted at the doors' shut lines and swing with the doors.
- `Spec.rack` is a roof rack or a pair of roof rails, in `Rack.material`.
- `Spec.cladding` is moulded plastic: a flare `width` (0.09 m) across round
  each wheel opening, and between them a band from the body's foot to `top_z`.
  `vehicles.cladding` draws the outlines; both are parted at the doors' shut
  lines and swing with the doors.
- `Wheels.hubcap` is `'bowl'`, `'dish'`, `'wire'` (a wire wheel) or `'alloy'`
  (six cast spokes).
- `Spec.bright` is the material of the door handles, wiper arms, plate frames
  and lamp bezels; `Spec.mirror` is `'round'` or `'box'`; `Grille.surround` the
  material round the grille's opening.

An estate's back window reaches the tail, so it is held to no lid crown, and
the walls of its load space near the tail are not counted as a folded end.
- A window pillar is a solid `PILLAR_DEPTH` thick. The pillar at the shut line
  between two doors is one solid from the floor to the roof: the post the doors
  close against, sweeping in at the belt to the foot of the window.
- Each door has a top rail from its skin in to the foot of its window, which
  its glass and frame stand on.

## 2e. Vans: cab forward, sliding and barn doors, a load bay

`cars/cargovan75` (cab forward) and `cars/fullvan75` (a short sloped nose) use
all of these. Lengths are metres, `s` behind the nose
and `z` above the ground.

A cab-forward body has almost no bonnet. Draw `Body.crown` and `fender` as a
short snout up to the windshield's foot and level under the glass behind it, and
set `Body.hood_shut` and `trunk_shut` to None. The front wheels sit under the
cab, so set `Interior.wheel_boxes` to raise the floor over each wheel.

Doors:

- `Doors.outline` is any closed `(s, z)` outline for the front door, such as one
  that goes round a wheel arch. Without it the door's shape comes from `front`,
  `front_foot`, `rear`, `bottom_z` and `top_z`.
- `Doors.framed=True` makes a door that reaches above the belt: it takes the
  greenhouse's wall inside its outline, with its glass, and the doorway is cut
  to `top_z`.
- `Doors.slide` is a `SlidingDoor`: its `outline`, `handle_s` (the middle of its
  handle, which has the front door's height and shape), the `sides` it is on
  (`('right',)` by default), how far it runs back (`travel`, 0.8), how far it
  steps out first (`out`, 0.08) and the height of its track on the body behind
  it (`track_z`). `out` has to clear the body the door runs past, which the gate
  checks. The door hangs from a track at the head of its opening, one at the sill
  and, with `track_z`, one on the rear quarter, each with a roller arm
  (`<car>.door.slide_right.arm.top`, `sill`, `middle`) that moves with the door.
  Where the opening is cut short at its lower rear corner, the sill arm reaches
  ahead of the door so that its roller stays on the track.
- `Doors.barn` is a `BarnDoors`, two doors in the tail parted on the centre
  line: `half_width`, `bottom_z`, `top_z`, `corner` (0.06), `open_degrees`
  (100) and `handle_z` (1.1).

Every door has a shut line round its whole outline, `Doors.gap` wide, in the
greenhouse as in the body.

A hinged door that reaches below the cabin's floor, as a van's cab door does, or
forward into the cowl is 6 cm deep from the skin there. The rest of the solid
stays on the body, where it is the sill and the cowl's corner.

The nodes are `<car>.door.slide_right`, `barn_left` and `barn_right`.

The greenhouse:

- `Cabin.blind_back=True` makes the back window's surface a painted panel.
- `Cabin.back_plan` is a pair of superellipse exponents, for the header and the
  foot of that panel, that turn it round into the walls; 3 to 4 gives a corner
  like a van's. `back_corner` is then where the side stops being flat. The eave's
  rear end must not be lower than the back header, or the roof dips at its
  corners.
- `Cabin.snap_window=True` puts a wall column on every point of `side_window`,
  for a window with a square corner such as a cab door's.
- `Cabin.surround` and `drip` name the materials of the window beads and the
  drip rail (`chrome` by default).

`Spec.bay` is a `LoadBay`: `bulkhead_s`, `floor_z`, `end_s`, and how many
uprights (`ribs`) and roof bows (`bows`) stiffen it. It builds the bulkhead
behind the seats, a ribbed floor boxed over the wheels and the painted sides.
The interior's floor and trim stop at the bulkhead.

A body with no lid traces no `deck` contour line.

## 2e. Open cars and the folding top

`cars/roadster66` is the worked example. `Cabin.open_top` (an `OpenTop`) takes
the fixed roof, the pillars, the back window, the quarter glass and the roof
lining off a car. The cabin's lines are still drawn: they are the shape of the
raised top, and the windshield's lines place its frame.

- The windshield stands in a solid frame of its own, `OpenTop.frame_width`
  across the glass's plane (45 mm) and `frame_depth` through it (35 mm), in
  `frame_material` (chrome). The foot of the frame has to lie on the body, so
  the windshield's foot is drawn on the cowl (`Body.crown`).
- A padded roll of radius `coaming` (22 mm) runs from each door's rear edge back
  round the cockpit, and a carpeted bulkhead closes the space behind the seats.
- The door glass is `Cabin.side_window`, brought down to the belt at
  `Doors.rear`: it goes and comes with the door.
- `OpenTop.soft_top` (a `SoftTop`, or None for a car with no top) is the folding
  top: `window` its rear window, `folds` the layers of the stowed stack (4),
  `layer` their spacing (30 mm), `squash` the share of the arch a stowed layer
  keeps (0.2), `thickness` (12 mm), `material` (`canvas`) and `stow`, how far
  behind and below the back window's foot the lowered stack lies, `(aft, down)`
  in metres. With a `down`, a well for the stack is cut into the deck behind
  the padded roll. A painted lid, the shape of the deck it replaces, is part of
  the top's mesh: it is shut in the `half` and `raised` shapes and dropped under
  the well's floor with the top stowed. The well has to stay within the body's
  width. The raised top also has to pass over the seats' headrests;
  `Interior.back_height` (0.62 m) lowers them with the seat backs.

A lowered top lies behind the seat backs by at least 10 cm, which a headrest
takes, no more than 12 cm above the belt and clear of the driver's head.
`aft` puts it there; `down` sets it at the deck line.

The top is one mesh, `<car>.top`, resting stowed behind the seats, with two
shape keys: `half`, the layers standing over the stack, and `raised`, which
meets the windshield's header. `vehicles.softtop.weights(t)` gives their values
with the top `t` of the way up, and `vehicles.convertible.set_top(car, t)` poses
it in Blender. Its shapes are NumPy (`vehicles/softtop.py`), tested outside
Blender.

A cockpit is narrower than a closed cabin at the height of the seat backs.
`Interior.driver_x` sets how far each bucket seat is from the middle and
`Interior.bucket_width` how wide it is; the gate fails a seat that stands
through the side of the raised top. The crest of the fender has to stay outboard
of the cockpit (`Body.fender_x`), or the cut under the greenhouse takes the top
of it away beside the doors.

`Bumper.split` leaves a break of that half-width in the middle of each bar, for
quarter bumpers; the front plate then stands on the nose. The body below the
break is on show. The underside's dark paint covers the faces of an overhang
that look downward by more than 0.4 of their normal, so a valance lying near that
slope has a ragged edge: keep the tail's rake there gentler.

In `references/<car>/contours.json`, `roof`, `backlight` and `side window` are
traced on the raised-top picture, under a `top` entry of its own:

```json
"top": {"picture": "<car>.topup.png", "lines": {"roof": [], "backlight": [], "side window": []}}
```

The other lines are traced on the side view with the top down. `contours.jpg`
shows both pictures, and the gate writes `top.jpg`: the side, rear three-quarter
and front three-quarter views with the top down, half way and up.

## 2f. Tailgates and hatches

`cars/wagon79` is the worked example. `Doors.tailgate` is a `Tailgate`, a panel
of the tail hinged along the roof's rear edge that carries the back window.
Lengths are metres.

| Field | Default | What it sets |
| --- | --- | --- |
| `sill_z` | required | the height of the opening's foot |
| `half_width` | required | the opening's half-width below the belt |
| `jamb` | 0.05 | the least paint left on the body beside the gate above the belt, where the gate follows the back window's side edge |
| `head` | 0.02 | the roof left above the gate |
| `frame` | 0.05 | the paint round the gate's window |
| `corner` | 0.07 | the radius of the gate's and the window's corners |
| `depth` | 0.045 | how thick the gate is |
| `open_degrees` | 85 | how far it swings up |
| `handle_z` | 12 cm under the belt | the height of its handle |
| `floor_z` | 12 mm under the sill | the height of the load floor |

Set `sill_z` above the top of the rear bumper and `half_width` inside the tail
lamps: a lamp is part of the body, and the gate check fails one standing in the
opening. `Cabin.backlight` and `back_corner` draw the window as for any car, and
with `Cabin.blind_back` the gate is a painted panel with no window.

The gate is one node, `<car>.door.tailgate`, with its origin on the hinge line
and the doors' four levels of detail. Its manifest entry is a `hinge` about
`[1, 0, 0]`, the axis across the car, with a negative `open_degrees`. Plates,
badges, mouldings and woodgrain that lie on it go with it. A part of the car's
own fittings that belongs on it, such as a lock, sets `['group'] =
'door.tailgate'`.

Behind the seats the library builds the load area: a floor from the back of the
rear seats (`Interior.seats[-1]`) to the tail, boxed over the rear wheels, with
the boxes carried on beside the seat where the wheel openings reach that far
forward. The parcel shelf's speaker is left off. A car with a `LoadBay` keeps its
bay floor.

A tailgate needs a fixed roof. A car has barn doors or a tailgate, not both.

## 3. Fitting the three-quarter cameras

`tools/camfit.py` fits a pinhole camera to each three-quarter picture from
landmarks: wheel hubs, tyre contact points, headlamp and tail lamp centres.
Each landmark's place along and above the car comes from the side trace; its
distance from the centre line is one of a few named half-widths taken from the
spec (track, headlamps, tail lamps). The landmarks and the pixels they are at
in each view go in `references/<car>/landmarks.json`; the fit writes
`cameras.json`, which the renders use.

Keep the half-widths fixed. A wider car further away and a narrower one closer
project nearly alike in a three-quarter view, and solving the widths with the
cameras gives a 1.3 m headlamp half-width on the coupe. With the widths fixed
the coupe's two cameras fit to 7 px.

The `side` entry in `cameras.json` is an orthographic camera at the side
picture's scale: `ortho_scale` is the picture width times `mpp`, centred on
the picture's middle column.

## 4. The run

`python tools/check.py <car>` is the gate a car passes (`docs/FACTORY.md`); the
commands below are its parts.

```bash
blender -b --factory-startup -P tools/run.py -- coupe50 --render --export
python tools/sheet.py coupe50
```

`run.py` empties the factory scene, builds the car (`vehicles.build`), renders
each fitted camera, the side view, six standard views and the driver's view,
exports the glB with its levels, renders each level, and writes
`out/<car>/report.json`: the seconds each stage took, every boolean and the
solver it needed, and the triangles of every group at every level. On the
coupe: build 5 s, renders 10 s, export 10 s.

`sheet.py` writes three sheets to `out/<car>/`: `compare.jpg` (each reference
picture beside the render from its camera), `sheet.jpg` (the standard views and
the cockpit) and `levels.jpg` (the levels of detail side by side).

`tools/batch.py` runs several cars at once, one Blender each:
`python tools/batch.py --all --render --export`.

The studio in `vehicles.scene.studio()` (three area lights, a banded world,
Khronos PBR Neutral, Cycles) is part of the run. Renders made without it are
darker and flatter, and judging shapes from them misleads.

## 5. Sections against the generated mesh

```bash
blender -b --factory-startup -P tools/sections.py -- coupe50
python tools/sections.py coupe50
```

The first step cuts the built car and the generated mesh across the car at
eight stations and along it at three offsets (the centre line, the fender
crest, the roof's edge). The second draws `sections.png` and prints, for every
0.1 m of every section, how far the build's top surface stands above (+) or
below (-) the mesh's, in centimetres.

Read the numbers first. On the coupe they showed in one run what earlier rounds
of looking at renders had not: the roof's rear was 7 cm low on the centre line
at s 2.8, the fender crown climbed 6 cm towards the cowl where the mesh runs
level, and the hood's rear corners stood 4 to 6 cm high. The fix in each case
was a change to a traced line, and the next run put the centre line within
3 cm from hood to deck.

Differences confined to one section usually come from the mesh: a grille
recess, side glass the mesh lacks, a tail it rounds off. Differences that run
along several stations are the build's.

## 6. Interior, doors and wheels

Every car gets the same parts, sized by `Interior`, `Doors` and `Wheels` in its
spec. The occupants are adults, and `vehicles.headroom` gives the room they
need from the middle of a seat cushion to the lining or glass above them:
0.95 m in front and 0.87 m in the back. `Interior.floor_z` and `seat_height`
set how low a seat is, and `rear_drop` how much lower the back one is; a car
with a roof at 1.3 m needs a cushion well under the default 0.20 m above the
floor. `eye_height`, 0.78 m by default and no less than 0.72 m, is the
driver's eyes above the cushion, and `recline` how far the backs lean. A car
low by design declares its front head room in `Interior.low_roof`. A derived
car lowers its own seats to suit its roof, and moves the back seat forward where
that is not enough. The parts:

- floor pan, tunnel, toe board and firewall;
- bench or bucket seats;
- the dash, with a hooded cluster of emissive gauges, glovebox, clock, radio,
  knobs and heater levers;
- the steering wheel and column, its shroud and stalks, a column or floor
  shifter;
- the pedals, at the feet of the driver in `vehicles.driver.figure`;
- door cards with armrest, window crank and handle;
- the headliner, visors, dome lamp and parcel shelf.

Parts carry a `group` property: `interior`, `steering`, `door.left`,
`door.right` or `wheel.<axle>.<side>`. The groups become the exported nodes.
A side door hinges about its front edge or slides, a barn door hinges about
its outer edge and a tailgate about its top edge; each carries its glass and its
share of the trim. Front wheels sit
under a steering node.

`vehicles.driver` holds the seated figure that the `cutaway` draws and the
cabin is judged round. The wheel's hub is at `Interior.wheel_s` and `wheel_z`,
raised where the rim would come down on the figure's thighs. The dash's cap and
the sun visors follow the windshield back towards its sides
(`Greenhouse.glass_s`), and each door card is kept inside its door's skin. The
glass is thin walled: one sheet, which bends and mirrors nothing seen through
it, in the renders as in glTF.

Interior parts are sized from the cabin, so a change to the body can expose
them. The dash is clipped to the greenhouse's solid
(`vehicles.cabin.solid`) because a wrapped windshield's foot runs back at its
sides; without the clip it stood out through the cowl once the cowl was
lowered.

Every car also gets an undercarriage from `vehicles.chassis`, for a car on its
side or its roof: a flat belly pan, exhaust, muffler, tank, sump, drive shaft,
axles and rails, under 500 triangles in all. It is placed from the wheels, the
body's `bottom` line and `Interior.floor_z`, so a car sets nothing for it.
Where there is cabin floor above (`Interior.span`), the parts hang under
`Interior.floor_z`; ahead of it and behind it they follow the body's `bottom`
line, so that an end shows nothing under it but the exhaust. Nothing of the
interior may reach below the floor.

Seats are built by `vehicles.upholstery`: each cushion and back is one
contoured surface with a bolster down each side and sewn channels pressed into
it. `Interior.seat_style` is a front `bench` or two `bucket` seats,
`Interior.upholstery` is `vinyl` (the default), `cloth` or `leather`, and
`Interior.headrests` puts a headrest above each front seat, behind the middle
of the driver's head (off for cars older than headrests). `Interior.wheel_style` is `classic` (thin rim, horn ring),
`sport` (thick rim, three flat spokes) or `padded` (two broad spokes, wide
centre), chosen for the car's decade and kind: `classic` to 1966, `padded` from
1967, and `sport` in a sporting car of either time.

Each covering has a grain, a normal map `vehicles.grain` generates: pebbles for
leather, finer and shallower for vinyl, a weave for cloth. One repeat is 0.12 m
and every face in the seat material is projected onto it, so armrests and
headrests carry it too. The exported material keeps its colour as one factor
with the grain as `normalTexture`, so a game recolours a seat by changing the
factor.

## 7. Levels of detail and export

`vehicles.lod.export` writes one glB with a node for each group at each level:

- body and doors at four levels;
- the interior at three, then nothing;
- the steering wheel at two, then nothing;
- each instrument's needle at one, drawn at the two nearest distances;
- the wheels at four, held closer than the body so they stay round;
- a soft top at four, each built from a coarser grid rather than decimated, so
  that every level has the `half` and `raised` morph targets.

Each part is reduced on its own, to the fewest triangles that keep it within a
distance of the part as built (`vehicles.reduce`): Blender's edge collapse,
searched for the smallest share of the triangles at which both surfaces stay
within the tolerance and no face folds back. The reduced mesh takes its shading
normals from the full one. A tyre is not reduced by edge collapse, which drags
its whitewall across the black rubber: it is drawn with fewer segments round
(12 at the least) and only those points of its profile that hold its outline and
each change of material. A lathed part is marked for this with its `revolved`
property, the segments it was built with. `Spec.levels` gives each coarser level:

| level | tolerance | parts left out under | curve bevel and segments |
| --- | --- | --- | --- |
| 1 | 2.5 mm | 10 mm | 1, 3 |
| 2 | 14 mm | 30 mm | 0, 2 |
| 3 | 45 mm | 100 mm | 0, 1 |

A part is held closer than the level's tolerance where that would change its
shape (`vehicles.levels.held`): to a twentieth of its largest dimension, a tube
to its radius, never closer than 2 mm. Wheels are held to half the tolerance;
the interior and the steering wheel, seen through glass, to twice. A painted
part a metre or more across comes outside itself by no more than a quarter of
the tolerance, so that the nose does not rise through a grille's back. A part that is black all over (a seal, a slot, a lamp's surround) is
held to 65% of it, so that the paint beside it does not cover it.

`Spec.coverage` gives the share of the window's height the car covers where each
level takes over. The engine judges each node by its own size, so a node states
those figures scaled by its radius over the car's, and every node changes level
at the same distance. The coarser levels are `<node>.L1`, `.L2`, `.L3` in
Blender. `vehicles.glb.link_levels` makes them the node's `MSFT_lod`
alternatives, with `MSFT_screencoverage` in its extras, which is the form the
engine's glTF loader reads. The gauges glow only at level 0; coarser levels map
them to a plain dial material.

`vehicles.levels` holds how many levels each group has, where it stops being
drawn, and the most triangles a car may draw at each distance. A distance is a
share of the window's height (`Spec.coverage`):

| distance | the car covers | budget, triangles |
| --- | --- | --- |
| near | a quarter or more | 450,000 |
| middle | 8 to 25% | 90,000 |
| far | 2.5 to 8% | 25,000 |
| furthest | under 2.5% | 8,000 |

The gate exports each car and judges its levels against these, and against how
they look (`vehicles.fidelity`). The car and each coarser level, each with only
the groups drawn at its distance, are seen from nine directions by rays 2 cm
apart. A cell departs where the other picture has nothing within one cell that
is as near (one pixel of a 2160-line window at that distance), of the same
material and shaded within 45 degrees. Cells in patches at least two wide are
counted:

| level | most of the car's picture that may depart |
| --- | --- |
| 1 | 1.0% |
| 2 | 1.5% |
| 3 | 2.6% |

No single patch may be larger than 0.15 m2. No material showing 0.5 m2 or more
over the nine pictures may show over 25% more or less of itself than on the full
car, which finds a band a few cells wide that has spread over its neighbour. The
pictures `level1.png` to
`level3.png` show what a game draws at each distance.

The root node's `extras.vehicle` is the manifest a game drives the car with:
each wheel's node, steering node, position, radius and axes; how each door
moves; the steering wheel's node and axis; the driver's eye; length, wheelbase
and track. It also names the lamps and instruments:

Doors - each entry of `doors` has its `node` and a `motion`, and the file holds
no animations. `hinge` turns the node about `hinge_axis` through its origin, from
0 shut to `open_degrees` open, signed; the axis is upright (`[0, 1, 0]`) for a
side or barn door and across the car (`[1, 0, 0]`) for a tailgate. `slide` moves the node from where it
stands along `path`, offsets in metres taken in turn: out from the side, then
rearward. Offsets and axes are in glTF's axes (right +X, up +Y, rearward +Z).

Soft top - a convertible's manifest has `top`:
`{"node": "<car>.top", "material": "<car>.canvas", "targets": ["half", "raised"], "rest": "stowed"}`.
The node's mesh, and each of its `MSFT_lod` alternatives, has those two morph
targets and weights of zero, which is the top down. To stand the top `t` of the
way up, 0 stowed to 1 raised, set the weight of `half` to `1 - |2t - 1|` and of
`raised` to `max(2t - 1, 0)` on the node being drawn; moving `t` over a few
seconds raises or lowers it. In OpenGLContext that is
`PBRMesh.set_morph_weights([half, raised])` on each primitive of the node. The
`canvas` material is its fabric, to recolour; the rear window is glass. The
windows and doors are unaffected by the top.

Paint - `paint` names the materials to change to recolour or refinish the car:
`body`, which every painted part shares at every level of detail, and `roof` on
a two-tone car. A game changes the material's base colour, roughness, metalness
or clearcoat. Two cars of one model in a scene need a copy of the material each.
Woodgrain, chrome, glass and the interior are materials of their own.

Lamps - `lights` maps each lamp to `{material, color, strength}`. Every car has
`headlamp`, `tail`, `turn.front` and `turn.rear`, each `.left` and `.right`;
a car may add `reverse`. Each has a material of its own, exported unlit. A game
switches one on by setting that material's emissive colour to `color` at
`strength`, and off by setting it to black; it holds at every level of detail.

Instruments - `instruments` gives the material, its texture's name
(`instruments`) and size in pixels, and a list of dials. Each dial has a `kind`
(`speed`, `fuel`, `tach`, `temperature`), its `rect` in the texture as
`[x, y, width, height]` from the top left, and its `needle` node. To show a
value `v`, turn the needle node about `axis` by
`sweep_degrees * (v - low) / (high - low)`, with `[low, high]` as `range` in
`unit`. Speed is in km/h, 0 to 200; fuel and temperature run 0 to 1. A game may redraw the texture to
change the faces. The texture and needles are live at the finest level.

The coupe at levels 0 to 3 draws 309k, 40k, 13k and 6k triangles.

Every boolean is followed by `vehicles.solids.sharpen`, which marks the edges
that meet at a hard angle. Without it the smooth shading runs across a cut's
edge and draws saw teeth along it.

The `blender` tests (`tests/test_build.py`) build and export the coupe, and the
roadster for its soft top, and
check what a game relies on: every level smaller than the one before, every
carrier's alternatives out of the scene graph, the manifest's nodes present,
and the glow only at level 0. They also build every car and measure what only
the mesh shows: the outline of each window's edge, the line of the fender from
headlamp to tail, no gap in the side under the windows, and no cut applied
under the body's smoothing.

## 8. In the engine

The glB goes into the engine's showcase shots (oglc-city), which load it with
the `MSFT_lod` chains and draw it under the engine's own lighting. The
Blender renders and the engine shots differ in lighting, so shapes are judged
on the Blender sheets and materials and levels in the engine.

## What made it slow, and what replaced it

The coupe was first built in a live Blender driven one script at a time
through an editor connection, judged from screenshots, with the camera angles
and widths guessed. Each round took minutes, and most rounds moved one line by
eye. Changes since:

- The whole car is one headless run of 30 s, and several cars run at once.
- The cameras are fitted from landmarks, so the comparison renders line up
  with the pictures and a difference in them is a difference in the car.
- The sections print centimetres. A contour is corrected from a number.
- A car is numbers in its own package. The geometry code is shared, so a fix
  to the cowl or the greenhouse reaches every car.
- The pure parts (`profile`, `surface`, `greenhouse`, `glb`, `camfit`) are
  tested outside Blender in under a second.

## Lessons from the coupe

- A body lofted from sections has the shape of its section function. The
  windshield's foot followed the hood's shut line and the fender crest and ran
  in an S; the fix was a cowl, a span where the section is one arch
  (`Body.cowl`).
- Lines read off the side picture are outlines. Where a line is hidden behind
  another (the fender crest behind the hood at the cowl), the picture says
  nothing and the sections decide.
- A window cut out of a roof with a solid takes its edge from wherever the two
  surfaces cross, which wanders. Drawing the windows and spanning the roof
  between them gives the edge that was drawn.
- A modifier applied ahead of a subdivision surface cuts the control cage, and
  the subdivision draws the cut into spikes. The body's smoothing is applied
  before any boolean is.
- A surface lying exactly on another flickers between them in a render. Keep a
  centimetre between a window's foot and the body under it.
- Booleans want closed meshes. `apply_boolean` tries Blender's manifold solver
  and falls back to the exact one; the report lists which each needed.
- A solidify modifier on a doubly curved shell spikes. The headliner is the
  shell's copy moved inward along its normals.
- The end of a loft is closed by a level grid. A fill that runs diagonally, or
  rings shrunk toward the middle, carry the outline's notches into the panel
  and fold it.
- Parenting a part keeps the world transform only with
  `matrix_parent_inverse` set; otherwise every door-carried part moves by the
  hinge.
- Export node names must be free: a built object holding a node's name makes
  Blender rename the node, and the manifest names a node the file does not
  have.

## Smooth surfaces

Production cars are surfaced in NURBS (Class-A surfacing). Blender's NURBS
cannot trim or take booleans, and glTF has no NURBS, so here the lofts play
that part: every surface is a function of `s` and a section, sampled into a
mesh. Sampling each level from the functions, with fewer stations and section
points, would give coarse levels that keep their silhouette better than
decimation does. A CAD kernel such as OpenCASCADE would give true trimmed
surfaces, at the cost of a new dependency and a separate meshing step.
