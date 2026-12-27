"""A workspace prototype version's row holds only fields the workspace export classifies (7.619.00).

``version_from_html`` hands ``persist_versioned_document`` the fields of a new version (the object's identity, its
pin form, its listing and provenance; the version's own key and counter fields are that writer's, which the static
check reads), built through a variable the static check (jobs/workspace_export/test/test_project_fields.py) does not
read as a write: ``prototype_etag``, ``prototype_version_id`` and ``pin_form_id`` reached a workspace export as
``unclassified:*``. So it is run here, in a workspace, with the identity an S3 put returns (stubbed)."""
from typing import Any
from unittest.mock import patch

from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED
from shared import prototype_versions as pv
from shared.prototype_pins import PIN_FORM_FIELD
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
NOW = '2026-12-20T00:00:00+00:00'
API_BASE = 'https://abcdefghij.execute-api.us-east-1.amazonaws.com/v1'
HTML = '<!DOCTYPE html><html><body><h1>Checkout</h1></body></html>'
SOURCE = {'title': 'Checkout (v2)', 'base_title': 'Checkout', 'document_id': 'doc_1', 'source_prd_id': 'prd_1',
          'prototype_format': 'html', 'derivation': {'sources': []}, 'methodology': {'step': 'prototype'}}


class _S3:
    def put_object(self, **_: Any) -> dict:
        return {'ETag': '"e"', 'VersionId': 'v1'}


def test_every_field_a_workspace_prototype_version_gets_is_exported_or_excluded():
    handed: list[dict] = []

    def persist(*args: Any, **_: Any) -> dict:
        handed.append(args[5])
        return {'document_id': 'doc_2', **args[5]}

    store = pv.PrototypeStore(table='projects', pins_table='pins', s3=_S3(), bucket='raw-data', api_base=API_BASE,
                              workspace=WS, lookups='workspaces')
    with patch.object(pv, 'get_versioned_document_by_allocation', return_value=None), \
            patch.object(pv, 'persist_versioned_document', persist), \
            patch.object(pv, 'ensure_pin_form', return_value='pf_0123456789abcdef'), \
            patch.object(pv, 'card_to_carry', return_value=None), \
            patch.object(pv, 'hold_lookup'):
        pv.version_from_html(store, 'proj-1', SOURCE, HTML, allocation_id='restore:a:b', now=NOW,
                             provenance={'edit_kind': 'restore', 'restored_from_id': 'doc_1',
                                         'restored_from_version': 1})
    [row] = handed
    assert {'prototype_etag', 'prototype_version_id', PIN_FORM_FIELD} <= set(row)
    assert sorted(set(row) - EXPORTED - EXCLUDED) == []
