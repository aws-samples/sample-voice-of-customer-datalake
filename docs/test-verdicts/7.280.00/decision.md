---
item: 7.280.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/199
sha: 231762b3c
tree: 8c1aef40898c5aed42ed028b2fdd6f53c7868907
---

## Reasons

A bug fix of two sentences the model reads, 7.273.00's review follow-ups: plan_catalogue's description now says a card-only write is not listed (it had said only that the listed tools exist), and the read-error rule says the user can stop the work (each 'it' was ambiguous); two runner.ts comments corrected. Regression tests: plan-catalogue-card-only.test.ts (red before) and read-errors.test.ts (1), the rule's wording.

Agreed. Both sentences are in the stream bundle and are what the model reads: plan_catalogue's description (tools/server/plan.ts) now says a card-only write is never a plan step and so is not listed, and the system prompt's read-error rule says plainly that the user can still stop the work, where each "it" was ambiguous. runner.ts's two comments are comments only. plan-catalogue-card-only.test.ts is accepted, red at its own assertion with the description's new sentence dropped (it is red too with the card-only writes listed again). read-errors.test.ts's two 7.273.00 tests are re-recorded at the new wording, each still red on its break (the rule removed; the runner's plan_id dropped).
