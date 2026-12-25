"""The driver's own files are its user's alone (7.613.00: CodeQL ``py/overly-permissive-file`` on ``drive._fresh``).

``_fresh`` writes the out file (as its ``.partial``, then moved into place) and the old arm's bundle copy, both with
its default mode; under any umask, even none, no other user may read them.
"""
from __future__ import annotations

import os
from pathlib import Path

from engineering.benchmark import drive


def test_a_fresh_file_is_its_users_alone_whatever_the_umask(tmp_path: Path):
    old = os.umask(0)
    try:
        drive._fresh(tmp_path / 'out.json.partial', b'{}\n')
        drive._fresh(tmp_path / 'bundle.json', b'x')
    finally:
        os.umask(old)
    modes = [(tmp_path / name).stat().st_mode & 0o777 for name in ('out.json.partial', 'bundle.json')]
    assert modes == [0o600, 0o600]
