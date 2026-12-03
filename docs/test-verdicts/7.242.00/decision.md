---
item: 7.242.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval/150
sha: fa17e7b47
tree: 846eb363d40884296f6fbcee43f38505a143c9a3
---

## Reasons

Developer tooling with no product behaviour: an offline harness that runs the assistant's own loop on recorded or capped real models and scores the transcripts. Nothing a person does in the app reaches it, and nothing deployed changes (the stream Lambda's bundle has no new entry; the CLI is run by hand). Its unit tests pin the rubric, the runner, the comparison and the prices' lockstep.

Agreed. The change is an offline harness under stream/src/evals and a CLI run by hand (the package's new `evals` script and its `vite` dev dependency); nothing deployed changes and nothing a person does in the app reaches it. Its two registered tests are red at their own assertions when a rule fails a good run (every start claim failing), and green 3/3.
