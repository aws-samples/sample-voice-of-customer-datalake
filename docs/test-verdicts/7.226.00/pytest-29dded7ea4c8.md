---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_mark_is_kept_in_the_drafts_pack_json_and_only_when_there_is_one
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_mark_is_kept_in_the_drafts_pack_json_and_only_when_there_is_one
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

pack.json always writes a refused count, an unmarked claim's bytes changed.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -613,7 +613,7 @@
 def _note_json(note: Note) -> dict[str, Any]:
     # (the refused-citations mark only when there is one: an unmarked claim's bytes as before)
     return {'claim': note.claim, 'citations': list(note.citations), 'subject': note.subject, 'author': note.author,
-            **({'refused': note.refused} if note.refused else {})}
+            'refused': note.refused}
 
 
 def to_json(pack: Pack) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py:72: in test_the_mark_is_kept_in_the_drafts_pack_json_and_only_when_there_is_one
E   assert 'refused' not in "{'schema': ...ckages': []}"
E     
E     'refused' is contained here:
E       or': '', 'refused': 0}], 'review-guide': [], 'test-strategy': [], 'ci': [], 'glossary': [], 'how-we-work': []}, 'flagged': [], 'packages': []}
E     ?           +++++++
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py::test_the_mark_is_kept_in_the_drafts_pack_json_and_only_when_there_is_one
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_thinned_claims.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The mark is kept in the drafts pack json and only when there is one.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (pack.json always writes a refused count, an unmarked claim's bytes changed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
