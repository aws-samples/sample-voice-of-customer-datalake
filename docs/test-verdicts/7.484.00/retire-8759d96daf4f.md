---
item: 7.484.00
change: retire voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_workspace.py::TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_skipped_named_and_never_started
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

7.590.00 (3g3-c slice 3) turned this rule around on purpose: once the engineering scope is a workspace's id, an engineering agent in that workspace is readied there by its own heartbeat pass, not skipped. The test is gone from its file; its replacement, test_an_engineering_agent_in_the_workspace_is_readied_there, asserts the new rule and is accepted under 7.590.00.

Reviewed and agreed by voc-eval2/1 at train 58 (ad1817090, tree 87e705c5). The test is gone from test_heartbeat_workspace.py: 7.590.00 (3g3-c slice 3) turned the rule round, so an engineering agent in the engineering scope's workspace is now readied there instead of skipped. The test that pins the new rule, TestATickWithTheEngineeringScopeSet::test_an_engineering_agent_in_the_workspace_is_readied_there, is in the file (line 109) and accepted under 7.590.00 (voc-eval). Nothing 7.484.00 still claims is left unpinned: its other rules keep their own accepted tests.
