---
item: 7.210.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py::test_the_approval_draft_marks_what_it_kept_and_dropped
digest: a884958cbc1f0f8f9a31266171b63d322ac7d7bccc521dcab539ab087bed4246
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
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

A kept document is never marked (its origin not recorded).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -169,7 +169,7 @@
             documents[kind] = tuple(previous.documents.get(kind, ()))
             flagged.extend(f for f in previous.flagged if f.claim.kind == kind)
             if base is not None and documents[kind]:
-                kept[kind] = previous.kept.get(kind, base)
+                pass
             continue
         mapped = [n for n in own if n.kind == kind]
         own_edits = [e for e in edits if e.kind == kind]
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py:24: in test_the_approval_draft_marks_what_it_kept_and_dropped
E   AssertionError: assert 'Kept from version 1 (built from commit `d4d4d4d4d4d4`)' in '# Test strategy: `packages/web`\n\n- **tests**: Tests sit beside the code.[^1]\n\n[^1]: `packages/web/test/app.test.ts:1`\n'
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py::test_the_approval_draft_marks_what_it_kept_and_dropped
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The approval draft of a refresh marks what it kept and dropped.
- **Real path.** The real runtime approval draft over the suite's moto table and bucket (an Understand run at its approval step).
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With no origin, the draft's kept line is missing (line 24).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/111 on tree 0893ec92 (the landing validate's jscpd fixes moved shared setup into a helper, so this test's digest moved; no assertion changed): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
