---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_b_checks_thinned_claim_is_marked_for_the_approver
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_b_checks_thinned_claim_is_marked_for_the_approver
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

The approver's render never shows the refused mark.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -525,7 +525,7 @@
     for note in claims:
         marks = ''.join(f'[^{numbers.setdefault(c, len(numbers) + 1)}]' for c in note.citations)
         about = f'**{_escape(note.subject)}**: ' if note.subject else ''
-        thinned = f' {refused_mark(note.refused)}' if review and note.refused else ''
+        thinned = ''
         lines.append(f'- {about}{_escape(note.claim)}{marks}{thinned}'
                      f'{" (edited by a person)" if note.author else ""}')
     return lines
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py:41: in test_the_b_checks_thinned_claim_is_marked_for_the_approver
E   AssertionError: assert 'Each operation has a test of its own.[^1] _(its other citations were refused: 2)_' in '# Test strategy: `tests`\n\n- **tested operations**: Each operation has a test of its own.[^1]\n\n[^1]: `tests/test_ops.py:3`\n'
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_b_checks_thinned_claim_is_marked_for_the_approver
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The b checks thinned claim is marked for the approver.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (the approver's render never shows the refused mark), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
