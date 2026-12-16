---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_switch.py::test_only_the_switch_and_the_status_are_kept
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_switch.py::test_only_the_switch_and_the_status_are_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

Each report keeps the function's whole environment (secrets included) beside the switch and the status.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_switch.py b/voc-datalake/scripts/workspaces/migrate_switch.py
--- a/voc-datalake/scripts/workspaces/migrate_switch.py
+++ b/voc-datalake/scripts/workspaces/migrate_switch.py
@@ -90,6 +90,7 @@
     on: bool
     status: str | None
     unreadable: bool = False
+    variables: Mapping[str, str] | None = None  # voc-eval break
 
     @property
     def successful(self) -> bool:
@@ -123,7 +124,7 @@
     variables = (config.get('Environment') or {}).get('Variables') or {}
     status = config.get('LastUpdateStatus')
     return Report(name=label, logical=logical, on=resolve_switch(variables),
-                  status=None if status is None else str(status))
+                  status=None if status is None else str(status), variables=dict(variables))  # voc-eval break
 
 
 def _report(lambda_client: Any, resource: Mapping[str, Any]) -> Report | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py F                 [100%]
voc-datalake/lambda/shared/test/test_migrate_switch.py:210: in test_only_the_switch_and_the_status_are_kept
E   AssertionError: assert {'logical', '..., 'variables'} == {'logical', '... 'unreadable'}
E     
E     Extra items in the left set:
E     'variables'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_switch.py::test_only_the_switch_and_the_status_are_kept
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migrate_switch.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only the switch and the status are kept.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (each report keeps the function's whole environment (secrets included) beside the switch and the status), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
