---
item: 7.223.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
digest: ed31398f5c411b0aac1f6133fa72213c42d9a1da672fa44a038d525963fc75b1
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

A map step never skips a package that has a pack, and a note's dropping is logged (bug 1 of the b- check): the board's fan_out adds every package of the run's connection with a pack, up to the step's shard cap, to a map by packages (shards normalised, a path the shard rule refuses never added, a failed listing failing the fan-out before any row), and tells the coordinator to post a task for each; the run's end moves a note to another package's draft only when all its path citations lie in one other non-root mapped package (a root's or a parent's note never moves; a note about an unmapped package is dropped as before); every dropped note is logged by run, package, tasks, subject and reason, never its claim text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0f2ae766f, the carry's base.

## Break

A dropped note is recorded by its claim text instead of its subject, so the claim reaches the log. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/notes.py
+++ b/voc-datalake/lambda/engineering/knowledge/notes.py
@@ -194,6 +194,6 @@
             reason = 'citation' if not kept else 'cap' if len(notes) >= MAX_NOTES else ''
         if reason:
             _drop(dropped, reason)
-            subjects.append((reason, subject_of(data.get('subject'))))
+            subjects.append((reason, str(data.get('claim'))))
             continue
         removed += len(data['citations']) - len(kept)
```

## Red

```
_ test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py:121: in test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
    assert [(r.__dict__['package'], r.__dict__['tasks'], r.__dict__['subject'], r.__dict__['reason']) for r in logged] \
E   AssertionError: assert [('calculator..., 'citation')] == [('calculator..., 'citation')]
E     
E     At index 0 diff: ('calculator', ['t-1'], 'Each operation has a test of its own.', 'citation') != ('calculator', ['t-1'], 'test layout', 'citation')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

## Reasons

- **Tests the item.** A note about a package no mapper recorded is dropped and logged by its task subject and reason.
- **Real path.** The real board (`FlowGuard`, the board API), the real knowledge store's package listing, the real coordinator tool and the real run's end over moto's tables and workspace bucket; the model is never called.
- **Not a tautology.** The expected packages, shards, log fields and drafts are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a dropped note is recorded by its claim text instead of its subject, so the claim reaches the log), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/130 on voc-lead's carry of voc-mp-b's ca2479dd5 as 7.223.00 (tree 77d803f5, at 0f2ae766f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.223.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
