---
item: 7.186.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py::test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
digest: cb74c4044e12604c4ec5984ef382ef782415138ebdff21793b02a04cd94a5242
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

A knowledge-base refresh keeps the previous version's documents its notes do not cover: a document no note of the package touches is v1's as it was (its claims, their citations, its flags), on both drafting paths through `publish_refresh`; a document the refresh learned something for is built wholly from its notes (people's edits aside), so a document it learned nothing for is never blanked.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py::test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

`reduce_package` drops the previous version's documents (the keep branch never taken).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -165,7 +165,7 @@
                               for c in n.citations)
         stale = tuple(c for c in cited if check(c) is False)
     for kind in KINDS:
-        if previous is not None and kind not in learned:
+        if False:
             documents[kind] = tuple(previous.documents.get(kind, ()))
             flagged.extend(f for f in previous.flagged if f.claim.kind == kind)
             if base is not None and documents[kind]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py:64: in test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
E   AssertionError: assert () == (Note(kind='t..., author=''),)
E     
E     Right contains one more item: Note(kind='test-strategy', package='packages/web', claim='Tests sit beside the code.', citations=('packages/web/test/app.test.ts:1',), subject='tests', author='')
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py::test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py . [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py . [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_carry.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The approval draft of a later run keeps v1's documents the run did not learn again, and its own for the one it did.
- **Real path.** The real understand run's end at approval over the suite's fake knowledge store, the store edge: v1 approved, then a later run's draft.
- **Not a tautology.** The expected notes, claims and flags are literals of the test, not values the code under test computed.
- **Fails on the break.** With the documents dropped, the draft's untouched document is empty (line 64).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/93 at voc-lead's carry of 7.173.00 as 7.186.00 (tree fc087806, at 642f9b29c): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/93 on tree 9d96a48a (the carry test's run helper rewritten as a loop over the two mappers for jscpd, same world): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/111 on tree 0893ec92 (the landing validate's jscpd fixes moved shared setup into a helper, so this test's digest moved; no assertion changed): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
