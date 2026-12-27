"""(7.617.00) Readiness's ``fable_price`` (engineering/readiness.py): what the runtime prices Fable 5.2 at, from the
deploy's Price List read. Advice, never required, never a refusal (voc-lead, 12-18): a warning, where no
``-c engineeringModelPrices`` row sets Fable, when the read failed (a lasting failure but no rows and a partition
asking for a report) or raised input or output above the release's default (a cache part raised alone passes, saying
so); a warning when the record cannot be read or is off its shape; a pass at the default, with a row for Fable (it
wins; the pass says a failed read and how the row compares with the read, with the list price where the row is below
it), under the eu scope and with no record. The Agents API reads the record at request time
(``model_choices.readiness_env``)."""
from __future__ import annotations

import json
from dataclasses import replace
from decimal import Decimal
from typing import Any

import pytest
from botocore.exceptions import BotoCoreError, ClientError

from engineering import model_choices
from engineering.readiness import (
    AGREEMENT_FIX,
    CACHE_ALONE_SAID,
    CHECK_IDS,
    NO_FABLE_PRICE,
    OWN_PRICE,
    PRICE_DENIED,
    PRICE_LASTING,
    PRICE_LASTING_REPORTED,
    PRICE_NOTICE_SAID,
    PRICE_RECORD_OFF,
    PRICE_REPORT,
    PRICE_REREAD,
    PRICE_UNREADABLE_FIX,
    RAISED_STAYS,
    REQUIRED,
    RERUN,
    ROW_BELOW_SAID,
    ROW_KEEP_SAID,
    evaluate,
)
from engineering.readiness_aws import settings_from_environment
from engineering.runtime.caps import CACHE_WRITE_PER_INPUT
from engineering.runtime.harness.model_choice import FABLE_NOT_OFFERED, unreadable
from engineering.runtime.harness.retention_record import PRICE_RECORD, RetentionRecords
from engineering.test.test_readiness import SETTINGS, SUBJECT, Ports, checks

FABLE = 'global.anthropic.claude-fable-5-2'
PARAMETER = '/voc/engineering-fable/price-read'
DEFAULT_SAID = 'input 8, output 40, cache read 0.2, cache write 10 USD per million tokens'


#: Fable's default figures, as a read at the default records them.
DEFAULT_PARTS = {'input': '8', 'output': '40', 'cacheRead': '0.2', 'cacheWrite': '10'}


def _record(status: str = 'read', parts: dict[str, str] | None = None, why: str = '', lasting: bool = False) -> str:
    """A price record as the resource writes it: Fable's ``parts`` (the default's when None; none kept when ``{}``)."""
    kept = DEFAULT_PARTS if parts is None else parts
    return json.dumps({'status': status, 'why': why, 'lasting': lasting, 'region': 'us-west-2',
                       'published': '2026-12-18T21:30:14Z', 'prices': {FABLE: kept} if kept else {}})


def _check(**settings: Any) -> Any:
    return checks(settings=replace(SETTINGS, **settings))['fable_price']


def test_it_follows_the_retention_check_and_is_never_required() -> None:
    assert CHECK_IDS.index('fable_price') == CHECK_IDS.index('fable_retention') + 1
    assert 'fable_price' not in REQUIRED
    report = evaluate(SUBJECT, Ports(), replace(SETTINGS, fable_price=_record('failed', {}, 'x')), only=REQUIRED)
    assert 'fable_price' not in {check.id for check in report.checks}
    assert not _check(fable_price=_record('failed', {}, 'x')).blocking


def test_a_read_at_the_default_passes() -> None:
    check = _check(fable_price=_record())
    assert (check.status, check.fix) == ('pass', '')
    assert check.detail == (f"Fable 5.2 is priced at the release's default ({DEFAULT_SAID}): its Price List price in "
                            'us-west-2 (published 2026-12-18T21:30:14Z) is not above it.')


def test_a_read_that_holds_no_fable_price_passes_saying_so() -> None:
    # (a hand edit that keeps the shape: no comparison is claimed, as the row's pass says it)
    check = _check(fable_price=_record(parts={}))
    assert (check.status, check.fix) == ('pass', '')
    assert check.detail == (f"Fable 5.2 is priced at the release's default ({DEFAULT_SAID}): the Price List read in "
                            'us-west-2 (published 2026-12-18T21:30:14Z) holds no Fable 5.2 price.')


def test_a_lower_read_passes_at_the_default() -> None:
    check = _check(fable_price=_record(parts={'input': '7', 'output': '30'}))
    assert check.status == 'pass'
    assert DEFAULT_SAID in check.detail


def test_a_read_that_raised_the_price_warns_part_by_part() -> None:
    check = _check(fable_price=_record(parts={'input': '8', 'output': '44', 'cacheRead': '0.2', 'cacheWrite': '10'}))
    assert check.status == 'warn'
    assert check.detail == ("Fable 5.2's Price List price in us-west-2 (published 2026-12-18T21:30:14Z) is above the "
                            "release's default, so the runtime prices Fable 5.2 at it: output 44 (default 40) USD per "
                            "million tokens. Runs on Fable 5.2 reach their cost cap, their flow's budget and, where "
                            'it is on, the hard cap sooner.')
    assert check.fix == ("Nothing has to be done: a run's cost cap, its flow's budget and, where it is on, the hard "
                         f'cap count the higher price, as they are meant to. {RAISED_STAYS} {OWN_PRICE}')
    # (it stays while a read finds the price above the default, each new release reading again; a row would freeze
    # the price)
    assert RAISED_STAYS == ("This warning stays until a read no longer finds input or output above the release's "
                            'default (each new release reads it again); do not set a -c engineeringModelPrices row '
                            'only to clear it: the row wins over every later read.')


def test_a_raised_cache_part_alone_passes_saying_the_caps_are_unchanged() -> None:
    # (voc-lead's ruling 2: the caps count input and output alone, so a warning would change nothing)
    check = _check(fable_price=_record(parts={'input': '8', 'output': '40', 'cacheWrite': '16'}))
    assert (check.status, check.fix) == ('pass', '')
    assert check.detail == ("Fable 5.2's Price List price in us-west-2 (published 2026-12-18T21:30:14Z) is above the "
                            "release's default, so the runtime prices Fable 5.2 at it: cache write 16 (default 10) USD "
                            f'per million tokens. {CACHE_ALONE_SAID}')
    assert CACHE_ALONE_SAID == ('The cost caps count input and output tokens alone, so they are unchanged, and '
                                'nothing has to be done.')


def test_a_failed_read_warns_and_says_the_last_good_one_is_kept() -> None:
    kept = _check(fable_price=_record('failed', {'input': '9', 'output': '45'}, 'GetProducts: Throttling'))
    assert kept.status == 'warn'
    assert kept.detail == ("Fable 5.2's Price List read in us-west-2 failed at the price resource's last run, a new "
                           "release's deploy or a new retry value's (GetProducts: Throttling), so the runtime prices "
                           'Fable 5.2 at the higher of the last good read '
                           "(published 2026-12-18T21:30:14Z) and the release's default: input 9, output 45, cache read "
                           '0.2, cache write 10 USD per million tokens.')
    assert kept.fix == f'Nothing is refused for it. {PRICE_REREAD} {PRICE_NOTICE_SAID} {OWN_PRICE}'
    # (the price kept is the detail's, said once: "that price", true whether or not a good read was kept)
    assert PRICE_REREAD.startswith('Nothing has to be done: the runtime keeps that price (a rise in the Price List '
                                   'since, which a failed read cannot see, is not counted), and the next release '
                                   'reads the price again. To read it sooner, run your usual full deploy')
    none = _check(fable_price=_record('failed', {}, 'GetProducts: Throttling'))
    assert none.status == 'warn'
    assert none.detail.endswith(f"so the runtime prices Fable 5.2 at the release's default: {DEFAULT_SAID}.")


def test_a_failure_a_new_read_cannot_change_offers_no_re_read() -> None:
    # (a region with no rows: the same answer again, and no report; a partition and a shape failure have their own)
    check = _check(fable_price=_record('failed', {}, 'no Price List rows for Claude Fable 5.2 in us-west-2', True))
    assert check.status == 'warn'
    assert check.detail.endswith(f"so the runtime prices Fable 5.2 at the release's default: {DEFAULT_SAID}.")
    assert check.fix == f'Nothing is refused for it. {PRICE_LASTING}'
    # (an expected warning: nothing has to be done, the row only an option where the region lists a price)
    assert PRICE_LASTING.startswith('Nothing has to be done: a new read gives the same answer until the Price List or '
                                    'this release changes')
    # (where the list price is shown: the Price List may hold no figure for it)
    assert PRICE_LASTING.endswith("Meanwhile the runtime keeps that price; where this region lists a price (Amazon "
                                  "Bedrock's pricing page shows it: the global cross-region standard price, not the "
                                  "in-region one), it may be above it, so to count the region's list price, set it "
                                  'with '
                                  '-c engineeringModelPrices. That row then wins over every later read: remove it '
                                  'once the read works.')
    assert 'modelAgreementRetry' not in check.fix


def test_a_denied_read_says_what_to_check_if_a_re_read_is_denied_too() -> None:
    # (a re-read clears a denial while the new role's policy propagates; one denied for good needs the policy fixed)
    check = _check(fable_price=_record('failed', {}, 'GetProducts: AccessDeniedException'))
    assert check.fix == f'Nothing is refused for it. {PRICE_REREAD} {PRICE_DENIED} {PRICE_NOTICE_SAID} {OWN_PRICE}'
    assert PRICE_DENIED == ('If that read is denied too, something denies pricing:GetProducts in us-east-1 to the '
                            "price resource's role (VocProcessingStack): its policy, a service control policy or a "
                            'permissions boundary. Allow it there, then read it again the same way.')


def test_an_unreadable_record_with_no_parameter_named_names_the_records_pattern() -> None:
    check = _check(fable_price=unreadable('AccessDeniedException'), fable_price_parameter='')
    assert check.fix == PRICE_UNREADABLE_FIX.format(parameter='/[<prefix>-]voc/engineering-fable/price-read')


def test_a_lasting_failure_off_its_shape_asks_for_a_report_first() -> None:
    # (voc-lead's ruling 3: a shape change is ours to fix, and only the operator can see it)
    check = _check(fable_price=_record('failed', {}, 'two rows for output (USW2-MP:USW2_output_tokens_global_standard-'
                                       'Units)', True))
    assert check.fix == f'Nothing is refused for it. {PRICE_LASTING_REPORTED}'
    # (the report first, the one thing asked; what is left beyond it is PRICE_LASTING's, nothing has to be done)
    rest = PRICE_LASTING.removeprefix('Nothing has to be done: ')
    assert rest.startswith('a new read gives the same answer')
    assert f'{PRICE_REPORT} Beyond that report, nothing has to be done: {rest}' == PRICE_LASTING_REPORTED
    assert PRICE_REPORT == ("A lasting failure like this one means the Price List answered what this release cannot "
                            "read, so one thing is asked: report it in the repository's issues (if one is already "
                            "open for it, add to it) with VocProcessingStack's FablePriceRead output, which says why "
                            'the read failed.')


def test_a_row_set_after_a_lasting_shape_failure_still_asks_for_the_report() -> None:
    # (PRICE_LASTING itself offers the row: following it must not drop ruling 3's report)
    shape = 'two rows for output (USW2-MP:USW2_output_tokens_global_standard-Units)'
    said = _row_said(price_in=9, price_out=45) + f' The last Price List read failed ({shape});'
    alone = _row_check({'input': '9', 'output': '45'}, _record('failed', {}, shape, True))
    assert (getattr(alone, 'status', alone), getattr(alone, 'fix', None)) == ('pass', '')
    assert getattr(alone, 'detail', alone) == f'{said} no good read is kept to compare the row with. {PRICE_REPORT}'
    kept = _row_check({'input': '9', 'output': '45'}, _record('failed', {'input': '9', 'output': '45'}, shape, True))
    assert getattr(kept, 'detail', kept) == (f'{said} the row is compared with the last good read. {PRICE_REPORT} The '
                                             "row is not below the Price List's read (published 2026-12-18T21:30:14Z) "
                                             'on input or output.')


@pytest.mark.parametrize('why', ['no Price List rows for Claude Fable 5.2 in us-west-2',
                                 'the aws-cn partition, where the read is not known'], ids=['no-rows', 'partition'])
def test_a_row_set_after_a_lasting_no_rows_or_partition_failure_asks_for_no_report(why: str) -> None:
    # (the row's pass says the failure as the warning would: the two exclusions hold there too)
    check = _row_check({'input': '9', 'output': '45'}, _record('failed', {}, why, True))
    assert (getattr(check, 'status', check), getattr(check, 'detail', None)) == (
        'pass', _row_said(price_in=9, price_out=45) + f' The last Price List read failed ({why}); no good read is kept '
        'to compare the row with.')


def test_a_lasting_failure_of_a_partition_asks_for_no_report() -> None:
    check = _check(fable_price=_record('failed', {}, 'the aws-cn partition, where the read is not known', True))
    assert check.fix == f'Nothing is refused for it. {PRICE_LASTING}'


def test_the_re_read_says_what_else_the_retry_value_does() -> None:
    assert 'retries the Bedrock model agreements' in PRICE_REREAD
    # (the retention's reach, the whole account in this region, and what aws_review lets AWS do: deployment.md's words)
    assert ("runs the Fable retention resource again: with -c engineeringFableRetention on (the default) it sets the "
            "whole account's data retention in this region to aws_review where the mode reads inherit or default, "
            "which lets AWS review prompts and responses for abuse and keep Claude Fable 5.2's request data within AWS "
            'for up to 30 days, and under which Bedrock there invokes only models that support aws_review '
            '(docs/deployment.md, engineeringFableRetention), and then, where the mode reads aws_review, accepts Fable '
            "5.2's agreement offer if it is not yet AVAILABLE.") in PRICE_REREAD
    # (the switch is one of the retention resource's properties: it holds only while every later deploy keeps it)
    assert ('To have the retention resource only read the mode and the agreement, add '
            '-c engineeringFableRetention=false to that deploy and every later one; Fable 5.2 then runs only where the '
            'mode already reads aws_review and its agreement is AVAILABLE.') in PRICE_REREAD


def test_the_operators_row_wins_and_passes() -> None:
    setting = json.dumps({FABLE: {'input': '9', 'output': '45'}})
    check = _check(fable_price=_record(parts={'input': '9', 'output': '45', 'cacheRead': '0.3'}), model_prices=setting)
    assert (check.status, check.fix) == ('pass', '')
    # (after a good read the row is not below: when it can go is said)
    assert check.detail == ("-c engineeringModelPrices sets Fable 5.2's price here: the runtime prices it at that "
                            '(input 9, output 45, cache read 9, cache write 11.25 USD per million tokens), not at the '
                            "Price List's. The row is not below the Price List's read (published "
                            f'2026-12-18T21:30:14Z) on input or output. {ROW_KEEP_SAID}')
    # (and what the runtime counts then: the floor, ruling 4)
    assert ROW_KEEP_SAID == ('If the row was set only to count the list price while the read failed, the read works '
                             "now: remove it, and the runtime counts the higher of the read and the release's default.")


def _row_said(*, price_in: int, price_out: int) -> str:
    """What readiness says of a ``-c engineeringModelPrices`` row for Fable naming its input and output only: since
    8.00.00 the runtime prices its cache read at its input and its cache write at ``CACHE_WRITE_PER_INPUT`` times it
    (runtime/caps.py ``override_row``)."""
    cache_write = Decimal(price_in) * CACHE_WRITE_PER_INPUT
    return (f"-c engineeringModelPrices sets Fable 5.2's price here: the runtime prices it at that (input {price_in}, "
            f"output {price_out}, cache read {price_in}, cache write {cache_write} USD per million tokens), not at the "
            "Price List's.")


def _row_check(row: dict[str, str], record: str) -> Any:
    """The check for a ``-c engineeringModelPrices`` row for Fable and a record, or what it raised (compared at the
    assertion, never let through as an error)."""
    try:
        return _check(fable_price=record, model_prices=json.dumps({FABLE: row}))
    except Exception as error:  # noqa: BLE001 - compared by the caller
        return error


def _below(parts: str) -> str:
    return (f" The row is below the Price List's {parts} USD per million tokens (published 2026-12-18T21:30:14Z), so a "
            "run's cost cap, its flow's budget and, where it is on, the hard cap count less than the list price. "
            f'{ROW_BELOW_SAID}')


def test_a_row_below_a_kept_read_wins_and_passes_naming_the_list_price() -> None:
    # (ruling 1: the row wins; ruling 5 warns only of a failed read or a raised price, so the read in hand is said in
    # the pass, never a warning a private price could not clear)
    check = _row_check({'input': '7', 'output': '45'},
                       _record('failed', {'input': '9', 'output': '45'}, 'GetProducts: Throttling'))
    assert (getattr(check, 'status', check), getattr(check, 'fix', None)) == ('pass', '')
    # (the failed read is said, and that the row is compared with the last good one)
    assert check.detail == (_row_said(price_in=7, price_out=45) + ' The last Price List read failed (GetProducts: '
                            'Throttling); the row is compared with the last good read.' + _below('input 9'))
    assert ROW_BELOW_SAID == ('That is right for a price the account pays (a private or discounted one); if it pays '
                              'the list price, raise the row to it or remove it.')


def test_a_row_below_a_read_on_output_or_on_both_parts_names_each() -> None:
    read = _record(parts={'input': '9', 'output': '45'})
    output = _row_check({'input': '9', 'output': '40'}, read)
    assert (getattr(output, 'status', output), getattr(output, 'detail', None)) == (
        'pass', _row_said(price_in=9, price_out=40) + _below('output 45'))
    both = _row_check({'input': '7', 'output': '40'}, read)
    assert (getattr(both, 'status', both), getattr(both, 'detail', None)) == (
        'pass', _row_said(price_in=7, price_out=40) + _below('input 9, output 45'))


def test_a_row_at_a_kept_read_passes_saying_the_failed_read_and_not_below() -> None:
    check = _row_check({'input': '9', 'output': '45'},
                       _record('failed', {'input': '9', 'output': '45'}, 'GetProducts: Throttling'))
    assert (getattr(check, 'status', check), getattr(check, 'detail', None)) == (
        'pass', _row_said(price_in=9, price_out=45) + ' The last Price List read failed (GetProducts: Throttling); the '
        "row is compared with the last good read. The row is not below the Price List's read (published "
        '2026-12-18T21:30:14Z) on input or output.')


def test_a_row_with_a_read_that_holds_no_fable_price_passes_saying_so() -> None:
    # (a hand edit that keeps the shape: no comparison, and no removal cue, on a read that holds no Fable price)
    check = _row_check({'input': '7', 'output': '35'}, _record(parts={}))
    assert (getattr(check, 'status', check), getattr(check, 'detail', None)) == (
        'pass', _row_said(price_in=7, price_out=35) + ' The Price List read (published 2026-12-18T21:30:14Z) holds no '
        'Fable 5.2 price to compare the row with.')


def test_the_re_read_and_the_agreement_fixes_share_one_how_to() -> None:
    assert f'To read it sooner, {RERUN}. That value also retries' in PRICE_REREAD
    assert f'or {RERUN}: the retention resource accepts it' in AGREEMENT_FIX


def test_a_row_with_no_fable_read_kept_passes_saying_the_failed_read_and_no_kept_one() -> None:
    check = _row_check({'input': '7', 'output': '35'}, _record('failed', {}, 'GetProducts: Throttling'))
    assert (getattr(check, 'status', check), getattr(check, 'detail', None)) == (
        'pass', _row_said(price_in=7, price_out=35) + ' The last Price List read failed (GetProducts: Throttling); '
        'no good read is kept to compare the row with.')


def test_own_price_says_it_is_for_a_price_the_account_pays() -> None:
    assert OWN_PRICE == ('If the account pays a price of its own (a private or discounted one), deploy with '
                         '-c engineeringModelPrices: the cost caps then count that row as given, even below the list '
                         'price.')


def test_no_record_passes_saying_no_role_runs_fable_and_eu_says_not_offered() -> None:
    assert (_check().status, _check().detail) == ('pass', NO_FABLE_PRICE)
    eu = _check(fable_price=_record(), inference_scope='eu')
    assert (eu.status, eu.detail) == ('pass', f'{FABLE_NOT_OFFERED} No price is read for it.')


def test_an_unreadable_record_warns_with_what_to_check() -> None:
    check = _check(fable_price=unreadable('AccessDeniedException'), fable_price_parameter=PARAMETER)
    assert check.status == 'warn'
    assert check.detail == ('The Agents API could not read the Fable 5.2 price record (AccessDeniedException). The '
                            'runtime prices Fable 5.2 from its own copy, taken at its last deploy (or at the '
                            '-c engineeringModelPrices row where one sets Fable); nothing is refused for it.')
    assert check.fix == PRICE_UNREADABLE_FIX.format(parameter=PARAMETER)


def test_a_record_off_its_shape_warns() -> None:
    check = _check(fable_price='{"status": "read"}')
    assert check.status == 'warn'
    assert check.detail.startswith('The Fable 5.2 price record readiness reads is off its shape')
    # (the runtime reads its own copy, taken at its last deploy: readiness cannot see that copy)
    assert check.detail.endswith('; the runtime prices Fable 5.2 from its own copy of the record, taken at its last '
                                 "deploy (at the release's default if that copy is off its shape too).")
    # (a new read on this release writes the same record: no re-read offered, the causes a person can act on)
    assert check.fix == PRICE_RECORD_OFF
    assert ("If the parameter was edited by hand, put VocProcessingStack's FablePriceRead output back as its value; if "
            'VocProcessingStack and VocApiStack run different releases, deploy both on the same release, the newer '
            'one. Otherwise it is a '
            "defect of this release: report it in the repository's issues with the FablePriceRead output.") in check.fix


def test_a_record_off_its_shape_with_the_operators_row_says_that_row() -> None:
    setting = json.dumps({FABLE: {'input': '7', 'output': '35'}})
    check = _check(fable_price='{"status": "read"}', model_prices=setting)
    assert check.status == 'warn'
    assert check.detail.endswith('; the runtime prices Fable 5.2 at that row (input 7, output 35, cache read 7, '
                                 'cache write 8.75 USD per million tokens).')   # (its cache parts from its input)


def test_an_operators_row_off_its_shape_is_named_not_the_record() -> None:
    check = _check(fable_price=_record(), model_prices='not json')
    assert check.status == 'warn'
    assert check.detail == ('-c engineeringModelPrices is off its shape (ENGINEERING_MODEL_PRICES is a JSON object of '
                            'model prices), so the runtime cannot price runs by it.')
    assert check.fix == 'Correct -c engineeringModelPrices and deploy again.'


def test_the_parts_said_counted_are_the_ones_the_cost_caps_price() -> None:
    # (raise each part of Fable's default alone: the ones that move token_usd are the ones readiness says the caps
    # count)
    from engineering.readiness import _COUNTED_PARTS
    from engineering.runtime.caps import DEFAULT_TOKEN_PRICES, TokenPrices, token_usd

    default = DEFAULT_TOKEN_PRICES[FABLE]
    moving = []
    for name in ('input', 'output', 'cache_read', 'cache_write'):
        raised = replace(default, **{name: getattr(default, name) + 1})
        before = token_usd(TokenPrices({FABLE: default}), FABLE, 1_000_000, 1_000_000)
        if token_usd(TokenPrices({FABLE: raised}), FABLE, 1_000_000, 1_000_000) != before:
            moving.append(name)
    assert tuple(moving) == _COUNTED_PARTS


def test_a_record_too_deep_to_parse_is_off_its_shape(monkeypatch: pytest.MonkeyPatch) -> None:
    from engineering.runtime.test.test_engineering_price_read import inject_too_deep

    inject_too_deep(monkeypatch, 'too deep')
    check = _check(fable_price='too deep')
    assert check.status == 'warn'
    assert check.detail.startswith('The Fable 5.2 price record readiness reads is off its shape')


def test_a_blank_record_is_no_record() -> None:
    assert (_check(fable_price='  ').status, _check(fable_price='  ').detail) == ('pass', NO_FABLE_PRICE)


def test_the_settings_take_the_record_its_parameter_and_the_operators_prices() -> None:
    env = {'ENGINEERING_MODEL_PRICE_READ': _record(), 'ENGINEERING_FABLE_PRICE_PARAMETER': PARAMETER,
           'ENGINEERING_MODEL_PRICES': '{}'}
    settings = settings_from_environment({}, 'us-west-2', env=env)
    assert (settings.fable_price, settings.fable_price_parameter, settings.model_prices) == (_record(), PARAMETER, '{}')


def test_the_price_records_variable_is_the_runtimes() -> None:
    from engineering.runtime.caps import MODEL_PRICE_READ_ENV

    assert PRICE_RECORD.value_env == MODEL_PRICE_READ_ENV
    assert PRICE_RECORD.parameter_env == 'ENGINEERING_FABLE_PRICE_PARAMETER'


class FakeSsm:
    def __init__(self, values: dict[str, str]) -> None:
        self.values = values
        self.calls: list[str] = []

    def get_parameter(self, *, Name: str) -> dict[str, Any]:
        self.calls.append(Name)
        return {'Parameter': {'Name': Name, 'Value': self.values[Name]}}


def test_the_readiness_route_reads_the_price_record_at_request_time(monkeypatch: pytest.MonkeyPatch) -> None:
    ssm = FakeSsm({PARAMETER: _record()})
    monkeypatch.setattr(model_choices, 'PRICE_RECORDS',
                        RetentionRecords(lambda: ssm, (ClientError, BotoCoreError), names=PRICE_RECORD))
    monkeypatch.setenv('ENGINEERING_FABLE_PRICE_PARAMETER', PARAMETER)
    monkeypatch.delenv('ENGINEERING_FABLE_RETENTION_PARAMETER', raising=False)
    env = model_choices.readiness_env()
    assert env.get('ENGINEERING_MODEL_PRICE_READ') == _record()
    assert ssm.calls == [PARAMETER]
    # (the registry's routes never read it: request_env leaves the variable as the process has it, unset)
    monkeypatch.delenv('ENGINEERING_MODEL_PRICE_READ', raising=False)
    assert 'ENGINEERING_MODEL_PRICE_READ' not in model_choices.request_env()
