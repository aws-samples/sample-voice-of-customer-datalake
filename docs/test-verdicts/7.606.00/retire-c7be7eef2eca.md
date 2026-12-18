---
item: 7.606.00
change: retire voc-datalake/frontend/src/components/SourcesManager/erasurePanels.moved.test.tsx::SourceErasurePanel once moved > names default's sources by default's profiles, and warns by default's schedule, from acme (7.606.00's review)
proposed_by: voc-lead
reviewer: voc-eval/248
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
---

## Reasons

The owner's answer of 12-18 07:35 ('yes only in the workspace not in default') changed the rule this test pinned: in 7.615.00 a workspace other than default clears one of its own sources, its own data alone, and default's whole source is started from inside default. voc-mp-d's 7.615.00 tests pin the new rule in its place. voc-eval2 rejected this id.
