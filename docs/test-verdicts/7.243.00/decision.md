---
item: 7.243.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/154
sha: f4fd28f5a
tree: c571df8d8ffefdd9fd0995832732c181516a0734
---

## Reasons

A bug fix in test tooling: the eval harness scored a real model on lookups its own fake failed (the Mac's 7.242.00 calibration, 2026-12-03 10:44). The regression tests are account.test.ts's: on origin's fake every lookup behind the scope read answers ServiceError; with the fix none fails but for an item not found, and an unfaked route stops the case as a harness error. Nothing deployed changes.

Agreed. The harness answered a real-model run's lookups with ServiceError from its own fake (the category-access scope read no case listed), and scored the model on them: a wrong result, seen on a paid run. The release answers them from an account, stops a case whose tools reach anything unfaked as a harness error, and changes nothing deployed (the stream package's `src/evals`, run by hand). Each registered test is red at its own assertion on a one-rule break, among them: the scope read (`GET /feedback/access`) left out of the account, which reddens the real-model test of every server tool; an unfaked route or a tool's own model call not recorded; model calls going on after one; a case's own error route counted as a harness error. Checked as well: `npm run --silent evals -- --json` on the recorded models writes one JSON document alone to stdout, the runtime's lines to stderr.
