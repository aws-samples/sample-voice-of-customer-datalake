---
item: 7.580.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_persons_memory_m2_copied_is_erased
digest: cf054a6e3961da8e174e304b2a48675f959e0725d2e755bd8fbe44400bfe3ed2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

3g3-c Option A's rest, slice 2b: an erasure by email reaches the engineering copies M2 makes before M3's step 7, and M1 stops declaring `family_forms` (docs/multi-workspace.md, 3g3-c; TENETS.md D5). Outside a migration nothing changes. While a default migrates, the new `-c migrationDefault` (an operator's flag for the migration's window) gives the erasure its reach; without it an erasure that would reach the engineering data fails closed, and M2's two engineering steps (an operator's script) refuse.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_persons_memory_m2_copied_is_erased
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 57's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8df117e84.

## Break

agent_memory.erasure_scopes returns ERASURE_SCOPES again, not walked_scopes(): the memory erasure skips the migration's default.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/agent_memory.py b/voc-datalake/lambda/jobs/retention/agent_memory.py
--- a/voc-datalake/lambda/jobs/retention/agent_memory.py
+++ b/voc-datalake/lambda/jobs/retention/agent_memory.py
@@ -171,4 +171,4 @@
     """The scopes the memory's erasure walks: the lineage pass's (engineering_lineage.py ``walked_scopes``, the
     migration's default before M3's step 7 included, read at each call), so the two phases and the grants name the same
     ones."""
-    return engineering_lineage.walked_scopes()
+    return engineering_lineage.ERASURE_SCOPES  # voc-eval break
```

## Red

```
____ TestBeforeTheCutOversStep7.test_the_persons_memory_m2_copied_is_erased ____
<scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py:81: in test_the_persons_memory_m2_copied_is_erased
    assert _rows(engineering, memory_erasure.person_partition(SCOPE_ID, dana)) == []
E   AssertionError: assert [{'pk': 'WS#w...al('1'), ...}] == []
E     
E     Left contains 4 more items, first extra item: {'pk': 'WS#ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA#AMEM#PERSON#1a0921a4-2a41-4608-8a02-8d7617ccc5bc', 'sk': 'CONF#amem_65fd71ef3d7be812#269a5103c0291e3dede856dc', 'source': 'person:1a0921a4-2a41-4608-8a02-8d7617ccc5bc', 'comment_url': '', ...}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_persons_memory_m2_copied_is_erased
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_migration_default.py::TestBeforeTheCutOversStep7::test_the_persons_memory_m2_copied_is_erased
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **Tests the item.** The persons memory m2 copied is erased.
- **Real path.** The real retention handler (lambda/jobs/retention/handler.py, engineering_lineage.py, agent_memory.py, engineering_actors.py, runs.py) runs over moto's tables, and the migration's own scripts (scripts/workspaces/migrate_copy.py, migrate_default.py, migration_quiet.py) and the engineering handlers they guard run as the operator runs them; only the clock, the code host and the Lambda configuration lookup are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (agent_memory.erasure_scopes returns ERASURE_SCOPES again, not walked_scopes(): the memory erasure skips the migration's default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 57 as 7.580.00 (at 8df117e84, tree 54ab55a5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on voc-mp-e's c96f93058 and its fix b8691bb4e (as 7.601.00, a working number): this break or its refit to the fix's lines; the Red here is this run's.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.580.00, taken for voc-eval/248 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
