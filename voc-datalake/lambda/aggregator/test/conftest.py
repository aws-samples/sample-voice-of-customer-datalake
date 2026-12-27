"""Shared pytest fixtures for aggregator tests."""
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from aggregator.test.aggregator_fixtures import to_stream_image


def pytest_configure(config):
    config.addinivalue_line(
        'markers',
        'real_watermark: run the real earliest-date watermark write in record_handler',
    )
    config.addinivalue_line(
        'markers',
        "real_source_counters_from: run the real per-source counters' start row write in record_handler",
    )


@pytest.fixture(autouse=True)
def _no_dedupe_table_unless_a_test_names_one(monkeypatch):
    """Pin `IDEMPOTENCY_TABLE` to unset, the default these suites are written against.

    The module reads it at import, so its value otherwise depends on which other
    package's conftest ran first — `processor/test/conftest.py` sets the variable for
    its own suite, and a combined run (`lambda/aggregator lambda/processor`) made the
    batch tests here take the dedupe-transaction path. Tests that exercise dedupe
    patch the name themselves, after this.
    """
    from aggregator import handler

    monkeypatch.setattr(handler, 'IDEMPOTENCY_TABLE', '')


@pytest.fixture(autouse=True)
def _every_workspace_is_active(monkeypatch):
    """Every workspace a record names is active, unless a test restores the real check (test_workspace_status.py):
    the suites here have no voc-workspaces table, and the status read has its own tests."""
    from aggregator import handler

    monkeypatch.setattr(handler, 'workspace_active', lambda _scope: True)


@pytest.fixture(autouse=True)
def _earliest_date_watermark(request, monkeypatch):
    """Stub the earliest-date watermark write unless a test opts in.

    `record_handler` lowers the watermark on every INSERT with one extra
    `update_item` on the aggregates table. The suites here read EVERY
    `update_item` call as a counter or average write (see `_writes`), so the
    watermark has its own tests (`real_watermark`) instead of leaking into theirs.
    `lower_earliest_date` also memoises per container; reset both ways.
    """
    from aggregator import handler
    from shared.data_version import BatchBump

    handler._known_earliest_date = None
    # A fresh batch counter per test: marks another test left are never flushed into this one's data_version.
    monkeypatch.setattr(handler, 'data_changed', BatchBump(handler.bump_data_version))
    if request.node.get_closest_marker('real_watermark') is None:
        monkeypatch.setattr(handler, 'lower_earliest_date', lambda _date: None)
    yield
    handler._known_earliest_date = None


@pytest.fixture(autouse=True)
def _source_counters_from_row(request, monkeypatch):
    """Stub the per-source counters' start row (8.00.00, `mark_source_counters_from`) unless a test opts in: it is one
    more `update_item` on the aggregates table at a scope's first INSERT, which the suites here would read as a counter
    write. It memoises per container; reset both ways."""
    from aggregator import handler

    handler._known_source_counters_from.clear()
    if request.node.get_closest_marker('real_source_counters_from') is None:
        monkeypatch.setattr(handler, 'mark_source_counters_from', lambda: None)
    yield
    handler._known_source_counters_from.clear()

# NO FIXTURE HERE SAYS WHICH DEPLOY WROTE IT, and that is the point. Whether an
# item's insert ran before the persona axis moved is not a property of the item at
# all — it is whether the archetype row its decrement names EXISTS, which
# `update_counter` reports back and a test arranges on the table. See
# `_reverse_a_pre_deploy_persona_row`.


@pytest.fixture
def mock_aggregates_table():
    """Create a mock DynamoDB aggregates table."""
    table = MagicMock()
    table.update_item.return_value = {}
    table.get_item.return_value = {}
    return table


@pytest.fixture
def sample_feedback_item():
    """Sample feedback item from DynamoDB stream."""
    return {
        'pk': 'SOURCE#webscraper',
        'sk': 'FEEDBACK#abc123',
        'feedback_id': 'abc123',
        'date': '2025-01-15',
        'source_platform': 'webscraper',
        'category': 'product_quality',
        'sentiment_label': 'positive',
        'sentiment_score': Decimal('0.85'),
        'urgency': 'low',
        # Both persona fields, because the processor writes both — and the metrics
        # axis buckets by the ARCHETYPE (`persona_type`), so a fixture carrying
        # only a name would agree with the aggregator about a field production
        # rarely produces. See test_persona_field_lockstep.py.
        'persona_name': 'Happy Customer',
        'persona_type': 'advocate',
    }


@pytest.fixture
def sample_urgent_feedback_item():
    """Sample urgent feedback item."""
    return {
        'pk': 'SOURCE#webscraper',
        'sk': 'FEEDBACK#urgent123',
        'feedback_id': 'urgent123',
        'date': '2025-01-15',
        'source_platform': 'webscraper',
        'category': 'customer_support',
        'sentiment_label': 'negative',
        'sentiment_score': Decimal('-0.75'),
        'urgency': 'high',
        'persona_name': 'Frustrated Customer',
        'persona_type': 'churn_risk',
    }


@pytest.fixture
def sample_anonymous_feedback_item():
    """The shape of nearly every item this platform really ingests.

    An archetype and NO name: the enrichment contract declares `persona.name` as
    "string or null", the corpus is scraped reviews and mostly anonymous form
    submissions, and the processor strips None before writing — so an anonymous item
    arrives with no `persona_name` key at all. Bucketing the persona axis by that
    field put 99.97% of a 6,239-item corpus in one `Unknown` bucket, which is why
    the axis buckets by `persona_type`. A fixture, because the two fixtures above
    both carry a name and so cannot tell the two fields apart.

    Also the shape that shows the pre-deploy fallback is not triggered by an item's
    PERSONA SHAPE: an anonymous item written before the axis moved looks exactly like
    this one, and its insert still counted it under the old default. What separates
    them is whether the archetype row exists, which is a fact about the table.
    """
    return {
        'pk': 'SOURCE#webscraper',
        'sk': 'FEEDBACK#anon1',
        'feedback_id': 'anon1',
        'date': '2025-01-15',
        'source_platform': 'webscraper',
        'category': 'delivery',
        'sentiment_label': 'negative',
        'sentiment_score': Decimal('-0.4'),
        'urgency': 'low',
        'persona_type': 'churn_risk',
    }


@pytest.fixture
def sample_pre_deploy_feedback_item():
    """An old image arranged so the two persona derivations name DIFFERENT rows.

    A `persona_name` and no `persona_type`, which is what lets a test see WHICH row a
    write went to — an item carrying both cannot, because then only the value differs
    and not the derivation.

    ⚠️ THIS IS NOT "THE PRE-DEPLOY SHAPE", and reading it as one is a mistake this
    fixture has invited before. `processor/handler.py` has written both persona fields
    since the initial commit, so the axis move changed only the READER: a real
    pre-deploy item usually carries a `persona_type` too, the dominant one being
    `sample_anonymous_feedback_item`'s shape exactly. Nothing on an item says which
    deploy inserted it, which is why the fallback triggers on the archetype ROW being
    absent instead — a fact about the table, arranged per test.

    The subject of TestAPreDeployImageIsReversedOnTheRowItsInsertCreated in
    test_handler.py — the only case in which the reversal reads the old field, and
    the reason it may.
    """
    return {
        'pk': 'SOURCE#webscraper',
        'sk': 'FEEDBACK#legacy1',
        'feedback_id': 'legacy1',
        'date': '2025-01-15',
        'source_platform': 'webscraper',
        'category': 'delivery',
        'sentiment_label': 'neutral',
        # No `sentiment_score`. `apply_feedback` writes the running average only for
        # a scored item, so leaving it off keeps this fixture's writes to the
        # counters — which is all its tests are about — without an average write
        # needing to be filtered out of every assertion.
        'urgency': 'low',
        'persona_name': 'Veronica Chen',
    }


@pytest.fixture
def sample_dynamodb_stream_record(sample_feedback_item):
    """Create a sample DynamoDB stream record (the item in DynamoDB's wire format)."""
    return {
        'eventName': 'INSERT',
        'dynamodb': {
            'NewImage': to_stream_image(sample_feedback_item)
        }
    }


@pytest.fixture
def lambda_context():
    """Create a mock Lambda context."""
    context = MagicMock()
    context.function_name = 'test-aggregator'
    context.memory_limit_in_mb = 256
    context.invoked_function_arn = 'arn:aws:lambda:us-east-1:123456789:function:test-aggregator'
    context.aws_request_id = 'test-request-id-67890'
    return context
