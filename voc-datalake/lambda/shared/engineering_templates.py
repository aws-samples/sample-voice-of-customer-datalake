"""The default engineering flows (docs/autonomous-engineering.md "Default flows"): six ``voc-workflow/2`` templates.

They are compiled from voc-datalake/templates/orchestration/flows/ into the orchestration bundle (7.50.00),
``templates/orchestration/bundle.json``, the one committed copy (the web app imports it,
``frontend/src/api/engineeringTemplates.ts``). A synth copies it beside this module into every Lambda that ships
``shared/`` (``orchestration_bundle.json``, lib/utils/python-lambda-asset.ts); a local run and the tests read the
repository's own (``BUNDLE_PATHS``). The agents API lists them (``GET /workflows/templates``,
the same shape as before) and the workflow library offers them ("Start from a template"). A template is never
stored: "create from template" is the library's own ``POST /workflows`` with the template's definition (a copy the
person edited, or not), so it gets the same validation, the same 409 where the engineering module is off, and, from
the assistant, the same approval card. ``shared/test/test_engineering_templates.py`` validates every one with the
server's rules, and ``npm run orchestration:validate`` holds the bundle to a fresh compile.

``bundle()`` is the whole bundle, for the other readers beside this one (``shared/agent_seed.py``: the seeded agents).
"""
from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any, Final

#: The bundle's places, the first that exists read: the repository's (a local run and the tests: the Lambda asset holds
#: no ``templates/``, so this never exists in a Lambda), then the copy a synth puts beside this module in every Lambda.
BUNDLE_PATHS: Final = (Path(__file__).resolve().parents[2] / 'templates' / 'orchestration' / 'bundle.json',
                       Path(__file__).with_name('orchestration_bundle.json'))
BUNDLE_SCHEMA: Final = 'voc-orchestration-bundle/1'
#: What a listed template holds (GET /workflows/templates answers these fields, as it always has).
TEMPLATE_FIELDS: Final = ('template_id', 'name', 'description', 'definition')


def bundle_file() -> Path:
    """The bundle read (``BUNDLE_PATHS``' first that exists); ``FileNotFoundError`` when none does."""
    for path in BUNDLE_PATHS:
        if path.is_file():
            return path
    raise FileNotFoundError(f'no orchestration bundle at {", ".join(str(path) for path in BUNDLE_PATHS)}')


@cache
def bundle() -> Mapping[str, Any]:
    """The orchestration bundle (``bundle_file``; read once per container)."""
    path = bundle_file()
    document = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(document, Mapping) or document.get('schema') != BUNDLE_SCHEMA:
        raise ValueError(f'{path.name} is not {BUNDLE_SCHEMA}')
    return document


def list_templates() -> list[dict[str, Any]]:
    """Every template (``template_id``, ``name``, ``description``, ``definition``), in the bundle's order; a copy."""
    return [{field: copy.deepcopy(flow[field]) for field in TEMPLATE_FIELDS} for flow in bundle()['flows']]
