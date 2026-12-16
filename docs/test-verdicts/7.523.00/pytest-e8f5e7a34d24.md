---
item: 7.523.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A gone pin form's copy goes with no tombstone. (Refitted at train 38: the line moved with 7.524.00's library delta.)

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4522,7 +4522,7 @@
     counts as deleted; one still there and changed is copier.FamilyDiffers, its pending tombstone removed first),
     then the tombstone confirmed; an expiry's copy with no tombstone."""
     holder, release, at, key = run
-    tombstone = None if expired else gone_tombstone(ws, family, copy[copier.MIGRATED_FROM], key,
+    tombstone = None if expired or str(copy.get('sk') or '').startswith(PIN_FORM_SK_PREFIX) else gone_tombstone(ws, family, copy[copier.MIGRATED_FROM], key,
                                                     (holder, release, at))
     if tombstone is not None:
         store.put_tombstone(tombstone)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:147: in test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py:88: in _the_form_alone_goes
E   AssertionError: assert 0 == 1
E    +  where 0 = len({})
E    +    where {} = _tombstones(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xe34feb7a9bc0>, meta=<function store_fo...oc-projects'), 'voc-radar': dynamodb.Table(name='voc-radar'), 'voc-watermarks': dynamodb.Table(name='voc-watermarks')}))
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_a_gone_pin_form_with_no_pins_in_default_goes_with_its_tombstone
========================= 1 failed, 1 warning in 1.30s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.26s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.25s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py .       [100%]
========================= 1 passed, 1 warning in 1.25s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a gone pin form with no pins in default goes, with one tombstone.
- **real_path**: the migration copy's own delta-gone step (`scripts/workspaces/migrate_copy.py`: the judging walk, `gone_verdict`, the apply and its pins checks) in M3's delta pass, through the store's real wiring on moto.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.523.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
