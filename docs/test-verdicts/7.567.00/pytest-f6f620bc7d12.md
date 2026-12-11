---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_switch.py::test_another_alias_is_not_read_and_one_not_an_arn_is_unreadable
digest: 229d2f4fa5508cb739411c6e0843f7fd92099dd6e8784a61afe8664df3696a78
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_switch.py::test_another_alias_is_not_read_and_one_not_an_arn_is_unreadable
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

Every alias the stacks hold is read, not only the live one, so a beta alias is read too.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_switch.py b/voc-datalake/scripts/workspaces/migrate_switch.py
--- a/voc-datalake/scripts/workspaces/migrate_switch.py
+++ b/voc-datalake/scripts/workspaces/migrate_switch.py
@@ -138,7 +138,7 @@
     if arn is None:
         return Report(name=physical, logical=logical, on=False, status=None, unreadable=True)
     name, alias = arn.groups()
-    return _read(lambda_client, name, logical, alias) if alias == LIVE_ALIAS else None
+    return _read(lambda_client, name, logical, alias)  # voc-eval break
 
 
 def function_switches(lambda_client: Any, resources: Iterable[Mapping[str, Any]]) -> list[Report]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py F                 [100%]
voc-datalake/lambda/shared/test/test_migrate_switch.py:195: in test_another_alias_is_not_read_and_one_not_an_arn_is_unreadable
E   AssertionError: assert ['voc-memory-...ory-api:beta'] == ['voc-memory-api']
E     
E     Left contains one more item: 'voc-memory-api:beta'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_switch.py::test_another_alias_is_not_read_and_one_not_an_arn_is_unreadable
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `migrate_switch.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_switch.py .                 [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Another alias is not read and one not an arn is unreadable.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (every alias the stacks hold is read, not only the live one, so a beta alias is read too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
