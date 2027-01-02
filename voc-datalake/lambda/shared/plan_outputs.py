"""Plan mode: a step declares (``produces``) only an output it records (stream/src/assistant/plan/step-outputs.ts).

The tables come from ``plan_contract.json`` (``write_outputs``, ``wait_outputs``, ``document_job_tools``,
``wait_document_output``), generated from the TypeScript. A write records the ids its route answers; a job write
answers its job id only, and a ``project_job`` wait on the job of one of the plan's own document job steps records the
document the job wrote (agents/plan_waits.py). A think step's outputs are its own text (any name). Called by
:func:`shared.plan_schema.validate_plan` (the Agents API's approval, ``POST /agents/plans``), so a plan whose step
declares an output nothing records is refused before it runs (the 8.00.00 live run's ``generate_document`` declaring
``document_id``, used by a later ``build_prototype``, failed at run time).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any


def _listed(names: list[str]) -> str:
    return ', '.join(names) if names else 'no output'


class OutputRules:
    """The contract's output tables, and the rule each step's ``produces`` is held to."""

    def __init__(self, contract: Mapping[str, Any], reference: re.Pattern[str]) -> None:
        self.write_outputs: dict[str, list[str]] = contract['write_outputs']
        self.wait_outputs: dict[str, list[str]] = contract['wait_outputs']
        self.document_jobs: tuple[str, ...] = tuple(contract['document_job_tools'])
        self.document_output: str = contract['wait_document_output']
        self.reference = reference

    def _document_hint(self, tool: str, name: str) -> str:
        if tool in self.document_jobs and name == self.document_output:
            return (f'; the document its job writes is the {self.document_output} of the project_job wait on its job_id '
                    f'(that wait produces {self.document_output})')
        return ''

    def _document_job_error(self, wait: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> str | None:
        """A project_job wait's document needs the job of a document job step of the plan (``{{sN.job_id}}``; the
        placeholder rules check that the wait runs after it): a literal job id could be any job."""
        if wait.get('for') != 'project_job':
            return None
        match = self.reference.fullmatch(str(wait.get('job_id')))
        job = by_id.get(match.group(1)) if match is not None and match.group(2) == 'job_id' else None
        if job is not None and job.get('kind') == 'write' and job['write'].get('tool') in self.document_jobs:
            return None
        return (f'a project_job wait produces {self.document_output} only when its job_id is {{{{sN.job_id}}}} of a '
                f'{", ".join(self.document_jobs)} step it runs after')

    def _unknown(self, step: Mapping[str, Any], name: str, by_id: Mapping[str, Mapping[str, Any]]) -> str | None:
        if step['kind'] == 'write':
            tool = str(step['write']['tool'])
            known = self.write_outputs.get(tool, [])
            if name in known:
                return None
            return f'{tool} does not produce {name}: it produces {_listed(known)}{self._document_hint(tool, name)}'
        if step['kind'] == 'wait':
            kind = str(step['wait'].get('for'))
            known = self.wait_outputs.get(kind, [])
            if name not in known:
                return f'a {kind} wait does not produce {name}: it produces {_listed(known)}'
            return self._document_job_error(step['wait'], by_id) if name == self.document_output else None
        return None

    def errors(self, step: Mapping[str, Any], by_id: Mapping[str, Mapping[str, Any]]) -> list[str]:
        """The messages of ``step`` declaring an output it never records, in ``produces`` order."""
        found = (self._unknown(step, str(name), by_id) for name in step.get('produces') or [])
        return [message for message in found if message is not None]
