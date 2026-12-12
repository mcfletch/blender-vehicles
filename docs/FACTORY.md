# Building the library

How cars are made in numbers: who does what, what a car is held to, what the
first two cars got wrong and what catches it now, and what is still missing.

## Roles

A modelling agent takes one car (`.claude/agents/car-modeller.md`, following
`.claude/skills/build-car/SKILL.md`). It writes only `cars/<name>/` and
`references/<name>/`, so several run at once without touching each other.

A lead owns `vehicles/`, `tools/` and `tests/`: reviews each car's report and
pictures, and turns any fault seen twice into a check or a library part.

## The gate

`python tools/check.py <name>` builds the car, renders it, and fails it on:

- a required part that is missing (`vehicles/inventory.py`);
- a lamp that does not switch by itself, or no speed or fuel dial;
- a cockpit a body would not fit: seat backs not leaning back, the wheel not
  over the driver's lap or cutting the dash, a shallow footwell;
- a controlling line not traced, or more than 4 cm from the build
  (`vehicles/contours.py`);
- a surface fault: back window or header out of shape, a kink in the fender
  line, a hole under the windows, an end panel twisted or folded, a trim strip
  buried, bumpers standing off (`vehicles/checks.py`).

## Faults of the first two cars

Rear ends like a toy's - nothing said what a tail must carry, and each car's
fittings were written by hand. Plates, badges, exhaust and wipers are now
standard trim on every car (`Spec.trim`), the inventory fails a car without
them, and `closeups.jpg` shows the tail at a size where a bare panel is plain.

Contour faults found by the reviewer, one at a time - the lines that control
the shape were never listed, and renders were compared side by side by eye,
white roof on white paper. The lines are now a fixed list traced per car and
measured against a flat-colour render in which every part has its own edge.

Grilles and interiors like a toy's - they are built from round tubes, rounded
boxes and discs, in flat colours, and were only seen small. The close-ups show
them; nothing in the gate measures them yet.

## Not yet covered

In the order they are worth doing:

1. Four-door bodies. `Doors` cuts one door a side, so sedans, wagons with rear
   doors and cabs wait for a second pair.
2. Reference pictures. Each car needs a side view, and close-ups of its grille,
   tail and dash. The image generator that made the coupe's is on hold, so
   pictures have to be supplied.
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

## Limits of the checks

A traced line passes when some edge lies along it, which need not be the edge
it stands for. The surface checks were each written from a fault already seen
and find only those kinds. A car that passes the gate still needs its pictures
looked at.
