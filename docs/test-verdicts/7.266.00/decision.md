---
item: 7.266.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval/179
sha: 76faa0fd0
tree: 48c364a65e7e3503f3c95bf0ba1ad89b260e0c22
---

## Reasons

A bug fixed, no feature: a request that names no analysis window got a system prompt saying 7 days while the tools read 30 (search_feedback's engine 30 too). Now one constant, DEFAULT_WINDOW_DAYS (14, the browser's own default), serves the prompt and the tools; a request that names its window (every browser request) reads as before. Its regression tests run the prompt and search_feedback with no window and are red on 7.242.00 at their own assertions (7 and 30 against 14).

Agreed. A fix of behaviour the deployed chat gets: with no window in the request, the system prompt said 7 days while the tools read 30, so the assistant described a window it never read. contract.ts's one constant, DEFAULT_WINDOW_DAYS (14), now serves the prompt (system-prompt.ts), the tools' query (common.ts) and search_feedback's call (core.ts); a request that names its window reads as before. The two regression tests are accepted under this item, each red at its own assertion: the first on the prompt's own 7 days (it is red too on the constant at 30 and on the tools' query at its own 30), the second on search_feedback sent no window. search-feedback.ts's own fallback (now 14) is pinned by neither, but its one caller is core.ts, which now always sends a window. The plan step keeps its 30 days (DEFAULT_PLAN_DAYS), named in the item's Open as an owner decision.
