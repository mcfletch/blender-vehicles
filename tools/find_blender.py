"""Where Blender is: ``$BLENDER``, ``blender`` on the PATH, or the newest ``~/opt/blender*/blender``."""
from __future__ import annotations

import os
import pathlib
import re
import shutil

__all__ = ['MISSING', 'find']

#: What to tell a builder where :func:`find` answers None.
MISSING = 'set $BLENDER to the Blender executable, or put blender on the PATH'


def _version(path: pathlib.Path) -> list[int]:
    return [int(part) for part in re.findall(r'\d+', path.parent.name)]


def find() -> str | None:
    """The Blender executable, or None."""
    found = os.environ.get('BLENDER') or shutil.which('blender')
    if found:
        return found
    installs = sorted(pathlib.Path.home().glob('opt/blender*/blender'), key=_version)
    return str(installs[-1]) if installs else None
