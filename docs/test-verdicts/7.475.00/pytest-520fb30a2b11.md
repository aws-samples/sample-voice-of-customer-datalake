---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
digest: c5095369b7a7e6f6ceea66aaf85a94bf0c1c1cd4c2e0cc380e6f673565ad59cb
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-k/author
sha: 5a86bab0ddc4cfd09c32b5a281c021b9e210b09d
tree: 627bd96ca9093c6dea643de8662f532c4a137f97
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

The test file run on this break; its section, red at its own assertion:

```
_ TestTheFilter.test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only _
voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py:489: in test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
    assert not retention.erase_matches({**row, 'pk': pk}, 'source', 'web', 'web', scope)
E   AssertionError: assert not True
E    +  where True = <function erase_matches at 0xe91d9b1459b0>({'sk': 'FEEDBACK#1', 'source_platform': 'web', 'pk': 'SOURCE#web'}, 'source', 'web', 'web', WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'))
E    +    where <function erase_matches at 0xe91d9b1459b0> = retention.erase_matches

FAILED voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py::TestTheFilter::test_a_named_whole_source_erasure_reaches_that_workspaces_own_items_only
========================= 1 failed, 42 passed in 6.50s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py . [100%]

============================== 1 passed in 0.25s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py . [100%]

============================== 1 passed in 0.24s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_named_workspace_erasure.py . [100%]

============================== 1 passed in 0.24s ===============================
```

## Reasons

7.475.00: default's own whole-source job (the worker lets no other workspace name one: ``_named_workspace``) matches its own items of the source, never the deployment's, another workspace's or another source's. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
