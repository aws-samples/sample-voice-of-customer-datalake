"""(7.610.00) ``run --apply`` when the plugin run records pass their page cap (migration_wiring.py
``enabled_plugins``): refused by that cap's own name, ``plugin_page_cap_reached``, before any lock, never "no plugins
recorded". On test_migrate_cutover_apply.py's world."""
from __future__ import annotations

from typing import Any

from shared.test import test_migrate_cutover_apply as apply_tests
from shared.test.test_migrate_cutover_apply import DEFAULT, World

script = apply_tests.script   # (the fixture, by its name)


def test_plugin_records_past_their_page_cap_refuse_by_their_own_name_and_run_nothing(script, monkeypatch):
    world = World(script, monkeypatch)

    def past_the_cap(_aggregates: Any, ws: str) -> list[str]:
        world.log.append(('plugins', ws))
        raise world.wiring.routes.RouteStopped('plugin_page_cap_reached')

    monkeypatch.setattr(world.wiring, 'enabled_plugins', past_the_cap)

    try:
        answer = world.run(script, 'run')
    except world.wiring.routes.RouteStopped as escaped:   # (an answer, never the stop escaping the run)
        answer = {'escaped': escaped.reason}

    assert (answer.get('status'), answer.get('reason'), answer.get('workspace_id')) == (
        'refused', 'plugin_page_cap_reached', DEFAULT)
    assert world.log == [('plugins', DEFAULT)]
