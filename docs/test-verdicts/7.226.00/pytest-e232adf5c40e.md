---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_root_file_note_stays_with_its_mappers_package_when_the_root_is_mapped
digest: 3ce67c149b9447d244a0993b9dcd0ceef1c10444ae90b1be3759227da1ad45f9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_root_file_note_stays_with_its_mappers_package_when_the_root_is_mapped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

A root file a package's mapper cited is not that package's evidence (dropped, as before).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -175,7 +175,7 @@
         for citation in citations if isinstance(citations, list) else ():
             if isinstance(citation, str) and not citation.startswith('https://'):
                 path = citation.rpartition(':')[0]
-                if path and (under(path, package) or is_root_file(path)):
+                if path and under(path, package):
                     found.add(path)
     return frozenset(found)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py:74: in test_a_root_file_note_stays_with_its_mappers_package_when_the_root_is_mapped
E   AssertionError: assert 'pytest reads its settings from pyproject.toml.' in {}
E    +  where 'pytest reads its settings from pyproject.toml.' = Note(kind='ci', package='tests', claim='pytest reads its settings from pyproject.toml.', citations=('pyproject.toml:1',), subject='pytest configuration', author='', refused=0).claim
E    +  and   {} = _cited(World(client=<botocore.client.DynamoDB object at 0xe0024429c6e0>, s3=<botocore.client.S3 object at 0xe002427ca900>, workspace=<engineering.workspace.store.WorkspaceStore object at 0xe00241ecc830>), 'tests')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_root_file_note_stays_with_its_mappers_package_when_the_root_is_mapped
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py . [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py . [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A root file note stays with its mappers package when the root is mapped.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (a root file a package's mapper cited is not that package's evidence (dropped, as before)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
