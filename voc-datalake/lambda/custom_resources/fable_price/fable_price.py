"""(7.617.00) Fable 5.2's price, read from the AWS Price List at deploy (lib/stacks/engineering-fable-price.ts,
docs/autonomous-engineering.md "Its price"; it closes 7.614.00's Known gap "Fable's price is a fixed read").

The engineering runtime's default price for Fable 5.2 (engineering/runtime/caps.py ``DEFAULT_TOKEN_PRICES``) is a read
of 2026-12-17 written into the code. This resource reads the Price List again, in the stack's own region, and hands the
runtime what it read (``record``); the runtime raises its default part by part to it (``caps.model_prices``: the
default the floor, a read never lowers it and never prices a model of its own, and a ``-c engineeringModelPrices`` row
wins over both). What the runtime then counts is readiness's to say (engineering/readiness.py ``_fable_price``), never
this resource's: it knows neither the default nor the operator's row.

- **Create and Update**: one ``GetProducts`` on the Price List Query API (in ``PRICING_REGION``, us-east-1, whatever the
  stack's region: the API's endpoints in the ``aws`` partition are us-east-1, eu-central-1 and ap-south-1, and each
  serves every region's rows), service code ``SERVICE_CODE``, filtered to the stack's ``regionCode``, the model's Price
  List name (``READS``: Fable 5.2 alone) and ``FEATURE``; at most ``MAX_PAGES`` pages. The rows are parsed strictly
  (``parse_rows``): the four global standard parts by their usage type (``USAGE_TYPE``), each with one on-demand price
  per million tokens in USD. The usage type's prefix (``USW2`` in us-west-2) is AWS's billing code for the region,
  which no API maps from a region code: the pattern takes the one it finds, the same on both sides of ``-MP:``, and
  the region is held by the ``regionCode`` filter and the parser's own check of it.
- **Never a failed deploy** (voc-lead, 12-18: a deploy never fails for an optional model): after the property checks,
  every failure (a refused or failed call, a region with no rows, an answer off its shape, a partition the read does not
  know, the run's time running out) is recorded with ``status`` ``failed``, ``why`` and whether a new read can change it
  (``lasting``: an answer the Price List gives again, a field of it that is not the object the shape needs, a row too
  deep to parse, or a partition, until the Price List or the release changes), and the last good read is kept where the
  handler can read its own record (``ssm:GetParameter`` on that one parameter, ``recordParameter``): it returns its
  prices unchanged, so such a failed read never lowers what an earlier read found (none on a Create, nor where the
  record cannot be read or is off its shape, logged: the runtime then has the default). No call starts unless the run
  has the time for it and the record's read (``NEEDS_SECONDS``), and every text taken from an answer (an error code too)
  is cut short (``WHY_MAX``, ``QUOTED_MAX``) and escaped to ASCII, ``publicationDate`` held to ``PUBLISHED``, so the
  record and the notice together stay under 1,500 bytes and the record alone under 600 (a test holds both), inside the
  4 KB of a custom resource's answer and of the SSM parameter; engineering-fable-price.test.ts holds each runtime
  function's whole environment, with a record of that size, under its 4 KB.
- **Delete**: no call.

Its answer (``Data``): ``record``, the JSON the stack's SSM parameter holds for the Agents API's readiness and the
``FablePriceRead`` output shows; ``runtime``, the same record with its ``why`` left empty, which the runtime functions
read (``ENGINEERING_MODEL_PRICE_READ``: no text of the answer in their 4 KB environments, its figures and stamps of
fixed forms). Both hold ``status`` (``read`` or ``failed``), ``why`` (a failure's), ``lasting``, ``region``,
``published`` (the rows' ``publicationDate``) and ``prices`` (model id to its parts, the names
``-c engineeringModelPrices`` uses, USD per million tokens as decimal strings; ``{}`` when nothing was ever read).
``notice`` is the deploy output's sentence: what was read, or why not and the last read kept, and that
readiness's check says what the runtime prices Fable at and what, if anything, to do (the re-read and its effects are
readiness's words alone: engineering/readiness.py ``PRICE_REREAD``, ``PRICE_LASTING``).

The resource runs again only when one of its properties changes: the release (``release``) or a new
``-c modelAgreementRetry=<value>`` (``retry``); never on every deploy, so the templates stay stable.

Standard library and boto3 only; the clients come from ``pricing_factory`` and ``ssm_factory`` (a test passes fakes:
no network).
"""
from __future__ import annotations

import json
import logging
import os
import re
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from decimal import Decimal
from typing import Any, Final

logger = logging.getLogger()
logger.setLevel(logging.INFO)

#: The Price List's service code for Bedrock's foundation models (``AmazonBedrock`` and ``AmazonBedrockService`` hold no
#: Fable row: the Mac VoC's read of 2026-12-18).
SERVICE_CODE: Final = 'AmazonBedrockFoundationModels'
#: The Price List Query API's endpoint the read calls (the ``aws`` partition's: us-east-1, eu-central-1, ap-south-1).
PRICING_REGION: Final = 'us-east-1'
#: The one partition the read knows (its rows' shape was read there).
PARTITION: Final = 'aws'
#: The models read, by the id the runtime prices, and each one's ``attributes.model`` in the Price List: Fable 5.2
#: alone (voc-lead, 12-18: the others' rows each come later, one at a time).
READS: Final = {'global.anthropic.claude-fable-5-2': 'Claude Fable 5.2'}
#: The rows' ``attributes.feature``: on-demand inference (no batch, no provisioned throughput).
FEATURE: Final = 'On-demand Inference'
#: The global standard tier's usage types, one per part: ``<code>-MP:<code>_<part>_tokens_global_standard-Units``
#: (a Marketplace offer, the region's billing code twice). Neither the in-region rows (no "global" in the usage type,
#: 10% more: Fable runs only through its global profile) nor the 1-hour cache write (its usage type says "_1h": the
#: runtime keeps one cache write price, the 5-minute one) match.
USAGE_TYPE: Final = re.compile(
    r'(?P<code>[A-Z0-9]+)-MP:(?P=code)_(?P<part>input|output|cache_read|cache_write)_tokens_global_standard-Units\Z')
#: Each part by the name ``-c engineeringModelPrices`` (and the runtime's record, caps.py ``TOKEN_PRICE_PARTS``) uses.
PART_NAMES: Final = {'input': 'input', 'output': 'output', 'cache_read': 'cacheRead', 'cache_write': 'cacheWrite'}
#: The parts a read must have: input and output (caps.py ``token_usd`` prices every call's; since 8.00.00 it prices the
#: prompt cache's reads and writes too, at a read's cache parts when it has them, else the defaults' raised as before).
REQUIRED_PARTS: Final = ('input', 'output')
#: How the parts read in the notice (readiness.py ``_PART_SAID`` says them the same: a test holds the two equal).
PART_SAID: Final = {'input': 'input', 'output': 'output', 'cacheRead': 'cache read', 'cacheWrite': 'cache write'}
#: The one unit a row may be priced in, and its currency.
UNIT: Final = '1M tokens'
CURRENCY: Final = 'USD'
#: The highest price a part may read, in USD per million tokens, and the digits after the point: caps.py's
#: ``MAX_USD_PER_MILLION_TOKENS`` and ``PRICE_DIGITS`` (a test holds them equal), so a figure the runtime would
#: refuse is off its shape here, never read.
MAX_USD_PER_MILLION_TOKENS: Final = Decimal('1000')
PRICE_DIGITS: Final = 12
#: The most digits a price's whole part may have (``MAX_USD_PER_MILLION_TOKENS``'s), its leading zeros left out.
WHOLE_DIGITS: Final = len(str(MAX_USD_PER_MILLION_TOKENS))
#: The pages followed at most (filtered to one model, a region has 10 rows: one page of ``PAGE_SIZE``).
MAX_PAGES: Final = 3
PAGE_SIZE: Final = 100
#: A figure as the Price List writes it (``8.0000000000``): ASCII digits and at most one point; anything else is not
#: a number here (a sign, an exponent, a separator, whitespace or digits beyond ASCII, which ``Decimal`` would take).
FIGURE: Final = re.compile(r'[0-9]+(?:\.[0-9]+)?\Z')
#: The rows' ``publicationDate``, as the Price List gives it (``2026-12-18T21:30:14Z``), and a real time
#: (``_instant``): anything else is off its shape.
PUBLISHED: Final = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z\Z')
#: The longest ``why`` the record keeps, and the longest value of an answer a ``why`` quotes (each cut with an
#: ``...``, ASCII), so a hostile or broken answer never grows the record past its limits.
WHY_MAX: Final = 200
QUOTED_MAX: Final = 40
#: The record's statuses.
READ: Final = 'read'
FAILED: Final = 'failed'
#: The clients' limits: a 3 s connect and a 10 s read, and botocore's standard retries, 2 tries in all
#: (``total_max_attempts``), so a call takes at most ``WORST_CALL_SECONDS``: both tries timing out and the one backoff
#: between them (at most 2 s, as fable_retention.py allows); a test holds the two to each other.
CLIENT_CONFIG: Final = {'retries': {'total_max_attempts': 2, 'mode': 'standard'}, 'read_timeout': 10,
                        'connect_timeout': 3}
WORST_CALL_SECONDS: Final = 28.0
#: The time a page needs left before it starts: its own call and the record's read after it (a failed read keeps the
#: last good one), and a margin to answer; a test holds it inside the function's timeout (``TIMEOUT_SECONDS``,
#: engineering-fable-price.ts's 2 minutes, a test holding the two equal).
NEEDS_SECONDS: Final = 2 * WORST_CALL_SECONDS + 2.0
TIMEOUT_SECONDS: Final = 120
#: Where the deploy output sends a person for what the runtime counts and what, if anything, to do (readiness knows the
#: default and the operator's row; this resource knows neither).
COUNTED: Final = ('Readiness\'s "Fable 5.2 price" check (in each automation\'s Set up drawer, under "Before it can '
                  'run") says what the runtime prices Fable 5.2 at and what, if anything, to do.')


class PriceRefused(RuntimeError):
    """A property off its shape (raised before any call: a failed deploy, as for the retention resource)."""


def _cut(text: str, most: int) -> str:
    """``text`` at most ``most`` characters, ``...`` where it was cut (ASCII, as every text it cuts)."""
    return text if len(text) <= most else text[:most - 3] + '...'


def _quoted(value: object) -> str:
    """A value of an answer as a ``why`` quotes it: its ``ascii()``, so it is ASCII in the notice (which is not
    escaped) as in the record, cut to ``QUOTED_MAX``; a value nested too deep to quote is said as such."""
    try:
        return _cut(ascii(value), QUOTED_MAX)
    except RecursionError:
        return 'a value nested too deep to quote'


def _plain(text: str) -> str:
    """A text of an answer said as it is (an AWS error code): ASCII (``ascii()`` without its quotes), cut to
    ``QUOTED_MAX``."""
    return _cut(ascii(text)[1:-1], QUOTED_MAX)


class ReadFailed(Exception):
    """The read could not give a price; ``why``: the short reason the record and the notice give (cut to
    ``WHY_MAX``); ``lasting``: a new read gives the same answer until the Price List or the release changes."""

    def __init__(self, why: str, *, lasting: bool = False) -> None:
        super().__init__(why)
        self.why = _cut(why, WHY_MAX)
        self.lasting = lasting


def _pricing(region: str) -> Any:
    import boto3  # (here, so a test's fake never needs it)
    from botocore.config import Config

    return boto3.client('pricing', region_name=region, config=Config(**CLIENT_CONFIG))


def _ssm(region: str) -> Any:
    import boto3
    from botocore.config import Config

    return boto3.client('ssm', region_name=region, config=Config(**CLIENT_CONFIG))


def _error_code(error: Exception) -> str:
    """An AWS answer's error code (botocore's ``ClientError`` shape, read without importing it), else the type."""
    response: Any = getattr(error, 'response', None)
    try:
        code = response['Error']['Code']
    except (KeyError, TypeError):
        code = ''
    return str(code) if code else type(error).__name__


def _time_left(context: object) -> Callable[[], float]:
    """The seconds the run has left, read from the Lambda context each time; no context (a test, a local run): no
    limit."""
    clock: Callable[[], Any] | None = getattr(context, 'get_remaining_time_in_millis', None)
    return (lambda: float(clock()) / 1000) if callable(clock) else (lambda: float('inf'))


def fetch(client: Any, region: str, model_name: str, time_left: Callable[[], float] = lambda: float('inf')
          ) -> list[str]:
    """The Price List's rows for ``model_name`` in ``region`` (each a JSON string, as the API answers), at most
    ``MAX_PAGES`` pages, each started only with ``NEEDS_SECONDS`` left (``time_left``); a failed call is
    ``ReadFailed`` (its AWS code, else its type), as are a page off its shape, more pages and the time running out."""
    filters = [{'Type': 'TERM_MATCH', 'Field': field, 'Value': value}
               for field, value in (('regionCode', region), ('model', model_name), ('feature', FEATURE))]
    rows: list[str] = []
    token = ''
    for page_number in range(1, MAX_PAGES + 1):
        if time_left() < NEEDS_SECONDS:
            raise ReadFailed(f'the run had too little time left for page {page_number} of the Price List read')
        request: dict[str, Any] = {'ServiceCode': SERVICE_CODE, 'FormatVersion': 'aws_v1', 'Filters': filters,
                                   'MaxResults': PAGE_SIZE, **({'NextToken': token} if token else {})}
        try:
            answer = client.get_products(**request)
        except Exception as error:   # (every failure is recorded, never a failed deploy)
            raise ReadFailed(f'GetProducts: {_plain(_error_code(error))}') from error
        page = answer.get('PriceList', [])
        if not isinstance(page, list) or not all(isinstance(row, str) for row in page):
            raise ReadFailed('the Price List answered rows off their shape', lasting=True)
        rows.extend(page)
        token = answer.get('NextToken') or ''
        if not token:
            return rows
    raise ReadFailed(f'the Price List answered more than {MAX_PAGES} pages', lasting=True)


def _off_shape(why: str) -> ReadFailed:
    """An answer off its shape: the Price List gives it again, until it or the release changes."""
    return ReadFailed(why, lasting=True)


def _price(row: Mapping[str, Any], usage_type: str) -> Decimal:
    """A kept row's one price per million tokens in USD: one on-demand term, one price dimension, ``UNIT``, no tiers,
    ``CURRENCY`` alone, 0 < price <= ``MAX_USD_PER_MILLION_TOKENS``, at most ``PRICE_DIGITS`` digits after the point."""
    terms = row.get('terms')
    on_demand = terms.get('OnDemand') if isinstance(terms, Mapping) else None
    if not isinstance(on_demand, Mapping) or len(on_demand) != 1:
        count = len(on_demand) if isinstance(on_demand, Mapping) else 0
        raise _off_shape(f'{usage_type} has {count} on-demand terms, not one')
    term = next(iter(on_demand.values()))
    if not isinstance(term, Mapping):
        raise _off_shape(f'{usage_type} has an on-demand term that is not an object')
    dimensions = term.get('priceDimensions')
    if not isinstance(dimensions, Mapping) or len(dimensions) != 1:
        raise _off_shape(f'{usage_type} has tiered or missing prices')
    dimension = next(iter(dimensions.values()))
    if not isinstance(dimension, Mapping):
        raise _off_shape(f'{usage_type} has a price that is not an object')
    if dimension.get('unit') != UNIT or dimension.get('beginRange') != '0' or dimension.get('endRange') != 'Inf':
        raise _off_shape(f'{usage_type} is priced per {_quoted(dimension.get("unit"))} from '
                         f'{_quoted(dimension.get("beginRange"))} to {_quoted(dimension.get("endRange"))}, not per '
                         f'{UNIT} from 0')
    per_unit = dimension.get('pricePerUnit', {})
    if not isinstance(per_unit, Mapping) or set(per_unit) != {CURRENCY}:
        said = sorted(map(str, per_unit)) if isinstance(per_unit, Mapping) else []
        raise _off_shape(f'{usage_type} is priced in {_quoted(said)}, not {CURRENCY} alone')
    try:
        return _figure(per_unit[CURRENCY], usage_type)
    except ReadFailed as failed:
        raise _off_shape(failed.why) from failed


def _figure(raw: object, what: str) -> Decimal:
    """``raw`` as a price: a number, 0 < price <= ``MAX_USD_PER_MILLION_TOKENS``, at most ``PRICE_DIGITS`` digits
    after the point; else ``ReadFailed`` naming ``what``. Its digits are counted in the text first, leading and
    trailing zeros left out, so no figure past them is ever a ``Decimal``: the pure-Python ``decimal`` (an interpreter
    built without ``_decimal``, as setup-python's 3.15 is) refuses more than 4,300 digits with a ``ValueError``."""
    if not isinstance(raw, str) or not FIGURE.match(raw):
        raise ReadFailed(f'{what} is priced at {_quoted(raw)}, not a number')
    whole, _, fraction = raw.partition('.')
    whole, fraction = whole.lstrip('0'), fraction.rstrip('0')
    price = (Decimal(f'{whole or "0"}.{fraction or "0"}')
             if len(whole) <= WHOLE_DIGITS and len(fraction) <= PRICE_DIGITS else None)
    if price is None or not Decimal(0) < price <= MAX_USD_PER_MILLION_TOKENS:
        raise ReadFailed(f'{what} is priced at {_quoted(raw)}, not 0 to {MAX_USD_PER_MILLION_TOKENS} with at most '
                         f'{PRICE_DIGITS} digits after the point')
    return price


def _text(price: Decimal) -> str:
    """A price as the record holds it: plain, no trailing zeros (``8.0000000000`` is ``8``)."""
    return format(price.normalize(), 'f')


def _instant(stamp: object) -> datetime | None:
    """A ``PUBLISHED`` stamp as a time (compared as times: ``...14.5Z`` is after ``...14Z``, as text it is not); None
    for anything else, a stamp of that form that is no real time (``2026-13-45T25:61:61Z``) too."""
    if not isinstance(stamp, str) or not PUBLISHED.match(stamp):
        return None
    try:
        return datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    except ValueError:
        return None


def _row(text: str) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    """One row of the answer and its product's attributes: ``ReadFailed`` (lasting) for a row that is not JSON or too
    deep to parse, not an object, or without product attributes."""
    try:
        row = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise _off_shape('the Price List answered a row that is not JSON') from error
    if not isinstance(row, Mapping):
        raise _off_shape('the Price List answered a row that is not an object')
    product = row.get('product')
    attributes = product.get('attributes') if isinstance(product, Mapping) else None
    if not isinstance(attributes, Mapping):
        raise _off_shape('the Price List answered a row with no product attributes')
    return row, attributes


def parse_rows(rows: Sequence[str], region: str, model_name: str) -> tuple[dict[str, str], str]:
    """The parts read (``PART_NAMES``' names to decimal strings) and the rows' latest ``publicationDate``, from the
    rows of ``model_name`` in ``region`` (any other row, and any usage type but the four of ``USAGE_TYPE``, is left
    out). No row of the model in the region, a part read twice, a required part (``REQUIRED_PARTS``) missing or a
    kept row off its shape (``_price``, ``PUBLISHED``) is ``ReadFailed`` (``lasting``); nothing is half read."""
    parts: dict[str, str] = {}
    published = ''
    seen = False
    for text in rows:
        row, attributes = _row(text)
        if attributes.get('model') != model_name:
            continue
        if attributes.get('regionCode') != region or attributes.get('feature') != FEATURE:
            continue
        seen = True
        usage = attributes.get('usagetype')
        usage_type = usage if isinstance(usage, str) else ''
        match = USAGE_TYPE.match(usage_type)
        if match is None:
            continue
        name = PART_NAMES[match['part']]
        if name in parts:
            raise _off_shape(f'two rows for {PART_SAID[name]} ({usage_type})')
        parts[name] = _text(_price(row, usage_type))
        stamp = row.get('publicationDate')
        instant = _instant(stamp)
        if not isinstance(stamp, str) or instant is None:  # (_instant is None for any but text: pyright's narrowing)
            raise _off_shape(f'{usage_type} was published at {_quoted(stamp)}, not a time of the Price List')
        latest = _instant(published)
        if latest is None or instant > latest:
            published = stamp
    if not seen:
        raise _off_shape(f'no Price List rows for {model_name} in {region}')
    missing = [PART_SAID[part] for part in REQUIRED_PARTS if part not in parts]
    if missing:
        raise _off_shape(f'no global standard {" or ".join(missing)} row for {model_name} in {region}')
    return parts, published


def _kept(record: object, model_id: str) -> tuple[dict[str, str], str]:
    """A stored record's good read of ``model_id``: its parts and when they were published; none (``{}``, '') when it
    holds no prices for the model (no good read yet, a quiet case); ``ReadFailed`` when it is off its shape (not an
    object, prices that are not an object, the model's entry not an object of known parts with the required ones, a
    part not a price: ``_figure``; ``published`` not ``PUBLISHED``)."""
    if not isinstance(record, Mapping):
        raise ReadFailed('the last read is not an object')
    prices = record.get('prices', {})
    if not isinstance(prices, Mapping):
        raise ReadFailed('the last read holds prices that are not an object')
    stored = prices.get(model_id)
    if stored is None:
        return {}, ''
    published = record.get('published')
    if (not isinstance(stored, Mapping) or not set(REQUIRED_PARTS) <= set(stored) <= set(PART_SAID)
            or not isinstance(published, str) or _instant(published) is None):
        raise ReadFailed('the last read is off its shape')
    return {str(part): _text(_figure(value, 'the last read')) for part, value in stored.items()}, published


def last_good(make_ssm: Callable[[], Any], name: str, model_id: str) -> tuple[dict[str, str], str]:
    """The last good read the stack's parameter holds for ``model_id`` (``_kept``); none on a Create
    (ParameterNotFound) or where it holds none, and none, logged, when it cannot be read or is off its shape."""
    try:
        value = make_ssm().get_parameter(Name=name)['Parameter']['Value']
    except Exception as error:  # noqa: BLE001 - the last read is best effort: the runtime keeps the default
        code = _error_code(error)
        if code != 'ParameterNotFound':
            logger.warning('No last Fable price read kept from %s (%s)', name, _plain(code))
        return {}, ''
    try:
        return _kept(json.loads(str(value)), model_id)
    except Exception as error:  # noqa: BLE001 - a stored value off its shape (a RecursionError too) keeps none
        said = error.why if isinstance(error, ReadFailed) else type(error).__name__
        logger.warning('No last Fable price read kept from %s (%s)', name, said)
        return {}, ''


def _parts_said(parts: Mapping[str, str]) -> str:
    """``input 8, output 40, cache read 0.2, cache write 10 USD per million tokens``."""
    said = ', '.join(f'{PART_SAID[name]} {parts[name]}' for name in PART_SAID if name in parts)
    return f'{said} USD per million tokens'


def notice(record: Mapping[str, Any], model_id: str) -> str:
    """The deploy output's sentence: what was read, or why not and the last read kept, then ``COUNTED``."""
    parts = record.get('prices', {}).get(model_id, {})
    region, published = record.get('region', ''), record.get('published', '')
    if record.get('status') == READ:
        return f"Read Fable 5.2's Price List price in {region} (published {published}): {_parts_said(parts)}. {COUNTED}"
    kept = f' The last good read (published {published}) is kept: {_parts_said(parts)}.' if parts else ''
    return f"The Price List read of Fable 5.2's price in {region} failed ({record.get('why', '')}).{kept} {COUNTED}"


def _read(make_pricing: Callable[[], Any], time_left: Callable[[], float], *, region: str, partition: str,
          model_name: str) -> tuple[dict[str, str], str]:
    """The parts read and when they were published (``fetch``, ``parse_rows``); a partition other than ``PARTITION``
    makes no call (``ReadFailed``, ``lasting``)."""
    if partition != PARTITION:
        raise _off_shape(f'the {_plain(partition)} partition, where the read is not known')
    return parse_rows(fetch(make_pricing(), region, model_name, time_left), region, model_name)


def read_record(make_pricing: Callable[[], Any], make_ssm: Callable[[], Any], *, region: str, partition: str,
                model_id: str, record_parameter: str, time_left: Callable[[], float] = lambda: float('inf')
                ) -> dict[str, Any]:
    """The record of one run (the module docstring): the parts read, or ``failed`` with why, whether it lasts and the
    last good read's prices (``last_good``), never raised."""
    try:
        parts, published = _read(make_pricing, time_left, region=region, partition=partition,
                                 model_name=READS[model_id])
    except Exception as error:  # noqa: BLE001 - recorded, never a failed deploy (voc-lead, 12-18)
        failed = error if isinstance(error, ReadFailed) else ReadFailed(type(error).__name__)
        kept, published = last_good(make_ssm, record_parameter, model_id)
        logger.warning('Fable price not read in %s (%s): %s', region, failed.why,
                       'the last good read is kept' if kept else 'no good read is kept')
        return {'status': FAILED, 'why': failed.why, 'lasting': failed.lasting, 'region': region,
                'published': published, 'prices': {model_id: kept} if kept else {}}
    return {'status': READ, 'why': '', 'lasting': False, 'region': region, 'published': published,
            'prices': {model_id: parts}}


def _checked(properties: Mapping[str, Any], function_region: str | None) -> tuple[str, str, str, str]:
    """The region (this function's own), the partition (the stack's, never blank), the model (one of ``READS``) and
    the record's parameter: each refused before any call when off its shape."""
    own = os.environ.get('AWS_REGION', '') if function_region is None else function_region
    region, partition, model_id, parameter = (str(properties.get(name, ''))
                                              for name in ('region', 'partition', 'model', 'recordParameter'))
    refused = [said for off, said in (
        (not region or region != own, f'region {region!r} is not this function\'s own ({own!r})'),
        (not partition, 'partition is the stack\'s partition, never blank'),
        (model_id not in READS, f'model is one of {sorted(READS)}, never {model_id!r}'),
        (not parameter.startswith('/'), f'recordParameter is a parameter name, never {parameter!r}')) if off]
    if refused:
        raise PriceRefused('; '.join(refused))
    return region, partition, model_id, parameter


def handler(event: Mapping[str, Any], context: object, pricing_factory: Callable[[str], Any] = _pricing,
            ssm_factory: Callable[[str], Any] = _ssm, function_region: str | None = None) -> dict[str, Any]:
    """The custom resource's entry point (``fable_price.handler``); the clients' factories and ``function_region``
    (``AWS_REGION`` by default) are injected so a test runs it with no network, and ``context`` gives the time left."""
    request = str(event.get('RequestType', ''))
    if request == 'Delete':
        logger.info('Delete: nothing to undo (the record goes with the stack)')
        return {'PhysicalResourceId': str(event.get('PhysicalResourceId', ''))}
    if request not in ('Create', 'Update'):
        raise PriceRefused(f'unknown request type {request!r}')
    return _answer(event.get('ResourceProperties', {}), pricing_factory, ssm_factory, function_region,
                   _time_left(context))


def _answer(properties: Mapping[str, Any], pricing_factory: Callable[[str], Any], ssm_factory: Callable[[str], Any],
            function_region: str | None, time_left: Callable[[], float]) -> dict[str, Any]:
    """A Create's or an Update's answer: the record of one read (``read_record``) and its notice."""
    region, partition, model_id, parameter = _checked(properties, function_region)
    record = read_record(lambda: pricing_factory(PRICING_REGION), lambda: ssm_factory(region), region=region,
                         partition=partition, model_id=model_id, record_parameter=parameter, time_left=time_left)
    logger.info('Fable price in %s: %s', region, record)
    return {'PhysicalResourceId': f'fable-price-{region}',
            'Data': {'record': json.dumps(record, sort_keys=True, separators=(',', ':')),
                     'runtime': json.dumps({**record, 'why': ''}, sort_keys=True, separators=(',', ':')),
                     'notice': notice(record, model_id)}}
