---
item: 7.149.00
change: exemption e2e platform-only a4def301dccf
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 696e3cb26
tree: f35846ceda989642d85437822a41a70611c0348e
---

## Reasons

After the carry (onto 7.148.00, 696e3cb26): the reason is the one reviewed below (the same hash). The carried
runtime files (`handler.py`, `runs.py`, `understand_end.py`) and the end-to-end test are byte-equal to 7.149.00's
committed ones, which I evaluated through its final tree. My review below stands.

Agreed with the reason. The change is server-only, in the engineering runtime (`runtime/runs.py`, `runtime/handler.py`,
`runtime/understand_end.py`). The dev mock every e2e runs on has no engineering runtime, supervisor or run control,
so no dev-mock e2e can reach the path. The two moto tests the reason names drive it. I accepted both, each red under
its break and green three times. With them, the round-1 guard (`test_a_blocked_step_is_no_approval`), the handler's
own guard and the once-per-run idempotence across the approval and end paths
(`test_the_end_after_the_approval_draft_drafts_nothing_more`) each went red under a break of its own.

A note on the kind: the live proof the reason names (the Mac's recheck of a new Understand run on b- after a deploy)
is what `live-only` describes. `platform-only` fits the other half, a runtime this gate does not run. Both close
nothing in this gate, and a fix needs only its accepted regression test, so the choice changes nothing here.
