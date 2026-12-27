"""(7.617.00) The deploy's Price List read of Fable 5.2's price as the runtime takes it (caps.py ``model_prices``,
``ENGINEERING_MODEL_PRICE_READ``; lib/stacks/engineering-fable-price.ts): voc-lead's rulings of 12-18. The default is
the floor, a read only raises it part by part, a failed read keeps the last good one, a read never prices a model of
its own, and a ``-c engineeringModelPrices`` row wins over a read; a read off its shape is left out, never refused."""
from __future__ import annotations

import json
import logging
from decimal import Decimal
from typing import Any

import pytest

from engineering.runtime import caps, handler
from engineering.runtime.caps import DEFAULT_TOKEN_PRICES, TokenPrice, model_prices

FABLE = 'global.anthropic.claude-fable-5-2'
#: (8.00.00) A fictional id: every model the Price List prices is in the caps' defaults now.
UNPRICED = 'global.example.unpriced-model-1'


def _read(status: str = 'read', prices: dict[str, dict[str, str]] | None = None, **fields: Any) -> str:
    return json.dumps({'status': status, 'why': '', 'region': 'us-west-2', 'published': '2026-12-18T21:30:14Z',
                       'prices': {FABLE: {'input': '9', 'output': '45'}} if prices is None else prices, **fields})


def test_a_read_above_the_default_raises_it_part_by_part() -> None:
    read = _read(prices={FABLE: {'input': '9', 'output': '38', 'cacheWrite': '12'}})
    assert model_prices(None, read).of(FABLE) == TokenPrice(Decimal('9'), Decimal('40.00'), Decimal('0.20'),
                                                            Decimal('12'))


def test_a_lower_read_keeps_the_default() -> None:
    read = _read(prices={FABLE: {'input': '7', 'output': '30', 'cacheRead': '0.1', 'cacheWrite': '9'}})
    assert model_prices(None, read).of(FABLE) == DEFAULT_TOKEN_PRICES[FABLE]


def test_a_failed_read_keeps_the_last_good_one_and_the_floor() -> None:
    # (the resource keeps the last good read's prices with a failed status: they stand, the default under them)
    kept = _read('failed', prices={FABLE: {'input': '9', 'output': '45'}}, why='GetProducts: Throttling')
    assert model_prices(None, kept).of(FABLE) == TokenPrice(Decimal('9'), Decimal('45'), Decimal('0.20'),
                                                            Decimal('10.00'))
    # (nothing kept: the default)
    assert model_prices(None, _read('failed', prices={})).of(FABLE) == DEFAULT_TOKEN_PRICES[FABLE]


def test_an_unpriced_model_stays_unpriced() -> None:
    read = _read(prices={UNPRICED: {'input': '1', 'output': '2'}})
    prices = model_prices(None, read)
    assert UNPRICED not in prices.prices
    assert prices.prices == model_prices(None).prices
    # (so it is priced at the dearest listed, never at the read's figure)
    assert prices.of(UNPRICED) == prices.dearest()


def test_the_override_row_beats_a_higher_read() -> None:
    setting = json.dumps({FABLE: {'input': '7', 'output': '35'}})
    # (8.00.00: its cache parts left out, priced from its input: the read at 7, the write at 1.25 times it)
    assert model_prices(setting, _read()).of(FABLE) == TokenPrice(Decimal('7'), Decimal('35'), Decimal('7'),
                                                                  Decimal('8.75'))


@pytest.mark.parametrize('read', [
    'not json', '[]', json.dumps({'status': 'read'}),
    _read(prices={FABLE: {'input': 'nine'}}),
    _read(prices={FABLE: {'input': '9', 'output': '45', 'cacheWrite1h': '16'}}),
    _read(prices={FABLE: {'input': '1001', 'output': '45'}}),
    _read(prices={'bad id!': {'input': '9', 'output': '45'}}),
], ids=['not-json', 'not-an-object', 'no-prices', 'not-a-number', 'unknown-part', 'over-the-cap', 'bad-id'])
def test_a_read_off_its_shape_is_left_out_never_refused(read: str, caplog: pytest.LogCaptureFixture) -> None:
    caps._read_once.cache_clear()
    with caplog.at_level(logging.WARNING):
        assert model_prices(None, read).of(FABLE) == DEFAULT_TOKEN_PRICES[FABLE]
    assert 'the Price List read is off its shape' in caplog.text


def _refused(raw: str) -> tuple[str, str] | None:
    """What ``price_read`` raises for ``raw`` (its type and message), or None: an error of another type is compared,
    never let through."""
    try:
        caps.price_read(raw)
    except Exception as error:  # noqa: BLE001 - compared below
        return type(error).__name__, str(error)
    return None


NAMES_FIELDS = f'{caps.MODEL_PRICE_READ_ENV} names status, why, region, published and prices (and lasting, a boolean)'
MAPS_IDS = f'{caps.MODEL_PRICE_READ_ENV} maps a model id to an object of its prices'


def _without(field: str) -> str:
    record = json.loads(_read())
    del record[field]
    return json.dumps(record)


@pytest.mark.parametrize(('raw', 'said'), [
    (_without('status'), NAMES_FIELDS), (_without('why'), NAMES_FIELDS), (_without('region'), NAMES_FIELDS),
    (_without('published'), NAMES_FIELDS), (_without('prices'), NAMES_FIELDS),
    (_read(prices={'bad id!': {'input': '9', 'output': '45'}}), MAPS_IDS),
    (json.dumps({**json.loads(_read()), 'prices': {FABLE: ['input', 'output']}}), MAPS_IDS),
], ids=['no-status', 'no-why', 'no-region', 'no-published', 'no-prices', 'bad-id', 'parts-a-list'])
def test_a_record_off_its_shape_is_refused_by_its_own_check(raw: str, said: str) -> None:
    assert _refused(raw) == ('ValueError', said)


def test_dearest_rises_with_a_raised_read() -> None:
    assert model_prices(None, _read()).of('a-model-nobody-prices').output == Decimal('45')


@pytest.mark.parametrize('raw', [None, '', '  '])
def test_no_read_is_none(raw: str | None) -> None:
    assert caps.price_read(raw) is None
    assert model_prices(None, raw).prices == dict(DEFAULT_TOKEN_PRICES)


def test_the_runtimes_pricing_and_its_token_price_take_the_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('ENGINEERING_MODEL_PRICES', raising=False)
    monkeypatch.setenv(caps.MODEL_PRICE_READ_ENV, _read())
    assert handler._pricing().tokens.of(FABLE) == TokenPrice(Decimal('9'), Decimal('45'), Decimal('0.20'),
                                                             Decimal('10.00'))
    # (one million of each at 9 and 45)
    assert handler._token_price(FABLE, 1_000_000, 1_000_000) == Decimal('54')


def test_a_read_off_its_shape_is_warned_of_once_per_value(caplog: pytest.LogCaptureFixture) -> None:
    # (the runtime prices every usage event from one environment: one warning, not one per event)
    caps._read_once.cache_clear()
    with caplog.at_level(logging.WARNING):
        for _ in range(3):
            assert model_prices(None, 'not json').of(FABLE) == DEFAULT_TOKEN_PRICES[FABLE]
    assert caplog.text.count('the Price List read is off its shape') == 1


def test_lasting_is_read_and_defaults_to_false() -> None:
    lasting = caps.price_read(_read('failed', prices={}, why='no Price List rows', lasting=True))
    assert lasting is not None
    assert lasting.lasting is True
    earlier = caps.price_read(_read())
    assert earlier is not None
    assert earlier.lasting is False


def inject_too_deep(monkeypatch: pytest.MonkeyPatch, marker: str) -> str:
    """``marker``, a text the JSON parser now takes as nested too deep: its RecursionError injected, since the real
    depth at which the parser gives up moves with the interpreter and the thread's stack (and is past the 4 KB a
    parameter or an environment holds: the guards it reaches are a defence). Shared by the price read's tests."""
    real = json.loads

    def loads(text: Any, *args: Any, **kwargs: Any) -> Any:
        if text == marker:
            raise RecursionError('maximum recursion depth exceeded while decoding a JSON array')
        return real(text, *args, **kwargs)

    monkeypatch.setattr(json, 'loads', loads)
    return marker


def test_a_read_too_deep_to_parse_is_off_its_shape(monkeypatch: pytest.MonkeyPatch) -> None:
    inject_too_deep(monkeypatch, 'too deep')
    try:
        caps.price_read('too deep')
    except Exception as error:  # noqa: BLE001 - which one is the assertion
        raised: object = error
    else:
        raised = None
    assert isinstance(raised, ValueError)
    assert 'is not JSON' in str(raised)


def test_the_kept_prices_are_read_only() -> None:
    read = caps.price_read(_read())
    assert read is not None
    prices: Any = read.prices
    with pytest.raises(TypeError):
        prices[FABLE]['input'] = Decimal(1)
    with pytest.raises(TypeError):
        prices['another'] = {}


@pytest.mark.parametrize('status', ['READ', 'ok', ''], ids=['capitals', 'another-word', 'empty'])
def test_a_status_neither_read_nor_failed_is_off_its_shape(status: str) -> None:
    with pytest.raises(ValueError, match='has a status of read or failed'):
        caps.price_read(_read(status))


def test_a_lasting_that_is_not_a_boolean_is_off_its_shape() -> None:
    with pytest.raises(ValueError, match='lasting, a boolean'):
        caps.price_read(_read('failed', lasting='yes'))
