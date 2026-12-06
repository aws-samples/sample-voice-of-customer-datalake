---
item: 7.375.00
test: voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
digest: ba2682d59c92153b9b2547b3b8f491594842294db3778a1ccc4bde111b9ad4e3
verdict: ACCEPT
evaluator: voc-eval/240
author: voc-mp-d/author
sha: 1454d1a9e
tree: a272131cb28734abf6d7b950c1aa7d208d682370
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory scanner and memory retention leave the deployment's sessions and memories while the migration's freeze is set (3h-M3s-3, "The scheduled jobs" in quiescence); each workspace's still go.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 11's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1454d1a9e.

## Break

The scanner reads the freeze on every run, with or without a deployment session.

```diff
diff --git a/voc-datalake/lambda/memory/scanner/handler.py b/voc-datalake/lambda/memory/scanner/handler.py
--- a/voc-datalake/lambda/memory/scanner/handler.py
+++ b/voc-datalake/lambda/memory/scanner/handler.py
@@ -219,8 +219,6 @@
     one strongly consistent GetItem) only when the window holds a deployment session. A read that fails, or no
     ``WORKSPACES_TABLE``, leaves the deployment's sessions too (never read as not frozen): the workspaces' are queued
     as ever, then the run raises it (``scan_and_enqueue``), and the next run, 15 minutes later, tries again."""
-    if not any(session.get('workspace') is None for session in sessions):
-        return sessions, None
     unread: Exception | None = None
     try:
         frozen = _deployment_frozen()
```

## Red

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py F                   [100%]
voc-datalake/lambda/memory/test/test_freeze_skips.py:96: in test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
E   AssertionError: Expected 'deployment_frozen' to not have been called. Called 1 times.
E   Calls: [call(dynamodb.Table(name='workspaces'))].
FAILED voc-datalake/lambda/memory/test/test_freeze_skips.py::test_the_freeze_is_read_only_when_the_window_holds_a_deployment_session
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/memory/test/test_freeze_skips.py .                   [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The freeze is read only when the window holds a deployment session.
- **Real path.** The real memory scanner and retention handlers (`lambda/memory/`) over moto, and M1's schedules check; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, counts and outcomes are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the scanner reads the freeze on every run, with or without a deployment session), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/240 on voc-lead's train 11 as 7.375.00 (at 1454d1a9e, tree a272131c), the first record of this test at its landing number: the Break, Red and Green above are this run's.
