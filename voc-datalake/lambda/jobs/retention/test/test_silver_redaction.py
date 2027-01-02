"""(8.00.00, the owner's decision of 2026-12-27) voc-retention's ``pii_silver_rewrite`` mode
(jobs/retention/silver_redaction.py): once an item's owed name and address check passes and redacts more, the Silver
versions OTHER changes kept while it was marked ``pii_check: pending`` are each checked strictly on their own text
(the recheck's path: the patterns, Comprehend, and the model for a ``pii_llm`` source), every field the policy
redacts, and rewritten where that changes a text (a new object, ``redacted: {fields, stamp}``, every old version
deleted), the try's record written first; versions outside the window and the item's state before its mark stay true
copies; a version whose pass fails stays as it was and is tried again; a repeat changes nothing more.

On M3's code (8.00.00 before this) the recheck's own texts were copied into the fields it changed: a field it did not
change kept its name, and a version whose field held another text got the recheck's. On moto (a versioned bucket, so
every version and its delete are real); Comprehend is a stand-in (shared/test/pii_fixtures.py)."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest
from boto3.dynamodb.conditions import Key

from jobs.retention import handler, silver_redaction
from jobs.retention.test.conftest import BUCKET
from shared import pii_redaction
from shared.model_config import surface_default
from shared.pii_silver_rewrite import MAX_TRIES, MODE, SilverRewrite, rewrite_event
from shared.test.pii_fixtures import comprehend_client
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
#: The category edit's version also held a title the recheck never changed (the item's title was edited since).
PENDING_TITLE, STRICT_TITLE = 'A note from Jane Doe', 'A note from [NAME]'
#: The reprocess's version held an earlier text of its own (a source update replaced it since).
EARLIER_TEXT, EARLIER_STRICT = 'An earlier text by Jane Doe', 'An earlier text by [NAME]'
PENDING = {'pii_check': 'pending', 'pii_pending_since': SINCE}


@pytest.fixture(autouse=True)
def comprehend(monkeypatch) -> MagicMock:
    """Comprehend on (``PII_COMPREHEND=1``) and a stand-in that finds every first "Jane Doe" of a text."""
    monkeypatch.setenv('PII_COMPREHEND', '1')
    client = comprehend_client(fails=False)
    monkeypatch.setattr(pii_redaction, '_comprehend', lambda: client)
    return client


def _failing_on(client: MagicMock, marker: str) -> None:
    """``client`` fails as a throttled call does on a text holding ``marker``, and answers the rest as before."""
    healthy = client.detect_pii_entities.side_effect

    def detect(Text: str, LanguageCode: str) -> dict[str, Any]:
        if marker in Text:
            raise RuntimeError('throttled')
        return healthy(Text=Text, LanguageCode=LanguageCode)

    client.detect_pii_entities.side_effect = detect


def _item(pk: str = 'SOURCE#feedback_form', **fields: Any) -> dict[str, Any]:
    return {'pk': pk, 'sk': 'FEEDBACK#fb1', 'feedback_id': 'fb1', 'source_platform': 'feedback_form',
            'category': 'billing', 'sentiment_label': 'negative', 'original_language': 'en', **fields}


def _body(item: dict[str, Any], reason: str, changed: list[str], **extra: Any) -> str:
    return json.dumps({'item': item, 'actor': {'sub': 'system', 'kind': 'system'}, 'reason': reason,
                       'changed_fields': changed, 'kept_at': '2026-12-01T00:00:00+00:00', **extra}, sort_keys=True)


def _put(aws: dict[str, Any], key: str, body: str) -> str:
    aws['s3'].put_object(Bucket=BUCKET, Key=key, Body=body.encode('utf-8'))
    return key


def _recheck_version(aws: dict[str, Any], folder: str, item: dict[str, Any]) -> str:
    return _put(aws, f'{folder}20261213T000000000500Z-0e0e0e0e.json',
                _body(item, 'pii_check', [*FIELDS, 'pii_check'], redacted={'fields': list(FIELDS), 'stamp': STAMP}))


def _history(aws: dict[str, Any], folder: str = FOLDER, pk: str = 'SOURCE#feedback_form') -> dict[str, str]:
    """An item's folder: a version before its mark, the one its marking change kept (the item before the mark), a
    category edit's (with a title the recheck never read) and a reprocess's (with an earlier text of its own, and no
    summary) while it was marked, the recheck's own (redacted), and one after the recheck; their keys by name."""
    return {
        'before': _put(aws, f'{folder}20261201T000000000000Z-0a0a0a0a.json',
                       _body(_item(pk, original_text='Old words of Jane Doe'), 'category_edit', ['category'])),
        'marking': _put(aws, f'{folder}20261210T000000000001Z-0b0b0b0b.json',
                        _body(_item(pk, original_text='Older words of Jane Doe'), 'data_explorer_edit',
                              ['original_text', 'pii_check', 'pii_pending_since'])),
        'category': _put(aws, f'{folder}20261211T000000000000Z-0c0c0c0c.json',
                         _body(_item(pk, **PENDING_TEXTS, title=PENDING_TITLE, **PENDING), 'category_edit',
                               ['category'])),
        'reprocess': _put(aws, f'{folder}20261212T000000000000Z-0d0d0d0d.json',
                          _body(_item(pk, original_text=EARLIER_TEXT, **PENDING), 'reprocess', ['sentiment_label'])),
        'recheck': _recheck_version(aws, folder, _item(pk, **STRICT_TEXTS, **PENDING)),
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


def _snapshot(aws: dict[str, Any], prefix: str = FOLDER) -> dict[str, str]:
    return {key: _raw(aws, key) for key in _current(aws, prefix)}


def _records(aws: dict[str, Any]) -> list[dict[str, Any]]:
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feedback_form'))['Items']
    return sorted((row for row in rows if '#pii_silver#' in str(row['sk'])), key=lambda row: str(row['sk']))


def _run(aws: dict[str, Any], event: dict[str, Any], reinvoke: Any = None) -> dict[str, Any]:
    return silver_redaction.handle(event, aws['s3'], BUCKET, aws['aggregates'], reinvoke or MagicMock(),
                                   sleep=lambda _seconds: None)


def _rewritten(aws: dict[str, Any], keys: dict[str, str]) -> dict[str, tuple[str, dict[str, Any]]]:
    """The redacted versions written, by the reason of the version each replaces: ``(key, body)``."""
    return {body['reason']: (key, body) for key, body in _current(aws).items() if key not in keys.values()}


class TestEachVersionIsCheckedOnItsOwnText:
    def test_only_the_versions_kept_while_marked_are_rewritten(self, aws):
        keys = _history(aws)
        untouched = {name: _raw(aws, keys[name]) for name in ('before', 'marking', 'recheck', 'after')}

        assert _run(aws, _event()) == {'status': 'rewritten', 'versions_rewritten': 2}

        # The two in-window versions are gone, every version of them; one redacted version stands in for each, under
        # the same time as the version it replaces (the history keeps its order).
        assert keys['category'] not in _versioned(aws)
        assert keys['reprocess'] not in _versioned(aws)
        rewritten = _rewritten(aws, keys)
        assert sorted(rewritten) == ['category_edit', 'reprocess']
        assert rewritten['category_edit'][0].startswith(f'{FOLDER}20261211T000000000000Z-')
        assert rewritten['reprocess'][0].startswith(f'{FOLDER}20261212T000000000000Z-')
        assert 'Jane Doe' not in json.dumps(rewritten)
        # The true copies outside the window, the item before its mark, the recheck's own and the later one stay.
        assert {name: _raw(aws, keys[name]) for name in untouched} == untouched

    def test_a_field_the_recheck_did_not_change_is_redacted_too(self, aws):
        keys = _history(aws)
        _run(aws, _event())
        _key, category = _rewritten(aws, keys)['category_edit']
        # M3 copied only the request's fields (the text and the summary): the title kept the name.
        assert category['item']['title'] == STRICT_TITLE
        assert {name: category['item'][name] for name in FIELDS} == STRICT_TEXTS
        assert category['redacted'] == {'fields': ['original_text', 'problem_summary', 'title'], 'stamp': STAMP}

    def test_a_version_is_redacted_from_its_own_text_never_given_the_rechecks(self, aws):
        keys = _history(aws)
        _run(aws, _event())
        _key, reprocess = _rewritten(aws, keys)['reprocess']
        # M3 wrote the recheck's text ('[NAME] says hi, [EMAIL]') over the version's own earlier one.
        assert reprocess['item']['original_text'] == EARLIER_STRICT
        # Only the fields the version's item held: it had no summary, and gets none.
        assert 'problem_summary' not in reprocess['item']
        assert reprocess['redacted'] == {'fields': ['original_text'], 'stamp': STAMP}

    def test_every_other_part_is_the_version_as_it_was_kept(self, aws):
        keys = _history(aws)
        _run(aws, _event())
        rewritten = _rewritten(aws, keys)
        _key, category = rewritten['category_edit']
        _key, reprocess = rewritten['reprocess']
        assert (category['item']['category'], category['item']['pii_check'], category['changed_fields']) == (
            'billing', 'pending', ['category'])
        assert (reprocess['actor'], reprocess['kept_at']) == ({'sub': 'system', 'kind': 'system'},
                                                              '2026-12-01T00:00:00+00:00')

    def test_a_version_the_pass_changes_nothing_in_stays_as_kept(self, aws):
        _recheck_version(aws, FOLDER, _item(**STRICT_TEXTS, **PENDING))
        clean = _put(aws, f'{FOLDER}20261211T000000000000Z-0c0c0c0c.json',
                     _body(_item(original_text='All good, thanks', **PENDING), 'category_edit', ['category']))
        before = _raw(aws, clean)
        assert _run(aws, _event()) == {'status': 'clean', 'versions_rewritten': 0}
        assert _raw(aws, clean) == before
        assert _records(aws) == []

    def test_without_a_start_every_marked_version_before_the_recheck_counts(self, aws):
        keys = _history(aws)
        assert _run(aws, _event(since=None))['versions_rewritten'] == 2
        assert keys['before'] in _current(aws)
        assert keys['marking'] in _current(aws)


class TestTheRecord:
    def test_it_names_the_fields_changed_the_window_and_the_counts_never_content(self, aws):
        _history(aws)
        _run(aws, _event())
        (record,) = _records(aws)
        assert record['sk'] == f'fb1#pii_silver#{STAMP_AT}#0'
        assert (record['versions'], record['versions_left'], record['fields'], record['recheck_fields']) == (
            2, 0, ['original_text', 'problem_summary', 'title'], list(FIELDS))
        assert (record['window_from'], record['window_to'], record['mode'], record['try']) == (SINCE, UNTIL, MODE, 0)
        assert record['actor'] == {'sub': 'voc-retention', 'kind': 'system'}
        assert 'Jane' not in json.dumps(record, default=str)
        assert '[NAME]' not in json.dumps(record, default=str)

    def test_it_comes_before_any_rewrite(self, aws):
        _history(aws)
        aws['aggregates'].put_item = MagicMock(side_effect=RuntimeError('aggregates down'))
        keys = set(_current(aws))
        with pytest.raises(RuntimeError):
            _run(aws, _event())
        assert set(_current(aws)) == keys


class TestAFailedPassLeavesTheVersionAndTriesAgain:
    def test_comprehend_failing_leaves_every_version_and_asks_again(self, aws, comprehend):
        _history(aws)
        before = _snapshot(aws)
        comprehend.detect_pii_entities.side_effect = RuntimeError('throttled')
        reinvoke = MagicMock()

        assert _run(aws, _event(), reinvoke) == {'status': 'continued'}

        assert _snapshot(aws) == before
        assert _records(aws) == []
        ((retry,),) = [call.args for call in reinvoke.call_args_list]
        assert retry == _event(tries=1)

    def test_one_version_failing_is_left_while_the_others_are_rewritten_then_the_retry_finishes(self, aws, comprehend):
        keys = _history(aws)
        kept = _raw(aws, keys['reprocess'])
        _failing_on(comprehend, 'earlier text')
        reinvoke = MagicMock()

        assert _run(aws, _event(), reinvoke) == {'status': 'continued'}

        # The reprocess's version, whose pass failed, is as it was kept: never a pattern-only rewrite.
        assert _raw(aws, keys['reprocess']) == kept
        assert keys['category'] not in _versioned(aws)
        (first,) = _records(aws)
        assert (first['versions'], first['versions_left']) == (1, 1)
        comprehend.detect_pii_entities.side_effect = comprehend_client(fails=False).detect_pii_entities.side_effect
        assert _run(aws, _event(tries=1))['versions_rewritten'] == 1
        assert keys['reprocess'] not in _versioned(aws)
        assert [record['sk'] for record in _records(aws)] == [f'fb1#pii_silver#{STAMP_AT}#0',
                                                              f'fb1#pii_silver#{STAMP_AT}#1']

    def test_the_last_try_raises(self, aws, comprehend):
        _history(aws)
        comprehend.detect_pii_entities.side_effect = RuntimeError('throttled')
        reinvoke = MagicMock()
        with pytest.raises(silver_redaction.SilverPassOwed):
            _run(aws, _event(tries=MAX_TRIES - 1), reinvoke)
        reinvoke.assert_not_called()

    def test_the_entity_pass_off_rewrites_nothing_from_the_patterns_alone(self, aws, monkeypatch):
        _history(aws)
        before = _snapshot(aws)
        monkeypatch.delenv('PII_COMPREHEND')
        assert _run(aws, _event()) == {'status': 'continued'}
        assert _snapshot(aws) == before


class TestTheModelPassOfAnOptedInSource:
    GERMAN = 'Viele Grüße von Max Muster'

    def _german_history(self, aws: dict[str, Any]) -> str:
        _recheck_version(aws, FOLDER, _item(**STRICT_TEXTS, **PENDING))
        return _put(aws, f'{FOLDER}20261211T000000000000Z-0c0c0c0c.json',
                    _body(_item(original_text=self.GERMAN, original_language='de', **PENDING), 'category_edit',
                          ['category']))

    @staticmethod
    def _model(monkeypatch) -> MagicMock:
        model = MagicMock(return_value='{"names": ["Max Muster"], "addresses": []}')
        monkeypatch.setattr(silver_redaction, 'enrichment_model_call', model)
        return model

    def test_it_runs_for_a_source_whose_profile_opted_in(self, aws, monkeypatch):
        self._german_history(aws)
        aws['aggregates'].put_item(Item={'pk': 'SETTINGS#sources', 'sk': 'config', 'sources': [
            {'id': 'feedback_form', 'label': 'Forms', 'pii': 'redact', 'pii_llm': True}]})
        model = self._model(monkeypatch)

        assert _run(aws, _event()) == {'status': 'rewritten', 'versions_rewritten': 1}

        (body,) = [body for body in _current(aws).values() if body['reason'] == 'category_edit']
        assert body['item']['original_text'] == 'Viele Grüße von [NAME]'
        # The enrichment surface's built-in model, pinned: the role holds that line's grant alone.
        assert model.call_args.kwargs == {'model_id': surface_default('enrichment')}

    def test_it_never_runs_for_a_source_that_did_not_opt_in(self, aws, monkeypatch):
        kept = self._german_history(aws)
        before = _raw(aws, kept)
        model = self._model(monkeypatch)
        assert _run(aws, _event()) == {'status': 'clean', 'versions_rewritten': 0}
        model.assert_not_called()
        assert _raw(aws, kept) == before


class TestIdempotence:
    def test_the_same_request_again_changes_nothing_more(self, aws):
        _history(aws)
        _run(aws, _event())
        after_first = _snapshot(aws)

        assert _run(aws, _event()) == {'status': 'nothing_owed', 'versions_rewritten': 0}

        assert _snapshot(aws) == after_first
        assert len(_records(aws)) == 1

    def test_a_failed_delete_asks_again_and_the_next_try_finishes_with_one_version_per_change(self, aws):
        keys = _history(aws)
        failing = MagicMock(wraps=aws['s3'])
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
        assert keys['category'] not in _versioned(aws)
        assert keys['reprocess'] not in _versioned(aws)
        assert sorted(body['reason'] for body in _current(aws).values()) == [
            'category_edit', 'category_edit', 'category_edit', 'data_explorer_edit', 'pii_check', 'reprocess']
        # One record per try that rewrote: the first's, then the retry's.
        assert len(_records(aws)) == 2

    def test_the_last_try_of_a_failed_delete_raises(self, aws):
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
        before = _snapshot(aws)
        assert _run(aws, _event())['status'] == 'gone'
        assert _snapshot(aws) == before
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
    assert (record['sk'], record['workspace_id']) == (f'{WS}#fb1#pii_silver#{STAMP_AT}#0', WS)


def test_the_worker_runs_the_mode_by_its_name(aws, worker_context, invoke_mock):
    keys = _history(aws)
    assert handler.handle_event(_event(), worker_context)['versions_rewritten'] == 2
    assert keys['category'] not in _versioned(aws)
    invoke_mock.assert_not_called()
