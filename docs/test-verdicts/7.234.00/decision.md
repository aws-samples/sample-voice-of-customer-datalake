---
item: 7.234.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval/142
sha: f89cd5cd8
tree: ce7e095de0540dfb821efb61fcc33708c5f9bea8
---

## Reasons

A bug fix (the owner's item (B), slice 2, voc-lead's 17:57): a connector run could say Started with no run record anyone can find, because the run route answered success when its SOURCE_RUN# row write failed and the web app turned a missing execution_id into Started. No new flow: the route's existing answers and the approval card's existing result. A fix needs an accepted regression test: the six registered here: the route's three and the card's success, which now reads the row back, each red on HEAD's product files and green on the fix (the author's b2-reds.txt); and, added in review, the S3 import's read-back in the deployment (card and client), which pin the scope the fix's read-back depends on; the web app's templated it.each cases (an empty, missing or non-string id; a row not found) were red too, but the gate cannot name a templated title.

Agreed. A run said Started that no one can find is a wrong answer, and the release adds no flow: the route's answers and the card's result, made true. On the code before (HEAD's integrations_handler.py; HEAD's planExecutors.ts, sourceRunsApi.ts and client.ts), all six registered tests are red at their own assertions: the route answered 200 and invoked the ingestor with no row, and the card never read the run back nor read it where it was started.
