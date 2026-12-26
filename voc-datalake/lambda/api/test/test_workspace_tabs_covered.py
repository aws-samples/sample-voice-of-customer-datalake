"""The every-tab walk's shared tabs, held to the API's two-workspace cases (the owner's workspace-bounds proof, 12-12;
voc-lead's condition 1 on the walk's plan).

The walk (frontend/e2e/tests/workspace-tabs.spec.ts) asserts on the dev mock only the tabs whose mock store is kept per
workspace (``mock: 'scoped'`` in frontend/e2e/lib/workspaceTabs.json); the others are skipped there and asserted live.
So until a live run, each skipped tab's server side must be proven by this suite's two-workspace checks instead (since
8.00.00 the mock keeps every tab's store per workspace, so no tab is ``shared``; a tab marked so again is held here):

- every route a ``shared`` tab reads is a case (cross_workspace_worlds.py ``CASES``, the keys its loops build
  included; with the projects' switch on, test_cross_workspace_switch_on.py ``SWITCHED_CASES``) or deployment-wide by
  design with its reason (``BY_DESIGN``);
- or it is a known gap: a route in one of item 1's tables whose check is not in yet (``NOT_BUILT``, still the
  deployment's with the slice that moves it; ``BY_DESIGN_SWITCHED`` and ``NOT_YET_SWITCHED``, whose no-leak check is
  its S3), which its tab declares in ``knownGap`` and the walk's summary names. A gap is never counted as proof, and a
  declared one that has left those tables fails here, so it is taken off (or proven) when its check lands.

Item 1's ``CASES_TO_WRITE`` is never counted: a route there has no case yet.
"""
from __future__ import annotations

import json

from cross_workspace_switch_on_tables import BY_DESIGN_SWITCHED, NOT_BUILT, NOT_YET_SWITCHED
from cross_workspace_worlds import CASES
from engineering_cross_workspace import ENGINEERING_CASES
from test_cross_workspace_routes import BY_DESIGN
from test_cross_workspace_switch_on import SWITCHED_CASES  # item 1's, the dict alone: its tests are not collected twice

from shared.test.repo_paths import repo_root

TABS = json.loads((repo_root() / 'frontend' / 'e2e' / 'lib' / 'workspaceTabs.json').read_text(encoding='utf-8'))['tabs']


def _routes(*tables: dict) -> frozenset[str]:
    """The routes of tables keyed ``(file, route)``, by their route alone."""
    return frozenset(route for table in tables for _file, route in table)


#: The routes a two-workspace check proves today.
COVERED = _routes(CASES, BY_DESIGN, SWITCHED_CASES, ENGINEERING_CASES)
#: Item 1's tables whose check is not in yet (their no-leak check is its S3): the not-built routes, still the
#: deployment's, and the deployment-wide and refused ones. A read in one is a known gap, never proof.
UNPROVEN = _routes(NOT_BUILT, BY_DESIGN_SWITCHED, NOT_YET_SWITCHED)


def _gaps(tab: dict) -> list[str]:
    return list(tab.get('knownGap', {}).get('reads', []))


def test_every_route_a_shared_tab_reads_is_proven_or_a_declared_gap():
    unproven = sorted(f"{tab['name']}: {route}" for tab in TABS if tab['mock'] == 'shared'
                      for route in tab['reads'] if route not in COVERED and route not in _gaps(tab))
    assert unproven == []


def test_every_declared_gap_is_still_unproven():
    stale = sorted(f"{tab['name']}: {route}" for tab in TABS for route in _gaps(tab) if route not in UNPROVEN)
    assert stale == []


def test_every_declared_gap_names_its_slice():
    assert sorted(tab['name'] for tab in TABS if 'knownGap' in tab and not tab['knownGap'].get('slice')) == []


def test_every_tab_names_what_it_reads():
    assert sorted(tab['name'] for tab in TABS if not tab['reads']) == []
