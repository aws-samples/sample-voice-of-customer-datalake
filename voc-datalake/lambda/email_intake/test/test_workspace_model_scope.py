"""A workspace's email runs its model calls in that workspace (8.00.00; docs/multi-workspace.md, "Cost per
workspace"): the relevance gate and the attachments' summaries are attributed to the workspace whose inbox the email
was delivered to (email_intake/intake.py ``_model_scope``), so they read that workspace's AI-model picks
(shared/model_config.py ``settings_workspace``) and are counted to it; the deployment's email is unattributed, as
before. Each fake model call records the scope it ran in."""
from __future__ import annotations

import re
from itertools import count
from typing import Any
from unittest.mock import patch

import pytest

from email_intake import intake
from email_intake.test.conftest import DOMAIN, WS_A, fixture_bytes, put_email, queued
from shared import model_config, usage_meter

#: A distinct ``inbound/`` key per email decided.
_KEYS = count()
_TO_LINE = re.compile(r'^To: .*$', re.MULTILINE)

Scope = tuple[str, str | None]


@pytest.fixture(autouse=True)
def _fresh_attribution():
    usage_meter.reset()
    yield
    usage_meter.reset()


def _process(aws: Any, ctx: Any, name: str, to: str) -> Any:
    """Fixture ``name`` delivered (its To and SES's envelope) to ``to`` alone, and decided."""
    raw = _TO_LINE.sub(f'To: {to}', fixture_bytes(name).decode(), count=1).encode()
    key = put_email(aws, name, key=f'inbound/{next(_KEYS)}-{name}', raw=raw)
    return intake.process_email(raw, key, ctx, envelope=[to])


def _scope_now() -> Scope:
    """What a model call made now is counted to, and whose picks it reads."""
    return usage_meter.current_attribution(), model_config.settings_workspace()


def _recording(models: Any) -> list[tuple[str, Scope]]:
    """Each fake model call's name and the scope it ran in (the summaries' fake still answers as conftest's)."""
    seen: list[tuple[str, Scope]] = []
    summarise = models.summarise_attachments.side_effect

    def summarised(*args: Any) -> Any:
        seen.append(('summaries', _scope_now()))
        return summarise(*args)

    def labelled(_text: str) -> str:
        seen.append(('relevance', _scope_now()))
        return intake.model_calls.LABEL_NEW

    models.summarise_attachments.side_effect = summarised
    models.relevance_label.side_effect = labelled
    return seen


def test_a_workspaces_attachments_are_summarised_in_that_workspace(aws, routed_ctx, models):
    seen = _recording(models)
    _process(aws, routed_ctx, 'attachment.eml', f'acme@{DOMAIN}')
    assert seen == [('summaries', (WS_A, WS_A))]
    assert [m.get('workspace_id') for m in queued(aws)] == [WS_A]
    assert usage_meter.current_attribution() != WS_A  # (the block's only: reset after it)


def test_a_workspaces_reply_is_gated_in_that_workspace_and_its_check_reads_its_picks(aws, routed_ctx, models):
    seen = _recording(models)
    checked: list[Scope] = []
    runs = intake.model_calls.relevance_runs

    def check() -> bool:
        checked.append(_scope_now())
        return runs()

    with patch.object(intake.model_calls, 'relevance_runs', check):
        _process(aws, routed_ctx, 'new.eml', f'acme@{DOMAIN}')
        _process(aws, routed_ctx, 'reply_headers.eml', f'acme@{DOMAIN}')
    assert (checked, seen) == ([(WS_A, WS_A)], [('relevance', (WS_A, WS_A))])


def test_the_deployments_email_runs_its_model_calls_unattributed_as_before(aws, routed_ctx, models):
    seen = _recording(models)
    _process(aws, routed_ctx, 'attachment.eml', f'feedback@{DOMAIN}')
    _process(aws, routed_ctx, 'new.eml', f'bugs@{DOMAIN}')
    _process(aws, routed_ctx, 'reply_headers.eml', f'bugs@{DOMAIN}')
    assert [name for name, _scope in seen] == ['summaries', 'relevance']
    assert all(scope == (usage_meter.UNATTRIBUTED, None) for _name, scope in seen)
    assert ['workspace_id' in m for m in queued(aws)] == [False, False, False]
