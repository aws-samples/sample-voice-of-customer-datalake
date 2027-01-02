"""(7.615.00, slice D2b) Reading ``kiro-cli chat --list-models --format json`` (the Mac VoC's point 5, voc-lead's
21:45 and 21:51): the shape is unverified until a key's first listing on a deployment, so the reader takes only the
plain shapes a model list has (an array of names, or of objects naming each by ``name``, ``id``, ``model_id`` or
``modelId``, at the top or under ``models``), and anything else, a non-zero exit, a timeout or JSON that does not
parse is unread, said by its kind and never guessed at: the roles stay native."""
from __future__ import annotations

import json
import stat
import sys
from pathlib import Path

import pytest

from engineering.runtime.harness.kiro_listing import list_models, read_listing
from engineering.runtime.harness.kiro_pin import KIRO_CLI_VERSION
from engineering.runtime.harness.kiro_printed import Listing

FAKE = Path(__file__).with_name('fake_kiro.py')
#: A stand-in key: plain words, so no secret scanner reads it as one, and still a canary none of the output holds.
KEY = 'kiro-canary-quartz-meadow-lantern'


@pytest.mark.parametrize('output', [
    ['claude-opus-5.5', 'claude-sonnet-5.5'],
    [{'name': 'claude-opus-5.5'}, {'name': 'claude-sonnet-5.5', 'credits': 1.3}],
    [{'id': 'claude-opus-5.5'}, {'model_id': 'claude-sonnet-5.5'}],
    {'models': [{'modelId': 'claude-opus-5.5'}, 'claude-sonnet-5.5']},
], ids=['names', 'objects-by-name', 'objects-by-id', 'under-models'])
def test_a_list_of_models_in_a_plain_shape_is_read_in_order(output: object):
    assert read_listing(0, json.dumps(output)) == Listing(models=('claude-opus-5.5', 'claude-sonnet-5.5'), unread='')


@pytest.mark.parametrize(('exit_code', 'output', 'unread'), [
    (1, '[]', 'kiro-cli exited 1'),
    (0, 'not json', 'not JSON'),
    (0, '{"models": "claude-opus-5.5"}', 'not a list of models'),
    (0, '[{"label": "Claude Opus"}]', 'a model with no name'),
    (0, '[7]', 'a model with no name'),
    (0, '[]', 'no model listed'),
    (0, '', 'not JSON'),
], ids=['exit', 'text', 'models-not-a-list', 'unnamed-object', 'number', 'empty', 'nothing'])
def test_anything_else_is_unread_by_its_kind_and_lists_nothing(exit_code: int, output: str, unread: str):
    assert read_listing(exit_code, output) == Listing(models=(), unread=unread)


def test_a_name_off_kiros_shape_is_unread_never_kept():
    """Names reach the agents table and the Registry: only Kiro-shaped ones (kiro_pin's spelling) are kept."""
    assert read_listing(0, json.dumps(['claude-opus-5.5', 'x' * 200])) == Listing(models=(), unread='a name off its shape')


def test_a_model_listed_twice_is_kept_once_in_its_first_place():
    assert read_listing(0, json.dumps(['b-1', 'a-1', 'b-1'])).models == ('b-1', 'a-1')



def _fake(tmp_path: Path, scenario: dict) -> str:
    """The fake kiro-cli at an absolute path, as the image's /usr/local/bin/kiro-cli."""
    (tmp_path / 'scenario.json').write_text(json.dumps(scenario))
    binary = tmp_path / 'kiro-cli'
    binary.write_text(f'#!/bin/sh\nexec "{sys.executable}" -I "{FAKE}" "{tmp_path / "scenario.json"}" "$@"\n')
    binary.chmod(binary.stat().st_mode | stat.S_IEXEC)
    return str(binary)


def _listed(tmp_path: Path, scenario: dict, version: str = KIRO_CLI_VERSION) -> Listing:
    return list_models(binary=_fake(tmp_path, {'listing_key': KEY, **scenario}), version=version,
                       home=str(tmp_path / 'home'), harness_env={}, key=lambda: KEY)


def test_the_listing_runs_with_the_key_in_its_environment_only_and_is_read(tmp_path: Path):
    """The fake exits 4 unless KIRO_API_KEY is the key: the key reaches kiro-cli's environment, never its argv."""
    assert _listed(tmp_path, {'listing': json.dumps(['claude-opus-5.5'])}) == Listing(('claude-opus-5.5',), '')


def test_a_listing_that_fails_is_unread_by_its_exit(tmp_path: Path):
    assert _listed(tmp_path, {'listing': '{}', 'listing_exit': 3}) == Listing((), 'kiro-cli exited 3')


def test_a_cli_that_is_not_the_pin_lists_nothing(tmp_path: Path):
    assert _listed(tmp_path, {'version': '3.5.0'}) == Listing((), 'not the pinned kiro-cli 3.12.0')


def test_a_key_that_cannot_be_read_lists_nothing_naming_no_value(tmp_path: Path):
    def refused() -> str:
        raise RuntimeError('the Kiro key could not be read: AccessDenied')

    listed = list_models(binary=_fake(tmp_path, {}), version=KIRO_CLI_VERSION, home=str(tmp_path / 'home'),
                         harness_env={}, key=refused)
    assert listed == Listing((), 'the key could not be read')



def test_the_harness_command_prints_one_line_the_runtime_reads_and_never_the_key(tmp_path: Path, monkeypatch, capsys):
    """``harness.py kiro-models``: its one stdout line is the listing (its models, why unread), the key
    read through the role session's reader (``ssm_key``) and in no output."""
    from engineering.runtime.harness import main as harness_main
    asked: list[str] = []

    def reader(parameter: str, region: str) -> object:
        asked.append(f'{parameter} in {region}')
        return lambda: KEY

    monkeypatch.setattr(harness_main, 'ssm_key', reader)
    binary = _fake(tmp_path, {'listing_key': KEY, 'listing': json.dumps(['claude-opus-5.5', 'claude-haiku-5.5'])})
    code = harness_main.main(['kiro-models', '--kiro-binary', binary, '--kiro-version', KIRO_CLI_VERSION,
                              '--kiro-key-parameter', '/voc/engineering-kiro/api-key'],
                             env={'HOME': str(tmp_path / 'home'), 'AWS_REGION': 'us-east-1'})
    printed = capsys.readouterr()
    assert (code, json.loads(printed.out), asked, KEY[:-4] in printed.out + printed.err) == (
        0, {'models': ['claude-opus-5.5', 'claude-haiku-5.5'], 'unread': ''},
        ['/voc/engineering-kiro/api-key in us-east-1'], False)
