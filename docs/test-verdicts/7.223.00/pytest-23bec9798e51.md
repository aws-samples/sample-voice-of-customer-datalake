---
item: 7.223.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
digest: 5f238928086a2aff7600a316358a3fd48ea81b74cc4232d2f5cc33050b0bfedd
verdict: ACCEPT
evaluator: voc-eval/130
author: voc-mp-b/author
sha: 0f2ae766f
tree: 77d803f58b7f8edd23078a5d1335d09f493bafa5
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

A dropped note is recorded by its claim text instead of its subject, so the claim reaches the log.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/notes.py b/voc-datalake/lambda/engineering/knowledge/notes.py
--- a/voc-datalake/lambda/engineering/knowledge/notes.py
+++ b/voc-datalake/lambda/engineering/knowledge/notes.py
@@ -185,7 +185,7 @@
             reason = 'citation' if not kept else 'cap' if len(notes) >= MAX_NOTES else ''
         if reason:
             _drop(dropped, reason)
-            subjects.append((reason, subject_of(data.get('subject'))))
+            subjects.append((reason, str(data.get('claim'))))
             continue
         removed += len(data['citations']) - len(kept)
         notes.append(Note(kind=str(data['kind']), package=str(named), claim=safe_text(data['claim'], MAX_CLAIM),
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py:121: in test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
E   AssertionError: assert [('calculator..., 'citation')] == [('calculator..., 'citation')]
E     
E     At index 0 diff: ('calculator', ['t-1'], 'Each operation has a test of its own.', 'citation') != ('calculator', ['t-1'], 'test layout', 'citation')
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_no_mapper_recorded_is_dropped_and_logged_by_its_task_subject_and_reason
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `notes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A note about a package no mapper recorded is dropped and logged by its task subject and reason.
- **Real path.** The real board (`FlowGuard`, the board API), the real knowledge store's package listing, the real coordinator tool and the real run's end over moto's tables and workspace bucket; the model is never called.
- **Not a tautology.** The expected packages, shards, log fields and drafts are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a dropped note is recorded by its claim text instead of its subject, so the claim reaches the log), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/130 on voc-lead's carry of voc-mp-b's ca2479dd5 as 7.223.00 (tree 77d803f5, at 0f2ae766f), the first record of this test: the Break, Red and Green above are this run's.
