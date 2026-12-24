"""(7.617.00) Fable 5.2's price read from the AWS Price List at deploy (custom_resources/fable_price/,
lib/stacks/engineering-fable-price.ts; voc-lead's rulings of 12-18).

The parser reads the Mac VoC's raw rows (fixtures/fable-price-rows-2026-12-18.json: 10 rows of us-west-2, as the API
returns them): the four global standard parts, never the in-region rows nor the 1-hour cache write. The prefix of a
usage type is taken as found (the region is held by ``regionCode``). A failed read never fails the deploy, keeps the
last good read and says whether a new read can change it; the record and the notice stay small whatever the answer.
Fake clients throughout: no network, no AWS call.
"""
from __future__ import annotations

import _pydecimal
import copy
import json
import logging
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from custom_resources.fable_price import fable_price as resource

FIXTURE = Path(__file__).resolve().parent / 'fixtures' / 'fable-price-rows-2026-12-18.json'
REGION = 'us-west-2'
FABLE = 'global.anthropic.claude-fable-5-2'
NAME = 'Claude Fable 5.2'
PARAMETER = '/voc/engineering-fable/price-read'
DEFAULT = {'input': '8', 'output': '40', 'cacheRead': '0.2', 'cacheWrite': '10'}
PUBLISHED = '2026-12-18T21:30:14Z'
#: The one GetProducts request the handler sends: the service, the region, the model and on-demand inference.
PRODUCTS_REQUEST = {'ServiceCode': 'AmazonBedrockFoundationModels', 'FormatVersion': 'aws_v1', 'MaxResults': 100,
                    'Filters': [{'Type': 'TERM_MATCH', 'Field': 'regionCode', 'Value': REGION},
                                {'Type': 'TERM_MATCH', 'Field': 'model', 'Value': NAME},
                                {'Type': 'TERM_MATCH', 'Field': 'feature', 'Value': 'On-demand Inference'}]}


def _rows() -> list[dict[str, Any]]:
    """The Mac VoC's rows, each whole (``product`` and ``terms``), a fresh copy each time."""
    return copy.deepcopy(json.loads(FIXTURE.read_text(encoding='utf-8'))['rows'])


def _texts(rows: list[dict[str, Any]]) -> list[str]:
    """The rows as GetProducts answers them: each a JSON string."""
    return [json.dumps(row) for row in rows]


def _parsed(rows: list[dict[str, Any]], region: str = REGION) -> dict[str, str] | str:
    """The parts ``parse_rows`` reads, or the why of its ``ReadFailed`` (so a test asserts on either)."""
    try:
        return resource.parse_rows(_texts(rows), region, NAME)[0]
    except resource.ReadFailed as failed:
        return failed.why


def _row(rows: list[dict[str, Any]], usage_type: str) -> dict[str, Any]:
    return next(row for row in rows if row['product']['attributes']['usagetype'] == usage_type)


def _dimension(row: dict[str, Any]) -> dict[str, Any]:
    term = next(iter(row['terms']['OnDemand'].values()))
    return next(iter(term['priceDimensions'].values()))


class AwsError(Exception):
    """botocore's ``ClientError`` shape (the handler reads ``response`` only)."""

    def __init__(self, code: str) -> None:
        super().__init__(f'An error occurred ({code})')
        self.response = {'Error': {'Code': code, 'Message': code}}


class FakePricing:
    """GetProducts: ``pages`` answered in turn (each a list of rows, or an exception raised); every request recorded.
    ``endless``: every answer has a NextToken (a fake that raises past ``limit`` calls, so a loop never runs on)."""

    def __init__(self, pages: list[Any], *, endless: bool = False, limit: int = 10) -> None:
        self.pages, self.endless, self.limit = pages, endless, limit
        self.calls: list[dict[str, Any]] = []

    def get_products(self, **request: Any) -> dict[str, Any]:
        self.calls.append(request)
        if len(self.calls) > self.limit:
            raise AssertionError('the read did not stop')
        page = self.pages[min(len(self.calls) - 1, len(self.pages) - 1)]
        if isinstance(page, BaseException):
            raise page
        more = self.endless or len(self.calls) < len(self.pages)
        return {'FormatVersion': 'aws_v1', 'PriceList': page, **({'NextToken': f't{len(self.calls)}'} if more else {})}


class FakeSsm:
    """GetParameter of the record: ``value`` (the last record's JSON), or an exception raised; calls recorded."""

    def __init__(self, value: Any) -> None:
        self.value = value
        self.calls: list[str] = []

    def get_parameter(self, *, Name: str) -> dict[str, Any]:
        self.calls.append(Name)
        if isinstance(self.value, BaseException):
            raise self.value
        return {'Parameter': {'Name': Name, 'Value': self.value}}


def _event(request: str = 'Create', **properties: str) -> dict[str, Any]:
    return {'RequestType': request, 'ResourceProperties': {
        'region': REGION, 'partition': 'aws', 'model': FABLE, 'recordParameter': PARAMETER, 'release': '7.617.0',
        **properties}}


class FakeContext:
    """The Lambda context's time left: ``seconds`` in turn, the last one kept."""

    def __init__(self, *seconds: float) -> None:
        self.seconds = list(seconds)

    def get_remaining_time_in_millis(self) -> int:
        return int((self.seconds.pop(0) if len(self.seconds) > 1 else self.seconds[0]) * 1000)


def _deployed[T](call: Callable[[], T]) -> T:
    """What ``call`` returns, for any call that must never fail the deploy (the handler, its record's read, the last
    good read); any exception is a failed deploy, failed at this assertion (past the property checks, nothing may fail
    the deploy: voc-lead, 12-18)."""
    try:
        return call()
    except Exception as error:  # noqa: BLE001 - every exception here is the failure this asserts against
        pytest.fail(f'a failed deploy: {error!r}')


def _handled(event: dict[str, Any], pricing_factory: Callable[[str], Any], ssm_factory: Callable[[str], Any],
             context: object = None, function_region: str = REGION) -> dict[str, Any]:
    """The handler's answer to ``event``, through ``_deployed``."""
    return _deployed(lambda: resource.handler(event, context, pricing_factory=pricing_factory, ssm_factory=ssm_factory,
                                              function_region=function_region))


def _run(pricing: FakePricing, ssm: FakeSsm | None = None, request: str = 'Create', context: object = None,
         **properties: str) -> tuple[dict[str, Any], str, list[str]]:
    """The handler's record, notice and the regions its pricing client was built for."""
    built: list[str] = []
    store = ssm or FakeSsm(AwsError('ParameterNotFound'))

    def pricing_factory(region: str) -> FakePricing:
        built.append(region)
        return pricing

    answer = _handled(_event(request, **properties), pricing_factory, lambda _region: store, context)
    data = answer['Data']
    return json.loads(data['record']), data['notice'], built


def test_parses_the_four_global_standard_rows_of_the_fixture() -> None:
    parts, published = resource.parse_rows(_texts(_rows()), REGION, NAME)
    assert parts == {'input': '8', 'output': '40', 'cacheRead': '0.2', 'cacheWrite': '10'}
    assert published == PUBLISHED


def test_a_read_records_the_parts_the_region_and_when_they_were_published() -> None:
    record, notice, built = _run(FakePricing([_texts(_rows())]))
    assert record == {'status': 'read', 'why': '', 'lasting': False, 'region': REGION, 'published': PUBLISHED,
                      'prices': {FABLE: {'input': '8', 'output': '40', 'cacheRead': '0.2', 'cacheWrite': '10'}}}
    assert built == ['us-east-1']
    assert notice == ("Read Fable 5.2's Price List price in us-west-2 (published 2026-12-18T21:30:14Z): input 8, "
                      'output 40, cache read 0.2, cache write 10 USD per million tokens. Readiness\'s "Fable 5.2 '
                      'price" check (in each automation\'s Set up drawer, under "Before it can run") says what the '
                      'runtime prices Fable 5.2 at and what, if anything, to do.')


def test_the_resource_keeps_one_physical_id_per_region() -> None:
    # (an id that changed on an Update would make CloudFormation replace the resource and send a Delete for the old)
    for request in ('Create', 'Update'):
        answer = _handled(_event(request), lambda _r: FakePricing([_texts(_rows())]),
                          lambda _r: FakeSsm(AwsError('ParameterNotFound')))
        assert answer['PhysicalResourceId'] == 'fable-price-us-west-2'


def test_leaves_the_in_region_rows_and_the_1h_cache_write_out() -> None:
    # (the fixture's ten rows: the four global parts, the 1h global cache write, and five in-region rows, each 10% more)
    rows = _rows()
    usage_types = {row['product']['attributes']['usagetype'] for row in rows}
    assert {'USW2-MP:USW2_input_tokens_standard-Units', 'USW2-MP:USW2_cache_write_tokens_1h_global_standard-Units'
            } <= usage_types
    kept = [usage for usage in usage_types if resource.USAGE_TYPE.match(usage)]
    assert sorted(kept) == sorted(f'USW2-MP:USW2_{part}_tokens_global_standard-Units'
                                  for part in ('input', 'output', 'cache_read', 'cache_write'))


def test_takes_the_usage_types_prefix_as_found_in_another_region() -> None:
    # (the fixture moved to us-east-1 under another billing code: the same parts read)
    rows = _rows()
    for row in rows:
        attributes = row['product']['attributes']
        attributes['regionCode'] = 'us-east-1'
        attributes['usagetype'] = attributes['usagetype'].replace('USW2', 'USE1')
    assert _parsed(rows, 'us-east-1') == DEFAULT


def test_a_prefix_that_differs_on_its_two_sides_is_no_row() -> None:
    rows = _rows()
    row = _row(rows, 'USW2-MP:USW2_output_tokens_global_standard-Units')
    row['product']['attributes']['usagetype'] = 'USW2-MP:USE1_output_tokens_global_standard-Units'
    with pytest.raises(resource.ReadFailed, match='no global standard output row'):
        resource.parse_rows(_texts(rows), REGION, NAME)


def test_rows_of_another_region_or_feature_are_left_out() -> None:
    rows = _rows()
    for row in rows:
        row['product']['attributes']['regionCode'] = 'eu-west-1'
    with pytest.raises(resource.ReadFailed, match=r'no Price List rows for Claude Fable 5\.2 in us-west-2'):
        resource.parse_rows(_texts(rows), REGION, NAME)
    other = _rows()
    _row(other, 'USW2-MP:USW2_input_tokens_global_standard-Units')['product']['attributes']['feature'] = 'Batch'
    with pytest.raises(resource.ReadFailed, match='no global standard input row'):
        resource.parse_rows(_texts(other), REGION, NAME)


@pytest.mark.parametrize('model', ['Another model', 'Claude Fable 5.1', 'Claude Fable 5.2 Long Context'],
                         ids=['another', 'nearest', 'suffixed'])
def test_rows_of_another_model_are_left_out(model: str) -> None:
    # (the request's model filter aside: the parser holds the model too, exactly: Fable 5, 5.1 and 5.2 rows share the
    # service code and shape, so the nearest neighbour, or a name that only starts with Fable 5.2's, is the likely
    # mistake)
    rows = _rows()
    for row in rows:
        row['product']['attributes']['model'] = model
    with pytest.raises(resource.ReadFailed, match=r'no Price List rows for Claude Fable 5\.2 in us-west-2'):
        resource.parse_rows(_texts(rows), REGION, NAME)


def test_a_usage_type_with_more_after_units_is_no_row() -> None:
    rows = _rows()
    row = _row(rows, 'USW2-MP:USW2_output_tokens_global_standard-Units')
    row['product']['attributes']['usagetype'] = 'USW2-MP:USW2_output_tokens_global_standard-Units_1h'
    with pytest.raises(resource.ReadFailed, match='no global standard output row'):
        resource.parse_rows(_texts(rows), REGION, NAME)


def test_a_pricing_client_that_cannot_be_built_never_fails_the_deploy() -> None:
    def pricing_factory(_region: str) -> FakePricing:
        raise RuntimeError('no client')

    answer = _handled(_event(), pricing_factory, lambda _region: FakeSsm(AwsError('ParameterNotFound')))
    record = json.loads(answer['Data']['record'])
    assert (record['status'], record['why'], record['lasting']) == ('failed', 'RuntimeError', False)


INPUT = 'USW2-MP:USW2_input_tokens_global_standard-Units'
#: A text the tests' ``too_deep`` fixture makes the JSON parser take as nested too deep (a defence: a real one would be
#: past the 4 KB a parameter holds).
TOO_DEEP = '[[[[nested too deep]]]]'


@pytest.fixture
def too_deep(monkeypatch: pytest.MonkeyPatch) -> str:
    """``TOO_DEEP``, a text the JSON parser takes as nested too deep (the shared injection)."""
    from engineering.runtime.test.test_engineering_price_read import inject_too_deep

    return inject_too_deep(monkeypatch, TOO_DEEP)


def _raised(call: Any) -> object:
    """What ``call()`` raises, else None (so a test compares it at an assertion, never as an error)."""
    try:
        call()
    except Exception as error:  # noqa: BLE001 - which one is the assertion
        return error
    return None


def _unit(row: dict[str, Any]) -> None:
    _dimension(row)['unit'] = '1K tokens'


def _currency(row: dict[str, Any]) -> None:
    _dimension(row)['pricePerUnit'] = {'CNY': '57.0'}


def _two_currencies(row: dict[str, Any]) -> None:
    _dimension(row)['pricePerUnit']['CNY'] = '57.0'


def _tiers(row: dict[str, Any]) -> None:
    term = next(iter(row['terms']['OnDemand'].values()))
    term['priceDimensions']['second'] = {**_dimension(row), 'beginRange': '1000'}


def _tier_range(row: dict[str, Any]) -> None:
    _dimension(row)['endRange'] = '1000'


def _tier_start(row: dict[str, Any]) -> None:
    _dimension(row)['beginRange'] = '1000'


def _two_terms(row: dict[str, Any]) -> None:
    terms = row['terms']['OnDemand']
    terms['second'] = copy.deepcopy(next(iter(terms.values())))


def _price(value: str) -> Any:
    def change(row: dict[str, Any]) -> None:
        _dimension(row)['pricePerUnit']['USD'] = value
    return change


@pytest.mark.parametrize(('change', 'said'), [
    (_unit, "per '1K tokens'"),
    (_currency, 'not USD alone'),
    (_two_currencies, 'not USD alone'),
    (_tiers, 'tiered'),
    (_tier_range, "to '1000'"),
    (_tier_start, "from '1000'"),
    (_two_terms, '2 on-demand terms'),
    (_price('0'), "priced at '0'"),
    (_price('-8'), "priced at '-8'"),
    (_price('NaN'), "priced at 'NaN'"),
    (_price('1000.01'), "priced at '1000.01'"),
    (_price('8.0000000000001'), "priced at '8.0000000000001'"),
    (_price('eight'), 'not a number'),
], ids=['unit', 'currency', 'two-currencies', 'tiers', 'tier-range', 'tier-start', 'two-terms', 'zero', 'negative',
        'nan', 'over-1000', '13-digits', 'not-a-number'])
def test_a_row_off_its_shape_reads_nothing_and_lasts(change: Any, said: str) -> None:
    rows = _rows()
    change(_row(rows, INPUT))
    with pytest.raises(resource.ReadFailed, match=said) as failed:
        resource.parse_rows(_texts(rows), REGION, NAME)
    assert failed.value.lasting is True


def test_twelve_digits_and_the_cap_itself_are_read() -> None:
    rows = _rows()
    _dimension(_row(rows, INPUT))['pricePerUnit']['USD'] = '8.000000000001'
    _dimension(_row(rows, 'USW2-MP:USW2_output_tokens_global_standard-Units'))['pricePerUnit']['USD'] = '1000'
    assert _parsed(rows) == {'input': '8.000000000001', 'output': '1000', 'cacheRead': '0.2', 'cacheWrite': '10'}


def test_two_rows_for_one_part_read_nothing() -> None:
    rows = _rows()
    rows.append(copy.deepcopy(_row(rows, INPUT)))
    with pytest.raises(resource.ReadFailed, match='two rows for input'):
        resource.parse_rows(_texts(rows), REGION, NAME)


def test_a_missing_output_row_reads_nothing_and_a_missing_cache_row_is_left_out() -> None:
    rows = [row for row in _rows()
            if row['product']['attributes']['usagetype'] != 'USW2-MP:USW2_output_tokens_global_standard-Units']
    with pytest.raises(resource.ReadFailed, match='no global standard output row'):
        resource.parse_rows(_texts(rows), REGION, NAME)
    cacheless = [row for row in _rows()
                 if row['product']['attributes']['usagetype'] != 'USW2-MP:USW2_cache_read_tokens_global_standard-Units']
    parts, _ = resource.parse_rows(_texts(cacheless), REGION, NAME)
    assert parts == {'input': '8', 'output': '40', 'cacheWrite': '10'}


def test_a_region_with_no_rows_is_a_failed_read_and_never_a_failed_deploy() -> None:
    record, notice, _ = _run(FakePricing([[]]))
    assert (record['status'], record['why'], record['lasting'], record['prices']) == (
        'failed', 'no Price List rows for Claude Fable 5.2 in us-west-2', True, {})
    # (what to do, here nothing, is readiness's to say: it knows the default and the operator's row)
    assert notice == ("The Price List read of Fable 5.2's price in us-west-2 failed (no Price List rows for Claude "
                      f'Fable 5.2 in us-west-2). {resource.COUNTED}')


@pytest.mark.parametrize('failure', [AwsError('AccessDeniedException'), AwsError('ThrottlingException'),
                                     TimeoutError('read timeout'), ConnectionError('endpoint')],
                         ids=['denied', 'throttled', 'timeout', 'endpoint'])
def test_a_failed_call_never_fails_the_deploy(failure: Exception) -> None:
    record, _, _ = _run(FakePricing([failure]))
    code = failure.response['Error']['Code'] if isinstance(failure, AwsError) else type(failure).__name__
    assert (record['status'], record['why'], record['lasting']) == ('failed', f'GetProducts: {code}', False)


def test_a_failed_read_keeps_the_last_good_one() -> None:
    last = {'status': 'read', 'why': '', 'region': REGION, 'published': '2027-01-05T10:00:00Z',
            'prices': {FABLE: {'input': '9', 'output': '45', 'cacheRead': '0.2', 'cacheWrite': '10'}}}
    ssm = FakeSsm(json.dumps(last))
    record, notice, _ = _run(FakePricing([AwsError('ThrottlingException')]), ssm, 'Update')
    assert ssm.calls == [PARAMETER]
    assert record == {**last, 'status': 'failed', 'why': 'GetProducts: ThrottlingException', 'lasting': False}
    assert notice == ("The Price List read of Fable 5.2's price in us-west-2 failed (GetProducts: "
                      'ThrottlingException). The last good read (published 2027-01-05T10:00:00Z) is kept: input 9, '
                      f'output 45, cache read 0.2, cache write 10 USD per million tokens. {resource.COUNTED}')


def test_a_failed_read_logs_whether_a_good_read_is_kept(caplog: pytest.LogCaptureFixture) -> None:
    # (said after the record's read: a record it cannot read keeps nothing, and the log says so)
    last = {'status': 'read', 'why': '', 'region': REGION, 'published': PUBLISHED, 'prices': {FABLE: DEFAULT}}
    with caplog.at_level(logging.WARNING):
        _run(FakePricing([AwsError('ThrottlingException')]), FakeSsm(json.dumps(last)), 'Update')
    assert 'Fable price not read in us-west-2 (GetProducts: ThrottlingException): the last good read is kept' in (
        caplog.text)
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        _run(FakePricing([AwsError('ThrottlingException')]), FakeSsm(AwsError('AccessDeniedException')), 'Update')
    assert 'Fable price not read in us-west-2 (GetProducts: ThrottlingException): no good read is kept' in caplog.text


def test_a_last_good_read_is_kept_through_a_second_failure() -> None:
    # (the stored record is itself a failure that kept a read: its prices are kept again, never dropped)
    last = {'status': 'failed', 'why': 'GetProducts: ThrottlingException', 'lasting': False, 'region': REGION,
            'published': '2027-01-05T10:00:00Z', 'prices': {FABLE: {'input': '9', 'output': '45'}}}
    record, _, _ = _run(FakePricing([AwsError('ThrottlingException')]), FakeSsm(json.dumps(last)), 'Update')
    assert (record['status'], record['prices'], record['published']) == (
        'failed', {FABLE: {'input': '9', 'output': '45'}}, '2027-01-05T10:00:00Z')


def test_the_record_is_read_in_the_stacks_region() -> None:
    regions: list[str] = []
    store = FakeSsm(AwsError('ParameterNotFound'))

    def ssm_factory(region: str) -> FakeSsm:
        regions.append(region)
        return store

    _handled(_event('Update'), lambda _r: FakePricing([AwsError('ThrottlingException')]), ssm_factory)
    assert regions == [REGION]


@pytest.mark.parametrize('stored', [
    AwsError('ParameterNotFound'), AwsError('AccessDeniedException'), 'not json', json.dumps({'status': 'read'}),
    json.dumps({'published': PUBLISHED, 'prices': {FABLE: {'input': 'NaN', 'output': '40'}}}),
    json.dumps({'published': PUBLISHED, 'prices': {FABLE: {'input': '9', 'output': '45', 'cacheWrite1h': '16'}}}),
    json.dumps({'published': PUBLISHED, 'prices': {FABLE: {'input': '9'}}}),
    json.dumps({'published': 'x' * 5000, 'prices': {FABLE: {'input': '9', 'output': '45'}}}),
    json.dumps({'status': 'failed', 'published': '', 'prices': {}}),
], ids=['create', 'denied', 'not-json', 'no-prices', 'not-a-price', 'unknown-part', 'no-output', 'long-published',
        'an-earlier-failure'])
def test_a_failed_read_with_no_last_good_one_keeps_nothing(stored: Any) -> None:
    # (the record alone, before the notice: a kept figure that is not a price would also break the notice's sums)
    pricing, ssm = FakePricing([AwsError('ThrottlingException')]), FakeSsm(stored)
    record = _deployed(lambda: resource.read_record(lambda: pricing, lambda: ssm, region=REGION, partition='aws',
                                                    model_id=FABLE, record_parameter=PARAMETER))
    assert (record['status'], record['prices'], record['published']) == ('failed', {}, '')
    # (and the handler answers it, never a failed deploy)
    assert _run(FakePricing([AwsError('ThrottlingException')]), FakeSsm(stored))[0] == record


def test_the_notice_says_the_figures_read_and_leaves_what_is_counted_to_readiness() -> None:
    rows = _rows()
    _dimension(_row(rows, 'USW2-MP:USW2_output_tokens_global_standard-Units'))['pricePerUnit']['USD'] = '44.0000000000'
    _dimension(_row(rows, INPUT))['pricePerUnit']['USD'] = '7.5'
    record, notice, _ = _run(FakePricing([_texts(rows)]))
    assert record['prices'][FABLE] == {'input': '7.5', 'output': '44', 'cacheRead': '0.2', 'cacheWrite': '10'}
    assert notice == ("Read Fable 5.2's Price List price in us-west-2 (published 2026-12-18T21:30:14Z): input 7.5, "
                      f'output 44, cache read 0.2, cache write 10 USD per million tokens. {resource.COUNTED}')


def test_the_pages_stop_at_the_cap() -> None:
    pricing = FakePricing([[]], endless=True)
    record, _, _ = _run(pricing)
    assert len(pricing.calls) == resource.MAX_PAGES
    assert (record['why'], record['lasting']) == (f'the Price List answered more than {resource.MAX_PAGES} pages', True)


def test_pages_are_followed_with_their_token() -> None:
    texts = _texts(_rows())
    pricing = FakePricing([texts[:5], texts[5:]])
    record, _, _ = _run(pricing)
    assert record['status'] == 'read'
    assert [call.get('NextToken') for call in pricing.calls] == [None, 't1']


def test_the_request_is_the_service_the_region_the_model_and_on_demand() -> None:
    pricing = FakePricing([_texts(_rows())])
    _run(pricing)
    assert pricing.calls == [PRODUCTS_REQUEST]


def test_another_partition_makes_no_call() -> None:
    pricing = FakePricing([_texts(_rows())])
    record, _, built = _run(pricing, partition='aws-cn')
    assert (pricing.calls, built) == ([], [])
    assert (record['why'], record['lasting']) == ('the aws-cn partition, where the read is not known', True)


def test_delete_makes_no_call() -> None:
    pricing = FakePricing([_texts(_rows())])
    ssm = FakeSsm(AwsError('ParameterNotFound'))
    answer = _handled({**_event('Delete'), 'PhysicalResourceId': 'fable-price-us-west-2'}, lambda _r: pricing,
                      lambda _r: ssm)
    assert answer == {'PhysicalResourceId': 'fable-price-us-west-2'}
    assert (pricing.calls, ssm.calls) == ([], [])


@pytest.mark.parametrize(('properties', 'said'), [
    ({'region': 'eu-west-1'}, 'not this function'),
    ({'model': 'global.anthropic.claude-opus-5-5'}, 'model is one of'),
    ({'recordParameter': 'price-read'}, 'recordParameter is a parameter name'),
    ({'partition': ''}, 'partition is the stack'),
], ids=['region', 'model', 'parameter', 'partition'])
def test_a_property_off_its_shape_is_refused_before_any_call(properties: dict[str, str], said: str) -> None:
    pricing = FakePricing([_texts(_rows())])
    with pytest.raises(resource.PriceRefused, match=said):
        resource.handler(_event(**properties), None, pricing_factory=lambda _r: pricing,
                         ssm_factory=lambda _r: FakeSsm(''), function_region=REGION)
    assert pricing.calls == []


def test_a_blank_region_is_refused_where_the_functions_own_is_blank_too() -> None:
    pricing = FakePricing([_texts(_rows())])
    with pytest.raises(resource.PriceRefused, match="region '' is not this function's own"):
        resource.handler(_event(region=''), None, pricing_factory=lambda _r: pricing,
                         ssm_factory=lambda _r: FakeSsm(''), function_region='')
    assert pricing.calls == []


def test_the_venvs_botocore_pricing_model_takes_the_request() -> None:
    import botocore.session

    model = botocore.session.get_session().get_service_model('pricing').operation_model('GetProducts')
    request, answer = model.input_shape, model.output_shape
    assert request is not None
    assert answer is not None
    assert {'ServiceCode', 'Filters', 'FormatVersion', 'NextToken', 'MaxResults'} <= set(request.members)
    assert {'PriceList', 'NextToken'} <= set(answer.members)


@pytest.mark.usefixtures('stub_credentials')
def test_the_handler_drives_a_real_pricing_client_through_botocores_stubber() -> None:
    """The request and the answer checked against the venv's botocore model (no network: the Stubber answers)."""
    import boto3
    from botocore.stub import Stubber

    client = boto3.client('pricing', region_name='us-east-1')
    stub = Stubber(client)
    texts = _texts(_rows())
    stub.add_response('get_products', {'FormatVersion': 'aws_v1', 'PriceList': texts}, PRODUCTS_REQUEST)
    with stub:
        answer = _handled(_event(), lambda _r: client, lambda _r: FakeSsm(''))
    stub.assert_no_pending_responses()
    assert json.loads(answer['Data']['record'])['prices'] == {FABLE: DEFAULT}


def test_an_unknown_request_type_is_refused_before_any_call() -> None:
    pricing = FakePricing([_texts(_rows())])
    with pytest.raises(resource.PriceRefused, match="unknown request type 'Replace'"):
        resource.handler(_event('Replace'), None, pricing_factory=lambda _r: pricing,
                         ssm_factory=lambda _r: FakeSsm(''), function_region=REGION)
    assert pricing.calls == []


@pytest.mark.parametrize('page', [[{'not': 'a string'}], 'rows'], ids=['not-strings', 'not-a-list'])
def test_a_page_off_its_shape_is_a_lasting_failure(page: Any) -> None:
    record, _, _ = _run(FakePricing([page]))
    assert (record['why'], record['lasting']) == ('the Price List answered rows off their shape', True)


def test_a_row_that_is_not_json_is_a_lasting_failure() -> None:
    with pytest.raises(resource.ReadFailed, match='a row that is not JSON') as failed:
        resource.parse_rows([*_texts(_rows()), '{not json'], REGION, NAME)
    assert failed.value.lasting is True


@pytest.mark.parametrize('stamp', [None, 12, '2026-12-18', 'x' * 5000, '\U0001d7ce' * 4 + '-12-18T21:30:14Z',
                                   '2026-13-45T25:61:61Z'],
                         ids=['none', 'number', 'a-date', 'long', 'digits-beyond-ascii', 'no-real-time'])
def test_a_publication_date_off_its_shape_reads_nothing(stamp: Any) -> None:
    rows = _rows()
    _row(rows, INPUT)['publicationDate'] = stamp
    raised = _raised(lambda: resource.parse_rows(_texts(rows), REGION, NAME))
    assert isinstance(raised, resource.ReadFailed)
    assert 'was published at' in raised.why
    assert raised.lasting is True
    assert len(raised.why) <= resource.WHY_MAX


#: One value of an answer as large as a hostile or broken answer might make it.
HUGE = 'x' * 5000


def _huge_unit(row: dict[str, Any]) -> None:
    _dimension(row)['unit'] = HUGE


def _huge_currency(row: dict[str, Any]) -> None:
    _dimension(row)['pricePerUnit'] = {HUGE: '8', 'EUR': {'nested': HUGE}}


def _huge_price(row: dict[str, Any]) -> None:
    _dimension(row)['pricePerUnit']['USD'] = HUGE


def _huge_usage(row: dict[str, Any]) -> None:
    row['product']['attributes']['usagetype'] = f'{"X" * 5000}-MP:{"X" * 5000}_input_tokens_global_standard-Units'
    _dimension(row)['unit'] = HUGE


#: The most the record and the notice take together, in bytes (a custom resource's answer allows 4 KB).
ANSWER_MAX = 1500


#: The most the record takes alone, in bytes (the SSM parameter's and the output's).
RECORD_MAX = 600


def _runtime_max() -> int:
    """The most the runtime's record takes as Lambda counts it (a JSON string, its quotes escaped):
    engineering-fable-price.test.ts's RUNTIME_MAX, which it counts in each runtime function's 4 KB environment."""
    stack = Path(__file__).resolve().parents[3] / 'lib' / 'stacks' / 'engineering-fable-price.test.ts'
    found = re.search(r'const RUNTIME_MAX = ([0-9_]+);', stack.read_text(encoding='utf-8'))
    assert found is not None
    return int(found[1].replace('_', ''))


def _answer(pricing: FakePricing, ssm: FakeSsm, region: str = REGION) -> dict[str, str]:
    """The handler's answer data on an Update in ``region``."""
    return _handled(_event('Update', region=region), lambda _r: pricing, lambda _r: ssm,
                    function_region=region)['Data']


def _held(data: dict[str, str]) -> None:
    """``data``'s record under ``RECORD_MAX``, with the notice under ``ANSWER_MAX``, and its runtime record, as Lambda
    counts it in the environment, under the stack's ``RUNTIME_MAX``."""
    assert len(data['record'].encode()) <= RECORD_MAX
    assert len(data['record'].encode()) + len(data['notice'].encode()) <= ANSWER_MAX
    assert len(json.dumps(data['runtime']).encode()) <= _runtime_max()


def _huge_wide(row: dict[str, Any]) -> None:
    _dimension(row)['unit'] = '\U0001f600' * 5000
    _dimension(row)['beginRange'] = '\u00e9' * 5000
    _dimension(row)['endRange'] = '\u4e2d' * 5000


@pytest.mark.parametrize('change', [_huge_unit, _huge_currency, _huge_price, _huge_usage, _huge_wide],
                         ids=['unit', 'currency', 'price', 'usage-type', 'not-ascii'])
def test_a_huge_answer_keeps_the_record_and_the_notice_small(change: Any) -> None:
    # (the custom resource's answer and the SSM parameter each allow 4 KB; the functions' environments are held to
    # theirs with a record of this size in engineering-fable-price.test.ts)
    rows = _rows()
    change(_row(rows, INPUT))
    last = {'status': 'read', 'why': '', 'region': REGION, 'published': PUBLISHED,
            'prices': {FABLE: {'input': '9', 'output': '45', 'cacheRead': '0.2', 'cacheWrite': '10'}}}
    data = _answer(FakePricing([_texts(rows)]), FakeSsm(json.dumps(last)))
    record = json.loads(data['record'])
    assert record['status'] == 'failed'
    assert len(record['why']) <= resource.WHY_MAX
    _held(data)


def test_why_is_cut_with_three_dots() -> None:
    assert resource.ReadFailed('w' * 300).why == 'w' * (resource.WHY_MAX - 3) + '...'
    assert resource.ReadFailed('w' * resource.WHY_MAX).why == 'w' * resource.WHY_MAX


def test_a_quoted_value_is_cut_to_its_limit() -> None:
    assert resource._quoted('q' * 100) == repr('q' * 100)[:resource.QUOTED_MAX - 3] + '...'
    assert resource._quoted('q' * (resource.QUOTED_MAX - 2)) == repr('q' * (resource.QUOTED_MAX - 2))
    # (a character beyond ASCII is quoted as its escape, so each is one byte)
    assert resource._quoted('\u00e9') == "'\\xe9'"


def test_no_page_starts_without_the_time_for_it_and_the_records_read() -> None:
    # (the first page with the time; the second without: a failed read, the last good one still read)
    texts = _texts(_rows())
    pricing = FakePricing([texts[:5], texts[5:]])
    last = {'status': 'read', 'why': '', 'region': REGION, 'published': PUBLISHED,
            'prices': {FABLE: {'input': '9', 'output': '45'}}}
    ssm = FakeSsm(json.dumps(last))
    record, notice, _ = _run(pricing, ssm, 'Update', FakeContext(119, resource.NEEDS_SECONDS - 0.01))
    assert len(pricing.calls) == 1
    assert ssm.calls == [PARAMETER]
    assert (record['status'], record['why'], record['lasting'], record['prices']) == (
        'failed', 'the run had too little time left for page 2 of the Price List read', False, last['prices'])
    assert notice.endswith(resource.COUNTED)


def test_a_page_starts_with_exactly_the_time_it_needs() -> None:
    record, _, _ = _run(FakePricing([_texts(_rows())]), context=FakeContext(resource.NEEDS_SECONDS))
    assert record['status'] == 'read'


def test_the_time_a_page_needs_fits_in_the_timeout() -> None:
    assert resource.NEEDS_SECONDS == 2 * resource.WORST_CALL_SECONDS + 2
    assert resource.NEEDS_SECONDS < resource.TIMEOUT_SECONDS


def test_the_clients_limits_and_the_worst_call_are_the_retention_resources() -> None:
    # (both read and time their calls alike: one allowance, held here)
    from custom_resources.fable_retention import fable_retention as retention

    assert resource.CLIENT_CONFIG == retention.CLIENT_CONFIG
    assert retention.WORST_CALL_SECONDS == resource.WORST_CALL_SECONDS


def _seconds(time_left: Any, context: object) -> object:
    """What ``time_left(context)`` answers, or the error it raises (so the two are compared at an assertion)."""
    try:
        return time_left(context)()
    except Exception as error:  # noqa: BLE001 - the error is the answer compared
        return type(error).__name__


@pytest.mark.parametrize('context', [
    None, object(), FakeContext(42), type('NoClock', (), {'get_remaining_time_in_millis': 5})(),
    type('TextClock', (), {'get_remaining_time_in_millis': lambda _: '42000'})(),
], ids=['none', 'no-clock', 'clock', 'not-callable', 'answers-text'])
def test_the_time_left_is_the_retention_resources(context: object) -> None:
    from custom_resources.fable_retention import fable_retention as retention

    assert _seconds(resource._time_left, context) == _seconds(retention._remaining, context)


def test_the_first_page_does_not_start_without_the_time() -> None:
    pricing = FakePricing([_texts(_rows())])
    record, _, _ = _run(pricing, context=FakeContext(resource.NEEDS_SECONDS - 0.01))
    assert pricing.calls == []
    assert (record['status'], record['why'], record['lasting']) == (
        'failed', 'the run had too little time left for page 1 of the Price List read', False)


def _terms_a_list(row: dict[str, Any]) -> None:
    row['terms'] = ['OnDemand']


def _term_a_string(row: dict[str, Any]) -> None:
    terms = row['terms']['OnDemand']
    terms[next(iter(terms))] = 'a term'


def _dimension_a_string(row: dict[str, Any]) -> None:
    term = next(iter(row['terms']['OnDemand'].values()))
    term['priceDimensions'][next(iter(term['priceDimensions']))] = 'a price'


def _product_a_string(row: dict[str, Any]) -> None:
    row['product'] = 'a product'


def _product_none(row: dict[str, Any]) -> None:
    row.clear()
    row['product'] = None


@pytest.mark.parametrize(('change', 'said'), [
    (_terms_a_list, f'{INPUT} has 0 on-demand terms, not one'),
    (_term_a_string, f'{INPUT} has an on-demand term that is not an object'),
    (_dimension_a_string, f'{INPUT} has a price that is not an object'),
    (_product_a_string, 'the Price List answered a row with no product attributes'),
    (_product_none, 'the Price List answered a row with no product attributes'),
], ids=['terms', 'term', 'dimension', 'product', 'no-product'])
def test_a_field_that_is_not_an_object_is_a_lasting_failure(change: Any, said: str) -> None:
    rows = _rows()
    change(_row(rows, INPUT))
    record, notice, _ = _run(FakePricing([_texts(rows)]))
    assert (record['status'], record['why'], record['lasting']) == ('failed', said, True)
    assert notice.endswith(resource.COUNTED)


def test_a_row_that_is_not_an_object_is_a_lasting_failure() -> None:
    record, _, _ = _run(FakePricing([[*_texts(_rows()), '[1, 2]']]))
    assert (record['why'], record['lasting']) == ('the Price List answered a row that is not an object', True)


def test_a_row_too_deep_to_parse_is_a_lasting_failure(too_deep: str) -> None:
    record, _, _ = _run(FakePricing([[*_texts(_rows()), too_deep]]))
    assert (record['why'], record['lasting']) == ('the Price List answered a row that is not JSON', True)


#: The why's end for a figure past the range or its digits, and for one that is not a number.
PAST, NOT_A_NUMBER = 'digits after the point', ', not a number'


@pytest.mark.parametrize(('figure', 'said'), [
    ('1' + '0' * 1_000_000, PAST), ('8.00000000000000000000000000001', PAST), ('0.0000000000001', PAST),
    ('\u0664\u0664', NOT_A_NUMBER), ('4_4', NOT_A_NUMBER), (' 8', NOT_A_NUMBER), ('+8', NOT_A_NUMBER),
    ('8e1', NOT_A_NUMBER), ('8.', NOT_A_NUMBER), ('.5', NOT_A_NUMBER),
], ids=['past-the-exponent-range', 'past-28-digits', 'tiny', 'digits-beyond-ascii', 'a-separator', 'whitespace',
        'a-sign', 'an-exponent', 'a-point-alone', 'no-whole-part'])
def test_a_figure_off_its_shape_is_a_lasting_failure(figure: str, said: str) -> None:
    rows = _rows()
    _dimension(_row(rows, INPUT))['pricePerUnit']['USD'] = figure
    record, _, _ = _run(FakePricing([_texts(rows)]))
    assert (record['status'], record['lasting']) == ('failed', True)
    assert record['why'].startswith(f'{INPUT} is priced at ')
    assert record['why'].endswith(said)


@pytest.mark.parametrize(('figure', 'read'), [
    ('1' + '0' * 1_000_000, PAST), ('0' * 1_000_000 + '8', '8'), ('8.' + '0' * 1_000_000, '8'),
], ids=['past-the-exponent-range', 'leading-zeros', 'trailing-zeros'])
def test_a_long_figure_reads_alike_on_the_pure_python_decimal(monkeypatch: pytest.MonkeyPatch, figure: str,
                                                               read: str) -> None:
    # (setup-python's 3.15 builds have no _decimal, so decimal is _pydecimal there, whose Decimal() of more than 4,300
    # digits is a ValueError: the figure's digits are counted in its text before it is ever a Decimal; `read` is the
    # price read, or the end of the why)
    monkeypatch.setattr(resource, 'Decimal', _pydecimal.Decimal)
    monkeypatch.setattr(resource, 'MAX_USD_PER_MILLION_TOKENS', _pydecimal.Decimal('1000'))
    try:
        got: object = resource._text(resource._figure(figure, INPUT))
    except resource.ReadFailed as failed:
        got = failed.why[-len(PAST):]
    assert got == read

def test_a_kept_read_published_at_no_real_time_is_kept_none(caplog: pytest.LogCaptureFixture) -> None:
    stored = {'published': '2026-13-45T25:61:61Z', 'prices': {FABLE: {'input': '9', 'output': '45'}}}
    with caplog.at_level(logging.WARNING):
        assert _deployed(lambda: resource.last_good(lambda: FakeSsm(json.dumps(stored)), PARAMETER, FABLE)) == ({}, '')
    assert 'the last read is off its shape' in caplog.text


def test_the_worst_answer_keeps_the_record_under_its_bound() -> None:
    # (three quoted values of backslashes and quotes, which ascii() and then the JSON escape again; a kept read of four
    # 16-character figures, a 6-digit fraction in published, a 14-character region)
    region = 'ap-southeast-5'
    rows = _rows()
    for row in rows:
        row['product']['attributes']['regionCode'] = region
    dimension = _dimension(_row(rows, INPUT))
    dimension['unit'], dimension['beginRange'], dimension['endRange'] = '\\' * 100, '"' * 100, '\\"' * 50
    figure = '999.999999999999'
    last = {'status': 'read', 'why': '', 'region': region, 'published': '2026-12-18T21:30:14.123456Z',
            'prices': {FABLE: {'input': figure, 'output': figure, 'cacheRead': figure, 'cacheWrite': figure}}}
    data = _answer(FakePricing([_texts(rows)]), FakeSsm(json.dumps(last)), region)
    assert json.loads(data['record'])['status'] == 'failed'
    _held(data)


def test_the_runtime_takes_the_record_without_its_why() -> None:
    # (no text of the answer in the runtime functions' environments: the record's why, quoted from it, left empty)
    data = _answer(FakePricing([AwsError('ThrottlingException')]), FakeSsm(AwsError('ParameterNotFound')))
    record = json.loads(data['record'])
    assert record['why'] == 'GetProducts: ThrottlingException'
    assert json.loads(data['runtime']) == {**record, 'why': ''}


@pytest.mark.parametrize('prices', [
    {FABLE: {'input': '9'}}, {FABLE: {'input': '0', 'output': '45'}}, {FABLE: {'input': '9', 'output': '45',
                                                                               'cacheWrite1h': '16'}},
], ids=['no-output', 'a-zero', 'an-unknown-part'])
def test_the_runtime_and_the_resource_refuse_the_same_records(prices: dict[str, Any]) -> None:
    from engineering.runtime import caps

    record = {'status': 'read', 'why': '', 'lasting': False, 'region': REGION, 'published': PUBLISHED, 'prices': prices}
    with pytest.raises(ValueError, match=caps.MODEL_PRICE_READ_ENV):
        caps.price_read(json.dumps(record))
    with pytest.raises(resource.ReadFailed):
        resource._kept(record, FABLE)


def test_trailing_zeros_past_twelve_places_are_not_digits() -> None:
    rows = _rows()
    _dimension(_row(rows, INPUT))['pricePerUnit']['USD'] = '8.000000000000000000000000000000000'
    assert _parsed(rows) == DEFAULT


def test_a_record_that_is_not_an_object_is_logged_with_its_why(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert _deployed(lambda: resource.last_good(lambda: FakeSsm('[1]'), PARAMETER, FABLE)) == ({}, '')
    assert 'No last Fable price read kept from /voc/engineering-fable/price-read (the last read is not an object)' in (
        caplog.text)


class _TooDeep:
    """A value of an answer nested too deep to write out: its repr and its str overflow (as a list the parser takes
    and ``ascii()`` cannot, at a depth that moves with the interpreter: so injected)."""

    def __repr__(self) -> str:
        raise RecursionError('maximum recursion depth exceeded while getting the repr of an object')

    __str__ = __repr__


def test_a_value_too_deep_to_quote_is_said_as_such() -> None:
    try:
        said: object = resource._quoted(_TooDeep())
    except RecursionError as error:  # (asserted below: the guard must say it, never raise)
        said = error
    assert said == 'a value nested too deep to quote'


def test_a_figure_too_deep_to_read_is_not_a_number() -> None:
    raised = _raised(lambda: resource._figure(_TooDeep(), INPUT))
    assert isinstance(raised, resource.ReadFailed)
    assert raised.why == f'{INPUT} is priced at a value nested too deep to quote, not a number'


def test_a_usage_type_too_deep_to_read_is_no_row(monkeypatch: pytest.MonkeyPatch) -> None:
    # (the parser's answer injected: a usage type nested too deep to write out, which str() would overflow on)
    rows = _rows()
    _row(rows, INPUT)['product']['attributes']['usagetype'] = 'DEEP'
    real = json.loads

    def loads(text: Any, *args: Any, **kwargs: Any) -> Any:
        row = real(text, *args, **kwargs)
        if isinstance(row, dict) and row.get('product', {}).get('attributes', {}).get('usagetype') == 'DEEP':
            row['product']['attributes']['usagetype'] = _TooDeep()
        return row

    monkeypatch.setattr(json, 'loads', loads)
    raised = _raised(lambda: resource.parse_rows(_texts(rows), REGION, NAME))
    assert isinstance(raised, resource.ReadFailed)
    assert raised.why == f'no global standard input row for {NAME} in {REGION}'


def test_a_usage_type_that_is_not_text_is_no_row() -> None:
    rows = _rows()
    _row(rows, INPUT)['product']['attributes']['usagetype'] = 12
    with pytest.raises(resource.ReadFailed, match='no global standard input row') as failed:
        resource.parse_rows(_texts(rows), REGION, NAME)
    assert failed.value.lasting is True


def test_the_publication_times_are_compared_as_times() -> None:
    # (as text '...14.5Z' sorts before '...14Z': the later time is kept)
    rows = _rows()
    _row(rows, INPUT)['publicationDate'] = '2026-12-18T21:30:14.5Z'
    assert resource.parse_rows(_texts(rows), REGION, NAME)[1] == '2026-12-18T21:30:14.5Z'


def test_a_long_partition_is_said_in_ascii_and_cut() -> None:
    record, _, _ = _run(FakePricing([_texts(_rows())]), partition='\u00e9' * 100)
    assert record['why'] == f"the {('\\xe9' * 10)[:resource.QUOTED_MAX - 3]}... partition, where the read is not known"
    assert record['lasting'] is True


def test_an_error_code_is_said_in_ascii_and_cut() -> None:
    record, _, _ = _run(FakePricing([AwsError('\U0001f600' * 300)]))
    assert record['why'] == 'GetProducts: ' + ('\\U0001f600' * 4)[:resource.QUOTED_MAX - 3] + '...'
    assert record['why'].isascii()


def test_the_timeout_is_the_stacks() -> None:
    stack = Path(__file__).resolve().parents[3] / 'lib' / 'stacks' / 'engineering-fable-price.ts'
    found = re.search(r'timeout: cdk\.Duration\.minutes\((\d+)\)', stack.read_text(encoding='utf-8'))
    assert found is not None
    assert int(found[1]) * 60 == resource.TIMEOUT_SECONDS


@pytest.mark.parametrize('stored', [AwsError('ParameterNotFound'), json.dumps({'status': 'failed', 'prices': {}})],
                         ids=['create', 'an-earlier-failure'])
def test_no_last_good_read_yet_is_quiet(stored: Any, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert _deployed(lambda: resource.last_good(lambda: FakeSsm(stored), PARAMETER, FABLE)) == ({}, '')
    assert 'No last Fable price read kept' not in caplog.text


@pytest.mark.parametrize('stored', [AwsError('AccessDeniedException'), 'not json', TOO_DEEP,
                                    json.dumps({'published': '\U0001d7ce' * 4 + '-12-18T21:30:14Z',
                                                'prices': {FABLE: {'input': '9', 'output': '45'}}})],
                         ids=['denied', 'not-json', 'too-deep', 'published-beyond-ascii'])
@pytest.mark.usefixtures('too_deep')
def test_a_last_read_that_cannot_be_read_is_logged(stored: Any, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        try:
            kept: object = resource.last_good(lambda: FakeSsm(stored), PARAMETER, FABLE)
        except RecursionError as error:  # (asserted below: nothing it holds may escape into a failed deploy)
            kept = error
    assert kept == ({}, '')
    assert 'No last Fable price read kept from /voc/engineering-fable/price-read' in caplog.text


@pytest.mark.parametrize(('stored', 'why'), [
    ({'published': PUBLISHED, 'prices': [1]}, 'the last read holds prices that are not an object'),
    ({'published': PUBLISHED, 'prices': {FABLE: []}}, 'the last read is off its shape'),
], ids=['prices-not-an-object', 'an-empty-entry'])
def test_a_last_read_off_its_shape_is_logged_with_its_why(stored: dict[str, Any], why: str,
                                                          caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        assert _deployed(lambda: resource.last_good(lambda: FakeSsm(json.dumps(stored)), PARAMETER, FABLE)) == ({}, '')
    assert f'No last Fable price read kept from {PARAMETER} ({why})' in caplog.text


def test_a_last_reads_error_code_is_logged_plain(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        _deployed(lambda: resource.last_good(lambda: FakeSsm(AwsError('\u00e9' * 100)), PARAMETER, FABLE))
    assert f"({('\\xe9' * 10)[:resource.QUOTED_MAX - 3]}...)" in caplog.text


def test_the_price_read_variable_is_the_stacks() -> None:
    from engineering.runtime import caps

    stack = Path(__file__).resolve().parents[3] / 'lib' / 'stacks' / 'engineering-fable-price.ts'
    found = re.search(r"const PRICE_READ_ENV = '([A-Z_]+)';", stack.read_text(encoding='utf-8'))
    assert found is not None
    assert found[1] == caps.MODEL_PRICE_READ_ENV


def test_the_price_is_said_as_readiness_says_it() -> None:
    from engineering import readiness
    from engineering.runtime.caps import DEFAULT_TOKEN_PRICES

    assert resource._parts_said(DEFAULT) == readiness._price_said(DEFAULT_TOKEN_PRICES[FABLE])


@pytest.mark.parametrize(('pricing', 'stored', 'status', 'counted', 'lasting'), [
    ('raised', None, 'read', ('8', '44'), False),
    ('throttled', 'kept', 'failed', ('9', '45'), False),
    ('no-rows', None, 'failed', ('8', '40'), True),
], ids=['raised', 'a-kept-failure', 'a-lasting-failure'])
def test_the_record_the_handler_writes_is_one_the_runtime_and_readiness_read(
        pricing: str, stored: str | None, status: str, counted: tuple[str, str], lasting: bool) -> None:
    from dataclasses import replace

    from engineering.runtime import caps
    from engineering.test.test_readiness import SETTINGS, checks

    rows = _rows()
    _dimension(_row(rows, 'USW2-MP:USW2_output_tokens_global_standard-Units'))['pricePerUnit']['USD'] = '44'
    answers = {'raised': [_texts(rows)], 'throttled': [AwsError('ThrottlingException')], 'no-rows': [[]]}
    last = {'status': 'read', 'why': '', 'lasting': False, 'region': REGION, 'published': PUBLISHED,
            'prices': {FABLE: {'input': '9', 'output': '45'}}}
    ssm = FakeSsm(json.dumps(last) if stored else AwsError('ParameterNotFound'))
    answer = _handled(_event('Update'), lambda _r: FakePricing(answers[pricing]), lambda _r: ssm)
    written = answer['Data']['record']
    read = caps.price_read(written)
    assert read is not None
    assert (read.status, read.lasting) == (status, lasting)
    priced = caps.model_prices(None, written).of(FABLE)
    assert (format(priced.input.normalize(), 'f'), format(priced.output.normalize(), 'f')) == counted
    assert checks(settings=replace(SETTINGS, fable_price=written))['fable_price'].status == 'warn'


def test_a_denied_call_the_handler_records_gets_readinesss_denied_advice() -> None:
    # (readiness's PRICE_DENIED_WHY is the handler's why for a denied call, held here rather than copied by hand)
    from dataclasses import replace

    from engineering import readiness
    from engineering.test.test_readiness import SETTINGS, checks

    record, _, _ = _run(FakePricing([AwsError('AccessDeniedException')]))
    fix = checks(settings=replace(SETTINGS, fable_price=json.dumps(record)))['fable_price'].fix
    assert readiness.PRICE_DENIED in fix


def test_the_whys_readiness_asks_no_report_for_are_the_handlers() -> None:
    # (readiness's PRICE_NO_ROWS_WHY and PRICE_PARTITION_WHY, held here to the handler's own words)
    from engineering import readiness

    no_rows, _, _ = _run(FakePricing([[]]))
    partition, _, _ = _run(FakePricing([]), partition='aws-cn')
    assert no_rows['why'].startswith(readiness.PRICE_NO_ROWS_WHY)
    assert partition['why'].endswith(readiness.PRICE_PARTITION_WHY)
    assert (no_rows['lasting'], partition['lasting']) == (True, True)
    # (and no shape failure's why reads as either: each still asks for a report)
    rows = _rows()
    _row(rows, 'USW2-MP:USW2_output_tokens_global_standard-Units')['product']['attributes']['usagetype'] = 'x'
    shapes = [_parsed(rows), _parsed([*_rows(), _rows()[0]]), _parsed([{'product': 'x'}])]
    # (each a why: a shape the parser came to accept would leave nothing checked)
    assert [type(why) for why in shapes] == [str] * 3
    assert [why.startswith(readiness.PRICE_NO_ROWS_WHY) or why.endswith(readiness.PRICE_PARTITION_WHY)
            for why in shapes if isinstance(why, str)] == [False] * 3


def test_the_parts_are_said_as_readiness_says_them() -> None:
    from engineering import readiness

    fields = {'input': 'input', 'output': 'output', 'cacheRead': 'cache_read', 'cacheWrite': 'cache_write'}
    assert [(fields[name], said) for name, said in resource.PART_SAID.items()] == list(readiness._PART_SAID)


def test_the_check_the_notice_names_is_the_locales() -> None:
    locale = Path(__file__).resolve().parents[3] / 'frontend' / 'public' / 'locales' / 'en' / 'agents.json'
    found = re.search(r'"fable_price": "([^"]*)"', locale.read_text(encoding='utf-8'))
    assert found is not None
    assert f'"{found[1]}" check' in resource.COUNTED


def test_the_limits_and_the_parts_are_the_runtimes() -> None:
    from engineering.runtime import caps

    assert (resource.MAX_USD_PER_MILLION_TOKENS, resource.PRICE_DIGITS) == (caps.MAX_USD_PER_MILLION_TOKENS,
                                                                            caps.PRICE_DIGITS)
    assert tuple(resource.PART_NAMES.values()) == caps.TOKEN_PRICE_PARTS
    assert tuple(resource.PART_SAID) == caps.TOKEN_PRICE_PARTS
