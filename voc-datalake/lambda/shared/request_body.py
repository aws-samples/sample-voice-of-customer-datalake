"""Reading a request body as a JSON object, the same way in every API handler.

`json_body` alone is two unhandled failures: unparseable JSON raises
`JSONDecodeError`, and a body that parses to a LIST or a string passes an
`or {}` guard truthy and then dies on `.get`. Neither has a registered handler,
so both surface as a bare 500 — a malformed REQUEST reported as a server fault,
counted as an error, with nothing the page can say about it.

The `or {}` idiom is wrong in a THIRD way, and it is the quietest: `or`
collapses every falsy value, so `[]`, `false`, `0` and `""` arrive at any later
isinstance check already disguised as an empty object and are accepted as "no
body". On a route that starts a billed job from the body, that is an unvalidated
entry rather than a 500. Hence `is None`, not `or`: only a genuinely absent body
(no body, or a literal JSON `null`) defaults.

A zero-length body (`Content-Length: 0`) also defaults, though by a route outside
this helper: powertools' `json_body` returns None for a falsy `decoded_body`
without parsing it, so `''` reaches the `is None` branch rather than the refusal.
Same answer as an absent body, which is the intended one.

Lives in `shared/` because the API handlers are packaged as separate Lambda
bundles that cannot import each other; `shared/` ships with every one of them.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, Final, Protocol, TypeGuard

from shared.exceptions import ValidationError

#: A yes/no query parameter's accepted spellings and what each means.
FLAG_VALUES: Final = {'true': True, '1': True, 'false': False, '0': False}


def capped_list(value: object, field: str, cap: int, of: str) -> list[Any]:
    """``value`` as a list of at most ``cap`` entries (absent or null: ``[]``), checked before any entry is read; a
    ValidationError naming ``field`` (a list ``of`` its kind of entry, and the type of a value that is no list, never
    the value) otherwise."""
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValidationError(f'{field} must be a list of {of}, got {type(value).__name__}')
    if len(value) > cap:
        raise ValidationError(f'{field} must hold at most {cap} entries')
    return value


def query_flag(params: Mapping[str, Any] | None, name: str) -> bool:
    """The yes/no query parameter ``name``: absent = False; true/false or 1/0 (any case); anything else is a 400."""
    raw = (params or {}).get(name)
    if raw is None:
        return False
    value = FLAG_VALUES.get(str(raw).strip().lower())
    if value is None:
        raise ValidationError(f'{name} must be true or false')
    return value


class _JsonBodyEvent(Protocol):
    @property
    def json_body(self) -> Any: ...


class CurrentEventSource(Protocol):
    """What the helper reads: a Powertools resolver satisfies it, and so does any
    test double exposing a ``current_event`` with a ``json_body``."""

    @property
    def current_event(self) -> _JsonBodyEvent: ...


def json_body_value(app: CurrentEventSource) -> object:
    """The current request's body as whatever JSON value it parses to (None when
    absent), or a ValidationError when it does not parse at all.

    The parse half of `json_object_body`, for a route whose own code already
    refuses a non-object body with a message (and an absent-body answer) of its
    own that callers rely on: it keeps that check and its wording, and only the
    unparseable case — the one that used to escape as a 500 — is answered here.
    Every other route wants `json_object_body`.
    """
    try:
        return app.current_event.json_body
    except ValueError as e:
        # json.JSONDecodeError is a ValueError; a body that is not JSON at all is
        # the caller's mistake, not this service's.
        raise ValidationError('the request body must be JSON') from e


def json_object_body(app: CurrentEventSource) -> dict:
    """The current request's body as a JSON object, or a ValidationError.

    ``app`` is the handler's Powertools resolver; its ``current_event`` is read
    at call time so the helper can sit at module scope in a shared package.
    """
    body = json_body_value(app)
    if body is None:
        return {}
    if not isinstance(body, dict):
        raise ValidationError('the request body must be a JSON object')
    return body


def validated_text(value: object, field: str, limit: int, *, required: bool = False) -> str:
    """A body field as stripped text of at most ``limit`` characters, or a 400 naming ``field``.

    None reads as empty (so a missing required field is "is required", not "must be a string").
    """
    text = '' if value is None else value
    if not isinstance(text, str):
        raise ValidationError(f'{field} must be a string')
    text = text.strip()
    if required and not text:
        raise ValidationError(f'{field} is required')
    if len(text) > limit:
        raise ValidationError(f'{field} must be at most {limit} characters')
    return text


def reject_unknown_fields(body: Mapping[str, Any], allowed: Iterable[str]) -> None:
    """400 ``Unknown field(s): a, b`` (sorted) when ``body`` names a field outside ``allowed``."""
    unknown = set(body) - set(allowed)
    if unknown:
        raise ValidationError(f"Unknown field(s): {', '.join(sorted(unknown))}")


def require_known_change(body: Mapping[str, Any], fields: Iterable[str]) -> None:
    """A partial-update body: only ``fields``, and at least one of them (400 listing them in order)."""
    names = list(fields)
    reject_unknown_fields(body, names)
    if not any(name in body for name in names):
        raise ValidationError(f"Give at least one of: {', '.join(names)}")



def optional_field[T](body: Mapping[str, Any], field: str, fits: Callable[[object], TypeGuard[T]],
                      refusal: Callable[[], Exception]) -> T | None:
    """``body[field]`` when ``fits`` accepts it, None when it is absent or null, else ``refusal()`` is raised."""
    value = body.get(field)
    if value is None:
        return None
    if not fits(value):
        raise refusal()
    return value


def enabled_change(body: Mapping[str, Any]) -> dict[str, Any]:
    """A settings PUT's ``enabled`` change (``{}`` when the body names none); 400 unless it is true or false."""
    if 'enabled' not in body:
        return {}
    if not isinstance(body['enabled'], bool):
        raise ValidationError('enabled must be true or false')
    return {'enabled': body['enabled']}
