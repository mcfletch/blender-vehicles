"""What a car is made of, as data: every length in metres, every position as ``(s, z)``.

``s`` runs along the car from the front of the body, increasing rearward;
``z`` is the height above the ground; ``x`` is across the car, positive to the
car's right. A :class:`Spec` is the whole drawing of one car. The builders in
the rest of the package read it and nothing else, so a new car is a new
:class:`Spec` and the few parts that are its own.

The fields with defaults are the shapes most cars share (blend widths, the
body side's roll, chrome sizes). The defaults are the coupe's.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from vehicles.profile import Point, Table

__all__ = [
    'BarnDoors', 'Body', 'Bumper', 'Cabin', 'Cladding', 'Doors', 'FrontFender', 'Grille', 'Interior', 'LevelOfDetail', 'LoadBay', 'OpenTop',
    'Rack', 'RearDoor', 'RearFender', 'Scoop', 'SlidingDoor', 'SoftTop', 'Spec', 'Tailgate', 'Trim', 'Wheels', 'Woodgrain',
]

RGBA = tuple[float, float, float, float]


@dataclass
class FrontFender:
    """How far the front fender stands out from the door line: full depth from the nose back to ``end``, above the shoulder line."""

    depth: float = 0.0
    end: float = 0.0
    end_blend: float = 0.0415
    start_blend: float = 0.083
    shoulder_drop: float = 0.0249       # how far below the shoulder line the fender's top edge runs
    shoulder_blend: float = 0.0332


@dataclass
class RearFender:
    """The rear fender, below the sweep line: shallow at the sweep's front, ``depth`` from ``ramp_start`` back."""

    depth: float = 0.0
    ramp_start: float = 0.0
    ramp_length: float = 0.7055
    base: float = 0.12                  # the share of ``depth`` at the sweep's front
    sweep_blend: float = 0.0581
    floor_z: float = 0.0                # the height the fender fades out below
    floor_blend: float = 0.0498
    start_blend: float = 0.1245


@dataclass
class HoodForm:
    """A pressed hood: a crease each side where its middle turns into the fall to the shut line, the creases closing towards
    the nose, and a raised centre ridge where ``ridge`` is over 0. Shares are of the hood's half-width. ``flat`` near 0 makes
    a flat middle and 0.35 or so a curved one with the creases pressed into it."""

    crease: float = 0.75                # where each crease runs at the windshield,
    crease_nose: float = 0.6            # and at the nose
    flat: float = 0.15                  # the share of the crown fallen by the crease
    drop: float = 0.016                 # the step pressed down outside each crease, metres
    ridge: float = 0.0                  # the ridge's half-width; under ``crease`` - 0.15
    step: float = 0.018                 # the ridge's height, metres, at most half the crown
    fender_edge: float = 0.6            # how sharp the top of each fender is beside the hood, 0 to 1
    end: float | None = None            # s the pressing runs back to; the hood's rear shut line when None
    fade: float = 0.25                  # metres over which the pressing dies out, up to ``end``


@dataclass
class Body:
    """The lower body: one lofted shell from nose to tail.

    Each table is read at stations along the car. ``crown`` is the centre line
    of the hood and the deck; ``fender`` the crest of each fender and
    ``fender_x`` its place across the car as a share of the half-width;
    ``hood`` the hood's (and the trunk lid's) half-width as a share of the
    body's; ``shelf_drop`` how far the shelf between hood and crest lies below
    the lower of the two; ``shoulder`` the crease along the side; ``bottom``
    the sill line; ``half_width`` the door line's half-width; ``sweep`` the
    line the rear fender stands out below. Across ``cowl``, where the
    windshield's foot crosses the body, the top runs in one arch from the crest
    to the crown, with no shut line or shelf for the glass's foot to follow.

    ``end_round`` is the radius the top and the floor roll over at the nose and
    the tail, and ``plan_round`` the radius of the corners seen from above; 0
    leaves an end square. ``cap_crease`` is how sharp the edge round each end
    face is, 0 to 1. ``hood_shut`` is None on a cab-forward body, which has no hood.
    ``end_bow`` curves each end seen from above, and
    ``shoulder_radius`` rolls the side over into the top. The defaults are a
    rounded car; :mod:`vehicles.roundness` holds a car to the least of each.

    ``hood_form`` presses creases and a ridge into the hood, ahead of the windshield.

    ``nose_rake`` and ``tail_rake`` set the lower body back under a bumper:
    ``(z, setback)`` pairs, ``z`` ascending, the setback fading to nothing
    ``rake_length`` in from the end.
    """

    length: float
    crown: Table
    fender: Table
    fender_x: Table
    hood: Table
    shelf_drop: Table
    shoulder: Table
    bottom: Table
    half_width: Table
    sweep: Table
    hood_shut: tuple[float, float] | None    # s of the hood's front and rear shut lines; None for a body with no hood
    trunk_shut: float | None         # s of the trunk lid's front shut line
    front_fender: FrontFender = field(default_factory=FrontFender)
    rear_fender: RearFender = field(default_factory=RearFender)
    fin_crest: tuple[float, float, float] = (0.0, 1.0, 0.0)   # s it sharpens from, over what length, crease weight
    cowl: tuple[float, float, float] | None = None       # s from, s to and blend of the span where the top is one arch
    panel_line: tuple[float, float] = (0.012, 0.02)          # the shut line's width and depth
    shut_blend: float = 0.0249
    tumble: tuple[float, float, float] = (0.45, 0.10, 0.15)   # fullest height share, roll-in at the top, tuck at the sill
    end_round: tuple[float, float] = (0.09, 0.09)        # roll of the top and floor at the nose and the tail
    plan_round: tuple[float, float] = (0.18, 0.16)       # corner radius seen from above, front and rear
    end_bow: tuple[float, float] = (0.06, 0.045)         # how far each end's middle stands proud of its corners
    shoulder_radius: float = 0.08                        # the roll from the side over into the top
    cap_crease: float = 0.0
    nose_edge: float = 0.0           # how sharp the top and corners of the nose's face are where the hood meets it, 0 to 1
    nose_rake: Sequence[Point] = ()      # (z, how far back the nose stands) under the bumper
    tail_rake: Sequence[Point] = ()
    rake_length: float = 0.3
    stations: int = 191
    nose_y: float | None = None      # Blender Y of the nose; half the length when None
    hood_form: HoodForm | None = None


@dataclass
class Wheels:
    """The wheels and their openings. ``front_arch`` and ``rear_arch`` are the openings' outlines on the side view."""

    front_s: float
    rear_s: float
    axle_z: float
    radius: float
    track: float                        # half the distance between the wheel centres across the car
    front_arch: Sequence[Point]
    rear_arch: Sequence[Point]
    width: float = 0.21
    whitewall: tuple[float, float] | None = (0.58, 0.84)   # the white band's inner and outer radius, as shares of ``radius``
    #: 'bowl': a domed chrome cap; 'dish': a flat dish with a trim ring and a cap; 'wire': a wire wheel; 'alloy': six cast spokes;
    #: 'aero': a flat alloy disc
    hubcap: str = 'bowl'
    rim: float = 0.56                   # the wheel's rim as a share of ``radius``; higher leaves a lower tyre wall
    wheelhouse_lift: float = 0.0166
    steer_degrees: float = 35.0


@dataclass
class SoftTop:
    """A folding fabric top (:mod:`vehicles.softtop`): raised it is the greenhouse's roof, back window and quarters; lowered it
    is folded in ``folds`` layers forward from the back window's foot, behind the seats."""

    window: tuple[float, float, float] = (0.55, 0.2, 0.8)   # the rear window: half-width share, and share up the back from, to
    folds: int = 4                      # layers of the stowed stack
    layer: float = 0.03                 # how far each layer lies above the one under it
    squash: float = 0.2                 # the share of the raised top's arch and drop a stowed layer keeps
    thickness: float = 0.012
    material: str = 'canvas'
    #: How far behind and below the back window's foot the lowered stack lies, ``(aft, down)``. With a ``down``, a well for it
    #: is cut into the deck, behind the cockpit's edge.
    stow: tuple[float, float] = (0.0, 0.0)


@dataclass
class OpenTop:
    """A car with no fixed roof: its windshield stands in a frame of its own, ``frame_width`` across the glass's plane and
    ``frame_depth`` through it, and a padded roll of radius ``coaming`` runs round the cockpit behind the doors. With a
    ``soft_top`` the car is a convertible."""

    soft_top: SoftTop | None = field(default_factory=SoftTop)
    frame_width: float = 0.045
    frame_depth: float = 0.035
    frame_material: str = 'chrome'
    coaming: float = 0.022


@dataclass
class Cabin:
    """The greenhouse, drawn from its windows (:mod:`vehicles.greenhouse`).

    Lines are ``(s, z)`` on the side view unless they say otherwise. The glass is
    drawn first: the windshield and the back window by their foot and header on
    the centre line, the side window by its top. The roof is one smooth surface
    from the headers and the ``eave``, its side edge, up to ``roof_line``. A
    header may lie below the roof line's end; over ``brow`` behind it the roof
    then turns down to meet the glass along the glass's own slope.

    With ``open_top`` the car has no roof, pillars or back window of its own:
    these lines then draw the windshield, the door glass and the soft top as it
    stands raised.
    """

    roof_line: Sequence[Point]          # the roof's middle, from the windshield's header to the back window's
    windshield: tuple[Point, Point]     # its foot and header on the centre line
    a_pillar: tuple[Point, Point]       # the windshield's side edge, from the belt to the eave's front end
    eave: Sequence[Point]               # the roof's side edge, from the A pillar's top to the back window's top corner
    side_window: Sequence[Point]        # the side window's top, from behind the A pillar down to the belt
    backlight: tuple[Point, Point]      # the back window's foot and header on the centre line
    back_corner: float                  # s of the back window's lower corner, on the belt
    foot_z: float                       # the belt: where the side windows stand
    belt_half_width: Table              # by s, the half-width along the belt
    eave_half_width: Table              # by s, and along the eave
    bulge: float = 0.022                # how far the side glass swells out between belt and eave
    crown: float = 3.0                  # how flat the roof is across: higher holds its height further out
    shoulder: float = 0.7               # how round the roof's edge is: lower rounds it more
    header_plan: float = 4.0            # how square the headers are seen from above
    foot_plan: float = 3.0              # and the windows' feet
    #: Superellipse exponents, (header, foot), that turn the back of the greenhouse round into its walls; None for a back
    #: window shaped by ``header_plan`` and ``foot_plan`` as the windshield is.
    back_plan: tuple[float, float] | None = None
    brow: float = 0.10                  # how far back from a header the roof curves down into its window
    pillar_gap: float = 0.022           # the A pillar's width, along the car
    rail: float = 0.022                 # the least paint between the side window and the eave
    skirt: float = 0.12                 # how far the greenhouse reaches down into the body below the belt
    vent_s: float | None = None      # the vent window's post; None for a car without vent windows
    gasket: dict[str, float] = field(default_factory=lambda: {'windshield': 0.018, 'backlight': 0.016})
    a_pillar_radius: float | None = 0.016
    roof: str = 'roof'                  # the material of the roof and pillars: 'roof' for a two-tone car, 'paint' for one colour
    blind_back: bool = False            # the end above the belt is a painted panel with no back window in it
    snap_window: bool = False           # put a wall column at each point of ``side_window``, so a squared-off window keeps its corners
    drip: str = 'chrome'                # the material of the drip rail along the roof's edge
    surround: str = 'chrome'            # the material of the bead round each window
    #: Painted posts across the side window, front to back, each ``((s, s), (s, s))``: its front and back edge at the belt, then
    #: at the window's top. With none, one window is split at the door's rear edge.
    pillars: Sequence[tuple[Point, Point]] = ()
    open_top: OpenTop | None = None


@dataclass
class RearDoor:
    """A second door each side: its opening's outline on the side view, ``(s, z)``, its hinge and its handle."""

    outline: Sequence[Point]
    hinge_s: float
    handle: Sequence[Point]


@dataclass
class Woodgrain:
    """A band of woodgrain along each side and across the tail, framed in chrome: its top and bottom edges on the side view."""

    top: Sequence[Point]
    bottom: Sequence[Point]
    tail: bool = True


@dataclass
class Rack:
    """A roof rack: two rails from ``front`` to ``back`` (s) at ``half_width`` either side, and crossbars at each of ``bars``."""

    front: float
    back: float
    half_width: float
    bars: Sequence[float] = ()
    height: float = 0.07
    material: str = 'chrome'


@dataclass
class Cladding:
    """Plastic cladding (:mod:`vehicles.cladding`): a flare ``width`` across round each wheel opening, and along each side
    between them a band from the body's foot up to ``top_z``."""

    top_z: float
    width: float = 0.09
    material: str = 'trim'


@dataclass
class SlidingDoor:
    """A door that steps ``out`` from the side and runs ``travel`` metres rearward along it: its opening's outline on the side view,
    ``(s, z)``, where its handle is, and the side or sides of the car that have one. ``track_z`` is the height of the track
    it runs in along the body behind it; None for no track to be seen."""

    outline: Sequence[Point]
    handle_s: float                     # the middle of its handle, which is level with and like the front door's
    sides: Sequence[str] = ('right',)
    travel: float = 0.8
    out: float = 0.08
    track_z: float | None = None


@dataclass
class BarnDoors:
    """A pair of doors in the tail, each hinged at its outer edge, parting at the middle: the opening is ``half_width`` either side,
    from ``bottom_z`` to ``top_z``, its corners rounded by ``corner``."""

    half_width: float
    bottom_z: float
    top_z: float
    corner: float = 0.06
    open_degrees: float = 100.0
    handle_z: float = 1.1


@dataclass
class Tailgate:
    """A hatch or tailgate in the tail, hinged at the roof's rear edge: its opening starts at ``sill_z`` and reaches ``half_width``
    either side below the belt. Above the belt it follows the sides of the back window, ``jamb`` of paint left on the body beside
    it and ``head`` of roof above, and carries that window with ``frame`` of paint round it (none on a blind back). ``corner``
    rounds it, ``depth`` is how thick it is, and ``open_degrees`` how far it swings up.

    Behind the opening is the load area: a floor at ``floor_z`` (just under the sill when None) from the rear seats to the tail,
    boxed over the wheels."""

    sill_z: float
    half_width: float
    jamb: float = 0.05
    head: float = 0.02
    frame: float = 0.05
    corner: float = 0.07
    depth: float = 0.045
    open_degrees: float = 85.0
    handle_z: float | None = None       # None: 12 cm under the belt
    floor_z: float | None = None


@dataclass
class Doors:
    """The doors on the side view: the opening's front edge at the belt (``front``) and at the sill (``front_foot``), its rear edge,
    foot and top, and the corner radius.

    ``outline``, ``(s, z)``, replaces the shape those make for a door of another, such as one that follows a wheel arch. A
    ``framed`` door reaches above the belt and takes the greenhouse's wall inside its outline with it: ``top_z`` is then the top
    of the frame round its window."""

    front: float
    front_foot: float
    rear: float
    bottom_z: float
    top_z: float
    hinge_s: float
    hinge_z: float
    handle: Sequence[Point]
    mirror_s: float
    corner: float = 0.0747
    gap: float = 0.00415
    open_degrees: float = 65.0
    second: RearDoor | None = None       # the rear doors of a four-door car
    outline: Sequence[Point] | None = None
    framed: bool = False
    slide: SlidingDoor | None = None
    barn: BarnDoors | None = None
    tailgate: Tailgate | None = None
    handle_style: str = 'bar'           # 'bar', a chrome pull; or 'flush', a painted plate level with the skin


@dataclass
class Interior:
    """The cabin's inside. ``span`` is the s range the cabin is hollowed over; ``seats`` the s of each row's hip point."""

    span: tuple[float, float]
    cut_top: float
    half_width: float
    seats: Sequence[float]
    dash_s: float
    dash_z: float
    wheel_s: float
    wheel_z: float
    floor_z: float = 0.32
    seat_height: float = 0.20           # the front cushion's base above the floor
    rear_drop: float = 0.0              # how far the back seat's cushion lies below the front's
    #: Head room over the front seats that a car low by design has, metres; None for an adult's (``vehicles.headroom.LEAST``).
    low_roof: float | None = None
    eye_height: float = 0.78            # the driver's eyes above the front cushion's top
    driver_x: float = -0.38             # left-hand drive
    dash: str = 'paint'                 # the material of the dash and its glovebox
    seat_style: str = field(kw_only=True)           # 'bench' or 'bucket' in front; the rear is a bench
    bucket_width: float = 0.50          # across one bucket seat
    back_height: float = 0.62           # a front seat back from its foot to its top, under the headrest
    shifter: str = field(kw_only=True)             # 'column' or 'floor'
    pedals: int = field(kw_only=True)                     # 2 for an automatic, 3 with a clutch
    wheel_radius: float = 0.20
    wheel_style: str = field(kw_only=True)        # 'classic' (to 1966), 'sport' or 'padded' (1967 on)
    wheel_tilt: float = 60.0            # degrees the wheel's plane stands from flat; the column's below the horizontal is 90 less
    recline: float = 20.0               # degrees the seat backs lean rearward from upright
    #: 'dials': chrome-bezelled instruments under a hood, a radio and knobs; 'screens': a flat screen behind the wheel showing
    #: the same instruments and a second one in the middle of the dash.
    dash_style: str = 'dials'
    window_cranks: bool = True          # a crank on each door card
    #: The floor rises in a box over each wheel that stands into the cabin, as a van's does.
    wheel_boxes: bool = False
    headrests: bool = field(kw_only=True)              # on the front seats
    upholstery: str = field(kw_only=True)           # the seats' surface: 'vinyl', 'cloth' or 'leather'
    #: Each dial's x offset from the column, radius and kind (``vehicles.dials.KINDS``). Speed and fuel are required.
    gauges: Sequence[tuple[float, float, str]] = ((0.0, 0.075, 'speed'), (0.14, 0.04, 'fuel'))
    gauge_colour: RGBA = (0.62, 1.0, 0.78, 1.0)

    def chest(self) -> float:
        """``s`` of the front of the driver's chest: ahead of the reclined back by the depth of a body."""
        return self.seats[0] + 0.175 + 0.4 * math.sin(math.radians(self.recline)) - 0.22

    def eye(self) -> tuple[float, float, float]:
        """The driver's eyes, ``(x, s, z)``: over the front seat's hip point, ``eye_height`` above the cushion's top."""
        back = 0.05 + 0.4 * math.sin(math.radians(self.recline))      # the head rests where the reclined back puts it
        return self.driver_x, self.seats[0] + back, self.floor_z + self.seat_height + 0.08 + self.eye_height

    def head(self) -> tuple[float, float, float]:
        """The middle of the driver's head, ``(x, s, z)``: behind and a little under the eyes."""
        x, s, z = self.eye()
        return x, s + 0.0725, z - 0.02


@dataclass
class Bumper:
    """A chrome bar of a rounded section standing ``standoff`` clear of each end, wrapping round the corners."""

    front_z: float
    rear_z: float
    wrap: tuple[float, float]           # s where each bar ends along the sides, front and rear
    bow: float = 0.035
    standoff: float = 0.05
    swell: float = 0.35
    corner_radius: float = 0.07
    section: Sequence[Point] = ((0.0, -0.07), (0.045, -0.062), (0.07, -0.03), (0.078, 0.01), (0.065, 0.05), (0.03, 0.075),
                                (0.0, 0.08), (-0.015, 0.04), (-0.015, -0.04))
    overriders: Sequence[float] = (-0.44, 0.44)
    overrider_radius: float = 0.058
    brackets: Sequence[float] = (-0.55, -0.2, 0.2, 0.55)
    material: str = 'chrome'
    #: The ends of the body are the bumpers, painted: no bar is built, and ``front_z`` and ``rear_z`` still say where one
    #: would stand, for the plates and lamps.
    integral: bool = False
    reach: float | None = None       # how far the bar's face stands past the end at its middle; ``standoff`` sets it when None
    split: float = 0.0                  # half the width of a break in the middle of each bar, leaving two quarter bumpers
    measure_z: float | None = None   # the height the body's width is read at for the wrap; the bar's own when None


@dataclass
class Trim:
    """What every car wears: number plates, badges, exhaust and wipers. Heights left at None are taken from the bumpers and the
    floor of the body."""

    plate_z: float | None = None            # the rear number plate's middle
    front_plate_z: float | None = None
    badge_z: float | None = None            # on the nose
    rear_badge_z: float | None = None
    exhaust_x: Sequence[float] = (0.45,)    # a pipe at each, positive to the right; () for none
    exhaust_z: float | None = None
    exhaust_radius: float = 0.036
    wipers: bool = True
    badges: bool = True                 # a plain disc on the nose and another on the tail
    plate_x: float = 0.0                    # the rear number plate's middle across the car,
    rear_badge_x: float = 0.0               # and the rear badge's


@dataclass
class Grille:
    """The grille opening: straight along its foot, arched across its top, with rounded corners, standing ``proud`` of the nose."""

    half_width: float
    foot_z: float
    top_z: float                        # at the middle
    end_z: float                        # at the ends
    round: float = 5.0
    proud: float = 0.06
    uprights: int = 15
    bars: Sequence[tuple[float, float]] = ((-0.5, 0.008), (0.0, 0.015), (0.5, 0.008))   # (height share, radius) of each bar
    recess: float = 0.0                 # how deep a mouth is cut into the nose for it; 0 hangs it on the nose
    peak: float = 0.0                   # the half-width in metres of a raised middle of its top, to meet a hood's ridge,
    peak_rise: float = 0.0              # and how far it rises
    finish: str = 'chrome'              # the material of the uprights and bars
    surround: str = 'chrome'            # and of the collar and the bead round the opening


@dataclass
class Scoop:
    """A scoop on the hood: its mouth at ``front_s`` and its tail at ``back_s``, ``half_width`` and ``height`` at the mouth."""

    front_s: float
    back_s: float
    half_width: float
    height: float
    narrowing: float = 0.25             # the share of the width lost by the tail


@dataclass
class LevelOfDetail:
    """One coarser level: how close each part is held to the part as built.

    Each part is reduced to the fewest triangles whose surface stays within
    ``tolerance`` metres of the built one; parts whose largest dimension is under
    ``drop`` metres are left out; curves are drawn with ``bevel`` segments round
    and ``along`` a span where that holds the tolerance.
    """

    tolerance: float
    drop: float
    bevel: int
    along: int


@dataclass
class LoadBay:
    """A van's blind load bay: a bulkhead at ``bulkhead_s`` behind the seats, and from it to ``end_s`` a flat load floor at
    ``floor_z``, painted sides with ``ribs`` stiffeners a side, and ``bows`` across the roof. The floor rises over the wheels
    where :attr:`Interior.wheel_boxes` asks."""

    bulkhead_s: float
    floor_z: float
    end_s: float
    ribs: int = 4
    bows: int = 4


@dataclass
class Spec:
    """One car."""

    name: str
    prefix: str
    body: Body
    wheels: Wheels
    cabin: Cabin
    doors: Doors
    interior: Interior
    bumper: Bumper
    grille: Grille | None
    belt_z: float
    trim: Trim = field(default_factory=Trim)
    woodgrain: Woodgrain | None = None
    #: Chrome strips along each side, each a line on the side view, parted at the doors' shut lines.
    mouldings: Sequence[Sequence[Point]] = ()
    rack: Rack | None = None
    cladding: Cladding | None = None
    #: The material of the bright work: door handles, wiper arms, plate frames and lamp bezels.
    bright: str = 'chrome'
    mirror: str = 'round'               # the door mirrors: 'round' on a stalk, 'box' housings, or 'pod', streamlined ones
    bay: LoadBay | None = None
    #: Ribs pressed into each side and painted with it, each a line on the side view, parted at the doors' shut lines.
    swages: Sequence[Sequence[Point]] = ()
    colours: dict[str, RGBA] = field(default_factory=dict)
    #: How far behind the reference side picture's ``nose_px`` the body's own nose is, where a trace is measured from a bumper.
    trace_offset: float = 0.0
    #: Required parts this car's design has none of, by label (:mod:`vehicles.inventory`), each with the reason.
    waived: dict[str, str] = field(default_factory=dict)
    #: Other settings of a material by name, replacing the defaults': ``rough``, ``coat``, ``metal``.
    finishes: dict[str, dict[str, float]] = field(default_factory=dict)
    #: The coarser levels, in decreasing detail, and the share of the window's height each level is drawn from, finest first.
    levels: Sequence[LevelOfDetail] = (LevelOfDetail(0.0025, 0.01, 1, 3), LevelOfDetail(0.014, 0.03, 0, 2),
                                       LevelOfDetail(0.045, 0.1, 0, 1))
    coverage: Sequence[float] = (0.25, 0.08, 0.025, 0.0)

    @property
    def nose_y(self) -> float:
        """Blender Y of the nose: the car's nose points to +Y and its middle is at the origin."""
        return self.body.nose_y if self.body.nose_y is not None else self.body.length / 2

    def y(self, s: float) -> float:
        """Blender Y of ``s``."""
        return self.nose_y - s
