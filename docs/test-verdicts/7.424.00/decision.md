---
item: 7.424.00
change: kind feature -> plumbing
proposed_by: voc-mp-l/author
reviewer: voc-eval3/1
sha: 05fd5383dc2731e73d97153ea186ddf34350d0f6
tree: 181c6eb72e995746c3e6d1735650c2fca087fb2f
---

## Reasons

Reached only on a deployment whose engineering scope is a workspace id (ENGINEERING_WORKSPACE, set by -c engineeringWorkspace at the migration's cut-over): with no setting the scope is 'default', which is no workspace's id, so no export or delete reaches voc-engineering, no IAM statement is added, nothing is refused, and the erasure walks 'default' alone, byte for byte as before (pinned by test_without_the_setting_the_walk_is_defaults_alone and the no-flag CDK pins). One thing every deployment sees: each workspace export's manifest gains an `engineering` note, and the archive two empty entities. With the setting, the scope's workspace's hard delete is refused (409) until part 4, before anything is written. The registered unit tests pin the scope's delete sweep, export and two-scope erasure on moto; nothing a person does reaches the new paths before the cut-over, so no e2e test would see a change.
