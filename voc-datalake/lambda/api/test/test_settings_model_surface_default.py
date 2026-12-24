"""``GET /settings/model`` names each surface's built-in default (``built_in_default``, shared/model_config.py
``surface_default``) apart from ``default_id``: since the model check, ``default_id`` is what Automatic runs (a pin,
walked by the check), so the AI models page groups "Recommended" by the built-in default, the model tuned for the
surface, and a pin is not listed as Recommended."""
from __future__ import annotations

import test_settings_model_pickers as pickers
from test_settings_model_pickers import MEMBER, OPUS55, _check, _rows, _surface

from shared.model_config import surface_default

# (the pickers' fixtures, by their names: the table, the route and the clock, autouse, which also leaves the next test
# a cold container: no verdict read here answers it)
route = pickers.route
table = pickers.table
_clock = pickers._clock


def test_a_pinned_surface_names_its_built_in_default_apart_from_what_automatic_runs(route, table):
    _rows(table, picks={'model_id': OPUS55}, check=_check())
    _, payload = route('GET', '/settings/model')
    enrichment = _surface(payload, 'enrichment')
    assert (enrichment['default_id'], enrichment.get('built_in_default'), surface_default('enrichment') == OPUS55) == (
        OPUS55, surface_default('enrichment'), False)


def test_a_surface_on_the_deployments_pinned_default_names_its_built_in_default(route, table):
    _rows(table, check=_check(), default=OPUS55)
    _, payload = route('GET', '/settings/model')
    enrichment = _surface(payload, 'enrichment')
    assert (enrichment['default_id'], enrichment.get('built_in_default')) == (OPUS55, surface_default('enrichment'))


def test_a_surface_whose_tuned_default_fails_the_check_still_names_it_while_automatic_falls(route, table):
    tuned = surface_default('enrichment')
    _rows(table, check=_check(**{tuned: 'no_quota'}))
    _, payload = route('GET', '/settings/model')
    enrichment = _surface(payload, 'enrichment')
    assert (enrichment['default_id'] != tuned, enrichment.get('built_in_default')) == (True, tuned)


def test_every_surface_names_its_built_in_default_to_any_reader(route, table):
    _rows(table, check=_check())
    _, payload = route('GET', '/settings/model', claims=MEMBER)
    assert {s['key']: s.get('built_in_default') for s in payload['surfaces']} == {
        s['key']: surface_default(s['key']) for s in payload['surfaces']}
