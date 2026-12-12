"""muscle68: a late-1960s two-door fastback, drawn in metres from typical dimensions of the type.

A long flat hood with a raised middle, a short deck under a fastback roof that
runs down to a lifted tail, hips standing out over the rear wheels, a
full-width grille carrying four headlamps, and blade bumpers. 4.78 m long on a
2.74 m wheelbase, 1.80 m wide, the roof at 1.325 m. Bucket seats, a floor
shifter and a clutch. The lamps, scoop and exhaust are built by
:mod:`cars.muscle68.fittings`.
"""
from __future__ import annotations

from vehicles.profile import arch
from vehicles.spec import Body, Bumper, Cabin, Doors, FrontFender, Grille, Interior, RearFender, Spec, Wheels

__all__ = ['HEADLAMPS', 'SPEC', 'TAIL_LAMPS']

LENGTH = 4.78

BODY = Body(
    length=LENGTH,
    # the hood's middle stands a little above the fenders, a raised panel down its length; the deck is level behind the fastback
    # and lifts at its trailing edge
    crown=[(0.0, 0.80), (0.03, 0.85), (0.10, 0.885), (0.4, 0.915), (1.0, 0.945), (1.6, 0.97), (1.9, 0.98), (3.6, 1.02), (3.9, 1.02),
           (4.3, 1.015), (4.6, 1.02), (4.72, 1.03), (4.76, 1.0), (4.78, 0.92)],
    # one crisp crest from the headlamps to the tail, rising over the hips
    fender=[(0.0, 0.82), (0.05, 0.87), (0.3, 0.895), (1.0, 0.925), (1.8, 0.95), (2.2, 0.955), (3.0, 0.965), (3.6, 0.99), (4.3, 1.01),
            (4.7, 1.02), (4.78, 0.95)],
    fender_x=[(0.0, 0.90), (1.0, 0.93), (LENGTH, 0.93)],
    hood=[(0.0, 0.80), (0.5, 0.84), (1.6, 0.86), (1.9, 0.88), (3.5, 0.80), (LENGTH, 0.80)],
    shelf_drop=[(0.0, 0.008), (LENGTH, 0.008)],
    shoulder=[(0.0, 0.76), (0.3, 0.82), (1.0, 0.85), (2.0, 0.875), (3.0, 0.885), (3.6, 0.90), (4.3, 0.92), (LENGTH, 0.89)],
    # low under the doors, rising at both ends to the valances
    bottom=[(0.0, 0.30), (0.15, 0.25), (0.6, 0.23), (1.5, 0.22), (3.0, 0.22), (3.9, 0.25), (4.5, 0.32), (LENGTH, 0.36)],
    half_width=[(0.0, 0.83), (0.15, 0.88), (0.6, 0.90), (1.5, 0.905), (2.3, 0.90), (2.9, 0.895), (3.5, 0.905), (4.2, 0.905),
                (4.6, 0.89), (LENGTH, 0.86)],
    # the hips: the body stands out below this line, which kicks up behind the door and runs level to the tail
    sweep=[(2.75, 0.30), (3.0, 0.55), (3.15, 0.74), (3.35, 0.84), (3.8, 0.87), (4.4, 0.88), (4.8, 0.86)],
    hood_shut=(0.04, 1.88),
    trunk_shut=3.70,
    fin_crest=(0.0, 0.5, 0.35),
    cowl=(1.55, 2.6, 0.15),
    tumble=(0.5, 0.06, 0.12),
    front_fender=FrontFender(depth=0.0, end=1.9),
    rear_fender=RearFender(depth=0.045, ramp_start=3.0, ramp_length=0.5, base=0.3, sweep_blend=0.06, floor_z=0.30, floor_blend=0.05,
                           start_blend=0.15),
)

WHEELS = Wheels(
    front_s=0.98, rear_s=3.72, axle_z=0.33, radius=0.335, track=0.76, width=0.25,
    front_arch=arch(0.98, 0.33, 0.41, 0.12), rear_arch=arch(3.72, 0.33, 0.41, 0.12),
    whitewall=None, hubcap='dish',
)

CABIN = Cabin(
    # the fastback: from the windshield's foot over a short crown and in one long fall to the deck
    roof_line=[(1.92, 0.975), (2.1, 1.07), (2.3, 1.17), (2.48, 1.255), (2.62, 1.30), (2.8, 1.32), (3.05, 1.325), (3.25, 1.31), (3.5, 1.25),
               (3.8, 1.16), (4.1, 1.07), (4.3, 1.02), (4.38, 0.99)],
    side_glass_top=[(2.62, 1.28), (2.9, 1.295), (3.15, 1.28), (3.38, 1.22), (3.55, 1.13), (3.66, 1.04), (3.70, 0.99)],
    windshield=((1.92, 0.975), (2.50, 1.26)),
    a_pillar=((2.02, 0.96), (2.60, 1.28)),
    drip_z=1.27,
    backlight_edge=((3.42, 1.26), (4.15, 1.05)),
    backlight_half_width=(0.62, 0.52),
    foot_z=0.955,
    half_width=0.80,
    vent_s=None,
    taper_from=3.2, taper=0.08, taper_length=0.6,
    skirt=0.12,
    a_pillar_radius=0.014,
)

SPEC = Spec(
    name='muscle68',
    prefix='muscle',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(front=2.08, front_foot=2.02, rear=3.20, bottom_z=0.27, top_z=1.29, hinge_s=2.06, hinge_z=0.60,
                handle=[(3.00, 0.895), (3.06, 0.90), (3.12, 0.895)], mirror_s=2.16, corner=0.04),
    interior=Interior(span=(2.0, 3.85), cut_top=0.90, half_width=0.80, seats=(2.78, 3.50), dash_s=2.20, dash_z=0.92, wheel_s=2.36,
                      wheel_z=0.86, floor_z=0.22, seat_height=0.12, eye_height=0.72, seat_style='bucket', shifter='floor', pedals=3,
                      wheel_radius=0.19, wheel_tilt=62.0,
                      gauges=((-0.11, 0.07), (0.11, 0.07), (0.0, 0.035)), gauge_colour=(0.85, 0.92, 1.0, 1.0)),
    bumper=Bumper(front_z=0.47, rear_z=0.50, wrap=(0.30, 4.50), bow=0.02, standoff=0.035, swell=0.0, corner_radius=0.06,
                  section=((0.0, -0.04), (0.03, -0.035), (0.045, -0.01), (0.045, 0.02), (0.03, 0.035), (0.0, 0.04), (-0.01, 0.02),
                           (-0.01, -0.02)),
                  overriders=(), brackets=(-0.6, -0.2, 0.2, 0.6)),
    grille=Grille(half_width=0.80, foot_z=0.53, top_z=0.78, end_z=0.78, round=10.0, proud=0.03, uprights=31,
                  bars=((-0.33, 0.005), (0.33, 0.005))),
    belt_z=0.955,
    colours={'paint': (0.04, 0.10, 0.32, 1), 'roof': (0.015, 0.015, 0.015, 1), 'seat': (0.03, 0.03, 0.03, 1),
             'piping': (0.05, 0.05, 0.05, 1), 'interior': (0.025, 0.025, 0.025, 1), 'headliner': (0.06, 0.06, 0.06, 1),
             'ivory': (0.03, 0.03, 0.03, 1)},
    # a vinyl top, grained and without the paint's clear coat
    finishes={'roof': {'rough': 0.65, 'coat': 0.0}},
)

#: The four headlamps in the grille: each lamp's half-width from the middle, the height of all four and their radius.
HEADLAMPS = ((0.42, 0.64), 0.655, 0.072)
#: The tail lamps across the tail panel: their inner and outer half-width, height of their middle and their height.
TAIL_LAMPS = (0.22, 0.78, 0.80, 0.10)
