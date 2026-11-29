---
item: 7.121.00
test: voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_the_pack_reads_the_callers_category_scope_in_their_workspace
digest: 1c1023d444e120045c25895edd1cd13fda7e81d9e6463f5b2b918edd2c30c2db
verdict: REJECT
evaluator: voc-eval/12
author: voc-mp-d/author
sha: 6df974e61
tree: 0c65aa10c9ab98d903e5bb999d866cc266722ba5
checks:
  tests_item: false
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_persona_grounding_workspace.py::test_the_pack_reads_the_callers_category_scope_in_their_workspace
```

## Reasons

1. **It checks that a function was called, not what the caller gets.** The test wraps
   `category_gate.scope_for_event` in a spy and asserts its `workspace` keyword argument was `WorkspaceScope(WS_A)`
   (line 221). The item's claim is that the caller's categories and restricted sources are the workspace's
   configuration, not the deployment's; nothing in the test shows a pack that differs because of it. A route that
   passed the right keyword but then dropped the scope (or a `scope_for_event` that ignored its `workspace`) would
   pass. The template's `tests_item` asks for the values the user gets, "not that a function was called".
   **Fix:** give the two scopes different category configuration, for example a source restricted in A's
   configuration and not in the deployment's (or the other way round), with A's fresh review from that source. Then
   assert the pack A's caller gets: the review left out (or kept) as A's configuration says, the opposite of what the
   deployment's would give. The CHANGELOG notes that a person's own grants still wait for the access row; a
   workspace's restricted sources need no access row.
2. The break (the routes' `scope_for_event(..., workspace=None)`, product code only) did turn it red at line 221
   (`assert None == WorkspaceScope(...)`), and it is green 3/3 after the restore: its flaw is what it checks, not its
   stability.
