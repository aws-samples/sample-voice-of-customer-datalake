"""The form Lambda's two origins (8.00.00, shared/public_route_cors.py): the widget's four public routes answer
``PUBLIC_ALLOWED_ORIGIN`` ('*' in the stack), every signed-in form route answers ``ALLOWED_ORIGIN``, the site's origin.

Before 8.00.00 the Lambda's one origin was '*', so the signed-in routes answered any site too. Driven through the
handler with a preflight (Powertools answers it without a table), one case per test.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
from types import ModuleType

import pytest
from module_reload_fixtures import reload_cycle

import feedback_form_handler as h

SITE = 'https://app.example'
CUSTOMER = 'https://shop.example'
FORM_ID = 'ff_0123456789abcdef'


@pytest.fixture
def reload_with_env(monkeypatch) -> Iterator[Callable[..., ModuleType]]:
    yield from reload_cycle(monkeypatch, h)


@pytest.fixture
def handler(reload_with_env) -> ModuleType:
    """The handler with the stack's two origins: the site's for the resolver, '*' for the public routes."""
    return reload_with_env(ALLOWED_ORIGIN=SITE, PUBLIC_ALLOWED_ORIGIN='*')


def _allow_origin(module: ModuleType, api_gateway_event, lambda_context, path: str, origin: str) -> list[str] | None:
    """The answer's Access-Control-Allow-Origin values, from either header shape (None when it names none)."""
    event = api_gateway_event(method='OPTIONS', path=path, headers={'Origin': origin})
    response = module.lambda_handler(event, lambda_context)
    single = (response.get('headers') or {}).get('Access-Control-Allow-Origin')
    multi = (response.get('multiValueHeaders') or {}).get('Access-Control-Allow-Origin')
    return multi or ([single] if single is not None else None)


@pytest.mark.parametrize('route', ['config', 'submit', 'events', 'iframe'])
def test_a_public_widget_route_answers_a_customer_site_with_the_wildcard(handler, api_gateway_event, lambda_context,
                                                                          route):
    path = f'/feedback-forms/{FORM_ID}/{route}'
    assert _allow_origin(handler, api_gateway_event, lambda_context, path, CUSTOMER) == ['*']


@pytest.mark.parametrize('path', ['/feedback-forms', f'/feedback-forms/{FORM_ID}', f'/feedback-forms/{FORM_ID}/stats',
                                  f'/feedback-forms/{FORM_ID}/submissions', f'/feedback-forms/{FORM_ID}/results'])
def test_a_signed_in_form_route_never_answers_a_customer_site(handler, api_gateway_event, lambda_context, path):
    assert _allow_origin(handler, api_gateway_event, lambda_context, path, CUSTOMER) is None


def test_a_signed_in_form_route_answers_the_site_with_its_own_origin(handler, api_gateway_event, lambda_context):
    assert _allow_origin(handler, api_gateway_event, lambda_context, '/feedback-forms', SITE) == [SITE]


def test_a_route_that_only_ends_like_a_public_one_keeps_the_site_origin(handler, api_gateway_event, lambda_context):
    path = f'/feedback-forms/{FORM_ID}/config/extra'
    assert _allow_origin(handler, api_gateway_event, lambda_context, path, CUSTOMER) is None
