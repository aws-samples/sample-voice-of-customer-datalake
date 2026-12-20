---
item: 7.619.00
test: voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestReviewsOfItsKind::test_a_threshold_run_carries_its_windows_reports_and_a_later_trigger_does_not_replace_them
digest: 079316414789e4511fee603e30aa2014936b5276a3e121d22251bd350e86b25c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: d127bfa7cfe6f8d85747997b9885d2978e8e367a
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestReviewsOfItsKind::test_a_threshold_run_carries_its_windows_reports_and_a_later_trigger_does_not_replace_them
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (d127bfa7c with voc-mp-d's two 7.619.00 hand-overs and voc-mp-g's exact-grants hand-over and engineering cases applied, unstaged) at d127bfa7cfe6f8d85747997b9885d2978e8e367a (tree b604a50a), the gate's own pinned command. The author's tree was not edited.

## Break

A later due new-reviews trigger overwrites the reports a threshold's run carries. In the scratch tree:

```diff
--- a/voc-datalake/lambda/agents/heartbeat/handler.py
+++ b/voc-datalake/lambda/agents/heartbeat/handler.py
@@ -354,2 +354,2 @@
-    if decision.trigger is None:
-        decision.feedback = eng_runs.feedback_of(items, found)
+    if True:
+        decision.feedback = eng_runs.feedback_of(items, found)
```

## Red

```
_ TestReviewsOfItsKind.test_a_threshold_run_carries_its_windows_reports_and_a_later_trigger_does_not_replace_them _
<scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py:334: in test_a_threshold_run_carries_its_windows_reports_and_a_later_trigger_does_not_replace_them
    assert (sent['via']['trigger'], sorted(sent['feedback']['ids']), sent['feedback']['count']) == (
E   AssertionError: assert ('threshold', ['week'], 1) == ('threshold',...', 'week'], 2)
E     
E     At index 1 diff: ['week'] != ['day', 'week']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestReviewsOfItsKind::test_a_threshold_run_carries_its_windows_reports_and_a_later_trigger_does_not_replace_them
============================== 1 failed in 1.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/agents/heartbeat/test/test_heartbeat_engineering.py::TestReviewsOfItsKind::test_a_threshold_run_carries_its_windows_reports_and_a_later_trigger_does_not_replace_them
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

```
============================== 1 passed in 1.78s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.619.00 (exact grants decided per role, their aspect's priority pinned, and the heartbeat's engineering paths)'s rules, the one the break above breaks (a later due new-reviews trigger overwrites the reports a threshold's run carries).
- **real_path**: it drives the product's own code (handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
