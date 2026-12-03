---
item: 7.256.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval/169
sha: 001b68f1b
tree: 8c89e31feeafa56ef91b526074b4f3acf0e82051
---

## Reasons

Test tooling with no product behaviour: two rules of the assistant eval harness's rubric (lambda/stream/src/evals), run by the evals' own tests and the opt-in validate step; nothing a person does in the app reaches them and no deployed behaviour changes (the stream Lambda's bundle has no new entry; the stack templates differ only by the version string). Their unit tests pin each rule both ways.

Agreed. Every code file the change touches is under `lambda/stream/src/evals` (the rest is CHANGELOG, the version files, the registry and the baseline). As at 7.255.00, the stream Lambda's asset is its esbuild bundle from `src/handler.ts`, which reaches nothing in `src/evals`, so nothing deployed changes. Its tests are accepted, each red at its own assertion on a one-operator break of the rubric (a comparison, a condition, a regex that never matches, a negation dropped), generated from the rubric's lines and run one at a time; and the 10 "catches the bad run" tests it registers under 7.242.00 close my 7.242.00 gap.
