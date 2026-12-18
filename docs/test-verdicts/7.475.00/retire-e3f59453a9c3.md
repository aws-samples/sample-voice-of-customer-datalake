---
item: 7.475.00
change: retire voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_another_workspace_m2_named_is_refused_by_its_slug
proposed_by: voc-lead
reviewer: voc-eval/248
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
---

## Reasons

The owner's answer of 12-18 07:35 ('yes only in the workspace not in default') changed the rule this test pinned: in 7.615.00 a workspace other than default clears one of its own sources, its own data alone, and default's whole source is started from inside default. voc-mp-d's 7.615.00 tests pin the new rule in its place. voc-eval2 rejected this id.
