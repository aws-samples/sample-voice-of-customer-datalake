---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_claim_two_notes_give_keeps_the_mark_of_the_one_that_lost_citations
digest: 34660b91e9f0e9b95bac73c19363cf2db81828337bdf5653caa2c3a263a06d19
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

The 7.223.00 live check's bugs 2-3: a top-level file a package's mapper cited is that package's evidence, and never decides where a note goes (a file in a folder no mapper covers is still dropped); a claim kept with fewer citations than its mapper gave carries the count refused (`Note.refused`, outside the note's equality), shown to the approver only ("_(its other citations were refused: N)_"), kept in pack.json only when non-zero, read back within its bound, never carried by a claim kept from an approved version nor by a person's edit.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_claim_two_notes_give_keeps_the_mark_of_the_one_that_lost_citations
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

A claim two map tasks said keeps the first one's refused count, not the larger.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -297,7 +297,7 @@
 
 def _with_citations(note: Note, citations: Iterable[str], refused: int = 0) -> Note:
     return replace(note, citations=tuple(sorted({*note.citations, *citations}))[:MAX_CITATIONS],
-                   refused=max(note.refused, refused))
+                   refused=note.refused)
 
 
 def _merged(notes: Iterable[Note]) -> list[Note]:
```

## Red

```
__ test_a_claim_two_notes_give_keeps_the_mark_of_the_one_that_lost_citations ___
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py:89: in test_a_claim_two_notes_give_keeps_the_mark_of_the_one_that_lost_citations
    assert [n.refused for n in pack.documents['convention']] == [2]
E   assert [0] == [2]
E     
E     At index 0 diff: 0 != 2
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_claim_two_notes_give_keeps_the_mark_of_the_one_that_lost_citations
============================== 1 failed in 0.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_claim_two_notes_give_keeps_the_mark_of_the_one_that_lost_citations
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **Tests the item.** A claim two notes give keeps the mark of the one that lost citations.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (a claim two map tasks said keeps the first one's refused count, not the larger), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.226.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
