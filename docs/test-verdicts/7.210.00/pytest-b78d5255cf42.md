---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_knows_paths_and_lines_only_and_reads_each_file_once
digest: 9ba8761ca835edfe8484f123bce915eecafef7f47d00875769e97bf7dec83b61
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A knowledge-base refresh's draft shows what it kept and dropped, for the approver only: a kept document names the version and commit its claims come from (carried through each refresh that keeps it again); a document learned again lists the previous version's machine claims it did not find again, under 'Dropped since version N' (never a person's edit, never a claim found again but flagged); a kept citation the refresh's commit no longer holds (a deleted file, a line past its end, checked against the run's files, within read bounds, the package's own paths only) is marked in its footnote. The marks survive pack.json (malformed ones dropped) and an edit, and none of it is in what agents receive.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_knows_paths_and_lines_only_and_reads_each_file_once
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

Each citation reads its file again (no cache).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/understand.py b/voc-datalake/lambda/engineering/knowledge/understand.py
--- a/voc-datalake/lambda/engineering/knowledge/understand.py
+++ b/voc-datalake/lambda/engineering/knowledge/understand.py
@@ -108,7 +108,7 @@
             return None
         if path not in sizes:
             return False if _owner(path, packages) == package else None
-        if path not in lengths:
+        if True:
             size = sizes[path]
             if (len(lengths) >= MAX_CHECKED_FILES or size > MAX_CHECKED_FILE_BYTES
                     or spent + size > MAX_CHECKED_BYTES):
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py:107: in test_the_check_knows_paths_and_lines_only_and_reads_each_file_once
E   AssertionError: assert ['packages/we...utes/home.ts'] == ['packages/we...utes/home.ts']
E     
E     At index 1 diff: 'packages/web/src/app.ts' != 'packages/web/src/routes/home.ts'
E     Left contains 2 more items, first extra item: 'packages/web/src/app.ts'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_knows_paths_and_lines_only_and_reads_each_file_once
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `understand.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The check knows paths and lines only and reads each file once.
- **Real path.** The real `citation_check` and `publish_refresh` over a fake repository's sources (the files and their reads).
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With no cache, a file is read twice (line 107).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
