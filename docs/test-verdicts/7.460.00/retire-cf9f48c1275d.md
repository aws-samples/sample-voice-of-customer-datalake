---
item: 7.460.00
change: retire voc-datalake/lambda/shared/test/test_migration_mark.py::test_a_mark_naming_another_workspace_reaches_nothing
proposed_by: voc-mp-e/m3
reviewer: 
sha: 
tree: 
---

## Reasons

7.483.00 supersedes the rule this test pins: under the freeze, a mark naming another workspace than the slug guard's default now raises MalformedMark for migrating_default, failing closed, instead of reaching nothing, which let a deployment erasure silently miss default's copies (D5, D8; 7.476.00's review round 1, S-2; voc-lead agreed). Its replacement, test_a_mark_naming_another_workspace_raises_under_the_freeze, is in the same file, registered under 7.483.00, and is red when the raise is taken out.
