"""Run one plan step: ``prepare`` before ``voc-plan-step``, ``record`` after it (docs/assistant-plan-mode.md).

The state machine's Map runs, per ready step: ``plan_prepare`` (here) → ``voc-plan-step`` (TypeScript,
built from lambda/stream: the matching, the free-field fill and the write itself) → ``plan_record`` (here).
The conductor never executes a write and never waits on one.

``prepare`` claims the step (``pending`` → ``running``), applies the per-plan caps, re-checks the
approver in Cognito (``agents.plan_identity``) and builds the plan-step event::

    {plan_id, step, resolved: {"sN.out": v}, think_outputs: {"sN.out": text}, claims, approved_pending?, test_run?}

(``test_run``: an e2e plan's run id, stored at its approval: the step's console lines carry it.)

``record`` accepts exactly one of the plan-step answers — ``done`` (outputs), ``needs_approval`` (the
write it refused to run, whose fingerprint we recompute) or ``failed`` — or the state machine's error. A ``failed``
answer or the state machine's error pauses the step on its one retry the first time (``_record_failed``).
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any, Final

from agents import plan_identity
from agents.conductor import plan_decide, plan_erasure, plan_state
from agents.conductor.plan_state import PlanState
from shared import methodology, plan_env
from shared import plans_store as ps
from shared.agents_store import iso
from shared.e2e_tag import TEST_RUN_KEY
from shared.logging import logger
from shared.memory_policy import redact_personal_data
from shared.plan_canonical import FINGERPRINT_RE, CanonicalJsonError, canonical_write_fingerprint
from shared.plan_schema import (
    CANDIDATE_ID_RE,
    CANDIDATE_TEXT_LIMITS,
    CARD_ONLY_WRITE_TOOLS,
    NEVER_PREAPPROVABLE_TOOLS,
    THINK_DEFAULT_OUTPUT,
)

NOT_RUN: Final = {'run': False}
MAX_PENDING_JSON_CHARS: Final = 32_000
MAX_MODEL_CALLS_PER_STEP: Final = 100
EMPTY_THINK_ERROR: Final = 'The analysis step finished without a result, so nothing was stored.'
INTERNAL_ERROR: Final = 'The step stopped on an internal error ({name}).'
# Added to that error only when a retry is offered: the Lambda may have run its write before it stopped.
MAY_HAVE_WRITTEN: Final = 'It may have written before it stopped: check before you retry it.'
# A second record of a failure whose retry is already offered: nothing changed, nothing is journalled.
UNCHANGED: Final = 'unchanged'
_TOOL_RE: Final = re.compile(r'[a-z_]{1,64}')
# What ``record`` did with one answer: the journal's kind and, for a failure, its error (else the step's title).
Recorded = tuple[str, str | None]


# --------------------------------------------------------------------------
# prepare
# --------------------------------------------------------------------------

def _fail_step(state: PlanState, step_id: str, error: str, *, retry: bool = False) -> dict:
    """The step fails before it runs (``retry``: on a fault that may pass, it pauses on its one retry instead)."""
    kind, note = _record_failed(state, step_id, error, retry=retry)
    if kind != UNCHANGED:
        plan_state.journal(state.at, kind, note or error, now=state.now, step_id=step_id, meta=state.meta)
    return NOT_RUN


def _runnable(state: PlanState | None, step_id: str) -> bool:
    if state is None or state.meta.get('status') != ps.PLAN_RUNNING:
        return False
    definition = state.definitions.get(step_id)
    return (definition is not None and definition.get('kind') in ('write', 'think')
            and state.status(step_id) == ps.STEP_PENDING and state.dependencies_done(step_id))


def _approved_pending(row: Mapping[str, Any]) -> dict | None:
    pending = ps.decode_json(row.get('approved_pending_json'))
    if not isinstance(pending, dict):
        return None
    return {key: pending.get(key) for key in ('tool', 'args', 'fingerprint')}


def _event(state: PlanState, step_id: str, claims: dict[str, str]) -> dict:
    event: dict[str, Any] = {
        'plan_id': state.plan_id, 'step': state.definitions[step_id],
        'resolved': state.outputs(think=False), 'think_outputs': state.outputs(think=True), 'claims': claims,
    }
    approved = _approved_pending(state.rows[step_id])
    if approved is not None:
        event['approved_pending'] = approved
    # The approving page's window, language and date basis (8.00.00, shared/plan_env.py); none: the runner's defaults.
    env = plan_env.step_env(state.meta)
    if env is not None:
        event['env'] = env
    # An e2e plan's run id: voc-plan-step is invoked with no User-Agent, so its lines carry the one the event names.
    run_id = plan_state.e2e_run(state.meta)
    if run_id is not None:
        event[TEST_RUN_KEY] = run_id
    return event


def prepare(plan: ps.PlanRef, step_id: str) -> dict:
    state = plan_state.load(plan)
    if state is None or not _runnable(state, step_id):
        return NOT_RUN
    definition = state.definitions[step_id]
    problem = plan_state.cap_problem(state, definition)
    if problem:
        return _fail_step(state, step_id, problem)
    try:
        claims = plan_identity.approver_claims(state.meta, needs_admin=plan_state.needs_admin(definition),
                                               admin_if_current=plan_state.admin_reads(definition))
    except plan_identity.ApproverRefused as refused:
        _fail_step(state, step_id, str(refused))
        plan_decide.stop(plan, f'The plan stopped: {refused}')
        return NOT_RUN
    except plan_identity.DirectoryUnavailable:
        return _fail_step(state, step_id, 'The user directory could not confirm the approver.', retry=True)
    event = _event(state, step_id, claims)
    refused = plan_erasure.refusal(definition, event, state.meta)
    if refused is not None:
        return _fail_step(state, step_id, refused.error, retry=refused.retry)
    claimed = ps.update_step(plan_state.table(), plan, step_id, ps.Change(
        {'status': ps.STEP_RUNNING, 'started_at': iso(state.now)}, (ps.STEP_PENDING,)), now=state.now)
    if claimed is None:
        return NOT_RUN
    plan_state.journal(plan, 'step_started', str(definition.get('title') or step_id),
                       now=state.now, step_id=step_id, meta=state.meta)
    return {'run': True, 'event': event}



# --------------------------------------------------------------------------
# record
# --------------------------------------------------------------------------

def _declared(definition: Mapping[str, Any]) -> list[str]:
    """The outputs a step stores: its ``produces``, or a think step's default (voc-plan-step keys its answer
    there when the step declares none — the plan that lost every analysis result in 5.09.00)."""
    declared = [str(name) for name in definition.get('produces') or []]
    if not declared and definition.get('kind') == 'think':
        return [THINK_DEFAULT_OUTPUT]
    return declared


def _output_text(definition: Mapping[str, Any], value: object) -> str:
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, default=str)
    if definition.get('kind') == 'think':
        # Free model text read from customer data: emails, phone numbers and secrets never stored.
        text = redact_personal_data(text).strip()
    return ps.clip(text, ps.MAX_STORED_OUTPUT_CHARS)


def _outputs(definition: Mapping[str, Any], raw: object) -> dict[str, str]:
    """Only the outputs the step declared (``_declared``), as bounded text; blank values are dropped."""
    if not isinstance(raw, dict):
        return {}
    found: dict[str, str] = {}
    for name in _declared(definition):
        value = raw.get(name)
        if value is None:
            continue
        text = _output_text(definition, value)
        if text:
            found[name] = text
    return found


def _model_calls(definition: Mapping[str, Any], result: Mapping[str, Any]) -> int:
    reported = result.get('model_calls')
    if isinstance(reported, int) and not isinstance(reported, bool) and 0 <= reported <= MAX_MODEL_CALLS_PER_STEP:
        return reported
    return 1 if plan_state.uses_model(definition) else 0


def _ran_unapproved(state: PlanState, step_id: str) -> bool:
    """Tripwire (lists from plan_contract.json): a never-pre-approvable write must have gone through the
    approver, and a card-only write may never run from a plan at all."""
    tool = plan_state.write_tool(state.definitions[step_id])
    if tool in CARD_ONLY_WRITE_TOOLS:
        return True
    return tool in NEVER_PREAPPROVABLE_TOOLS and not state.rows[step_id].get('approved_pending_json')


def _not_the_approved_write(state: PlanState, step_id: str, fingerprint: object) -> bool:
    """A step the approver resolved must report EXACTLY the write they approved (its fingerprint)."""
    approved = _approved_pending(state.rows[step_id])
    return approved is not None and (not isinstance(fingerprint, str) or fingerprint != approved.get('fingerprint'))


def _candidates(definition: Mapping[str, Any]) -> list[dict[str, Any]] | None:
    """A choosing step's approved candidates (its ``think.choose_from``), else None."""
    think = definition.get('think') if definition.get('kind') == 'think' else None
    found = think.get('choose_from') if isinstance(think, dict) else None
    return [c for c in found if isinstance(c, dict)] if isinstance(found, list) else None


def _chosen(definition: Mapping[str, Any], raw: object) -> tuple[dict[str, Any] | None, str | None]:
    """A choosing step's answer checked against the candidates the user approved: ``(candidate, None)`` when its
    ``choice`` is one of their ids and every text it produces is, byte for byte, that candidate's; else
    ``(None, why)``. ``(None, None)`` for any other step."""
    candidates = _candidates(definition)
    if candidates is None:
        return None, None
    answer = raw if isinstance(raw, dict) else {}
    choice = answer.get('choice')
    chosen = next((c for c in candidates if isinstance(choice, str) and c.get('id') == choice), None)
    if chosen is None:
        if not isinstance(choice, str) or CANDIDATE_ID_RE.fullmatch(choice) is None:
            return None, 'The choosing step picked an option that is not on its approved list.'  # model text (feedback can steer it) is never quoted
        return None, f'The choosing step picked {choice}, which is not one of its approved options.'
    for name in _declared(definition):
        if name in CANDIDATE_TEXT_LIMITS and answer.get(name) != chosen.get(name):
            return None, f'The choosing step answered text that is not the approved {name} of {choice}.'
    return chosen, None


def _choice_outputs(definition: Mapping[str, Any], chosen: Mapping[str, Any], raw: object,
                    outputs: dict[str, str]) -> dict[str, str]:
    """The stored outputs of a checked pick: the definition's own texts it declared (approved, not model, text: kept
    as they are), and always its id and the model's redacted reason, whatever it declared: the row is the record of
    which approved option was picked and why, and the finished step labels it."""
    declared = _declared(definition)
    exact = {name: str(chosen[name]) for name in CANDIDATE_TEXT_LIMITS if name in declared and name in chosen}
    reason = raw.get('reason') if isinstance(raw, dict) else None
    why = _output_text(definition, reason) if isinstance(reason, str) else ''
    return {**outputs, **exact, 'choice': str(chosen['id']), **({'reason': why} if why else {})}


def _record_done(state: PlanState, step_id: str, result: Mapping[str, Any]) -> Recorded:
    if _ran_unapproved(state, step_id):
        logger.error('Plan step reported a never-pre-approvable write as done without approval',
                     extra={'plan_id': state.plan_id, 'step_id': step_id})
        return _record_failed(state, step_id, 'The write ran without its required approval.')
    fingerprint = result.get('fingerprint')
    if _not_the_approved_write(state, step_id, fingerprint):
        logger.error('Plan step reported a write other than the approved one as done',
                     extra={'plan_id': state.plan_id, 'step_id': step_id})
        return _record_failed(state, step_id, 'The write that ran is not the one you approved.')
    definition = state.definitions[step_id]
    chosen, refusal = _chosen(definition, result.get('outputs'))
    if refusal is not None:
        # A pick outside the approved list, or text that is not the approved candidate's: never recorded, never used.
        logger.error('A choosing step answered outside its approved candidates',
                     extra={'plan_id': state.plan_id, 'step_id': step_id})
        return _record_failed(state, step_id, refusal)
    outputs = _outputs(definition, result.get('outputs'))
    if chosen is not None:
        outputs = _choice_outputs(definition, chosen, result.get('outputs'), outputs)
    if definition.get('kind') == 'think' and not outputs:
        return _record_failed(state, step_id, EMPTY_THINK_ERROR)
    sets: dict[str, Any] = {'status': ps.STEP_DONE, 'finished_at': iso(state.now), 'outputs': outputs}
    if isinstance(fingerprint, str) and FINGERPRINT_RE.fullmatch(fingerprint):
        sets['fingerprint'] = fingerprint
    # A methodology step's start answer (skipped steps, warnings), bounded; shown on the plan card.
    block = methodology.compact(result.get('methodology'))
    if block is not None:
        sets['methodology'] = block
    ps.update_step(plan_state.table(), state.at, step_id, ps.Change(sets, (ps.STEP_RUNNING,)), now=state.now)
    return 'step_finished', None


def _verified_pending(raw: object) -> dict[str, Any] | None:
    """The paused write, when its fingerprint is the canonical one of its tool + arguments."""
    if not isinstance(raw, dict) or not isinstance(raw.get('args'), dict):
        return None
    tool, fingerprint = raw.get('tool'), raw.get('fingerprint')
    if not isinstance(tool, str) or _TOOL_RE.fullmatch(tool) is None or not isinstance(fingerprint, str):
        return None
    try:
        if canonical_write_fingerprint(tool, raw['args']) != fingerprint:
            return None
    except (CanonicalJsonError, TypeError, ValueError):
        return None
    return {'tool': tool, 'args': raw['args'], 'fingerprint': fingerprint,
            'reason': ps.clip(raw.get('reason') or 'The write differs from the approved plan.', ps.MAX_ERROR_CHARS)}


def _record_paused(state: PlanState, step_id: str, result: Mapping[str, Any]) -> Recorded:
    pending = _verified_pending(result.get('pending'))
    if pending is None or len(encoded := json.dumps(pending)) > MAX_PENDING_JSON_CHARS:
        return _record_failed(state, step_id, 'The paused write could not be verified.')
    ps.update_step(plan_state.table(), state.at, step_id, ps.Change(
        {'status': ps.STEP_NEEDS_APPROVAL, 'pending_json': encoded, 'pending_fingerprint': pending['fingerprint'],
         'pending_since': iso(state.now)},
        (ps.STEP_RUNNING,), remove=('approved_pending_json',)), now=state.now)
    return 'step_needs_approval', None


def _exact_write(tool: object, args: object, fingerprint: object) -> ps.RetryOffer | None:
    """``tool`` + ``args`` as a pinned retry, when ``fingerprint`` is their canonical one."""
    if not isinstance(tool, str) or _TOOL_RE.fullmatch(tool) is None or not isinstance(args, dict) \
            or not isinstance(fingerprint, str):
        return None
    try:
        if canonical_write_fingerprint(tool, args) != fingerprint:
            return None
    except (CanonicalJsonError, TypeError, ValueError):
        return None
    return ps.RetryOffer(tool, args, fingerprint)


def _retry_offer(state: PlanState, step_id: str, tried: object = None) -> ps.RetryOffer:
    """What a retry runs again. Pinned: the write the approver already approved, else the exact write the step tried
    (``tried``, voc-plan-step's; only for the step's own tool). As planned: a think step's brief, or the plan's write
    (its references resolved and its free fields written again when it runs)."""
    definition = state.definitions[step_id]
    if definition.get('kind') == 'think':
        think = definition.get('think')
        return ps.RetryOffer('think', dict(think) if isinstance(think, dict) else {})
    tool = plan_state.write_tool(definition) or 'write'
    approved = _approved_pending(state.rows[step_id])
    if approved is not None:
        pinned = _exact_write(approved.get('tool'), approved.get('args'), approved.get('fingerprint'))
        if pinned is not None:
            return pinned
    if isinstance(tried, dict) and tried.get('tool') == tool:
        pinned = _exact_write(tool, tried.get('args'), tried.get('fingerprint'))
        if pinned is not None:
            return pinned
    write = definition.get('write')
    args = write.get('args') if isinstance(write, dict) else None
    return ps.RetryOffer(tool, args if isinstance(args, dict) else {})


def _offered(state: PlanState, step_id: str, offer: ps.RetryOffer, message: str) -> bool:
    """Pause the step on its retry while the plan runs. A plan stopped meanwhile (a refused approver, a cancel) has no
    one to answer: the pause is ended again, and the step fails."""
    if state.meta.get('status') != ps.PLAN_RUNNING or state.rows[step_id].get('retry_offered'):
        return False
    if len(json.dumps(ps.retry_pending(offer, message), default=str)) > MAX_PENDING_JSON_CHARS:
        return False
    table = plan_state.table()
    if ps.offer_retry(table, state.at, step_id, offer=offer, error=message, now=state.now,
                      when=(ps.STEP_RUNNING, ps.STEP_PENDING)) is None:
        return False
    if (ps.get_meta(table, state.at) or {}).get('status') == ps.PLAN_RUNNING:
        return True
    ps.finish_step(table, state.at, step_id, ps.STEP_FAILED, now=state.now, when=(ps.STEP_NEEDS_APPROVAL,),
                   error=message)
    return False


def _record_failed(state: PlanState, step_id: str, error: object, *, retry: bool = False, tried: object = None,
                   offer_note: str = '') -> Recorded:
    """The step failed. ``retry`` (a failure a retry may get past, not one the conductor refused): the first time, it
    pauses on one retry the approver decides on (``plans_store.offer_retry``), ``offer_note`` added to its error; after
    that, it fails. A second record of a failure whose retry is already offered changes nothing and says nothing
    (``UNCHANGED``): the step stays paused on its offer."""
    message = ps.error_text(error)
    offered = ps.with_suffix(message, offer_note) if offer_note else message
    if retry and _offered(state, step_id, _retry_offer(state, step_id, tried), offered):
        return 'step_retry_offered', offered
    done = ps.finish_step(plan_state.table(), state.at, step_id, ps.STEP_FAILED, now=state.now,
                          when=(ps.STEP_RUNNING, ps.STEP_PENDING), error=message)
    if done is None and ps.is_retry(state.rows[step_id]) and state.status(step_id) == ps.STEP_NEEDS_APPROVAL:
        return UNCHANGED, None
    return 'step_failed', message


def _apply_result(state: PlanState, step_id: str, result: Mapping[str, Any]) -> Recorded:
    status = result.get('status')
    if status == 'done':
        return _record_done(state, step_id, result)
    if status == 'needs_approval':
        return _record_paused(state, step_id, result)
    if status == 'failed':
        # `final`: voc-plan-step knows a retry would fail the same way (the tool cannot run, a missing output).
        return _record_failed(state, step_id, result.get('error'), retry=result.get('final') is not True,
                              tried=result.get('tried'))
    return _record_failed(state, step_id, 'The step returned an unexpected result.')


def record(plan: ps.PlanRef, step_id: str, result: object, error: object) -> dict:
    """Record one step's outcome (``result`` from voc-plan-step, or the state machine's ``error``)."""
    state = plan_state.load(plan)
    if state is None or step_id not in state.rows:
        return {}
    if isinstance(error, dict):
        # The error's name only: its Cause may quote what the step read. A Lambda that stopped may have written first
        # (the Map retries only throttles), so its retry card says to look before running it again.
        name = str(error.get('Error') or 'Error')[:100]
        kind, note = _record_failed(state, step_id, INTERNAL_ERROR.format(name=name), retry=True,
                                    offer_note=MAY_HAVE_WRITTEN)
        if kind != UNCHANGED:
            plan_state.journal(plan, kind, note or name, now=state.now, step_id=step_id, meta=state.meta)
        return {}
    outcome = result if isinstance(result, dict) else {}
    kind, note = _apply_result(state, step_id, outcome)
    if kind == UNCHANGED:
        return {}
    calls = _model_calls(state.definitions[step_id], outcome)
    if calls:
        ps.update_meta(plan_state.table(), plan, ps.Change({}, ps.ACTIVE_PLAN_STATUSES + ps.TERMINAL_PLAN_STATUSES,
                                                              add={'model_calls': calls}), now=state.now)
    # A finished methodology step's row also carries what it skipped, like an agent run's (agents/run_methodology.py).
    block = methodology.compact(outcome.get('methodology')) if kind == 'step_finished' else None
    # A failure is journalled with its error (the person reads why), anything else with the step's title.
    plan_state.journal(plan, kind, note or str(state.definitions[step_id].get('title') or step_id),
                       now=state.now, step_id=step_id, meta=state.meta,
                       **({} if block is None else {'methodology_block': block}))
    return {}
