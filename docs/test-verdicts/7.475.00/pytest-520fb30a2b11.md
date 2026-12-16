---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
digest: eb85b08643c1a9ac642ac1ad0ebfa0b31c05afdfc064c6c62ea3a04d70492276
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
```

## Break

In `voc-datalake/lambda/shared/retention.py`, `if not _starts(pk, scope.prefix):` became `if False:  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
index 966939ae2..2887c8643 100644
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -464,7 +464,7 @@
         return False
     pk = item.get('pk')
     if scope is not None:
-        if not _starts(pk, scope.prefix):
+        if False:  # voc-eval3 break
             return False
     elif not reaches_workspaces(field) and _starts(pk, WORKSPACE_KEY_PREFIX) and not (
             copy is not None and _starts(pk, copy.prefix)):
```

## Red

```
_ TestTheFilter.test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py:474: in test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
    assert not retention.erase_matches({**row, 'pk': pk}, 'source', 'web', 'web', scope)
E   AssertionError: assert not True
E    +  where True = <function erase_matches at 0xff486ea29b10>({'sk': 'FEEDBACK#1', 'source_platform': 'web', 'pk': 'SOURCE#web'}, 'source', 'web', 'web', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +    where <function erase_matches at 0xff486ea29b10> = retention.erase_matches
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
============================== 1 failed in 0.12s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
============================== 1 passed in 0.09s ===============================
```

```
============================== 1 passed in 0.09s ===============================
```

```
============================== 1 passed in 0.09s ===============================
```

## Reasons

7.475.00: default's own whole-source job (the worker lets no other workspace name one: ``_named_workspace``) matches its own items of the source, never the deployment's, another workspace's or another source's. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
