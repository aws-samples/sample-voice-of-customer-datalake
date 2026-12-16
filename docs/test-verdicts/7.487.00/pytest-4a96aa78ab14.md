---
item: 7.487.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_steps_records_are_its_own_and_its_passes_never_another_steps_sharing_the_prefix
digest: 673a033746df9b2dd1348c0eb11ae46b6b558b271b414e6533ac0b5c5075132a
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

3h-M3, the cut-over's delta for the one-record steps (7.502.00): in M3's delta pass the plugins' and design tools'
settings the deployment changed since the migration copied them are put again over default's copy while that copy is
the migration's own (its keyed digest one the migration recorded, M2's or any delta pass's; each pass records what it
will put before it puts it); a put again cut short between a plugin's list and its credentials is finished by the
rerun or a later freeze. Every plugin is judged before any write, M2's step too, and the delta's dry run judges as its
apply. A copy another writer put stops the step (`plugin_differs`, `design_tools_differs`); the migration's copy
holding settings the deployment no longer holds stops it (`plugin_settings_gone`, `design_tools_gone`), default's
kept. Each pass writes its own record, M2's kept; digests only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_steps_records_are_its_own_and_its_passes_never_another_steps_sharing_the_prefix
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A step's records take every row sharing its prefix.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1092,7 +1092,7 @@
             'ConsistentRead': True, **({'ExclusiveStartKey': dict(start)} if start else {})}
         response = workspaces.query(**request)
         found.extend(row for row in response.get('Items', [])
-                     if row['sk'] == sort_key or str(row['sk']).startswith(f'{sort_key}{copier.DELTA_MARK}'))
+                     if row['sk'] == sort_key or str(row['sk']).startswith(sort_key))
         start = response.get('LastEvaluatedKey')
         if not start:
             return found
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:151: in test_a_steps_records_are_its_own_and_its_passes_never_another_steps_sharing_the_prefix
E   AssertionError: assert ['MIGRATION#p...lugins-other'] == ['MIGRATION#p...:00:00+00:00']
E     
E     Left contains one more item: 'MIGRATION#plugins-other'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_steps_records_are_its_own_and_its_passes_never_another_steps_sharing_the_prefix
========================= 1 failed, 1 warning in 1.47s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the plugins' records are M2's and its own delta pass's, never `MIGRATION#plugins-other`.
- **real_path**: the migration copy's own plugins and design-tools steps (`scripts/workspaces/migrate_copy.py`, in M3's delta pass and as M2's) through the store's real wiring on moto (KMS, SSM, Secrets Manager, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00's changes to the delta settings and radar-exa test files moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.487.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
