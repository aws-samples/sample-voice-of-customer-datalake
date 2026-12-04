"""S1c-c's remaining readers name their scope (docs/multi-workspace.md, 3h-S1c; precondition 2 of the migration into
``default``): Radar's and the categories' readers whose scope was a defaulted ``scope``, the wrappers that defaulted
``workspace`` and passed it on, and the Radar brand labels. Each takes ``workspace`` keyword-only with no default, so a
call that leaves it out fails at once instead of reading the deployment's rows. (The processor's Radar write path
takes its workspace with Radar's brand claims in a workspace, voc-mp-k's R1.)

The keyword guard (test_project_workspace_keyword.py) holds every caller to it, these modules being in ``GUARDED``;
this file pins the signatures themselves.
"""
from __future__ import annotations

import inspect
from typing import Any

import pytest

from shared import (
    api,
    feedback_category,
    radar_all,
    radar_brands,
    radar_exa_routes,
    radar_keys,
    radar_routing,
    radar_settings,
    scope_names,
)

READERS = [
    (radar_keys, 'radar_settings_key'), (radar_keys, 'scan_key'), (radar_keys, 'brand_state_key'),
    (radar_settings, 'load_settings'), (radar_brands, 'load_brand_list'), (api, 'get_raw_categories_config'),
    (api, 'get_configured_categories'), (feedback_category, 'categories_config'), (scope_names, 'hidden_names_for'),
    (radar_all, 'all_brands_view'), (radar_exa_routes, 'settings_view'),
]


@pytest.mark.parametrize(('module', 'name'), READERS, ids=[name for _, name in READERS])
def test_each_reader_takes_its_workspace_by_name_with_no_default(module: Any, name: str) -> None:
    parameter = inspect.signature(getattr(module, name)).parameters.get('workspace')
    assert parameter is not None, f'{name} takes no workspace'
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    assert parameter.default is inspect.Parameter.empty


def test_the_brand_labels_take_their_workspace_by_name_with_no_default() -> None:
    parameter = inspect.signature(radar_routing.BrandLabels.label).parameters['workspace']
    assert (parameter.kind, parameter.default) == (inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.empty)


def test_no_reader_keeps_a_defaulted_scope() -> None:
    for module, name in READERS:
        assert 'scope' not in inspect.signature(getattr(module, name)).parameters or name in {
            'hidden_names_for', 'all_brands_view'}, name   # (those two's ``scope`` is the category scope)
