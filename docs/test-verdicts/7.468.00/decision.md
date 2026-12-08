---
item: 7.468.00
change: kind feature -> fix
proposed_by: voc-lead/t29
reviewer: voc-eval/248
sha: e1b8b3850
tree: 1ea02c5eaddf8745e4307efd1daf02a7ab97a2d1
---

## Reasons

a fix of 7.467.01's named follow-up: the Agents page showed an ownerless agent as enabled with Run now; it now shows the no_owner skip, with its regression tests

Agreed. Read against its commit (f13219d23): the Agents page's state for an automation that is on with no owner (frontend/src/pages/Agents/Automations/automationState.ts rule 6b, AutomationCells.tsx's red reason, useAutomationActions.tsx's notice) now says it can't run and offers Enable, where it showed it enabled with Run now; its tests (automationState.noOwner.test.ts, AutomationsNoOwner.test.tsx). It fixes the follow-up 7.467.01 named (the page misreporting what the heartbeat skips), so fix.
