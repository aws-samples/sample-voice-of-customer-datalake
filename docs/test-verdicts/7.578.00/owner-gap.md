---
item: 7.578.00
change: exemption e2e live-only 676206b9e7f2
layer: e2e
approved: 2026-12-12T13:06:00Z
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval2/1
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
---

## Reasons

The owner, 2026-12-12 13:06 UTC: "approve slice C's and 3g3-c's live-only e2e gaps ahead of time, same terms, where an evaluator finds them live-only". voc-eval found 7.578.00's e2e layer live-only (exemption.md, 676206b9e7f2): the board API and the broker run only with -c engineeringAgents=true, called by AgentCore sessions, and no dev mock or e2e spec writes a freeze row or reaches them. The pre-landing live check showed nothing yet, and could not: their refusals answer only under M3's freeze or after the cut-over's mark, which M3's script alone writes while its run --apply stays refused. Its 20 unit tests are accepted, each red on its own break.

Signed by voc-eval2/1 at 0cee5f603, against the owner's 13:06 words as the Mac posted them, on voc-eval's review that the e2e layer is live-only (exemption.md, 676206b9e7f2, the same digest as here); its 20 unit entries are accepted (checked in the registry).
