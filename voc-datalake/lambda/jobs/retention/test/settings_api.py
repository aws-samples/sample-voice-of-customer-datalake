"""The settings API module (api/settings_handler.py) as the API's tests import it: bare, so a process holds one copy.

``from api import settings_handler`` in a retention test made a second module object beside the bare
``settings_handler`` the API's tests import (lambda/api/test/conftest.py puts lambda/api on the path). Importing the
second copy bound the shared routers (the appearance, form drafts and form reports routes) again, to ITS tables; the
API's tests then patched the bare copy's tables and reached botocore instead (63 failures in one run; the limit named in
scripts/check_test_imports.py). lambda/api is appended to the path, as jobs/persona_generator/test/conftest.py does, so
nothing of lambda/ is shadowed when a retention test runs alone.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType

_API_DIR = str(Path(__file__).resolve().parents[3] / 'api')


def settings_handler() -> ModuleType:
    """The one ``settings_handler`` module of this process (imported on first use, as the tests did)."""
    if _API_DIR not in sys.path:
        sys.path.append(_API_DIR)
    return importlib.import_module('settings_handler')
