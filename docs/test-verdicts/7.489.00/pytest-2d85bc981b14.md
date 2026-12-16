---
item: 7.489.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_the_dry_run_says_the_delta_would_put_and_writes_nothing
digest: bf33fe119afea56dbb38adb72fa3e57129cbbda06fd0055065960937a4fb0a81
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

3h-M3, M3's delta for M2's radar-exa step (7.488.00's follow-up, on 7.487.00's seam): the cut-over's delta pass
runs the step as it runs the design tools'. The deployment's Exa key, changed since M2, is put again over default's
copy only while that copy is still the migration's own (its keyed digest one the step's own records hold); a key
anything else wrote, or a malformed value, stops the step (`radar_exa_differs`); a key the deployment removed stops it
too (`radar_exa_gone`), default's kept: the delta never deletes a credential. Each pass writes its own record, M2's
left as it was; the dry run judges as the apply. Outside the delta, M2's rerun judges default's copy by its value.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_the_dry_run_says_the_delta_would_put_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted to the code as it is now, the same rule: the dry run saying the delta would put nothing.) The dry run never says it would put. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1641,7 +1641,7 @@
         except copier.FamilyDiffers:
             return report(m1.REFUSED, reason=RADAR_EXA_DIFFERS, workspace_id=found, key_set=key is not None)
         return report(m1.READY, outcome=WOULD_COPY_RADAR_EXA, workspace_id=found, key_set=key is not None,
-                      would_write=verdict == PUT, **({'would_clear': True} if verdict == CLEAR else {}))
+                      would_write=False, **({'would_clear': True} if verdict == CLEAR else {}))
     return _recorded(store, holder, report, lambda: _copy_radar_exa(store, found, key, holder, report, now))
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py:112: in test_the_dry_run_says_the_delta_would_put_and_writes_nothing
E   AssertionError: assert ('ready', 'wo...r_exa', False) == ('ready', 'wo...ar_exa', True)
E     
E     At index 2 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_the_dry_run_says_the_delta_would_put_and_writes_nothing
========================= 1 failed, 1 warning in 1.51s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]
========================= 1 passed, 1 warning in 1.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]
========================= 1 passed, 1 warning in 1.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]
========================= 1 passed, 1 warning in 1.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the delta's dry run of a rotated key says `would_write` True and writes nothing.
- **real_path**: the migration copy's own radar-exa step (`scripts/workspaces/migrate_copy.py` `radar_exa_step`, `_radar_exa_to_write`, `_copy_credential`), in M3's delta pass and as M2's, through the store's real wiring on moto (KMS, SSM, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00 (the mirror) rewrote the code around the Break; the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
