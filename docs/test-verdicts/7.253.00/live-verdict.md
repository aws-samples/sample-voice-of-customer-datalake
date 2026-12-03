---
item: 7.253.00
change: exemption e2e live-only df48d374350a
run: live-7254
sha: f9a8d126c0111981cb57fe399f79f1b6713bab81
time: 2026-12-03T19:28:12Z
evidence: docs/live-checks/7.253.00/b-live-7254-release.txt
result: pass
recorded_by: voc-lead-3h/live-7253
---

## Reasons

The b- release live check of 7.253.00, on b- at 7.254.00 (f9a8d126c, which holds the landed 7.253.00, fef617845; the operator's post at 19:26 UTC, the push at 19:09:05Z before the stacks' UPDATE_COMPLETE 19:15-19:22Z, the scrapers API and the chat stream at APP_VERSION 7.254.0), run live-7254, 2026-12-03 19:28-19:29 UTC: a member's GET /scrapers/connectors answered each connector's last_import_at equal to its watermark to the microsecond, GET /scrapers no scrapers; the chat, asked when the App Store connector last imported, named 2 December 2026 at 09:36 UTC, as the watermark and the run row hold; a non-member got 404 Workspace not found on both listings. All three PASS. It replaces the owner-approved gap of 2026-12-03 (owner-gap.md). Not exercised live (none exist): a connector with no watermark and a scraper's last_run, each pinned by an accepted unit test; and a scheduled run, which no accepted test or live run covers: it rests on the one _last_run watermark each ingestor writes at the end of a run, whatever started it (voc-datalake/plugins/_shared/app_reviews_utils.py for the apps), which a suite test registered under no item asserts for a scheduled app run.
