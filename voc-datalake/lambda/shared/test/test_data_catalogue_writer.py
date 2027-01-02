"""shared/data_catalogue.py run as a script (``_write_doc``): it rewrites each dataset's table between its markers in
the doc and the dev mock's JSON, and refuses (1, nothing written) a doc that lost a dataset's markers."""
from __future__ import annotations

from pathlib import Path

import pytest

from shared import data_catalogue


def _paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, doc: str) -> tuple[Path, Path]:
    doc_path, mock_path = tmp_path / 'data-catalogue.md', tmp_path / 'mock.json'
    doc_path.write_text(doc, encoding='utf-8')
    monkeypatch.setattr(data_catalogue, 'DOC_PATH', doc_path)
    monkeypatch.setattr(data_catalogue, 'MOCK_PATH', mock_path)
    return doc_path, mock_path


def _marked(body: str) -> str:
    return ''.join(f'{data_catalogue.start_marker(name)}\n{body}\n{data_catalogue.end_marker(name)}\n\n'
                   for name in data_catalogue.DATASETS)


def test_every_datasets_table_and_the_mock_are_written_between_the_markers(tmp_path: Path,
                                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    doc_path, mock_path = _paths(tmp_path, monkeypatch, f'# Data catalogue\n\n{_marked("stale")}After.\n')
    assert data_catalogue._write_doc() == 0
    doc = doc_path.read_text(encoding='utf-8')
    assert 'stale' not in doc
    assert doc.startswith('# Data catalogue\n\n')
    assert doc.endswith('After.\n')
    for name in data_catalogue.DATASETS:
        assert f'{data_catalogue.start_marker(name)}\n{data_catalogue.render_markdown(name)}\n' in doc
    assert mock_path.read_text(encoding='utf-8') == data_catalogue.mock_json()
    assert data_catalogue._write_doc() == 0   # (a second run changes nothing)
    assert doc_path.read_text(encoding='utf-8') == doc


def test_a_doc_missing_a_datasets_markers_is_refused_and_nothing_is_written(tmp_path: Path,
                                                                           monkeypatch: pytest.MonkeyPatch,
                                                                           capsys: pytest.CaptureFixture[str]) -> None:
    first = next(iter(data_catalogue.DATASETS))
    doc = _marked('stale').replace(data_catalogue.end_marker(first), '')
    doc_path, mock_path = _paths(tmp_path, monkeypatch, doc)
    assert data_catalogue._write_doc() == 1
    assert f'the {first} catalogue markers were not found' in capsys.readouterr().err
    assert doc_path.read_text(encoding='utf-8') == doc
    assert not mock_path.exists()
