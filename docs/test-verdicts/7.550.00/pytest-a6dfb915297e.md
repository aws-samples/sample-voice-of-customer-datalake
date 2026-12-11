---
item: 7.550.00
test: voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py::test_the_rule_reaches_exactly_an_erasure_by_email_unlimited_or_limited_to_the_boards
digest: a420c39a56cfe6da7cf8ccb4649deada4c40d8673e5f5957d7fa8bd13714e248
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py::test_the_rule_reaches_exactly_an_erasure_by_email_unlimited_or_limited_to_the_boards
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 46's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0dcb4720d.

## Break

An erasure limited to the boards' own source no longer reaches the boards.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_raw.py b/voc-datalake/lambda/shared/feature_requests_raw.py
--- a/voc-datalake/lambda/shared/feature_requests_raw.py
+++ b/voc-datalake/lambda/shared/feature_requests_raw.py
@@ -46,7 +46,7 @@
     boards and re-keys their +1s: one by email, unlimited or limited to the boards' own source. The one rule both the
     worker's boards phase (jobs/retention/boards.py ``applies``) and the restart's lookup (api/settings_handler.py
     ``_restart_source``) read."""
-    return field == 'email' and source in (None, '', FEATURE_REQUESTS_SOURCE)
+    return field == 'email' and source in (None, '')  # voc-eval break
 
 
 REQUEST_CONTENT: Final = ('request_id', 'board_id', 'title', 'description', 'fields', 'reporter_email',
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py F    [100%]
voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py:25: in test_the_rule_reaches_exactly_an_erasure_by_email_unlimited_or_limited_to_the_boards
E   assert [True, True, ...e, False, ...] == [True, True, ...e, False, ...]
E     
E     At index 2 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py::test_the_rule_reaches_exactly_an_erasure_by_email_unlimited_or_limited_to_the_boards
========================= 1 failed, 1 warning in 0.13s =========================
```

## Green

After `feature_requests_raw.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py .    [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py .    [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py .    [100%]
========================= 1 passed, 1 warning in 0.09s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The rule reaches exactly an erasure by email unlimited or limited to the boards.
- **Real path.** The shared rule itself (lambda/shared/feature_requests_raw.py `erasure_reaches_boards`), called directly with each case: the one function the worker's boards phase and the restart's lookup both read. No route, table or export is involved, and nothing is mocked.
- **Not a tautology.** The expected answers are the test's own literal list, one for each case, not values the rule computed.
- **Fails on the break.** With the break (an erasure limited to the boards' own source no longer reaches the boards), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 46 as 7.550.00 (at 0dcb4720d, tree ece03951), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.550.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
