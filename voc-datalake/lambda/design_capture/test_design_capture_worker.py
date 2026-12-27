"""voc-design-capture with a fake CDP connection: no AWS, no websocket, no model.

Pins the SSRF re-check after navigation, the ONE evaluate + ONE screenshot, block detection, the
fenced vision call and the outcome written on the reference row (moto). With a bucket, the logo candidates
are listed, the pick is made (``pick_logo`` injected; None = the rules) and the picked logo read in the session.
"""
import base64
import importlib.util
import json
import struct
import zlib
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from unittest.mock import MagicMock, patch

import boto3
import capture_handler
import capture_worker as cw
import page_logo
import page_shots
import page_styles as ps
import pytest
from logo_isolate import ISOLATE_JS, undo_expression
from logo_pick import ModelAnswer
from logo_render import TRIM_JS
from moto import mock_aws
from page_inline_logo import INLINE_SVG_JS
from page_logo_candidates import candidates_expression, clear_marks_expression, mark_expression
from test_logo_pick import PICK_MODEL

from shared import design_logo, design_references, job_notices, tables, usage_meter
from shared.company_context import DESIGN_SYSTEM_PK, get_reference
from shared.model_pick import NO_MODEL, NoModelAvailable
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceStatusCheck

REF_ID = 'ref_0123456789ab'
JPEG = b'\xff\xd8\xff' + b'1' * 64
PAGE_URL = 'https://kirocrew.dev/'
TOUCH_URL = 'https://kirocrew.dev/apple-touch-icon.png'
#: The page's ``<head>`` touch icon only: no on-screen candidate (the rules then take the touch icon).
HEAD_ONLY: dict = {'url': PAGE_URL, 'candidates': [], 'head': [{'kind': 'touch-icon', 'url': TOUCH_URL,
                                                                 'sizes': '180x180'}]}
#: ISOLATE_JS's answer for a header logo box on the first screen.
ISOLATED_BOX = {'x': 24, 'y': 16, 'width': 166, 'height': 52, 'vw': 1366, 'vh': 900, 'origin': 'https://kirocrew.dev',
                'backdrop': None}


def candidate(n: int = 1, kind: str = 'img', url: str | None = 'https://kirocrew.dev/brand/logo.png', **overrides) -> dict:
    """One CANDIDATES_JS entry: by default a header logo linking home (the rules take it)."""
    return {'n': n, 'kind': kind, 'url': url, 'box': {'x': 24, 'y': 16, 'w': 166, 'h': 52}, 'label': 'KiroCrew',
            'link_label': '', 'in_header': True, 'home_link': True, 'in_consent': False, 'classes': 'site-logo',
            'text': '', **overrides}


def page_candidates(*candidates: dict, head: list[dict] | None = None) -> dict:
    """CANDIDATES_JS's answer listing ``candidates`` (numbered as given) and ``head`` icons."""
    return {'url': PAGE_URL, 'candidates': list(candidates), 'head': head or []}


def trim_answer(png: bytes, *, backdrop: dict | None = None) -> dict:
    """TRIM_JS's answer for a trimmed ``png`` (``backdrop``: the {r, g, b} a light logo was drawn on)."""
    return {'data': base64.b64encode(png).decode(), 'backdrop': backdrop}


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))


def png_of_rows(width: int, height: int, rows: list[bytes]) -> bytes:
    """A real 8-bit RGBA PNG from its filtered scanlines (each: filter byte + RGBA pixels)."""
    header = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', header) + _chunk(b'IDAT', zlib.compress(b''.join(rows)))
            + _chunk(b'IEND', b''))


def png_bytes(width: int, height: int, pixel: bytes = b'\x7c\x3a\xed\xff') -> bytes:
    """A real 8-bit RGBA PNG of one colour (``pixel`` = RGBA)."""
    return png_of_rows(width, height, [b'\x00' + pixel * width] * height)


#: A trimmed logo PNG the checks accept.
TRIMMED_PNG = png_bytes(166, 52)
BLOCKS_PATH = Path(__file__).resolve().parents[2] / 'plugins' / 'web_reviews' / 'ingestor' / 'block_detection.py'


def _block_detection():
    spec = importlib.util.spec_from_file_location('design_capture_block_detection', BLOCKS_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BLOCKS = _block_detection()


def _styles(**overrides) -> str:
    page = {
        'url': 'https://kirocrew.dev/', 'title': 'KiroCrew', 'status': 200, 'text': 'Crew of agents. ' * 300,
        'html': '<html></html>',
        'vars': {'--color-primary': '#7c3aed', '--font-sans': '"Space Grotesk", sans-serif', '--radius-md': '8px'},
        'elements': [{'tag': 'h1', 'font': '"Space Grotesk"', 'size': '48px'}],
        'colors': [{'value': 'rgb(124, 58, 237)', 'count': 40}], 'lengths': [], 'fonts': [],
        **overrides,
    }
    return json.dumps(page)


@dataclass
class LogoAnswers:
    """What the page tab answers for the logo: the candidates (``HEAD_ONLY`` by default), ISOLATE_JS (the element
    is gone by default, so the picked element's own file is read), TRIM_JS (in a fresh tab) and INLINE_SVG_JS."""
    candidates: object = field(default_factory=lambda: HEAD_ONLY)
    isolate: object = field(default_factory=lambda: {'error': 'gone'})
    trim: object = None
    inline: object = None


class FakeCdp:
    """Answers the commands a capture sends; records them.

    The first ``Target.createTarget`` is the page tab (session ``s1``), a second one the logo render tab
    (``s2``): its ``Runtime.callFunctionOn`` answers ``render_answer`` (``logo.trim`` for TRIM_JS) and its
    screenshot is ``logo_png``.
    """

    def __init__(self, styles: str, final_url: str = 'https://kirocrew.dev/', navigate: dict | None = None,
                 render_answer: object = None, logo_png: bytes = b'', regions: list[dict] | None = None,
                 logo: LogoAnswers | None = None):
        self.calls: list[tuple[str, dict]] = []
        self.routed: list[tuple[str | None, float]] = []
        self.styles, self.final_url, self.navigate = styles, final_url, navigate or {}
        self.render_answer, self.logo_png = render_answer, logo_png
        self.logo = logo or LogoAnswers()
        #: Successive answers to ``page_shots.REGIONS_JS`` (before / after the footer scroll); none = unreadable.
        self.regions = list(regions or [])
        self.browser_session_id = ''
        self._targets = 0

    def call(self, method: str, params: dict | None = None, *, session_id: str | None = None,
             timeout: float = 30.0) -> dict:
        self.calls.append((method, dict(params or {})))
        self.routed.append((session_id, timeout))
        if method == 'Target.createTarget':
            self._targets += 1
            return {'targetId': f't{self._targets}'}
        if method == 'Target.attachToTarget':
            return {'sessionId': 's' + str((params or {}).get('targetId', '')).removeprefix('t')}
        if method == 'Page.navigate':
            return self.navigate
        if method == 'Page.captureScreenshot':
            return {'data': base64.b64encode(self.logo_png if session_id == 's2' else JPEG).decode()}
        if method == 'Runtime.callFunctionOn':
            answer = self.logo.trim if (params or {}).get('functionDeclaration') == TRIM_JS else self.render_answer
            return {'result': {'value': answer}}
        if method == 'Runtime.evaluate':
            expression = str((params or {}).get('expression'))
            if expression == 'document':
                return {'result': {'objectId': 'doc-1'}}
            return {'result': {'value': self._evaluate(expression)}}
        return {}

    def _logo_evaluate(self, expression: str) -> tuple[bool, object]:
        """``(answered, value)`` for the logo expressions (candidates, marks, isolation, inline copy)."""
        if expression == candidates_expression():
            return True, json.dumps(self.logo.candidates)
        if expression.startswith(f'({ISOLATE_JS})'):
            return True, json.dumps(self.logo.isolate)
        if expression.startswith(f'({INLINE_SVG_JS})'):
            return True, json.dumps(self.logo.inline)
        known = {mark_expression(): 1, clear_marks_expression(): True, undo_expression(): True,
                 'innerWidth': 1366, 'innerHeight': 900}
        return (True, known[expression]) if expression in known else (False, None)

    def _evaluate(self, expression: str) -> object:
        if expression == cw.PROGRESS_JS:
            return json.dumps(['complete', 5000])
        if expression == 'location.href':
            return self.final_url
        if expression == page_shots.REGIONS_JS:
            return json.dumps(self.regions.pop(0)) if self.regions else 'unreadable'
        if expression.startswith('window.scrollTo('):
            return ''
        answered, value = self._logo_evaluate(expression)
        return value if answered else self.styles

    def methods(self) -> list[str]:
        return [m for m, _ in self.calls]

    def expressions(self) -> list[str]:
        return [str(p.get('expression')) for m, p in self.calls if m == 'Runtime.evaluate']


def _kit(cdp: FakeCdp, sessions: list[int]) -> cw.BrowserKit:
    @contextmanager
    def open_session(seconds):
        sessions.append(seconds)
        yield cdp
    return cw.BrowserKit(open_session=open_session, blocked_by=BLOCKS.blocked_by, page_signals=BLOCKS.PageSignals,
                         browser_errors=(RuntimeError,))


ANSWER = json.dumps({
    'summary': 'Dark purple developer site.', 'colors': [{'name': 'accent', 'value': '#a78bfa'}],
    'typography': [], 'components': [{'name': 'Button', 'description': 'Purple pill'}], 'guidelines_md': '## Voice\nTerse.',
})


@pytest.fixture
def table():
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        table.put_item(Item={'pk': DESIGN_SYSTEM_PK, 'sk': f'REF#{REF_ID}', 'id': REF_ID, 'kind': 'website',
                             'title': 'KiroCrew', 'url': 'https://kirocrew.dev', 'status': 'pending', 'created_at': '1'})
        yield table


def _run(table, cdp: FakeCdp, answer: str = ANSWER, public: bool = True, *,
         s3=None, fetch=None, now=lambda: '2026-10-21T00:00:00+00:00', pick_logo=None, sleep=lambda _s: None):
    """One capture with fakes → ``(result, stored row, vision mock, sessions)``; ``s3`` given = bucket ``raw``.
    ``pick_logo`` None = the logo pick's rules only (never Bedrock); ``sleep`` the capture's waits (none by default)."""
    sessions: list[int] = []
    vision = MagicMock(return_value=answer)
    deps = cw.CaptureDeps(table=table, kit=_kit(cdp, sessions), summarise_images=vision, sleep=sleep,
                          clock=iter(range(1000)).__next__, now=now, s3=s3, bucket='raw' if s3 else '',
                          logo_fetch=fetch, pick_logo=pick_logo)
    result, stored = captured(table, deps, public=public)
    return result, stored, vision, sessions


def captured(table, deps: cw.CaptureDeps, *, public: bool = True) -> tuple[dict, dict]:
    """The deployment's reference captured with ``deps`` (its URL public, or refused as a private address when not
    ``public``) → ``(result, its stored row)``."""
    with patch('shared.url_policy.validate_url', return_value=(True, '') if public else (False, 'private address')):
        result = cw.run_capture({'action': 'design_capture', 'ref_id': REF_ID}, deps)
    stored = get_reference(table, REF_ID, workspace=None)
    assert stored is not None
    return result, stored


class TestCapture:
    def test_one_evaluate_one_vision_call_with_the_fold_when_the_regions_are_unreadable(self, table):
        cdp = FakeCdp(_styles())
        result, stored, vision, sessions = _run(table, cdp)
        assert result == {'status': 'ready'}
        assert sessions == [120]
        style_evaluates = [p for m, p in cdp.calls if m == 'Runtime.evaluate' and 'getComputedStyle' in p['expression']]
        assert len(style_evaluates) == 1
        assert cdp.methods().count('Page.captureScreenshot') == 1
        assert {s for s, _ in cdp.routed if s is not None} == {'s1'}   # page commands go to the page tab
        assert [m for (m, _), (s, _) in zip(cdp.calls, cdp.routed, strict=True) if s is None] == [
            'Target.createTarget', 'Target.attachToTarget']              # except opening it (no bucket: no logo tab)
        assert candidates_expression() not in cdp.expressions()          # no bucket: the logo is never looked for
        vision.assert_called_once()
        (fold,), facts = vision.call_args.args
        assert (fold.region, fold.image, fold.image_format) == ('fold', JPEG, 'png')
        assert (fold.width, fold.height) == (1321, 870)   # the viewport fitted to the model's no-resize size
        assert '"--color-primary": "#7c3aed"' in facts
        design = stored['extracted_design']
        assert design['source'] == 'computed_styles'
        assert design['colors'] == [{'name': 'accent', 'value': '#a78bfa'}]   # the model's group wins
        assert design['radius'] == [{'name': 'radius-md', 'value': '8px'}]   # backed by the page's own vars
        assert 'logo' not in design
        assert stored['extracted_summary'] == 'Dark purple developer site.'

    def test_final_url_on_a_private_address_is_refused_before_reading(self, table):
        cdp = FakeCdp(_styles(), final_url='http://169.254.169.254/latest/meta-data')
        with patch('shared.url_policy.validate_url', side_effect=[(True, ''), (False, 'private')]):
            deps = cw.CaptureDeps(table=table, kit=_kit(cdp, []), summarise_images=MagicMock(), sleep=lambda _s: None,
                                  clock=iter(range(1000)).__next__)
            cw.run_capture({'ref_id': REF_ID}, deps)
        stored = get_reference(table, REF_ID, workspace=None)
        assert stored is not None
        assert stored['status'] == 'error'
        assert stored['error'].startswith('The page ended on an address that is not allowed')
        assert 'Page.captureScreenshot' not in cdp.methods()

    @pytest.mark.parametrize('final_url', ['file:///etc/passwd', 'chrome://settings', 'data:text/html,x'])
    def test_final_url_with_another_scheme_is_refused(self, table, final_url):
        _, stored, vision, _ = _run(table, FakeCdp(_styles(), final_url=final_url))
        assert stored['status'] == 'error'
        vision.assert_not_called()

    def test_configured_url_refused_by_the_guard_opens_no_browser(self, table):
        _, stored, _, sessions = _run(table, FakeCdp(_styles()), public=False)
        assert sessions == []
        assert stored['error'] == 'This address is not allowed (private address)'

    def test_bot_wall_is_a_clear_error(self, table):
        wall = _styles(title='Just a moment...', text='Checking your browser', status=403)
        _, stored, vision, _ = _run(table, FakeCdp(wall))
        assert stored['status'] == 'error'
        assert stored['error'].startswith('The site blocked the secure browser (Cloudflare)')
        vision.assert_not_called()

    def test_a_missing_page_is_not_found_not_blocked(self, table):
        missing = _styles(title='404: This page could not be found', text='Not found. ' * 400, status=404)
        _, stored, vision, _ = _run(table, FakeCdp(missing))
        assert stored['error'] == 'The page was not found (HTTP 404); check the address, then Fetch again'
        vision.assert_not_called()

    def test_the_capture_log_names_the_browser_session_and_why_it_failed(self, table):
        table.update_item(Key={'pk': DESIGN_SYSTEM_PK, 'sk': f'REF#{REF_ID}'}, UpdateExpression='SET #u = :u',
                          ExpressionAttributeNames={'#u': 'url'},
                          ExpressionAttributeValues={':u': 'https://kirocrew.dev/missing?token=s3cret'})
        cdp = FakeCdp(_styles(text='Gone. ' * 900, status=503))
        cdp.browser_session_id = 'bs-01'
        with patch.object(cw, 'logger') as log:
            _run(table, cdp)
        message, = [c for c in log.info.call_args_list if c.args[0] == 'Design capture finished']
        assert message.kwargs['extra'] == {'status': 'error', 'ref_id': REF_ID, 'host': 'kirocrew.dev',
                                           'browser_session_id': 'bs-01', 'reason': 'site_error', 'http_status': 503}
        assert 's3cret' not in str(log.mock_calls)

    def test_navigation_error(self, table):
        _, stored, _, _ = _run(table, FakeCdp(_styles(), navigate={'errorText': 'net::ERR_NAME_NOT_RESOLVED'}))
        assert stored['error'] == 'The page did not load (net::ERR_NAME_NOT_RESOLVED)'

    def test_prose_answer_still_gives_a_design_from_the_page(self, table):
        _, stored, _, _ = _run(table, FakeCdp(_styles()), answer='Plain prose summary.')
        assert stored['extracted_summary'] == 'Plain prose summary.'
        assert stored['extracted_design']['colors'] == [{'name': 'primary', 'value': '#7c3aed'}]

    def test_browser_failure_and_unexpected_failure_are_recorded(self, table):
        cdp = FakeCdp(_styles())
        cdp.call = MagicMock(side_effect=RuntimeError('ws closed'))
        _, stored, _, _ = _run(table, cdp)
        assert stored['error'] == 'The secure browser could not read the page; try again later'
        cdp.call = MagicMock(side_effect=KeyError('x'))
        _, stored, _, _ = _run(table, cdp)
        assert stored['error'] == 'The page could not be processed; try Fetch again later'

    def test_the_model_checks_refusal_is_recorded_in_its_words(self, table):
        # (8.01.00, G178: the vision call was refused by the model check before any model call)
        deps = cw.CaptureDeps(table=table, kit=_kit(FakeCdp(_styles()), []),
                              summarise_images=MagicMock(side_effect=NoModelAvailable()), sleep=lambda _s: None,
                              clock=iter(range(1000)).__next__, now=lambda: '2026-10-21T00:00:00+00:00',
                              pick_logo=None)
        result, stored = captured(table, deps)
        assert (result['status'], stored['error']) == ('error', NO_MODEL)

    @pytest.mark.parametrize('attrs', [{'status': 'archived'}, {'kind': 'github'}])
    def test_not_a_live_website_is_skipped(self, table, attrs):
        table.update_item(Key={'pk': DESIGN_SYSTEM_PK, 'sk': f'REF#{REF_ID}'},
                          UpdateExpression='SET #a = :v', ExpressionAttributeNames={'#a': next(iter(attrs))},
                          ExpressionAttributeValues={':v': next(iter(attrs.values()))})
        result, _, _, sessions = _run(table, FakeCdp(_styles()))
        assert result == {'status': 'skipped'}
        assert sessions == []


class TestPageStyles:
    def test_answer_is_re_capped(self):
        styles = ps.parse_page_styles(_styles(text='x' * 9_000, vars={f'--v{i}': '1px' for i in range(500)}), 'f')
        assert styles is not None
        assert len(styles.text) == 4_000
        assert len(styles.root_vars) == 400

    @pytest.mark.parametrize('raw', [None, 'nope', '[]', '{"error": "TypeError"}'])
    def test_unreadable_answer(self, raw):
        assert ps.parse_page_styles(raw, 'f') is None

    def test_returns_no_logo_fields_since_the_logo_is_found_apart(self):
        js = ps.STYLES_JS
        assert 'og:image' not in js
        assert 'inConsent' not in js
        assert 'logos' not in ps.PAGE_LIMITS
        styles = ps.parse_page_styles(_styles(logos=[{'url': 'https://a.example/l.png', 'kind': 'header'}]), 'f')
        assert styles is not None
        assert not hasattr(styles, 'logos')

    def test_expression_hands_the_python_limits_to_the_page(self):
        assert ps.styles_expression().endswith(f'({json.dumps(ps.PAGE_LIMITS)})')

    def test_vars_become_one_root_block_without_injection(self):
        assert ps.css_text_of_vars({'--a': '#111', '--b': 'x;}body{', 'c': '1px'}) == ':root{--a:#111}'


def test_handler_ignores_api_gateway_and_other_actions():
    with patch.object(capture_handler, 'run_capture') as run:
        for event in ({'action': 'other'}, {'action': 'design_capture', 'httpMethod': 'POST'}):
            assert capture_handler.lambda_handler(event, MagicMock()) == {'status': 'ignored'}
        run.assert_not_called()


# ── Component samples (wave 13) ──

SAMPLES = {
    'buttons': [
        {'background': 'rgb(124, 58, 237)', 'color': 'rgb(255, 255, 255)', 'border_width': '0px', 'radius': '8px',
         'padding': '8px 16px 8px 16px', 'font_size': '14px', 'font_weight': '600', 'shadow': 'none',
         'html': '<button class="btn" onclick="steal()">Buy<img src=x onerror=alert(1)></button>', 'variant': 'filled'},
        {'background': 'rgba(0, 0, 0, 0)', 'color': 'rgb(124, 58, 237)', 'border_color': 'rgb(124, 58, 237)',
         'border_width': '1px', 'html': '<button class="btn btn-outline">More</button>', 'variant': 'outlined'},
    ],
    'inputs': [{'background': 'rgb(255, 255, 255)', 'radius': '6px', 'html': '<input type="email" placeholder="you@x">'}],
    'iframes': [{'background': 'red'}],
}
RULES = [{'selector': '.btn-outline:hover', 'state': 'hover', 'styles': {'background': 'rgb(237, 233, 254)'}},
         {'selector': 'button:focus-visible', 'state': 'focus-visible', 'styles': {'outline': '2px solid #a78bfa'}}]


class TestComponents:
    def test_the_one_evaluate_collects_component_samples_and_state_rules(self):
        js = ps.STYLES_JS
        for needle in ('[role=tab]', "[class*=card i], article, section", ':(hover|focus-visible|focus)',
                       'try { rules = Array.from(sheet.cssRules', 'buttonVariant', 'L.snippet', 'removeAttribute'):
            assert needle in js
        assert ps.PAGE_LIMITS['samples'] == 3
        assert ps.PAGE_LIMITS['snippet'] == 600

    def test_without_model_components_the_measured_ones_are_stored(self, table):
        answer = json.dumps({'summary': 'Purple.', 'colors': [{'name': 'accent', 'value': '#a78bfa'}]})
        _, stored, vision, _ = _run(table, FakeCdp(_styles(components=SAMPLES, rules=RULES)), answer=answer)
        assert '"measured_component_styles"' in vision.call_args.args[1]
        assert 'onclick' not in vision.call_args.args[1]
        button, field = stored['extracted_design']['components']
        assert [v['name'] for v in button['variants']] == ['primary', 'outline']
        assert button['variants'][0]['styles'] == {
            'background': 'rgb(124, 58, 237)', 'color': 'rgb(255, 255, 255)', 'border_width': '0px', 'radius': '8px',
            'padding': '8px 16px', 'font_size': '14px', 'font_weight': '600'}
        assert 'hover' not in button['variants'][0]
        assert button['variants'][1]['hover'] == {'background': 'rgb(237, 233, 254)'}
        assert button['variants'][0]['focus'] == {'outline': '2px solid #a78bfa'}
        assert button['example_html'] == '<button class="btn">Buy<img></button>'
        assert field['name'] == 'Input'

    def test_the_models_wording_stays_and_the_measured_styles_and_snippet_go_over_it(self, table):
        _, stored, _, _ = _run(table, FakeCdp(_styles(components=SAMPLES, rules=RULES)))
        button, field = stored['extracted_design']['components']
        assert button['description'] == 'Purple pill'
        assert button['example_html'] == '<button class="btn">Buy<img></button>'
        assert button['variants'][0]['styles']['background'] == 'rgb(124, 58, 237)'
        assert field['name'] == 'Input'

    def test_unknown_kinds_are_dropped_and_samples_capped(self):
        styles = ps.parse_page_styles(_styles(components={**SAMPLES, 'buttons': [SAMPLES['buttons'][0]] * 5,
                                                          'cards': [{'html': 'x' * 900}]}), 'f')
        assert styles is not None
        assert set(styles.components) == {'buttons', 'inputs', 'cards'}
        assert len(styles.components['buttons']) == 3
        assert len(styles.components['cards'][0]['html']) == 600


class TestPreviewAndFetchedAt:
    def test_the_logo_preview_is_stored_and_fetched_at_is_the_end_of_the_read(self, table):
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='raw')
        png = b'\x89PNG\r\n\x1a\n' + b'0' * 16
        response = MagicMock(status_code=200, content=png)
        times = iter(['2026-10-22T10:00:00+00:00', '2026-10-22T10:01:30+00:00'])
        logo_fetch = MagicMock(return_value=response)
        _, stored, _, _ = _run(table, FakeCdp(_styles()), s3=s3, fetch=logo_fetch, now=lambda: next(times))
        key = f'company-context/design/logo_preview_{REF_ID}.png'
        assert stored['extracted_design']['logo']['preview_key'] == key
        assert s3.get_object(Bucket='raw', Key=key)['Body'].read() == png
        assert stored['fetched_at'] == '2026-10-22T10:00:00+00:00'
        # the candidate once, inside the session (before the icon copy's /favicon.ico: no icon link on this page);
        # store_preview stores those bytes without a second download
        assert [c.args[0] for c in logo_fetch.call_args_list] == [
            'https://kirocrew.dev/apple-touch-icon.png', 'https://kirocrew.dev/favicon.ico']

    def test_an_error_is_stamped_when_the_read_ends(self, table):
        _, stored, _, _ = _run(table, FakeCdp(_styles(), navigate={'errorText': 'net::ERR_NAME_NOT_RESOLVED'}))
        assert stored['status'] == 'error'
        assert stored['fetched_at'] == '2026-10-21T00:00:00+00:00'


WS: str = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_PK: str = f'WS#{WS}#SETTINGS#design_system'


class TestAWorkspacesWebsiteReference:
    """Part 2b's third slice: the capture reads, stores and records in the workspace its event names."""

    def _capture(self, table, event: dict, s3, *, active: bool = True, sessions: list[int] | None = None) -> dict:
        png = b'\x89PNG\r\n\x1a\n' + b'0' * 16
        deps = cw.CaptureDeps(table=table, kit=_kit(FakeCdp(_styles()), sessions if sessions is not None else []),
            summarise_images=MagicMock(return_value=ANSWER), sleep=lambda _s: None, clock=iter(range(1000)).__next__,
            now=lambda: '2026-12-05T00:00:00+00:00', s3=s3, bucket='raw',
            logo_fetch=MagicMock(return_value=MagicMock(status_code=200, content=png)),
            workspace_active=lambda _scope: active)
        with patch('shared.url_policy.validate_url', return_value=(True, '')):
            return cw.run_capture(event, deps)

    @staticmethod
    def _reference_in_the_workspace(table):
        """The raw bucket (its client) and a pending website reference in the workspace's own partition."""
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='raw')
        table.put_item(Item={'pk': WS_PK, 'sk': f'REF#{REF_ID}', 'id': REF_ID, 'kind': 'website', 'title': 'W',
                             'url': 'https://kirocrew.dev', 'status': 'pending', 'created_at': '1'})
        return s3

    def test_a_workspaces_reference_is_captured_and_stored_in_the_workspace(self, table):
        s3 = self._reference_in_the_workspace(table)
        result = self._capture(table, {'action': 'design_capture', 'ref_id': REF_ID, 'workspace_id': WS}, s3)
        assert result == {'status': 'ready'}
        assert usage_meter.current_attribution() == WS   # its Bedrock calls are the workspace's
        own = table.get_item(Key={'pk': WS_PK, 'sk': f'REF#{REF_ID}'})['Item']
        assert own['status'] == 'ready'
        assert own['extracted_design']['logo']['preview_key'] == (
            f'ws/{WS}/company-context/design/logo_preview_{REF_ID}.png')
        assert table.get_item(Key={'pk': DESIGN_SYSTEM_PK, 'sk': f'REF#{REF_ID}'})['Item']['status'] == 'pending'
        keys = [str(o.get('Key')) for o in s3.list_objects_v2(Bucket='raw').get('Contents', [])]
        assert keys
        assert all(key.startswith(f'ws/{WS}/company-context/design/') for key in keys)

    def test_an_event_naming_a_workspace_never_captures_the_deployments_reference(self, table):
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='raw')
        result = self._capture(table, {'action': 'design_capture', 'ref_id': REF_ID, 'workspace_id': WS}, s3)
        assert result == {'status': 'skipped'}
        assert table.get_item(Key={'pk': DESIGN_SYSTEM_PK, 'sk': f'REF#{REF_ID}'})['Item']['status'] == 'pending'
        assert s3.list_objects_v2(Bucket='raw').get('KeyCount') == 0

    def test_a_workspace_that_is_not_active_is_never_captured(self, table):
        """A workspace being deleted gets nothing new (as every other writer: shared/ws_repo.py workspace_is_active):
        no browser session, no object, its row unchanged (7.322.00's open item)."""
        s3 = self._reference_in_the_workspace(table)
        sessions: list[int] = []
        result = self._capture(table, {'action': 'design_capture', 'ref_id': REF_ID, 'workspace_id': WS}, s3,
                               active=False, sessions=sessions)
        assert (result, sessions) == ({'status': 'skipped'}, [])
        assert table.get_item(Key={'pk': WS_PK, 'sk': f'REF#{REF_ID}'})['Item']['status'] == 'pending'
        assert s3.list_objects_v2(Bucket='raw').get('KeyCount') == 0

    def test_an_event_whose_workspace_is_no_workspace_is_skipped(self, table):
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='raw')
        result = self._capture(table, {'action': 'design_capture', 'ref_id': REF_ID, 'workspace_id': 'junk'}, s3)
        assert result == {'status': 'skipped'}
        assert usage_meter.current_attribution() == usage_meter.UNATTRIBUTED
        assert table.get_item(Key={'pk': DESIGN_SYSTEM_PK, 'sk': f'REF#{REF_ID}'})['Item']['status'] == 'pending'


def test_handler_passes_the_bucket_for_the_preview():
    with patch.object(capture_handler, 'run_capture', return_value={'status': 'ready'}) as run, \
            patch.object(capture_handler, 'get_dynamodb_resource'), patch.object(capture_handler, 'browser_kit'), \
            patch.object(capture_handler, 'get_s3_client', return_value='s3'), \
            patch.dict('os.environ', {'AGGREGATES_TABLE': 't', 'RAW_DATA_BUCKET': 'raw'}):
        capture_handler.lambda_handler({'action': 'design_capture', 'ref_id': REF_ID}, MagicMock())
    deps = run.call_args.args[1]
    assert (deps.s3, deps.bucket) == ('s3', 'raw')


@pytest.mark.parametrize(('env', 'checked'), [
    pytest.param({'WORKSPACES_TABLE': 'workspaces'}, True, id='with-the-workspaces-table'),
    pytest.param({}, False, id='without-it'),
])
def test_handler_hands_both_actions_the_workspace_status_check(monkeypatch: pytest.MonkeyPatch, env: dict,
                                                               checked: bool):
    """Both actions get the container's one status check on voc-workspaces; without the table none, so a workspace's
    event is skipped (``workspace_may_be_written`` fails closed)."""
    monkeypatch.setattr(design_references, '_STATUS', [])
    monkeypatch.setattr(tables, '_cache', {})   # its own table cache: none left bound to this test's environment
    with patch.object(capture_handler, 'run_capture', return_value={'status': 'ready'}) as capture, \
            patch.object(capture_handler, 'run_logo_render', return_value={'status': 'skipped'}) as render, \
            patch.object(capture_handler, 'get_dynamodb_resource'), patch.object(capture_handler, 'browser_kit'), \
            patch.dict('os.environ', {'AGGREGATES_TABLE': 't', **env}, clear=False):
        if not env:
            monkeypatch.delenv('WORKSPACES_TABLE', raising=False)
        capture_handler.lambda_handler({'action': 'design_capture', 'ref_id': REF_ID}, MagicMock())
        capture_handler.lambda_handler({'action': 'design_logo_render', 'ref_id': REF_ID}, MagicMock())
    for given in (capture.call_args.args[1].workspace_active, render.call_args.kwargs['workspace_active']):
        assert isinstance(given, WorkspaceStatusCheck) is checked
    assert cw.workspace_may_be_written(None, None) is True
    assert cw.workspace_may_be_written(cw.WorkspaceScope(WS), None) is False


# ── The page's logo in the capture (7.01.00) ──

class TestWithPageLogo:
    def test_returns_the_design_without_the_model_proposed_logo_when_the_session_read_none(self):
        design = {'summary': 'S', 'logo': {'source_url': 'https://kirocrew.dev/guess.png', 'content_type': 'image/png'}}
        assert cw.with_page_logo(design, page_logo.PageLogo()) == {'summary': 'S'}

    def test_returns_the_downloaded_raster_as_the_logo_candidate(self):
        downloaded = design_logo.DownloadedLogo(TOUCH_URL, b'\x89PNG', 'image/png')
        design = {'logo': {'source_url': 'https://kirocrew.dev/guess.svg', 'rendered': True}}
        assert cw.with_page_logo(design, page_logo.PageLogo(downloaded=downloaded)) == {
            'logo': {'source_url': TOUCH_URL, 'content_type': 'image/png'}}

    def test_returns_a_non_dict_design_unchanged(self):
        assert cw.with_page_logo(None, page_logo.PageLogo()) is None


class _MovingCdp(FakeCdp):
    """After the candidates were listed, the page tab shows a ``file:`` address (the page navigated itself)."""

    def _evaluate(self, expression: str) -> object:
        if expression == 'location.href' and candidates_expression() in self.expressions():
            return 'file:///etc/passwd'
        return super()._evaluate(expression)


class TestThePageLogoInTheCapture:
    @pytest.fixture
    def s3(self, table):
        del table
        client = boto3.client('s3', region_name='us-east-1')
        client.create_bucket(Bucket='raw')
        return client

    def test_returns_no_logo_and_never_asks_the_model_when_there_is_no_bucket(self, table):
        pick = MagicMock()
        cdp = FakeCdp(_styles(), logo=LogoAnswers(candidates=page_candidates(candidate())))
        _, stored, _, _ = _run(table, cdp, pick_logo=pick)
        pick.assert_not_called()
        assert candidates_expression() not in cdp.expressions()
        assert 'logo' not in stored['extracted_design']

    def test_stores_the_isolated_logo_the_model_picked_with_its_backdrop(self, table, s3):
        dark = {**ISOLATED_BOX, 'backdrop': {'r': 16, 'g': 16, 'b': 32}}
        cdp = FakeCdp(_styles(), logo=LogoAnswers(
            candidates=page_candidates(candidate(1, classes='nav', box={'x': 400, 'y': 16, 'w': 60, 'h': 20}),
                                       candidate(2, url='https://kirocrew.dev/w.png')),
            isolate=dark, trim=trim_answer(TRIMMED_PNG, backdrop={'r': 16, 'g': 16, 'b': 32})))
        pick = MagicMock(return_value=ModelAnswer('{"logo": 2, "fallback": null}', PICK_MODEL))
        _, stored, vision, _ = _run(table, cdp, s3=s3, pick_logo=pick, fetch=MagicMock(
            return_value=MagicMock(status_code=404, content=b'')))
        content = pick.call_args.args[0]
        assert content[1]['image']['source']['bytes'] == JPEG    # the marked header photo
        assert mark_expression() in cdp.expressions()
        assert cdp.expressions().index(clear_marks_expression()) > cdp.expressions().index(mark_expression())
        assert stored['extracted_design']['logo'] == {
            'source_url': 'https://kirocrew.dev/w.png', 'content_type': 'image/png', 'rendered': True,
            'preview_key': f'company-context/design/logo_preview_{REF_ID}.png', 'backdrop': '#101020',
            'picked_by': 'model', 'pick_model': PICK_MODEL}
        key = stored['extracted_design']['logo']['preview_key']
        assert s3.get_object(Bucket='raw', Key=key)['Body'].read() == TRIMMED_PNG
        assert undo_expression() in cdp.expressions()
        assert len(vision.call_args.args[0]) == 1                 # the marked photo is not a vision image

    def test_reads_the_images_own_file_without_isolating_when_the_page_moved(self, table, s3):
        url = 'https://kirocrew.dev/brand/logo.png'
        png = png_bytes(32, 32)
        fetch = MagicMock(side_effect=lambda u, **_k: MagicMock(status_code=200 if u == url else 404,
                                                                content=png if u == url else b''))
        cdp = _MovingCdp(_styles(), logo=LogoAnswers(candidates=page_candidates(candidate(url=url)),
                                                     isolate=ISOLATED_BOX, trim=trim_answer(TRIMMED_PNG)))
        _, stored, _, _ = _run(table, cdp, s3=s3, fetch=fetch)
        assert not any(e.startswith(f'({ISOLATE_JS})') for e in cdp.expressions())
        assert stored['extracted_design']['logo'] == {
            'source_url': url, 'content_type': 'image/png',
            'preview_key': f'company-context/design/logo_preview_{REF_ID}.png', 'picked_by': 'rules'}

    def test_keeps_the_capture_ready_when_the_candidates_cannot_be_read(self, table, s3):
        cdp = FakeCdp(_styles(), logo=LogoAnswers(candidates=None))
        pick = MagicMock()
        result, stored, _, _ = _run(table, cdp, s3=s3, pick_logo=pick, fetch=MagicMock(
            return_value=MagicMock(status_code=404, content=b'')))
        assert result == {'status': 'ready'}
        pick.assert_not_called()
        assert 'logo' not in stored['extracted_design']


class TestTheCapturesEndNotice:
    """(8.00.00, G260) The capture tells the read's starter (the event's ``started_by``, the settings API's verified
    caller) that it ended, on their jobs channel: ids and the status only (docs/realtime.md → Channels)."""

    @pytest.mark.parametrize(('public', 'status'), [(True, 'ready'), (False, 'error')])
    def test_the_starter_hears_the_captures_status(self, table, public, status):
        deps = cw.CaptureDeps(table=table, kit=_kit(FakeCdp(_styles()), []),
                              summarise_images=MagicMock(return_value=ANSWER), sleep=lambda _s: None,
                              clock=iter(range(1000)).__next__, now=lambda: '2026-10-21T00:00:00+00:00',
                              pick_logo=None)
        with patch('shared.url_policy.validate_url', return_value=(True, '') if public else (False, 'private')), \
                patch.object(job_notices.realtime, 'publish', return_value=True) as publish:
            result = cw.run_capture({'action': 'design_capture', 'ref_id': REF_ID, 'started_by': 'sub-ada'}, deps)
        assert result == {'status': status}
        publish.assert_called_once_with('jobs', 'sub-ada', {'type': 'job', 'job_id': REF_ID,
                                                            'job_type': 'design_reference', 'status': status})

    def test_a_capture_nobody_started_tells_no_one(self, table):
        with patch.object(job_notices.realtime, 'publish') as publish:
            result, _, _, _ = _run(table, FakeCdp(_styles()))
        assert result == {'status': 'ready'}
        publish.assert_not_called()
