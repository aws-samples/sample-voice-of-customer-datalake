"""A workspace's file that lands while the workspace has the S3 import turned off is never read (8.00.00).

The S3 import API refuses a new upload link, folder or reprocess in a workspace without the plugin on (409), but a
link issued before the plugin was turned off (a trial's pause) still lands its file. The ingestor reads whether the
plugin is on in the workspace once per run (``_shared/base_ingestor.py`` ``plugin_enabled_in``, never cached: a
deployment-only plugin, on while the deployment enables it and the workspace is active and not a paused trial), and a file of a run whose plugin is off gets its history row ("skipped: plugin paused") and stays where
it is: no S3 read, nothing queued, nothing moved or deleted (TENETS.md D1).
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from _shared import base_ingestor
from _shared.test.ingestor_fixtures import offline_ingestor_construction
from _shared.test.s3_import_fixtures import serve_staged_file
from _shared.test.workspace_fixtures import SCOPE, WS
from s3_import.ingestor import handler
from s3_import.ingestor.handler import lambda_handler

IMPORT_BUCKET = "import-bucket"
CSV = b"text,rating\nGreat flight,5\n"
FILES = (f"ws/{WS}/reviews/a.csv", f"ws/{WS}/reviews/b.csv")


def _context() -> SimpleNamespace:
    return SimpleNamespace(
        function_name="voc-ingestor-s3_import-test", memory_limit_in_mb=512,
        invoked_function_arn="arn:aws:lambda:us-east-1:123456789012:function:voc-ingestor-s3_import-test",
        aws_request_id="req-s3-import-paused-0001", get_remaining_time_in_millis=lambda: 30_000,
    )


def _upload(*keys: str) -> dict:
    return {"Records": [{"eventSource": "aws:s3", "eventName": "ObjectCreated:Put",
                         "s3": {"bucket": {"name": IMPORT_BUCKET}, "object": {"key": key}}} for key in keys]}


@pytest.fixture
def world(monkeypatch):
    """The handler offline. Yields ``(invoke, enabled, s3, recorded, sent)``: ``enabled`` the plugin check (a mock, on
    by default), ``recorded`` every import-history row written, ``sent`` every batch queued."""
    enabled = MagicMock(return_value=True)
    monkeypatch.setattr(handler, "plugin_enabled_in", enabled)
    recorded: list = []
    sent: list = []
    real_class = handler.S3ImportIngestor

    def build(scope, **kwargs):
        ingestor = real_class(scope, **kwargs)
        ingestor.source_platform = "s3_import"
        ingestor.normalize_item = lambda item, *_args, **_kwargs: dict(item)
        ingestor.send_to_queue = lambda items: sent.append(items) or len(items)
        return ingestor

    monkeypatch.setattr(handler, "record_import_run", lambda _table, run: recorded.append(run))
    with offline_ingestor_construction(), patch.object(handler, "s3_client") as s3, \
            patch.object(handler, "IMPORT_BUCKET", IMPORT_BUCKET), patch.object(handler, "S3ImportIngestor", build):
        serve_staged_file(s3, CSV)
        yield (lambda event: lambda_handler(event, _context())), enabled, s3, recorded, sent


class TestAPausedPluginsFileIsKeptUnread:
    def test_each_file_is_recorded_skipped_and_never_read_moved_or_deleted(self, world):
        invoke, enabled, s3, recorded, sent = world
        enabled.return_value = False
        answer = invoke(_upload(*FILES))
        assert answer["items_processed"] == 0
        assert [run.errors for run in recorded] == [[handler.PLUGIN_PAUSED]] * 2
        assert handler.PLUGIN_PAUSED.startswith("skipped: plugin paused")
        assert [run.raw_s3_key for run in recorded] == [f"s3://{IMPORT_BUCKET}/{key}" for key in FILES]
        assert [(run.counts.received, run.counts.imported) for run in recorded] == [(0, 0)] * 2
        assert sent == []
        # no S3 call at all: not read, and nothing copied, moved or deleted
        assert s3.method_calls == []

    def test_the_plugin_is_read_once_per_run_in_the_runs_workspace(self, world):
        invoke, enabled, _s3, _recorded, _sent = world
        enabled.return_value = False
        invoke(_upload(*FILES))
        enabled.assert_called_once_with(SCOPE, "s3_import")


class TestOtherwiseTheFileIsImported:
    def test_with_the_plugin_on_the_file_is_read_and_queued(self, world):
        invoke, enabled, s3, recorded, sent = world
        answer = invoke(_upload(FILES[0]))
        assert answer["items_processed"] == 1
        assert len(sent) == 1
        s3.get_object.assert_called_once()
        assert [run.errors for run in recorded] == [[]]
        enabled.assert_called_once_with(SCOPE, "s3_import")

    def test_a_deployment_wide_run_reads_no_plugin_row(self, world):
        invoke, enabled, _s3, _recorded, sent = world
        answer = invoke(_upload("reviews/a.csv"))
        assert answer["items_processed"] == 1
        assert len(sent) == 1
        enabled.assert_not_called()

    def test_a_failed_read_raises_so_lambda_retries_the_upload(self, world):
        invoke, enabled, s3, recorded, _sent = world
        enabled.side_effect = ClientError({"Error": {"Code": "ProvisionedThroughputExceededException"}}, "GetItem")
        with pytest.raises(ClientError):
            invoke(_upload(FILES[0]))
        assert s3.method_calls == []
        assert recorded == []


class TestPluginEnabledIn:
    """``base_ingestor.plugin_enabled_in``: shared/workspace_plugin_settings.py ``plugin_is_enabled``, the S3 import
    API's check too. s3_import is deployment-only (no workspace enables it, no ``PLUGIN#`` row): on while the deployment
    enables it and the workspace is active and not a paused trial, its ``META`` read strongly consistent."""

    @pytest.fixture
    def table(self, monkeypatch):
        table = MagicMock()
        monkeypatch.setattr(base_ingestor, "WORKSPACES_TABLE", "voc-workspaces")
        monkeypatch.setattr(base_ingestor, "workspaces_table", lambda: table)
        monkeypatch.setenv("ENABLED_SOURCES", '["webscraper", "s3_import"]')
        return table

    def test_on_in_an_active_workspace_with_no_plugin_row(self, table):
        table.get_item.return_value = {"Item": {"pk": f"WS#{WS}", "sk": "META", "status": "active"}}
        assert base_ingestor.plugin_enabled_in(SCOPE, "s3_import") is True
        table.get_item.assert_called_once_with(
            Key={"pk": f"WS#{WS}", "sk": "META"}, ConsistentRead=True, ProjectionExpression="#a0, #a1, #a2, #a3",
            ExpressionAttributeNames={"#a0": "pk", "#a1": "sk", "#a2": "status", "#a3": "trial"})

    @pytest.mark.parametrize("meta", [
        {"status": "active", "trial": {"days": 30, "paused_at": "2026-12-01T00:00:00+00:00"}},
        {"status": "deleting"},
        None,
    ])
    def test_off_in_a_paused_trial_or_an_inactive_workspace(self, table, meta):
        table.get_item.return_value = {} if meta is None else {"Item": {"pk": f"WS#{WS}", "sk": "META", **meta}}
        assert base_ingestor.plugin_enabled_in(SCOPE, "s3_import") is False

    def test_a_converted_trial_is_on(self, table):
        trial = {"paused_at": "2026-12-01T00:00:00+00:00", "converted_at": "2026-12-02T00:00:00+00:00"}
        table.get_item.return_value = {"Item": {"status": "active", "trial": trial}}
        assert base_ingestor.plugin_enabled_in(SCOPE, "s3_import") is True

    def test_off_when_the_deployment_does_not_enable_it_and_nothing_is_read(self, table, monkeypatch):
        monkeypatch.setenv("ENABLED_SOURCES", '["webscraper"]')
        assert base_ingestor.plugin_enabled_in(SCOPE, "s3_import") is False
        table.get_item.assert_not_called()

    def test_another_plugin_still_reads_its_row(self, table):
        table.get_item.side_effect = [{"Item": {"pk": "PLUGIN#webscraper"}}, {}]
        assert base_ingestor.plugin_enabled_in(SCOPE, "webscraper") is True
        assert base_ingestor.plugin_enabled_in(SCOPE, "webscraper") is False
        table.get_item.assert_called_with(Key={"pk": "PLUGIN#webscraper", "sk": f"WS#{WS}"}, ConsistentRead=True,
                                          ProjectionExpression="pk")

    def test_a_paused_workspaces_late_file_is_skipped_unread(self, table, world, monkeypatch):
        invoke, enabled, s3, recorded, sent = world
        monkeypatch.setattr(handler, "plugin_enabled_in", base_ingestor.plugin_enabled_in)
        table.get_item.return_value = {"Item": {"status": "active", "trial": {"paused_at": "2026-12-01T00:00:00Z"}}}
        invoke(_upload(FILES[0]))
        assert [run.errors for run in recorded] == [[handler.PLUGIN_PAUSED]]
        assert (sent, s3.method_calls) == ([], [])
        enabled.assert_not_called()

    def test_refuses_without_the_workspaces_table(self, monkeypatch):
        monkeypatch.setattr(base_ingestor, "WORKSPACES_TABLE", "")
        with pytest.raises(base_ingestor.ConfigurationError):
            base_ingestor.plugin_enabled_in(SCOPE, "s3_import")
