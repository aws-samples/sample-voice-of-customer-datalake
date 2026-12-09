"""voc-radar-scan's Exa key inside a workspace (docs/radar.md → "Exa"): a workspace's scan searches Exa with its own
key (``/voc/ws/{ws}/credentials/_radar_exa``, read decrypted once per scan) and never with the deployment's or another
workspace's; without one, or when it cannot be read, it scans with web search and feeds only, as before."""
import json
import logging
from unittest.mock import patch

import boto3
import pytest

from jobs.radar_scan import handler
from jobs.radar_scan.test.test_radar_scan_workspace import A, B, _context, world  # noqa: F401  (the fixture)
from shared import radar_exa_key

PREFIX = '/voc/ws'
KEY_A, KEY_B = 'workspace_a_key_0001', 'workspace_b_key_0002'


@pytest.fixture
def keys(request):
    """The world (``world``, imported) with the real readers: the deployment's key, A's and B's, each in its own
    parameter."""
    request.getfixturevalue('world')
    ssm = boto3.client('ssm', region_name='us-east-1')
    ssm.put_parameter(Name='/voc/radar/exa-api-key', Value='deployment_key_0000', Type='SecureString')
    for ws, key in ((A.ws, KEY_A), (B, KEY_B)):
        ssm.put_parameter(Name=f'{PREFIX}/{ws}/credentials/_radar_exa', Value=json.dumps({'api_key': key}),
                          Type='SecureString')
    radar_exa_key._ssm.cache_clear()
    with patch.dict('os.environ', {'RADAR_EXA_PARAMETER': '/voc/radar/exa-api-key',
                                   'WORKSPACE_PARAMETER_PREFIX': PREFIX}), \
            patch.object(handler, 'load_exa_key', radar_exa_key.load_exa_key):
        yield ssm
    radar_exa_key._ssm.cache_clear()


def _scanned_with(event) -> str | None:
    """The Exa key the scan of ``event`` handed its brands (None: no Exa)."""
    with patch.object(handler, 'scan_brand', wraps=handler.scan_brand) as scanned:
        outcome = handler.handle_event(event, _context())
    assert outcome['status'] == 'completed', outcome
    return scanned.call_args.kwargs['sources'].exa_key


@pytest.mark.usefixtures('keys')
def test_a_workspaces_scan_searches_exa_with_its_own_key():
    assert _scanned_with({'mode': 'manual', 'workspace_id': A.ws}) == KEY_A


def test_without_its_own_key_a_workspace_scans_without_exa_never_with_the_deployments(keys):
    keys.delete_parameter(Name=f'{PREFIX}/{A.ws}/credentials/_radar_exa')
    assert _scanned_with({'mode': 'manual', 'workspace_id': A.ws}) is None


@pytest.mark.parametrize('stored', ['workspace_a_key_0001', '{"token": "x"}', '[]'])
def test_a_malformed_key_is_never_sent_and_the_scan_goes_on(keys, caplog, stored):
    keys.put_parameter(Name=f'{PREFIX}/{A.ws}/credentials/_radar_exa', Value=stored, Type='SecureString',
                       Overwrite=True)
    with caplog.at_level(logging.WARNING):
        assert _scanned_with({'mode': 'manual', 'workspace_id': A.ws}) is None
    assert "Radar: the workspace's Exa key could not be read (Exa is skipped)" in caplog.text
    assert stored not in caplog.text


@pytest.mark.usefixtures('keys')
def test_an_unreadable_key_skips_exa_and_the_scan_goes_on(caplog):
    with patch.dict('os.environ', {'WORKSPACE_PARAMETER_PREFIX': 'not/a/prefix'}), caplog.at_level(logging.WARNING):
        assert _scanned_with({'mode': 'manual', 'workspace_id': A.ws}) is None
    assert "Radar: the workspace's Exa key could not be read (Exa is skipped)" in caplog.text


@pytest.mark.usefixtures('keys')
def test_without_the_prefix_a_workspace_scans_without_exa():
    with patch.dict('os.environ', {'WORKSPACE_PARAMETER_PREFIX': ''}):
        assert _scanned_with({'mode': 'manual', 'workspace_id': A.ws}) is None


@pytest.mark.usefixtures('keys')
def test_the_deployments_scan_keeps_the_deployments_key(world):  # noqa: F811
    radar = world[0]
    from shared.radar_keys import radar_settings_key
    radar.put_item(Item={**radar_settings_key('brands', workspace=None), 'brands': [
        {'label': 'Globex', 'domains': ['globex.com']}]})
    assert _scanned_with({'mode': 'manual'}) == 'deployment_key_0000'


@pytest.mark.usefixtures('keys')
def test_the_key_is_read_decrypted_once_per_scan():
    real = radar_exa_key._ssm()
    with patch.object(real, 'get_parameter', wraps=real.get_parameter) as reads:
        _scanned_with({'mode': 'manual', 'workspace_id': A.ws})
    assert reads.call_args_list == [((), {'Name': f'{PREFIX}/{A.ws}/credentials/_radar_exa', 'WithDecryption': True})]
