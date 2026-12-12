"""Make a car's reference pictures with an image service: ``python tools/refs.py wagon64 "a two-door 1964 estate wagon, ..."``.

The side view is drawn from the description and every other view is an edit of
it, so that all of them show one car. ``--only topup`` adds a convertible's side
with its soft top raised. They go in ``references/<car>/`` with
``refs.json``, which records the prompts and the seed. The service answers
``/v1/images/generations`` and ``/v1/images/edits`` in the form of OpenAI's;
``$IMAGE_SERVICE`` or ``--url`` gives its address.

One request at a time is made of the service, however many cars are being built:
each holds :data:`LOCK` while it is answered. This script is the only way a
builder should reach the service.

A generated picture is not a drawing: views of one car disagree in detail, and
lengths are not to scale. Trace from the side view and take the others for
what a part looks like.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import json
import os
import pathlib
import sys
import tempfile
import urllib.request
from collections.abc import Callable, Iterator, Sequence

HERE = pathlib.Path(__file__).resolve().parent.parent

_STUDIO = 'studio product photograph, plain white seamless background, soft even light, sharp detail, no text, no badges, no logos'
_SAME = 'The same car, same colour and trim: '

#: Each view: the file's middle name and the words asking for it. The side comes first; the others are edits of it.
VIEWS = {
    'side': ('view1', 'seen exactly from the side, nose to the left, level camera far away with a long lens, both wheels round, '
                      'the whole car in frame'),
    'front34': ('view0', 'seen from the front left three-quarter, the whole car in frame'),
    'rear34': ('view2', 'seen from the rear right three-quarter, the whole car in frame'),
    'front': ('front', 'seen squarely from straight ahead, symmetrical, showing the grille, headlamps and front bumper'),
    'rear': ('rear', 'seen squarely from straight behind, symmetrical, showing the tail lamps, lid, number plate and bumper'),
    'dash': ('dash', 'its interior from the driver\'s seat: dashboard, instrument cluster, left-hand-drive steering wheel and seats'),
}

#: Views drawn only when ``only`` names them: a convertible's side with its soft top raised.
EXTRAS = {
    'topup': ('topup', 'seen exactly from the side, nose to the left, level camera far away with a long lens, the whole car in '
                       'frame, with its fabric soft top raised and fastened to the top of the windscreen, door windows wound up'),
}

Post = Callable[[str, dict], dict]

#: Held for each request, by every build on this machine.
LOCK = pathlib.Path(tempfile.gettempdir()) / 'blender-vehicles-image-service.lock'


@contextlib.contextmanager
def turn(lock: pathlib.Path) -> Iterator[None]:
    """Wait for, then hold, the service's ``lock``."""
    with open(lock, 'a') as handle:
        try:
            import fcntl
        except ImportError:         # Windows: its own locking call, which gives up after ten seconds and so is retried
            import msvcrt
            while True:
                try:
                    msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    continue
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            fcntl.flock(handle, fcntl.LOCK_EX)
            yield                   # closing the file releases it


def make(car: str, description: str, directory: pathlib.Path, post: Post, seed: int = 1, size: str = '1024x1024',
         only: Sequence[str] | None = None,
         lock: pathlib.Path = LOCK) -> list[pathlib.Path]:
    """Ask ``post`` for ``car``'s views and write them into ``directory``: all of them, or those named by ``only``. A side view
    already there is edited from rather than drawn again. Returns the files written."""
    directory.mkdir(parents=True, exist_ok=True)
    record = directory / 'refs.json'
    prompts = json.loads(record.read_text())['prompts'] if record.exists() else {}
    side = directory / ('%s.%s.png' % (car, VIEWS['side'][0]))
    written = []
    views = {**VIEWS, **EXTRAS}
    wanted = [view for view in views if (view in VIEWS if only is None else view in only)]
    if not side.exists() and 'side' not in wanted:
        wanted.insert(0, 'side')
    for view in wanted:
        name, wording = views[view]
        prompt = '%s%s, %s. %s' % ('' if view == 'side' else _SAME, description, wording, _STUDIO)
        body = {'prompt': prompt, 'seed': seed, 'size': size}
        if view == 'side':
            path = '/v1/images/generations'
        else:
            path = '/v1/images/edits'
            body['image'] = 'data:image/png;base64,' + base64.b64encode(side.read_bytes()).decode()
        with turn(lock):
            reply = post(path, body)
        target = directory / ('%s.%s.png' % (car, name))
        target.write_bytes(base64.b64decode(reply['data'][0]['b64_json']))
        prompts[view] = prompt
        record.write_text(json.dumps({'seed': seed, 'size': size, 'prompts': prompts}, indent=1))
        written.append(target)
    return written


def _poster(url: str) -> Post:
    def post(path: str, body: dict) -> dict:
        request = urllib.request.Request(url.rstrip('/') + path, data=json.dumps(body).encode(),
                                         headers={'content-type': 'application/json'})
        with urllib.request.urlopen(request, timeout=600) as reply:
            return json.load(reply)

    return post


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog='refs.py', description=__doc__.splitlines()[0])
    parser.add_argument('car')
    parser.add_argument('description', help='what the car is: kind, decade, doors, paint and trim')
    parser.add_argument('--url', default=os.environ.get('IMAGE_SERVICE'))
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--only', nargs='*', choices=[*VIEWS, *EXTRAS])
    args = parser.parse_args(argv)
    if not args.url:
        parser.error('set $IMAGE_SERVICE or give --url')
    for path in make(args.car, args.description, HERE / 'references' / args.car, _poster(args.url), args.seed, only=args.only):
        print(path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
