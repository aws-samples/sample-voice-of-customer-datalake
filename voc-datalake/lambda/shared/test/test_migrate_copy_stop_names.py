"""scripts/workspaces/migrate_copy.py: a copy step's stop on an object it copied names it as the object walks do
(8.00.00 review, workspace-06): the object engine's own reason kept (``copy_unstamped``, a refusal's code), never the
generic one, and a subclass of an object stop named, never a KeyError past the report."""
from __future__ import annotations

from collections.abc import Iterator
from types import ModuleType

import pytest

from shared.test import test_migrate_copy_s3_prefixes as prefixes
from shared.test.migrate_scripts import loaded_script


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_copy', prefixes._SCRIPT, prefixes.MODULES)


def test_a_difference_the_copy_named_keeps_its_reason(script):
    stopped = script.objects.ObjectDiffers('raw', reason='copy_unstamped')
    assert script._stopped_fields(stopped) == script._object_stop(stopped) == {'reason': 'copy_unstamped',
                                                                                 'family': 'raw'}


def test_a_refusal_keeps_its_own_code_and_a_plain_one_reads_object_refused(script):
    assert script._stopped_fields(script.objects.ObjectRefused('raw', reason='object_head_not_wired'))['reason'] == (
        'object_head_not_wired')
    assert script._stopped_fields(script.objects.ObjectRefused('raw'))['reason'] == script.OBJECT_REFUSED


def test_a_subclass_of_an_object_stop_is_named_never_a_key_error(script):
    class Narrower(script.objects.ObjectChanged):
        pass

    assert script._stopped_fields(Narrower('raw')) == {'reason': script.OBJECT_CHANGED, 'family': 'raw'}


def test_the_family_stops_keep_their_names(script):
    assert script._stopped_fields(script.copier.FamilyDiffers('agents'))['reason'] == script.FAMILY_DIFFERS
