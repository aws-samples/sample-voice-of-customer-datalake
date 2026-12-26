"""Test support: a run's copy of a default flow, written as the run's start writes it (``flow/record.py``)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from boto3.dynamodb.types import TypeSerializer

from engineering.flow.record import flow_item
from engineering.rows import run_pk
from shared.engineering_templates import list_templates
from shared.workflow_schema import encode_definition

TEMPLATES = {template['template_id']: template['definition'] for template in list_templates()}
#: The default flows as 7.47.00 shipped them (its engineering_flow_templates.json), which stored flows may still hold
#: (D1: never rewritten): since 8.00.00 (G248) a save or a run's start refuses the memory steps four of them hold, and a
#: run whose copy holds one stops at it for a person. Each also by ``stored-<template id>``, for a helper that takes
#: either.
STORED_7_47 = {template['template_id']: template['definition'] for template in json.loads(
    (Path(__file__).with_name('flows_7_47.json')).read_text(encoding='utf-8'))['templates']}
STORED_7_47.update({f'stored-{template_id}': definition for template_id, definition in list(STORED_7_47.items())})


#: (7.608.00) The Bug hunt and fix flow as 7.607.00 shipped it (version 3, its compiled definition), before its plan
#: check, which a run started before still holds: for the tests of the steps after its hunt (the board, the gate, the
#: commit, a Resume), by ``stored-7.607-bug-hunt-and-fix``.
STORED_7_607 = {f'stored-7.607-{template["template_id"]}': template['definition'] for template in json.loads(
    (Path(__file__).with_name('flows_7_607.json')).read_text(encoding='utf-8'))['templates']}
#: Every flow a test may name: the default ones, 7.47.00's stored ones and 7.607.00's.
FLOWS = {**STORED_7_47, **STORED_7_607, **TEMPLATES}


def put_flow(client: Any, table: str, run_id: str, template: str = 'bug-hunt-and-fix', *, revision: int = 3,
             definition: str | None = None) -> None:
    """The run's ``FLOW`` row with a template's definition (or ``definition``, as stored text), on a low-level
    client."""
    text = encode_definition(FLOWS[template]) if definition is None else definition
    item = flow_item(run_pk('default', run_id), workflow_id='wf_flow', revision=revision, definition=text,
                     at='2026-11-14T09:00:00Z')
    serializer = TypeSerializer()
    client.put_item(TableName=table, Item={name: serializer.serialize(value) for name, value in item.items()})
