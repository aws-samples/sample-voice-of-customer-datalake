---
item: 7.367.00
change: exemption e2e no-user-flow 8957bc9491d9
proposed_by: voc-mp-k/author
reviewer: voc-eval2/1
sha: f926448db
tree: 72706d64348afb92514d4d21b027380eda0b4823
---

## Reasons

Agreed. The reason's digest is 8957bc9491d9. 7.363.00 is one more operator step of
`scripts/workspaces/migrate_copy.py` (`design-tools`), run from a checkout against a deployment: no route, no page, no
user flow, and no change to the Lambdas' code.

Below the browser, its 5 registered pytest tests run the step through the script's own wiring (`store_for`, the
`STEP_RUNS` entry) against moto. Each is red on its rule's break:
- the tokens never saved;
- default's own tokens overwritten;
- every secret key taken as a token;
- the `copied` count inverted;
- the size refusal skipped. This one is red at its own check: the save's second size wall raises.

Judged on 7.360.00's tree fc4f716c (on 4cc8b5412) with voc-mp-k's patch `voc-mp-k-7363-on-7360.patch`
(sha256 55fe3e81…) applied, not yet a commit. The tree field is the patch's base; these records are restamped at the
commit that carries it.

Again at voc-lead2's commit 64e37484d (train M-1, HEAD 61c10b3a3 in voc-mp-work2): the 5 re-recorded there (the
test file's resource list reshaped for gitleaks, the same values), each red on its break, then green 3x.

Again on voc-lead's train 9 as 7.367.00, frozen at f926448db (tree 72706d64): the 5 replayed there, each red on its
break, then green 3x, and accepted.
