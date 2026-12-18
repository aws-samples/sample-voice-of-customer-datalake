---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_root_file_never_decides_where_a_note_goes
digest: f11ffc99fe562cc22e24481fb4fd14edc3e00f4eca4df3b0ad521a02e3e463f6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_root_file_never_decides_where_a_note_goes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

A note moved to another package loses its root-file citations (the root file taken as the source package's, not the claim's evidence).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -256,7 +256,7 @@
     other = next(iter(holders)) if len(holders) == 1 else None
     if other is None or other == package:
         return package, raw
-    moved = json.dumps({**data, 'package': other}, ensure_ascii=False)
+    moved = json.dumps({**data, 'package': other, 'citations': [c for c in citations if not (isinstance(c, str) and is_root_file(c.rpartition(':')[0]))]}, ensure_ascii=False)
     # (a line the relabel would put past the line bound stays, to be dropped and reported as before)
     return (other, moved) if len(moved.encode()) <= MAX_LINE_BYTES else (package, raw)
 
```

## Red

```
_______________ test_a_root_file_never_decides_where_a_note_goes _______________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py:68: in test_a_root_file_never_decides_where_a_note_goes
    assert _cited(world, CALC)[about_calc.claim] == ('calculator/ops.py:4', 'pyproject.toml:2')
E   AssertionError: assert ('calculator/ops.py:4',) == ('calculator/...oject.toml:2')
E     
E     Right contains one more item: 'pyproject.toml:2'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_root_file_never_decides_where_a_note_goes
============================== 1 failed in 0.97s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_root_file_never_decides_where_a_note_goes
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **Tests the item.** A root file never decides where a note goes.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (a root file decides where a note goes, as any other path), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.226.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
