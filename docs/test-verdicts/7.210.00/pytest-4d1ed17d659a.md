---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_never_reads_a_file_past_its_byte_bounds
digest: 2d6244ef9b0002fcb6c8b49434e5ff7ae93cc96f7132194477d5273a2598d05d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_never_reads_a_file_past_its_byte_bounds
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The byte bounds on a file and on all reads dropped.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/understand.py b/voc-datalake/lambda/engineering/knowledge/understand.py
--- a/voc-datalake/lambda/engineering/knowledge/understand.py
+++ b/voc-datalake/lambda/engineering/knowledge/understand.py
@@ -112,8 +112,7 @@
             return False if _owner(path, packages) == package else None
         if path not in lengths:
             size = sizes[path]
-            if (len(lengths) >= MAX_CHECKED_FILES or size > MAX_CHECKED_FILE_BYTES
-                    or spent + size > MAX_CHECKED_BYTES):
+            if len(lengths) >= MAX_CHECKED_FILES:
                 return None
             spent += size
             text = sources.read(path)
```

## Red

```
____________ test_the_check_never_reads_a_file_past_its_byte_bounds ____________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py:140: in test_the_check_never_reads_a_file_past_its_byte_bounds
    assert [check(f'{APP}:1'), check(f'{HOME}:1'), check('packages/web/b.ts:1')] == [None, True, None]
E   assert [True, True, True] == [None, True, None]
E     
E     At index 0 diff: True != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_never_reads_a_file_past_its_byte_bounds
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_understand_marks.py::test_the_check_never_reads_a_file_past_its_byte_bounds
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.36s ===============================
```

## Reasons

- **Tests the item.** The check never reads a file past its byte bounds.
- **Real path.** The real `citation_check` and `publish_refresh` over a fake repository's sources (the files and their reads).
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With no bounds, the big file is read (line 140).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a): the test's file or a test file it imports from changed (7.216.00's new tests and helpers), which moved its digest; this test's body unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
