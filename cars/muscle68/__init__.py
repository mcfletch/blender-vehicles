"""muscle68: a late-1960s two-door fastback, drawn in metres from typical dimensions of the type.

A long hood with a scoop, a steep windshield, a fastback roof that runs down to
a deck lifting into a lip, a waist at the doors and hips over the rear wheels, a
grille recessed in the nose with four headlamps, and rounded bumpers. 4.78 m
long on a 2.74 m wheelbase, 1.86 m wide, the roof at 1.35 m. Bucket seats, a
floor shifter and a clutch. The lamps, scoop, tail and exhaust are built by
:mod:`cars.muscle68.fittings`.
"""
from __future__ import annotations

from vehicles.profile import arch
from vehicles.spec import Body, Bumper, Cabin, Doors, FrontFender, Grille, HoodForm, Interior, RearFender, Scoop, Spec, Trim, Wheels

#: Why the gate compares this car with nothing.
NO_REFERENCE = 'drawn from typical dimensions; no pictures of it exist'

__all__ = ['HEADLAMPS', 'SCOOP', 'SPEC', 'TAIL_PANEL']

LENGTH = 4.78

BODY = Body(
    length=LENGTH,
    # the hood's middle stands a little above the fenders; the deck lifts into a lip at its trailing edge
    crown=[(0.0, 0.865), (0.10, 0.925), (0.4, 0.975), (1.0, 1.015), (1.6, 1.035), (2.05, 1.025), (3.6, 1.035), (3.9, 1.06),
           (4.3, 1.07), (4.55, 1.065), (4.70, 1.05), (4.78, 1.01)],
    # a crest from the headlamps to the tail, dipping at the door and rising over the hips
    fender=[(0.0, 0.875), (0.10, 0.91), (0.4, 0.93), (1.0, 0.945), (1.8, 0.975), (2.5, 1.012), (3.0, 1.022), (3.6, 1.028), (4.1, 1.025),
            (4.55, 1.02), (4.70, 1.015), (4.78, 0.98)],
    fender_x=[(0.0, 0.88), (1.0, 0.90), (2.5, 0.92), (3.6, 0.89), (LENGTH, 0.90)],
    hood=[(0.0, 0.78), (0.5, 0.80), (1.6, 0.82), (2.05, 0.86), (3.5, 0.76), (LENGTH, 0.78)],
    shelf_drop=[(0.0, 0.004), (LENGTH, 0.004)],
    shoulder=[(0.0, 0.76), (0.3, 0.81), (1.0, 0.83), (2.3, 0.84), (3.0, 0.855), (3.6, 0.89), (4.3, 0.91), (LENGTH, 0.93)],
    # low under the doors, rising at both ends to the valances
    bottom=[(0.0, 0.31), (0.15, 0.26), (0.6, 0.23), (1.5, 0.22), (3.0, 0.22), (3.9, 0.25), (4.5, 0.32), (LENGTH, 0.37)],
    # waisted at the doors and widest over the rear wheels
    half_width=[(0.0, 0.87), (0.3, 0.905), (1.0, 0.92), (1.8, 0.895), (2.6, 0.878), (3.2, 0.897), (3.7, 0.93), (4.3, 0.915),
                (LENGTH, 0.88)],
    # the hips: the body swells out below this line, which kicks up behind the door and runs to the tail
    sweep=[(2.65, 0.30), (2.95, 0.55), (3.15, 0.75), (3.4, 0.86), (3.8, 0.89), (4.4, 0.88), (4.8, 0.85)],
    hood_shut=(0.16, 2.0),
    trunk_shut=3.75,
    panel_line=(0.008, 0.01),
    fin_crest=(0.0, 0.5, 0.0),
    cowl=(1.7, 2.75, 0.15),
    tumble=(0.48, 0.10, 0.15),
    shoulder_radius=0.06,
    end_round=(0.023, 0.11),
    nose_edge=0.9,
    plan_round=(0.15, 0.18),
    # a raised middle carries the scoop, its edges running back to the windshield
    hood_form=HoodForm(ridge=0.4, step=0.022),
    front_fender=FrontFender(depth=0.0, end=1.9),
    rear_fender=RearFender(depth=0.042, ramp_start=2.9, ramp_length=0.8, base=0.2, sweep_blend=0.17, floor_z=0.30, floor_blend=0.10,
                           start_blend=0.3),
)

WHEELS = Wheels(
    front_s=0.98, rear_s=3.72, axle_z=0.33, radius=0.335, track=0.76, width=0.25,
    front_arch=arch(0.98, 0.33, 0.41, 0.12), rear_arch=arch(3.72, 0.33, 0.41, 0.12),
    whitewall=None, hubcap='dish',
)

CABIN = Cabin(
    # a steep windshield, a short crown and one long fall to the deck
    roof_line=[(2.46, 1.30), (2.65, 1.338), (2.85, 1.352), (3.05, 1.35), (3.27, 1.328), (3.52, 1.265)],
    windshield=((2.07, 1.028), (2.44, 1.283)),
    a_pillar=((2.18, 1.022), (2.58, 1.267)),
    eave=[(2.58, 1.267), (2.8, 1.29), (3.05, 1.29), (3.3, 1.268), (3.46, 1.232)],
    side_window=[(2.68, 1.272), (2.9, 1.282), (3.15, 1.272), (3.34, 1.228), (3.48, 1.13), (3.55, 1.06), (3.58, 1.01)],
    backlight=((4.34, 1.074), (3.54, 1.252)),
    back_corner=4.10,
    foot_z=1.022,
    belt_half_width=[(2.6, 0.73), (3.2, 0.737), (3.6, 0.729), (4.1, 0.705)],
    eave_half_width=[(2.6, 0.625), (3.0, 0.635), (3.46, 0.57)],
    skirt=0.14,
    vent_s=None,
)

#: The overall size of its type, metres: the built car is held to within a twentieth of each.
SIZE = dict(length=4.94, wheelbase=2.74, height=1.35)

SPEC = Spec(
    name='muscle68',
    prefix='muscle',
    body=BODY,
    wheels=WHEELS,
    cabin=CABIN,
    doors=Doors(front=2.22, front_foot=2.16, rear=3.24, bottom_z=0.27, top_z=1.31, hinge_s=2.20, hinge_z=0.60,
                handle=[(3.02, 0.805), (3.08, 0.81), (3.14, 0.805)], mirror_s=2.30, corner=0.04),
    interior=Interior(upholstery='vinyl', headrests=True,
                      wheel_style='sport',
                      span=(1.96, 3.85), cut_top=0.90, half_width=0.775, seats=(2.88, 3.55), dash_s=2.34, dash_z=0.93, wheel_s=2.67,
                      wheel_z=0.87, floor_z=0.22, rear_drop=0.04, seat_height=0.12, eye_height=0.72, seat_style='bucket', shifter='floor',
                      pedals=3,
                      wheel_radius=0.19, wheel_tilt=62.0,
                      gauges=((-0.11, 0.07, 'speed'), (0.11, 0.07, 'tach'), (0.0, 0.035, 'fuel')), gauge_colour=(0.85, 0.92, 1.0, 1.0)),
    # a deep rounded bar following the corners of the body
    bumper=Bumper(front_z=0.47, rear_z=0.50, wrap=(0.34, 4.46), bow=0.03, standoff=0.02, swell=0.0, corner_radius=0.17,
                  section=((0.0, -0.058), (0.035, -0.052), (0.058, -0.028), (0.066, 0.002), (0.058, 0.032), (0.035, 0.052),
                           (0.0, 0.058), (-0.014, 0.03), (-0.014, -0.03)),
                  overriders=(), brackets=(-0.6, -0.2, 0.2, 0.6)),
    grille=Grille(peak=0.27, peak_rise=0.025, half_width=0.71, foot_z=0.555, top_z=0.765, end_z=0.765, round=6.0, proud=0.035, uprights=29,
                  bars=((-0.33, 0.005), (0.33, 0.005)), recess=0.085),
    trim=Trim(plate_z=0.64, exhaust_x=(-0.52, 0.52), exhaust_z=0.305, rear_badge_z=1.0),
    belt_z=0.97,
    colours={'paint': (0.04, 0.10, 0.32, 1), 'roof': (0.015, 0.015, 0.015, 1), 'seat': (0.03, 0.03, 0.03, 1),
             'interior': (0.025, 0.025, 0.025, 1), 'headliner': (0.06, 0.06, 0.06, 1),
             'ivory': (0.03, 0.03, 0.03, 1)},
    # a vinyl top, grained and without the paint's clear coat
    finishes={'roof': {'rough': 0.65, 'coat': 0.0}},
)

#: The four headlamps in the grille: each lamp's half-width from the middle, the height of all four and their radius.
HEADLAMPS = ((0.37, 0.56), 0.66, 0.068)
#: The hood's scoop.
SCOOP = Scoop(front_s=0.78, back_s=1.82, half_width=0.31, height=0.085)
#: The recessed tail panel: its half-width, foot and top.
TAIL_PANEL = (0.72, 0.725, 0.945)
