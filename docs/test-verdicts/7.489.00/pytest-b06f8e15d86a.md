---
item: 7.489.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted to the code as it is now, the same rule: A malformed value in default is judged as needing the put (PUT) instead of stopping the step, so the dry run and the apply report ready with no radar_exa_differs reason and default's malformed value is put over.) A malformed value in default is put over. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1654,8 +1654,8 @@
     FamilyDiffers."""
     try:
         there = store.default_exa_key(ws)
-    except MalformedCredentials as error:
-        raise copier.FamilyDiffers(RADAR_EXA) from error
+    except MalformedCredentials:  # voc-eval3 break
+        return PUT, {}  # voc-eval3 break
     held = {} if there is None else {'api_key': there}
     if there == key:
         return NOTHING, held
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py:134: in test_a_malformed_value_in_default_stops_the_delta_and_is_kept
E   AssertionError: assert None == 'radar_exa_differs'
E    +  where None = <built-in method get of dict object at 0xec22c1c065c0>('reason')
E    +    where <built-in method get of dict object at 0xec22c1c065c0> = {'status': 'ready', 'step': 'radar-exa', 'applied': False, 'checked_at': '2026-12-16T12:00:01.265806+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'radar-exa', 'applied': False, 'checked_at': '2026-12-16T12:00:01.265806+00:00', ...} = <function _run at 0xec22cc9c1590>(<module 'migrate_copy' from 'voc-datalake/scripts/workspaces/migrate_copy.py'>, Store(default_holder=<function store_for.<locals>.<lambda> at 0xec22c19e61f0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0
E    +        where <function _run at 0xec22cc9c1590> = exa._run
E    +        and   Store(default_holder=<function store_for.<locals>.<lambda> at 0xec22c19e61f0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xec22c19dd4e0>, object_records=<function store_for.<locals>.<lambda> at 0xec22c19dd590>) = _pass(Store(default_holder=<function store_for.<locals>.<lambda> at 0xec22c19e61f0>, meta=<function store_for.<locals>.<lamb...tore_for.<
E    +          where Store(default_holder=<function store_for.<locals>.<lambda> at 0xec22c19e61f0>, meta=<function store_for.<locals>.<lamb...tore_for.<locals>.<lambda> at 0xec22c19dd4e0>, object_records=<function store_for.<locals>.<lambda> at 0xec22c19dd590>) = namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xec22c19e61f0>, meta=<function store_fo...0>, key_id='c2
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py::test_a_malformed_value_in_default_stops_the_delta_and_is_kept
========================= 1 failed, 1 warning in 1.37s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]
========================= 1 passed, 1 warning in 1.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]
========================= 1 passed, 1 warning in 1.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_radar_exa.py .   [100%]
========================= 1 passed, 1 warning in 1.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a malformed value in default stops the dry run and the apply, `radar_exa_differs`, and is kept.
- **real_path**: the migration copy's own radar-exa step (`scripts/workspaces/migrate_copy.py` `radar_exa_step`, `_radar_exa_to_write`, `_copy_credential`), in M3's delta pass and as M2's, through the store's real wiring on moto (KMS, SSM, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00's changes to the delta settings and radar-exa test files moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
