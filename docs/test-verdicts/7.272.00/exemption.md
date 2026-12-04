---
item: 7.272.00
change: exemption e2e live-only ee4c6f60c329
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/189
sha: f1af504ab
tree: 81fb3334cc67c1ac99a4e506a9988c65fb9bf488
---

## Reasons

Agreed. The reason's digest is ee4c6f60c329, and it says what the staged tree shows after voc-mp-e's live amend. The
mock e2e `assistant-workspace-plan.spec.ts` shows the page drawing what the stream sends: outside a workspace, one plan
card holding the project's create; in a workspace that shares the deployment's data, the server's sentence as the
stream's own notice and a reduced card holding no refused write. Both cases are accepted under this item, each red at
its own expectation on a frontend break and green 3/3 on a fresh mock.

But the spec's answers are the dev mock's scripted assistant, so none of the item's stream code is on its path:
session/workspace-sharing.ts, plan/workspace-plan-rules.ts, runtime/run.ts, and runtime/tool-calls.ts with its notice.
That half is pinned at unit level, each case red at its own assertion. run.workspace-sharing.test.ts and
run.workspace-notice.test.ts drive runAssistant end to end: the sharing read, the refusal before the card, the notice
said by the stream, a later card carrying it, and nothing of it in a workspace with its own data. So only a deployed
stream can show the item's own behaviour in a browser.

The live check it names closes it. On b- after a deploy that holds this release, in a workspace other than default
before the flip, the build request shows the server's sentence always, and no card holds a refused write. Until its
live verdict is recorded, the e2e layer stays open but for the owner gap.
