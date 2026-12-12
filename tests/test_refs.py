"""Reference pictures asked of an image service: the side first, the rest edited from it."""
from __future__ import annotations

import base64
import json
import pathlib
import threading
import time

from tools.refs import VIEWS, make

PNG = b'\x89PNG-not-really'


def test_the_side_is_drawn_from_words_and_every_other_view_from_the_side(tmp_path: pathlib.Path) -> None:
    asked = []

    def post(path: str, body: dict) -> dict:
        asked.append((path, body))
        return {'data': [{'b64_json': base64.b64encode(PNG + str(len(asked)).encode()).decode()}]}

    written = make('wagon64', 'a two-door estate wagon', tmp_path, post, seed=7)
    assert [p.name for p in written] == ['wagon64.%s.png' % name for name, _wording in VIEWS.values()]
    assert asked[0][0] == '/v1/images/generations' and 'image' not in asked[0][1]
    side = 'data:image/png;base64,' + base64.b64encode(PNG + b'1').decode()
    assert all(path == '/v1/images/edits' and body['image'] == side for path, body in asked[1:])
    assert all('a two-door estate wagon' in body['prompt'] and body['seed'] == 7 for _path, body in asked)
    record = json.loads((tmp_path / 'refs.json').read_text())
    assert record['seed'] == 7 and set(record['prompts']) == set(VIEWS)


def test_views_already_made_are_kept_and_the_side_reused(tmp_path: pathlib.Path) -> None:
    (tmp_path / 'wagon64.view1.png').write_bytes(PNG)
    asked = []

    def post(path: str, body: dict) -> dict:
        asked.append(path)
        return {'data': [{'b64_json': base64.b64encode(PNG).decode()}]}

    make('wagon64', 'a wagon', tmp_path, post, only=['rear'])
    assert asked == ['/v1/images/edits']


def test_two_builders_take_turns_at_the_image_service(tmp_path: pathlib.Path) -> None:
    busy, most = [], []

    def post(path: str, body: dict) -> dict:
        busy.append(path)
        most.append(len(busy))
        time.sleep(0.02)
        busy.pop()
        return {'data': [{'b64_json': base64.b64encode(PNG).decode()}]}

    builders = [threading.Thread(target=make, args=(car, 'a car', tmp_path / car, post),
                                 kwargs={'lock': tmp_path / 'service.lock'}) for car in ('van', 'roadster')]
    for builder in builders:
        builder.start()
    for builder in builders:
        builder.join()
    assert len(most) == 2 * len(VIEWS) and max(most) == 1


def test_a_convertibles_raised_top_is_drawn_only_when_asked_for_as_an_edit_of_the_side(tmp_path: pathlib.Path) -> None:
    (tmp_path / 'roadster66.view1.png').write_bytes(PNG)
    asked = []

    def post(path: str, body: dict) -> dict:
        asked.append((path, body))
        return {'data': [{'b64_json': base64.b64encode(PNG).decode()}]}

    assert 'topup' not in VIEWS
    written = make('roadster66', 'a roadster', tmp_path, post, only=['topup'])
    assert [p.name for p in written] == ['roadster66.topup.png']
    assert [path for path, _body in asked] == ['/v1/images/edits']
    assert 'raised' in asked[0][1]['prompt']
