---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
digest: ec51968ce98d6069c6043cc63f3c964d4d070306639a76b8b5bc8e642b7d9e27
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
@@ -428,7 +428,7 @@ def erase_matches(item: Mapping[str, Any], field: str, value: str, source: str |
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestTheFilter.test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only _
voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py:474: in test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
    assert not retention.erase_matches({**row, 'pk': pk}, 'source', 'web', 'web', scope)
E   AssertionError: assert not True
E    +  where True = <function erase_matches at 0xe25aa651a350>({'sk': 'FEEDBACK#1', 'source_platform': 'web', 'pk': 'SOURCE#web'}, 'source', 'web', 'web', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +    where <function erase_matches at 0xe25aa651a350> = retention.erase_matches
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
============================== 1 failed in 0.15s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py . [100%]

============================== 1 passed in 0.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py . [100%]

============================== 1 passed in 0.10s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py . [100%]

============================== 1 passed in 0.10s ===============================
```

## Reasons

7.475.00: default's own whole-source job (the worker lets no other workspace name one: ``_named_workspace``) matches its own items of the source, never the deployment's, another workspace's or another source's. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
