"""Wave 13 follow-ups of the design references: the logo candidate PREVIEW (downloaded at read time through
the SSRF-guarded fetch, stored privately, served signed), ``fetched_at`` stamped when the read finishes,
and a GitHub read that parses the UI component sources."""
import io
import json
from unittest.mock import MagicMock, patch

import boto3
import pytest
import requests
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import design_logo, timestamps
from shared import design_references as dr
from shared.http_utils import UnsafeURLError
from shared.ws_repo import WorkspaceScope

REF_ID = 'ref_0123456789ab'
PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 32
WEBP = b'RIFF\x00\x00\x00\x00WEBPVP8 ' + b'0' * 16
DESIGN = {'colors': [], 'logo': {'source_url': 'https://kiro.dev/logo.png', 'content_type': 'image/png'}}


def _response(status: int, body: bytes) -> requests.Response:
    response = requests.Response()
    response.status_code = status
    response.raw = io.BytesIO(body)
    return response


@pytest.fixture
def bucket():
    with mock_aws():
        client = boto3.client('s3', region_name='us-east-1')
        client.create_bucket(Bucket='raw')
        yield client


class TestStorePreview:
    def test_downloads_through_the_guard_and_stores_it_under_the_preview_prefix(self, bucket):
        fetch = MagicMock(return_value=_response(200, WEBP))
        design = design_logo.store_preview(DESIGN, REF_ID, bucket, 'raw', fetch, workspace=None)
        assert design is not None
        key = f'company-context/design/logo_preview_{REF_ID}.webp'
        assert design['logo'] == {**DESIGN['logo'], 'preview_key': key}
        fetch.assert_called_once_with('https://kiro.dev/logo.png', timeout=10, max_redirects=3, max_bytes=2_000_001)
        stored = bucket.get_object(Bucket='raw', Key=key)
        assert (stored['ContentType'], stored['Body'].read()) == ('image/webp', WEBP)

    @pytest.mark.parametrize('failure', [
        UnsafeURLError('https://kiro.dev/logo.png', 'private address'),
        requests.exceptions.ConnectionError('down'),
        _response(200, b'<svg onload="alert(1)"/>'),
        _response(200, b'<html>error</html>'),
        _response(200, PNG + b'0' * 2_000_000),
        _response(403, b''),
    ])
    def test_unsafe_unreachable_wrong_type_or_too_large_leaves_no_preview(self, bucket, failure):
        fetch = MagicMock(side_effect=failure) if isinstance(failure, Exception) else MagicMock(return_value=failure)
        stale = {**DESIGN, 'logo': {**DESIGN['logo'], 'preview_key': 'company-context/design/logo_preview_old.png'}}
        design = design_logo.store_preview(stale, REF_ID, bucket, 'raw', fetch, workspace=None)
        assert design == DESIGN
        assert bucket.list_objects_v2(Bucket='raw').get('KeyCount') == 0

    def test_an_s3_failure_leaves_no_preview(self):
        s3 = MagicMock()
        s3.put_object.side_effect = ClientError({'Error': {'Code': 'AccessDenied'}}, 'PutObject')
        assert design_logo.store_preview(DESIGN, REF_ID, s3, 'raw', MagicMock(return_value=_response(200, PNG)),
                                         workspace=None) == DESIGN

    @pytest.mark.parametrize(('design', 'ref_id', 'bucket_name'), [
        ({'colors': []}, REF_ID, 'raw'), (None, REF_ID, 'raw'), (DESIGN, REF_ID, ''), (DESIGN, '../x', 'raw'),
    ])
    def test_nothing_to_fetch_makes_no_request(self, design, ref_id, bucket_name):
        fetch = MagicMock()
        design_logo.store_preview(design, ref_id, MagicMock(), bucket_name, fetch, workspace=None)
        fetch.assert_not_called()


class TestTooLargeAndAlreadyDownloaded:
    def test_a_download_over_2_mb_is_a_typed_refusal_that_says_what_to_do(self):
        fetch = MagicMock(return_value=_response(200, PNG + b'0' * 2_000_000))
        with pytest.raises(design_logo.LogoTooLargeError) as exc_info:
            design_logo.fetch_logo('https://www.example.com/logo.png', fetch)
        assert isinstance(exc_info.value, design_logo.LogoFetchError)   # callers that catch the base keep working
        assert str(exc_info.value) == design_logo.LOGO_TOO_LARGE
        assert str(exc_info.value).startswith('The logo is larger than 2 MB: upload it as the company logo')

    @pytest.mark.parametrize('failure', [_response(403, b''), _response(200, b'<html>error</html>')])
    def test_other_refusals_are_not_the_size_refusal(self, failure):
        with pytest.raises(design_logo.LogoFetchError) as exc_info:
            design_logo.fetch_logo('https://www.example.com/logo.png', MagicMock(return_value=failure))
        assert not isinstance(exc_info.value, design_logo.LogoTooLargeError)

    def test_bytes_already_downloaded_for_the_same_url_are_stored_without_a_second_fetch(self, bucket):
        fetch = MagicMock()
        downloaded = design_logo.DownloadedLogo('https://kiro.dev/logo.png', WEBP, 'image/webp')
        design = design_logo.store_preview(DESIGN, REF_ID, bucket, 'raw', fetch, downloaded, workspace=None)
        key = f'company-context/design/logo_preview_{REF_ID}.webp'
        assert design is not None
        assert design['logo'] == {**DESIGN['logo'], 'preview_key': key}
        assert bucket.get_object(Bucket='raw', Key=key)['Body'].read() == WEBP
        fetch.assert_not_called()

    def test_bytes_downloaded_for_another_url_are_ignored_and_the_candidate_fetched(self, bucket):
        fetch = MagicMock(return_value=_response(200, PNG))
        downloaded = design_logo.DownloadedLogo('https://www.example.com/other.png', WEBP, 'image/webp')
        design = design_logo.store_preview(DESIGN, REF_ID, bucket, 'raw', fetch, downloaded, workspace=None)
        assert design is not None
        assert design['logo']['preview_key'] == f'company-context/design/logo_preview_{REF_ID}.png'
        fetch.assert_called_once()


RENDERED_KEY = f'company-context/design/logo_preview_{REF_ID}.png'
RENDERED = {'colors': [], 'logo': {'source_url': 'https://kiro.dev/brand/logo.svg', 'content_type': 'image/png',
                                   'rendered': True, 'preview_key': RENDERED_KEY}}


class TestRenderedLogo:
    def test_store_preview_leaves_a_rendered_logo_untouched_and_never_downloads_the_svg(self):
        fetch, s3 = MagicMock(), MagicMock()
        assert design_logo.store_preview(RENDERED, REF_ID, s3, 'raw', fetch, workspace=None) is RENDERED
        fetch.assert_not_called()
        s3.put_object.assert_not_called()

    @pytest.mark.parametrize('logo', [
        {**RENDERED['logo'], 'preview_key': 'company-context/design/logo_preview_ref_ffffffffffff.png'},
        {**RENDERED['logo'], 'rendered': 'yes'},
    ])
    def test_a_rendered_flag_for_another_key_is_dropped_and_the_candidate_downloaded(self, logo):
        fetch = MagicMock(return_value=_response(200, b'<svg onload="alert(1)"/>'))
        design = design_logo.store_preview({'logo': logo}, REF_ID, MagicMock(), 'raw', fetch, workspace=None)
        assert design == {'logo': {'source_url': 'https://kiro.dev/brand/logo.svg', 'content_type': 'image/png'}}
        fetch.assert_called_once()   # and refused: an SVG is never stored

    def test_store_rendered_puts_only_a_png_under_the_reference_preview_key(self, bucket):
        logo = design_logo.store_rendered('https://kiro.dev/brand/logo.svg', PNG, REF_ID, bucket, 'raw', workspace=None)
        assert logo == RENDERED['logo']
        stored = bucket.get_object(Bucket='raw', Key=RENDERED_KEY)
        assert (stored['ContentType'], stored['Body'].read()) == ('image/png', PNG)

    def test_store_rendered_puts_a_workspaces_preview_under_its_own_prefix(self, bucket):
        workspace = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
        logo = design_logo.store_rendered('https://kiro.dev/brand/logo.svg', PNG, REF_ID, bucket, 'raw', '<svg/>',
                                          workspace=workspace)
        prefix = f'ws/{workspace.ws}/company-context/design/'
        assert logo is not None
        assert (logo['preview_key'], logo['svg_preview_key']) == (
            f'{prefix}logo_preview_{REF_ID}.png', f'{prefix}logo_preview_{REF_ID}.svg')
        keys = sorted(o['Key'] for o in bucket.list_objects_v2(Bucket='raw')['Contents'])
        assert keys == [f'{prefix}logo_preview_{REF_ID}.png', f'{prefix}logo_preview_{REF_ID}.svg']

    @pytest.mark.parametrize(('data', 'ref_id', 'url'), [
        (WEBP, REF_ID, 'https://kiro.dev/l.svg'), (PNG + b'0' * 2_000_000, REF_ID, 'https://kiro.dev/l.svg'),
        (PNG, '../x', 'https://kiro.dev/l.svg'), (PNG, REF_ID, 'http://kiro.dev/l.svg'),
    ])
    def test_store_rendered_refuses_anything_but_a_small_png(self, bucket, data, ref_id, url):
        assert design_logo.store_rendered(url, data, ref_id, bucket, 'raw', workspace=None) is None
        assert bucket.list_objects_v2(Bucket='raw').get('KeyCount') == 0

    def test_store_rendered_survives_an_s3_failure(self):
        s3 = MagicMock()
        s3.put_object.side_effect = ClientError({'Error': {'Code': 'AccessDenied'}}, 'PutObject')
        assert design_logo.store_rendered('https://kiro.dev/l.svg', PNG, REF_ID, s3, 'raw', workspace=None) is None

    def test_read_rendered_preview(self, bucket):
        bucket.put_object(Bucket='raw', Key=RENDERED_KEY, Body=PNG)
        assert design_logo.read_rendered_preview(bucket, 'raw', RENDERED_KEY, workspace=None) == PNG
        bucket.put_object(Bucket='raw', Key=RENDERED_KEY, Body=b'<svg/>')
        with pytest.raises(design_logo.LogoFetchError, match='not a PNG'):
            design_logo.read_rendered_preview(bucket, 'raw', RENDERED_KEY, workspace=None)

    @pytest.mark.parametrize('key', [RENDERED_KEY, None, 'company-context/design/logo_abc.png',
                                     'company-context/design/logo_preview_../x.png',
                                     f'company-context/design/logo_preview_{REF_ID}.webp'])
    def test_read_rendered_preview_missing_or_foreign_key(self, bucket, key):
        with pytest.raises(design_logo.LogoPreviewMissing):
            design_logo.read_rendered_preview(bucket, 'raw', key, workspace=None)


class TestFetchedAt:
    def test_it_is_the_time_the_read_finished(self, monkeypatch):
        times = iter(['2026-10-22T10:00:00+00:00', '2026-10-22T10:00:42+00:00'])
        clock = MagicMock()
        clock.now.return_value.isoformat.side_effect = lambda: next(times)
        monkeypatch.setattr(timestamps, 'datetime', clock)
        table = MagicMock()

        def slow_summary(_digest: str) -> str:
            next(times)  # the read itself takes time: the stamp must come after it
            return 'A summary'

        deps = dr.ProcessDeps(s3=MagicMock(), bucket='', secrets={'figma_token': 't'}, summarise=slow_summary,
                              summarise_image=MagicMock(), http_get=MagicMock(return_value=_figma()), workspace=None)
        outcome = dr.process_reference(table, {'id': REF_ID, 'kind': 'figma',
                                               'url': 'https://www.figma.com/file/abcdefghij12/x'}, deps)
        assert outcome['fetched_at'] == '2026-10-22T10:00:42+00:00'

    def test_an_error_is_stamped_too(self):
        deps = dr.ProcessDeps(s3=MagicMock(), bucket='', secrets={}, summarise=MagicMock(),
                              summarise_image=MagicMock(), workspace=None)
        outcome = dr.process_reference(MagicMock(), {'id': REF_ID, 'kind': 'figma', 'url': 'https://www.figma.com/file/abcdefghij12/x'}, deps)
        assert outcome['status'] == 'error'
        assert outcome['fetched_at'].startswith('20')


def _figma() -> requests.Response:
    return _response(200, json.dumps({'name': 'F', 'document': {'children': []}}).encode())


GITHUB_ROUTES = {
    'https://api.github.com/repos/acme/ui/git/trees/HEAD?recursive=1': json.dumps({'tree': [
        {'type': 'blob', 'path': p} for p in (
            'src/styles/tokens.css', 'src/components/ui/button.tsx', 'src/components/ui/card.tsx',
            'src/components/ui/avatar.tsx', 'public/logo.png')]}).encode(),
    'https://api.github.com/repos/acme/ui/contents/src/styles/tokens.css':
        b':root{--color-accent:#7c3aed;--color-accent-fg:#ffffff;--radius-md:6px}',
    'https://api.github.com/repos/acme/ui/contents/src/components/ui/button.tsx': (
        b'export function Button() { return <button className="bg-accent text-accent-fg rounded-md px-4 py-2" /> }'),
}


class TestGithubComponents:
    def _deps(self, summary: str = '{"summary": "Purple."}', logo_fetch: MagicMock | None = None) -> dr.ProcessDeps:
        def route(url: str, **_kwargs: object) -> requests.Response:
            body = GITHUB_ROUTES.get(url)
            return _response(200 if body is not None else 404, body or b'')
        return dr.ProcessDeps(s3=MagicMock(), bucket='raw', secrets={}, summarise=MagicMock(return_value=summary),
                              summarise_image=MagicMock(), http_get=MagicMock(side_effect=route), logo_fetch=logo_fetch,
                              workspace=None)

    def test_parsed_styles_back_the_model_and_a_failed_source_is_skipped(self):
        summarise = MagicMock(return_value='{"summary": "Purple."}')
        deps = self._deps(logo_fetch=MagicMock(return_value=_response(200, PNG)))
        deps.summarise = summarise
        extraction = dr.extract(deps, {'kind': 'github', 'url': 'https://github.com/acme/ui'})
        summary, design = extraction.summary, extraction.design
        assert summary == 'Purple.'
        assert design is not None
        button = design['components'][0]
        assert button == {'name': 'Button', 'description': '', 'variants': [{'name': 'default', 'styles': {
            'background': '#7c3aed', 'color': '#ffffff', 'radius': '6px', 'padding': '8px 16px'}}]}
        assert [c['name'] for c in design['components']] == ['Button', 'Avatar', 'Card']
        prompt = summarise.call_args.args[0]
        assert '(UI component source)' in prompt
        assert '"background": "#7c3aed"' in prompt

    def test_the_models_components_stay_and_the_parsed_styles_are_added(self):
        answer = json.dumps({'summary': 'S', 'components': [{'name': 'Card', 'variants': [
            {'name': 'default', 'styles': {'radius': '12px'}}]}]})
        design = dr.extract(self._deps(answer), {'kind': 'github', 'url': 'https://github.com/acme/ui'}).design
        assert design is not None
        assert [c['name'] for c in design['components']] == ['Card', 'Button']
        assert design['components'][0]['variants'] == [{'name': 'default', 'styles': {'radius': '12px'}}]

    def test_process_stores_the_logo_preview(self):
        logo_fetch = MagicMock(return_value=_response(200, PNG))
        deps = self._deps(logo_fetch=logo_fetch)
        with patch.object(dr, 'record_outcome'):
            outcome = dr.process_reference(MagicMock(), {'id': REF_ID, 'kind': 'github',
                                                         'url': 'https://github.com/acme/ui'}, deps)
        assert outcome['extracted_design']['logo']['preview_key'] == f'company-context/design/logo_preview_{REF_ID}.png'
        logo_fetch.assert_called_once()
        assert logo_fetch.call_args.args[0] == 'https://raw.githubusercontent.com/acme/ui/HEAD/public/logo.png'
