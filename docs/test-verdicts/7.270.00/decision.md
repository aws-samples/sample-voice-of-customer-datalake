---
item: 7.270.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/author
reviewer: voc-eval/184
sha: 82e892345
tree: 340fd5a380ce7620eb893b9eca90586421765617
---

## Reasons

Tests and the eval only: no deployed behaviour changes. The eval's window rule (stream/src/evals, run by hand and in the opt-in eval step) scores a read with no page window on the stream's DEFAULT_WINDOW_DAYS instead of its own 30, a new test pins the search engine's fallback (core.ts always passes a window), and 7.266.00's browser test is registered. Both new tests are red at their own assertions on the old 30.

Agreed. The one product file changed is src/evals/rubric-claims.ts (its DEFAULT_TOOL_WINDOW now imports the stream's DEFAULT_WINDOW_DAYS), eval code no deployed bundle reaches; search-feedback.ts is unchanged, only newly pinned. Both new tests are accepted under this item, each red at its own assertion: the window rule on its own 30 again, and the engine's fallback on 30 again (it walks 30 day partitions, not 14). 7.266.00's frontend test is accepted under 7.266.00, red on the page's default range at 30. 7.256.00's 52 rubric-rules tests are re-recorded, each still red on its own break.
