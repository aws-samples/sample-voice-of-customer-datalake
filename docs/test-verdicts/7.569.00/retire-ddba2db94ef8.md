---
item: 7.569.00
change: retire voc-datalake/frontend/e2e/tests/workspaces.spec.ts::workspaces > a deployment moved into default > from /agents the picker shows, never the app; inside acme every agents call names acme
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

7.590.00 (3g3-c slice 3, its e2e fix) retitled and changed this step: once moved, the engineering calls name no workspace and every other agents call names acme, so 'every agents call names acme' no longer holds. The old title is gone from the spec; the retitled step is registered and accepted under 7.590.00.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5). The old title is gone from workspaces.spec.ts: 7.590.00's e2e fix retitled the step, because inside acme the engineering calls now go with no workspace while every other agents call names acme, so "every agents call names acme" no longer holds. The retitled step, "workspaces > a deployment moved into default > from /agents the picker shows, never the app; inside acme the engineering calls go with no workspace, every other agents call names acme" (line 199), is accepted under 7.590.00 (voc-eval), and still pins 7.569.00's picker rule (from /agents the picker shows, never the app).
