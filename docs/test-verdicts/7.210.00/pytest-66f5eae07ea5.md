---
item: 7.210.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py::test_the_approval_draft_marks_what_it_kept_and_dropped
digest: c8e62fe421ebe6105a6de1e9b071c6b0bbc2744428d7f167688ca59e8811c5ef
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

A knowledge-base refresh's draft shows what it kept and dropped, for the approver only: a kept document names the version and commit its claims come from (carried through each refresh that keeps it again); a document learned again lists the previous version's machine claims it did not find again, under 'Dropped since version N' (never a person's edit, never a claim found again but flagged); a kept citation the refresh's commit no longer holds (a deleted file, a line past its end, checked against the run's files, within read bounds, the package's own paths only) is marked in its footnote. The marks survive pack.json (malformed ones dropped) and an edit, and none of it is in what agents receive.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py::test_the_approval_draft_marks_what_it_kept_and_dropped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

A kept document is never marked (its origin not recorded). (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -373,2 +373,2 @@
             if base is not None and documents[kind]:
-                kept[kind] = previous.kept.get(kind, base)
+                pass
```

## Red

```
____________ test_the_approval_draft_marks_what_it_kept_and_dropped ____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py:24: in test_the_approval_draft_marks_what_it_kept_and_dropped
    assert f'Kept from version 1 (built from commit `{SHA[:12]}`)' in v2.documents['test-strategy']
E   AssertionError: assert 'Kept from version 1 (built from commit `d4d4d4d4d4d4`)' in '# Test strategy: `packages/web`\n\n- **tests**: Tests sit beside the code.[^1]\n\n[^1]: `packages/web/test/app.test.ts:1`\n'
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py::test_the_approval_draft_marks_what_it_kept_and_dropped
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py::test_the_approval_draft_marks_what_it_kept_and_dropped
============================== 1 passed in 0.98s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

```
============================== 1 passed in 0.99s ===============================
```

## Reasons

- **Tests the item.** The approval draft of a refresh marks what it kept and dropped.
- **Real path.** The real runtime approval draft over the suite's moto table and bucket (an Understand run at its approval step).
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With no origin, the draft's kept line is missing (line 24).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
