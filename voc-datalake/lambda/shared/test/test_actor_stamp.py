"""The actor a stored write names (shared/actor_stamp.py; TENETS.md D4)."""
import pytest

from shared.actor_stamp import MAX_ACTOR_CHARS, stamped_actor, stored_actor
from shared.silver_provenance import SYSTEM_ACTOR, change_stamp

PLAN = 'pl_0123456789ab'


class TestStampedActor:
    def test_a_plan_step_keeps_the_plan_beside_its_approver(self):
        actor = {'sub': 'u-1', 'kind': 'plan', 'plan_id': PLAN}
        assert stamped_actor(actor, fallback=SYSTEM_ACTOR) == actor

    @pytest.mark.parametrize('kind', ['user', 'admin', 'agent', 'mcp', 'system'])
    def test_only_a_plan_step_carries_a_plan_id(self, kind):
        assert stamped_actor({'sub': 'u-1', 'kind': kind, 'plan_id': PLAN}, fallback=SYSTEM_ACTOR) == {
            'sub': 'u-1', 'kind': kind}

    def test_nothing_else_reaches_the_row_and_each_field_is_bounded(self):
        stamped = stamped_actor({'sub': 'u' * 500, 'kind': 'plan', 'plan_id': 'p' * 500, 'email': 'a@example.com'},
                                fallback=SYSTEM_ACTOR)
        assert set(stamped) == {'sub', 'kind', 'plan_id'}
        # (each long field cut to the bound; the kind, short, kept as it is)
        assert (len(stamped['sub']), stamped['kind'], len(stamped['plan_id'])) == (
            MAX_ACTOR_CHARS, 'plan', MAX_ACTOR_CHARS)

    @pytest.mark.parametrize('actor', [{}, {'sub': '  ', 'kind': 7}, {'sub': None, 'kind': ''}])
    def test_a_missing_field_is_the_fallbacks(self, actor):
        assert stamped_actor(actor, fallback=SYSTEM_ACTOR) == SYSTEM_ACTOR


class TestStoredActor:
    def test_a_job_configs_actor_is_stamped(self):
        assert stored_actor({'sub': 'u-1', 'kind': 'plan', 'plan_id': PLAN, 'email': 'a@example.com'}) == {
            'sub': 'u-1', 'kind': 'plan', 'plan_id': PLAN}

    @pytest.mark.parametrize('value', [None, 'u-1', [], {}, {'sub': 'u-1'}, {'kind': 'user'}, {'sub': ' ', 'kind': 'x'}])
    def test_a_config_naming_nobody_is_none(self, value):
        assert stored_actor(value) is None


def test_a_feedback_change_stamp_keeps_the_plan():
    """Before 8.00.00 the change stamp kept ``{sub, kind}`` only, so a plan step's edit named its approver alone."""
    stamp = change_stamp({'sub': 'u-1', 'kind': 'plan', 'plan_id': PLAN}, 'category_edit', at='2026-12-26T00:00:00Z')
    assert stamp['updated_by'] == {'sub': 'u-1', 'kind': 'plan', 'plan_id': PLAN}
