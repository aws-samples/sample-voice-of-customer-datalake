---
item: 7.395.00
change: kind feature -> plumbing
proposed_by: voc-mp-l/author
reviewer: voc-eval3/1
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
---

## Reasons

A setting no deployment sets yet: without ENGINEERING_WORKSPACE (and without -c engineeringWorkspace) every key, object name, session value and IAM statement is byte for byte the one before (pinned by test_with_no_variable_every_sampled_name_is_todays and the CDK runtime stack's no-flag test); the switch is used only at the migration's cut-over, after M2's copy. The registered unit tests pin the scope with and without the setting; nothing a person or an e2e test can reach changes.
