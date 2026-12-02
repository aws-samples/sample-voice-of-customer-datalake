---
item: 7.232.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py::test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
digest: 96bb74831566e1af7ff535ac454fe607e76c9e5301dffa3c464f0352bcacaeb0
verdict: ACCEPT
evaluator: voc-eval/140
author: voc-mp-b/author
sha: fb6f7383e
tree: 84a13f6a357c2f0f4f1d6b04243c6926386a8f4a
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
@@ -380,7 +380,6 @@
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py:60: in test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
E   AssertionError: assert [] == ['docs']
E     
E     Right contains one more item: 'docs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py::test_a_run_with_no_note_left_to_draft_still_logs_what_it_dropped
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py . [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py . [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_drop_log_once.py . [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A run with no note left to draft still logs what it dropped.
- **Real path.** The real `reduce_package` and `render` over real `Note`s; for the drop log, the run's end (`_draft`) over the moto world of the understand-end suite, with the real pack store (one test wraps it so its claim fails); nothing of the reduce or the log mocked.
- **Not a tautology.** The expected pairs, drops, documents and logged subjects are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a run with nothing to draft says nothing of what it dropped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/140 on voc-lead's carry of voc-mp-b's 14a4a3d00 as 7.232.00 (tree 84a13f6a, at fb6f7383e), the first record of this test: the Break, Red and Green above are this run's.
