---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_persons_edit_the_refresh_finds_again_carries_no_mark
digest: 80898d5ec26a5b794d08efcc7eae0e1df46ba523b01d10aaa4fd8781fe86e8ac
verdict: ACCEPT
evaluator: voc-eval/134
author: voc-mp-b/author
sha: 3cf53836f
tree: a36ab34ec3aa049256524524330353173eae0cd2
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
@@ -311,7 +311,7 @@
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py:128: in test_a_persons_edit_the_refresh_finds_again_carries_no_mark
E   AssertionError: assert [('user-1', 1)] == [('user-1', 0)]
E     
E     At index 0 diff: ('user-1', 1) != ('user-1', 0)
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_persons_edit_the_refresh_finds_again_carries_no_mark
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A persons edit the refresh finds again carries no mark.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (a person's edit takes the refresh's refused mark with its citations), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
