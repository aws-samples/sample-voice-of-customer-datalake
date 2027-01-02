"""CORS of a Lambda's PUBLIC routes, apart from its signed-in ones (8.00.00).

The feedback-form Lambda serves both: the widget's four public routes (``/feedback-forms/{form_id}/config``,
``/submit``, ``/events``, ``/iframe``), fetched from customers' own sites, which no stack can enumerate, and the
signed-in form routes the SPA calls. Its resolver (shared/api.py ``create_api_resolver``) answers with
``ALLOWED_ORIGIN``, the site's origin like every other API Lambda; :func:`apply` then answers a request on a public
route with ``PUBLIC_ALLOWED_ORIGIN`` instead (``*`` in the stack, lib/stacks/api-engagement-lambdas.ts). So a
signed-in route's answer never carries the wildcard, and a public route's never carries the site's origin.

The CORS headers are those Powertools builds (the same ``CORSConfig``), replacing the ones the resolver set (origin,
allowed and exposed headers, max age, credentials) in either API Gateway header shape, and keeping a preflight's
allowed methods; ``Vary: Origin`` is added only when the answer names one origin.
Unset, ``PUBLIC_ALLOWED_ORIGIN`` changes nothing: the public routes then answer as the signed-in ones (fails closed).
A prototype pin form's ``Origin: null`` answer (shared/null_origin_cors.py) is applied after this one.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Any, Final

from shared.api import create_cors_config
from shared.null_origin_cors import request_origin, response_vary, vary_with_origin

#: The origin the public routes answer (``*``: every embed's site).
PUBLIC_ORIGIN_ENV: Final = 'PUBLIC_ALLOWED_ORIGIN'
#: The headers ``CORSConfig.to_dict`` sets, which the public answer states again (lower case), and ``Vary``. A
#: preflight's ``Access-Control-Allow-Methods`` (the resolver's route list) is kept.
_RESTATED: Final = frozenset({'access-control-allow-origin', 'access-control-allow-headers',
                              'access-control-expose-headers', 'access-control-max-age',
                              'access-control-allow-credentials', 'vary'})


def _without_restated(headers: Mapping[Any, Any]) -> dict[Any, Any]:
    """``headers`` without the ones the public answer states again."""
    return {k: v for k, v in headers.items() if not (isinstance(k, str) and k.lower() in _RESTATED)}


def apply(event: Mapping[str, Any], response: dict, public_path: re.Pattern[str]) -> dict:
    """``response`` with the public origin's CORS when ``event``'s path is a public route (``public_path`` matches it
    whole), else unchanged."""
    origin = os.environ.get(PUBLIC_ORIGIN_ENV, '')
    path = event.get('path')
    if not origin or not isinstance(path, str) or public_path.fullmatch(path) is None:
        return response
    cors = create_cors_config(origin)
    # A request with no Origin gets no CORS headers, as Powertools answers it (``ResponseBuilder._add_cors``).
    requested = request_origin(event)
    allowed = cors.allowed_origin(requested) if requested else None
    headers = cors.to_dict(allowed) if allowed else {}
    vary = response_vary(response)
    if headers.pop('Vary', None) is not None:
        vary = [vary_with_origin(vary)]
    answered = dict(response)
    answered['headers'] = {
        **_without_restated(response.get('headers') or {}),
        **headers,
        **({'Vary': ', '.join(vary)} if vary else {}),
    }
    if 'multiValueHeaders' in response:
        answered['multiValueHeaders'] = _without_restated(response.get('multiValueHeaders') or {})
    return answered
