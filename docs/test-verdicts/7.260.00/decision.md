---
item: 7.260.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/174
sha: 7dca3a827
tree: 9b0bdb188bc7ef5ab67483889bfd9d2303dc1442
---

## Reasons

A bug fix in test tooling: the eval harness's account answered a case's breakdown metrics empty while its summary counted the case's reviews, a fake the backend could never produce, so a real model asking for a breakdown was scored against inconsistent numbers. The regression test is account-breakdown.test.ts's first: red on the tree before the fix (the breakdowns empty), green with it. Nothing deployed changes.

Agreed. A breakdown answered empty beside a summary that counted the case's reviews is a wrong result in the tool that scores the model; the fix is in `lambda/stream/src/evals/account.ts` only (with its test), which the deployed bundle from `src/handler.ts` does not reach. Its tests are accepted, each red at its own assertion: the reviews counted as positive (or only the summary counting them), a call's source filter ignored, and an unknown metric answered instead of not found. One weakness for Open: the third test's "as the quiet account answers them" compares only `sources` for a case with no reviews, which is `{}` either way, so dropping the quiet account for such a case (the reviews' all-zero breakdowns instead, whose sentiment differs) passes it; comparing the sentiment answer too would pin it.
