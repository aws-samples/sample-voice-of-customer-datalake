---
item: 7.520.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_the_rate_counters_are_never_copied_and_m1_places_them_ttl
digest: bef241ed858073dbab282b8e4862d6c50499f7feddbebdc98870ffbec7493a23
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

feedback_boards B5 (7.520.00): M2's `feature-boards` step moves the deployment's feedback boards into
default (each row under default's prefix with every attribute as it is, the listing index placed, the rate counters
never copied), rebuilds default's board audience from its copied boards, and M1 no longer refuses a deployment holding
boards; with B5's D5 test, a copied supports' rekey keeps no marker holding its old id.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_the_rate_counters_are_never_copied_and_m1_places_them_ttl
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The board rate counters are placed kept (copied) instead of ttl. (Refitted by voc-eval2: voc-eval3's break changed the family table's line, a continuation line inside its tuple, which the gate reads as changing no code; the same rule on `_forms`' own return line.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -97,1 +97,1 @@
-    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)
+    return tuple(Form(table, key, family, KEPT if family == 'feedback_board_rates' else kind, personal, sk, owner, names_sort_key) for key in keys)
```

## Red

```
________ test_the_rate_counters_are_never_copied_and_m1_places_them_ttl ________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py:224: in test_the_rate_counters_are_never_copied_and_m1_places_them_ttl
    assert (form.family, form.kind) == ('feedback_board_rates', 'ttl')
E   AssertionError: assert ('feedback_bo...ates', 'kept') == ('feedback_bo...rates', 'ttl')
E     
E     At index 1 diff: 'kept' != 'ttl'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_the_rate_counters_are_never_copied_and_m1_places_them_ttl
============================== 1 failed in 0.92s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_feature_boards.py::test_the_rate_counters_are_never_copied_and_m1_places_them_ttl
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

## Reasons

- **tests_item**: the test's own assertions, as it names its rule: the rate counters are never copied and m1 places them ttl.
- **real_path**: the migration copy's own `feature-boards` step (`scripts/workspaces/migration_feature_boards.py`, through `migrate_copy.py`) and retention's board rekey (`lambda/jobs/retention/boards_rekey.py`), on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree 789524e2 at 6e6183324 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
