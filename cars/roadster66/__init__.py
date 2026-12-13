"""roadster66: a 1960s two-seat open sports car, traced from its reference views (``references/roadster66``).

The hallmarks of the type and decade, which the references were held to:

* a long bonnet ahead of a cockpit set well back, and a short, rounded, falling tail;
* low: a waist-high body with a short, raked windshield in a slim chrome frame that stands alone, and no pillars or roof;
* two seats and one door a side, the door glass with nothing above it; a fabric top that folds away behind the seats;
* chrome wire wheels on narrow blackwall tyres;
* round headlamps in the fronts of the wings, a small oval mouth for a grille between them, and slim chrome quarter bumpers;
* small round lamps at the tail, and a vented panel behind each front wheel.

Every position here was read off the left-side view with the top down, ``roadster66.view1.png``, in its pixels, and the raised top
off ``roadster66.topup.png``, which has the same framing: 3.8 mm a pixel, the nose at column 55 and the ground at row 746.
"""
from __future__ import annotations

from vehicles.profile import Picture
from vehicles.spec import (
    Body,
    Bumper,
    Cabin,
    Doors,
    FrontFender,
    Grille,
    HoodForm,
    Interior,
    OpenTop,
    RearFender,
    SoftTop,
    Spec,
    Trim,
    Wheels,
)

__all__ = ['PICTURE', 'SPEC', 'TAIL_LAMPS', 'VENT']

PICTURE = P = Picture(mpp=0.0038, nose_px=55, ground_py=746)

BODY = Body(
    length=P.m(979 - 55),
    nose_y=P.m(510 - 55),
    # the centre line: up round the nose, the long bonnet rising to the cowl, and behind the cockpit the lid falling to the tail
    crown=P.line([(55, 590), (60, 562), (75, 540), (100, 525), (143, 505), (200, 489), (250, 480), (300, 474), (367, 468), (400, 466),
                  (440, 464), (520, 478), (700, 485), (760, 484), (802, 478), (845, 485), (895, 501), (935, 518), (952, 527),
                  (972, 535), (979, 540)]),
    # the wing crests: high and round over the front wheels, dipping along the doors and swelling over the rear wheels
    fender=P.line([(55, 572), (65, 555), (80, 538), (100, 522), (167, 501), (233, 494), (333, 491), (433, 492), (493, 497), (600, 491),
                   (700, 493), (745, 496), (795, 497), (845, 505), (895, 519), (945, 534), (975, 540), (979, 544)]),
    fender_x=P.table([(55, 0.80), (200, 0.84), (330, 0.90), (440, 0.97), (700, 0.97), (810, 0.92), (900, 0.86), (979, 0.84)]),
    hood=P.table([(55, 0.32), (100, 0.42), (200, 0.56), (330, 0.66), (440, 0.74), (700, 0.62), (800, 0.64), (979, 0.55)]),
    shelf_drop=P.table([(55, 0.012), (440, 0.012), (800, 0.018), (979, 0.02)]),
    shoulder=P.line([(55, 585), (70, 562), (100, 545), (170, 518), (300, 502), (493, 501), (700, 503), (800, 512), (900, 535),
                     (945, 550), (966, 561), (979, 580)]),
    bottom=P.line([(55, 640), (80, 655), (110, 664), (150, 672), (300, 690), (500, 690), (690, 681), (880, 666), (945, 655),
                   (979, 648)]),
    half_width=P.table([(55, 0.54), (70, 0.64), (100, 0.73), (170, 0.79), (217, 0.80), (300, 0.775), (420, 0.755), (600, 0.765),
                        (720, 0.79), (806, 0.82), (870, 0.80), (920, 0.75), (950, 0.69), (979, 0.58)]),
    # the rear wing's crease, from the foot of the door's rear edge up over the wheel and down to the tail
    sweep=P.line([(640, 670), (690, 590), (730, 540), (806, 515), (880, 530), (945, 565), (979, 590)]),
    hood_form=HoodForm(flat=0.35, crease=0.72, crease_nose=0.55, fender_edge=0.0),     # the lines pressed into its curve
    hood_shut=(P.s(90), P.s(412)),
    trunk_shut=P.s(825),
    cowl=(P.s(405), P.s(520), P.m(40)),
    end_round=(0.10, 0.06), plan_round=(0.18, 0.17), end_bow=(0.07, 0.05), shoulder_radius=0.09,
    tumble=(0.55, 0.05, 0.17),
    nose_rake=((P.z(660), 0.07), (P.z(610), 0.0)), tail_rake=((P.z(660), 0.045), (P.z(615), 0.0)), rake_length=0.28,
    front_fender=FrontFender(depth=0.02, end=P.s(350), end_blend=P.m(120), start_blend=P.m(30), shoulder_drop=P.m(6),
                             shoulder_blend=P.m(10)),
    rear_fender=RearFender(depth=0.035, ramp_start=P.s(700), ramp_length=P.m(100), base=0.2, sweep_blend=P.m(16), floor_z=P.z(668),
                           floor_blend=P.m(14), start_blend=P.m(40)),
)

WHEELS = Wheels(
    front_s=P.s(217), rear_s=P.s(806), axle_z=P.z(653), radius=0.353, track=0.665, width=0.19, whitewall=None, hubcap='wire',
    wheelhouse_lift=P.m(4),
    front_arch=P.line([(119, 700), (120, 660), (125, 615), (140, 581), (167, 553), (200, 546), (233, 547), (268, 558), (293, 580),
                       (313, 613), (323, 648), (330, 700)]),
    rear_arch=P.line([(708, 700), (709, 673), (712, 633), (725, 593), (752, 561), (785, 546), (820, 546), (855, 560), (885, 587),
                      (900, 621), (908, 655), (910, 700)]),
)

CABIN = Cabin(
    # the raised top, from the windshield's header over a low crown to the back window's
    roof_line=P.line([(508, 400), (534, 391), (575, 392), (625, 400), (685, 411), (708, 424)]),
    windshield=(P.point(442, 463), P.point(508, 400)),
    a_pillar=(P.point(497, 498), P.point(543, 412)),
    eave=P.line([(543, 412), (570, 408), (625, 415), (670, 424), (700, 441)]),
    # the door glass, which ends at the door's rear edge; behind it the top comes down to the body
    side_window=P.line([(550, 422), (590, 426), (640, 434), (670, 447), (688, 466), (694, 500)]),
    backlight=(P.point(808, 473), P.point(708, 424)),
    back_corner=P.s(755),
    foot_z=P.z(498),
    belt_half_width=P.table([(497, 0.62), (560, 0.635), (700, 0.625), (760, 0.56), (808, 0.50)]),
    eave_half_width=P.table([(543, 0.545), (640, 0.545), (700, 0.50)]),
    skirt=P.m(30),
    bulge=0.025,
    pillar_gap=P.m(5), rail=P.m(5),
    roof='paint',
    open_top=OpenTop(soft_top=SoftTop(window=(0.6, 0.25, 0.78), layer=0.02, squash=0.3, stow=(0.31, 0.11)),
                     frame_width=0.045, frame_depth=0.035),
)

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=3.60, wheelbase=2.24, height=1.33)

SPEC = Spec(
    name='roadster66',
    prefix='roadster',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(front=P.s(474), front_foot=P.s(477), rear=P.s(697), bottom_z=P.z(648), top_z=P.z(478), corner=P.m(24), gap=P.m(1),
                hinge_s=P.s(480), hinge_z=P.z(580), handle=P.line([(650, 533), (672, 531), (692, 532)]), mirror_s=P.s(507)),
    interior=Interior(headrests=True,
                      upholstery='leather', wheel_style='sport',
                      span=(P.s(518) - 0.43, P.s(785)), cut_top=0.90, half_width=0.63, seats=(P.s(624) - 0.05,), dash_s=P.s(518) - 0.05,
                      dash_z=P.z(495), wheel_s=P.s(624) - 0.238, wheel_z=P.z(524), floor_z=0.25, seat_height=0.065,
                      eye_height=0.72, low_roof=0.93,     # a low two-seater
                      seat_style='bucket', driver_x=-0.33, bucket_width=0.44, back_height=0.50,
                      shifter='floor', pedals=3, wheel_radius=0.175, recline=18.0,
                      gauges=((-0.075, 0.062, 'speed'), (0.075, 0.062, 'tach'), (0.18, 0.033, 'fuel'), (-0.18, 0.033, 'temperature')),
                      gauge_colour=(1.0, 0.93, 0.75, 1.0)),
    bumper=Bumper(front_z=P.z(633), rear_z=P.z(628), wrap=(P.s(104), P.s(932)), bow=0.06, swell=0.0, corner_radius=0.11,
                  section=((0.0, -0.035), (0.028, -0.03), (0.042, -0.012), (0.045, 0.008), (0.036, 0.028), (0.016, 0.038),
                           (0.0, 0.04), (-0.012, 0.02), (-0.012, -0.022)),
                  overriders=(), brackets=(-0.45, 0.45), reach=0.075, split=0.36),
    grille=Grille(half_width=0.34, foot_z=P.z(652), top_z=P.z(590), end_z=P.z(597), round=2.4, uprights=17, recess=0.10,
                  proud=0.04, bars=((-0.55, 0.005), (0.0, 0.009), (0.55, 0.005))),
    belt_z=P.z(498),
    trim=Trim(plate_z=P.z(590), front_plate_z=P.z(668), badge_z=P.z(565), rear_badge_z=P.z(545), exhaust_x=(-0.42,),
              exhaust_radius=0.03),
    colours={
        'paint': (0.13, 0.002, 0.006, 1), 'interior': (0.19, 0.085, 0.03, 1), 'seat': (0.42, 0.22, 0.085, 1),
        'piping': (0.55, 0.33, 0.15, 1), 'carpet': (0.03, 0.018, 0.012, 1), 'ivory': (0.22, 0.09, 0.025, 1),
        'headliner': (0.30, 0.19, 0.09, 1), 'canvas': (0.40, 0.25, 0.11, 1),
    },
)

#: What the checks hold this car to beyond every car's.
BUMPER_REACH = (0.02, 0.09)

#: Each tail lamp stack: its half-width, the red lamp's and the amber turn lamp's heights and their radius.
TAIL_LAMPS = (0.60, P.z(553), P.z(590), 0.048)
#: The vented panel behind each front wheel, ``(s, z)``: its top-front, top-back, bottom-back and bottom-front corners.
VENT = P.line([(336, 540), (415, 539), (416, 580), (354, 580)])
