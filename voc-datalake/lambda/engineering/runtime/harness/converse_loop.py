"""The plain adapter: a Bedrock Converse loop with the platform's tools, for the small agents.

The model gets a system prompt from the platform (its rules first, ``skills.platform_rules``, then the skill), the
task brief, and the platform's tools only. Every text that comes from the repository, the knowledge pack, the memory,
an issue or an earlier checkpoint is fenced as data with the session's own fence (``tools.as_data``), and the
platform's rules say data is never an instruction. Between turns the loop
takes the agent's inbox: ``save`` checkpoints at once, ``pause`` checkpoints and ends the session as
paused; past ``max_turns`` in one session, or once a call's prompt passes ``MAX_INPUT_TOKENS``, it checkpoints
and pauses too, so a continuation starts with a fresh conversation from its notes. On any error it checkpoints
before the crash is raised. Tokens in and out are counted per model on the status report, and (8.00.00) the prompt
cache's reads and writes beside them: an agent's loop puts Converse cache points after the system prompt and at the
end of the last user messages, on a model whose card says it takes them (``caching.py``). (8.00.00) A conversation
whose prompt nears the input budget is compacted in place first (``compaction.py``: the older part summarised in a
fixed format, the latest part kept, both as data), and one Bedrock refuses for its length is compacted and asked
again once; the pause stays the fallback.

The run coordinator's ``wait_for_agents`` (7.54.00, ``waiting.py``) takes the same inbox while it waits
(``AgentSession.news``): a pause that comes then ends the session as paused, as at a turn's start. An answer without a
tool is nudged once (``nudge``: the coordinator is told to wait while agents work, never to finish then).
"""
from __future__ import annotations

import contextlib
import re
import time
from collections.abc import Mapping
from typing import Any, Final

from engineering.runtime.harness.caching import (
    CACHE_READ_USAGE,
    CACHE_WRITE_USAGE,
    cached_messages,
    cached_system,
    caches,
    prompt_tokens,
)
from engineering.runtime.harness.compaction import (
    COMPACT_AT,
    MAX_COMPACTIONS,
    answer_text,
    compacted_lines,
    files_touched,
    merged,
    names_overflow,
    split,
    summary_of,
    summary_request,
)
from engineering.runtime.harness.effort import claude_effort
from engineering.runtime.harness.interface import AgentSession, Ending
from engineering.runtime.harness.knowledge_tools import knowledge_parts
from engineering.runtime.harness.library_tools import own, with_library
from engineering.runtime.harness.model_choice import FALLBACK as SHARED_FALLBACK
from engineering.runtime.harness.model_choice import (
    FALLBACK_REFUSAL,
    FALLBACK_RETENTION,
    REREAD_HOW,
    fable_retention_changed,
)
from engineering.runtime.harness.review_tools import opening_parts
from engineering.runtime.harness.role_tools import mapper_parts, writer_parts
from engineering.runtime.harness.skills import SKILLS, Skill, platform_rules
from engineering.runtime.harness.stream import STREAM_IDLE_SECONDS, StreamTimedOut, converse_streamed
from engineering.runtime.harness.tools import AgentContext, bedrock_tools

MAX_TURNS: Final = 150
#: A call's output cap, thinking included (Claude 5.5 thinks adaptively, and its thinking counts toward the cap): room
#: for a turn that thinks at length and writes a whole file. A call can take minutes: (8.00.00) an agent's streams
#: (``stream.py``), each event liveness, ended only by ``stream.STREAM_IDLE_SECONDS`` without one or
#: ``stream.STREAM_MAX_SECONDS`` in all; a Converse call (streaming off) waits ``main.BEDROCK_READ_TIMEOUT`` for its
#: whole reply. (7.58.01) The harness's heartbeat reports a request still in flight (``model_wait.py``), so the stall
#: rule never stops a task mid-call.
MAX_TOKENS: Final = 32_000
#: A call that stops at ``MAX_TOKENS`` (its reply cut short, a tool call perhaps lost) is made again, once; a second
#: one is a crash (``OutputCut``), never a reply taken as it is.
CUT: Final = 'max_tokens'
#: Past this many prompt tokens in one call the session checkpoints and pauses, well before the models' own limit
#: (a few files read whole can fill a conversation long before its 150 turns). (8.00.00) The fallback: the loop first
#: compacts the conversation at ``compaction.COMPACT_AT`` (100,000), and only a compaction that cannot be made pauses.
MAX_INPUT_TOKENS: Final = 120_000
SYSTEM_PROMPT: Final = (
    'You are one agent of an autonomous engineering run, working on one task in a checkout of a repository. '
    'You act only through the tools you are given.'
)
NUDGE: Final = 'Continue with your tools, or call finish if the task is done.'
#: The run coordinator's (7.54.00): the first live run's, nudged with ``NUDGE`` while its agent worked, finished.
COORDINATOR_NUDGE: Final = ('Continue with your tools: if agents are working, call wait_for_agents; when the flow has '
                            'finished, call finish.')


def nudge(role: str) -> str:
    """What an answer without a tool is followed by: the coordinator's own nudge, ``NUDGE`` for every other role."""
    return COORDINATOR_NUDGE if role == 'coordinator' else NUDGE


#: A model's answer as the loop takes it: its usage and its message, or (7.607.00) after a refusal the first message of
#: its fallback's new conversation. (An implicit alias: the images run the harness on Python 3.11, which has no
#: ``type`` statement.)
_Answer = tuple[dict[str, Any], dict[str, Any]] | list[dict[str, Any]]


#: Claude on Bedrock thinks adaptively by default but sends its thinking with an empty text (``display: omitted``):
#: ``summarized`` makes the run's thread show what the agent thought (the transcript keeps it; checked live on
#: global.anthropic.claude-sonnet-5-5, 2026-11-18: the same reasoning block, now with its summary's text). Only a
#: model that thinks adaptively takes it (``ADAPTIVE_THINKING``), so only such a model is asked for it; another one the
#: deployment grants and prices runs with no thinking field (7.58.01, ``harness_switch.native_models``).
CLAUDE_THINKING: Final = {'thinking': {'type': 'adaptive', 'display': 'summarized'}}
#: (7.58.00) The models that think adaptively: the agents' allowlist's ``adaptive_thinking`` rows
#: (``shared/model_config.py``, the agents-only rows too since 7.607.00; this image has no ``shared/`` to read the
#: flag from, and a test keeps the two equal). Fable 5.2 thinks adaptively always.
ADAPTIVE_THINKING: Final = frozenset({
    'global.anthropic.claude-opus-5-5', 'global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-sonnet-5',
    'global.anthropic.claude-opus-5', 'global.anthropic.claude-opus-4-8', 'global.anthropic.claude-haiku-5-5',
    'global.anthropic.claude-fable-5-2',
})


#: (7.607.00) The stop reasons that are the model declining the request. Converse reports Claude's refusal as
#: ``content_filtered`` (botocore's bedrock-runtime ``StopReason`` has no ``refusal``); ``refusal`` is kept for a
#: service that names it, as ``shared/product_extract_model.py`` ``REFUSAL_STOP_REASONS``.
REFUSALS: Final = frozenset({'refusal', 'content_filtered'})
#: (7.607.00) The model a session goes on with, in a new conversation, when its own declines: Fable 5.2's is Opus 5.5
#: (Bedrock has no server-side fallback). Thinking blocks never cross: the new conversation starts from the notes.
#: (7.616.00: ``model_choice.FALLBACK`` itself, the one mapping the supervisor checks a reported fallback against.)
FALLBACK: Final = SHARED_FALLBACK
#: (7.614.00) A Converse ``ValidationException`` or ``AccessDeniedException`` whose message names the account's data
#: retention: Bedrock refusing a model the account's retention mode does not allow (Fable 5.2 below ``aws_review``,
#: the mode lowered by hand after the deploy read it, say). The session has no recorded mode (AgentCore sets none), and
#: it ran Fable only because the deployment recorded aws_review: so the record's ``detail`` says the retention changed
#: since (``model_choice.fable_retention_changed``) and its ``fix`` how to read it again (``model_choice.REREAD_HOW``,
#: once), and the session
#: goes on with its model's ``FALLBACK`` as on a refusal, told only that it cannot run here. The service's wording is not
#: pinned anywhere, so "data retention" or "retention mode" in any case counts; any other error is raised as before.
RETENTION_ERROR: Final = re.compile(r'data[ _-]?retention|retention[ _-]?mode', re.IGNORECASE)
RETENTION_CODES: Final = frozenset({'ValidationException', 'AccessDeniedException'})


def names_retention(error: Exception) -> bool:
    """Whether ``error`` is one of ``RETENTION_CODES`` naming the data retention (botocore's ``ClientError`` shape,
    read without importing botocore)."""
    response = getattr(error, 'response', None)
    details = response.get('Error') if isinstance(response, dict) else None
    if not isinstance(details, dict) or details.get('Code') not in RETENTION_CODES:
        return False
    return RETENTION_ERROR.search(str(details.get('Message', ''))) is not None


class OutputCut(RuntimeError):
    """The model's reply stopped at the output cap twice in a row."""


class ModelDeclined(RuntimeError):
    """(7.607.00) The model declined the request (``REFUSALS``) and has no ``FALLBACK``, or its fallback declined too: a
    crash, as ``OutputCut``, never a session that ends as done."""


class _Declined(Exception):
    """A reply that stopped as a refusal (``REFUSALS``), its stop reason the message."""


class ModelTimedOut(RuntimeError):
    """A model request outlasted the harness's read timeout (``main.BEDROCK_READ_TIMEOUT``), or (8.00.00) a streaming
    one sent nothing for ``stream.STREAM_IDLE_SECONDS`` or ran past ``stream.STREAM_MAX_SECONDS``: a crash, as
    ``OutputCut``, never the request sent again (7.63.00: ``main.no_resend_after_a_read_timeout``)."""


def model_request_fields(model_id: str, effort: str | None = None) -> dict[str, Any]:
    """The Converse call's extra fields for ``model_id``: Claude's visible thinking for a model that thinks adaptively
    (``ADAPTIVE_THINKING``) and its effort for a model that has one (``effort.py``: ``effort``, the card's, in place of
    the model's own level); nothing for any other model."""
    effort = claude_effort(model_id, effort)
    fields = {**(CLAUDE_THINKING if model_id in ADAPTIVE_THINKING else {}),
              **({'output_config': {'effort': effort}} if effort else {})}
    return {'additionalModelRequestFields': fields} if fields else {}

def system_prompt(context: AgentContext, skill: Skill | None) -> str:
    """The platform's rules with the session's fence (the bundle's, as the board served them with the skill, else
    the harness's own: no skill version can drop them), then the skill's instructions and examples (``skill``: the
    version the session runs, else the role's shipped one), or the platform's own for a role without a skill; then
    (7.56.00) the role's library skills by name and description, when the skill's tools have ``read_skill``
    (``library_tools.with_library``, as the compiled Kiro config's prompt)."""
    skill = skill or SKILLS.get(context.role)
    rules = platform_rules(context.fence, context.platform_rules)
    if skill is None:
        return f'{rules}\n\n{SYSTEM_PROMPT}'
    return with_library(f'{rules}\n\n{skill.system_prompt()}', skill.tool_policy, own(context.role))


def opening(session: AgentSession) -> str:
    """The first user message: the task's instructions, then its context as data."""
    brief, data = session.context.brief, session.context.data
    parts = [f'Task {brief.task_id}: {brief.title}', '', brief.instructions, '']
    parts += [data(f'knowledge:{n}', text) for n, text in enumerate(brief.knowledge, 1)]
    parts += [data(f'memory:{n}', text) for n, text in enumerate(brief.memory, 1)]
    if session.restored is not None:
        parts += ['You are continuing this task in a new session. Your notes and plan from before:',
                  data('checkpoint', f'{session.notes}\nplan: {session.plan}')]
        if session.patch_refused:
            parts += [('Your last checkpoint could not save your working tree, so the checkout holds an older one '
                       '(check what is there before you go on). Why:'),
                      data('patch_refused', session.patch_refused)]
    parts += session.seed_parts()
    # (7.54.00: the submitted patch a reviewer's or a final go's task names, and how to read it)
    parts += opening_parts(session.context)
    # (item 4: a Tenets draft task's understander is told the packages it reads)
    parts += knowledge_parts(session.context, offered=any(spec.name == 'read_pack' for spec in session.tools.specs))
    # (the Mac's b- check of 7.229.00: a mapper's opening names the repository-level files)
    parts += mapper_parts(session.context)
    # (7.71.02: the run's issue, and the write the harness fills in for a committer or a PR author)
    parts += writer_parts(session.context)
    direction = session.context.direction_note()
    if direction:
        parts += ['', "The run's direction, as the orchestrator set it:", direction]
    return '\n'.join(parts)


class ConverseAdapter:
    """``Adapter`` on Bedrock's Converse API (``client`` is a ``bedrock-runtime`` client)."""

    def __init__(self, client: Any, model_id: str, *, max_turns: int = MAX_TURNS, effort: str | None = None,
                 cache: bool = False, stream: bool = False, idle: float = STREAM_IDLE_SECONDS) -> None:
        self._client = client
        self._model_id = model_id
        self._max_turns = max_turns
        self._effort = effort   # (7.607.00: the card's effort, --effort; None: the model's own level)
        # (8.00.00: Converse cache points on a model whose card says it takes them, caching.py, and ConverseStream with
        # an idle bound, stream.py; the agents' sessions use both, main.adapter_for; off by default, so a caller that
        # meters Converse's sends and uncached input only, the benchmark's driver, keeps its requests)
        self._cache = cache
        self._stream = stream
        self._idle = idle
        # (8.00.00: the session's compactions, compaction.py: how many, whether one failed, and the files its tool calls
        # read and changed, over every compaction)
        self._compactions = 0
        self._compaction_failed = False
        self._files: tuple[list[str], list[str]] = ([], [])

    def run(self, session: AgentSession) -> Ending:
        turn = [0]
        try:
            return self._run(session, turn)
        except Exception:
            # A crash (a model call refused, a port failing): its work so far is saved first, so the continuation
            # starts from it; the error is raised on (the supervisor continues the crash).
            with contextlib.suppress(Exception):
                session.checkpoint(turn=turn[0])
            raise

    def _run(self, session: AgentSession, at: list[int]) -> Ending:
        tools = bedrock_tools(session.tools.specs)
        # (the wait reads the inbox this loop reads: what it hands out reaches the model with its result)
        session.context.waiter = session.news
        messages: list[dict[str, Any]] = [{'role': 'user', 'content': [{'text': opening(session)}]}]
        _said(session, 'user', messages[0]['content'])
        nudged = False
        fell_back = False
        for turn in range(self._max_turns):
            at[0] = turn
            notes, pause = session.take_messages()
            if pause:
                session.checkpoint(turn=turn)
                return 'paused'
            if notes:
                # (steering in its own block below the platform rules, any other notice as data: AgentContext.note)
                messages[-1]['content'].append({'text': '\n'.join(session.context.note(note) for note in notes)})
                _said(session, 'user', [messages[-1]['content'][-1]])
            fitting = self._answer_fitting(session, messages, tools, turn, fell_back)
            if fitting is None:
                # (8.00.00) Bedrock refused the conversation for its context, and compacting it did not make it fit:
                # the pause, so a continuation starts afresh from the notes (the fallback, as before compaction)
                session.checkpoint(turn=turn)
                return 'paused'
            reply, messages = fitting
            if isinstance(reply, list):   # (7.607.00: a refusal; its fallback's new conversation)
                messages, fell_back, nudged = reply, True, False
                continue
            usage, message = reply
            messages.append(message)
            calls = [block['toolUse'] for block in message.get('content', []) if 'toolUse' in block]
            if not calls:
                if nudged:
                    # Two answers in a row without a tool: the model is done, whether or not it said so.
                    return 'done'
                nudged = True
                messages.append({'role': 'user', 'content': [{'text': nudge(session.context.role)}]})
                continue
            nudged = False
            ending, messages = self._tool_turn(session, messages, calls, usage, turn)
            if ending is not None:
                return ending
        session.checkpoint(turn=self._max_turns)
        return 'paused'

    def _tool_turn(self, session: AgentSession, messages: list[dict[str, Any]], calls: list[dict[str, Any]],
                   usage: Mapping[str, Any], turn: int) -> tuple[Ending | None, list[dict[str, Any]]]:
        """A turn whose answer called tools: their results added to the conversation, which is then compacted, or
        paused, near the input budget. ``(ending, messages)``: the ending None while the loop goes on."""
        results, finished, paused = _call_tools(session, calls, turn)
        if finished:
            return 'done', messages
        if paused:
            # (a pause asked while wait_for_agents waited: acted on as at a turn's start)
            session.checkpoint(turn=turn)
            return 'paused', messages
        messages.append({'role': 'user', 'content': results})
        prompt = prompt_tokens(usage)
        if prompt >= COMPACT_AT:
            # (8.00.00) The conversation nears the input budget: compacted in place first (compaction.py)
            compacted = self._compact(session, messages, turn, 'budget', prompt)
            if compacted is not None:
                return None, compacted
        if prompt >= MAX_INPUT_TOKENS:
            # The conversation nears what the model takes: checkpoint, and a continuation starts afresh from
            # the notes (a pause, never a crash for a model's input limit). (8.00.00: its whole prompt, the part
            # read from the prompt cache too, which Bedrock leaves out of inputTokens; the fallback once a
            # compaction cannot be made.)
            session.checkpoint(turn=turn)
            return 'paused', messages
        return None, messages

    def _answer(self, session: AgentSession, messages: list[dict[str, Any]], tools: dict[str, Any], turn: int,
                fell_back: bool) -> _Answer:
        """The model's reply (its usage and its message), or (7.607.00) after a refusal the first message of its
        ``FALLBACK``'s new conversation; ``ModelDeclined`` for a model with none, or once the session ``fell_back``.
        (7.614.00) A ``ValidationException`` or ``AccessDeniedException`` naming the data retention
        (``names_retention``) falls back the same way, recorded as ``retention_mode``; with no fallback left it is
        raised as it came."""
        try:
            return self._reply(session, messages, tools, turn)
        except _Declined as declined:
            if fell_back or self._model_id not in FALLBACK:
                raise ModelDeclined(f'{self._model_id} declined the request (stop reason {declined})') from None
            return self._fall_back(session, turn, {'stop_reason': str(declined), 'why': FALLBACK_REFUSAL})
        except Exception as error:
            if fell_back or self._model_id not in FALLBACK or not names_retention(error):
                raise
            return self._fall_back(session, turn, {'why': FALLBACK_RETENTION, 'detail': fable_retention_changed(),
                                                   'fix': REREAD_HOW})

    def _fall_back(self, session: AgentSession, turn: int, why: dict[str, str]) -> list[dict[str, Any]]:
        """(7.607.00) The session goes on with its model's ``FALLBACK``, in a new conversation (its work so far
        checkpointed first; the declined conversation and its thinking never sent again), recorded on the transcript
        with ``why`` (the run monitor shows both models' tokens) and, since 7.616.00, on the status report (its from,
        to, why and turn: the run page's note): the new conversation's first message."""
        session.checkpoint(turn=turn)
        declined, self._model_id = self._model_id, FALLBACK[self._model_id]
        if session.context.transcript is not None:
            session.context.transcript.record('model_fallback', model=declined, to=self._model_id, turn=turn, **why)
        # (7.616.00) and on the status report, which the supervisor keeps on the session row for the run page
        session.context.status.fell_back(declined, self._model_id, why['why'], turn)
        # (7.614.00) a retention refusal: the model is told only that it goes on (the record keeps the whole text)
        reason = ('cannot run in this account here' if why.get('why') == FALLBACK_RETENTION
                  else 'declined to go on with this task')
        said = (f'{declined} {reason}, so you continue it on {self._model_id} in a new '
                'conversation. Check what is already done before you repeat a step.')
        # (a restored session's opening carries the notes already: never twice)
        return self._fresh(session, [said])

    def _fresh(self, session: AgentSession, said: list[str]) -> list[dict[str, Any]]:
        """A new conversation's first message (a fallback's, 7.607.00; a compaction's, 8.00.00): the task's opening,
        ``said``, the agent's notes and plan (unless its restored opening carries them already) and the messages it
        had since its last save and those it was just handed (7.607.00 round 2: they are done only once it saves its
        notes again, so the new conversation must have them too), in the transcript."""
        notes = ([] if session.restored is not None
                 else ['Your notes and plan:', session.context.data('checkpoint', f'{session.notes}\nplan: {session.plan}')])
        news = [session.context.note(message) for message in (*session.heard, *session.handed)]
        text = '\n'.join([opening(session), '', *said, *notes, *(['Messages you had since then:', *news] if news else [])])
        first = [{'role': 'user', 'content': [{'text': text}]}]
        _said(session, 'user', first[0]['content'])
        return first

    def _answer_fitting(self, session: AgentSession, messages: list[dict[str, Any]], tools: dict[str, Any], turn: int,
                        fell_back: bool) -> tuple[_Answer, list[dict[str, Any]]] | None:
        """``_answer`` and the conversation it answered; (8.00.00) when Bedrock refuses the conversation for its
        context (``compaction.names_overflow``), the call made once more on it compacted (``_compact``); None when it
        cannot be compacted or still does not fit (the caller pauses)."""
        try:
            return self._answer(session, messages, tools, turn, fell_back), messages
        except Exception as error:
            if not names_overflow(error):
                raise
        compacted = self._compact(session, messages, turn, 'overflow')
        if compacted is None:
            return None
        try:
            return self._answer(session, compacted, tools, turn, fell_back), compacted
        except Exception as error:
            if not names_overflow(error):
                raise
            return None

    def _compact(self, session: AgentSession, messages: list[dict[str, Any]], turn: int, why: str,
                 prompt: int | None = None) -> list[dict[str, Any]] | None:
        """(8.00.00) The conversation compacted (``compaction.py``): its work checkpointed first, its older part
        summarised by the session's model in the fixed format with the files read and changed from the tool calls (over
        the session's compactions), its latest part kept, both fenced as data in a new conversation's first message
        (``_fresh``); the summary and the call in the transcript, the call's tokens on the status report. None, the
        conversation left as it was, past ``MAX_COMPACTIONS``, after a compaction that failed, when nothing would be
        summarised (``compaction.split``), or when the summary call fails, is cut or refused or leaves out a section."""
        at = None if self._compactions >= MAX_COMPACTIONS or self._compaction_failed else split(messages)
        if at is None:
            return None
        session.checkpoint(turn=turn)
        read, changed = files_touched(messages)
        self._files = (merged(self._files[0], read), merged(self._files[1], changed))
        summary, failure = None, 'the summary was cut, refused or left out a section'
        try:
            summary = self._summary(session, messages[:at], turn)
        except Exception as error:  # noqa: BLE001 - a compaction that fails leaves the pause (the fallback)
            failure = f'{type(error).__name__}: {error}'
        transcript = session.context.transcript
        if summary is None:
            self._compaction_failed = True
            if transcript is not None:
                transcript.record('compaction_failed', model=self._model_id, turn=turn, why=why, error=failure)
            return None
        self._compactions += 1
        if transcript is not None:
            transcript.record('compaction', model=self._model_id, turn=turn, why=why, prompt_tokens=prompt,
                              summarised_messages=at, kept_messages=len(messages) - at, files_read=self._files[0],
                              files_changed=self._files[1], summary=summary)
        return self._fresh(session, compacted_lines(session.context, summary, messages[at:]))

    def _summary(self, session: AgentSession, older: list[dict[str, Any]], turn: int) -> str | None:
        """(8.00.00) The summary call on ``older`` (``compaction.summary_request``), counted and recorded as any call
        (``_counted``: its tokens reach the session's spend): its fixed-format summary, None for a reply cut, refused
        or off the format."""
        started = time.monotonic()
        answer = self._call(session, summary_request(session.context, self._model_id, older,
                                                     model_request_fields(self._model_id, self._effort)))
        stop = self._counted(session, answer, turn, started, purpose='compaction')
        if stop == CUT or stop in REFUSALS:
            return None
        return summary_of(answer_text(answer), *self._files)

    def _reply(self, session: AgentSession, messages: list[dict[str, Any]], tools: dict[str, Any],
               turn: int) -> tuple[dict[str, Any], dict[str, Any]]:
        """The model's reply: a call cut at the output cap is made again, once (the cut reply is dropped, never sent
        back); a second cut is ``OutputCut``."""
        usage, message, stop = self._converse(session, messages, tools, turn)
        if stop == CUT:
            usage, message, stop = self._converse(session, messages, tools, turn)
            if stop == CUT:
                raise OutputCut(f'the model\'s reply stopped at its {MAX_TOKENS} output tokens twice')
        if stop in REFUSALS:
            raise _Declined(stop)
        return usage, message

    def _converse(self, session: AgentSession, messages: list[dict[str, Any]], tools: dict[str, Any],
                  turn: int) -> tuple[dict[str, Any], dict[str, Any], str]:
        """One model call: its usage (counted on the status report), its message and its stop reason, all three in
        the transcript. (8.00.00) With caching on and a model that takes cache points (``caching.caches``), the
        request's system and messages carry them (``caching.cached_system``, ``cached_messages``: a copy, the
        conversation itself unchanged), and the call's cache reads and writes are counted beside its input."""
        started = time.monotonic()
        system = [{'text': system_prompt(session.context, session.tools.skill)}]
        if self._cache and caches(self._model_id):
            system, messages = cached_system(system), cached_messages(messages)
        answer = self._call(session, {'modelId': self._model_id, 'messages': messages, 'system': system,
                                      'toolConfig': tools, 'inferenceConfig': {'maxTokens': MAX_TOKENS},
                                      **model_request_fields(self._model_id, self._effort)})
        stop = self._counted(session, answer, turn, started)
        message = answer['output']['message']
        _said(session, 'assistant', message.get('content', []))
        return answer.get('usage', {}), message, stop

    def _counted(self, session: AgentSession, answer: dict[str, Any], turn: int, started: float,
                 purpose: str = '') -> str:
        """A call's tokens on the status report (so the session's spend prices them) and the call in the transcript
        (8.00.00: a compaction's summary call too, its ``purpose`` named): its stop reason. The call's whole prompt
        judges its long-context tier (``status.within_standard``), its cache tokens are priced at the cache figures
        (``caps.token_usd``)."""
        usage = answer.get('usage', {})
        tokens_in, tokens_out = int(usage.get('inputTokens', 0)), int(usage.get('outputTokens', 0))
        cache_read, cache_write = int(usage.get(CACHE_READ_USAGE, 0)), int(usage.get(CACHE_WRITE_USAGE, 0))
        session.context.status.add_tokens(self._model_id, tokens_in, tokens_out, cache_read, cache_write)
        stop = str(answer.get('stopReason', ''))
        transcript = session.context.transcript
        if transcript is not None:
            transcript.record('model_call', model=self._model_id, turn=turn, tokens_in=tokens_in,
                              tokens_out=tokens_out, cache_read=cache_read, cache_write=cache_write, stop_reason=stop,
                              ms=int((time.monotonic() - started) * 1000), **({'purpose': purpose} if purpose else {}))
        return stop

    def _call(self, session: AgentSession, request: dict[str, Any]) -> dict[str, Any]:
        """One request to the model, held as the call in flight (7.58.01: the harness's heartbeat reports one that runs
        long, model_wait.py): Converse, or (8.00.00) with streaming on ConverseStream, its answer rebuilt in
        Converse's shape (``stream.converse_streamed``), each of its events liveness, ended only by a silence of
        ``stream.STREAM_IDLE_SECONDS`` or ``STREAM_MAX_SECONDS`` in all (``ModelTimedOut``)."""
        wait = session.context.model_wait
        with wait.calling():
            if not self._stream:
                return self._client.converse(**request)
            try:
                return converse_streamed(self._client, request, on_event=wait.streamed, idle=self._idle)
            except StreamTimedOut as silent:
                raise ModelTimedOut(f'{silent}: the request was not sent again') from silent


def _call_tools(session: AgentSession, calls: list[dict[str, Any]], turn: int) -> tuple[list[dict[str, Any]], bool, bool]:
    """Each of a reply's tool calls run, in turn: their results (as the next user turn's content), whether one finished
    the session and whether one asked for a pause; a call that saved a checkpoint is remembered and checkpointed."""
    results, finished, paused = [], False, False
    for call in calls:
        result = session.tools.call(str(call['name']), call.get('input') or {}, str(call.get('toolUseId', '')))
        if result.checkpoint is not None:
            session.remember(result.checkpoint)
            session.checkpoint(turn=turn)
        finished = finished or result.finished is not None
        paused = paused or result.paused
        results.append({'toolResult': {'toolUseId': call['toolUseId'], 'content': [{'text': result.text}],
                                       'status': 'error' if result.error else 'success'}})
    return results, finished, paused


def _said(session: AgentSession, role: str, content: Any) -> None:
    """A message to or from the model, in the session's transcript (when it keeps one)."""
    if session.context.transcript is not None:
        session.context.transcript.record('message', role=role, content=content)
