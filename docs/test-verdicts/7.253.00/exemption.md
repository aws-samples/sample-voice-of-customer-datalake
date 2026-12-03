---
item: 7.253.00
change: exemption e2e live-only df48d374350a
proposed_by: voc-mp-c/author
reviewer: voc-eval/165
sha: ddfc6c064
tree: 06d8fbcdab0ab69e870a8e2661872e27828e61c6
---

## Reasons

Agreed. The reason's digest is df48d374350a, and it describes the release as the code has it. No page reads the new
fields: nothing under `frontend/src` reads `last_import_at` or a scraper's `last_run` (the Scrapers form's save drops
`last_run` if it is sent back, and a unit test pins that). The only reader is the assistant's `list_scrapers`, whose
answer is a model's, and the dev mock's `/chat/stream` is scripted and runs no tool, so no local e2e can show it. The
live check the reason names (GET /scrapers/connectors answering each connector's `last_import_at`, a scheduled one too,
and the chat naming that time) closes the layer. The route's rule is pinned by the item's 18 accepted unit tests, each red
at its own assertion on a one-rule break: the keys each ingestor writes, the scoped batch read and its retries, null when
never, the field left out on a failed or partial read or with no table, the save never storing it, the grant held to the
`_last_run` keys, and the tool passing it on.

Re-reviewed at the base branch's ddfc6c064 (tree 06d8fbcd), where the release is unparked as 7.253.00: against the
reviewed candidate's tree (10c5463c) its code differs only in a comment's release number
(`shared/connector_last_import.py`), and still nothing under `frontend/src` reads either field.
