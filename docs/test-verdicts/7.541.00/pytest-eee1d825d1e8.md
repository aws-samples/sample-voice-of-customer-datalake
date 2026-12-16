---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_registry_row_met_first_takes_its_links_copy_before_its_own[past-ttl]
digest: b46a8a2b4a3a42f8c3c3726e85e10aac97b215f43fdcb8c77d910ec79deb2e8d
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

3h-M3, slice M3-3b part 3b-5: M3's delta for the review links (docshares)

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_registry_row_met_first_takes_its_links_copy_before_its_own[past-ttl]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

When a registry row is met first, its link's copy is deleted as an expiry (no tombstone) whenever the link's ttl has passed, even though its project's delete took it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4557,7 +4557,7 @@
             or there.get('project_id') != copy.get('project_id')):
         raise copier.FamilyDiffers(DOCSHARES)  # a row at the link's key that is not the migration's copy of it
     held()
-    _delete_gone_copy(store, ws, table, DOCSHARES, there, run, expired=False)  # its project's delete took it
+    _delete_gone_copy(store, ws, table, DOCSHARES, there, run, expired=ttl_passed(there, run[2]))  # voc-eval break
     outcome = f'{DOCSHARES}#{DELETED}'
     counts[outcome] = counts.get(outcome, 0) + 1
     noted()
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py:157: in test_a_registry_row_met_first_takes_its_links_copy_before_its_own
E   AssertionError: assert 1 == 2
E    +  where 1 = len([{'pk': 'WS#ws_01M9ZBJH5H4ZJXNDMF8JMR4JMY', 'sk': 'MIGRATION#tombstone#docshares#78773b6e75910df05a70aa1df799ab631f66d9233a5d3b6968693b9813d4aff0', 'family': 'docshares', 'holder': 'migration-m3-dsh123', ...}])
E    +    where [{'pk': 'WS#ws_01M9ZBJH5H4ZJXNDMF8JMR4JMY', 'sk': 'MIGRATION#tombstone#docshares#78773b6e75910df05a70aa1df799ab631f66d9233a5d3b6968693b9813d4aff0', 'family': 'docshares', 'holder': 'migration-m3-dsh123', ...}] = tombstones(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf6485fa87530>, meta=<function store_fo...S3 object at 0xf648601b3620>, cmk='719e9
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py::test_a_registry_row_met_first_takes_its_links_copy_before_its_own[past-ttl]
========================= 1 failed, 1 warning in 1.16s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.19s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_docshares.py .   [100%]
========================= 1 passed, 1 warning in 1.13s =========================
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
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.541.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own rule, refitted to today's code (its line moved or was rewritten); the Red and Green above are this run's.
