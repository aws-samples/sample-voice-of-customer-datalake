---
item: 7.365.01
change: exemption all no-behaviour 5e85eab17da3
proposed_by: voc-lead/1
reviewer: voc-eval3/1
sha: 884cb36817ca2b9c88c1f4166c42ad2fdb9ecfd0
tree: c84fd4a8e0ce9c159a9bdcd1b715ac2c80ef8355
---

## Reasons

Agreed. The reason's digest is 5e85eab17da3. Against its parent in the train (c6e16cfd4, 7.365.00), the release
(22ba290bd, voc-mp-c's a55a1458c) changes only:
- one test case, `lambda/shared/test/test_migrate_copy_objectives.py`'s no-sub refusal;
- the module docstring's usage line of `scripts/workspaces/migrate_copy.py`, which now names the `objectives` and
  `participants` steps. That file is under a product root, but the change is to the docstring's text alone: no
  statement, argument or output changes;
- the CHANGELOG, the registry, this item's decision record and the version files.

Nothing a person or a deployment runs changes, so its review is this exemption. Its one test is registered under
7.346.00, the item whose refusal it proves, and it is judged and accepted there: red at its assertion on a break of
`objectives_item`'s refusal, at this sha.
