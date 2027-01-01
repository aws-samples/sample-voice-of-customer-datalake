"""A repository's manifests are read in time linear in their size (8.00.00 review, engineering-09;
engineering/knowledge/package_graph.py ``_go`` and ``_maven``): the two regexes they replace backtracked on an
ordinary-looking file (a go.mod of one long dotted line, a pom.xml of unclosed ``<dependency>`` tags), so a commit to
the connected repository could hang the impact read. Each hostile file of the manifest cap is read well inside a
second, and the requirements read are those the regexes read."""
from __future__ import annotations

import time
from collections.abc import Callable

import pytest

from engineering.knowledge.package_graph import _go, _maven
from engineering.knowledge.workspaces import MAX_MANIFEST_BYTES


@pytest.mark.timing
@pytest.mark.parametrize(('read', 'text'), [
    (_go, 'a.' * (MAX_MANIFEST_BYTES // 2)),
    (_go, ('require ' + 'a.' * 400 + '\n') * (MAX_MANIFEST_BYTES // 810)),
    (_maven, '<dependency>' * (MAX_MANIFEST_BYTES // 12)),
    (_maven, '<dependency><artifactId>' * (MAX_MANIFEST_BYTES // 24)),
], ids=['one-dotted-line', 'dotted-requires', 'unclosed-dependencies', 'unclosed-artifacts'])
def test_a_hostile_manifest_of_the_cap_is_read_in_time(read: Callable[[str], list[str]], text: str) -> None:
    started = time.monotonic()
    read(text)
    assert time.monotonic() - started < 1.0


def test_go_requires_are_read_as_before() -> None:
    text = ('module example.org/acme/api\n\ngo 1.22\n\nrequire (\n\texample.org/acme/core v0.0.0\n'
            '\tgithub.com/x/y v1.2.3 // indirect\n)\nrequire golang.org/x/text v0.14.0\n'
            'replace example.org/old => ../old\nrequire nodot v1\nrequire a. v1\n')
    assert _go(text) == ['example.org/acme/core', 'github.com/x/y', 'golang.org/x/text']


def test_maven_artifacts_are_read_within_their_own_dependency() -> None:
    text = ('<dependencies><dependency><groupId>x</groupId><artifactId> core </artifactId></dependency>'
            '<dependency><groupId>y</groupId></dependency>'
            '<dependency><artifactId>web</artifactId></dependency><dependency><artifactId>open</artifactId>')
    assert _maven(text) == ['core', 'web']
