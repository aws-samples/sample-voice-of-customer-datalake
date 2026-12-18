---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_mark_is_counted_once_per_refused_citation
digest: 34660b91e9f0e9b95bac73c19363cf2db81828337bdf5653caa2c3a263a06d19
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-b/author
sha: 2038bc33e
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_mark_is_counted_once_per_refused_citation
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

A citation given twice and refused is counted twice.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/notes.py b/voc-datalake/lambda/engineering/knowledge/notes.py
--- a/voc-datalake/lambda/engineering/knowledge/notes.py
+++ b/voc-datalake/lambda/engineering/knowledge/notes.py
@@ -198,7 +198,7 @@
             continue
         removed += len(data['citations']) - len(kept)
         # (each distinct citation the rules refused, never one the MAX_CITATIONS cap left out: that is not a refusal)
-        refused = sum(1 for c in {c for c in data['citations'] if isinstance(c, str)} if not rules.valid(c))
+        refused = sum(1 for c in data['citations'] if isinstance(c, str) and not rules.valid(c))
         notes.append(Note(kind=str(data['kind']), package=str(named), claim=safe_text(data['claim'], MAX_CLAIM),
                           citations=kept, subject=subject_of(data.get('subject')), refused=refused))
     return NoteBatch(tuple(notes), dropped, removed, tuple(subjects))
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py:62: in test_the_mark_is_counted_once_per_refused_citation
E   AssertionError: assert (('tests/test_ops.py:3',), 3) == (('tests/test_ops.py:3',), 2)
E     
E     At index 1 diff: 3 != 2
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_mark_is_counted_once_per_refused_citation
========================= 1 failed, 1 warning in 0.17s =========================
```

## Green

After `notes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.13s =========================
```

## Reasons

- **Tests the item.** The mark is counted once per refused citation.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (a citation given twice and refused is counted twice), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.226.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
