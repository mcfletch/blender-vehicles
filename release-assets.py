#! /usr/bin/env python3
"""Pack the exported cars as the ``blender-vehicles/cars`` content pack.

The ``.glb`` files ``tools/run.py --export`` writes to ``out/<car>/`` are not in git. This
command archives them as one pack that any world built on OpenGLContext can use, and writes
the registry that describes it:

    ./release-assets.py                   # archive the cars, write dist/content/packs.json
    ./release-assets.py --install         # ...and put them in this machine's content store
    ./release-assets.py --reinstall       # ...replacing the copy installed there
    ./release-assets.py --push            # ...attach the archive to its GitHub release
                                          #    and write the shipped packs.json

``--install`` is how a world is tried against these cars before they are published: the pack
is unpacked into the store of the ``blender-vehicles`` application, the registry that
describes it is kept beside it, and a world finds the pack there with no network and no path
on its command line. The store is
``<app data>/blender-vehicles/content/packs/blender-vehicles/cars/``; the world reads it
with :class:`OpenGLContext.contentpacks.ContentStore` and ``store.load_registries()``.

The pack holds ``<car>/<car>.glb`` for each car the gate passes. The cars are CC0-1.0, the
scripts that build them are GPL-3.0-or-later, and the pack carries only the files. The
archive's bytes depend on the content alone, so a rebuild of the same exports has the same
digest. The options, the install and the push are
:func:`OpenGLContext.contentpacks.publish.main`'s; this script says what to build.

Needs OpenGLContext installed; the car scripts themselves do not.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from typing import Any

from OpenGLContext import atomicfiles
from OpenGLContext.contentpacks import ContentStore, publish, store

#: The namespace the packs sit under, and the application whose content store holds them.
NAMESPACE = 'blender-vehicles'

HERE = os.path.dirname(os.path.abspath(__file__))

#: The registry this describes, which is the one that ships with a release.
CATALOG = os.path.join(HERE, 'packs.json')

#: The cars the gate passes, in the order the pack lists them. A car joins when its faults are fixed.
CARS = ('coupe50', 'wagon79', 'cargovan75', 'fullvan75')

CREDIT = ('CC0 1.0 Universal (public domain dedication) by the blender-vehicles project; '
          'packaged by blender-vehicles from the glTF exports of its Blender scripts')


def arguments(parser: argparse.ArgumentParser) -> None:
    """Which cars, and where their exports are."""
    parser.add_argument('--out', default=os.path.join(HERE, 'out'), metavar='DIR',
                        help='where tools/run.py --export wrote <car>/<car>.glb (default: out)')
    parser.add_argument('--cars', nargs='+', default=list(CARS), metavar='CAR',
                        help='the cars the pack holds (default: %s)' % (' '.join(CARS),))


def declare(build: publish.Build) -> list[dict[str, Any]]:
    """Build the ``cars`` archive; the registry's entry for it."""
    options = build.options
    staged = build.staging('cars')
    for car in options.cars:
        source = os.path.join(options.out, car, '%s.glb' % (car,))
        if not os.path.isfile(source):
            raise SystemExit('no export of %s at %s: build it with '
                             'blender -b --factory-startup -P tools/run.py -- %s --export' % (car, source, car))
        os.makedirs(os.path.join(staged, car))
        shutil.copyfile(source, os.path.join(staged, car, '%s.glb' % (car,)))
    first = options.cars[0]
    return [build.entry(
        'cars', build.archive(staged, 'blender-vehicles-cars'),
        title='Vehicles', marker='%s/%s.glb' % (first, first), copyright=CREDIT,
        notes='Drivable cars with MSFT_lod levels, named wheels and doors, and a vehicle manifest: %s.'
              % (', '.join(options.cars),))]


RELEASE = publish.Release(
    namespace=NAMESPACE, declare=declare, arguments=arguments, catalog=CATALOG,
    url='https://github.com/mcfletch/blender-vehicles/releases/download/%s/%s',
    into=os.path.join(HERE, 'dist', 'content'), title='Vehicles',
    description='The cars of blender-vehicles as a content pack.')


def keep_registry(into: str) -> str:
    """Copy the registry just built into the store's added registries; its path.

    A world loads it with ``ContentStore('blender-vehicles').load_registries()``, which is how
    it finds a pack that no release carries yet.
    """
    where = ContentStore(NAMESPACE)
    target = os.path.join(where.root, store.REGISTRIES, '%s.json' % (NAMESPACE,))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    return atomicfiles.copy_file(os.path.join(into, 'packs.json'), target)


def main(argv: list[str] | None = None) -> int:
    """The release command; with ``--install`` or ``--reinstall``, the registry is kept in the store as well."""
    argv = sys.argv[1:] if argv is None else argv
    status = publish.main(RELEASE, argv)
    if not status and ('--install' in argv or '--reinstall' in argv):
        print('registry: %s' % (keep_registry(RELEASE.into),))
    return status


if __name__ == '__main__':
    raise SystemExit(main())
