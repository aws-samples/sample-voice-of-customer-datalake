---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_registry_row_met_first_takes_its_links_copy_before_its_own[past-ttl]
digest: 363d4243f0a42acf8d5713c03ee24701600906ceaadc64e7c23e903832666974
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-3b part 3b-5: M3's delta for the review links (docshares)

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_registry_row_met_first_takes_its_links_copy_before_its_own[past-ttl]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

a registry row's link copy taken first expires with no tombstone when its ttl has passed, though its project's delete took it

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -3898,7 +3898,7 @@
             or there.get('project_id') != copy.get('project_id')):
         raise copier.FamilyDiffers(DOCSHARES)  # a row at the link's key that is not the migration's copy of it
     held()
-    _delete_gone_copy(store, ws, table, DOCSHARES, there, run, expired=False)  # its project's delete took it
+    _delete_gone_copy(store, ws, table, DOCSHARES, there, run, expired=_ttl_passed(there, run[2]))  # voc-eval break
     outcome = f'{DOCSHARES}#{DELETED}'
     counts[outcome] = counts.get(outcome, 0) + 1
     noted()
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py:170: in test_a_registry_row_met_first_takes_its_links_copy_before_its_own
E   AssertionError: assert 1 == 2
E    +  where 1 = len([{'pk': 'WS#ws_01M9FX674VJQ0HMCQ9SV58KCJC', 'sk': 'MIGRATION#tombstone#docshares#f94c842cadc9e58bcc557252b3e5e02545f07895d21a3673daf1871c3e648756', 'family': 'docshares', 'holder': 'migration-m3-dsh123', ...}])
E    +    where [{'pk': 'WS#ws_01M9FX674VJQ0HMCQ9SV58KCJC', 'sk': 'MIGRATION#tombstone#docshares#f94c842cadc9e58bcc557252b3e5e02545f07895d21a3673daf1871c3e648756', 'family': 'docshares', 'holder': 'migration-m3-dsh123', ...}] = _tombstones(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xff151d1701a0>, meta=<function store_fo...S3 object at 0xff151d8d6ba0>, cmk='4038
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_registry_row_met_first_takes_its_links_copy_before_its_own[past-ttl]
========================= 1 failed, 1 warning in 1.09s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.05s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.05s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A registry row met first takes its links copy before its own.
- **Real path.** The real M3 delta (scripts/workspaces/migrate_copy.py) against moto's tables, the deployment's project read as the deployment holds it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a registry row's link copy taken first expires with no tombstone when its ttl has passed, though its project's delete took it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.541.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
