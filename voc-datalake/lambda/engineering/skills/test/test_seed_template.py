"""The shared skill seeded from its bundled template (7.50.00), every version's provenance, and the history's view of
the template ("Template updated")."""
from __future__ import annotations

from dataclasses import replace

import pytest
from botocore.exceptions import ClientError

from engineering.board.test.table import TABLE
from engineering.knowledge.store import Actor
from engineering.runtime.harness.skills import SKILLS
from engineering.skills.actions import SkillActions
from engineering.skills.model import Reason
from engineering.skills.store import HEAD, SHARED, SkillConflict, SkillForbidden, SkillStore
from engineering.skills.templates import TemplateSkill
from engineering.skills.test.fixtures import skill_store, stricter
from engineering.skills.views import SkillViews, template_view

WS = 'default'
ADMIN = Actor('admin-sub-1', 'person', admin=True)
FIXER = TemplateSkill('fixer', SKILLS['fixer'].version, SKILLS['fixer'])


store = pytest.fixture(skill_store, name='store')


def test_a_template_seeds_the_shared_skill_once_accepted_and_named_as_a_templates(store: SkillStore) -> None:
    seeded = store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN)
    assert seeded is not None
    version = seeded.version
    assert (version.version, version.status, version.provenance, version.template_version) == (
        1, 'accepted', 'template', FIXER.version)
    assert version.skill.content.tool_policy == FIXER.skill.tool_policy
    assert version.reason.comment == f'Seeded from the template {FIXER.label}.'
    # Never over a history; never by anyone but an administrator; never another role's template.
    assert store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN) is None
    with pytest.raises(SkillForbidden):
        store.seed_from_template(WS, 'hunter', TemplateSkill('hunter', 1, SKILLS['hunter']),
                                 by=Actor('member', 'person'))
    with pytest.raises(Exception, match='not a template of the hunter role'):
        store.seed_from_template(WS, 'hunter', FIXER, by=ADMIN)


def test_of_two_seeds_at_once_only_the_first_writes_a_version(store: SkillStore,
                                                              monkeypatch: pytest.MonkeyPatch) -> None:
    """(8.00.00 fix: engineering-18) Two Skills visits that both read "no version yet" both proposed (v1 and v2), and
    the second's accept then failed: a SkillConflict for that visit and a stray proposed v2 in the shared history."""
    assert store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN) is not None
    # The second visit's "no version yet" read, made before the first one wrote (an empty page: another role's).
    empty = store.versions(WS, SHARED, 'hunter', limit=1)
    monkeypatch.setattr(SkillStore, 'versions', lambda _self, *_args, **_kwargs: empty)
    assert store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN) is None
    monkeypatch.undo()
    assert [(line.version, line.status) for line in store.lines(WS, SHARED, 'fixer').lines] == [(1, 'accepted')]


def test_every_new_version_names_how_it_was_made(store: SkillStore) -> None:
    store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN)
    person = store.propose_version(WS, SHARED, 'fixer', stricter(), proposer=ADMIN, reason=Reason(comment='x'),
                                   base=store.resolved(WS, SHARED, 'fixer'))
    assert (person.version.provenance, person.version.template_version) == ('person', 0)
    store.accept_version(WS, SHARED, 'fixer', person.version.version, ADMIN)
    back = store.roll_back_to(WS, SHARED, 'fixer', 1, ADMIN)
    assert (back.version.provenance, back.version.template_version) == ('rollback', FIXER.version)
    lines = store.lines(WS, SHARED, 'fixer').lines
    assert [(line.version, line.provenance) for line in lines] == [(3, 'rollback'), (2, 'person'), (1, 'template')]


def test_the_history_says_when_a_newer_template_than_the_scopes_is_bundled(store: SkillStore,
                                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    from engineering.skills import views as views_module
    from engineering.skills.templates import BundleTemplates
    templates = BundleTemplates.shipped()
    monkeypatch.setattr(views_module, 'bundled', lambda: templates)
    assert template_view('fixer', ()) == {'version': FIXER.version, 'label': FIXER.label, 'newer': False}
    store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN)
    history = SkillViews(store.client, TABLE).history('', 'fixer', '')
    assert history['template'] == {'version': FIXER.version, 'label': FIXER.label, 'newer': False}
    newer = BundleTemplates({'fixer': replace(FIXER, version=FIXER.version + 1)})
    monkeypatch.setattr(views_module, 'bundled', lambda: newer)
    assert SkillViews(store.client, TABLE).history('', 'fixer', '')['template']['newer'] is True
    assert template_view('coach', ()) is None


def test_an_administrators_skills_visit_seeds_a_role_with_no_history(store: SkillStore) -> None:
    actions = SkillActions(store, ADMIN)
    seeded = actions.seed_template('mapper')
    assert seeded is not None
    assert seeded['version'] == 1
    assert actions.seed_template('mapper') is None
    assert actions.seed_template('coach') is None


def _throttled(operation: str) -> ClientError:
    return ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, operation)


def test_a_seed_whose_transaction_failed_spends_no_number_and_the_next_visit_seeds(
        store: SkillStore, monkeypatch: pytest.MonkeyPatch) -> None:
    """(8.00.00 fix: REVIEW-3 engineering-02) The seed's ``ADD`` spent number 1 before its transaction: a throttled
    transaction left ``versions = 1`` with no ``VER#000001``, and every later seed got 2, 3, … and was refused."""
    real = store.client.transact_write_items

    def throttled(**_kwargs: object) -> None:
        raise _throttled('TransactWriteItems')

    monkeypatch.setattr(store.client, 'transact_write_items', throttled)
    with pytest.raises(ClientError):
        store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN)
    monkeypatch.setattr(store.client, 'transact_write_items', real)
    seeded = store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN)
    assert seeded is not None
    assert (seeded.version.version, seeded.version.status) == (1, 'accepted')


def test_a_counter_a_failed_seed_left_with_no_row_is_seeded_over(store: SkillStore) -> None:
    """(REVIEW-3 engineering-02) A seed of the release before took ``versions = 1`` and wrote no row."""
    store.client.update_item(TableName=TABLE, Key=store._key(WS, SHARED, 'fixer', HEAD),
                             UpdateExpression='ADD versions :one', ExpressionAttributeValues={':one': {'N': '1'}})
    seeded = store.seed_from_template(WS, 'fixer', FIXER, by=ADMIN)
    assert seeded is not None
    assert (seeded.version.version, seeded.version.status) == (2, 'accepted')
    assert [(line.version, line.status) for line in store.lines(WS, SHARED, 'fixer').lines] == [(2, 'accepted')]


def test_a_persons_version_whose_number_was_taken_before_a_seed_is_refused_after_it(
        store: SkillStore, monkeypatch: pytest.MonkeyPatch) -> None:
    """(REVIEW-3 engineering-02) A seed writes only as the shared skill's first version: a person's proposal that took
    number 1 and had not written it yet when the seed took 2 is refused, so the history holds the seed alone."""
    take = SkillStore._next_version

    def taken_then_seeded(self: SkillStore, ws: str, connection: str, role: str) -> int:
        number = take(self, ws, connection, role)
        assert self.seed_from_template(ws, role, FIXER, by=ADMIN) is not None
        return number

    monkeypatch.setattr(SkillStore, '_next_version', taken_then_seeded)
    with pytest.raises(SkillConflict, match='seeded meanwhile'):
        store.propose_version(WS, SHARED, 'fixer', stricter(), proposer=ADMIN, reason=Reason(comment='x'), base=None)
    monkeypatch.undo()
    assert [(line.version, line.status) for line in store.lines(WS, SHARED, 'fixer').lines] == [(2, 'accepted')]
    later = store.propose_version(WS, SHARED, 'fixer', stricter(), proposer=ADMIN, reason=Reason(comment='y'),
                                  base=store.resolved(WS, SHARED, 'fixer'))
    assert later.version.version == 3
