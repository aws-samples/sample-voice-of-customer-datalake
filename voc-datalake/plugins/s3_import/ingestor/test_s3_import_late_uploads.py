"""A refused upload in a workspace whose hard delete has begun, or that is gone, is handed to that delete (8.01.00,
G108; plugins/_shared/late_uploads.py).

The trigger still refuses to ingest it (nothing built, read or written: the shared not-active refusal), then, with
the hard delete built (``DELETE_FUNCTION``), reads the workspace's status afresh and invokes the delete with the
workspace and how many objects landed; never a key. A workspace in any other state (``migrating``, ``active`` again
after a cancel) hands nothing, and neither does a deployment without the hard delete. A failed hand-over raises, so
Lambda retries the S3 event.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from _shared import base_ingestor, late_uploads
from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.workspace_fixtures import OTHER_WS, SCOPE, WS
from s3_import.ingestor import handler
from s3_import.ingestor.handler import lambda_handler

IMPORT_BUCKET = "import-bucket"
DELETE_FUNCTION = "voc-workspace-delete-test"
HANDED = {"status": "refused", "reason": "workspace_not_active", "handed_to_delete": True}
NOT_ACTIVE = {"status": "refused", "reason": "workspace_not_active"}


def _context() -> SimpleNamespace:
    return SimpleNamespace(
        function_name="voc-ingestor-s3_import-test", memory_limit_in_mb=512,
        invoked_function_arn="arn:aws:lambda:us-east-1:123456789012:function:voc-ingestor-s3_import-test",
        aws_request_id="req-s3-import-late-0001", get_remaining_time_in_millis=lambda: 30_000,
    )


def _upload(*keys: str) -> dict:
    return {"Records": [{"eventSource": "aws:s3", "eventName": "ObjectCreated:Put",
                         "s3": {"bucket": {"name": IMPORT_BUCKET}, "object": {"key": key}}} for key in keys]}


@pytest.fixture
def world(monkeypatch):
    """``WS`` not active for the trigger, its fresh status ``statuses[WS]`` (deleting by default), the hard delete
    built. Yields ``(invoke, handed, statuses, s3)``: ``handed`` the delete's mocked async invoke; the fresh read is
    ``late_uploads.workspace_status`` (a spy)."""
    statuses: dict = {WS: "deleting"}
    monkeypatch.setattr(base_ingestor, "workspace_active", lambda scope: scope.ws != WS)
    monkeypatch.setattr(late_uploads, "DELETE_FUNCTION", DELETE_FUNCTION)
    monkeypatch.setattr(late_uploads, "workspace_status",
                        MagicMock(side_effect=lambda _table, scope: statuses.get(scope.ws)))
    monkeypatch.setattr(late_uploads, "ingest_table", MagicMock())
    monkeypatch.setattr(late_uploads, "get_dynamodb_resource", MagicMock())
    handed = MagicMock()
    monkeypatch.setattr(late_uploads, "invoke_lambda_async", handed)
    with offline_ingestor_construction(), patch.object(handler, "s3_client") as s3, \
            patch.object(handler, "IMPORT_BUCKET", IMPORT_BUCKET):
        yield (lambda event: lambda_handler(event, _context())), handed, statuses, s3


class TestALateUploadIsHandedToTheDelete:
    @pytest.mark.parametrize("status", ["deleting", None], ids=["deleting", "gone"])
    def test_a_deleting_or_gone_workspace_hands_its_objects_to_the_delete(self, world, status):
        invoke, handed, statuses, s3 = world
        statuses[WS] = status

        result = invoke(_upload(f"ws/{WS}/src/late.csv"))

        assert result == HANDED
        handed.assert_called_once_with(DELETE_FUNCTION, {"workspace_id": WS, "late_uploads": 1})
        assert s3.mock_calls == []  # still refused: nothing read

    def test_the_event_counts_every_record_of_the_workspace_and_names_no_key(self, world):
        invoke, handed, _statuses, _s3 = world

        invoke(_upload(f"ws/{WS}/src/a.csv", f"ws/{WS}/src/b.csv"))

        handed.assert_called_once_with(DELETE_FUNCTION, {"workspace_id": WS, "late_uploads": 2})
        assert "a.csv" not in repr(handed.call_args)

    @pytest.mark.parametrize("status", ["migrating", "active"])
    def test_any_other_status_hands_nothing(self, world, status):
        invoke, handed, statuses, _s3 = world
        statuses[WS] = status

        assert invoke(_upload(f"ws/{WS}/src/late.csv")) == NOT_ACTIVE
        handed.assert_not_called()

    def test_without_the_hard_delete_nothing_is_read_or_sent(self, world, monkeypatch):
        invoke, handed, _statuses, _s3 = world
        monkeypatch.setattr(late_uploads, "DELETE_FUNCTION", "")
        read = MagicMock()
        monkeypatch.setattr(late_uploads, "workspace_status", read)

        assert invoke(_upload(f"ws/{WS}/src/late.csv")) == NOT_ACTIVE
        read.assert_not_called()
        handed.assert_not_called()

    def test_in_an_event_of_several_places_the_refused_workspace_is_handed_and_the_others_run(self, world):
        invoke, handed, _statuses, _s3 = world
        late, other = f"ws/{WS}/src/late.csv", f"ws/{OTHER_WS}/src/f.csv"

        with patch.object(handler, "_handle_in_workspace", return_value={
                "status": "success", "files_processed": 1, "items_processed": 2,
                "results": [{"file": other, "items_processed": 2}]}):
            result = invoke(_upload(late, other))

        handed.assert_called_once_with(DELETE_FUNCTION, {"workspace_id": WS, "late_uploads": 1})
        assert result["status"] == "partial"
        assert result["refused"] == [{"workspace_id": WS, "reason": "workspace_not_active", "files": [late]}]

    def test_a_failed_hand_over_raises_so_lambda_retries_the_event(self, world):
        invoke, handed, _statuses, _s3 = world
        handed.side_effect = ClientError({"Error": {"Code": "TooManyRequestsException"}}, "Invoke")

        with pytest.raises(ClientError):
            invoke(_upload(f"ws/{WS}/src/late.csv"))

    def test_the_status_is_read_afresh_not_from_the_refusals_cache(self, world):
        """The refusal's status came through a container's cache: the hand-over reads ``META`` again (a cancelled
        delete is active again)."""
        _invoke, handed, statuses, _s3 = world
        statuses[WS] = "active"

        assert late_uploads.hand_late_uploads(SCOPE, 1) is False
        read = late_uploads.workspace_status
        assert isinstance(read, MagicMock)
        read.assert_called_once()
        assert read.call_args.args[1] == SCOPE
        handed.assert_not_called()
