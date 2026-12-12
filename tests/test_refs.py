"""Reference pictures asked of an image service: the side first, the rest edited from it."""
from __future__ import annotations

import base64
import json
import pathlib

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
