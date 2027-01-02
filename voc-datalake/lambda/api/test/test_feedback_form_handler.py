"""
Tests for feedback_form_handler.py - /feedback-forms/* endpoints.
"""
import json
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from handler_events_fixtures import call_route
from moto import mock_aws
from moto_helpers import pk_sk_table

from shared import forms_v2 as fv2
from shared.feedback_partitions import source_partition
from shared.form_submission_cap import FORM_DAILY_LIMIT_MESSAGE
from shared.test.source_profile_fixtures import no_source_profiles

_no_profiles = pytest.fixture(autouse=True)(no_source_profiles)


@pytest.fixture(autouse=True)
def _rekey_not_done() -> Iterator[None]:
    """The deployment's feedback re-key is not done (8.00.00, shared/feedback_rekey.py): a form's reads take its brand's
    partition beside ``SOURCE#feedback_form``, the period these brand tests are about. Patched, so the mocked
    ``aggregates_table.get_item`` answers the form's read alone, never the re-key mark's."""
    with patch('shared.feedback_rekey.rekey_done', return_value=False):
        yield

WIDGET_SOURCE = Path(__file__).resolve().parents[1] / 'static' / 'feedback-widget.js'

# How the widget reaches its config: `config.x` in the fetch callback,
# `this.config.x`, and `c.x` after the `var c = this.config` alias.
#
# The trailing \b is load-bearing rather than tidy: without it a camelCase DOM
# property (`c.appendChild`) matches partially and contributes a bogus field name
# (`append`), which fails the assertion below for a reason that has nothing to do
# with the projection. With it, such a property yields no match at all.
_WIDGET_CONFIG_READ = re.compile(r'(?:this\.config|\bconfig|\bc)\.([a-z_]+)\b')

# Every `c = ...` assignment, with its right-hand side captured. `c` is a single
# letter, so the read pattern above is only safe while `c` means the config and
# nothing else in this file.
#
# `(?<![.\w])` excludes a property named `c` (`foo.c = 1`) and `(?!=)` excludes a
# comparison (`c === x`), either of which would otherwise be reported as a stray
# alias — a failure with nothing to do with the projection under test.
#
# Captures the RHS instead of using `\bc\s*=\s*(?!this\.config)`: `\s*` backtracks
# to zero width, which lets that negative lookahead land on the space and succeed,
# so that spelling flags the one assignment it means to allow.
_WIDGET_C_ASSIGNMENT = re.compile(r'(?<![.\w])c\s*=(?!=)\s*([^;,\n]+)')


def _widget_code_lines(source: str) -> list[str]:
    """The widget's lines with comment-ONLY lines dropped, nothing rewritten.

    Comments have to be excluded because a `config.x` inside a docblock is not a
    read, and collecting it fails the assertion below in the direction that tempts
    a reader to widen the public projection.

    But this drops whole lines rather than substituting `//[^\\n]*` away, because
    that pattern also matches inside a string literal — a `https://…` URL, a regex
    literal — truncating the rest of that line and silently dropping any config
    read after it. That is an UNDER-collection, i.e. fail-open in the opposite
    direction: a field genuinely dropped from `item_to_widget_config` would stop
    failing the test.

    Exactly what this does and does not handle, since a guard that overstates
    itself is the thing being fixed here:

    - Comment-only lines and block-comment bodies are dropped. Nothing is
      rewritten, so no line is ever truncated mid-way.
    - A trailing comment on a code line is KEPT, so a `config.x` mentioned there is
      collected. Loud direction — it can only fail the test, never weaken it.
    - `/* note */ config.foo` and `*/ config.foo` are dropped whole, because the
      line starts with a comment token. That is still the quiet direction, just far
      narrower than the substitution it replaced; the widget has no such line, and
      the alternative is a tokenizer.
    - A block opened mid-line (`init(); /* note`) is not detected, so its body
      lines are kept and may over-collect. Loud direction again.
    """
    kept: list[str] = []
    in_block = False
    for line in source.split('\n'):
        text = line.strip()
        if in_block:
            in_block = '*/' not in text
            continue
        if text.startswith('/*'):
            in_block = '*/' not in text
            continue
        if text.startswith('//'):
            continue
        kept.append(line)
    return kept


def _fields_the_widget_reads() -> set[str]:
    """Config field names read by static/feedback-widget.js, read off the widget.

    Derived rather than hand-listed. The list this replaced had already drifted:
    it claimed the widget reads `custom_fields`, which appears nowhere in the
    widget, so it asserted a dependency that does not exist while a genuinely new
    read would have gone unnoticed.

    Over-collecting is NOT harmless here, which is why the two assertions below
    exist. The caller subtracts this set from the served payload, so a bogus name
    fails the test — and the obvious way to "fix" a red test that names a field
    the widget does not read is to add that field to the public projection, i.e.
    to publish something on an unauthenticated route. The assumptions are
    therefore asserted rather than hoped for.
    """
    raw = WIDGET_SOURCE.read_text(encoding='utf-8')
    code_lines = _widget_code_lines(raw)
    # Sanity bound on the line filter itself: an unterminated block comment would
    # otherwise swallow the file and leave nothing to scan.
    assert len(code_lines) > len(raw.split('\n')) // 2, (
        f'comment filtering kept only {len(code_lines)} of '
        f'{len(raw.split(chr(10)))} lines in {WIDGET_SOURCE.name} — an '
        'unterminated block comment, or the file is now mostly prose.'
    )
    source = '\n'.join(code_lines)

    # `c` must mean the config and nothing else, or `c.style` on a DOM node would
    # be collected as a config field.
    c_assignments = [rhs.strip() for rhs in _WIDGET_C_ASSIGNMENT.findall(source)]
    assert c_assignments, (
        f'{WIDGET_SOURCE.name} no longer aliases the config to `c` — the read '
        'pattern below expects it. Update both together.'
    )
    stray = [rhs for rhs in c_assignments if rhs != 'this.config']
    assert not stray, (
        f'{WIDGET_SOURCE.name} assigns `c` to {stray}, not just this.config. '
        'This derivation reads `c.<field>` as a config access, so that variable '
        'would be collected as a field name; rename it or narrow the pattern.'
    )

    fields = set(_WIDGET_CONFIG_READ.findall(source))
    assert fields, f'found no config reads in {WIDGET_SOURCE.name} — did it move?'
    return fields


#: The public config before 7.55.00 (schema version 1, 7.54.00's `text_question` and `language` included): a widget
#: still migrates such a config itself, so these are the only version 1 fields it may read.
V1_PUBLIC_FIELDS = frozenset({
    'enabled', 'title', 'description', 'question', 'placeholder', 'rating_enabled', 'rating_type', 'rating_max',
    'submit_button_text', 'success_message', 'theme', 'collect_email', 'collect_name', 'custom_fields',
    'brand_name', 'text_question', 'language',
})
#: A version 2 config field the widget reads that the server does not serve yet, on purpose: an optional hook.
V2_WIDGET_HOOKS = frozenset({'beacon'})


def _fields_the_widget_reads_from(name: str) -> set[str]:
    """`<name>.<field>` reads in the widget's code lines (comment lines dropped as for `_fields_the_widget_reads`)."""
    source = '\n'.join(_widget_code_lines(WIDGET_SOURCE.read_text(encoding='utf-8')))
    return set(re.findall(rf'\b{name}\.([a-z_]+)\b', source))


def _form_with_legacy_brand(brand_name: str = 'Acme Classic') -> dict:
    """An enabled form recorded under the brand its deployment carried then.

    A factory rather than a shared dict so each test gets its own mutable copy —
    these are handed to a mock as a DynamoDB Item and a handler is free to read
    or reshape one.

    `brand_name=''` is the form created while BRAND_NAME was unset (that is what
    build_form_item stores), i.e. the record with no anchor of its own.
    """
    return {
        'form_id': 'form-123',
        'name': 'Product Form',
        'enabled': True,
        'brand_name': brand_name,
        # Answered already: its submit writes no has_responses mark (7.55.00), only the anchor these tests are about.
        'has_responses': True,
    }


def _emitted_metrics(capsys, metric_name: str) -> list[dict]:
    """The EMF blobs naming `metric_name` that this request actually flushed.

    `metrics.add_metric` only BUFFERS; nothing reaches CloudWatch unless the
    handler is wrapped in `metrics.log_metrics`, which `api_handler` does. So a
    metric is only worth trusting if it is asserted all the way out, and this
    reads the flushed blobs rather than a mock's call list.

    Note this depends on powertools writing EMF to stdout with `print()`, which
    is what makes it visible to capsys — if a powertools upgrade changes that,
    every caller fails together and the cause is this helper, not a metric that
    stopped being emitted.
    """
    return [
        json.loads(line)
        for line in capsys.readouterr().out.splitlines()
        if metric_name in line and '_aws' in line
    ]


def _namespaces_of(emitted: list[dict]) -> set[str]:
    """The CloudWatch namespaces a set of EMF blobs was published under."""
    return {
        directive['Namespace']
        for blob in emitted
        for directive in blob['_aws']['CloudWatchMetrics']
    }


def _queried_partition(query_kwargs: dict) -> str:
    """The pk a stats/submissions query was aimed at.

    Read off the KeyConditionExpression the handler actually passed rather than
    reconstructed from the brand under test, so the assertion still means
    something if the handler starts building the partition differently.

    That means reaching into a boto3 condition object's internal shape, so the
    shape is asserted first: if boto3 changes it, this fails as a broken HELPER
    naming itself rather than as a mystery KeyError inside a test whose subject
    is brands.
    """
    expression = query_kwargs['KeyConditionExpression'].get_expression()
    assert expression['operator'] == '=', (
        '_queried_partition expected an equality condition on the key; boto3 '
        f"gave operator {expression['operator']!r} — the helper needs updating, "
        'this is not a finding about partitions.'
    )
    assert expression['values'][0].name == 'pk', (
        '_queried_partition expected the key condition to be on pk; boto3 gave '
        f"{expression['values'][0]!r} — helper needs updating."
    )
    return expression['values'][1]


def _fake_feedback_table(items_by_pk: dict[str, list[dict]]):
    """A feedback table that answers a query from the partition it was asked for.

    The point of the brand tests below is that a write and a read must agree on
    ONE partition, which a mock returning the same Items for every pk cannot
    show. This one returns nothing for a partition it was never given items for
    — exactly how a real rename-split reads — and applies the handler's
    source_channel filter, so a submission is only "found" if both the partition
    and the channel line up.
    """
    table = MagicMock()

    def query(**kwargs):
        pk = _queried_partition(kwargs)
        channel = kwargs.get('ExpressionAttributeValues', {}).get(':sc')
        items = [
            item for item in items_by_pk.get(pk, [])
            if channel is None or item.get('source_channel') == channel
        ]
        return {'Items': items}

    table.query.side_effect = query
    return table


class TestValidationLink:
    """Tests for the optional project_id / document_id validation link.

    A feedback form may record which project — and, as a refinement, which
    document — it validates, so the Prioritization page can show the ratings
    collected about the artefact being scored. Both fields are optional: a
    standalone website survey stores neither and must behave exactly as it
    did before they existed.
    """

    @patch('feedback_form_handler.aggregates_table')
    def test_create_persists_and_returns_the_link(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """A create request carrying the link persists it and echoes it back.

        Asserts on the *persisted item*, not only the response: the two are
        built by different code paths (DEFAULT_FORM_CONFIG seeding vs. the
        item_to_form allowlist), and a field declared in only one of them is
        silently dropped on the next read.
        """
        _response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='POST',
            path='/feedback-forms',
            body={
                'name': 'PR/FAQ validation',
                'project_id': 'proj-1',
                'document_id': 'doc-9',
            },
        )

        assert body['form']['project_id'] == 'proj-1'
        assert body['form']['document_id'] == 'doc-9'

        stored_item = mock_table.put_item.call_args.kwargs['Item']
        assert stored_item['project_id'] == 'proj-1'
        assert stored_item['document_id'] == 'doc-9'

    @patch('feedback_form_handler.aggregates_table', new=MagicMock())
    def test_create_without_the_link_stores_empty_strings(
        self, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """A form that validates nothing keeps working: link fields default empty."""
        _response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='POST', path='/feedback-forms', body={'name': 'Website Footer Form'},
        )

        assert body['form']['project_id'] == ''
        assert body['form']['document_id'] == ''

    @patch('feedback_form_handler.aggregates_table')
    def test_the_list_returns_a_stored_link(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """A stored link is readable back through the authenticated form list."""
        mock_table.query.return_value = {
            'Items': [{
                'form_id': 'form-123',
                'name': 'Test Form',
                'enabled': True,
                'project_id': 'proj-1',
                'document_id': 'doc-9',
            }]
        }

        _response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='GET',
            path='/feedback-forms',
        )

        assert body['forms'][0]['project_id'] == 'proj-1'
        assert body['forms'][0]['document_id'] == 'doc-9'

    @staticmethod
    def _written(mock_table) -> dict:
        """The attributes the update wrote, by name."""
        kwargs = mock_table.update_item.call_args.kwargs
        names, values = kwargs['ExpressionAttributeNames'], kwargs['ExpressionAttributeValues']
        return {names[key]: values[key.replace('#', ':')] for key in names if key.startswith('#f')}

    @patch('feedback_form_handler.aggregates_table')
    def test_update_writes_the_link(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """PUT accepts the link fields — they are in UPDATABLE_FIELDS."""
        mock_table.get_item.return_value = {'Item': {'form_id': 'form-123', 'name': 'Test Form'}}
        mock_table.update_item.return_value = {
            'Attributes': {
                'form_id': 'form-123',
                'name': 'Test Form',
                'project_id': 'proj-2',
                'document_id': 'doc-7',
            }
        }

        _response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='PUT',
            path='/feedback-forms/form-123',
            path_params={'form_id': 'form-123'},
            body={'project_id': 'proj-2', 'document_id': 'doc-7'},
        )

        assert body['form']['project_id'] == 'proj-2'
        written = self._written(mock_table)
        assert written['project_id'] == 'proj-2'
        assert written['document_id'] == 'doc-7'

    @patch('feedback_form_handler.aggregates_table')
    def test_update_can_clear_the_link(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """Clearing the link (empty strings) reaches DynamoDB rather than being
        dropped as falsy — an admin must be able to unlink a form."""
        mock_table.get_item.return_value = {'Item': {'form_id': 'form-123', 'project_id': 'p', 'document_id': 'd'}}
        mock_table.update_item.return_value = {
            'Attributes': {'form_id': 'form-123', 'project_id': '', 'document_id': ''}
        }

        event = api_gateway_event(
            method='PUT',
            path='/feedback-forms/form-123',
            path_params={'form_id': 'form-123'},
            body={'project_id': '', 'document_id': ''},
        )

        feedback_form_handler.lambda_handler(event, lambda_context)

        written = self._written(mock_table)
        assert written['project_id'] == ''
        assert written['document_id'] == ''

    def test_item_to_form_declares_every_default_config_field(self, feedback_form_handler):
        """Every DEFAULT_FORM_CONFIG field must also be in the item_to_form
        allowlist. build_form_item seeds the record from that dict and
        item_to_form projects it on read, so a field in one and not the other
        persists but is never returned (or vice versa)."""
        projected = set(feedback_form_handler.item_to_form({}))

        assert set(feedback_form_handler.DEFAULT_FORM_CONFIG) <= projected
        assert set(feedback_form_handler.UPDATABLE_FIELDS) <= projected


class TestPublicConfigDoesNotLeakTheLink:
    """The widget config route is UNAUTHENTICATED and fetched cross-origin from
    customers' own websites (lambda/api/static/feedback-widget.js). Internal
    identifiers for the project and document a form validates must never appear
    in it. This is the security-relevant assertion for this change."""

    @patch('feedback_form_handler.aggregates_table')
    def test_public_config_omits_project_and_document_ids(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """GET /feedback-forms/<id>/config must not expose the link fields."""
        mock_table.get_item.return_value = {
            'Item': {
                'form_id': 'form-123',
                'name': 'Internal name',
                'enabled': True,
                'title': 'Rate this concept',
                'project_id': 'proj-secret',
                'document_id': 'doc-secret',
            }
        }

        response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='GET',
            path='/feedback-forms/form-123/config',
            path_params={'form_id': 'form-123'},
        )

        config = body['config']
        assert 'project_id' not in config
        assert 'document_id' not in config
        # Not merely absent-by-name: the values must not appear anywhere in the
        # serialized public payload under any other key either.
        assert 'proj-secret' not in response['body']
        assert 'doc-secret' not in response['body']
        # And the fields the widget actually renders are still served.
        assert config['enabled'] is True
        assert config['welcome']['title'] == {'en': 'Rate this concept'}

    @patch('feedback_form_handler.aggregates_table')
    def test_public_config_serves_every_field_the_widget_reads(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """Each config version's reads against that version's projection: the widget's version 2 reads (its
        `served.<field>`) against what this route serves, and its version 1 reads (`c.<field>`, a config from a
        server before 7.55.00, which the widget migrates itself) against the version 1 projection, pinned below."""
        mock_table.get_item.return_value = {'Item': {'form_id': 'form-123', 'enabled': True,
                                                     'theme': {'primary_color': '#3B82F6'}, 'rating_max': 5}}
        _, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='GET',
            path='/feedback-forms/form-123/config',
            path_params={'form_id': 'form-123'},
            query_params={'test': 'not-a-token'},
        )
        # `test` answers beside the config when the link carries one; `beacon` is the widget's own optional hook.
        served = set(body['config']) | {'test'} if 'test' in body else set(body['config'])
        missing_v2 = sorted(_fields_the_widget_reads_from('served') - served - V2_WIDGET_HOOKS)
        assert not missing_v2, f'the widget reads served.{missing_v2} but the version 2 config does not serve it.'
        missing_v1 = sorted(_fields_the_widget_reads() - V1_PUBLIC_FIELDS)
        assert not missing_v1, (
            f'the widget reads config.{missing_v1}, which no version 1 config (before 7.55.00) ever served.')


class TestValidationLinkBoundary:
    """The link fields are writable, so they are validated on the way in.

    They are the only writable fields whose values another surface later matches
    on: the Prioritization page pairs a form to a document by them. A non-string
    would be stored verbatim by DynamoDB and then silently match nothing, which
    reads on the page as "this form collected no evidence" rather than as the
    bad request it was.
    """

    def test_the_record_constructor_itself_rejects_a_bad_link(self, feedback_form_handler):
        """Validation is structural, not a line the route remembers to call.

        build_form_item is the only way a new record is constructed, so a future
        second caller cannot reach the table with an unvalidated link by omitting
        a call. Asserted against the function directly, with no route involved.
        """
        # Taken off the module under test rather than imported directly: the
        # sys.path insert that makes `shared` importable lives in the fixture.
        validation_error = feedback_form_handler.ValidationError

        # Length derived from the cap, like the neighbouring tests: a hardcoded
        # 129 would quietly become a VALID length the day the cap is raised, and
        # this case would then assert nothing.
        too_long = 'x' * (feedback_form_handler.LINK_FIELD_MAX_LENGTH + 1)

        for bad in ({'project_id': 123}, {'document_id': too_long}):
            with pytest.raises(validation_error):
                feedback_form_handler.build_form_item(bad)

        # And a link-free body still builds, so the guard cannot have become
        # "reject everything".
        assert feedback_form_handler.build_form_item({'name': 'ok'})['name'] == 'ok'

    def test_every_link_field_is_updatable_and_validated(self, feedback_form_handler):
        """The validated set must not drift from the writable set.

        A link field added to UPDATABLE_FIELDS but not to LINK_FIELDS would be
        writable without validation — the exact gap this class closes — so the
        invariant is asserted over the actual tuples rather than left to review.
        """
        link_fields = set(feedback_form_handler.LINK_FIELDS)
        updatable = set(feedback_form_handler.UPDATABLE_FIELDS)

        assert link_fields <= updatable
        assert link_fields <= set(feedback_form_handler.DEFAULT_FORM_CONFIG)

        # The direction the docstring is about, and the one the two assertions
        # above do NOT cover: a writable identifier that nobody validates. Keyed
        # off the `_id` suffix, because being an identifier another surface
        # matches on is exactly what earns a field validation here; a writable
        # free-text field is out of scope and stays out.
        writable_identifiers = {field for field in updatable if field.endswith('_id')}
        assert writable_identifiers <= link_fields, (
            f'{sorted(writable_identifiers - link_fields)} can be written by a '
            'PUT but is absent from LINK_FIELDS, so validate_link_fields never '
            'sees it.'
        )


def _acme_form_item() -> dict:
    """The `get_item` response for form-123, a form whose brand is 'Acme'."""
    return {'Item': {'form_id': 'form-123', 'brand_name': 'Acme'}}


def _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context) -> tuple[dict, dict]:
    """GET /feedback-forms/form-123/stats through the handler."""
    return call_route(
        feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
        method='GET',
        path='/feedback-forms/form-123/stats',
        path_params={'form_id': 'form-123'},
    )


def _writes_besides_the_daily_count(aggregates):
    """The aggregates updates a submit made other than its form's daily count (``FORMSUBMITS#``, G25)."""
    return [made for made in aggregates.update_item.call_args_list
            if not str(made.kwargs.get('Key', {}).get('pk', '')).startswith('FORMSUBMITS#')]


def _submit_to_form_123(feedback_form_handler, api_gateway_event, lambda_context, body: dict) -> dict:
    """POST /feedback-forms/form-123/submit with `body` through the handler; returns the raw response."""
    event = api_gateway_event(
        method='POST',
        path='/feedback-forms/form-123/submit',
        path_params={'form_id': 'form-123'},
        body=body,
    )
    return feedback_form_handler.lambda_handler(event, lambda_context)


@patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
@patch('feedback_form_handler.sqs')
@patch('feedback_form_handler.aggregates_table')
def test_a_form_past_its_days_responses_answers_429_with_its_reason_and_queues_nothing(
        mock_aggregates, mock_sqs, api_gateway_event, lambda_context, feedback_form_handler):
    """G25: the form's daily count (shared/form_submission_cap.py) refuses before anything is queued or kept, and the
    widget shows the API's own reason."""
    mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}

    def update_item(**kwargs):
        if kwargs['Key']['pk'].startswith('FORMSUBMITS#form-123#'):
            raise ClientError({'Error': {'Code': 'ConditionalCheckFailedException', 'Message': 'at cap'}}, 'UpdateItem')
        return {}

    mock_aggregates.update_item.side_effect = update_item
    response = _submit_to_form_123(feedback_form_handler, api_gateway_event, lambda_context, {'text': 'One more'})

    assert response['statusCode'] == 429
    assert json.loads(response['body'])['error'] == FORM_DAILY_LIMIT_MESSAGE
    mock_sqs.send_message.assert_not_called()


def _stored_form_123(table) -> dict:
    """The stored FORM#form-123 row of a moto aggregates table; fails the test when it is gone."""
    item = table.get_item(Key={'pk': 'FEEDBACK_FORM', 'sk': 'FORM#form-123'}).get('Item')
    assert item is not None, 'FORM#form-123 is no longer stored'
    return item


def _anchor_update_kwargs(mock_aggregates, feedback_form_handler, api_gateway_event, lambda_context) -> dict:
    """Submit to a brandless form-123 and return the kwargs of the brand-anchoring update_item."""
    mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand(brand_name='')}
    _submit_to_form_123(feedback_form_handler, api_gateway_event, lambda_context, {'text': 'Anything'})
    return mock_aggregates.update_item.call_args.kwargs


class TestFormStatsNeverReportsAZeroItDidNotMeasure:
    """GET /feedback-forms/<id>/stats must fail loudly rather than answer 0.

    The count this route returns is rendered next to a prioritization score, so
    'total_submissions: 0' is read as "customers were asked and did not answer" —
    evidence that lowers a score. A DynamoDB failure, or a Lambda deployed
    without FEEDBACK_TABLE, must therefore be reported as a failure and not be
    indistinguishable from an unanswered form (issue #312). get_form_submissions
    on the same table has always done this; stats now matches it.
    """

    @patch('feedback_form_handler.feedback_table')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_read_failure_reaches_cloudwatch_and_not_just_the_caller(
        self, mock_aggregates, mock_feedback, capsys, api_gateway_event,
        lambda_context, feedback_form_handler
    ):
        """A metric is only worth adding if it is actually emitted.

        `metrics.add_metric` BUFFERS: nothing leaves the function unless the
        handler is wrapped in `metrics.log_metrics`, which `api_handler` does. So
        this asserts the whole way out — an EMF blob flushed to stdout naming this
        metric — rather than that add_metric was called.

        The namespace is compared against the Metrics singleton rather than a
        literal, so it cannot drift from shared/logging.py; the test does not
        control it and does not claim to. (POWERTOOLS_METRICS_NAMESPACE plays no
        part: powertools resolves the namespace when Metrics(namespace="VoC") is
        constructed at import time, so the env var never participates.)

        Without this, "the failure is now visible to operations" — the answer
        given to the review question about a silent DynamoDB fault — is
        unverified.
        """
        mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}
        mock_feedback.query.side_effect = Exception('ProvisionedThroughputExceeded')

        response, _ = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert response['statusCode'] == 500
        emitted = _emitted_metrics(capsys, 'FeedbackFormStatsReadFailed')
        assert emitted, (
            'the read failure emitted no CloudWatch metric — add_metric only '
            'buffers, so this is invisible to operations unless api_handler '
            'flushes it'
        )
        assert _namespaces_of(emitted) == {feedback_form_handler.metrics.namespace}, (
            f'metric emitted under {_namespaces_of(emitted)}, not the namespace '
            'shared/logging sets on the Metrics singleton'
        )

    @patch('feedback_form_handler.feedback_table')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_successful_stats_read_still_reports_the_counts(
        self, mock_aggregates, mock_feedback, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """The happy path is unchanged — including a genuine, measured zero."""
        mock_aggregates.get_item.return_value = _acme_form_item()
        mock_feedback.query.return_value = {
            'Items': [
                {'feedback_id': 'fb-1', 'rating': 5},
                {'feedback_id': 'fb-2', 'rating': 4},
                {'feedback_id': 'fb-3'},
            ]
        }

        response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert response['statusCode'] == 200
        assert body['success'] is True
        assert body['form_id'] == 'form-123'
        assert body['stats']['total_submissions'] == 3
        assert body['stats']['avg_rating'] == 4.5
        assert body['stats']['rating_count'] == 2

    @patch('feedback_form_handler.feedback_table')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_form_with_no_submissions_still_reports_a_measured_zero(
        self, mock_aggregates, mock_feedback, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """Failing loudly must not have turned "nobody answered" into an error:
        an empty partition is a legitimate 200 with a zero count."""
        mock_aggregates.get_item.return_value = _acme_form_item()
        mock_feedback.query.return_value = {'Items': []}

        response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert response['statusCode'] == 200
        assert body['stats']['total_submissions'] == 0
        assert body['stats']['avg_rating'] is None

    @patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded')
    @patch('feedback_form_handler.feedback_table')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_failed_form_lookup_is_an_error_not_a_zero_count(
        self, mock_aggregates, mock_feedback, capsys, api_gateway_event,
        lambda_context, feedback_form_handler
    ):
        """The other read on this route. The FORM lookup used to be swallowed and
        degraded to BRAND_NAME, which after a rename is a partition this form's
        submissions were never written to: the feedback query then succeeds
        against the wrong partition, finds nothing, and the route answers 200 with
        total_submissions 0 — issue #312's false zero arriving through the door
        the earlier fix left open.

        Asserts the metric too, to the same standard as the stats one: this is the
        BROADER of the two, since _load_form_for_query is shared by the stats and
        submissions routes, so it is the one whose absence would leave the most
        failures invisible to operations."""
        mock_aggregates.get_item.side_effect = Exception(
            'ProvisionedThroughputExceededException'
        )
        # The data is intact, in the partition the form's real brand names. A
        # degraded read queries somewhere else and this is never consulted.
        mock_feedback.query.return_value = {'Items': []}

        response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert response['statusCode'] == 500
        assert body['success'] is False
        assert 'stats' not in body
        assert 'total_submissions' not in body

        emitted = _emitted_metrics(capsys, 'FeedbackFormReadFailed')
        assert emitted, (
            'the form read failed and emitted no CloudWatch metric — the caller '
            'sees a 500 but operations sees nothing, which is half of the defect '
            'this route was fixed for'
        )
        assert _namespaces_of(emitted) == {feedback_form_handler.metrics.namespace}, (
            f'metric emitted under {_namespaces_of(emitted)}, not the namespace '
            'shared/logging sets on the Metrics singleton'
        )

    @patch('feedback_form_handler.feedback_table')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_form_that_does_not_exist_is_a_404_not_a_zero_count(
        self, mock_aggregates, mock_feedback, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """A deleted form must present as a deleted form. get_form_submissions
        over the same table has always answered 404 here; stats answered 200 with
        a measured-looking 0, which LinkedFormEvidence renders as evidence
        against a work item. Its error branch already has an
        `evidence.unavailable` string waiting for the 404."""
        mock_aggregates.get_item.return_value = {}

        response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='GET',
            path='/feedback-forms/does-not-exist/stats',
            path_params={'form_id': 'does-not-exist'},
        )

        assert response['statusCode'] == 404
        assert body['success'] is False
        assert 'stats' not in body
        assert 'total_submissions' not in body
        # A 404 is about the form, so the feedback partition is never read.
        mock_feedback.query.assert_not_called()

    @patch('feedback_form_handler.feedback_table')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_typed_failure_inside_the_submissions_query_keeps_its_own_status(
        self, mock_aggregates, mock_feedback, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """The `except ApiError: raise` guard: a typed exception raised INSIDE the
        try keeps its status instead of being flattened to a 500 (the stats
        route's twin is TestTheStatsRoute in test_feedback_form_handler_mutation)."""
        mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}
        mock_feedback.query.side_effect = feedback_form_handler.ValidationError(
            'limit must be a number'
        )

        response, _ = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='GET',
            path='/feedback-forms/form-123/submissions',
            path_params={'form_id': 'form-123'},
        )

        assert response['statusCode'] == 400, (
            'a typed exception raised inside the try was converted to a 500 by '
            'the blanket handler'
        )

    @patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded')
    @patch('feedback_form_handler.aggregates_table')
    def test_the_stats_read_queries_the_forms_own_partition(
        self, mock_aggregates, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """The partition comes from the form record this route loaded, not from
        the deployment's brand — the read half of the one-partition invariant, now
        that the form is loaded here rather than inside a helper that re-read it
        and tolerated failure."""
        mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}
        fake_table = _fake_feedback_table({
            'SOURCE#Acme Classic': [
                {'feedback_id': 'fb-1', 'rating': 3, 'source_channel': 'form_form-123'}
            ]
        })

        with patch('feedback_form_handler.feedback_table', fake_table):
            response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert response['statusCode'] == 200
        assert body['stats']['total_submissions'] == 1
        # Since 8.00.00 the source's own partition first, then, until the re-key is done, the form's brand partition.
        assert [
            _queried_partition(call.kwargs) for call in fake_table.query.call_args_list
        ] == ['SOURCE#feedback_form', 'SOURCE#Acme Classic']

    @patch('feedback_form_handler.aggregates_table')
    def test_the_form_is_read_once_per_stats_request(
        self, mock_aggregates, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """One get_item, where this route used to make none of its own and let a
        helper read the record separately. Pinned because the 404 check and the
        partition are answered from the same record on purpose — the existence
        check must not have added a read."""
        mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}

        with patch(
            'feedback_form_handler.feedback_table', _fake_feedback_table({})
        ):
            _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert mock_aggregates.get_item.call_count == 1


class TestSubmissionsStayInThePartitionTheStatsReadQueries:
    """A submission must land where that form's stats read looks for it.

    _form_source_pk builds the partition from the FORM's stored brand_name,
    falling back to the environment only when the form has none. So the write has
    to stamp the form's brand too: stamping the deployment's BRAND_NAME splits a
    form's submissions across two partitions the moment the deployment is renamed
    — new submissions under the new brand, the stats read still querying the old,
    and the form reporting 0 with the data sitting intact elsewhere.

    Fixed at the write site deliberately. Making the READ prefer the environment
    would instead strand every submission collected before the rename.
    """

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded')
    @patch('feedback_form_handler.sqs')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_submission_is_stamped_with_the_forms_brand_not_the_environments(
        self, mock_aggregates, mock_sqs, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """The enqueued record carries the form's stored brand after a rename."""
        mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}

        response, _ = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='POST',
            path='/feedback-forms/form-123/submit',
            path_params={'form_id': 'form-123'},
            body={'text': 'Still a great product', 'rating': 5},
        )

        assert response['statusCode'] == 200
        enqueued = json.loads(mock_sqs.send_message.call_args.kwargs['MessageBody'])
        assert enqueued['brand_name'] == 'Acme Classic'

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded')
    @patch('feedback_form_handler.sqs')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_submission_after_a_rename_is_found_by_that_forms_stats_read(
        self, mock_aggregates, mock_sqs, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """End to end over the split: submit under the renamed deployment, then
        read the stats, with the feedback table only answering the partition the
        record was actually written to."""
        mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}

        submit_response = _submit_to_form_123(
            feedback_form_handler, api_gateway_event, lambda_context, {'text': 'Still a great product', 'rating': 4},
        )
        assert submit_response['statusCode'] == 200

        enqueued = json.loads(mock_sqs.send_message.call_args.kwargs['MessageBody'])
        # Since 8.00.00 the processor writes pk = SOURCE#<source_platform> (shared/feedback_partitions.py), never the brand.
        stored = {
            'feedback_id': enqueued['id'],
            'rating': enqueued['rating'],
            'source_channel': enqueued['source_channel'],
        }
        partition = source_partition(None, enqueued['source_platform'])

        with patch(
            'feedback_form_handler.feedback_table',
            _fake_feedback_table({partition: [stored]}),
        ):
            stats_response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert stats_response['statusCode'] == 200
        assert body['stats']['total_submissions'] == 1, (
            'the submission landed in a partition this form\'s stats read does '
            'not query — the brand-rename split is back'
        )
        assert body['stats']['avg_rating'] == 4.0

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded')
    @patch('feedback_form_handler.sqs')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_form_stored_without_a_brand_falls_back_to_the_environment(
        self, mock_aggregates, mock_sqs, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """The read's own fallback, mirrored on the write: a legacy form record
        with no brand_name must still agree with _form_source_pk."""
        form = {'form_id': 'form-123', 'name': 'Legacy Form', 'enabled': True}
        mock_aggregates.get_item.return_value = {'Item': dict(form)}

        _submit_to_form_123(
            feedback_form_handler, api_gateway_event, lambda_context, {'text': 'Legacy submission'},
        )

        enqueued = json.loads(mock_sqs.send_message.call_args.kwargs['MessageBody'])
        assert enqueued['brand_name'] == 'Acme Rebranded'
        # Until the re-key is done (8.00.00) the brand's partition is read beside the new SOURCE#feedback_form.
        assert (
            f"SOURCE#{enqueued['brand_name']}"
            in feedback_form_handler._form_source_pks(form)
        )

    def test_no_other_module_derives_a_feedback_partition_from_the_brand(self):
        """_form_source_pk must stay the ONLY brand-scoped read of SOURCE#.

        The write side keeps a pre-rename form writing under its old brand, which
        is safe precisely because no other reader is scoped by brand: every other
        SOURCE# partition under lambda/ and plugins/ is built from
        source_platform. That is a
        claim about other modules, and the write site used to assert it in a
        comment nothing could falsify — so it is asserted here instead, and a
        future brand-scoped read fails this test rather than quietly inheriting a
        trade-off that was reasoned about without it.

        Deliberately syntactic: it reads the source rather than importing, because
        the point is to catch a NEW construction site, and an f-string's inputs are
        visible in the text. A reader landing here from a failure should decide
        whether the new read wants the form's brand (see _form_source_pk) or the
        environment's, not silence the test.

        The guarantee is therefore precise and worth stating so nobody reads it as
        broader: a new SAME-LINE construction under lambda/ or plugins/. A
        deliberately split one — `brand = BRAND_NAME` then f"SOURCE#{brand}" on the
        next line — is NOT caught, and neither is a partition assembled at
        runtime. Catching those needs dataflow analysis; the value here is
        catching the copy-paste of _form_source_pk, which is how a second
        brand-scoped read would realistically arrive.

        lambda/layers/ is excluded for the same reason pytest.ini
        (--ignore=lambda/layers, norecursedirs) and ruff.toml (extend-exclude)
        exclude it: it is vendored third-party build output from
        scripts/build-layers.sh, absent from git but expected to exist locally, so
        a match there is someone else's prose and not a finding about this repo.
        """
        repo_root = Path(__file__).resolve().parents[3]
        this_module = repo_root / 'lambda' / 'api' / 'feedback_form_handler.py'

        def is_first_party_source(path: Path) -> bool:
            return not (
                path == this_module
                # Vendored: see the docstring. Matches pytest.ini and ruff.toml.
                or 'layers' in path.parts
                # Exact-segment, so it skips a test/ package but not a stray
                # tests/; the name check below covers plugins', which sit beside
                # the code they exercise rather than in a test/ directory.
                or 'test' in path.parts
                or path.name.startswith('test_')
                or path.name == 'conftest.py'
            )

        offenders = []
        for tree in ('lambda', 'plugins'):
            for path in sorted((repo_root / tree).rglob('*.py')):
                if not is_first_party_source(path):
                    continue
                # errors='replace' so one non-UTF-8 vendored fixture cannot abort
                # the run with a UnicodeDecodeError that names neither the file
                # nor this invariant. A mojibake byte cannot spell either token.
                for lineno, line in enumerate(
                    path.read_text(encoding='utf-8', errors='replace').splitlines(),
                    start=1,
                ):
                    if 'SOURCE#' in line and 'BRAND_NAME' in line:
                        rel = path.relative_to(repo_root)
                        offenders.append(f'{rel}:{lineno}: {line.strip()}')

        assert not offenders, (
            'a SOURCE# partition is now derived from BRAND_NAME outside '
            'feedback_form_handler._form_source_pk:\n  '
            + '\n  '.join(offenders)
            + '\nThe write site in submit_form_feedback reasons that a pre-rename '
            'form is safe to leave on its old brand BECAUSE no other reader is '
            'brand-scoped. That reasoning now needs revisiting rather than this '
            'assertion relaxing.'
        )


class TestABrandlessFormIsAnchoredSoARenameCannotStrandIt:
    """A form with no stored brand must not be left depending on the env var.

    build_form_item writes 'brand_name': BRAND_NAME, so a form created while
    BRAND_NAME was unset is stored with ''. For that record BOTH sides of the
    partition — submit_form_feedback's `form.get('brand_name') or BRAND_NAME` and
    _form_source_pk's identical fallback — resolve through the live environment
    variable. They agree at any instant, so a same-instant test passes either
    way; what does not hold is the property the fix claims, that a submission
    stays in the partition the read queries for the WHOLE LIFE of the form.
    Rename the deployment and the pre-rename submissions are unreachable, which
    is exactly the stranding the write-site fix was chosen over.

    So the resolved brand is written back onto the form record once, and every
    read and write afterwards is anchored to a stored value.
    """

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Original')
    @patch('feedback_form_handler.sqs')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_submission_survives_a_rename_that_happens_after_it(
        self, mock_aggregates, mock_sqs, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """The case a same-instant test cannot see: submit against a form stored
        with brand_name '', THEN rename the deployment, then read the stats. The
        submission must still be found, which is only true if the form record was
        anchored to the brand the submission was written under."""
        stored_form = _form_with_legacy_brand(brand_name='')
        mock_aggregates.get_item.return_value = {'Item': dict(stored_form)}

        # The anchor is a real conditional write, so let it mutate the record the
        # subsequent read returns — that is the whole mechanism under test.
        def update_item(**kwargs):
            if kwargs['Key']['pk'].startswith('FORMSUBMITS#'):
                return {}  # the form's daily count (shared/form_submission_cap.py)
            stored_form['brand_name'] = kwargs['ExpressionAttributeValues'][':brand']
            mock_aggregates.get_item.return_value = {'Item': dict(stored_form)}
            return {}

        mock_aggregates.update_item.side_effect = update_item

        submit_response = _submit_to_form_123(
            feedback_form_handler, api_gateway_event, lambda_context, {'text': 'Collected before the rename', 'rating': 5},
        )
        assert submit_response['statusCode'] == 200

        enqueued = json.loads(mock_sqs.send_message.call_args.kwargs['MessageBody'])
        assert enqueued['brand_name'] == 'Acme Original'
        # A submission stored before 8.00.00, under pk = SOURCE#<brand_name>: the anchored brand keeps it reachable
        # until the re-key moves it (the brand partition is read beside SOURCE#feedback_form until the mark).
        partition = f"SOURCE#{enqueued['brand_name']}"
        stored_submission = {
            'feedback_id': enqueued['id'],
            'rating': enqueued['rating'],
            'source_channel': enqueued['source_channel'],
        }

        # The rename: nothing about the form or the stored feedback changes, only
        # the deployment's environment.
        with patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded'), patch(
            'feedback_form_handler.feedback_table',
            _fake_feedback_table({partition: [stored_submission]}),
        ):
            stats_response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert stats_response['statusCode'] == 200
        assert body['stats']['total_submissions'] == 1, (
            'a submission collected before the rename is unreachable to the '
            "form's own stats read — the form was never anchored to a brand, so "
            'both sides followed the environment variable when it moved'
        )

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Original')
    @patch('feedback_form_handler.sqs', new=MagicMock())
    @patch('feedback_form_handler.aggregates_table')
    def test_the_anchor_write_cannot_overwrite_a_brand_already_stored(
        self,
        mock_aggregates,
        api_gateway_event,
        lambda_context,
        feedback_form_handler,
    ):
        """Guarded by a condition, so a concurrent submission or an admin edit
        that got there first wins. Without the condition this backfill would be a
        blind write that could move a form's partition — the defect it exists to
        prevent."""
        kwargs = _anchor_update_kwargs(mock_aggregates, feedback_form_handler, api_gateway_event, lambda_context)

        assert 'attribute_not_exists(brand_name)' in kwargs['ConditionExpression']
        assert kwargs['ExpressionAttributeValues'][':empty'] == ''
        assert kwargs['ExpressionAttributeValues'][':brand'] == 'Acme Original'
        # UpdateItem is an upsert and attribute_not_exists(brand_name) is
        # satisfied by a MISSING item, so existence has to be required
        # separately or this write recreates a form someone just deleted.
        assert 'attribute_exists(sk)' in kwargs['ConditionExpression']
        # Nothing is asserted about the parentheses around the OR: DynamoDB binds
        # AND tighter than OR and an absent attribute compares false, so both
        # spellings behave identically and an assertion on the brackets could
        # only ever fail for reformatting. attribute_exists(sk) is the conjunct
        # that excludes a missing item, and that exclusion is proved against a
        # real table in TestTheAnchorCanOnlyEverUpdateAFormThatExists rather than
        # by matching a string here.

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Original')
    @patch('feedback_form_handler.sqs', new=MagicMock())
    @patch('feedback_form_handler.aggregates_table')
    def test_the_anchor_records_when_it_changed_the_form(
        self,
        mock_aggregates,
        api_gateway_event,
        lambda_context,
        feedback_form_handler,
    ):
        """brand_name is published by item_to_form and by the PUBLIC widget
        config, so the anchor changes what the management UI and the widget on a
        customer's site report. Every other write path here maintains updated_at
        (build_form_item sets it, update_form always appends it); a published
        field that moves with no timestamp is the kind of change nobody can
        account for six months later."""
        kwargs = _anchor_update_kwargs(mock_aggregates, feedback_form_handler, api_gateway_event, lambda_context)

        assert 'updated_at' in kwargs['UpdateExpression']
        # A real ISO-8601 instant, not a placeholder that only satisfies the
        # assertion above.
        datetime.fromisoformat(kwargs['ExpressionAttributeValues'][':now'])

    def test_the_brand_is_not_in_the_put_allowlist(
        self, feedback_form_handler
    ):
        """A deliberate decision, recorded as a test because the anchor makes the
        stored brand permanent and an obvious "fix" for that is to let PUT change
        it. It must not: brand_name is the input to _form_source_pk, so editing it
        moves where this form's stats read looks WITHOUT moving the submissions
        already written under the old value — the stranding this module's
        write/read agreement exists to prevent, triggered by hand. Correcting a
        brand needs a migration that rewrites the feedback partition too.

        UPDATABLE_FIELDS gates `PUT /feedback-forms/<id>`, which is Cognito
        AUTHENTICATED (lib/stacks/api-stack.ts passes authMethodOptions); the
        unauthenticated routes are config, submit and iframe. So this is not a
        leak test against the widget surface — brand_name IS published by
        item_to_widget_config and nothing here guards that."""
        assert 'brand_name' not in feedback_form_handler.UPDATABLE_FIELDS

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded')
    @patch('feedback_form_handler.sqs', new=MagicMock())
    @patch('feedback_form_handler.aggregates_table')
    def test_a_form_that_already_has_a_brand_is_not_rewritten(
        self,
        mock_aggregates,
        api_gateway_event,
        lambda_context,
        feedback_form_handler,
    ):
        """No write for a form that is already anchored: the backfill must not add
        a DynamoDB write to every submission on every form."""
        mock_aggregates.get_item.return_value = {'Item': _form_with_legacy_brand()}

        _submit_to_form_123(
            feedback_form_handler, api_gateway_event, lambda_context, {'text': 'Anything'},
        )

        # (the one write is the form's daily count, shared/form_submission_cap.py)
        assert _writes_besides_the_daily_count(mock_aggregates) == []

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Original')
    @patch('feedback_form_handler.sqs')
    @patch('feedback_form_handler.aggregates_table')
    def test_a_failed_anchor_does_not_fail_the_submission(
        self, mock_aggregates, mock_sqs, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """Best effort by design. The anchor makes future reads durable; the
        record being enqueued already carries the right brand either way, so
        losing a customer's feedback over it would be the worse outcome."""
        mock_aggregates.get_item.return_value = {
            'Item': _form_with_legacy_brand(brand_name='')
        }
        class Throttled(Exception):
            pass

        def update_item(**kwargs):
            # The form's daily count goes through (shared/form_submission_cap.py); the anchor fails.
            if not kwargs['Key']['pk'].startswith('FORMSUBMITS#'):
                raise Throttled('Throttled')
            return {}

        mock_aggregates.update_item.side_effect = update_item

        response, _ = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='POST',
            path='/feedback-forms/form-123/submit',
            path_params={'form_id': 'form-123'},
            body={'text': 'Feedback that must not be dropped'},
        )

        assert response['statusCode'] == 200
        enqueued = json.loads(mock_sqs.send_message.call_args.kwargs['MessageBody'])
        assert enqueued['brand_name'] == 'Acme Original'

    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', '')
    @patch('feedback_form_handler.sqs')
    @patch('feedback_form_handler.aggregates_table')
    def test_no_brand_anywhere_is_left_alone_and_still_agrees(
        self, mock_aggregates, mock_sqs, api_gateway_event, lambda_context,
        feedback_form_handler
    ):
        """Neither the form nor the deployment has a brand: there is nothing to
        anchor TO, so no write is made and both sides fall through to the
        processor's own default partition (SOURCE#feedback_form, from
        source_platform). Pinned because writing '' would be a pointless write,
        and because this is the one case where the partition comes from neither
        brand."""
        form = _form_with_legacy_brand(brand_name='')
        mock_aggregates.get_item.return_value = {'Item': dict(form)}

        response, _ = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='POST',
            path='/feedback-forms/form-123/submit',
            path_params={'form_id': 'form-123'},
            body={'text': 'Unbranded deployment'},
        )

        assert response['statusCode'] == 200
        assert _writes_besides_the_daily_count(mock_aggregates) == []

        enqueued = json.loads(mock_sqs.send_message.call_args.kwargs['MessageBody'])
        assert enqueued['brand_name'] == ''
        # The processor falls back to source_platform for an empty brand_name
        # (lambda/processor/handler.py: source_display = brand_name or
        # source_platform), which is the partition the read builds too.
        assert (
            [f"SOURCE#{enqueued['source_platform']}"]
            == feedback_form_handler._form_source_pks(form)
        )


class TestTheAnchorCanOnlyEverUpdateAFormThatExists:
    """The backfill must not be able to bring a deleted form back.

    DynamoDB's UpdateItem is an UPSERT, and `attribute_not_exists(brand_name)` is
    SATISFIED by an item that is not there at all — so a condition written only
    about brand_name lets the anchor CREATE the record it meant to amend. The
    window is real: `POST /feedback-forms/<id>/submit` is public and
    unauthenticated, so a widget on a customer's site can be mid-submission when
    an operator deletes the form, between this route's get_item and its anchor
    write. The role has UpdateItem on the aggregates table
    (`aggregatesTable.grantReadWriteData` in api-stack.ts), so nothing else stops
    it.

    What a resurrected record would cost is worse than the split the anchor
    prevents: it is a bare {pk, sk, brand_name, updated_at} stub, which
    list_forms renders as a nameless row whose own form_id is '' (so its delete
    and edit actions cannot address it), and — on the very route this change made
    honest — a deleted form goes back to answering 200 with total_submissions 0,
    because _load_form_for_query now finds an Item.

    Backed by a real (moto) table rather than a mock, because "UpdateItem creates
    the item" is DynamoDB's behaviour, not the handler's: asserting the condition
    string is what the sibling class does, and it cannot show that the string
    actually excludes this.
    """

    @staticmethod
    def _aggregates_table_that_loses_the_form_mid_request(table):
        """The real table, with the form deleted the instant it is read.

        Stands in for the race: get_item answers with the record submit_form_feedback
        is about to trust, and by the time the anchor writes, the DELETE has landed.
        Every call goes to the real table, so the condition is evaluated by
        DynamoDB and not by this test's idea of it.
        """
        racing = MagicMock()

        def get_item(**kwargs):
            response = table.get_item(**kwargs)
            table.delete_item(Key=kwargs['Key'])
            return response

        racing.get_item.side_effect = get_item
        racing.update_item.side_effect = table.update_item
        return racing

    @staticmethod
    def _table_with_a_brandless_form():
        table = pk_sk_table('test-aggregates-anchor')
        # A form created while BRAND_NAME was unset: build_form_item stores ''.
        table.put_item(Item={
            'pk': 'FEEDBACK_FORM',
            'sk': 'FORM#form-123',
            'form_id': 'form-123',
            'name': 'Product Form',
            'enabled': True,
            'brand_name': '',
        })
        return table

    @mock_aws
    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Original')
    @patch('feedback_form_handler.sqs')
    def test_a_form_deleted_mid_submission_is_not_written_back(
        self, mock_sqs, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """The delete wins, and the anchor is a no-op rather than a resurrection."""
        table = self._table_with_a_brandless_form()
        racing = self._aggregates_table_that_loses_the_form_mid_request(table)

        with patch('feedback_form_handler.aggregates_table', racing):
            response = _submit_to_form_123(
                feedback_form_handler, api_gateway_event, lambda_context, {'text': 'In flight when the form was deleted', 'rating': 5},
            )

        # The submission itself still succeeds: it was accepted before the delete
        # and its record already carries the brand, so dropping it would be the
        # worse outcome — the anchor has always been best effort.
        assert response['statusCode'] == 200
        assert mock_sqs.send_message.called

        assert 'Item' not in table.get_item(
            Key={'pk': 'FEEDBACK_FORM', 'sk': 'FORM#form-123'}
        ), (
            'the anchor upserted a deleted form back into existence — '
            'attribute_not_exists(brand_name) is satisfied by a missing item, so '
            'the condition has to require the item to exist as well'
        )

    @mock_aws
    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Original')
    @patch('feedback_form_handler.sqs', new=MagicMock())
    def test_the_stats_route_still_reports_that_form_as_gone(
        self, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """The consequence that matters to this change: a phantom record makes
        _load_form_for_query find an Item, so /stats answers 200 with
        total_submissions 0 for a deleted form — reopening the false zero this PR
        closed, for exactly the ids most likely to be read just after a delete."""
        table = self._table_with_a_brandless_form()
        racing = self._aggregates_table_that_loses_the_form_mid_request(table)

        with patch('feedback_form_handler.aggregates_table', racing):
            _submit_to_form_123(
                feedback_form_handler, api_gateway_event, lambda_context, {'text': 'In flight when the form was deleted'},
            )

        with patch('feedback_form_handler.aggregates_table', table), patch(
            'feedback_form_handler.feedback_table', _fake_feedback_table({})
        ):
            stats_response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert stats_response['statusCode'] == 404, (
            'a deleted form is answering the stats route again, which means the '
            'anchor recreated it'
        )
        assert 'total_submissions' not in body

    @mock_aws
    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Original')
    @patch('feedback_form_handler.sqs', new=MagicMock())
    def test_a_form_that_is_still_there_is_anchored_as_before(
        self, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """The boundary the existence check must not have crossed: requiring the
        item to exist is only correct if it still lets the ordinary brandless form
        be anchored. Over-tighten the condition and the backfill quietly stops
        working, which the failure it tolerates would hide."""
        table = self._table_with_a_brandless_form()

        with patch('feedback_form_handler.aggregates_table', table):
            response = _submit_to_form_123(
                feedback_form_handler, api_gateway_event, lambda_context, {'text': 'An ordinary submission', 'rating': 4},
            )

        assert response['statusCode'] == 200
        item = _stored_form_123(table)
        assert item['brand_name'] == 'Acme Original'
        # And the rest of the record is intact — an update, never a replacement.
        assert item['name'] == 'Product Form'
        assert item['enabled'] is True
        updated_at = item['updated_at']
        assert isinstance(updated_at, str)
        datetime.fromisoformat(updated_at)

    @mock_aws
    @patch('feedback_form_handler.PROCESSING_QUEUE_URL', 'https://sqs.example.com/queue')
    @patch('feedback_form_handler.BRAND_NAME', 'Acme Rebranded')
    @patch('feedback_form_handler.sqs', new=MagicMock())
    def test_a_form_whose_history_predates_its_anchor_reports_only_the_anchored_half(
        self, api_gateway_event, lambda_context, feedback_form_handler
    ):
        """The accepted limit of the fix, pinned so it is a decision and not a
        surprise.

        A form that was already collecting before its brand was resolved onto the
        record can have submissions in TWO SOURCE# partitions: the pre-fix write
        stamped the live BRAND_NAME, so a deployment renamed (or given a brand for
        the first time) mid-collection split them. The anchor pins the form to the
        brand live when it next receives a submission, and the stats read reports
        that partition only — the other half needs a migration that rewrites those
        records' pk, which is why UPDATABLE_FIELDS says so.

        This is NOT a regression: the same form reported the same half before this
        change. What the anchor adds is permanence, and permanence is the reason to
        assert the number rather than leave it incidental — if someone later
        teaches the read to cover the pre-anchor partition, this test is where the
        expected count changes, deliberately.
        """
        table = self._table_with_a_brandless_form()

        with patch('feedback_form_handler.aggregates_table', table):
            submit_response = _submit_to_form_123(
                feedback_form_handler, api_gateway_event, lambda_context, {'text': 'The submission that anchors the form', 'rating': 5},
            )
        assert submit_response['statusCode'] == 200

        anchored_brand = _stored_form_123(table)['brand_name']
        assert anchored_brand == 'Acme Rebranded'

        # The history: 7 submissions collected under the old brand, 2 under the
        # new one, all stamped by the pre-fix write from whatever BRAND_NAME held
        # at the time. Nine are stored; the form can only reach the anchored half.
        channel = 'form_form-123'
        history = {
            'SOURCE#Acme Classic': [
                {'feedback_id': f'old-{n}', 'rating': 4, 'source_channel': channel}
                for n in range(7)
            ],
            f'SOURCE#{anchored_brand}': [
                {'feedback_id': f'new-{n}', 'rating': 5, 'source_channel': channel}
                for n in range(2)
            ],
        }

        with patch('feedback_form_handler.aggregates_table', table), patch(
            'feedback_form_handler.feedback_table', _fake_feedback_table(history)
        ):
            stats_response, body = _get_form_stats(feedback_form_handler, api_gateway_event, lambda_context)

        assert stats_response['statusCode'] == 200
        assert body['stats']['total_submissions'] == 2, (
            'the stats read reports the anchored partition only — 2 of the 9 '
            'stored. Accepted deliberately (see the UPDATABLE_FIELDS comment): '
            'covering the pre-anchor partition means recording the prior brand '
            'and doubling the reads on a route that already pages a whole '
            'partition. If that changed, this expectation changes with it.'
        )


def _relative_luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(a: str, b: str) -> float:
    hi, lo = sorted((_relative_luminance(a), _relative_luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class TestDefaultTheme:
    """A form created without a theme gets the Kiro Light palette (E2E F6)."""

    def test_default_theme_is_the_kiro_light_palette(self, feedback_form_handler):
        theme = feedback_form_handler.DEFAULT_THEME
        assert (theme['primary_color'], theme['background_color'], theme['text_color']) == (
            '#8e48ff', '#ffffff', '#19161d')

    def test_the_white_start_label_passes_aa_on_the_default_primary(self, feedback_form_handler):
        # The widget's start/next buttons put a white label on the primary; the
        # old #3B82F6 default gave 3.68:1 and failed axe colour-contrast.
        assert _contrast('#ffffff', feedback_form_handler.DEFAULT_THEME['primary_color']) >= 4.5

    def test_a_new_form_without_a_theme_is_stored_with_it(self, feedback_form_handler):
        item = feedback_form_handler.build_form_item({'name': 'n'})
        assert item['theme']['primary_color'] == '#8e48ff'

    def test_the_old_tailwind_blue_is_not_the_default_but_a_stored_one_is_kept(self, feedback_form_handler):
        # E2E F7: #3B82F6 rendered as an off-palette swatch on five screens. It
        # must never come back as the default, and a form that stored it keeps it.
        assert feedback_form_handler.DEFAULT_THEME['primary_color'].lower() != '#3b82f6'
        item = feedback_form_handler.build_form_item({'name': 'n', 'theme': {'primary_color': '#3B82F6'}})
        assert item['theme']['primary_color'] == '#3B82F6'



def _written(mock_table: MagicMock) -> dict:
    """The attributes an UpdateItem set, by name (the handler writes them as ``#f<n> = :f<n>``)."""
    kwargs = mock_table.update_item.call_args.kwargs
    names, values = kwargs['ExpressionAttributeNames'], kwargs['ExpressionAttributeValues']
    return {names[name]: values[name.replace('#', ':')] for name in names if name.startswith('#f')}


def _headlines(definition: dict) -> dict:
    return {question['id']: question['headline'] for question in definition['questions']}


class TestTheFollowUpQuestionAndTheFormLanguage:
    """7.54.00 (a customer pilot) carried into schema version 2: a version 1 form's `text_question` heads the text step
    of a form with a rating (`question` heads the rating), `question` heads it when the rating is off, and its
    `language` is the form's primary language. Both are version 1 fields now, migrated on the way in
    (shared/forms_v2.py ``migrate_v1``): neither is stored or served as such, and the version 2 validator bounds
    and refuses them as the questions and the language they became."""

    @patch('feedback_form_handler.aggregates_table')
    def test_a_v1_create_migrates_both(self, mock_table, api_gateway_event, lambda_context, feedback_form_handler):
        _response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='POST', path='/feedback-forms',
            body={'name': 'Drop-off', 'question': 'Jak oceniasz?', 'text_question': 'Dlaczego rezygnujesz?',
                  'language': 'pl'},
        )

        stored = mock_table.put_item.call_args.kwargs['Item']
        assert (stored['schema_version'], stored['language'], stored['languages']) == (2, 'pl', ['pl'])
        assert _headlines(stored) == {'q_rating': {'pl': 'Jak oceniasz?'}, 'q_text': {'pl': 'Dlaczego rezygnujesz?'}}
        assert 'text_question' not in stored
        assert _headlines(body['form']) == _headlines(stored)

    def test_without_a_rating_the_question_heads_the_text_step(self, feedback_form_handler):
        item = feedback_form_handler.build_form_item(
            {'rating_enabled': False, 'question': 'Co zmienić?', 'text_question': 'unused', 'language': 'pl'})
        assert _headlines(item) == {'q_text': {'pl': 'Co zmienić?'}}

    def test_an_empty_follow_up_question_is_the_localized_tell_us_more(self, feedback_form_handler):
        item = feedback_form_handler.build_form_item({'question': 'Jak?', 'text_question': '', 'language': 'pl'})
        assert _headlines(item)['q_text'] == {'pl': fv2.TELL_US_MORE['pl']}

    @patch('feedback_form_handler.feedback_table', _fake_feedback_table({}))
    @patch('feedback_form_handler.aggregates_table')
    def test_a_v1_update_of_a_v1_form_writes_it_back_as_v2(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler,
    ):
        mock_table.get_item.return_value = {'Item': {
            'pk': 'FEEDBACK_FORM', 'sk': 'FORM#form-123', 'form_id': 'form-123', 'rating_enabled': True,
            'question': 'Wie war es?', 'text_question': 'Warum?'}}
        mock_table.update_item.return_value = {'Attributes': {'form_id': 'form-123'}}

        response, _body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='PUT', path='/feedback-forms/form-123', path_params={'form_id': 'form-123'},
            body={'text_question': 'Was sollen wir ändern?', 'language': 'de'},
        )

        assert response['statusCode'] == 200
        written = _written(mock_table)
        assert (written['schema_version'], written['language']) == (2, 'de')
        assert _headlines(written) == {'q_rating': {'de': 'Wie war es?'}, 'q_text': {'de': 'Was sollen wir ändern?'}}
        removed = mock_table.update_item.call_args.kwargs['UpdateExpression'].split(' REMOVE ')[1]
        names = mock_table.update_item.call_args.kwargs['ExpressionAttributeNames']
        assert {names[name.strip()] for name in removed.split(',')} == {'rating_enabled', 'question', 'text_question'}

    @patch('feedback_form_handler.aggregates_table')
    def test_on_a_v2_form_the_follow_up_question_is_refused_and_nothing_is_written(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler,
    ):
        stored = feedback_form_handler.build_form_item({'question': 'Q?'}, form_id='form-123')
        mock_table.get_item.return_value = {'Item': stored}

        response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='PUT', path='/feedback-forms/form-123', path_params={'form_id': 'form-123'},
            body={'text_question': 'Why?'},
        )

        assert (response['statusCode'], body['error']) == (
            400, 'text_question is a version 1 field and this form uses questions: edit questions')
        mock_table.update_item.assert_not_called()

    @pytest.mark.parametrize('language', fv2.FORM_LOCALES)
    def test_every_app_locale_is_a_form_language(self, language, feedback_form_handler):
        assert feedback_form_handler.build_form_item({'language': language})['language'] == language

    @pytest.mark.parametrize('bad', ['', 'xx', 'pl-PL', 'PL', None, 7])
    def test_a_v1_language_the_app_does_not_have_is_the_deployments(self, bad, feedback_form_handler):
        """D15: '' (7.54.00's "the visitor's browser") and anything else unknown become the deployment's language,
        which the author confirms in the builder (`language_assumed` on a stored version 1 form)."""
        item = feedback_form_handler.build_form_item({'language': bad})
        assert item['language'] == feedback_form_handler.DEFAULT_FORM_LANGUAGE

    @patch('feedback_form_handler.aggregates_table')
    def test_a_v2_language_the_app_does_not_have_is_refused_by_name(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler,
    ):
        definition = fv2.migrate_v1(dict(fv2.V1_DEFAULTS), 'en')
        response, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='POST', path='/feedback-forms', body={'name': 'n', **definition, 'language': 'pl-PL'},
        )

        assert (response['statusCode'], body['error']) == (
            400, 'language must be one of: en, es, fr, de, pt, ja, zh, ko, pl')
        mock_table.put_item.assert_not_called()

    def test_the_follow_up_question_has_the_headline_bound(self, feedback_form_handler):
        at_limit = 'q' * fv2.HEADLINE_CHARS
        assert fv2.HEADLINE_CHARS == 500
        item = feedback_form_handler.build_form_item({'text_question': at_limit, 'language': 'pl'})
        assert _headlines(item)['q_text'] == {'pl': at_limit}

        with pytest.raises(feedback_form_handler.ValidationError) as refused:
            feedback_form_handler.build_form_item({'text_question': 'q' * 501, 'language': 'pl'})
        assert str(refused.value) == 'questions[1].headline.pl must be at most 500 characters'

    @patch('feedback_form_handler.aggregates_table')
    def test_the_public_config_serves_a_stored_v1_form_migrated(
        self, mock_table, api_gateway_event, lambda_context, feedback_form_handler,
    ):
        mock_table.get_item.return_value = {'Item': {
            'form_id': 'form-123', 'enabled': True, 'rating_enabled': True, 'question': 'Jak oceniasz?',
            'text_question': 'Dlaczego?', 'language': 'pl',
        }}

        _, body = call_route(
            feedback_form_handler.lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/feedback-forms/form-123/config', path_params={'form_id': 'form-123'},
        )

        config = body['config']
        assert (config['schema_version'], config['language'], config['language_assumed']) == (2, 'pl', False)
        assert _headlines(config) == {'q_rating': {'pl': 'Jak oceniasz?'}, 'q_text': {'pl': 'Dlaczego?'}}
        assert 'text_question' not in config

    def test_the_languages_are_the_apps_locales(self):
        """FORM_LOCALES is the frontend's `supportedLanguages`, in its order, which the widget's STRINGS and the
        builder's language list follow (feedbackWidget.test.ts pins the widget side)."""
        path = Path(__file__).resolve().parents[3] / 'frontend' / 'src' / 'i18n' / 'languages.ts'
        if not path.is_file():
            pytest.skip('frontend/src/i18n/languages.ts not present in this tree')
        declared = re.search(r'supportedLanguages = \[([^\]]*)\]', path.read_text(encoding='utf-8'))
        assert declared, 'supportedLanguages not found in languages.ts: renamed or reformatted?'
        assert re.findall(r"'([a-z]+)'", declared.group(1)) == list(fv2.FORM_LOCALES)
