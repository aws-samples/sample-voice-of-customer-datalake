---
item: 7.217.00
change: exemption all no-behaviour 697f83714bdd
proposed_by: voc-mp-e/author
reviewer: voc-eval/122
sha: e4d20681b
tree: 0c71810a5878b3aed58b713ef156851fd5e7bdf8
---

## Reasons

Agreed. The change is the opt-in dev-mock e2e script, its node specs and a CDK test's start of the relay bundle:
test tooling, no product code. So there is no product behaviour for a unit, e2e or regression test to pin, and every
layer is honestly empty. The reason's digest is 697f83714bdd; the renumbering left the reason as voc-mp-e wrote it,
and it describes the change accurately.

I ran scripts/mock-e2e.test.mjs in a scratch tree equal to the staged one. It is green. I applied one of the breaks
the reason names: the default Vite command given `--port 0`, the site's flags set whatever is asked. The `--plan`
spec "lets each server pick its port on 127.0.0.1 and name it, shows the mock run, and starts nothing" went red at
its own assertion (line 48): the Vite command no longer ends at `--host 127.0.0.1`. After a byte-identical restore
the file was green 3/3. These are unregistered node specs, run by validate.sh, so the exemption rests on there being
no product code, not on them.
