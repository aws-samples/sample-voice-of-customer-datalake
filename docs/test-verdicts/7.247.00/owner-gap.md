---
item: 7.247.00
change: exemption e2e live-only 475edd79258d
layer: e2e
approved: 2026-12-03T15:37:00Z
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/158
sha: 3d986600e
tree: ca5e7bbb425a03fe1539a23e896b587986ab18ff
---

## Reasons

The owner approved it, 2026-12-03 15:37 UTC: "Approve an owner gap for 7.243.00's e2e layer, closed by a pre-landing live check on b- from the candidate patch." (7.243.00 there is this release, renumbered 7.247.00 at landing.) The pre-landing live check passed: the Mac deployed b- from the candidate (base 3d986600eeb417a5c56865f80bff67a0297db2d0, staged tree cc513ce5cfb93fe7455719f43b622c70db514af7; the landed tree adds only the evaluator's records) and, 2026-12-03 16:17-16:20 UTC as an administrator of a workspace with three connectors, asked which sources there are, when each last imported, whether each succeeded and whether anything runs: the chat called list_scrapers, list_source_runs and list_import_runs, named all three connectors with their last runs (completed, 0 errors, the right item counts) and said nothing runs, matching the run records; a second question read two of the workspace's own reviews word for word. Model Haiku 5.5 (the e2e profile). The live verdict follows on a deploy that holds the release.

Agreed. The quote is the owner's 15:37 line word for word (the Mac's post of it in voc-lead.md), and the condition it sets, a pre-landing live check on b- from the candidate, was met: the Mac's 16:22 PASS names the deployed tree cc513ce5c on 3d986600e, and the staged tree differs from it only under `docs/test-verdicts/` and in the registry. The answers match the workspace's run records and reviews. Two things, so the record is exact: the caller was a deployment administrator added to the workspace as a viewer (not the workspace's administrator), which is the case the administrators' reads are for; and the exemption's other half, a non-member's chat in that workspace being refused, was not exercised live. That refusal is pinned at the unit layer by accepted tests red at their own assertions (each setup read, list_source_runs and list_import_runs refusing a scope that was not verified, before any call). The owner's approval asks for the live check alone, so the gap holds as approved; the release's live verdict, on a deploy that holds it, can add the non-member case.
