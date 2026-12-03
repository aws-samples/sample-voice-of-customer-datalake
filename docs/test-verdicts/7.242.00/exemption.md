---
item: 7.242.00
change: exemption e2e no-user-flow 30cf8d37a7e1
proposed_by: voc-lead-3h/b8land
reviewer: voc-eval/150
sha: fa17e7b47
tree: c791afbf1d1d4edaebb37df446b90b55ae11b464
---

## Reasons

Agreed. The release is an offline harness under `stream/src/evals` and a CLI run by hand (the stream package's
`evals` script): nothing deployed changes, and no page, route or flow a person uses in the app reaches it, so there
is no user flow for an e2e test to drive. The reason's digest is 30cf8d37a7e1, and it describes the change accurately.
Its behaviour is pinned by its two accepted unit tests (the rubric on a good run, every recorded case keeping its
rules), each red at its own assertion when a rule fails a good run.
