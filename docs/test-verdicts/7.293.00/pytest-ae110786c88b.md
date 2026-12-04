---
item: 7.293.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_partition_the_design_splits_is_placed_by_its_sort_key[voc-agents-AGENT#a1-RUN#r1-agent_runs-blocker]
digest: d12237cec430edee8b79093cd2283b5bd3fd8e2c745df3086492cbd797605570
verdict: ACCEPT
evaluator: voc-eval/219
author: voc-mp-d/author
sha: 3682cac03
tree: 58847d324ffd986b886aa133580ef8623e742835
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_partition_the_design_splits_is_placed_by_its_sort_key[voc-agents-AGENT#a1-RUN#r1-agent_runs-blocker]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3682cac03, the carry's base.

## Break

Among partition forms of one length, one naming its sort key no longer wins (the first listed does).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -81,7 +81,7 @@
         """The longest partition form first, then one that names its sort key (two sort key forms of one partition
         form never overlap: a test holds every form's ``(table, key, sk)`` unique and no sort key a prefix of
         another's)."""
-        return len(self.key), self.sk is not None
+        return len(self.key), False
 
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:810: in test_a_partition_the_design_splits_is_placed_by_its_sort_key
E   AssertionError: assert ('agents', 'moves') == ('agent_runs', 'blocker')
E     
E     At index 0 diff: 'agents' != 'agent_runs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_partition_the_design_splits_is_placed_by_its_sort_key[voc-agents-AGENT#a1-RUN#r1-agent_runs-blocker]
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A partition the design splits is placed by its sort key.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its families (`migration_families.py`): their classifier, counts and checks called directly, the table reader over moto or a paged stub, and the report writer on a temporary folder; nothing of the rule under test mocked.
- **Not a tautology.** The expected families, kinds, checks and modes are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (among partition forms of one length, one naming its sort key no longer wins (the first listed does)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/219 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 58847d32, at 3682cac03), the first record of this test: the Break, Red and Green above are this run's.
