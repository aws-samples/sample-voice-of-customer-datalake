---
item: 7.550.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py::test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
digest: 26eeaff74a1ba193694b7c2f73f42074c021fccf8678666b1c9f597977fce1ce
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.548.00's two follow-ups (its review's).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py::test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 46's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0dcb4720d.

## Break

The workspace export no longer leaves an erasure job's restart hash out.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/entities.py b/voc-datalake/lambda/jobs/workspace_export/entities.py
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -111,7 +111,7 @@
 #: value hash and (7.550.00) its restart hash (api/settings_handler.py ``_restart_hash``), and an `account_created`
 #: audit row's email hash (shared/workspace_members.py); and an erasure's own secret (shared/retention.py
 #: ``REKEY_KEY_FIELD``: with it, anyone could tie the +1s that job re-keyed together).
-_DROPPED: Final = {'erasure_jobs': ('value_hash', 'restart_hash', REKEY_KEY_FIELD), 'audit': ('email_sha256',)}
+_DROPPED: Final = {'erasure_jobs': ('value_hash', REKEY_KEY_FIELD), 'audit': ('email_sha256',)}  # voc-eval break
 #: At most this many rows a feedback page (a day may hold many: the page then continues within the day).
 PAGE_LIMIT: Final = 500
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py F [100%]
voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py:17: in test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
E   AssertionError: assert {'restart_hash'} == set()
E     
E     Extra items in the left set:
E     'restart_hash'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py::test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `entities.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py . [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py . [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py . [100%]
========================= 1 passed, 1 warning in 0.08s =========================
```

## Reasons

- **Tests the item.** An erasure job row is exported without its hashes or secret.
- **Real path.** The real workspace export's row filter (lambda/jobs/workspace_export/entities.py `_shown`) on an erasure job row the test writes as the worker stores it; no erasure is started, no route or table is involved, and nothing is mocked.
- **Not a tautology.** The test's row is its own literal; the expected kept fields and dropped hashes are named by the test, not read from the code's dropped list.
- **Fails on the break.** With the break (the workspace export no longer leaves an erasure job's restart hash out), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 46 as 7.550.00 (at 0dcb4720d, tree ece03951), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
