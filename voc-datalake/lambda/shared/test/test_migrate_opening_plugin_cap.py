"""(7.610.00) M3's opening at the plugins route when the plugin run records pass their page cap (migration_wiring.py
``enabled_plugins``): that route's stop by its own name, ``plugin_page_cap_reached``, never "no plugins recorded", and
nothing after it run. On test_migrate_opening.py's steps, the read of default's plugins the cap's stop."""
from __future__ import annotations

from typing import Any

from shared.test.test_migrate_opening import (  # noqa: F401  (script: a fixture, taken by name)
    Steps,
    _opened,
    opening_script,
)


def test_plugin_records_past_their_page_cap_stop_the_plugins_route_by_their_own_name(script, monkeypatch):
    steps = Steps(script, monkeypatch)

    def past_the_cap(_default: str) -> list[str]:
        raise script.routes.RouteStopped('plugin_page_cap_reached')

    built = script.OpeningSteps
    monkeypatch.setattr(script, 'OpeningSteps', lambda **fields: built(**{**fields, 'plugins': past_the_cap}))

    try:
        answer = _opened(script, steps)
    except script.routes.RouteStopped as escaped:   # (the opening's answer, never the stop escaping it)
        answer: dict[str, Any] = {'escaped': escaped.reason}

    assert (answer.get('reason'), answer.get('stopped_at')) == ('plugin_page_cap_reached', 'plugins')
    run = [entry for entry in steps.log if not entry.startswith('renew:')]
    assert ('plugins' in run, 'review-links' in run) == (False, False)
