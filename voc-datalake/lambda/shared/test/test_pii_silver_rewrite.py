"""(8.00.00, the owner's decision of 2026-12-27) The request a passing ``pii_check`` recheck hands voc-retention
(shared/pii_silver_rewrite.py), the recheck's send of it (shared/pii_recheck.py ``run_recheck``), and the redacted
body voc-retention writes (shared/silver_provenance.py ``redacted_version_body``)."""
from __future__ import annotations

import json
from typing import Any, ClassVar
from unittest.mock import patch

import pytest

from shared import pii_recheck, pii_redaction
from shared import silver_provenance as sp
from shared.pii_check import Recheck
from shared.pii_silver_rewrite import (
    MAX_TRIES,
    MODE,
    REWRITABLE_FIELDS,
    SilverRewrite,
    parse_rewrite,
    rewrite_event,
    rewrite_request,
)
from shared.test.pii_fixtures import comprehend_client as comprehend
from shared.test.test_pii_check import KEY, WS, _item, _Table
from shared.ws_repo import WorkspaceScope

SINCE = '2026-12-10T00:00:00+00:00'
STAMP = {'updated_by': {'sub': 'system', 'kind': 'system'}, 'updated_at': '2026-12-13T00:00:00+00:00',
         'change_reason': 'pii_check'}
REQUEST = SilverRewrite('feedback_form', 'fb1', SINCE, '2026-12-13T00:00:01+00:00',
                        ('original_text', 'problem_summary'), STAMP['updated_at'])


@pytest.fixture
def comprehend_on(monkeypatch):
    monkeypatch.setenv('PII_COMPREHEND', '1')


class TestTheRequest:
    def test_names_the_item_the_window_the_fields_and_the_stamp_and_round_trips(self):
        event = rewrite_event(REQUEST, WorkspaceScope(WS))
        assert event == {'mode': MODE, 'workspace_id': WS, 'rewrite': {
            'source_platform': 'feedback_form', 'feedback_id': 'fb1', 'since': SINCE,
            'until': '2026-12-13T00:00:01+00:00', 'fields': ['original_text', 'problem_summary'],
            'stamp_at': STAMP['updated_at'], 'tries': 0}}
        assert parse_rewrite(json.loads(json.dumps(event))) == (REQUEST, WorkspaceScope(WS))
        assert parse_rewrite(rewrite_event(REQUEST, None)) == (REQUEST, None)

    def test_a_recheck_that_changed_texts_asks_one_and_one_that_changed_none_asks_none(self):
        item = _item(pii_pending_since=SINCE)
        request = rewrite_request(item, {'problem_summary': 'x', 'original_text': 'y'}, STAMP, REQUEST.until)
        assert request == REQUEST
        assert rewrite_request(item, {}, STAMP, REQUEST.until) is None
        # An item marked without a start: the window opens at the folder's first version.
        unstarted = rewrite_request(_item(), {'title': 't'}, STAMP, REQUEST.until)
        assert unstarted is not None
        assert unstarted.since is None

    @pytest.mark.parametrize('raw', [
        None, {}, {**rewrite_event(REQUEST, None)['rewrite'], 'fields': []},
        {**rewrite_event(REQUEST, None)['rewrite'], 'fields': ['sentiment_label']},
        {**rewrite_event(REQUEST, None)['rewrite'], 'until': 'yesterday'},
        {**rewrite_event(REQUEST, None)['rewrite'], 'since': 'last week'},
        {**rewrite_event(REQUEST, None)['rewrite'], 'tries': MAX_TRIES},
        {**rewrite_event(REQUEST, None)['rewrite'], 'tries': True},
        {**rewrite_event(REQUEST, None)['rewrite'], 'feedback_id': ''},
    ])
    def test_a_malformed_one_is_refused(self, raw):
        with pytest.raises(ValueError, match=r'^a Silver rewrite '):
            parse_rewrite({'mode': MODE, 'rewrite': raw})

    def test_the_fields_are_those_a_recheck_reads(self):
        # LOCKSTEP shared/pii_recheck.py: a field the recheck may change is one the request may name.
        rechecked = {*pii_recheck._CUSTOMER_TEXTS, *pii_recheck._DERIVED_TEXTS, 'metadata'}
        assert rechecked == REWRITABLE_FIELDS


class TestTheRecheckAsks:
    def _run(self, item: dict[str, Any], *, refuse: bool = False) -> tuple[list[str], list[SilverRewrite], _Table]:
        table, order, asked = _Table(item, refuse=refuse), [], []
        original = table.update_item

        def update(**kwargs: Any) -> dict[str, Any]:
            order.append('update')
            return original(**kwargs)

        def ask(rewrite: SilverRewrite) -> None:
            order.append('request')
            asked.append(rewrite)

        table.update_item = update  # type: ignore[method-assign]
        deps = pii_recheck.RecheckDeps(table, lambda *_args: order.append('version'), lambda _next: None, 'en',
                                       request_rewrite=ask)
        with patch.object(pii_redaction, '_comprehend', return_value=comprehend(fails=False)):
            pii_recheck.run_recheck(KEY, Recheck('feedback_form', 'fb1'), deps)
        return order, asked, table

    @pytest.mark.usefixtures('comprehend_on')
    def test_after_its_version_and_before_its_update_naming_the_updates_stamp(self):
        order, asked, table = self._run(_item(pii_pending_since=SINCE))
        assert order == ['version', 'request', 'update']
        (rewrite,) = asked
        (update,) = table.updates
        stamp_at = next(update['ExpressionAttributeValues'][alias.replace('#', ':')]
                        for alias, name in update['ExpressionAttributeNames'].items() if name == 'updated_at')
        assert (rewrite.since, rewrite.stamp_at) == (SINCE, stamp_at)
        assert rewrite.fields == ('metadata', 'original_text', 'problem_summary')
        assert rewrite.until >= rewrite.stamp_at

    @pytest.mark.usefixtures('comprehend_on')
    def test_none_when_the_check_finds_nothing_new(self):
        clean = _item(original_text='[NAME] says hi, [EMAIL]', problem_summary='[NAME] waits',
                      metadata={'note': 'ask [NAME]', 'seats': 5})
        order, asked, _table = self._run(clean)
        assert (order, asked) == (['version', 'update'], [])

    @pytest.mark.usefixtures('comprehend_on')
    def test_a_refused_update_still_asked_once_and_retries(self):
        order, asked, _table = self._run(_item(), refuse=True)
        assert order == ['version', 'request', 'update']
        assert len(asked) == 1


class TestTheRedactedBody:
    BODY: ClassVar[dict[str, Any]] = {'item': {'feedback_id': 'fb1', 'original_text': 'Jane Doe here', 'pii_check': 'pending'},
                            'actor': {'sub': 'u1', 'kind': 'user'}, 'reason': 'category_edit',
                            'changed_fields': ['category'], 'kept_at': '2026-12-11T00:00:00+00:00'}

    def test_writes_the_stricter_texts_of_the_fields_it_holds_and_records_them(self):
        redaction = sp.SilverRedaction({'original_text': '[NAME] here', 'problem_summary': '[NAME] waits'}, STAMP)
        body = json.loads(sp.redacted_version_body(self.BODY, redaction) or '')
        assert body['item'] == {'feedback_id': 'fb1', 'original_text': '[NAME] here', 'pii_check': 'pending'}
        assert body['redacted'] == {'fields': ['original_text'], 'stamp': STAMP}
        assert {name: body[name] for name in ('actor', 'reason', 'changed_fields', 'kept_at')} == {
            name: self.BODY[name] for name in ('actor', 'reason', 'changed_fields', 'kept_at')}

    def test_none_when_its_item_holds_none_of_the_fields(self):
        assert sp.redacted_version_body(self.BODY, sp.SilverRedaction({'title': 't'}, STAMP)) is None

    def test_a_version_key_keeps_its_time_and_names_its_body(self):
        key = sp.version_key('silver/web/f1/', '20261211T000000000000Z', '{"a": 1}')
        assert sp.key_time(key) == '20261211T000000000000Z'
        assert sp.key_time('silver/web/f1/notes.json') is None
        assert sp.as_key_time('2026-12-11T01:00:00+01:00') == '20261211T000000000000Z'
