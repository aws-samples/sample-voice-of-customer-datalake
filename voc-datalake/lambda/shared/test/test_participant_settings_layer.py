"""A workspace's settings are read through the participants' layer (7.454.01, the commit review's finding on
7.448.00): ``upsert_person`` and ``collect_people`` read the workspace's ``WS#{ws}#SETTINGS`` / ``engagement`` through
``scoped_calls(table, workspace)``, the view that refuses a key outside the workspace, never the raw table (D8).
Against moto (voc-participants)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws

from shared import ingest_tables, participants_intake, participants_store
from shared.participants_intake import collect_people
from shared.participants_settings import settings_key
from shared.participants_store import REASON_EXTERNAL, upsert_person
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
OPEN = {'company_domains': ['example.com'], 'allow_external_people': True}
CLOSED = {'company_domains': ['example.com'], 'allow_external_people': False}


class _Recorded:
    """The layer's own view, its reads' keys recorded."""

    def __init__(self, view: Any, seen: list[dict[str, Any]]) -> None:
        self._view, self._seen = view, seen

    def get_item(self, **kwargs: Any) -> Any:
        self._seen.append(dict(kwargs['Key']))
        return self._view.get_item(**kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._view, name)


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('voc-participants')


@pytest.fixture
def through_layer(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Every key the store and the intake read through a layer view of workspace A."""
    seen: list[dict[str, Any]] = []

    def recorded(raw: Any, workspace: WorkspaceScope | None) -> Any:
        view = ingest_tables.scoped_calls(raw, workspace)
        return _Recorded(view, seen) if workspace == A else view

    monkeypatch.setattr(participants_store, 'scoped_calls', recorded)
    monkeypatch.setattr(participants_intake, 'scoped_calls', recorded)
    return seen


def test_a_new_persons_check_reads_the_workspaces_settings_through_the_layer(table, through_layer):
    table.put_item(Item={**settings_key(workspace=A), **CLOSED})

    with pytest.raises(ValueError, match=REASON_EXTERNAL):
        upsert_person(table, OPEN, {'email': 'pat@elsewhere.test'}, origin='manual', created_by='sub-ada', workspace=A)
    assert settings_key(workspace=A) in through_layer


def test_an_intakes_check_reads_the_workspaces_settings_through_the_layer(table, through_layer):
    table.put_item(Item={**settings_key(workspace=A), **CLOSED})

    intake = collect_people(table, OPEN, {'people': [{'email': 'pat@elsewhere.test'}]}, created_by='sub-ada',
                            workspace=A, reader=False)
    assert [entry['reason'] for entry in intake.rejected] == [REASON_EXTERNAL]
    # the probe's pre-check refuses the address before upsert_person runs: the intake's own read, through the layer
    assert through_layer.count(settings_key(workspace=A)) == 1
