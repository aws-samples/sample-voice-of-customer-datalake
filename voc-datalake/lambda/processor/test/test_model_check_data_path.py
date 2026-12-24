"""The processor's data path under the model check: it is never refused by the check, only re-ordered and counted;
Bedrock is the judge there. Through the processor's real path (shared/categorization.py, shared/converse.py and
shared/model_config.py's walk), with only the AWS stages, the Bedrock client, the check's verdicts and the counts stood
in for.

The data path's one walk is never cut: the models the check passes, in its order (home line first), then every other
model of the capacity chain. So a record ends as it did before the check whatever the verdict: enriched when a model
serves it, stored as a failed call when Bedrock refuses it, retried by SQS when Bedrock throttles it. A refusal (none
passes) is counted ``ModelRefused`` once per attempt; a call a failed model serves is counted ``ModelCheckOverruled``.
An edited issue's re-enrichment takes the same step, so its new text is never lost to a verdict.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from processor import handler
from processor.test.sqs_fixtures import sqs_record
from shared import model_config
from shared.categorization import ENRICHMENT_SURFACE
from shared.converse import BedrockThrottlingError
from shared.model_pick import NoModelAvailable
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

HAIKU55 = 'global.anthropic.claude-haiku-5-5'
HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'
ACCESS_DENIED = ClientError({'Error': {'Code': 'AccessDeniedException',
                                       'Message': "You don't have access to the model with the specified model ID."}},
                            'Converse')
THROTTLED = ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'Too many requests'}}, 'Converse')
SUMMARY = 'Charged twice for one order'
SERVED = {'output': {'message': {'content': [{'text': json.dumps(
    {'category': 'billing', 'urgency': 'high', 'problem_summary': SUMMARY})}]}}}
TEXT = 'I was charged twice'
REFUSED = (model_config.MODEL_REFUSED_METRIC, ENRICHMENT_SURFACE)
OVERRULED = (model_config.MODEL_CHECK_OVERRULED_METRIC, ENRICHMENT_SURFACE)


def _record(policy: str) -> dict:
    return {'id': 'r1', 'source_platform': 'manual_import', 'source_channel': 'e2e', 'text': TEXT,
            'created_at': '2026-10-05T00:00:00Z', 'pii_policy_applied': policy}


class _World:
    """The processor under a check: what it stored, counted and asked of Bedrock."""

    def __init__(self, bedrock: MagicMock, verdicts: dict, counted: list[tuple[str, str]], write: MagicMock,
                 errors: MagicMock, context: MagicMock) -> None:
        self.bedrock, self.verdicts, self.counted = bedrock, verdicts, counted
        self.write, self.errors, self.context = write, errors, context
        self.response: object = {}

    def answers(self, answer: object, **by_model: object) -> None:
        """Bedrock's answer to every model (``by_model``: to the named ones), an exception raised or a reply."""
        def converse(**kwargs: object) -> object:
            reply = by_model.get(str(kwargs['modelId']), answer)
            if isinstance(reply, Exception):
                raise reply
            return reply
        self.bedrock.converse.side_effect = converse

    def run(self, policy: str, answer: object, **by_model: object) -> _World:
        """One record through ``handler.lambda_handler``."""
        self.answers(answer, **by_model)
        try:
            self.response = handler.lambda_handler({'Records': [sqs_record('m0', _record(policy))]}, self.context)
        except Exception as error:  # noqa: BLE001 - (a batch whose every record failed raises: the test reads it)
            self.response = {'raised': type(error).__name__}
        return self

    @property
    def stored(self) -> dict:
        [call] = self.write.call_args_list
        return call.args[0]

    @property
    def asked(self) -> list[str]:
        """Each model asked, once, in the order first asked."""
        return list(dict.fromkeys(call.kwargs['modelId'] for call in self.bedrock.converse.call_args_list))

    @property
    def errors_raised(self) -> list[str]:
        return [type(call.args[2]).__name__ for call in self.errors.call_args_list]


@pytest.fixture
def world() -> Iterator[_World]:
    """The processor under a check that fails every model of the allowlist (a test may pass some again)."""
    verdicts = dict.fromkeys(model_config.ALLOWED_MODEL_IDS, False)
    counted: list[tuple[str, str]] = []
    bedrock = MagicMock()
    context = MagicMock(function_name='voc-processor', memory_limit_in_mb=1024, aws_request_id='req-1',
                        invoked_function_arn='arn:aws:lambda:us-east-1:123456789012:function:voc-processor')
    context.get_remaining_time_in_millis.return_value = 300_000
    model_config.clear_model_cache()
    with patch.object(model_config, 'check_verdicts', side_effect=lambda: dict(verdicts)), \
         patch.object(model_config, 'count_model_check', side_effect=lambda metric, surface: counted.append(
             (metric, surface))), \
         patch('shared.converse.get_bedrock_client', return_value=bedrock), \
         patch('shared.converse.time.sleep'), \
         patch('shared.model_fallback.cooldown_until', {}), \
         patch.object(handler, 'persistence_layer', None), patch.object(handler, 'idempotency_config', None), \
         patch.object(handler, 'check_duplicate', return_value=False), \
         patch.object(handler, 'detect_language', return_value='en'), \
         patch.object(handler, 'translate_text', side_effect=lambda text, *_: text), \
         patch.object(handler, 'get_comprehend_sentiment', return_value={'label': 'negative', 'score': -0.6}), \
         patch.object(handler, 'build_categories_instruction', return_value=''), \
         patch.object(handler, 'get_dimensions_config', return_value=[]), \
         patch.object(handler, 'log_processing_error') as errors, \
         patch.object(handler, 'write_to_dynamodb', return_value=True) as write:
        yield _World(bedrock, verdicts, counted, write, errors, context)
    model_config.clear_model_cache()


def _capacity_walk() -> list[str]:
    """Enrichment's walk with no verdict ordering it, from the model it asks for."""
    return list(model_config.fallback_chain(model_config.surface_default(ENRICHMENT_SURFACE), ENRICHMENT_SURFACE,
                                            verdicts=None))


def test_a_refused_record_is_counted_once_and_asked_of_bedrock_on_its_walks_pick(world):
    world.run('redact', SERVED)
    assert (world.counted, world.asked) == ([REFUSED, OVERRULED], _capacity_walk()[:1])


@pytest.mark.parametrize(('policy', 'text'), [('redact', TEXT), ('summary_only', handler.WITHHELD_TEXT)])
def test_bedrock_refusing_it_stores_the_failed_call_as_before_and_acks_the_record(world, policy, text):
    world.run(policy, ACCESS_DENIED)
    assert (world.response, world.write.call_count) == ({'batchItemFailures': []}, 1)
    stored = world.stored
    assert (stored['original_text'], stored['enrichment_mode'], 'AccessDeniedException' in stored['llm_metadata']['error']
            ) == (text, 'defaults', True)


def test_a_right_verdicts_cost_is_one_walk_each_model_asked_once(world):
    world.run('redact', ACCESS_DENIED)
    calls = [call.kwargs['modelId'] for call in world.bedrock.converse.call_args_list]
    assert (calls, world.counted) == (_capacity_walk(), [REFUSED])


@pytest.mark.parametrize(('policy', 'text'), [('redact', TEXT), ('summary_only', SUMMARY)])
def test_bedrock_serving_it_stores_the_enriched_item(world, policy, text):
    world.run(policy, SERVED)
    assert (world.response, world.write.call_count) == ({'batchItemFailures': []}, 1)
    stored = world.stored
    assert (stored['category'], stored['original_text'], 'error' in stored['llm_metadata']) == ('billing', text, False)


def test_a_wrongly_failed_model_still_serves_when_the_passing_ones_cannot(world):
    # (TEN22-1's case: Haiku 5.5 and 4.5 failed wrongly, the Sonnets pass but are throttled: the walk reaches Haiku)
    for model in world.verdicts:
        world.verdicts[model] = model not in (HAIKU55, HAIKU45)
    chain, passing = model_config.data_path_chain(model_config.surface_default(ENRICHMENT_SURFACE), ENRICHMENT_SURFACE)
    world.run('redact', THROTTLED, **{HAIKU55: SERVED})
    # (the passing Sonnets first, each throttled, in the check's order; then Haiku 5.5, which serves)
    assert (world.response, world.write.call_count, world.asked) == (
        {'batchItemFailures': []}, 1, [m for m in chain if m in passing] + [HAIKU55])
    assert world.stored['category'] == 'billing'
    assert OVERRULED in world.counted  # (a model the check fails served: its verdict is wrong)


def test_a_passing_model_is_always_tried_before_a_failed_one(world):
    for model in world.verdicts:
        world.verdicts[model] = model != HAIKU55
    world.run('redact', ACCESS_DENIED)
    calls = [call.kwargs['modelId'] for call in world.bedrock.converse.call_args_list]
    failed = [n for n, model in enumerate(calls) if not world.verdicts.get(model, True)]
    passed = [n for n, model in enumerate(calls) if world.verdicts.get(model, True)]
    assert (calls.count(HAIKU55), max(passed) < min(failed)) == (1, True)


def test_a_throttled_judged_call_fails_the_record_for_sqs_and_stores_nothing(world):
    world.run('redact', THROTTLED)
    # (a batch whose every record failed raises: SQS retries it, its record's failure the throttle)
    assert (world.response, world.write.call_count, world.asked, world.errors_raised) == (
        {'raised': 'BatchProcessingError'}, 0, _capacity_walk(), [BedrockThrottlingError.__name__])


def test_no_processor_step_raises_a_refusal_whatever_bedrock_answers(world):
    for answer, policy in ((SERVED, 'redact'), (ACCESS_DENIED, 'redact'), (SERVED, 'summary_only'),
                           (ACCESS_DENIED, 'summary_only')):
        world.run(policy, answer)
    assert NoModelAvailable.__name__ not in world.errors_raised  # (the record-level refusal branch is never reached)


def test_an_edited_issues_re_enrichment_is_asked_of_bedrock_and_keeps_its_new_text(world):
    world.answers(SERVED)
    try:
        enrichment, _config = handler._enrich_again({**_record('redact'), 'source_platform': 'github_issues'})
        outcome = (enrichment.llm_failed, enrichment.attributes['category'])
    except NoModelAvailable:
        outcome = ('refused', None)  # (its new text would be dropped: the edit lost to the check)
    assert (outcome, world.asked[:1]) == ((False, 'billing'), _capacity_walk()[:1])


def test_a_cooling_passing_model_is_still_tried_before_every_failed_one(world):
    # (Q23-1: cooldown orders each half on its own; a warm container's cooling Sonnet is still asked before Haiku)
    import time

    from shared import model_fallback
    for model in world.verdicts:
        world.verdicts[model] = model not in (HAIKU55, HAIKU45)
    chain, passing = model_config.data_path_chain(model_config.surface_default(ENRICHMENT_SURFACE), ENRICHMENT_SURFACE)
    cooling = next(model for model in chain if model in passing)
    model_fallback.cooldown_until[cooling] = time.time() + 300
    world.run('redact', ACCESS_DENIED)
    calls = [call.kwargs['modelId'] for call in world.bedrock.converse.call_args_list]
    failed_at = min(n for n, model in enumerate(calls) if model not in passing)
    assert (cooling in calls[:failed_at], calls.index(cooling) == failed_at - 1) == (True, True)


def test_a_failed_models_own_error_never_replaces_the_passing_models_throttle(world):
    # (Q23-2: the passing Sonnets throttled, Haiku 5.5, failed by the check, refused for a reason of its own: the record
    # ends on the throttle, retried by SQS, never stored as a failed call)
    for model in world.verdicts:
        world.verdicts[model] = model not in (HAIKU55, HAIKU45)
    denied = ClientError({'Error': {'Code': 'AccessDeniedException',
                                    'Message': 'to enable access to this model, subscribe in the marketplace'}},
                         'Converse')
    world.run('redact', THROTTLED, **{HAIKU55: denied, HAIKU45: denied})
    assert (world.response, world.write.call_count, world.errors_raised) == (
        {'raised': 'BatchProcessingError'}, 0, [BedrockThrottlingError.__name__])
