---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_form_its_owner_deleted_since_m2_goes_from_default_each_copy_with_its_tombstone
digest: 9b91676b30a66f399a7499a6fd9ec4f8ee2b4a810dab2593d9eb20403202de24
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

3h-M3, M3's delta for `feedback_forms` (7.551.00, voc-lead's 09:36 12-09 (2)): each gone copy of a form's rows
(its `FORM#` row, revisions, funnel counters, saved reports, a test response) is deleted with its contentless
tombstone, as a conversation's; a gone pin form whose pins' copy in default (`WS#{d}#PINS#{form}`) holds a row stops
M3 by name (`delta_gone_pins_kept`), judged before any delete and checked again before its copy's delete in the
apply; only a pin form's id (the hard delete's own rule) is a pin form.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_form_its_owner_deleted_since_m2_goes_from_default_each_copy_with_its_tombstone
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A gone form's copies are expired, with no tombstone, instead of deleted with one. (Refitted at train 47's (A), 688a5a0a4: The apply's expiry now defers to a link's own (`if expiry is None else expiry`); `or family == 'feedback_forms'` is added to the policy's test as before.) In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4503,7 +4503,7 @@
             taken.add(detail)
             counts[f'{family}#{EXPIRED}'] = counts.get(f'{family}#{EXPIRED}', 0) + 1
             noted()  # at once: a stop before the summary's delete keeps the detail's count
-        expired = GONE_POLICY[family] == GONE_EXPIRE if expiry is None else expiry
+        expired = (GONE_POLICY[family] == GONE_EXPIRE or family == 'feedback_forms') if expiry is None else expiry
         _delete_gone_copy(store, ws, table, family, copy, run, expired=expired)
         outcome = f"{family}#{EXPIRED if expired else DELETED}"
         counts[outcome] = counts.get(outcome, 0) + 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:99: in test_a_form_its_owner_deleted_since_m2_goes_from_default_each_copy_with_its_tombstone
E   AssertionError: assert ('ready', 'applied', {}) == ('ready', 'ap...ck_forms': 5})
E     
E     At index 2 diff: {} != {'feedback_forms': 5}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_form_its_owner_deleted_since_m2_goes_from_default_each_copy_with_its_tombstone
========================= 1 failed, 1 warning in 1.31s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a form deleted since M2 goes from default, all five copies, each `deleted` with one contentless tombstone naming no key.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
