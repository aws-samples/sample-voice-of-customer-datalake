---
item: 7.247.00
change: exemption e2e live-only 475edd79258d
run: live-7247
sha: 4f8698fd386e5883396b5be5b72fa3a2c2e99d5e
time: 2026-12-03T17:10:29Z
evidence: docs/live-checks/7.247.00/b-live-7247-release.txt
result: pass
recorded_by: voc-lead-3h/live-7247
---

## Reasons

The b- post-landing live check of 7.247.00, after the operator deployed b- from the landed commit 4f8698fd3 (about 17:08 UTC; the ApiStack UPDATE at 17:06:13Z). Its lambda/, frontend/src/ and lib/ equal the pre-landing candidate's tree cc513ce5c, so that deploy changed no Lambda asset and the chat stream deployed at 16:11:35Z is the landed code. 2026-12-03 17:10-17:16 UTC: a member asked what is set up and running, and the chat called list_scrapers, list_source_runs and list_import_runs, named the three connectors with their last runs as the run records hold, said nothing runs and asked for no execution id; a non-member naming the workspace was refused at the start (Workspace not found: no tool, no model call, no data, no conversation saved); the cleanup passed. All three PASS. It replaces the owner-approved gap of 2026-12-03 (owner-gap.md), adding the non-member case the pre-landing check left out.
