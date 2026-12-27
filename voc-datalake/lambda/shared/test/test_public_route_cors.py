"""shared/public_route_cors.py: a public route answers PUBLIC_ALLOWED_ORIGIN, any other path is left as resolved.
One case per test."""
import re

import pytest

from shared import public_route_cors

PUBLIC = re.compile(r'/forms/[^/]+/config')
RESOLVED = {
    'statusCode': 200,
    'headers': {'Content-Type': 'application/json'},
    'multiValueHeaders': {'Access-Control-Allow-Origin': ['https://app.example'], 'Vary': ['Origin'],
                          'Access-Control-Allow-Methods': ['GET,OPTIONS'], 'ETag': ['"1"']},
    'body': '{}',
}


def _event(path: str, origin: str | None = 'https://shop.example') -> dict:
    return {'path': path, 'headers': {} if origin is None else {'Origin': origin}}


@pytest.fixture(autouse=True)
def _public_origin(monkeypatch):
    monkeypatch.setenv(public_route_cors.PUBLIC_ORIGIN_ENV, '*')


def test_a_public_route_answers_the_wildcard_in_place_of_the_site_origin():
    answered = public_route_cors.apply(_event('/forms/f1/config'), RESOLVED, PUBLIC)
    assert answered['headers']['Access-Control-Allow-Origin'] == '*'
    assert 'Access-Control-Allow-Origin' not in answered['multiValueHeaders']


def test_the_other_headers_and_the_body_are_kept():
    answered = public_route_cors.apply(_event('/forms/f1/config'), RESOLVED, PUBLIC)
    assert answered['headers']['Content-Type'] == 'application/json'
    assert answered['multiValueHeaders']['ETag'] == ['"1"']
    assert answered['multiValueHeaders']['Access-Control-Allow-Methods'] == ['GET,OPTIONS']
    assert answered['body'] == '{}'


def test_the_wildcard_keeps_the_existing_vary_and_adds_nothing():
    answered = public_route_cors.apply(_event('/forms/f1/config'), RESOLVED, PUBLIC)
    assert answered['headers']['Vary'] == 'Origin'
    assert 'Vary' not in answered['multiValueHeaders']


def test_a_single_public_origin_echoes_it_with_vary_origin_once(monkeypatch):
    monkeypatch.setenv(public_route_cors.PUBLIC_ORIGIN_ENV, 'https://shop.example')
    answered = public_route_cors.apply(_event('/forms/f1/config'), RESOLVED, PUBLIC)
    assert answered['headers']['Access-Control-Allow-Origin'] == 'https://shop.example'
    assert answered['headers']['Vary'] == 'Origin'


def test_a_public_origin_the_request_does_not_match_answers_no_origin(monkeypatch):
    monkeypatch.setenv(public_route_cors.PUBLIC_ORIGIN_ENV, 'https://other.example')
    answered = public_route_cors.apply(_event('/forms/f1/config'), RESOLVED, PUBLIC)
    assert 'Access-Control-Allow-Origin' not in answered['headers']
    assert 'Access-Control-Allow-Origin' not in answered['multiValueHeaders']


def test_a_request_without_an_origin_gets_no_cors_origin():
    answered = public_route_cors.apply(_event('/forms/f1/config', origin=None), RESOLVED, PUBLIC)
    assert 'Access-Control-Allow-Origin' not in answered['headers']


@pytest.mark.parametrize('path', ['/forms', '/forms/f1', '/forms/f1/config/extra', '/x/forms/f1/config'])
def test_any_other_path_is_left_exactly_as_resolved(path):
    assert public_route_cors.apply(_event(path), RESOLVED, PUBLIC) is RESOLVED


def test_an_event_without_a_path_is_left_exactly_as_resolved():
    assert public_route_cors.apply({'headers': {'Origin': 'https://shop.example'}}, RESOLVED, PUBLIC) is RESOLVED


def test_unset_the_public_route_keeps_the_resolvers_answer(monkeypatch):
    monkeypatch.delenv(public_route_cors.PUBLIC_ORIGIN_ENV)
    assert public_route_cors.apply(_event('/forms/f1/config'), RESOLVED, PUBLIC) is RESOLVED
