"""The route split's classes (slice A of (e4), 7.566.00; shared/deployment_freeze_routes.py): after the move every
governed write route (every write route ``EXEMPT`` does not name) is in exactly one class, shared, moved even with a
header, or moved (the default), and each placement's family is held to the one scripts/workspaces/
migration_families.py ``FORMS`` gives its write, so the tables cannot drift from the migration's own placement:

* shared (``SHARED_AFTER_THE_MOVE``): every form of its family is kept, expires (ttl) or is rebuilt, or the family is
  a shared store until its own split (``SHARED_UNTIL_THEIR_SPLIT``, while ``SHARED_STORES_SPLIT`` is False), or its
  rows are the briefs', which ``FORMS`` leaves unplaced until S10 (``BRIEF_FORMS_UNTIL_S10``, question 12);
* moved even with a header (``MOVED_EVEN_WITH_A_HEADER``): every form of its family moves or is a blocker, and the
  route is one the freeze already refuses whatever the header says (``DEPLOYMENT_EVEN_WITH_A_HEADER``);
* moved with the header honoured (``MOVED_HONOURING_THE_HEADER``): a route the freeze refuses with a header, moved
  after the move, its family (or its ``flow``'s) moving;
* a write that is no DynamoDB row names a family of ``OUTSIDE_THE_ROWS``, whose kind must fit its class, and which is
  no ``FORMS`` family; a family moved in place by M3 (``MOVED_IN_PLACE``: its rows stay where they are, stamped) may
  be shared; a removal (a run's stop or cancel) is shared whatever its family; a ``flow`` is held in its family's
  place.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from typing import Any, Final

import pytest
from test_freeze_route_inventory import _always_keys, _exempt_keys, _write_inventory

from shared import deployment_freeze, project_request_scope
from shared import deployment_freeze_routes as routes_table
from shared.deployment_freeze_routes import (
    MOVED_EVEN_WITH_A_HEADER,
    MOVED_HONOURING_THE_HEADER,
    OUTSIDE,
    OUTSIDE_THE_ROWS,
    SHARED_AFTER_THE_MOVE,
    Placement,
)
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

#: The shared stores read from the deployment's rows until their own split (shared/project_request_scope.py
#: ``SHARED_STORES_SPLIT``): the participants, their settings, their asks, and a project's links to them.
SHARED_UNTIL_THEIR_SPLIT: Final = frozenset({
    ('voc-participants', 'participants'), ('voc-participants', 'participant_settings'),
    ('voc-participants', 'participant_asks'), ('voc-participants', 'projects'),
})
#: The briefs' row forms, which FORMS does not place (question 12, still open): S10 removes this list once it places
#: them, and the check below fails as soon as FORMS claims one.
BRIEF_FORMS_UNTIL_S10: Final = {('voc-aggregates', 'briefs'): (('BRIEF#sub', '2026-12-10'), ('BRIEFSUB', 'SUB#sub'),
                                                             ('BRIEFORG#hash', '2026-12-10'))}
#: The kinds each class may hold (migration_families.py's words).
SHARED_KINDS: Final = frozenset({'kept', 'ttl', 'rebuilt'})
MOVED_KINDS: Final = frozenset({'moves', 'blocker'})


@pytest.fixture(scope='module')
def families() -> Iterator[Any]:
    yield from loaded_script('migration_families', repo_root() / 'scripts' / 'workspaces' / 'migration_families.py',
                             ('migration_families',))


def _keys(table: dict[str, dict[str, Placement]]) -> set[tuple[str, str]]:
    return {(file, route) for file, routes in table.items() for route in routes}


def _entries(table: dict[str, dict[str, Placement]]) -> Iterable[tuple[str, str, Placement]]:
    return ((file, route, placement) for file, routes in table.items() for route, placement in routes.items())


def _unplaced(families: Any, table: str, pk: str, sk: str) -> bool:
    """Whether ``FORMS`` places no form for a deployment's row so keyed (``classify``'s unplaced answer)."""
    form = families.classify(table, pk, sk)
    return form is not None and form.kind == families.UNPLACED


def _kinds(families: Any, table: str, family: str) -> set[str]:
    return {form.kind for form in families.FORMS if (form.table, form.family) == (table, family)}


def _fits(families: Any, table: str, family: str, *, shared: bool) -> bool:
    """Whether ``family`` (of ``table``) fits the class: the module docstring's rule."""
    key = (table, family)
    if table == OUTSIDE:
        kind = OUTSIDE_THE_ROWS.get(family, ('?', ''))[0]
        return family not in {form.family for form in families.FORMS} and kind == ('kept' if shared else 'moves')
    if key in BRIEF_FORMS_UNTIL_S10:
        return shared and all(_unplaced(families, table, pk, sk) for pk, sk in BRIEF_FORMS_UNTIL_S10[key])
    kinds = _kinds(families, table, family)
    if not shared:
        return bool(kinds) and kinds <= MOVED_KINDS
    split_later = not project_request_scope.SHARED_STORES_SPLIT and key in SHARED_UNTIL_THEIR_SPLIT
    # moved in place by M3 (stamped with default's id where they stand): its rows stay in the deployment's partition
    in_place = family in families.MOVED_IN_PLACE
    return bool(kinds) and (split_later or in_place or kinds <= SHARED_KINDS)


def misplaced(families: Any, entries: Iterable[tuple[str, str, Placement]], *, shared: bool) -> list[str]:
    """Each entry whose family does not fit its class (the module docstring), named by its file and route. A removal
    (shared only) needs only a real family; an entry with a ``flow`` has its own family real and its flow's fit."""
    found = []
    for file, route, placement in entries:
        real = placement.table == OUTSIDE or bool(_kinds(families, placement.table, placement.family))
        if placement.removal:
            ok = shared and real
        elif placement.flow:
            ok = real and _fits(families, placement.table, placement.flow, shared=shared)
        else:
            ok = _fits(families, placement.table, placement.family, shared=shared)
        if not ok:
            found.append(f'{file} {route}: {placement.table or "outside"} {placement.family}')
    return found


def test_every_shared_placement_is_a_family_the_deployment_keeps(families):
    assert misplaced(families, _entries(SHARED_AFTER_THE_MOVE), shared=True) == []


def test_every_moved_even_placement_is_a_family_that_moves(families):
    assert misplaced(families, _entries(MOVED_EVEN_WITH_A_HEADER), shared=False) == []


def test_every_moved_placement_honouring_the_header_is_a_family_that_moves(families):
    assert misplaced(families, _entries(MOVED_HONOURING_THE_HEADER), shared=False) == []


@pytest.mark.parametrize(('placement', 'shared'), [
    (Placement('r', 'voc-feedback', 'feedback'), True),              # moves: never shared
    (Placement('r', 'voc-aggregates', 'platform'), False),           # kept: never moved
    (Placement('r', OUTSIDE, 'members'), True),                      # an outside family of the other kind
    (Placement('r', OUTSIDE, 'feedback'), False),                    # a FORMS family is not outside the rows
    (Placement('r', 'voc-aggregates', 'no_such_family'), True),      # a family FORMS does not have
    (Placement('r', 'voc-aggregates', 'briefs'), False),             # the briefs are shared only
    (Placement('r', 'voc-agents', 'agent_runs', removal=True), False),   # a removal is shared only
    (Placement('r', 'voc-agents', 'no_such_family', removal=True), True),  # a removal still names a real family
    (Placement('r', 'voc-agents', 'engineering_setup_states', flow='plans'), False),  # its flow kept: not moved
    (Placement('r', 'voc-agents', 'no_such_family', flow='engineering'), False),     # its own family real
], ids=['moves-shared', 'kept-moved', 'outside-kind', 'outside-forms', 'unknown', 'briefs-moved', 'removal-moved',
        'removal-unknown', 'flow-kept', 'flow-own-unknown'])
def test_the_family_check_names_a_misplaced_entry(families, placement, shared):
    assert misplaced(families, [('x.py', 'POST /x', placement)], shared=shared) == [
        f'x.py POST /x: {placement.table or "outside"} {placement.family}']


def test_the_participants_are_shared_only_until_their_split(families, monkeypatch):
    entry = [('x.py', 'POST /x', Placement('r', 'voc-participants', 'participants'))]
    assert misplaced(families, entry, shared=True) == []
    monkeypatch.setattr(project_request_scope, 'SHARED_STORES_SPLIT', True)
    assert misplaced(families, entry, shared=True) != []


def test_no_outside_family_is_a_forms_family_and_each_has_a_kind_and_reason(families):
    names = {form.family for form in families.FORMS}
    assert sorted(set(OUTSIDE_THE_ROWS) & names) == []
    for family, (kind, reason) in OUTSIDE_THE_ROWS.items():
        assert kind in SHARED_KINDS | MOVED_KINDS, family
        assert reason.strip(), family
        assert '\n' not in reason, family


def test_the_brief_forms_are_still_unplaced(families):
    """S10 places them: then this list goes, and the brief routes are held to FORMS like any other."""
    for (table, _family), forms in BRIEF_FORMS_UNTIL_S10.items():
        assert [_unplaced(families, table, pk, sk) for pk, sk in forms] == [True] * len(forms)


def test_every_governed_write_route_is_in_exactly_one_class():
    inventory = _write_inventory()
    governed = inventory - _exempt_keys()
    shared, moved_even = _keys(SHARED_AFTER_THE_MOVE), _keys(MOVED_EVEN_WITH_A_HEADER)
    honouring = _keys(MOVED_HONOURING_THE_HEADER)
    assert sorted(shared & moved_even) == []
    assert sorted(honouring & (shared | moved_even)) == []
    assert sorted((shared | moved_even | honouring) - governed) == []   # every entry names a governed route
    for file, route in governed:
        expected = (deployment_freeze.ROUTE_SHARED if (file, route) in shared else
                    deployment_freeze.ROUTE_MOVED_EVEN if (file, route) in moved_even else deployment_freeze.ROUTE_MOVED)
        assert routes_table.class_of(route) == expected, (file, route)


def test_moved_even_and_moved_honouring_are_within_the_routes_the_freeze_refuses_with_a_header():
    assert sorted(_keys(MOVED_EVEN_WITH_A_HEADER) - _always_keys()) == []
    assert sorted(_keys(MOVED_HONOURING_THE_HEADER) - _always_keys()) == []


def test_every_route_refused_with_a_header_has_a_class_of_its_own():
    """A route the freeze refuses whatever the header says is placed on purpose after the move: shared, moved even
    with a header, or moved with the header honoured (``MOVED_HONOURING_THE_HEADER``)."""
    placed = _keys(SHARED_AFTER_THE_MOVE) | _keys(MOVED_EVEN_WITH_A_HEADER) | _keys(MOVED_HONOURING_THE_HEADER)
    assert sorted(_always_keys() - placed) == []


def test_every_moved_even_group_has_its_own_sentence():
    """``moved_into_default`` says what is true for its group and what to do, never "open a workspace first"."""
    for file, route, placement in _entries(MOVED_EVEN_WITH_A_HEADER):
        assert placement.message, (file, route)
        assert 'open a workspace' not in placement.message, (file, route)
        assert routes_table.moved_message(route) == placement.message
    assert routes_table.moved_message('POST /projects') is None
    assert routes_table.moved_message('PUT /settings/model') is None


def test_the_routes_that_stop_or_cancel_a_run_are_shared_removals():
    for file, route in (('agents_handler.py', 'POST /agents/engineering/<run_id>/stop'),
                        ('agents_handler.py', 'POST /agents/<agent_id>/runs/<run_id>/cancel'),
                        ('agents_handler.py', 'POST /agents/plans/<plan_id>/cancel')):
        assert route in SHARED_AFTER_THE_MOVE[file], route
        assert routes_table.class_of(route) == deployment_freeze.ROUTE_SHARED


def test_a_route_in_no_table_is_moved():
    assert routes_table.class_of('POST /projects') == deployment_freeze.ROUTE_MOVED
    assert routes_table.class_of('POST /a-new-route') == deployment_freeze.ROUTE_MOVED


def test_every_placement_has_a_one_line_reason():
    for file, route, placement in [*_entries(SHARED_AFTER_THE_MOVE), *_entries(MOVED_EVEN_WITH_A_HEADER),
                                   *_entries(MOVED_HONOURING_THE_HEADER)]:
        assert placement.reason.strip(), (file, route)
        assert '\n' not in placement.reason, (file, route)


def test_the_decided_questions_are_named_in_their_placements():
    """The OAuth token exchange is shared (its grants are stamped: MOVED_IN_PLACE; question 13 accepted by the owner)
    and the briefs are shared (question 12, decided 2026-12-10)."""
    token = SHARED_AFTER_THE_MOVE['mcp_oauth_routes.py']['POST /oauth/token']
    assert 'MOVED_IN_PLACE' in token.reason
    assert all('question 12' in SHARED_AFTER_THE_MOVE['settings_handler.py'][route].reason for route in (
        'PUT /settings/my-briefing', 'POST /settings/my-briefing/refresh', 'PUT /settings/my-briefing/cards'))
