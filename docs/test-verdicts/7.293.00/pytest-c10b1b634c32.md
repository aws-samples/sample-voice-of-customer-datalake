---
item: 7.293.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_longer_partition_form_wins_over_a_shorter_one_naming_its_sort_key
digest: 4409a86e4b35264f0744657f7dc1a6a07f9f6f379bed09a27d722864e9b738be
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-1 of the migration into default: the dry run sorts every row of the deployment's scope into the family the migration treats it as (by its partition key and, where the design splits a partition, its sort key; a workspace's row, by its key or its form's owner attribute, never counted), counts each family and its rows that may hold a person's data, refuses a row no form claims (named by its form, never its key) and any row of a family with no workspace form yet (precondition 2), reads each table by key only within its page cap (never a partial count), and writes its report readable by its operator alone.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_longer_partition_form_wins_over_a_shorter_one_naming_its_sort_key
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3682cac03, the carry's base.

## Break

A form naming its sort key wins over a longer partition form.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -81,7 +81,7 @@
         """The longest partition form first, then one that names its sort key (two sort key forms of one partition
         form never overlap: a test holds every form's ``(table, key, sk)`` unique and no sort key a prefix of
         another's)."""
-        return len(self.key), self.sk is not None
+        return self.sk is not None, len(self.key)
 
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
```

## Red

```
___ test_a_longer_partition_form_wins_over_a_shorter_one_naming_its_sort_key ___
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:1398: in test_a_longer_partition_form_wins_over_a_shorter_one_naming_its_sort_key
    assert script.families.classify('voc-x', 'A#B#1', 'S#1') == longer
E   AssertionError: assert Form(table='v...', owner=None) == Form(table='v...e, owner=None)
E     
E     Omitting 3 identical items, use -vv to show
E     Differing attributes:
E     ['key', 'family', 'kind', 'sk']
E     
E     Drill down into differing attribute key:
E       key: 'A#' != 'A#B#'...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_longer_partition_form_wins_over_a_shorter_one_naming_its_sort_key
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_longer_partition_form_wins_over_a_shorter_one_naming_its_sort_key
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

## Reasons

- **Tests the item.** A longer partition form wins over a shorter one naming its sort key.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its families (`migration_families.py`): their classifier, counts and checks called directly, the table reader over moto or a paged stub, and the report writer on a temporary folder; nothing of the rule under test mocked.
- **Not a tautology.** The expected families, kinds, checks and modes are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a form naming its sort key wins over a longer partition form), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/219 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 58847d32, at 3682cac03), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 (7.306.00, 7.307.00; at 1af767042): its file grew with the migration's new readers and their tests, which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
