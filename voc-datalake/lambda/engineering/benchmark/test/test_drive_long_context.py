"""(8.00.00) The comparison's driver prices each send by its model's long-context tier (benchmark/drive.py).

Before 8.00.00 the driver refused any send whose estimated input passed 200,000 tokens and stopped on an answer past
it, a figure from no AWS source, as its rows held no long-context price. The figures and the rule now come from the
one table (shared/model_prices.py, through ``caps.DEFAULT_LONG_CONTEXT``): Haiku 5.5 alone has a tier (its Amazon
Bedrock model card: a prompt over 100,000 tokens is billed at its "Long Context" rows; exactly 100,000 is standard;
the other eight models' cards name none), on the global profile and the ``us.`` one (10% more, as the Price List's
in-region rows read on 2026-12-26). A send's reservation is priced on its worst-case input, its answer on its own.

These tests need wt/split-y6 merged (caps' ``LongContextPrice``, ``DEFAULT_LONG_CONTEXT``, ``TokenPrices.for_call``
and model_prices.py's 100,000-token threshold).
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from engineering.benchmark import drive
from engineering.benchmark.case_budget import request_bytes
from engineering.runtime.caps import DEFAULT_TOKEN_PRICES, TokenPrice, TokenPrices, token_usd

HAIKU = 'global.anthropic.claude-haiku-5-5'
US_HAIKU = 'us.anthropic.claude-haiku-5-5'
SONNET = 'global.anthropic.claude-sonnet-5-5'
MAX_TOKENS = 32_000
PRICES = drive.comparison_prices()
#: Haiku 5.5's long-context rows as the AWS Price List API gave them on 2026-12-26 (us-west-2, standard tier): the
#: global profile's, and the in-region (``us.``) profile's.
HAIKU_LONG = TokenPrice(Decimal('0.50'), Decimal('2.50'), Decimal('0.05'), Decimal('0.625'))
US_HAIKU_LONG = TokenPrice(Decimal('0.55'), Decimal('2.75'), Decimal('0.055'), Decimal('0.6875'))


class Answering:
    """A model that answers every call with ``usage``."""

    def __init__(self, usage: dict[str, int]) -> None:
        self.calls: list[str] = []
        self._usage = usage

    def converse(self, **request: Any) -> dict[str, Any]:
        self.calls.append(str(request['modelId']))
        return {'output': {'message': {'role': 'assistant', 'content': [{'text': 'nothing'}]}},
                'stopReason': 'end_turn', 'usage': dict(self._usage)}


def _request(model: str, text_bytes: int) -> dict[str, Any]:
    return {'modelId': model, 'messages': [{'role': 'user', 'content': [{'text': 'x' * text_bytes}]}],
            'inferenceConfig': {'maxTokens': MAX_TOKENS}}


def _at(price: TokenPrice, model: str, tokens_in: int, tokens_out: int) -> Decimal:
    """``tokens_in`` and ``tokens_out`` of ``model`` at ``price`` alone (no tier), as ``token_usd`` rounds."""
    return token_usd(TokenPrices(prices={model: price}, long_context={}), model, tokens_in, tokens_out)


def _send(tmp_path: Path, request: dict[str, Any], usage: dict[str, int]) -> tuple[list[dict[str, Any]], str]:
    """One send through a meter on a fresh ledger: the ledger's lines and why the command stopped ('' when not)."""
    path = tmp_path / 'ledger.jsonl'
    path.write_text('')
    model = Answering(usage)
    with drive.Ledger.open(path, Decimal(100), Decimal(150), new=False) as ledger:
        drive.Metered(model, ledger, PRICES, {}).converse(**request)
        refused = ledger.refused
    assert model.calls == [request['modelId']]
    return [json.loads(line) for line in path.read_text().splitlines()], refused


def _usd(lines: list[dict[str, Any]], kind: str) -> Decimal:
    return Decimal(next(line['usd'] for line in lines if line['kind'] == kind))


def test_the_prices_hold_haiku_5_5s_tier_on_both_profiles_at_100000_tokens_and_no_other_models():
    assert sorted(PRICES.long_context) == [HAIKU, US_HAIKU]
    assert [(tier.from_tokens, tier.price) for tier in (PRICES.long_context[HAIKU], PRICES.long_context[US_HAIKU])] \
        == [(100_000, HAIKU_LONG), (100_000, US_HAIKU_LONG)]


def test_an_answer_is_priced_by_its_own_input_standard_up_to_100000_tokens_long_context_over(tmp_path: Path):
    standard = DEFAULT_TOKEN_PRICES[HAIKU]
    request = _request(HAIKU, 100_000)   # (its bytes and margin pass the threshold: each send reserved long)
    settled = []
    for tokens_in in (99_999, 100_000, 100_001):
        lines, refused = _send(tmp_path, request, {'inputTokens': tokens_in, 'outputTokens': 10})
        settled.append((_usd(lines, 'call'), refused))
    assert settled == [(_at(standard, HAIKU, 99_999, 10), ''), (_at(standard, HAIKU, 100_000, 10), ''),
                       (_at(HAIKU_LONG, HAIKU, 100_001, 10), '')]


def test_a_send_that_could_pass_the_threshold_is_reserved_at_the_long_context_figures(tmp_path: Path):
    request = _request(HAIKU, 300_000)
    worst_in = request_bytes(request) + drive.INPUT_MARGIN_TOKENS
    lines, refused = _send(tmp_path, request, {'inputTokens': 50_000, 'outputTokens': 10})
    assert (_usd(lines, 'reserve'), _usd(lines, 'call'), refused) == (
        _at(HAIKU_LONG, HAIKU, worst_in, MAX_TOKENS), _at(DEFAULT_TOKEN_PRICES[HAIKU], HAIKU, 50_000, 10), '')


def test_a_send_whose_worst_case_stays_under_the_threshold_is_reserved_at_the_standard_figures(tmp_path: Path):
    request = _request(HAIKU, 1_000)
    worst_in = request_bytes(request) + drive.INPUT_MARGIN_TOKENS
    assert worst_in <= 100_000
    lines, _refused = _send(tmp_path, request, {'inputTokens': 500, 'outputTokens': 10})
    assert _usd(lines, 'reserve') == _at(DEFAULT_TOKEN_PRICES[HAIKU], HAIKU, worst_in, MAX_TOKENS)


def test_the_us_profile_is_priced_by_its_own_long_context_rows(tmp_path: Path):
    lines, _refused = _send(tmp_path, _request(US_HAIKU, 100_000), {'inputTokens': 100_001, 'outputTokens': 10})
    assert _usd(lines, 'call') == _at(US_HAIKU_LONG, US_HAIKU, 100_001, 10)


def test_a_model_whose_card_names_no_tier_is_sent_and_priced_standard_past_the_old_200000_limit(tmp_path: Path):
    lines, refused = _send(tmp_path, _request(SONNET, 250_000), {'inputTokens': 250_000, 'outputTokens': 10})
    assert (_usd(lines, 'call'), refused) == (_at(DEFAULT_TOKEN_PRICES[SONNET], SONNET, 250_000, 10), '')
