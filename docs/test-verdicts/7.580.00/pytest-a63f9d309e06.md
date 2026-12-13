---
item: 7.580.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_walks_take_default_then_the_id_and_the_memory_the_same
digest: 00af5b3b682dbb695facd49f171749bc9d9579a000846d5cd5f7e92bc4f12c64
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 8df117e84
tree: 94f71b765b60ff9e8fad610299875966d171cd1f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_walks_take_default_then_the_id_and_the_memory_the_same
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

agent_memory.erasure_scopes returns ERASURE_SCOPES again, not walked_scopes(): the memory erasure skips the migration's default.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/agent_memory.py b/voc-datalake/lambda/jobs/retention/agent_memory.py
--- a/voc-datalake/lambda/jobs/retention/agent_memory.py
+++ b/voc-datalake/lambda/jobs/retention/agent_memory.py
@@ -170,4 +170,4 @@
     """The scopes the memory's erasure walks: the lineage pass's (engineering_lineage.py ``walked_scopes``, the
     migration's default before M3's step 7 included, read at each call), so the two phases and the grants name the same
     ones."""
-    return engineering_lineage.walked_scopes()
+    return engineering_lineage.ERASURE_SCOPES  # voc-eval break
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py:103: in test_the_walks_take_default_then_the_id_and_the_memory_the_same
E   AssertionError: assert ('default',) == ('default', '...R7T9W2M4N6PA')
E     
E     Right contains one more item: 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_walks_take_default_then_the_id_and_the_memory_the_same
========================= 1 failed, 1 warning in 0.21s =========================
```

## Green

After `agent_memory.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The walks take default then the id and the memory the same.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (agent_memory.erasure_scopes returns ERASURE_SCOPES again, not walked_scopes(): the memory erasure skips the migration's default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 57 at 8df117e84, staged tree 94f71b76 (voc-mp-e's helper split: `migrate_scripts.py` back as it was, the engineering steps' additions in `migrate_scripts_retention.py`), after the first record above, on the same break. The Break, Red and Green above are this run's.
