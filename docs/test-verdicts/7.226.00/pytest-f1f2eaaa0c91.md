---
item: 7.226.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_file_in_a_folder_no_mapper_covers_is_still_not_the_packages
digest: f11ffc99fe562cc22e24481fb4fd14edc3e00f4eca4df3b0ad521a02e3e463f6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_file_in_a_folder_no_mapper_covers_is_still_not_the_packages
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3cf53836f, the carry's base.

## Break

Any path is a root file, a file in a folder no mapper covers too.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -160,7 +160,7 @@
     top-level file, or a path under a top-level dot-folder such as ``.github/``): where a package's tooling and CI live.
     The one exception to the package-prefix rule: such a path, cited by a package's mapper, is that package's evidence
     (``cited_paths``), and it never decides where a note goes (``_destination``)."""
-    return is_repository_level(path)
+    return True  # voc-eval break
 
 
 def cited_paths(text: str, package: str) -> frozenset[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py:82: in test_a_file_in_a_folder_no_mapper_covers_is_still_not_the_packages
E   AssertionError: assert 'The docs are written in Markdown.' not in ({'The docs are written in Markdown.': ('docs/a.md:1',), 'pytest reads its settings from pyproject.toml.': ('pyproject.toml:1',)} | {'Operations live in ops.py.': ('calculator/ops.py:4',)})
E    +  where 'The docs are written in Markdown.' = Note(kind='convention', package='tests', claim='The docs are written in Markdown.', citations=('docs/a.md:1',), subject='docs', author='', refused=0).claim
E    +  and   {'The docs are written in Markdown.': ('docs/a.md:1',), 'pytest reads its settings from pyproject.toml.': ('pyproject.toml:1',)} = _cited(World(client=<botocore.client.DynamoDB object at 0xf88603cabb60>, s3=<botocore.client.S3 object at 0xf88601a85e80>, workspace=<engineering.workspace.store.WorkspaceStore object at 0xf88601a87cb0>), 'tests')
E    +  and   {'Operations live in ops.py.': ('calculator/ops.py:4',)} = _cited(World(client=<botocore.client.DynamoDB object at 0xf88603cabb60>, s3=<botocore.client.S3 object at 0xf88601a85e80>, workspace=<engineering.workspace.store.WorkspaceStore object at 0xf88601a87cb0>), 'calculator')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py::test_a_file_in_a_folder_no_mapper_covers_is_still_not_the_packages
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_root_files.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

## Reasons

- **Tests the item.** A file in a folder no mapper covers is still not the packages.
- **Real path.** The real run's end (`understand_end`) over moto's tables and workspace bucket, and the real `parse_notes`, `reduce_package`, `render` and pack.json on in-memory notes; nothing of the rules mocked.
- **Not a tautology.** The expected drafts, marks and counts are the test's literals and seeded notes, not values the code computed.
- **Fails on the break.** With the break (any path is a root file, a file in a folder no mapper covers too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/134 on voc-lead's carry of voc-mp-b's 57333b13e as 7.226.00 (tree a36ab34e, at 3cf53836f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.226.00, taken for voc-eval (voc-lead's 02:00 split of the audit's picks (seed 3103afb7)): a later carry edited this test's file or its chain, which moved its digest.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.226.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times); the same rule broken at its current place is red at the test's own assertion. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
