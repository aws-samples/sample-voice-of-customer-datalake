---
item: 7.550.00
test: voc-datalake/lambda/jobs/retention/test/test_boards_erasure_rule.py::test_the_rule_reaches_exactly_an_erasure_by_email_unlimited_or_limited_to_the_boards
digest: fbbc573dd6239d138966f6387ad17260d9d5db3cdd5961ad3b95499b5006e8b9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 0dcb4720d
tree: ece0395195383593eb650fd05b7b3442e8bd93dd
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
========================= 1 passed, 1 warning in 0.09s =========================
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
