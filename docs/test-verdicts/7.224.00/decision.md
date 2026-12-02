---
item: 7.224.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval/131
sha: 1a008d39b
tree: cd4962a63fd16992a988317af7a6486e468cfba5
---

## Reasons

No behaviour change: the participants' workspace layer, the memory store, the agents store, the memory extractor and the company context take their workspace keyword-only with no default, and every caller names its scope: the spreads give the same value by name, the rest the deployment's workspace=None as the default gave; no route changes its answer and no stored key changes. The proof is the keyword guard (red on 8edf185d5's stores, green after) and the stores' tests unchanged in what they assert.

Agreed. The code is c99f939c7's, apart from voc-lead's merge with S8-4. I compared every changed product line under lambda/ with each dropped default and each added `workspace=` set aside. What is left is line wraps and the agents' `**_in(context)` spreads turned into `workspace=_scope(context)`. The spread gave `{}` (so the default None) outside a workspace and `{'workspace': ws}` inside one, and the keyword passes the same value by name. voc-lead's merge fix (1) keeps S8-4's behaviour in S1c-b's form: company_context_block reads its workspace's company context by keyword. Undoing it turns the guard's ratchet red and 7.220.00's grounding tests too, so it is pinned twice. No route's answer and no stored key changes, so plumbing is the right kind. All four registered tests are accepted on this tree, each red at its own assertion on its own break, then green 3/3.
