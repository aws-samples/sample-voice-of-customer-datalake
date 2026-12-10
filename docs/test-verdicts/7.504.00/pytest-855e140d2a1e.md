---
item: 7.504.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_default_that_is_no_workspace_id_is_refused_before_anything
digest: 43fe8312a0898f0a04dcf7d8eb7653c1c6e99a8b56d5ea337a83f83b19aa61c6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-5a: the open-writes steps' engine, with no caller yet (voc-mp-e's 11:0x split; M3-5 wires it into the cut-over's run).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_default_that_is_no_workspace_id_is_refused_before_anything
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

a default that is no workspace id is answered with a stopped report instead of ValueError

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_open_writes.py b/voc-datalake/scripts/workspaces/migrate_open_writes.py
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -232,7 +232,10 @@
     """The four steps in order; the report: ``status`` ``ready`` (``outcome`` ``opened``, or ``would_open`` for a dry
     run) or ``stopped`` (``reason``, ``stopped_at``), each step's counts. ValueError for a ``default`` that is no
     workspace id, before anything is read."""
-    scope = WorkspaceScope(default)
+    try:  # voc-eval break
+        scope = WorkspaceScope(default)  # voc-eval break
+    except ValueError:  # voc-eval break
+        return {'step': OPEN_WRITES, 'status': 'stopped', 'reason': 'not_a_workspace'}  # voc-eval break
     report: dict[str, Any] = {'step': OPEN_WRITES, 'workspace_id': scope.ws, 'applied': apply}
     try:
         report['agents'] = turn_agents_on(store, scope, apply=apply, guard=guard, max_pages=max_pages)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_open_writes.py:288: in test_a_default_that_is_no_workspace_id_is_refused_before_anything
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_a_default_that_is_no_workspace_id_is_refused_before_anything
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `migrate_open_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A default that is no workspace id is refused before anything.
- **Real path.** The real open-writes engine (scripts/workspaces/migrate_open_writes.py) against moto's tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a default that is no workspace id is answered with a stopped report instead of ValueError), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.504.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.504.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.504.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
