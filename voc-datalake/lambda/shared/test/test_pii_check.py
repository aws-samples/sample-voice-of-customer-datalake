"""(8.00.00, G121) A live record whose name and address check Comprehend could not run: marked ``pii_check: pending``,
read again, and the stricter result applied through the in-place update path (shared/pii_check.py,
shared/pii_recheck.py, shared/source_policy.py, shared/feedback_field_edits.py).

Before 8.00.00 each of these kept the patterns' redaction alone, with nothing on the record to say so.
"""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, call, patch

import pytest
from botocore.exceptions import ClientError

from shared import feedback_field_edits, pii_check, pii_recheck, pii_redaction
from shared import silver_provenance as sp
from shared.pii_check import MAX_RECHECK_ATTEMPTS, PII_RECHECK, Recheck, parse_recheck, recheck_message
from shared.pii_redaction import EntityModelFailed
from shared.source_policy import apply_source_policy, quiet_policy, recheck_message_entities
from shared.test.pii_fixtures import comprehend_client as _comprehend
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JABCDEFGHJKMNPQRSTVWXYZ0'
REDACT = {'pii': 'redact'}
#: When a mark is set in the tests (8.00.00: its window's start, ``pii_pending_since``).
MARKED_AT = '2026-12-27T10:00:00+00:00'


@pytest.fixture
def comprehend_on(monkeypatch):
    monkeypatch.setenv('PII_COMPREHEND', '1')


def _message(**overrides: Any) -> dict[str, Any]:
    return {'id': 'm1', 'source_platform': 'feedback_form', 'language': 'en',
            'text': 'Jane Doe here, write to jane@example.com', 'metadata': {'note': 'ask Jane Doe'}, **overrides}


class TestTheSourcePolicyMarksTheMessage:
    @pytest.mark.usefixtures('comprehend_on')
    def test_a_failed_entity_pass_marks_it_pending_and_counts_it(self):
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=True)), \
                patch.object(pii_check.metrics, 'add_metric') as add_metric:
            out = apply_source_policy(_message(), REDACT)
        assert out is not None
        assert (out['text'], out['pii_check']) == ('Jane Doe here, write to [EMAIL]', 'pending')
        # shared.logging's one Metrics: the entity pass counts its own failures beside this.
        assert [c for c in add_metric.call_args_list if c.kwargs.get('name') == 'PiiCheckPending'] == [
            call(name='PiiCheckPending', unit='Count', value=1)]

    @pytest.mark.usefixtures('comprehend_on')
    def test_a_passed_entity_pass_marks_nothing(self):
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=False)):
            out = apply_source_policy(_message(), REDACT)
        assert out is not None
        assert out['text'] == '[NAME] here, write to [EMAIL]'
        assert 'pii_check' not in out

    @pytest.mark.usefixtures('comprehend_on')
    def test_a_strict_caller_is_refused_never_marked(self):
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=True)), \
                pytest.raises(EntityModelFailed):
            quiet_policy(_message(), REDACT, strict=True)

    @pytest.mark.parametrize('profile', [REDACT, {'pii': 'allow'}])
    def test_a_mark_the_content_carries_is_dropped(self, profile):
        out = apply_source_policy(_message(pii_check='pending'), profile)
        assert out is not None
        assert 'pii_check' not in out


@pytest.mark.usefixtures('comprehend_on')
class TestTheProcessorsSecondRead:
    def test_passes_and_removes_the_mark(self):
        marked = {**_message(text='Jane Doe here, write to [EMAIL]'), 'pii_check': 'pending',
                  'pii_policy_applied': 'redact'}
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=False)):
            out = recheck_message_entities(marked)
        assert (out['text'], out['metadata'], 'pii_check' in out) == (
            '[NAME] here, write to [EMAIL]', {'note': 'ask [NAME]'}, False)

    def test_a_second_failure_raises_so_the_message_keeps_its_mark(self):
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=True)), \
                pytest.raises(EntityModelFailed):
            recheck_message_entities({**_message(), 'pii_check': 'pending'})


class TestTheRecheckMessage:
    def test_names_no_key_and_no_text_and_round_trips(self):
        body = recheck_message(Recheck('feedback_form', 'fb1', 3), WorkspaceScope(WS))
        assert body == {PII_RECHECK: {'source': 'feedback_form', 'feedback_id': 'fb1', 'attempt': 3},
                        'workspace_id': WS}
        assert parse_recheck(json.loads(json.dumps(body))) == Recheck('feedback_form', 'fb1', 3)
        assert 'workspace_id' not in recheck_message(Recheck('feedback_form', 'fb1'), None)

    @pytest.mark.parametrize('raw', [
        'x', {}, {'source': 'a'}, {'source': 'a', 'feedback_id': ''}, {'source': 'a', 'feedback_id': 'b', 'attempt': -1},
        {'source': 'a', 'feedback_id': 'b', 'attempt': True},
        {'source': 'a', 'feedback_id': 'b', 'attempt': MAX_RECHECK_ATTEMPTS + 1},
    ])
    def test_a_malformed_one_is_refused(self, raw):
        with pytest.raises(ValueError, match=r'^pii_recheck '):
            parse_recheck({PII_RECHECK: raw})


KEY = {'pk': 'SOURCE#feedback_form', 'sk': 'FEEDBACK#fb1'}


def _item(**overrides: Any) -> dict[str, Any]:
    return {**KEY, 'feedback_id': 'fb1', 'source_platform': 'feedback_form', 'pii_policy': 'redact',
            'original_language': 'en', 'original_text': 'Jane Doe says hi, [EMAIL]', 'problem_summary': 'Jane Doe waits',
            'metadata': {'note': 'ask Jane Doe', 'seats': 5}, 'sentiment_label': 'negative', 'pii_check': 'pending',
            'updated_at': '2026-12-01T00:00:00+00:00', **overrides}


class _Table:
    def __init__(self, item: dict[str, Any] | None, *, refuse: bool = False) -> None:
        self.item, self.refuse, self.updates = item, refuse, []

    def get_item(self, Key: dict[str, Any], ConsistentRead: bool) -> dict[str, Any]:
        assert (Key, ConsistentRead) == (KEY, True)
        return {'Item': self.item} if self.item else {}

    def update_item(self, **kwargs: Any) -> dict[str, Any]:
        self.updates.append(kwargs)
        if self.refuse:
            raise ClientError({'Error': {'Code': 'ConditionalCheckFailedException'}}, 'UpdateItem')
        return {}


def _written(kwargs: dict[str, Any]) -> dict[str, Any]:
    """The fields an ``update_item`` call SETs, by name, and the values it sets them to."""
    names, values = kwargs['ExpressionAttributeNames'], kwargs['ExpressionAttributeValues']
    return {names[alias]: values[alias.replace('#', ':')] for alias in names if alias.replace('#', ':') in values}


def _deps(table: _Table, order: list[str],
          kept: list[tuple[Any, Any, Any]] | None = None) -> tuple[pii_recheck.RecheckDeps, list[Recheck]]:
    sent: list[Recheck] = []

    def keep(item: Any, kwargs: Any, redaction: Any) -> None:
        order.append('version')
        if kept is not None:
            kept.append((item, kwargs, redaction))

    def requeue(next_try: Recheck) -> None:
        sent.append(next_try)

    return pii_recheck.RecheckDeps(table, keep, requeue, 'en'), sent


def _passing_check(stored: dict[str, Any]) -> tuple[_Table, list[tuple[Any, Any, Any]]]:
    """A check of ``stored`` that Comprehend answers: it passes; the table and the versions kept (item, update,
    redaction)."""
    table, kept = _Table(stored), []
    deps, _sent = _deps(table, [], kept)
    with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=False)):
        assert pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1'), deps) == 'passed'
    return table, kept


class TestTheStoredItemsRecheck:
    @pytest.mark.usefixtures('comprehend_on')
    def test_a_pass_keeps_the_version_first_then_applies_the_stricter_texts_stamped_and_unmarked(self):
        table, order = _Table(_item()), []
        deps, sent = _deps(table, order)
        original = table.update_item

        def update(**kwargs: Any) -> dict[str, Any]:
            order.append('update')
            return original(**kwargs)

        table.update_item = update  # type: ignore[method-assign]
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=False)):
            assert pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1'), deps) == 'passed'
        assert (order, sent) == (['version', 'update'], [])
        (kwargs,) = table.updates
        names = kwargs['ExpressionAttributeNames']
        written = _written(kwargs)
        assert written['original_text'] == '[NAME] says hi, [EMAIL]'
        assert written['problem_summary'] == '[NAME] waits'
        assert written['metadata'] == {'note': 'ask [NAME]', 'seats': 5}
        assert (written['change_reason'], written['updated_by']) == ('pii_check', {'sub': 'system', 'kind': 'system'})
        assert kwargs['UpdateExpression'].endswith('REMOVE #piicheck, #piisince')
        assert (names['#piicheck'], names['#piisince']) == ('pii_check', 'pii_pending_since')
        assert 'sentiment_label' not in written

    @pytest.mark.usefixtures('comprehend_on')
    def test_the_version_is_given_the_stricter_texts_and_the_updates_own_stamp(self):
        # (8.00.00, owner's decision) The version kept first is redacted too: the writer gets the item as read, the
        # update, and the stricter texts with the very stamp the update writes.
        table, kept = _passing_check(_item())
        ((item, kwargs, redaction),) = kept
        assert item == _item()
        assert kwargs == table.updates[0]
        assert redaction.fields == {'original_text': '[NAME] says hi, [EMAIL]', 'problem_summary': '[NAME] waits',
                                    'metadata': {'note': 'ask [NAME]', 'seats': 5}}
        written = _written(kwargs)
        assert dict(redaction.stamp) == {name: written[name] for name in ('updated_by', 'updated_at', 'change_reason')}

    @pytest.mark.usefixtures('comprehend_on')
    def test_a_check_that_finds_nothing_new_keeps_a_true_copy(self):
        clean = _item(original_text='[NAME] says hi, [EMAIL]', problem_summary='[NAME] waits',
                      metadata={'note': 'ask [NAME]', 'seats': 5})
        _table, kept = _passing_check(clean)
        ((item, _kwargs, redaction),) = kept
        assert (item, redaction) == (clean, None)

    @pytest.mark.usefixtures('comprehend_on')
    def test_the_kept_version_holds_the_stricter_texts_and_records_the_change(self, monkeypatch):
        """Through the real writer (shared/silver_provenance.py): no name the check found is kept in the history."""
        monkeypatch.setenv('RAW_DATA_BUCKET', 'raw-bucket')
        s3 = MagicMock()
        table = _Table(_item())

        def keep(item: Any, kwargs: Any, redaction: Any) -> None:
            sp.keep_silver_version(item, actor=sp.SYSTEM_ACTOR, reason=sp.REASON_PII_CHECK,
                                   changed_fields=sp.fields_of_update(kwargs), redaction=redaction)

        deps = pii_recheck.RecheckDeps(table, keep, lambda _next: None, 'en')
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=False)), \
                patch.object(sp, '_s3', return_value=s3):
            assert pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1'), deps) == 'passed'
        raw = s3.put_object.call_args.kwargs['Body'].decode('utf-8')
        assert 'Jane Doe' not in raw
        body = json.loads(raw)
        version = body['item']
        assert version['original_text'] == '[NAME] says hi, [EMAIL]'
        assert version['problem_summary'] == '[NAME] waits'
        assert version['metadata'] == {'note': 'ask [NAME]', 'seats': 5}
        # Every other field is the item as it was: its mark and its earlier stamp included.
        assert (version['pii_check'], version['updated_at'], version['sentiment_label']) == (
            'pending', '2026-12-01T00:00:00+00:00', 'negative')
        # The history still says a pii_check change happened, with its stamp.
        (update,) = table.updates
        written = _written(update)
        assert body['reason'] == 'pii_check'
        assert body['actor'] == {'sub': 'system', 'kind': 'system'}
        assert set(body['changed_fields']) >= {'original_text', 'problem_summary', 'metadata', 'pii_check'}
        assert body['redacted'] == {
            'fields': ['metadata', 'original_text', 'problem_summary'],
            'stamp': {'updated_by': written['updated_by'], 'updated_at': written['updated_at'],
                      'change_reason': 'pii_check'},
        }

    @pytest.mark.usefixtures('comprehend_on')
    def test_a_second_failure_queues_the_next_try_and_changes_nothing(self):
        table, order = _Table(_item()), []
        deps, sent = _deps(table, order)
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=True)):
            assert pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1', 4), deps) == 'retry'
        assert (sent, table.updates, order) == ([Recheck('feedback_form', 'fb1', 5)], [], [])

    @pytest.mark.usefixtures('comprehend_on')
    def test_the_last_try_expires_counted_and_the_item_keeps_its_mark(self):
        table, order = _Table(_item()), []
        deps, sent = _deps(table, order)
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=True)), \
                patch.object(pii_recheck.metrics, 'add_metric') as add_metric:
            outcome = pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1', MAX_RECHECK_ATTEMPTS - 1), deps)
        assert (outcome, sent, table.updates) == ('expired', [], [])
        # shared.logging's one Metrics: the entity pass counts its own failures beside this.
        assert [c for c in add_metric.call_args_list if c.kwargs.get('name') == 'PiiCheckExpired'] == [
            call(name='PiiCheckExpired', unit='Count', value=1)]

    @pytest.mark.parametrize(('item', 'outcome'), [(None, 'gone'), (_item(pii_check=None), 'clear')])
    def test_an_item_gone_or_clear_ends_the_check(self, item, outcome):
        table, order = _Table({k: v for k, v in item.items() if v is not None} if item else None), []
        deps, sent = _deps(table, order)
        assert pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1'), deps) == outcome
        assert (sent, table.updates) == ([], [])

    @pytest.mark.usefixtures('comprehend_on')
    def test_a_change_that_landed_meanwhile_is_read_again_on_the_next_try(self):
        table, order = _Table(_item(), refuse=True), []
        deps, sent = _deps(table, order)
        with patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=False)):
            assert pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1'), deps) == 'retry'
        assert sent == [Recheck('feedback_form', 'fb1', 1)]

    def test_the_update_is_conditional_on_the_mark_and_the_read(self):
        kwargs = pii_recheck.recheck_update(KEY, _item(), {'original_text': 'x'})
        condition = kwargs['ConditionExpression']
        expression = condition.get_expression()
        assert expression['operator'] == 'AND'
        rendered = [(part.get_expression()['values'][0].name, part.get_expression()['values'][1])
                    for part in expression['values']]
        assert rendered == [('pii_check', 'pending'), ('updated_at', '2026-12-01T00:00:00+00:00')]


def test_a_refreshed_copy_still_owed_its_check_marks_the_item():
    with patch.object(pii_recheck, 'now_iso', return_value=MARKED_AT):
        marked = pii_recheck.marked_update({'Key': KEY, 'UpdateExpression': 'SET #a = :a REMOVE #b',
                                            'ExpressionAttributeNames': {'#a': 'text', '#b': 'gone'},
                                            'ExpressionAttributeValues': {':a': 'new'}})
    # (8.00.00) The mark's start is set only when absent: an item already marked keeps its window's start.
    assert marked['UpdateExpression'] == (
        'SET #piimark = :piimark, #piisince = if_not_exists(#piisince, :piisince), #a = :a REMOVE #b')
    assert (marked['ExpressionAttributeNames']['#piimark'], marked['ExpressionAttributeValues'][':piimark']) == (
        'pii_check', 'pending')
    assert (marked['ExpressionAttributeNames']['#piisince'], marked['ExpressionAttributeValues'][':piisince']) == (
        'pii_pending_since', MARKED_AT)


@pytest.mark.usefixtures('comprehend_on')
def test_a_data_explorer_edit_the_model_could_not_read_marks_the_item():
    item = _item(pii_check=None, original_text='Old text')
    with patch.object(feedback_field_edits, 'cached_source_profile_strict', return_value=REDACT), \
            patch.object(feedback_field_edits, 'now_iso', return_value=MARKED_AT), \
            patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=True)):
        edits = feedback_field_edits.field_edits(item, {'original_text': 'Jane Doe called'})
    assert edits.pii_pending is True
    assert edits.sets == {'original_text': 'Jane Doe called', 'pii_check': 'pending',
                          'pii_pending_since': MARKED_AT}


@pytest.mark.usefixtures('comprehend_on')
def test_a_data_explorer_edit_of_an_item_already_marked_keeps_its_windows_start():
    item = _item(original_text='Old text', pii_pending_since='2026-12-20T00:00:00+00:00')
    with patch.object(feedback_field_edits, 'cached_source_profile_strict', return_value=REDACT), \
            patch.object(pii_redaction, '_comprehend', return_value=_comprehend(fails=True)):
        edits = feedback_field_edits.field_edits(item, {'original_text': 'Jane Doe called'})
    assert edits.sets == {'original_text': 'Jane Doe called', 'pii_check': 'pending'}
