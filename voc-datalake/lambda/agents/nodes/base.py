"""What a node executor receives and returns.

A node result (returned to Step Functions, then to the conductor's
``advance``)::

    {node_id, status: 'done'|'pending'|'failed', summary, outcome?,
     artifacts?: {project_id?, document_id?, document_type?, persona_ids?, job_id?},
     updates?: {<run context keys>}, pending?: {project_id, job_id}, halt?, error?, detail?,
     methodology?}

``methodology`` is the block a methodology step's route answered at its start, or its
job stored at the end (shared/methodology.py); the conductor journals it.

A failed result's ``summary`` is plain language for people; ``detail`` keeps the
technical reason (agents/failure_reason.py).

``artifacts`` are CLAIMS the conductor verifies independently before it
commits ``updates`` to the run's context — a node never writes run state.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from agents import llm, principal
from agents.fields import dict_field
from agents.graph import Node
from shared import methodology as methodology_mod
from shared.agents_store import MAX_SCOPE_SOURCES
from shared.display_labels import humanize_id
from shared.logging import logger

if TYPE_CHECKING:
    from shared.ws_repo import WorkspaceScope

MAX_SUMMARY_CHARS = 500

#: Appended to the prompt of the one retry after an answer that held no JSON object.
JSON_RETRY_NOTE = 'Your previous answer was not one valid JSON object. Return ONLY the JSON object, nothing else.'
#: The review window every step reads unless its ``days`` param says otherwise.
DEFAULT_REVIEW_DAYS = 30


@dataclass
class NodeContext:
    agent: dict
    run: dict
    node: Node
    envelope: str
    claims: dict[str, str] = field(default_factory=dict)
    #: The run's workspace (agents/runtime.py ``build_context``): None for every run today.
    workspace: WorkspaceScope | None = None

    @property
    def agent_id(self) -> str:
        return self.agent['agent_id']

    @property
    def run_id(self) -> str:
        return self.run['run_id']

    @property
    def context(self) -> dict:
        value = self.run.get('context')
        return value if isinstance(value, dict) else {}

    @property
    def project_id(self) -> str | None:
        value = self.context.get('project_id')
        return value if isinstance(value, str) and value else None

    def require_project(self) -> str:
        project_id = self.project_id
        if not project_id:
            raise NodeFailure('no project has been chosen for this run yet')
        return project_id

    def document(self, kind: str) -> str | None:
        documents = self.context.get('documents')
        value = documents.get(kind) if isinstance(documents, dict) else None
        return value if isinstance(value, str) and value else None

    def param(self, key: str, default: Any = None) -> Any:
        return self.node.params.get(key, default)

    def ask(self, prompt: str, *, system_prompt: str = '', max_tokens: int = 2000,
            role: str | None = None) -> str:
        return llm.ask(self.agent, self.run_id, role or self.node.role, prompt,
                       system_prompt=system_prompt, max_tokens=max_tokens,
                       step_name=f'agent_{self.node.type}')

    def ask_json(self, prompt: str, *, system_prompt: str = '', max_tokens: int = 2000) -> dict | None:
        """``ask`` for one JSON object: one more budgeted call when the answer holds none, else None.

        A worker model now and then answers JSON a decoder refuses (2 of 17 review analyses on Haiku 5.5 in
        two weeks, the run then failed "The AI's answer could not be read"). The retry costs one call of the
        run's budget; the warning records the answer's shape only, never its text (it quotes reviews).
        """
        text = self.ask(prompt, system_prompt=system_prompt, max_tokens=max_tokens)
        answer = llm.parse_json_object(text)
        if answer is not None:
            return answer
        logger.warning('Agent node answer held no JSON object; asking once more', extra={
            'node_type': self.node.type, 'run_id': self.run_id, 'answer_chars': len(text or ''),
            'has_brace': '{' in (text or ''),
        })
        return llm.parse_json_object(self.ask(f'{prompt}\n\n{JSON_RETRY_NOTE}', system_prompt=system_prompt,
                                              max_tokens=max_tokens))

    def projects(self, method: str, path: str, **kwargs: Any) -> Any:
        return principal.projects(method, path, self.claims, **kwargs)

    def aggregate_text(self, limit: int = 4000) -> str:
        aggregate = self.context.get('aggregate')
        if not isinstance(aggregate, dict):
            return ''
        lines = [str(aggregate.get('title') or ''), str(aggregate.get('problem_summary') or '')]
        lines.extend(
            f"- {problem.get('title', '')} ({_problem_category(problem)}): "
            f"{problem.get('evidence_count', 0)} reviews"
            for problem in aggregate.get('top_problems') or []
            if isinstance(problem, dict)
        )
        return '\n'.join(line for line in lines if line)[:limit]

    def evidence_text(self, limit: int = 5000) -> str:
        """The aggregate as a writer's evidence: the scope's review count and window first
        (so a clip never loses it), then the problems, then the quotes of their reviews."""
        aggregate = self.context.get('aggregate')
        if not isinstance(aggregate, dict):
            return ''
        lines = [_review_count_line(aggregate), self.aggregate_text()]
        quotes = [q for q in aggregate.get('quotes') or [] if isinstance(q, dict) and isinstance(q.get('text'), str)]
        if quotes:
            lines.append('Quotes from the reviews:')
            lines.extend(f"- ({q.get('problem') or '-'}) \"{q['text']}\"" for q in quotes)
        return '\n'.join(line for line in lines if line)[:limit]


def _review_count_line(aggregate: dict) -> str:
    """'108 customer reviews in scope from the last 30 days; …' ('' without a count)."""
    count, days = aggregate.get('review_count'), aggregate.get('days')
    if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
        return ''
    window = f' from the last {days} days' if isinstance(days, int) and not isinstance(days, bool) and days > 0 else ''
    return f'{count} customer reviews in scope{window}; each problem below counts the reviews that back it.'


def _problem_category(problem: dict) -> str:
    """A problem's category as people read it: the label stored with it, else the humanised id."""
    label = problem.get('category_label')
    return label if isinstance(label, str) and label else humanize_id(str(problem.get('category') or ''))


class NodeFailure(Exception):
    """A node cannot complete; the message is recorded on the run (no content)."""


#: The most categories a step's read names (each a partition read of its own).
MAX_SCOPE_CATEGORIES = 10


def _whole_categories(scope: dict) -> list[str]:
    names: list[str] = []
    for name in scope.get('categories') or []:
        if isinstance(name, str) and name and name not in names:
            names.append(name)
    return names


def scope_categories(agent: dict) -> list[str]:
    """The categories a step reads ([] = all categories): the scope's whole ones, then each its subcategories
    belong to (narrowed to those by ``scope_subcategories``)."""
    scope = dict_field(agent, 'scope')
    if scope.get('all') is True:
        return []
    names = _whole_categories(scope)
    for sub in scope.get('subcategories') or []:
        category = sub.get('category') if isinstance(sub, dict) else None
        if isinstance(category, str) and category and category not in names:
            names.append(category)
    return names[:MAX_SCOPE_CATEGORIES]


def scope_subcategories(agent: dict) -> list[dict[str, str]]:
    """(8.00.00) The scope's subcategories, ``[{category, name}]``, that narrow the categories ``scope_categories``
    reads: a category the scope names whole is read whole (as shared/agents_store.py ``item_in_scope`` admits it), so
    none of its pairs is kept; [] for a scope of every category."""
    scope = dict_field(agent, 'scope')
    if scope.get('all') is True:
        return []
    whole, read = set(_whole_categories(scope)), set(scope_categories(agent))
    pairs: list[dict[str, str]] = []
    for sub in scope.get('subcategories') or []:
        category, name = (sub.get('category'), sub.get('name')) if isinstance(sub, dict) else (None, None)
        if not isinstance(category, str) or not isinstance(name, str) or not category or not name:
            continue
        pair = {'category': category, 'name': name}
        if category in read and category not in whole and pair not in pairs:
            pairs.append(pair)
    return pairs


def scope_sources(agent: dict) -> list[str]:
    """(8.00.00) The ``source_platform`` ids the agent's reviews must come from ([] = every source), whatever its
    categories (``scope.sources`` applies with ``all`` too)."""
    names: list[str] = []
    for name in dict_field(agent, 'scope').get('sources') or []:
        if isinstance(name, str) and name and name not in names:
            names.append(name)
    return names[:MAX_SCOPE_SOURCES]


def scope_selection(agent: dict, *, sources_key: str = 'sources', categories_key: str = 'categories',
                    subcategories_key: str = 'subcategories') -> dict[str, list[Any]]:
    """The feedback selection a job route reads the agent's scope by (the persona generation and research routes'
    names; a document's are ``feedback_*``): its categories always, its sources and its subcategories only when the
    scope names some, so a body that names none keeps the shape it had."""
    sources, pairs = scope_sources(agent), scope_subcategories(agent)
    return {categories_key: scope_categories(agent), **({sources_key: sources} if sources else {}),
            **({subcategories_key: pairs} if pairs else {})}


def _summary(text: str) -> str:
    return (text or '').strip()[:MAX_SUMMARY_CHARS]


def done(ctx: NodeContext, summary: str, *, outcome: str | None = None,
         artifacts: dict | None = None, updates: dict | None = None, halt: bool = False,
         methodology: object = None) -> dict:
    result: dict[str, Any] = {'node_id': ctx.node.id, 'status': 'done', 'summary': _summary(summary)}
    block = methodology_mod.compact(methodology)
    if block is not None:
        result['methodology'] = block
    if outcome:
        result['outcome'] = outcome
    if artifacts:
        result['artifacts'] = artifacts
    if updates:
        result['updates'] = updates
    if halt:
        result['halt'] = True
    return result


def pending(ctx: NodeContext, project_id: str, job_id: str, summary: str) -> dict:
    return {
        'node_id': ctx.node.id, 'status': 'pending', 'summary': _summary(summary),
        'pending': {'project_id': project_id, 'job_id': job_id},
    }


def failed(node_id: str, error: str, *, detail: str | None = None) -> dict:
    """A failed result: ``summary`` / ``error`` are what a person reads, ``detail`` the technical reason."""
    result = {'node_id': node_id, 'status': 'failed', 'summary': _summary(error), 'error': _summary(error)}
    if detail:
        result['detail'] = _summary(detail)
    return result


def answered_id(payload: Any, record: str, field: str, failure: str) -> str:
    """``payload[record][field]`` of a domain route's answer as a non-empty string, else NodeFailure(failure)."""
    created = payload.get(record) if isinstance(payload, dict) else None
    value = created.get(field) if isinstance(created, dict) else None
    if not isinstance(value, str) or not value:
        raise NodeFailure(failure)
    return value


def started_job(ctx: NodeContext, payload: Any, project_id: str, summary: str) -> dict:
    """The pending result for a route that answered ``{job_id}``."""
    job_id = payload.get('job_id') if isinstance(payload, dict) else None
    if not isinstance(job_id, str) or not job_id:
        raise NodeFailure('the route did not start a job')
    result = pending(ctx, project_id, job_id, summary)
    # The route's methodology block (skipped steps, warnings): journalled by the conductor.
    block = methodology_mod.compact(payload.get('methodology') if isinstance(payload, dict) else None)
    if block is not None:
        result['methodology'] = block
    return result


def job_methodology(job: dict) -> object:
    """The final methodology block a finished job stored in its result (None when it has none)."""
    return dict_field(job, 'result').get('methodology')


def document_updates(ctx: NodeContext, kind: str, document_id: str) -> dict:
    """The run-context update recording ``document_id`` as the latest ``kind``."""
    documents = dict_field(ctx.context, 'documents')
    return {'documents': {**documents, kind: document_id}}


def job_document_id(job: dict) -> str:
    result = dict_field(job, 'result')
    document_id = result.get('document_id')
    if not isinstance(document_id, str) or not document_id:
        raise NodeFailure('the job finished without a document')
    return document_id
