"""Mutation hardening for the iOS app-review ingestor (`handler.py`).

Before this file the handler's only test coverage was
`plugins/test_app_reviews_enabled_filter.py`, which constructs the ingestor and
pins the per-app `enabled` flag with the whole review pipeline patched out
(`test_itunes_client.py` never imports the handler at all). A mutation run
therefore found every literal in `_load_app_configs`, `_collect_reviews_for_app`,
`_format_review` and `lambda_handler` unobserved:

* the WIRE SHAPE of a formatted review — `channel` is `app_review_ios`, the
  text is `title + "\\n\\n" + body` (body alone without a title), the author
  defaults to `Anonymous`, an empty developer response is `None`, the URL is
  `https://apps.apple.com/app/id<app_id>` and the per-app source platform is
  `<name>_iOS`. The processor and the dashboard read these keys verbatim.
* how a stored config becomes an `IOSAppConfig`: whitespace stripped, a numeric
  `app_id` stringified, `enabled` defaulting to True, `max_reviews_per_run`
  defaulting to 500 when absent AND when unparsable, and the legacy flat keys
  (`app_name` + `app_id`) still accepted.
* the collection contract with `itunes_client`: every curated storefront is
  fetched exactly once, shuffled, with the configured limit and sort order and
  the shared session; duplicates across storefronts keep the first copy; the
  result is newest-first and capped.
* that `lambda_handler` is actually wrapped — Lambda context keys reach the
  logger, the `iOS_<app>_Reviews` and `ColdStart` metrics are flushed as EMF,
  and the handler is registered with the tracer.

The run also showed `max_countries` to be dead (always None, so its slice
branch could never run); it was deleted rather than tested.
"""
import importlib
import json
import sys
from collections.abc import Generator
from contextlib import contextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, call, patch

import pytest
from aws_lambda_powertools.metrics.provider.cold_start import reset_cold_start_flag

from _shared.app_reviews_health import StorefrontFetch
from _shared.base_ingestor import logger, metrics, tracer
from _shared.raw_source import RAW_SOURCE_KEY
from _shared.test.ingestor_fixtures import (
    UNCLEAN_APP_NAME,
    FakeWatermarks,
    assert_override_is_the_saved_source,
    offline_ingestor_construction,
    with_mock_circuit_breaker,
)
from _shared.test.scoped_secret import scoped_secret
from _shared.test.sqs_response_fixtures import echo_batch_success
from _shared.test.workspace_fixtures import (
    EVENTS_NAMING_NO_WORKSPACE,
    EVENTS_WITH_A_MALFORMED_WORKSPACE,
    OTHER_WS,
    REFUSED,
    SCHEDULED_TICK,
    SCOPE,
    WS,
    ws_event,
)
from shared.test.clock import held_now
from shared.test.emf_fixtures import emf_metric_names
from shared.ws_repo import ws_table

IOS_DIR = Path(__file__).resolve().parent
HANDLER_MODULE = "app_reviews_ios.ingestor.handler"
# Both app-review plugins ship same-named flat modules; the Android ones must
# not be the cached copies when this handler is imported.
_FLAT_MODULES = ("models", "countries", "play_client", "itunes_client")


def _import_handler():
    """Import the iOS handler fresh, with its flat sibling imports resolving here."""
    for name in _FLAT_MODULES:
        sys.modules.pop(name, None)
    ios_dir = str(IOS_DIR)
    if ios_dir in sys.path:
        sys.path.remove(ios_dir)
    sys.path.insert(0, ios_dir)
    sys.modules.pop(HANDLER_MODULE, None)
    return importlib.import_module(HANDLER_MODULE)


@pytest.fixture(scope="module")
def handler():
    return _import_handler()


@contextmanager
def _ingestor(handler, secret: dict | None = None, *, execution_id=None) -> Generator[Any, None, None]:
    """Construct an `IOSAppReviewsIngestor` offline from *secret* (bare keys)."""
    session = MagicMock(name="session")
    with (
        offline_ingestor_construction(),
        patch("_shared.plugin_secrets.get_secret", return_value=scoped_secret(**(secret or {}))),
        patch.object(handler, "create_session", return_value=session) as create_session,
    ):
        ingestor = handler.IOSAppReviewsIngestor(SCOPE, execution_id=execution_id)
    ingestor.created_session = session
    ingestor.create_session_calls = create_session.call_args_list
    yield ingestor


def _configs(*entries: dict) -> dict:
    return {"configs": json.dumps(list(entries))}


ONE_APP = _configs({"app_name": "MyApp", "app_id": "123", "max_reviews_per_run": "7"})


class TestAnItemSetAside:
    """7.624.00: an item SQS refused as malformed and the base set aside is a run warning, so a later part's completed
    row carries it with every part's (app_reviews_parts.py)."""

    def test_is_a_run_warning(self, handler):
        with _ingestor(handler, ONE_APP) as ingestor:
            pass
        ingestor.report_set_aside("ios_123_r1: set aside, SQS refused it (MessageTooLong); its raw object: raw/x")
        assert (ingestor.run_warnings, ingestor.set_aside_errors) == (
            ["ios_123_r1: set aside, SQS refused it (MessageTooLong); its raw object: raw/x"], [])


class TestAFailedSendMovesNoWatermark:
    """7.624.00: the app's watermarks (``<app>_last_published_at``, ``<app>_last_run``, ``<app>_last_count``) move
    only once its reviews were sent; a failed send leaves them, so the next scheduled run reads the reviews again."""

    KINDS = ("last_published_at", "last_run", "last_count")

    @staticmethod
    def _run(handler, table: FakeWatermarks, *, fail: bool) -> list[str]:
        """One scheduled run of ONE_APP (one review on the us storefront): the bodies the queue was sent."""
        with _ingestor(handler, ONE_APP) as ingestor:
            pass
        ingestor.watermarks_table = ws_table(SCOPE, table, key="source")
        ingestor.aggregates_table = MagicMock()
        with_mock_circuit_breaker(ingestor)
        sent: list[str] = []

        def queue(**kwargs) -> dict:
            sent.extend(json.loads(e["MessageBody"])["text"] for e in kwargs["Entries"])
            if fail:
                return {"Successful": [], "Failed": [{"Id": e["Id"], "SenderFault": True, "Code": "Lost",
                                                      "Message": "lost"} for e in kwargs["Entries"]]}
            return echo_batch_success(**kwargs)

        ingestor._sqs.send_message_batch.side_effect = queue
        with (
            patch.object(handler, "fetch_reviews_for_country") as fetch,
            patch.object(handler.random, "shuffle"),
            patch("_shared.base_ingestor.RAW_DATA_BUCKET", ""),
            patch("_shared.sqs_utils.metrics"),
        ):
            fetch.side_effect = lambda **kw: StorefrontFetch(
                [_review("r1", _dated(3))] if kw["country"] == "us" else [])
            with suppress(RuntimeError):
                ingestor.run()
        return sent

    def test_a_failed_send_moves_none_and_the_next_run_reads_the_review_again(self, handler):
        table = FakeWatermarks()
        first = self._run(handler, table, fail=True)
        moved = {kind: f"WS#{WS}#test_source#MyApp_{kind}" in table.values for kind in self.KINDS}
        again = self._run(handler, table, fail=False)
        assert (len(first), moved, again == first) == (1, dict.fromkeys(self.KINDS, False), True)
        assert {kind: f"WS#{WS}#test_source#MyApp_{kind}" in table.values for kind in self.KINDS} == dict.fromkeys(
            self.KINDS, True)


class TestConstruction:
    def test_a_bare_construction_has_no_execution_id(self, handler):
        with offline_ingestor_construction(), patch.object(handler, "create_session"):
            assert handler.IOSAppReviewsIngestor(SCOPE).execution_id is None

    def test_the_scope_is_the_runs_workspace(self, handler):
        with _ingestor(handler) as ingestor:
            assert ingestor.scope == SCOPE

    def test_the_execution_id_reaches_the_base_ingestor(self, handler):
        with _ingestor(handler, execution_id="exec-1") as ingestor:
            assert ingestor.execution_id == "exec-1"

    def test_one_shared_session_is_created_with_the_client_defaults(self, handler):
        with _ingestor(handler) as ingestor:
            assert ingestor.create_session_calls == [call()]
            assert ingestor.session is ingestor.created_session

    def test_sort_order_defaults_to_most_recent(self, handler):
        with _ingestor(handler) as ingestor:
            assert ingestor.sort_by == "most_recent"

    def test_a_configured_sort_order_wins(self, handler):
        with _ingestor(handler, {"sort_by": "most_helpful"}) as ingestor:
            assert ingestor.sort_by == "most_helpful"


class TestLoadAppConfigs:
    def test_an_array_entry_is_stripped_stringified_and_parsed(self, handler):
        secret = _configs({
            "app_name": "  My App ",
            "app_id": 123,
            "enabled": False,
            "max_reviews_per_run": "50",
        })
        with _ingestor(handler, secret) as ingestor:
            assert ingestor.app_configs == [
                handler.IOSAppConfig(
                    name="My App", app_id="123", enabled=False, max_reviews_per_run=50
                )
            ]

    def test_an_entry_with_only_an_app_id_gets_every_default(self, handler):
        with _ingestor(handler, _configs({"app_id": "42"})) as ingestor:
            assert ingestor.app_configs == [
                handler.IOSAppConfig(name="", app_id="42", enabled=True, max_reviews_per_run=500)
            ]

    @pytest.mark.parametrize("bad", [None, "", "  ", "id123", "123/../../lookup", "12?x=1", "1" * 16, "\u0661\u0662\u0663"])
    def test_an_entry_whose_app_id_is_not_a_store_id_is_skipped_and_logged(self, handler, bad):
        """A run trusts no stored row: the id reaches the store's RSS path, so only digits pass (G38)."""
        entry = {"app_name": "Bad"} if bad is None else {"app_name": "Bad", "app_id": bad}
        secret = _configs(entry, {"app_name": "Good", "app_id": " 42 "})
        with (
            patch("_shared.app_reviews_config.logger") as utils_logger,
            _ingestor(handler, secret) as ingestor,
        ):
            pass
        assert [(app.name, app.app_id) for app in ingestor.app_configs] == [("Good", "42")]
        assert call("Skipping invalid iOS app config: app_id is not a numeric App Store id") in (
            utils_logger.warning.call_args_list
        )

    def test_a_legacy_app_id_that_is_not_a_store_id_builds_nothing(self, handler):
        with _ingestor(handler, {"app_name": "Legacy", "app_id": "777/reviews"}) as ingestor:
            assert ingestor.app_configs == []

    def test_an_app_id_of_15_digits_is_kept(self, handler):
        with _ingestor(handler, _configs({"app_id": "9" * 15})) as ingestor:
            assert [app.app_id for app in ingestor.app_configs] == ["9" * 15]

    @pytest.mark.parametrize("raw", ["abc", "0", "-5", ""])
    def test_an_unparsable_review_cap_falls_back_to_500(self, handler, raw):
        with _ingestor(handler, _configs({"app_id": "1", "max_reviews_per_run": raw})) as ingestor:
            assert ingestor.app_configs[0].max_reviews_per_run == 500

    def test_the_legacy_flat_keys_still_build_one_enabled_config(self, handler):
        secret = {"app_name": "Legacy", "app_id": "777", "max_reviews_per_run": "25"}
        with _ingestor(handler, secret) as ingestor:
            assert ingestor.app_configs == [
                handler.IOSAppConfig(
                    name="Legacy", app_id="777", enabled=True, max_reviews_per_run=25
                )
            ]

    def test_legacy_keys_need_the_app_id_key_by_name(self, handler):
        with _ingestor(handler, {"app_name": "Legacy", "package_name": "777"}) as ingestor:
            assert ingestor.app_configs == []

    @pytest.mark.parametrize(("raw", "expected"), [("0", 0), ("1440", 1440), (180, 180), ("", None), ("junk", None)])
    def test_an_entry_carries_its_own_frequency(self, handler, raw, expected):
        with _ingestor(handler, _configs({"app_id": "1", "frequency_minutes": raw})) as ingestor:
            assert ingestor.app_configs[0].frequency_minutes == expected

    def test_an_entry_frequency_wins_over_the_plugin_one_and_absent_falls_back(self, handler):
        secret = {**_configs({"app_id": "1", "frequency_minutes": "0"}, {"app_id": "2"}), "frequency_minutes": "30"}
        with _ingestor(handler, secret) as ingestor:
            assert [ingestor.frequency_for(app) for app in ingestor.app_configs] == [0, 30]

    def test_an_entry_carries_its_own_sort_order(self, handler):
        with _ingestor(handler, _configs({"app_id": "1", "sort_by": " most_recent "})) as ingestor:
            assert ingestor.app_configs[0].sort_by == "most_recent"

    def test_an_unparsable_configs_array_is_reported_as_the_ios_array(self, handler):
        with (
            patch("_shared.app_reviews_config.logger") as utils_logger,
            _ingestor(handler, {"configs": "{not json"}) as ingestor,
        ):
            pass
        assert ingestor.app_configs == []
        (message,), _ = utils_logger.warning.call_args
        assert message.startswith("Failed to parse iOS configs array: ")


def _review(review_id: str, date: datetime | None, **extra) -> dict:
    return {"id": review_id, "title": f"t{review_id}", "review": f"r{review_id}", "date": date, **extra}


def _dated(day: int) -> datetime:
    return datetime(2024, 5, day, tzinfo=UTC)


class TestCollectReviewsForApp:
    @pytest.fixture
    def collect(self, handler):
        """(ingestor, fetch mock, collect(by_country)) with a deterministic storefront order."""
        with _ingestor(handler, ONE_APP) as ingestor:
            pass
        app = ingestor.app_configs[0]
        with (
            patch.object(handler, "fetch_reviews_for_country") as fetch,
            patch.object(handler.random, "shuffle") as shuffle,
        ):
            def run(by_country: dict[str, list[dict]], failures: dict[str, str] | None = None):
                fetch.side_effect = lambda **kw: StorefrontFetch(
                    list(by_country.get(kw["country"], [])), (failures or {}).get(kw["country"]),
                )
                return ingestor._collect_reviews_for_app(app)

            yield ingestor, fetch, shuffle, run

    def test_every_curated_storefront_is_fetched_once_in_the_shuffled_order(self, collect, handler):
        _, fetch, shuffle, run = collect
        run({})
        assert [c.kwargs["country"] for c in fetch.call_args_list] == list(handler.IOS_COUNTRIES)
        assert len(handler.IOS_COUNTRIES) == 40
        assert shuffle.call_args_list == [call(list(handler.IOS_COUNTRIES))]

    def test_each_fetch_carries_the_app_limit_sort_order_and_shared_session(self, collect):
        ingestor, fetch, _, run = collect
        run({})
        assert fetch.call_args_list[0] == call(
            app_id="123",
            country="us",
            session=ingestor.created_session,
            limit=7,
            sort_by="most_recent",
        )

    def test_a_review_seen_in_two_storefronts_keeps_the_first_copy(self, collect):
        _, _, _, run = collect
        result = run({
            "us": [_review("r1", _dated(1), version="us-copy")],
            "gb": [_review("r1", _dated(1), version="gb-copy")],
        })
        assert result == [{
            "id": "r1",
            "title": "tr1",
            "review": "rr1",
            "date": _dated(1),
            "version": "us-copy",
            "composite_id": "ios_123_r1",
            "country": "us",
        }]

    def test_the_result_is_newest_first_and_capped_at_the_app_limit(self, collect):
        ingestor, _, _, run = collect
        ingestor.app_configs[0].max_reviews_per_run = 2
        result = run({
            "us": [_review("old", _dated(1)), _review("mid", _dated(2))],
            "gb": [_review("new", _dated(3))],
        })
        assert [r["composite_id"] for r in result] == ["ios_123_new", "ios_123_mid"]

    def test_an_undated_review_sorts_last(self, collect):
        _, _, _, run = collect
        result = run({"us": [_review("undated", None), _review("dated", _dated(1))]})
        assert [r["id"] for r in result] == ["dated", "undated"]

    def test_failed_storefronts_are_warned_and_reach_the_run_row(self, collect):
        ingestor, _, _, run = collect
        with patch("_shared.app_reviews_health.logger") as health_logger:
            run({"us": [_review("r1", _dated(1))]}, failures={"gb": "HTTP 403", "kr": "HTTP 403", "jp": "MaxRetryError"})
        (warning,), _ = health_logger.warning.call_args
        assert warning == ("iOS MyApp (123): 3 of 40 storefronts failed - HTTP 403 x2 (gb, kr); MaxRetryError x1 (jp)")
        (summary,), kwargs = health_logger.info.call_args
        assert summary == "iOS MyApp (123): 1 storefronts with reviews, 36 empty, 3 failed, 1 reviews"
        assert kwargs["extra"]["storefront_summary"]["storefronts_failed"] == 3
        assert ingestor.run_warnings == ["MyApp: 3 storefronts failed (HTTP 403 x2; MaxRetryError x1)"]

    def test_no_failed_storefront_logs_only_the_summary(self, collect):
        ingestor, _, _, run = collect
        with patch("_shared.app_reviews_health.logger") as health_logger:
            run({"us": [_review("r1", _dated(1))]})
        health_logger.warning.assert_not_called()
        health_logger.info.assert_called_once()
        assert ingestor.run_warnings == []

    def test_the_app_connector_sort_order_wins_over_the_plugin_one(self, collect):
        ingestor, fetch, _, run = collect
        ingestor.app_configs[0].sort_by = "most_helpful"
        run({})
        assert fetch.call_args_list[0].kwargs["sort_by"] == "most_helpful"


class TestWatermarkUsesTheReviewDate:
    """`DATE_FIELD` is what the shared pipeline reads to compare a review with the
    `<app>_last_published_at` watermark and to advance it; a wrong field name
    would re-ingest every review on every scheduled run and never move the mark."""

    def test_a_scheduled_run_yields_only_reviews_newer_than_the_watermark(self, handler):
        with _ingestor(handler, ONE_APP) as ingestor:
            pass
        table = MagicMock()
        ingestor.watermarks_table = ws_table(SCOPE, table, key='source')
        table.get_item.return_value = {
            "Item": {"value": "2024-05-02T00:00:00+00:00"}
        }
        with (
            patch.object(handler, "fetch_reviews_for_country") as fetch,
            patch.object(handler.random, "shuffle"),
        ):
            fetch.side_effect = lambda **kw: StorefrontFetch(
                [_review("older", _dated(1)), _review("newer", _dated(3))]
                if kw["country"] == "us" else []
            )
            yielded = list(ingestor.fetch_new_items())

        assert [item["id"] for item in yielded] == ["ios_123_newer"]
        assert call(Key={"source": f"WS#{WS}#test_source#MyApp_last_published_at"}) in table.get_item.call_args_list
        written = {
            c.kwargs["Item"]["source"]: c.kwargs["Item"]["value"]
            for c in table.put_item.call_args_list
        }
        assert written[f"WS#{WS}#test_source#MyApp_last_published_at"] == "2024-05-03T00:00:00+00:00"


def test_the_source_platform_is_the_one_the_save_route_answers(handler):
    """An iOS review's override is the source its save route answers, for a name the schema cleans."""
    app_config = {"app_name": UNCLEAN_APP_NAME, "app_id": "123"}
    with _ingestor(handler, _configs(app_config)) as ingestor:
        item = ingestor._format_review({"composite_id": "c"}, ingestor.app_configs[0])
        assert_override_is_the_saved_source(item, "app_reviews_ios", app_config)


class TestFormatReview:
    @pytest.fixture
    def fmt(self, handler):
        with _ingestor(handler, ONE_APP) as ingestor:
            pass
        ingestor.brand_name = "Acme"
        app = ingestor.app_configs[0]
        return ingestor, lambda review: ingestor._format_review(review, app)

    def test_a_full_review_formats_to_the_pipeline_schema(self, fmt):
        _, format_review = fmt
        assert format_review({
            "composite_id": "ios_123_r1",
            "title": "Great",
            "review": "Loved it",
            "rating": 5,
            "date": _dated(1),
            "user_name": "jane",
            "country": "gb",
            "developer_response": "Thanks!",
            "rss_entry": {"id": {"label": "r1"}},
        }) == {
            "id": "ios_123_r1",
            "channel": "app_review_ios",
            "text": "Great\n\nLoved it",
            "title": "Great",
            "rating": 5,
            "created_at": "2024-05-01T00:00:00+00:00",
            "url": "https://apps.apple.com/app/id123",
            "author": "jane",
            "brand_handles_matched": ["Acme"],
            "source_platform_override": "MyApp_iOS",
            "app_name": "MyApp",
            "app_identifier": "123",
            "country": "gb",
            "developer_response": "Thanks!",
            # The feed entry as received, for the raw archive (_shared/raw_source.py).
            RAW_SOURCE_KEY: {"id": {"label": "r1"}},
        }

    def test_a_bare_review_gets_every_default(self, fmt):
        ingestor, format_review = fmt
        ingestor.brand_name = ""
        with held_now() as now:
            formatted = format_review({"composite_id": "ios_123_r2"})
        created_at = formatted.pop("created_at")
        assert formatted == {
            "id": "ios_123_r2",
            "channel": "app_review_ios",
            "text": "",
            "title": "",
            "rating": None,
            "url": "https://apps.apple.com/app/id123",
            "author": "Anonymous",
            "brand_handles_matched": [],
            "source_platform_override": "MyApp_iOS",
            "app_name": "MyApp",
            "app_identifier": "123",
            "country": "",
            "developer_response": None,
            RAW_SOURCE_KEY: None,
        }
        assert created_at == now.isoformat()

    @pytest.mark.parametrize(("review", "text"), [
        ({"title": "Great", "review": "Loved it"}, "Great\n\nLoved it"),
        ({"title": "", "review": "Loved it"}, "Loved it"),
        ({"review": "Loved it"}, "Loved it"),
        ({"title": "Great"}, "Great\n\n"),
    ])
    def test_the_text_is_title_blank_line_body_or_body_alone(self, fmt, review, text):
        _, format_review = fmt
        assert format_review({"composite_id": "x", **review})["text"] == text

    @pytest.mark.parametrize(("raw", "stored"), [
        ("Thanks!", "Thanks!"),
        ("", None),
        (None, None),
    ])
    def test_an_empty_developer_response_is_stored_as_none(self, fmt, raw, stored):
        _, format_review = fmt
        formatted = format_review({"composite_id": "x", "developer_response": raw})
        assert formatted["developer_response"] == stored

    def test_a_string_date_is_passed_through(self, fmt):
        _, format_review = fmt
        assert format_review({"composite_id": "x", "date": "2024-05-01"})["created_at"] == "2024-05-01"


@pytest.fixture
def lambda_context():
    # A plain namespace, not a MagicMock: Powertools treats anything that has
    # `state` and `lambda_context` attributes as a Step Functions durable context.
    return SimpleNamespace(
        function_name="voc-ios-reviews-test",
        memory_limit_in_mb=512,
        invoked_function_arn="arn:aws:lambda:us-east-1:123456789:function:voc-ios-reviews-test",
        aws_request_id="req-ios-1",
    )


class TestLambdaHandler:
    """`lambda_handler` runs the real ingestor end to end; only AWS and the
    App Store client are stubbed."""

    @pytest.fixture
    def invoke(self, handler, lambda_context):
        metrics.clear_metrics()
        reset_cold_start_flag()
        logger.remove_keys(["function_name", "cold_start"])
        session = MagicMock(name="session")
        with (
            offline_ingestor_construction(),
            patch("_shared.base_ingestor.get_sqs_client") as get_sqs,
            patch("_shared.plugin_secrets.get_secret", return_value=scoped_secret(**ONE_APP)),
            patch.object(handler, "create_session", return_value=session) as create_session,
            patch.object(handler, "fetch_reviews_for_country") as fetch,
            patch.object(handler.random, "shuffle"),
            patch.object(handler.IOSAppReviewsIngestor, "run", autospec=True) as run,
        ):
            def real_run(ingestor):
                with_mock_circuit_breaker(ingestor)
                return handler.IOSAppReviewsIngestor.__mro__[1].run(ingestor)

            get_sqs.return_value.send_message_batch.side_effect = echo_batch_success
            run.side_effect = real_run
            fetch.side_effect = lambda **kw: StorefrontFetch(
                [_review("r1", _dated(1), rating=4)] if kw["country"] == "us" else []
            )
            # The Lambda, its review fetch, the per-construction session factory and the SQS client.
            yield SimpleNamespace(
                run=lambda event: handler.lambda_handler(event, lambda_context), fetch=fetch,
                create_session=create_session, sqs=get_sqs.return_value,
            )
        metrics.clear_metrics()

    @staticmethod
    def _queued_workspaces(sqs: MagicMock) -> list[str]:
        return [json.loads(entry["MessageBody"])["workspace_id"]
                for c in sqs.send_message_batch.call_args_list for entry in c.kwargs["Entries"]]

    def test_a_scheduled_run_ingests_every_configured_app(self, invoke):
        # A fan-out's per-workspace invoke carries only the workspace id.
        assert invoke.run(ws_event()) == {"status": "success", "items_processed": 1}
        assert invoke.fetch.call_count == 40
        assert self._queued_workspaces(invoke.sqs) == [WS]

    def test_a_run_in_another_workspace_queues_its_reviews_there(self, invoke):
        assert invoke.run({"workspace_id": OTHER_WS}) == {"status": "success", "items_processed": 1}
        assert self._queued_workspaces(invoke.sqs) == [OTHER_WS]

    @pytest.mark.parametrize("event", EVENTS_WITH_A_MALFORMED_WORKSPACE)
    def test_an_event_naming_a_malformed_workspace_is_refused_and_builds_nothing(self, invoke, event):
        assert invoke.run(event) == REFUSED
        invoke.create_session.assert_not_called()  # no ingestor was constructed
        assert invoke.fetch.call_count == 0
        invoke.sqs.send_message_batch.assert_not_called()

    @pytest.mark.parametrize("event", [*EVENTS_NAMING_NO_WORKSPACE, {"execution_id": "e"}])
    def test_an_event_naming_no_workspace_runs_deployment_wide(self, handler, invoke, event):
        with (
            patch.object(handler.IOSAppReviewsIngestor, "__init__", autospec=True,
                         side_effect=handler.IOSAppReviewsIngestor.__init__) as init,
            patch("_shared.base_ingestor.fan_out_once") as fan_out,
        ):
            assert invoke.run(event) == {"status": "success", "items_processed": 1}
        (_, scope), kwargs = init.call_args
        assert (scope, kwargs) == (None, {"execution_id": event.get("execution_id")})
        assert invoke.fetch.call_count == 40
        bodies = [json.loads(entry["MessageBody"])
                  for c in invoke.sqs.send_message_batch.call_args_list for entry in c.kwargs["Entries"]]
        assert len(bodies) == 1
        assert "workspace_id" not in bodies[0]
        fan_out.assert_not_called()

    def test_the_scheduled_tick_fans_out_then_runs_deployment_wide(self, invoke):
        order: list[str] = []

        def queue(**kwargs) -> dict:
            order.append("queued")
            return echo_batch_success(**kwargs)

        invoke.sqs.send_message_batch.side_effect = queue
        with patch("_shared.base_ingestor.fan_out_once", side_effect=lambda *_: order.append("fan_out")) as fan_out:
            assert invoke.run(SCHEDULED_TICK) == {"status": "success", "items_processed": 1}
        fan_out.assert_called_once_with("test_source", SCHEDULED_TICK)
        assert order == ["fan_out", "queued"]
        body = json.loads(invoke.sqs.send_message_batch.call_args.kwargs["Entries"][0]["MessageBody"])
        assert "workspace_id" not in body

    def test_the_event_app_id_narrows_the_run_to_that_app(self, invoke):
        with patch("_shared.app_reviews_utils.logger") as utils_logger:
            assert invoke.run(ws_event(app_id="999")) == {"status": "success", "items_processed": 0}
        assert invoke.fetch.call_count == 0
        assert utils_logger.warning.call_args == call("No iOS app configurations found")

    def test_the_lambda_context_reaches_the_logger(self, invoke, lambda_context):
        invoke.run(ws_event())
        assert logger.get_current_keys()["function_name"] == lambda_context.function_name

    def test_the_review_count_and_cold_start_are_flushed_as_emf(self, invoke, capsys):
        invoke.run(ws_event())
        names = emf_metric_names(capsys.readouterr().out)
        assert {"iOS_MyApp_Reviews", "ColdStart"} <= names

    def test_the_lambda_context_reaches_run_for_event_as_the_time_budget(self, handler, lambda_context):
        with patch.object(handler.IOSAppReviewsIngestor, "run_for_event", return_value={}) as run_for_event:
            handler.lambda_handler(ws_event(execution_id="e"), lambda_context)
        assert run_for_event.call_args.args == (ws_event(execution_id="e"), lambda_context)

    def test_the_handler_is_registered_with_the_tracer(self):
        with patch.object(tracer, "capture_lambda_handler", side_effect=lambda f: f) as capture:
            module = _import_handler()
        (wrapped,), _ = capture.call_args
        assert capture.call_count == 1
        assert wrapped.__name__ == "lambda_handler"
        # The tracer sits between the logger (outermost) and the metrics flush.
        assert module.lambda_handler.__wrapped__ is wrapped


class TestRadarBrand:
    """`radar_brand` on an iOS connector config travels on each of its reviews (docs/radar.md)."""

    def _review(self, handler, secret) -> dict:
        with _ingestor(handler, secret) as ingestor:
            pass
        return ingestor._format_review({"composite_id": "c", "review": "Hi", "date": None}, ingestor.app_configs[0])

    def test_a_radar_connector_stamps_every_review(self, handler):
        item = self._review(handler, _configs({"app_name": "Rival", "app_id": "9", "radar_brand": "initech"}))
        assert item["radar_brand_key"] == "initech"

    def test_an_ordinary_connector_carries_no_key(self, handler):
        assert "radar_brand_key" not in self._review(handler, ONE_APP)
