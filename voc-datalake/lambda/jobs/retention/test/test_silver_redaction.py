"""(8.00.00, the owner's decision of 2026-12-27) voc-retention's ``pii_silver_rewrite`` mode
(jobs/retention/silver_redaction.py): once an item's owed name and address check passes and redacts more, the Silver
versions OTHER changes kept while it was marked ``pii_check: pending`` are rewritten with the stricter texts in the
changed fields (a new object, ``redacted: {fields, stamp}``, every old version deleted), the record written first;
versions outside the window and the item's state before its mark stay true copies; a repeat changes nothing more.

Before this release no such mode existed: those versions kept the patterns' redaction alone, names included. On moto
(a versioned bucket, so every version and its delete are real)."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import handler, silver_redaction
from jobs.retention.test.conftest import BUCKET
from shared.pii_silver_rewrite import MAX_TRIES, MODE, SilverRewrite, rewrite_event
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JABCDEFGHJKMNPQRSTVWXYZ0'
FOLDER = 'silver/feedback_form/fb1/'
SINCE = '2026-12-10T00:00:00+00:00'
STAMP_AT = '2026-12-13T00:00:00.000400+00:00'
UNTIL = '2026-12-13T00:00:01+00:00'
STAMP = {'updated_by': {'sub': 'system', 'kind': 'system'}, 'updated_at': STAMP_AT, 'change_reason': 'pii_check'}
FIELDS = ('original_text', 'problem_summary')
PENDING_TEXTS = {'original_text': 'Jane Doe says hi, [EMAIL]', 'problem_summary': 'Jane Doe waits'}
STRICT_TEXTS = {'original_text': '[NAME] says hi, [EMAIL]', 'problem_summary': '[NAME] waits'}


def _item(pk: str = 'SOURCE#feedback_form', **fields: Any) -> dict[str, Any]:
    return {'pk': pk, 'sk': 'FEEDBACK#fb1', 'feedback_id': 'fb1', 'source_platform': 'feedback_form',
            'category': 'billing', 'sentiment_label': 'negative', **fields}


def _body(item: dict[str, Any], reason: str, changed: list[str], **extra: Any) -> str:
    return json.dumps({'item': item, 'actor': {'sub': 'system', 'kind': 'system'}, 'reason': reason,
                       'changed_fields': changed, 'kept_at': '2026-12-01T00:00:00+00:00', **extra}, sort_keys=True)


def _put(aws: dict[str, Any], key: str, body: str) -> str:
    aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=body.encode('utf-8'))
    return key


def _history(aws: dict[str, Any], folder: str = FOLDER, pk: str = 'SOURCE#feedback_form') -> dict[str, str]:
    """An item's folder: a version before its mark, the one its marking change kept (the item before the mark), a
    category edit's and a reprocess's while it was marked (the reprocess's item holds no summary), the recheck's own
    (redacted), and one after the recheck; their keys by name."""
    pending = {'pii_check': 'pending', 'pii_pending_since': SINCE}
    return {
        'before': _put(aws, f'{folder}20261201T000000000000Z-0a0a0a0a.json',
                       _body(_item(pk, original_text='Old words of Jane Doe'), 'category_edit', ['category'])),
        'marking': _put(aws, f'{folder}20261210T000000000001Z-0b0b0b0b.json',
                        _body(_item(pk, original_text='Older words of Jane Doe'), 'data_explorer_edit',
                              ['original_text', 'pii_check', 'pii_pending_since'])),
        'category': _put(aws, f'{folder}20261211T000000000000Z-0c0c0c0c.json',
                         _body(_item(pk, **PENDING_TEXTS, **pending), 'category_edit', ['category'])),
        'reprocess': _put(aws, f'{folder}20261212T000000000000Z-0d0d0d0d.json',
                          _body(_item(pk, original_text=PENDING_TEXTS['original_text'], **pending), 'reprocess',
                                ['sentiment_label'])),
        'recheck': _put(aws, f'{folder}20261213T000000000500Z-0e0e0e0e.json',
                        _body(_item(pk, **STRICT_TEXTS, **pending), 'pii_check', [*FIELDS, 'pii_check'],
                              redacted={'fields': list(FIELDS), 'stamp': STAMP})),
        'after': _put(aws, f'{folder}20261214T000000000000Z-0f0f0f0f.json',
                      _body(_item(pk, **STRICT_TEXTS), 'category_edit', ['category'])),
    }


def _event(scope: WorkspaceScope | None = None, since: str | None = SINCE, tries: int = 0) -> dict[str, Any]:
    return rewrite_event(SilverRewrite('feedback_form', 'fb1', since, UNTIL, FIELDS, STAMP_AT, tries), scope)


def _current(aws: dict[str, Any], prefix: str = FOLDER) -> dict[str, dict[str, Any]]:
    """Every current object under ``prefix``, its body decoded."""
    listed = aws['s3'].list_objects_v2(Bucket=BUCKET, Prefix=prefix).get('Contents', [])
    return {entry['Key']: json.loads(aws['s3'].get_object(Bucket=BUCKET, Key=entry['Key'])['Body'].read())
            for entry in listed}


def _versioned(aws: dict[str, Any], prefix: str = FOLDER) -> set[str]:
    """Every key under ``prefix`` that still has a version or a delete marker."""
    page = aws['s3'].list_object_versions(Bucket=BUCKET, Prefix=prefix)
    return {entry['Key'] for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])]}


def _raw(aws: dict[str, Any], key: str) -> str:
    return aws['s3'].get_object(Bucket=BUCKET, Key=key)['Body'].read().decode('utf-8')


def _records(aws: dict[str, Any]) -> list[dict[str, Any]]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feedback_form'))['Items']
    return [row for row in rows if '#pii_silver#' in str(row['sk'])]


def _run(aws: dict[str, Any], event: dict[str, Any], reinvoke: Any = None) -> dict[str, Any]:
    return silver_redaction.handle(event, aws['s3'], BUCKET, aws['aggregates'], reinvoke or MagicMock(),
                                   sleep=lambda _seconds: None)


class TestTheWindowsVersionsAreRedacted:
    def test_only_the_versions_kept_while_marked_are_rewritten_in_the_changed_fields(self, aws):
        keys = _history(aws)
        untouched = {name: _raw(aws, keys[name]) for name in ('before', 'marking', 'recheck', 'after')}

        assert _run(aws, _event()) == {'status': 'rewritten', 'versions_rewritten': 2}

        current = _current(aws)
        # The two in-window versions are gone, every version of them; one redacted version stands in for each.
        assert keys['category'] not in _versioned(aws) and keys['reprocess'] not in _versioned(aws)
        rewritten = {key: body for key, body in current.items() if key not in keys.values()}
        assert len(rewritten) == 2
        by_reason = {body['reason']: (key, body) for key, body in rewritten.items()}
        category_key, category = by_reason['category_edit']
        reprocess_key, reprocess = by_reason['reprocess']
        # Under the same time as the version it replaces (the history keeps its order).
        assert category_key.startswith(f'{FOLDER}20261211T000000000000Z-')
        assert reprocess_key.startswith(f'{FOLDER}20261212T000000000000Z-')
        assert {name: category['item'][name] for name in FIELDS} == STRICT_TEXTS
        # Only the fields the version's item held: the reprocess's item had no summary, and gets none.
        assert reprocess['item']['original_text'] == STRICT_TEXTS['original_text']
        assert 'problem_summary' not in reprocess['item']
        assert (category['redacted'], reprocess['redacted']) == (
            {'fields': list(FIELDS), 'stamp': STAMP}, {'fields': ['original_text'], 'stamp': STAMP})
        # Every other part is the version as it was kept: its item's other fields, mark, reason, actor and fields.
        assert (category['item']['category'], category['item']['pii_check'], category['changed_fields']) == (
            'billing', 'pending', ['category'])
        assert (reprocess['actor'], reprocess['kept_at']) == ({'sub': 'system', 'kind': 'system'},
                                                              '2026-12-01T00:00:00+00:00')
        assert 'Jane Doe' not in json.dumps(rewritten)
        # The true copies outside the window, the item before its mark, the recheck's own and the later one stay.
        assert {name: _raw(aws, keys[name]) for name in untouched} == untouched

    def test_the_record_is_written_naming_the_window_and_the_count_never_content(self, aws):
        _history(aws)
        _run(aws, _event())
        (record,) = _records(aws)
        assert record['sk'] == f'fb1#pii_silver#{STAMP_AT}'
        assert (record['versions'], record['fields'], record['window_from'], record['window_to'], record['mode']) == (
            2, list(FIELDS), SINCE, UNTIL, MODE)
        assert record['actor'] == {'sub': 'voc-retention', 'kind': 'system'}
        assert 'Jane' not in json.dumps(record, default=str) and '[NAME]' not in json.dumps(record, default=str)

    def test_a_record_comes_before_any_rewrite(self, aws):
        _history(aws)
        aws['aggregates'].put_item = MagicMock(side_effect=RuntimeError('aggregates down'))
        keys = set(_current(aws))
        with pytest.raises(RuntimeError):
            _run(aws, _event())
        assert set(_current(aws)) == keys

    def test_without_a_start_every_marked_version_before_the_recheck_counts(self, aws):
        keys = _history(aws)
        assert _run(aws, _event(since=None))['versions_rewritten'] == 2
        assert keys['before'] in _current(aws) and keys['marking'] in _current(aws)


class TestIdempotence:
    def test_the_same_request_again_changes_nothing_more(self, aws):
        _history(aws)
        _run(aws, _event())
        after_first = {key: _raw(aws, key) for key in _current(aws)}

        assert _run(aws, _event()) == {'status': 'nothing_owed', 'versions_rewritten': 0}

        assert {key: _raw(aws, key) for key in _current(aws)} == after_first
        assert len(_records(aws)) == 1

    def test_a_failed_delete_asks_again_and_the_next_try_finishes_with_one_version_per_change(self, aws):
        keys = _history(aws)
        real = aws['s3']
        failing = MagicMock(wraps=real)
        failing.delete_objects.return_value = {'Errors': [{'Code': 'AccessDenied'}]}
        reinvoke = MagicMock()

        outcome = silver_redaction.handle(_event(), failing, BUCKET, aws['aggregates'], reinvoke,
                                          sleep=lambda _seconds: None)

        assert outcome == {'status': 'continued'}
        ((retry,),) = [call.args for call in reinvoke.call_args_list]
        assert retry == _event(tries=1)
        # The first redacted version is written, its old one still there: the retry finds both.
        assert keys['category'] in _current(aws)
        assert _run(aws, retry)['versions_rewritten'] == 2
        current = _current(aws)
        assert keys['category'] not in _versioned(aws) and keys['reprocess'] not in _versioned(aws)
        assert sorted(body['reason'] for body in current.values()) == [
            'category_edit', 'category_edit', 'category_edit', 'data_explorer_edit', 'pii_check', 'reprocess']
        assert len(_records(aws)) == 1

    def test_the_last_try_raises(self, aws):
        _history(aws)
        failing = MagicMock(wraps=aws['s3'])
        failing.delete_objects.return_value = {'Errors': [{'Code': 'AccessDenied'}]}
        reinvoke = MagicMock()
        with pytest.raises(silver_redaction.SilverRedactionFailed):
            silver_redaction.handle(_event(tries=MAX_TRIES - 1), failing, BUCKET, aws['aggregates'], reinvoke,
                                    sleep=lambda _seconds: None)
        reinvoke.assert_not_called()


class TestNothingToDo:
    def test_no_recheck_version_redacts_nothing(self, aws):
        keys = _history(aws)
        aws['s3'].delete_object(Bucket=BUCKET, Key=keys['recheck'])
        before = {key: _raw(aws, key) for key in _current(aws)}
        assert _run(aws, _event())['status'] == 'gone'
        assert {key: _raw(aws, key) for key in before} == before
        assert _records(aws) == []

    @pytest.mark.parametrize('event', [{'mode': MODE}, {'mode': MODE, 'rewrite': {'feedback_id': 'fb1'}},
                                       {**_event(), 'workspace_id': 'not-a-workspace'}])
    def test_a_malformed_request_is_ignored(self, aws, event):
        _history(aws)
        assert _run(aws, event) == {'status': 'ignored'}
        assert _records(aws) == []


def test_a_workspaces_item_is_redacted_under_its_own_folder_and_recorded_there(aws):
    folder = f'ws/{WS}/silver/feedback_form/fb1/'
    keys = _history(aws, folder, pk=f'WS#{WS}#SOURCE#feedback_form')
    deployment = _history(aws)
    assert _run(aws, _event(WorkspaceScope(WS)))['versions_rewritten'] == 2
    assert keys['category'] not in _versioned(aws, folder)
    # The deployment's own item with the same id is another item: untouched.
    assert set(deployment.values()) == set(_current(aws))
    (record,) = _records(aws)
    assert (record['sk'], record['workspace_id']) == (f'{WS}#fb1#pii_silver#{STAMP_AT}', WS)


def test_the_worker_runs_the_mode_by_its_name(aws, worker_context, invoke_mock):
    keys = _history(aws)
    assert handler.handle_event(_event(), worker_context)['versions_rewritten'] == 2
    assert keys['category'] not in _versioned(aws)
    invoke_mock.assert_not_called()
