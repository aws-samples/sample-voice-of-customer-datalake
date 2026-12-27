"""Every model call reads the model check (S2a; shared/model_config.py over shared/model_pick.py).

the 12-20 rulings: no check yet (no row) is every model usable; a row rules once there, and a failed read of it
keeps the verdicts last read (a cold container's failed first read fails open, logged); a transient read is usable; a
pick that stops passing falls to its surface default's line, newest first, then the capacity fallback's, every one in
the surface's allowlist; nothing usable is a refusal in words; a held surface (the product extract, a model profile,
the web search surface) never leaves its own models; while every model passes the capacity fallback is unchanged;
``-c modelCheckEnforce=false`` turns it off.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import pytest

from shared import converse, model_config
from shared.model_config import fallback_chain, get_active_model_id
from shared.model_pick import NO_MODEL, NoModelAvailable
from shared.test.model_config_fixtures import stored_model_config

HAIKU55 = 'global.anthropic.claude-haiku-5-5'
HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'
SONNET55 = 'global.anthropic.claude-sonnet-5-5'
SONNET5 = 'global.anthropic.claude-sonnet-5'
SONNET46 = 'global.anthropic.claude-sonnet-4-6'
OPUS55 = 'global.anthropic.claude-opus-5-5'
LUNA = 'openai.gpt-5.6-luna'
TERRA = 'openai.gpt-5.6-terra'
EVERY_FAILING = {'models': {m['id']: {'status': 'no_access'} for m in model_config.ALLOWED_MODELS}}


@pytest.fixture(autouse=True)
def _fresh(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.delenv('BEDROCK_INFERENCE_SCOPE', raising=False)
    monkeypatch.delenv(model_config.MODEL_CHECK_ENFORCE_ENV, raising=False)
    model_config.clear_model_cache()
    monkeypatch.setattr(model_config, '_LAST_CHECK', {})  # (a cold container)
    yield
    model_config.clear_model_cache()


def _row(*pairs: tuple[str, str]) -> dict[str, Any]:
    """A check row: each model id's entry with its status."""
    return {'models': {model_id: {'status': status} for model_id, status in pairs}}


def _check_unreadable(table: Any) -> None:
    def failing(Key: dict, **_kwargs: object) -> dict:
        if Key['pk'] == 'SETTINGS#model_check':
            raise RuntimeError('unreadable')
        return {}
    table.get_item.side_effect = failing


def test_no_check_yet_leaves_the_capacity_fallback_as_it_was(monkeypatch):
    with stored_model_config(monkeypatch, {}):
        # (enrichment's default, then MODEL_FALLBACK_ORDER, as before the check)
        assert fallback_chain(HAIKU55, 'enrichment') == (HAIKU55, SONNET55, SONNET5, SONNET46, HAIKU45)
        assert get_active_model_id('enrichment') == HAIKU55


def test_a_pick_that_stopped_passing_falls_to_its_lines_next_newest(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        assert get_active_model_id('enrichment') == HAIKU45
        assert fallback_chain(HAIKU55, 'enrichment')[:2] == (HAIKU45, SONNET55)


def test_a_failing_pick_falls_to_the_surface_defaults_line_never_its_own(monkeypatch):
    with stored_model_config(monkeypatch, {'surfaces': {'enrichment': OPUS55}}, check=_row((OPUS55, 'no_access'))):
        assert get_active_model_id('enrichment') == HAIKU55  # (enrichment's line: Haiku, never Opus 5)


def test_a_failing_model_is_never_in_the_walk(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=_row((SONNET55, 'no_access'))):
        assert SONNET55 not in fallback_chain(HAIKU55, 'enrichment')


def test_a_transient_read_is_usable_on_every_call(monkeypatch):
    every = {'models': {m['id']: {'status': 'quota_unknown'} for m in model_config.ALLOWED_MODELS}}
    with stored_model_config(monkeypatch, {}, check=every):
        assert fallback_chain(HAIKU55, 'enrichment')[0] == HAIKU55


def test_nothing_usable_is_refused_in_words(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING):
        try:
            fallback_chain(HAIKU55, 'enrichment')
            answer = 'served'
        except NoModelAvailable as refused:
            answer = str(refused)
        except Exception as other:  # noqa: BLE001 - (anything but the refusal is a wrong answer, said so)
            answer = type(other).__name__
        assert NO_MODEL in answer
        assert get_active_model_id('enrichment') == HAIKU55  # (never raises: the call itself is refused)


def test_converse_refuses_a_call_none_of_whose_models_passes(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING), pytest.raises(NoModelAvailable):
        converse.converse('hello', surface='enrichment')


def test_the_data_paths_walk_puts_every_passing_model_first_and_cuts_none(monkeypatch):
    # (the data path is never refused by the check, only re-ordered and counted: the processor's enrichment)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_access'))):
        chain, passing = model_config.data_path_chain(HAIKU55, 'enrichment')
        checked = fallback_chain(HAIKU55, 'enrichment', counted=False)
    capacity = fallback_chain(HAIKU55, 'enrichment', verdicts=None)
    assert (chain[:len(checked)], set(chain), chain[-1], passing) == (checked, set(capacity), HAIKU55, frozenset(checked))


def test_the_data_paths_one_request_walk_puts_failed_models_last_and_counts_their_overrule(monkeypatch):
    # (run_on_data_path: the walk of a request sent on its own, the manual import's and the summaries'; Haiku 5.5, the
    # surface's own pick, failed by the check; the passing models unavailable at Bedrock, so Haiku 5.5 serves last)
    from botocore.exceptions import ClientError

    from shared import model_fallback
    asked, counted = [], []
    monkeypatch.setattr(model_config, 'count_model_check', lambda metric, _surface: counted.append(metric))
    monkeypatch.setattr(model_fallback, 'cooldown_until', {})
    busy = ClientError({'Error': {'Code': 'ServiceUnavailableException', 'Message': 'busy'}}, 'Converse')

    def attempt(model: str) -> str:
        asked.append(model)
        if model != HAIKU55:
            raise busy
        return 'served'
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_access'))):
        served = converse.run_on_data_path('enrichment', attempt, primary=HAIKU55)
        walked = list(counted)
        _chain, passing = model_config.data_path_chain(HAIKU55, 'enrichment')
    # (one call can record both a fall, the walk moved off Haiku 5.5, and an overrule, Haiku 5.5 served)
    assert (served, asked[-1], set(asked[:-1]) == set(passing), walked) == (
        (HAIKU55, 'served'), HAIKU55, True,
        [model_config.MODEL_CHECK_FALL_METRIC, model_config.MODEL_CHECK_OVERRULED_METRIC])


def test_a_data_path_call_counts_a_refusal_once_and_its_overrule(monkeypatch):
    chains, counted = _record_chains(monkeypatch), []
    monkeypatch.setattr(model_config, 'count_model_check', lambda metric, surface: counted.append((metric, surface)))
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING):
        try:
            converse.converse('hello', surface='enrichment', model_id=HAIKU55, never_refused=True)
        except NoModelAvailable:
            chains.append(('refused',))
    assert (chains, counted) == ([fallback_chain(HAIKU55, 'enrichment', verdicts=None)], [
        (model_config.MODEL_REFUSED_METRIC, 'enrichment'), (model_config.MODEL_CHECK_OVERRULED_METRIC, 'enrichment')])


def test_the_product_extract_never_leaves_its_own_models(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=_row((SONNET55, 'no_quota'), (SONNET46, 'available'))):
        assert fallback_chain(SONNET55, 'product_extract') == (SONNET5,)


def test_the_web_search_surface_walks_its_own_order_without_the_failing(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=_row((LUNA, 'no_access'))):
        assert fallback_chain(LUNA, 'web_reviews_search')[0] == TERRA


def test_a_held_surface_follows_its_chain_even_where_its_line_ranks_disagree(monkeypatch):
    # (the ask on ruling 4b: today a held surface's line order and chain order agree, so only ranks that
    # disagree tell the skip from the home-line step; injected here, the real rows untouched)
    gpt = [model for model, (line, _rank) in model_config.RANKED.items() if line == 'gpt']
    chain = fallback_chain(LUNA, 'web_reviews_search', verdicts=None)
    disagreeing = {**model_config.RANKED, **{model: ('gpt', chain.index(model) + 1) for model in gpt}}
    monkeypatch.setattr(model_config, 'RANKED', disagreeing)  # (its newest by rank is the chain's last)
    with stored_model_config(monkeypatch, {}, check=_row((LUNA, 'no_access'))):
        walked = fallback_chain(LUNA, 'web_reviews_search')
    assert walked == chain[1:]  # (the chain's own order, no line-mate stepped in ahead)


def test_a_model_a_held_surface_does_not_allow_never_enters_its_walk(monkeypatch):
    # (the review's check: the chain's allowlist filter is the one place a held surface's walk is held to its allowlist)
    stranger = 'global.example.not-allowed-v1:0'
    own = model_config._OWN_DEFAULT_SURFACES['product_extract']
    monkeypatch.setitem(model_config._OWN_DEFAULT_SURFACES, 'product_extract', (stranger, *own))
    with stored_model_config(monkeypatch, {}):
        walked = fallback_chain(SONNET55, 'product_extract', verdicts=None)
    assert stranger not in walked


def test_a_held_surfaces_walk_is_exactly_its_own_chain_with_no_home_line_step(monkeypatch):
    # (ruling 4b: the web search surface's chain, its pick then its default then its family's price order, minus the
    # failing; no line-mate goes ahead, whatever its rank)
    sol = 'openai.gpt-5.6-sol'
    with stored_model_config(monkeypatch, {}, check=_row((sol, 'no_access'))):
        walked = fallback_chain(sol, 'web_reviews_search')
    with stored_model_config(monkeypatch, {}):
        chain = fallback_chain(sol, 'web_reviews_search', verdicts=None)
    assert walked == tuple(model for model in chain if model != sol)


def test_a_model_profile_keeps_its_own_models(monkeypatch):
    monkeypatch.setattr(model_config, 'active_profile', lambda: model_config.E2E_PROFILE)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        assert fallback_chain(SONNET55, 'chat') == (HAIKU45,)


def test_a_legacy_primary_the_check_does_not_hold_is_tried_first(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=_row((SONNET55, 'no_quota'))):
        assert fallback_chain('anthropic.claude-legacy-v1', 'chat')[0] == 'anthropic.claude-legacy-v1'


def test_a_failed_read_keeps_the_verdicts_last_read(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))) as table:
        assert get_active_model_id('enrichment') == HAIKU45
        model_config.clear_model_cache()
        _check_unreadable(table)
        assert get_active_model_id('enrichment') == HAIKU45  # (the row exists: never "no check yet")


def _warnings(monkeypatch) -> list[str]:
    """Every warning model_config logs from now on, in order."""
    said: list[str] = []
    monkeypatch.setattr(model_config.logger, 'warning', lambda message, *_a, **_k: said.append(message))
    return said


def test_a_cold_containers_failed_first_read_fails_open_and_says_so(monkeypatch):
    said = _warnings(monkeypatch)
    with stored_model_config(monkeypatch, {}) as table:
        _check_unreadable(table)
        assert get_active_model_id('enrichment') == HAIKU55
    assert any('none read yet in this container' in message for message in said)


def test_a_failed_read_after_one_that_found_no_row_is_no_check_yet_unwarned(monkeypatch):
    said = _warnings(monkeypatch)
    with stored_model_config(monkeypatch, {}) as table:
        assert get_active_model_id('enrichment') == HAIKU55
        model_config.clear_model_cache()
        _check_unreadable(table)
        assert get_active_model_id('enrichment') == HAIKU55
    assert not any('none read yet' in message for message in said)  # (it read: no row, so no check yet)


def test_converse_says_a_call_the_check_moved_fell_back_from_the_resolved_model(monkeypatch):
    def ran(chain, _surface, _attempt, **_options):
        return chain[0], converse.ConverseResult(text='t', model_id=chain[0])
    monkeypatch.setattr(converse, 'run_with_fallback', ran)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        result = converse.converse_detailed('hello', surface='enrichment')
    assert (result.model_id, result.requested_model_id, result.model_fallback) == (HAIKU45, HAIKU55, True)


def _record_chains(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...]]:
    """converse's model calls stood in for: each chain it walks recorded, its first model answering ``{}``."""
    chains: list[tuple[str, ...]] = []

    def ran(chain, _surface, _attempt, **_options):
        chains.append(tuple(chain))
        return chain[0], converse.ConverseResult(text='{}', model_id=chain[0])
    monkeypatch.setattr(converse, 'run_with_fallback', ran)
    return chains


def test_a_call_the_check_moved_walks_from_its_resolved_model_as_the_page_shows(monkeypatch):
    chains = _record_chains(monkeypatch)
    with stored_model_config(monkeypatch, {'surfaces': {'enrichment': OPUS55}}, check=_row((OPUS55, 'no_quota'))):
        converse.converse_detailed('hello', surface='enrichment')
    assert chains == [(HAIKU55, HAIKU45, SONNET55, SONNET5, SONNET46)]  # (the home line first, as the walk from Opus)


def test_enrichment_walks_and_records_its_own_surfaces_walk_when_the_check_moved_it(monkeypatch):
    from shared import categorization
    chains = _record_chains(monkeypatch)
    with stored_model_config(monkeypatch, {'surfaces': {'enrichment': OPUS55}}, check=_row((OPUS55, 'no_quota'))):
        out = categorization.invoke_enrichment_llm({'text': 'slow checkout'}, '',
                                                   converse_fn=converse.converse_detailed)
    assert chains == [(HAIKU55, HAIKU45, SONNET55, SONNET5, SONNET46)]
    assert (out['metadata']['requested_model'], out['metadata']['model_name']) == (OPUS55, HAIKU55)


def test_enrichments_capacity_walk_is_its_own_lines_while_every_model_passes(monkeypatch):
    # (a behaviour change of S2a, the ruling on F1's chain: enrichment's call names its surface, so a
    # throttled pick falls to Haiku 5.5 first, where the release before walked the default surface's Sonnets first)
    from shared import categorization
    chains = _record_chains(monkeypatch)
    with stored_model_config(monkeypatch, {'surfaces': {'enrichment': OPUS55}}):
        categorization.invoke_enrichment_llm({'text': 'slow checkout'}, '', converse_fn=converse.converse_detailed)
        before = fallback_chain(OPUS55, model_config.DEFAULT_SURFACE)
    assert chains == [(OPUS55, HAIKU55, SONNET55, SONNET5, SONNET46, HAIKU45)]
    assert before == (OPUS55, SONNET55, SONNET5, SONNET46, HAIKU55, HAIKU45)


def test_an_explicit_model_is_its_own_ask_when_its_surface_has_nothing_usable(monkeypatch):
    # (a custom model or a legacy id the check never holds, while every checked model of the surface fails)
    explicit = 'arn:aws:bedrock:us-east-1:000000000000:imported-model/example'
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING):
        try:
            asked = model_config.requested_model_id('enrichment', explicit)
        except NoModelAvailable:  # (the usable explicit call refused before it ran)
            asked = 'refused'
    assert asked == explicit


def test_a_call_the_check_did_not_move_asked_for_the_model_it_runs(monkeypatch):
    with stored_model_config(monkeypatch, {}, check=_row((OPUS55, 'no_quota'))):
        assert model_config.requested_model_id('enrichment', HAIKU55) == HAIKU55
        assert model_config.requested_model_id('enrichment', SONNET55) == SONNET55  # (not the check's walk: a patch's)


def test_a_model_whose_quota_is_not_listed_is_a_model_a_call_runs(monkeypatch):
    # (ruling S16-2: a missing quota name is no evidence the model cannot be called)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'quota_not_listed'))):
        assert fallback_chain(HAIKU55, 'enrichment')[0] == HAIKU55


@pytest.mark.parametrize(('stamp', 'runs'), [('7.619.0', HAIKU55), (None, HAIKU55), ('this', HAIKU45)],
                         ids=['another-release', 'a-null-stamp', 'this-release'])
def test_a_row_another_release_stored_is_no_check_yet_until_this_releases_lands(monkeypatch, stamp, runs):
    # (ruling S16-3: calls run as before the check and Bedrock is the judge; this release's row is enforced)
    from shared.model_pick import release_now
    row = {**_row((HAIKU55, 'no_quota')), 'release': release_now() if stamp == 'this' else stamp}
    with stored_model_config(monkeypatch, {}, check=row):
        assert get_active_model_id('enrichment') == runs


def test_enforcement_off_lets_every_call_ignore_the_check(monkeypatch):
    monkeypatch.setenv(model_config.MODEL_CHECK_ENFORCE_ENV, 'false')
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        assert get_active_model_id('enrichment') == HAIKU55


def test_enforcement_off_reads_no_check_row(monkeypatch):
    monkeypatch.setenv(model_config.MODEL_CHECK_ENFORCE_ENV, 'false')
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))) as table:
        get_active_model_id('enrichment')
    read = [c.kwargs['Key']['pk'] for c in table.get_item.call_args_list]
    assert 'SETTINGS#model_check' not in read


def test_a_model_check_attribute_on_the_picks_row_is_never_read_as_verdicts(monkeypatch):
    monkeypatch.setenv(model_config.MODEL_CHECK_ENFORCE_ENV, 'false')
    with stored_model_config(monkeypatch, {'model_check': {HAIKU55: False}}):
        assert get_active_model_id('enrichment') == HAIKU55


def _counts(capsys) -> list[tuple[str, str]]:
    """The model check's EMF lines written so far: ``(metric, surface)``."""
    found = []
    for line in capsys.readouterr().out.splitlines():
        if '"CloudWatchMetrics"' in line and '"Surface"' in line:
            document = json.loads(line)
            metric = document['_aws']['CloudWatchMetrics'][0]['Metrics'][0]['Name']
            found.append((metric, document['Surface']))
    return found


def test_a_refused_call_is_counted_once_by_its_surface(monkeypatch, capsys):
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING), pytest.raises(NoModelAvailable):
        converse.converse_detailed('hello', surface='enrichment')
    assert _counts(capsys) == [(model_config.MODEL_REFUSED_METRIC, 'enrichment')]


def test_a_call_the_check_moved_is_counted_once_by_its_surface(monkeypatch, capsys):
    _record_chains(monkeypatch)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        model_config.surface_context_window_tokens('enrichment')  # (a prompt's sizing first: a resolution, no call)
        converse.converse_detailed('hello', surface='enrichment')
    assert _counts(capsys) == [(model_config.MODEL_CHECK_FALL_METRIC, 'enrichment')]


def test_an_explicit_model_the_check_fails_is_a_fall_counted_by_its_call(monkeypatch, capsys):
    _record_chains(monkeypatch)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        converse.converse_detailed('hello', model_id=HAIKU55, surface='enrichment')
    assert _counts(capsys) == [(model_config.MODEL_CHECK_FALL_METRIC, 'enrichment')]


def test_a_resolution_alone_counts_nothing(monkeypatch, capsys):
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        assert get_active_model_id('enrichment') == HAIKU45
        model_config.surface_context_window_tokens('enrichment')
    assert _counts(capsys) == []


def test_a_call_that_sends_its_own_request_counts_the_fall_the_check_forced_once(monkeypatch, capsys):
    sent: list[str] = []

    class Client:
        def converse(self, **kwargs):
            sent.append(kwargs['modelId'])
            return {}
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        assert get_active_model_id('enrichment', call=True) == HAIKU45  # (a job's own request, the persona importer's)
        converse.converse_blocks(Client(), [{'text': 'hello'}], surface='enrichment', system_prompt='s', max_tokens=10,
                                 step_name='blocks')
    assert sent == [HAIKU45]
    assert _counts(capsys) == [(model_config.MODEL_CHECK_FALL_METRIC, 'enrichment')] * 2


def test_a_job_that_sends_its_own_request_counts_its_refusal_at_its_resolution(monkeypatch, capsys):
    # (the persona importer, the logo pick: nothing usable, the resolution answers the resolved model and counts the
    # refusal once; converse_blocks then refuses the call in the check's words before any model call (8.00.00, G178);
    # a resolution for no call counts nothing)
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING):
        sent = get_active_model_id('enrichment', call=True)
        get_active_model_id('enrichment')
        resolved = model_config.resolved_model_id('enrichment')
    assert (sent, _counts(capsys)) == (resolved, [(model_config.MODEL_REFUSED_METRIC, 'enrichment')])


def test_each_caller_that_sends_its_own_request_counts_its_fall():
    # (the callers whose request no fallback_chain of their own walks: their resolution counts the call's fall)
    import ast
    from pathlib import Path
    root = Path(model_config.__file__).resolve().parents[1]
    counted, own_model = set(), set()
    for path in root.rglob('*.py'):
        relative = path.relative_to(root)
        if 'test' in relative.parts or path.name.startswith('test_'):
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, 'id', None)
            if name in ('get_active_model_id', '_resolved_model') and any(
                    k.arg == 'call' and isinstance(k.value, ast.Constant) and k.value.value is True
                    for k in node.keywords):
                counted.add(relative.as_posix())
            if name == 'converse_blocks' and any(k.arg == 'model_id' for k in node.keywords):
                own_model.add(relative.as_posix())
    # (a file that passes converse_blocks its own model also resolves with call=True: read per file, bare-name calls
    # under lambda/ only, so a second resolution in the same file without it is not caught)
    assert own_model <= counted, own_model - counted
    # (the product extract walks its own chain, counted there; the manual import and the attachment summaries walk
    # the data path's order, run_on_data_path: never refused by the check, counted by its walk; converse_blocks'
    # own resolution walks fallback_chain since 8.00.00, G178, so it counts there and is not listed)
    assert counted == {'jobs/persona_importer/handler.py', 'design_capture/logo_pick.py'}


def _blocks_client(sent: list[str]) -> Any:
    class Client:
        def converse(self, **kwargs: Any) -> dict:
            sent.append(kwargs['modelId'])
            return {}
    return Client()


def test_converse_blocks_refuses_in_the_checks_words_before_any_model_call(monkeypatch, capsys):
    # (8.00.00, G178: the library worker's reading, the design vision, a design reference's image: no model of the
    # walk passes, so the call is refused, NoModelAvailable, a 503, and counted once; Bedrock is never asked)
    sent: list[str] = []
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING), pytest.raises(NoModelAvailable) as refused:
        converse.converse_blocks(_blocks_client(sent), [{'text': 'hello'}], surface='documents', system_prompt='s',
                                 max_tokens=10, step_name='blocks')
    assert (refused.value.message, sent) == (NO_MODEL, [])
    assert _counts(capsys) == [(model_config.MODEL_REFUSED_METRIC, 'documents')]


def test_a_caller_that_resolved_its_model_is_refused_and_counted_once(monkeypatch, capsys):
    # (the persona importer, the logo pick: their resolution, call=True, counts the refusal; the call raises before
    # any model call and counts nothing more)
    sent: list[str] = []
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING):
        model_id = get_active_model_id('documents', call=True)
        with pytest.raises(NoModelAvailable):
            converse.converse_blocks(_blocks_client(sent), [{'text': 'hello'}], surface='documents',
                                     model_id=model_id, system_prompt='s', max_tokens=10, step_name='blocks')
    assert sent == []
    assert _counts(capsys) == [(model_config.MODEL_REFUSED_METRIC, 'documents')]


def test_a_caller_s_model_that_passes_is_sent_as_given_uncounted(monkeypatch, capsys):
    sent: list[str] = []
    with stored_model_config(monkeypatch, {}, check=_row((SONNET55, 'available'))):
        converse.converse_blocks(_blocks_client(sent), [{'text': 'hello'}], surface='documents', model_id=SONNET55,
                                 system_prompt='s', max_tokens=10, step_name='blocks')
    assert sent == [SONNET55]
    assert _counts(capsys) == []


def test_the_data_paths_blocks_are_never_refused(monkeypatch):
    # (email intake's attachment summaries, never_refused: walked in the data path's order, Bedrock the judge)
    sent: list[str] = []
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING):
        converse.converse_blocks(_blocks_client(sent), [{'text': 'hello'}], surface='enrichment', system_prompt='s',
                                 max_tokens=10, step_name='blocks', never_refused=True)
    assert len(sent) == 1


def test_the_product_extract_asks_for_its_pick_and_its_walk_counts_the_fall(monkeypatch, capsys):
    from shared import product_extract
    with stored_model_config(monkeypatch, {}, check=_row((SONNET55, 'no_quota'))):
        requested, chain = product_extract._requested_and_chain()
    assert (requested, chain[0]) == (SONNET55, SONNET5)
    assert _counts(capsys) == [(model_config.MODEL_CHECK_FALL_METRIC, 'product_extract')]


def test_an_unknown_surface_is_counted_under_the_default_an_alarm_reads(monkeypatch, capsys):
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING), pytest.raises(NoModelAvailable):
        fallback_chain(HAIKU55, 'a_computed_surface_name')
    assert _counts(capsys) == [(model_config.MODEL_REFUSED_METRIC, model_config.DEFAULT_SURFACE)]


def test_the_shared_cases_counts_contract_is_this_languages():
    import json as _json
    from pathlib import Path
    counts = _json.loads((Path(__file__).with_name('model_pick_cases.json')).read_text(encoding='utf-8'))['counts']
    from shared import model_pick
    assert (counts['namespace'], counts['refused'], counts['fall'], counts['overruled'], counts['dimensions'],
            counts['deployment']) == (
        model_config.MODEL_CHECK_METRICS_NAMESPACE, model_config.MODEL_REFUSED_METRIC,
        model_config.MODEL_CHECK_FALL_METRIC, model_config.MODEL_CHECK_OVERRULED_METRIC,
        [list(model_config.MODEL_CHECK_DIMENSIONS)],
        {'variable': 'AGGREGATES_TABLE', 'unknown': model_pick.UNKNOWN_DEPLOYMENT})
    assert model_pick.deployment_of({'AGGREGATES_TABLE': ' voc-aggregates-x '}) == 'voc-aggregates-x'
    assert model_config.MODEL_CHECK_DIMENSIONS == ('Deployment', 'Surface')


def test_a_count_names_its_deployment_by_its_aggregates_table(monkeypatch, capsys):
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING), pytest.raises(NoModelAvailable):
        fallback_chain(HAIKU55, 'enrichment')
    line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert (line['_aws']['CloudWatchMetrics'][0]['Dimensions'], line.get('Deployment'), line.get('Surface')) == (
        [['Deployment', 'Surface']], 'agg', 'enrichment')


def test_the_count_and_the_alarms_read_one_deployment(monkeypatch, capsys):
    # (one helper for both, shared/model_pick.py deployment_of: what a count writes is what the alarms read)
    from shared import ops_alerts
    monkeypatch.setenv('AGGREGATES_TABLE', 'voc-aggregates-x')
    monkeypatch.setenv('OPS_ALERTS_TOPIC_ARN', 'arn:aws:sns:us-east-1:111111111111:topic')
    monkeypatch.setenv('OPS_ALERTS_ALARM_PREFIX', 'voc-alerts-x')
    model_config.count_model_check(model_config.MODEL_REFUSED_METRIC, 'enrichment')
    written = json.loads(capsys.readouterr().out.strip().splitlines()[-1]).get('Deployment')
    targets = ops_alerts.load_targets()
    assert (written, targets.deployment if targets is not None else None) == ('voc-aggregates-x', 'voc-aggregates-x')


def test_a_lambda_without_the_table_refuses_nothing_and_counts_under_unknown(monkeypatch, capsys):
    # (it reads no check, so no call is refused, and a count it writes is no deployment's: no alarm reads it)
    monkeypatch.delenv('AGGREGATES_TABLE', raising=False)
    model_config.clear_model_cache()
    assert fallback_chain(HAIKU55, 'enrichment')[0] == HAIKU55
    assert _counts(capsys) == []
    model_config.count_model_check(model_config.MODEL_REFUSED_METRIC, 'enrichment')
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]).get('Deployment') == 'unknown'


def test_a_served_call_and_a_page_read_count_nothing(monkeypatch, capsys):
    _record_chains(monkeypatch)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'available'))):
        assert get_active_model_id('enrichment') == HAIKU55
        converse.converse_detailed('hello', surface='enrichment')  # (a served call: its model passes)
        with pytest.raises(NoModelAvailable):  # (a page's own verdicts: never a call)
            fallback_chain(HAIKU55, 'enrichment', verdicts={m['id']: False for m in model_config.ALLOWED_MODELS})
    assert _counts(capsys) == []


def test_a_count_that_cannot_be_written_never_changes_the_call(monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError('stdout closed')
    monkeypatch.setattr(model_config.sys.stdout, 'write', broken)
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        try:
            fell = fallback_chain(HAIKU55, 'enrichment')[0]  # (a call's walk: its fall is counted)
        except OSError:  # (the count's failure escaped into the call)
            fell = 'escaped'
    model_config.clear_model_cache()
    with stored_model_config(monkeypatch, {}, check=EVERY_FAILING):
        try:
            fallback_chain(HAIKU55, 'enrichment')
            refused = 'served'
        except NoModelAvailable:
            refused = 'refused'
        except OSError:
            refused = 'escaped'
    assert (fell, refused) == (HAIKU45, 'refused')  # (the fall and the refusal stand as they were)


def test_a_fall_on_the_call_path_is_logged_once(monkeypatch):
    said: list[tuple[str, object]] = []
    monkeypatch.setattr(model_config.logger, 'info', lambda message, *_a, **kw: said.append((message, kw.get('extra'))))
    monkeypatch.setattr(model_config, '_FALLS_LOGGED', set())
    with stored_model_config(monkeypatch, {}, check=_row((HAIKU55, 'no_quota'))):
        get_active_model_id('enrichment')
        get_active_model_id('enrichment')
    assert said == [('Model check: a pick that stopped passing falls to another model',
                     {'surface': 'enrichment', 'from': HAIKU55, 'to': HAIKU45})]
