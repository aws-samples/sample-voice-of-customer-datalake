---
item: 7.474.00
change: kind feature -> fix
proposed_by: voc-lead/t30
reviewer: voc-eval/248
sha: 5a86bab0d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
---

## Reasons

7.468.00's deferred should-fix: rule 6b keyed on owner_sub, so an ownerless automation reads can't run before the next heartbeat tick, with its regression test

Agreed. Read against its commit (a55378be9): the Agents page's rule 6b (frontend/src/pages/Agents/Automations/automationState.ts) keys on the owner alone, so an automation that is on with no owner reads can't run before the heartbeat's next tick too, not only once it skipped it; the fixtures that model owned agents are given owners (agentFixtures.ts, mock-server.js) and its test is automationState.noOwner.test.ts's. It is 7.468.00's deferred should-fix, so fix.
