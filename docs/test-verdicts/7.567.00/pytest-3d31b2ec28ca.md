---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_switch.py::test_a_live_alias_is_read_by_its_qualifier_and_reported_on_its_own
digest: 1d1117401f047927795b6bb1c10aaccca4853e30066c99805e7aa4340106fd8b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice B, its first half (docs/multi-workspace.md, the cut-over's precondition (e4); B1, question 1 of 2026-12-10): the projects' switch (PROJECTS_RESOLVE=true, -c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_switch.py::test_a_live_alias_is_read_by_its_qualifier_and_reported_on_its_own
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

A live alias's report is named by its function's name alone, not '<name>:live', so it is not reported on its own.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_switch.py b/voc-datalake/scripts/workspaces/migrate_switch.py
--- a/voc-datalake/scripts/workspaces/migrate_switch.py
+++ b/voc-datalake/scripts/workspaces/migrate_switch.py
@@ -114,7 +114,7 @@
 def _read(lambda_client: Any, name: str, logical: str, qualifier: str | None = None) -> Report:
     """One configuration read (of ``qualifier``, an alias, when given): its switch and status, or ``unreadable`` when
     the read fails (never raised)."""
-    label = name if qualifier is None else f'{name}:{qualifier}'
+    label = name  # voc-eval break
     asked = {} if qualifier is None else {'Qualifier': qualifier}
     try:
         config = lambda_client.get_function_configuration(FunctionName=name, **asked)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py F                 [100%]
voc-datalake/lambda/shared/test/test_migrate_switch.py:164: in test_a_live_alias_is_read_by_its_qualifier_and_reported_on_its_own
E   AssertionError: assert [('voc-memory..., True, True)] == [('voc-memory..., True, True)]
E     
E     At index 1 diff: ('voc-memory-api', 'MemoryApiFunctionLiveAlias1A2B3C4D', True, True) != ('voc-memory-api:live', 'MemoryApiFunctionLiveAlias1A2B3C4D', True, True)
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_switch.py::test_a_live_alias_is_read_by_its_qualifier_and_reported_on_its_own
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `migrate_switch.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A live alias is read by its qualifier and reported on its own.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a live alias's report is named by its function's name alone, not '<name>:live', so it is not reported on its own), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
