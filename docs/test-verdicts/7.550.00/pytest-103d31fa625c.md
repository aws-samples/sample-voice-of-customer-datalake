---
item: 7.550.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py::test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
digest: 21dc786b776efa65b4bf24b6a0633124575fd6d3d2619818281aa82f0b55d241
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 227b080bbdb46ed9154653cc253ee8b0c3c85336
tree: fac0c80e267ff9cb2eb1fe5819f42eac0a97954d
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
@@ -135,6 +135,6 @@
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
_______ test_an_erasure_job_row_is_exported_without_its_hashes_or_secret _______
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py:17: in test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
    assert {'value_hash', 'restart_hash', 'rekey_key'} & set(shown) == set()
E   AssertionError: assert {'restart_hash'} == set()
E     
E     Extra items in the left set:
E     'restart_hash'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py::test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_erasure_job_hashes.py::test_an_erasure_job_row_is_exported_without_its_hashes_or_secret
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

```
============================== 1 passed in 0.44s ===============================
```

## Reasons

- **Tests the item.** An erasure job row is exported without its hashes or secret.
- **Real path.** The real workspace export's row filter (lambda/jobs/workspace_export/entities.py `_shown`) on an erasure job row the test writes as the worker stores it; no erasure is started, no route or table is involved, and nothing is mocked.
- **Not a tautology.** The test's row is its own literal; the expected kept fields and dropped hashes are named by the test, not read from the code's dropped list.
- **Fails on the break.** With the break (the workspace export no longer leaves an erasure job's restart hash out), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 46 as 7.550.00 (at 0dcb4720d, tree ece03951), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree fac0c80e at 227b080bbdb46ed9154653cc253ee8b0c3c85336 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 04:45 split of 7.614.00's first commit (227b080bb).
