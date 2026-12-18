---
item: 7.232.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py::test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
digest: 3f5c52f492d5c87c0acb72ee4ac060d26d609eb4d3e2e11e7b9f9f0c2f1aa24e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A kept claim said again under a new subject name is listed as said again in other words, not dropped plus new (the Mac's b- check of 7.225.00): a pair needs the same fact (never opposing) and a shared cited line; only a claim new to this refresh pairs, one to one; a kept claim with no citation, or one the refresh's check says is gone, never pairs; and a run's dropped notes are logged once, never again on the Stop's ended path, and still when nothing is drafted or the claim fails.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py::test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at fb6f7383e, the carry's base.

## Break

A run with nothing to draft says nothing of what it dropped.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -386,7 +386,6 @@
     empty = tuple(package for package, found in notes.items() if not found)
     to_draft = {package: found for package, found in notes.items() if found}
     if not to_draft and not unreadable:
-        _say(said)   # (nothing to draft, so nothing claimed: each call says why)
         return PackDrafts(NO_NOTES, empty=empty)
     if unreadable:
         logger.warning('engineering pack: notes that cannot be read; those packages are not drafted',
```

## Red

```
_______ test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped _______
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py:60: in test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
    assert _said(caplog, 'engineering pack: a note was dropped') == ['docs']
E   AssertionError: assert [] == ['docs']
E     
E     Right contains one more item: 'docs'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py::test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py::test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **Tests the item.** A run with no note left to draft still logs what it dropped.
- **Real path.** The real `reduce_package` and `render` over real `Note`s; for the drop log, the run's end (`_draft`) over the moto world of the understand-end suite, with the real pack store (one test wraps it so its claim fails); nothing of the reduce or the log mocked.
- **Not a tautology.** The expected pairs, drops, documents and logged subjects are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a run with nothing to draft says nothing of what it dropped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/140 on voc-lead's carry of voc-mp-b's 14a4a3d00 as 7.232.00 (tree 84a13f6a, at fb6f7383e), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.232.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
