---
item: 7.317.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/230
sha: 6c53138ce
tree: dca7209ebed8fc3d6a87a16e8d1c339e24c2e29c
---

## Reasons

A declared refusal in the migration's dry run (an operator script's output only), which the next release, 7.318.00, turns into a judged check with tests of its own: no route, page, job or stored row changes.

Agreed. The item adds one entry to the dry run's declared refusals, an operator script's report and nothing else: no route, page, job or stored row reads it. At the tip, 7.318.00 replaces the declaration with a judged check, `stream_consumers_skip`, whose tests are recorded on this carry (each red at its own assertion), and M1a's checked-or-declared test, 7.286.00's, was recorded again here. Nothing of 7.317.00 is left for a test of its own to pin.
