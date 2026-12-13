# Looking at a built car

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
  reference's pattern and spacing. A closed nose has no grille, and the air slot
  under it matches the reference's.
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

