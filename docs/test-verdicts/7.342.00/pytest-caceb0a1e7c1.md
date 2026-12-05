---
item: 7.342.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_rerun_finds_the_transformed_copy_already_there
digest: 3bdb23755b0df1d2868d3103b46336bf91188d77be3ad383600c6ae7febb59c2
verdict: ACCEPT
evaluator: voc-eval/233
author: voc-mp-d/author
sha: 4346cfeed
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2e of the migration into default (docs/multi-workspace.md, the row families' "Settings"): the settings copy, by an operator script, under the migration lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_rerun_finds_the_transformed_copy_already_there
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

In `migration_copy.py` line 161, one condition changed: `return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if self.lists` becomes `return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if not self.l`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -158,7 +158,7 @@
 
     def as_row(self) -> dict[str, int]:
         row = {'read': self.read, 'copied': self.copied, 'already': self.already, 'changed': self.changed}
-        return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if self.lists else row
+        return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if not self.lists else row
 
 
 def _ours(there: Mapping[str, Any], copied: Mapping[str, Any]) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py:131: in test_a_rerun_finds_the_transformed_copy_already_there
E   AssertionError: assert {'read': 3, '...nged': 0, ...} == {'read': 3, '... 'changed': 0}
E     
E     Omitting 4 identical items, use -vv to show
E     Left contains 2 more items:
E     {'listed': 0, 'listed_already': 0}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_settings.py::test_a_rerun_finds_the_transformed_copy_already_there
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_settings.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A rerun finds the transformed copy already there.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_copy.py` line 161, one condition changed: `return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if self.lists` becomes `return {**row, 'listed': self.listed, 'listed_already': self.listed_already} if not self.l`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.342.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
