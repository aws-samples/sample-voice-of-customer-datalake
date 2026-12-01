---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_answers_only_for_the_packages_own_paths_and_real_line_numbers
digest: cf5f13309d8a3b9435a84c11c3dd0bd0ba754d9d66c6b0a052738f1fcf194fe4
verdict: ACCEPT
evaluator: voc-eval/111
author: voc-mp-b/author
sha: c86d8cde6
tree: 881b447345982b26a0e5c8eb368eef79cfa831fb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_answers_only_for_the_packages_own_paths_and_real_line_numbers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

A path not among the commit's files is answered as gone whatever package it belongs to (another package's path too).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/understand.py b/voc-datalake/lambda/engineering/knowledge/understand.py
--- a/voc-datalake/lambda/engineering/knowledge/understand.py
+++ b/voc-datalake/lambda/engineering/knowledge/understand.py
@@ -107,7 +107,7 @@
         if citation.startswith('https://') or not path or not (line.isascii() and line.isdigit()) or int(line) < 1:
             return None
         if path not in sizes:
-            return False if _owner(path, packages) == package else None
+            return False
         if path not in lengths:
             size = sizes[path]
             if (len(lengths) >= MAX_CHECKED_FILES or size > MAX_CHECKED_FILE_BYTES
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py:123: in test_the_check_answers_only_for_the_packages_own_paths_and_real_line_numbers
E   assert [False, False...e, None, True] == [False, None,...e, None, True]
E     
E     At index 1 diff: False != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_answers_only_for_the_packages_own_paths_and_real_line_numbers
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `understand.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The check answers only for the package's own paths and real line numbers.
- **Real path.** The real `citation_check` and `publish_refresh` over a fake repository's sources (the files and their reads).
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With another package's path answered as gone, it is marked (line 123).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
