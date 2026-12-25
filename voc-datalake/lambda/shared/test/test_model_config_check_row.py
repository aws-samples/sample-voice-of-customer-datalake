"""``check_row_verdicts``: the model check's verdicts read from its own row alone, for a caller granted only that row
(an engineering run's start): one read, of ``SETTINGS#model_check`` / ``current``, none of the picks' rows; this
release's row its verdicts, another release's none; nothing read with enforcement off or no table."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from shared import model_config, model_pick

THIS_RELEASE = '7.624.0'  # (the release the test runs as: APP_VERSION)


@dataclass
class Table:
    """The aggregates table as the reader sees it: the check's row ``row``; every key read, in order."""
    row: object = None
    keys: list[dict[str, Any]] = field(default_factory=list)


@pytest.fixture
def table(monkeypatch: pytest.MonkeyPatch) -> Table:
    seen = Table()
    monkeypatch.setenv('AGGREGATES_TABLE', 'voc-aggregates-x')
    monkeypatch.setenv('APP_VERSION', THIS_RELEASE)
    monkeypatch.delenv('MODEL_CHECK_ENFORCE', raising=False)

    def read_row(_table_name: str, key: dict[str, Any]) -> tuple[object, bool]:
        seen.keys.append(dict(key))
        return seen.row, True

    monkeypatch.setattr(model_config, '_read_row', read_row)
    return seen


def test_it_reads_the_checks_row_alone_and_answers_its_verdicts(table: Table):
    table.row = {'release': THIS_RELEASE, 'models': {'m-1': {'status': 'no_access'}, 'm-2': {'status': 'available'}}}
    assert (model_config.check_row_verdicts(), table.keys) == ({'m-1': False, 'm-2': True}, [dict(model_pick.CHECK_KEY)])


def test_another_releases_row_is_no_check_yet(table: Table):
    table.row = {'release': '7.623.0', 'models': {'m-1': {'status': 'no_access'}}}
    assert model_config.check_row_verdicts() is None


@pytest.mark.parametrize(('name', 'value'), [('MODEL_CHECK_ENFORCE', 'false'), ('AGGREGATES_TABLE', '')])
def test_nothing_is_read_with_enforcement_off_or_no_table(table: Table, monkeypatch: pytest.MonkeyPatch, name: str,
                                                          value: str):
    monkeypatch.setenv(name, value)
    assert (model_config.check_row_verdicts(), table.keys) == (None, [])
