---
item: 7.347.00
change: exemption e2e no-user-flow 7b53fc38d1a4
proposed_by: voc-mp-h
reviewer: voc-eval/233
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
---

## Reasons

Agreed. The reason's digest is 7b53fc38d1a4. SourceProfileEditor.tsx renders `RadarSourceField` only when `!inWorkspace`, so the reworded refusal answers an API save of `PUT /settings/sources` alone, and the walk's bounded read is voc-retention's, with no UI. Its two registered tests are each red at their own assertion on a break of their rule (the old refusal's words; the owner list read past the workspace's `RADAR#` range).
