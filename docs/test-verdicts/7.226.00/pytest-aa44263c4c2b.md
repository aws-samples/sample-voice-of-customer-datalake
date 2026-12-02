---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_claim_with_every_citation_kept_is_not_marked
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_claim_with_every_citation_kept_is_not_marked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

Every citation is counted as refused, the kept ones too.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/notes.py b/voc-datalake/lambda/engineering/knowledge/notes.py
--- a/voc-datalake/lambda/engineering/knowledge/notes.py
+++ b/voc-datalake/lambda/engineering/knowledge/notes.py
@@ -193,7 +193,7 @@
             continue
         removed += len(data['citations']) - len(kept)
         # (each distinct citation the rules refused, never one the MAX_CITATIONS cap left out: that is not a refusal)
-        refused = sum(1 for c in {c for c in data['citations'] if isinstance(c, str)} if not rules.valid(c))
+        refused = sum(1 for c in {c for c in data['citations'] if isinstance(c, str)})
         notes.append(Note(kind=str(data['kind']), package=str(named), claim=safe_text(data['claim'], MAX_CLAIM),
                           citations=kept, subject=subject_of(data.get('subject')), refused=refused))
     return NoteBatch(tuple(notes), dropped, removed, tuple(subjects))
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py:55: in test_a_claim_with_every_citation_kept_is_not_marked
E   AssertionError: assert 3 == 0
E    +  where 3 = Note(kind='test-strategy', package='tests', claim='Each operation has a test of its own.', citations=('tests/test_ops.py:3', 'tests/test_ops.py:4', 'tests/test_ops.py:9'), subject='tested operations', author='', refused=3).refused
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_a_claim_with_every_citation_kept_is_not_marked
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `notes.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A claim with every citation kept is not marked.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (every citation is counted as refused, the kept ones too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
