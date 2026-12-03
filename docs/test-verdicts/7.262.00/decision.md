---
item: 7.262.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c/author
reviewer: voc-eval/176
sha: 9316f53df
tree: e04378a022f23943c1278818e94d65980865490b
---

## Reasons

A test only: account-breakdown.test.ts's third test compares the quiet account's sentiment beside its sources, so removing the quiet-account branch in evals/account.ts turns it red at its own assertion (it passed before). No production code, no eval code and no case changes; the deployed bundles reach nothing in src/evals.

Agreed. `git diff --cached --stat HEAD` is the one test file, CHANGELOG, this record, the registry, the version files and the baseline. The strengthened test is re-recorded under 7.260.00, now red at its own `toStrictEqual` on the break that passed it before (the quiet-account branch for a case with no reviews removed); its two siblings are re-recorded on their breaks. This closes my 7.260.00 note.
