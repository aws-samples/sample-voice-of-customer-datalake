"""The one pin every handler suite puts on its Powertools instrumentation.

Each `@tracer.capture_method` leaves the route as the tracer's wrapper, with the
real function behind `__wrapped__`; a dropped decorator is a function defined in
the handler's own file with no `__wrapped__` at all. The check is the same for
every handler, so it is written once here and each mutation suite only names
its routes.
"""
from __future__ import annotations

import importlib
import os
from collections.abc import Callable
from types import ModuleType
from typing import Any
from unittest.mock import patch

TRACER_SOURCE = os.path.join('tracing', 'tracer.py')


def assert_tracer_wrapped(module: ModuleType, name: str) -> None:
    """Fail unless ``module.<name>`` is Powertools' tracer wrapper around a function of that exact
    qualname: the wrapper's code lives in `tracing/tracer.py` and `__wrapped__` is the route."""
    func: Callable = getattr(module, name)
    filename = func.__code__.co_filename
    if not filename.endswith(TRACER_SOURCE):
        raise AssertionError(f'{module.__name__}.{name} is not the tracer wrapper: defined in {filename}')
    wrapped = vars(func).get('__wrapped__')
    if wrapped is None:
        raise AssertionError(f'{module.__name__}.{name} carries no __wrapped__')
    if wrapped.__qualname__ != name:
        raise AssertionError(f'{module.__name__}.{name} wraps {wrapped.__qualname__!r}, not {name!r}')


def assert_handler_wrapped(module: ModuleType) -> None:
    """Fail unless ``module.lambda_handler`` still carries its decorator (`api_handler`): the
    wrapper leaves the real `lambda_handler` behind ``__wrapped__``."""
    wrapped = vars(module.lambda_handler).get('__wrapped__')
    if wrapped is None or wrapped.__qualname__ != 'lambda_handler':
        raise AssertionError(f'{module.__name__}.lambda_handler is not wrapped by its decorator')


def assert_reload_registers_the_handler_with_the_tracer(handler: ModuleType, tracer: Any) -> None:
    """Re-importing ``handler`` hands ``lambda_handler`` to ``tracer.capture_lambda_handler`` exactly once,
    and the tracer's result sits directly under the logger (outermost) on the exported handler.
    ``handler`` is re-imported once more afterwards, unpatched."""
    try:
        with patch.object(tracer, 'capture_lambda_handler', side_effect=lambda f: f) as capture:
            importlib.reload(handler)
        (wrapped,), _ = capture.call_args
        if capture.call_count != 1 or wrapped.__name__ != 'lambda_handler':
            raise AssertionError(f'capture_lambda_handler got {capture.call_args_list}')
        # The tracer sits between the logger (outermost) and the metrics flush.
        if vars(handler.lambda_handler)['__wrapped__'] is not wrapped:
            raise AssertionError('the tracer is not directly under the logger')
    finally:
        importlib.reload(handler)



# The four Powertools/cost decorators, outermost first, each named by the tail of the file that
# defines it. A handler that writes them by hand (the plugin ingestors, the global MCP handler) wears
# exactly these.
_POWERTOOLS_WRAPPERS = (
    os.path.join('logging', 'logger.py'),
    TRACER_SOURCE,
    os.path.join('metrics', 'provider', 'base.py'),
    os.path.join('shared', 'invocation_cost.py'),
)
HAND_WRITTEN_HANDLER_LAYERS = (*_POWERTOOLS_WRAPPERS, 'lambda_handler')
# `shared.invocation_cost.instrumented_handler` and `shared.api.api_handler` add the model profile
# scope innermost (shared/model_profile.py, an e2e user's models).
_MODEL_PROFILE_WRAPPER = os.path.join('shared', 'model_profile.py')
INSTRUMENTED_HANDLER_LAYERS = (*_POWERTOOLS_WRAPPERS, _MODEL_PROFILE_WRAPPER, 'lambda_handler')
# An API entry point adds `shared.e2e_tag.with_test_run_tag` outermost (`test_run` on e2e traffic); so does the plan
# conductor (agents/conductor/handler.py: reset per invocation, then set from an e2e plan's META).
_E2E_TAG_WRAPPER = os.path.join('shared', 'e2e_tag.py')
API_HANDLER_LAYERS = (_E2E_TAG_WRAPPER, *INSTRUMENTED_HANDLER_LAYERS)
HAND_WRITTEN_API_HANDLER_LAYERS = (_E2E_TAG_WRAPPER, *HAND_WRITTEN_HANDLER_LAYERS)
_KNOWN_WRAPPERS = (_E2E_TAG_WRAPPER, *_POWERTOOLS_WRAPPERS, _MODEL_PROFILE_WRAPPER)


def handler_layers(function: Callable) -> tuple[str, ...]:
    """A decorated handler's ``__wrapped__`` chain: each wrapper as the known file tail that defines it
    (or its full path when unknown), then the innermost function's qualified name."""
    names: list[str] = []
    current = function
    while '__wrapped__' in vars(current):
        filename = current.__code__.co_filename
        names.append(next((tail for tail in _KNOWN_WRAPPERS if filename.endswith(tail)), filename))
        current = vars(current)['__wrapped__']
    names.append(current.__qualname__)
    return tuple(names)
