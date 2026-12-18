---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_persons_edit_the_refresh_finds_again_carries_no_mark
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_persons_edit_the_refresh_finds_again_carries_no_mark
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

A person's edit takes the refresh's refused mark with its citations.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -326,7 +326,7 @@
             # (here the claim is a person's edit: a held machine claim is one the refresh did not say again,
             # ``_contested``. The edit takes the refresh's citations, never its refused-citations mark: it is the
             # person's claim, not a mapper's; round 1)
-            claims[note.key] = _with_citations(claims[note.key], note.citations)
+            claims[note.key] = _with_citations(claims[note.key], note.citations, note.refused)
         elif note.subject in edited_subjects and not ((note.key, note.subject) in said_again
                                                       and note.subject in held_subjects):
             contradicting.append(note)
```

## Red

```
_________ test_a_persons_edit_the_refresh_finds_again_carries_no_mark __________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py:128: in test_a_persons_edit_the_refresh_finds_again_carries_no_mark
    assert [(n.author, n.refused) for n in refreshed.documents['convention']] == [('user-1', 0)]
E   AssertionError: assert [('user-1', 1)] == [('user-1', 0)]
E     
E     At index 0 diff: ('user-1', 1) != ('user-1', 0)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_persons_edit_the_refresh_finds_again_carries_no_mark
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_persons_edit_the_refresh_finds_again_carries_no_mark
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **Tests the item.** A persons edit the refresh finds again carries no mark.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (a person's edit takes the refresh's refused mark with its citations), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.226.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
