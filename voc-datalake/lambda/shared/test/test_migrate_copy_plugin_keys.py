"""``scripts/workspaces/migrate_copy.py``'s plugins step reads the shared secret's keys by every plugin this checkout
has (a plugin the deployment's ceiling no longer names keeps its own keys, never read as a shorter id's settings), the
script's ``--prefix`` names the deployment's parameters, the design-tool tokens' keys are the settings route's, and
the shared secret is never written. Stub stores, no AWS."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from shared.test.migrate_scripts import migrate_copy_script
from shared.test.repo_paths import repo_root

WS = 'ws_01JD3R9ZK6V7W9X2Y4A5B6C7D8'
READY = {'status': 'ready', 'checks': []}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _saves(script, *, ceiling: list[str], known: list[str], secret: dict[str, Any]) -> dict[str, dict[str, Any]]:
    saved: dict[str, dict[str, Any]] = {}
    store = script.Store(
        default_holder=lambda: WS,
        meta=lambda _ws: {'status': script.m1.MIGRATING, 'created_by': script.MIGRATION_ACTOR},
        first_item_time=lambda: None, operator=lambda: 'role/operator', take_lock=lambda _h: None,
        release_lock=lambda _h: None, create=lambda _at: WS, migration_key=lambda _ws, _create: b'k' * 32,
        ceiling=lambda: ceiling, known_plugins=lambda: known, shared_secret=lambda: dict(secret),
        save_plugin_values=lambda _ws, plugin, values: saved.__setitem__(plugin, dict(values)),
        enable_plugin=lambda _ws, _plugin: script.MIGRATION_PLUGIN_ENABLED)
    script.STEP_RUNS['plugins'](store, lambda: READY, apply=True, holder='migration-m2-key123', now=script.m1.utc_now)
    return saved


def test_a_plugin_that_left_the_ceiling_keeps_its_own_keys(script):
    """``acme_feed`` is in the checkout, not the ceiling: its ``acme_feed_token`` is never ``acme``'s ``feed_token``."""
    saved = _saves(script, ceiling=['acme'], known=['acme', 'acme_feed'],
                   secret={'acme_key': 'example-key', 'acme_feed_token': 'example-feed-token'})

    assert saved == {'acme': {'key': 'example-key'}}


def test_a_plugin_that_left_the_ceiling_gets_nothing_in_default(script):
    saved = _saves(script, ceiling=['acme'], known=['acme', 'acme_feed'], secret={'acme_feed_token': 'example'})

    assert saved == {}


def _manifest(folder: Path, plugin: str) -> None:
    (folder / plugin).mkdir()
    (folder / plugin / 'manifest.json').write_text(json.dumps({'id': plugin}), encoding='utf-8')


def test_the_checkouts_plugins_are_its_manifests_folders(script, tmp_path):
    for plugin in ('acme', 'acme_feed', '_template'):
        _manifest(tmp_path, plugin)
    (tmp_path / '_shared').mkdir()

    assert script.checkout_plugins(tmp_path) == ['acme', 'acme_feed']


def test_this_checkouts_plugins_are_read_by_default(script):
    """No argument: the script's own checkout (M1's ``PLUGINS_DIR``), the folder the store reads."""
    assert script.checkout_plugins() == script.checkout_plugins(repo_root() / 'plugins')
    assert {'app_reviews_ios', 'app_reviews_android', 'web_reviews'} <= set(script.checkout_plugins())


def test_the_boto3_store_reads_the_checkouts_plugins(script):
    """store_for wires ``known_plugins`` to the checkout (no AWS call: its readers are built lazily)."""
    tables = SimpleNamespace(Table=lambda name: name)
    aws = SimpleNamespace(resource=lambda _name: tables, client=lambda _name: None)
    deployment = script.m1.Deployment(resources=[], tables={'workspaces': 'voc-workspaces'},
                                      family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})

    assert script.store_for(aws, deployment).known_plugins() == script.checkout_plugins()


def test_a_checkout_with_no_plugins_folder_is_a_setup_error(script, tmp_path):
    with pytest.raises(script.m1.SetupError, match='no plugins folder'):
        script.checkout_plugins(tmp_path / 'missing')


@pytest.mark.parametrize(('prefix', 'expected'), [('', '/voc/ws'), ('b', '/b-voc/ws')])
def test_the_prefix_names_the_deployments_parameters(script, prefix, expected):
    assert script.parameter_prefix(prefix) == expected


def test_the_prefix_option_is_read(script):
    assert script.parse_args(['plugins', '--prefix', 'b']).prefix == 'b'


def test_the_design_tool_tokens_are_the_settings_routes(script):
    from shared.workspace_credentials import DESIGN_TOOLS_TOKENS

    assert tuple(DESIGN_TOOLS_TOKENS) == script.DESIGN_TOKEN_KEYS


def test_the_shared_secret_is_never_written(script):
    with pytest.raises(RuntimeError, match='never writes'):
        script._never_written(None, 'secret-id', {})
