"""The parts a car must have, judged from the names of what was built."""
from __future__ import annotations

from vehicles.inventory import REQUIRED, missing

FULL = [name for part in REQUIRED for name in part.examples]


def test_a_car_with_every_part_is_missing_nothing() -> None:
    assert missing(FULL, {}) == []


def test_each_part_left_out_is_named_with_the_count_found() -> None:
    bare = [n for n in FULL if '.plate.rear' not in n and not n.startswith('car.tail.right')]
    found = {entry.label: (entry.found, entry.wanted) for entry in missing(bare, {})}
    assert found == {'rear number plate': (0, 1), 'tail lamps': (1, 2)}


def test_a_part_waived_with_a_reason_is_not_reported() -> None:
    bare = [n for n in FULL if '.exhaust' not in n]
    assert [m.label for m in missing(bare, {})] == ['exhaust']
    assert missing(bare, {'exhaust': 'electric'}) == []
