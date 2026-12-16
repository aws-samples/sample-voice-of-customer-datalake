---
item: 7.490.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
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

3h-M3: a rerun of a delta pass keeps what its earlier attempts recorded putting.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
```

## Break

(Refitted to the code as it is now, the same rule: An earlier attempt's puts are forgotten: put_before keeps each family a pass's record named but drops the digests of its targets and done digests, so a rerun's row no longer names the tokens its first attempt put.) 7.490.00's fix reverted: its change to `voc-datalake/scripts/workspaces/migrate_copy.py` (commit bb5bbf586) applied in reverse, every hunk, so a rerun of a delta pass records only its own attempt's puts again. In my scratch tree at train 33's frozen sha (418943abe) with the landing fix staged (tree 1dfa6384, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1149,7 +1149,7 @@
                                   for family, digests in (row.get(PUT_BEFORE) or {}).items()}
     for name in ('targets', 'digests'):
         for family, digest in (row.get(name) or {}).items():
-            found.setdefault(str(family), set()).add(str(digest))
+            found.setdefault(str(family), set())  # voc-eval3 break
     _add_one_digest(found, row, single)
     return {family: sorted(digests) for family, digests in sorted(found.items())}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:525: in test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
E   AssertionError: assert '12574ce3291c4b7bf94b89f8e82397065d21a37eb6c805ca2ba9e12e0322712e' in []
E    +  where '12574ce3291c4b7bf94b89f8e82397065d21a37eb6c805ca2ba9e12e0322712e' = _digest(<module 'migrate_copy' from 'voc-datalake/scripts/workspaces/migrate_copy.py'>, namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf746f295dc70>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xf74
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_rerun_of_an_unfinished_pass_keeps_the_tokens_its_first_attempt_put
========================= 1 failed, 1 warning in 1.50s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]
========================= 1 passed, 1 warning in 1.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

7.487.00's carry review: the first attempt puts tokens A and stops before its done record; the same freeze's rerun for tokens B writes its pending row, then its put fails. Default holds A, which the row still names (``put_before``), so a later freeze puts its tokens over A, never taking A for another writer's. Real path: M3's delta pass (scripts/workspaces/migrate_copy.py's plugins, design-tools and radar-exa steps) over moto's tables and secrets through the store's real wiring; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (6 red in the run). Green 3/3 after the restore; no clock or sleep. Judged as a fix: red with the fix reverted (its own change, every hunk); its breaks written here.
- **Re-recorded** by voc-eval3/1: Moved at train 42's freeze (90e5b3a68): 7.542.00 (the mirror) rewrote the code around the Break; the test unchanged, its Break refitted by hand to the same rule. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
