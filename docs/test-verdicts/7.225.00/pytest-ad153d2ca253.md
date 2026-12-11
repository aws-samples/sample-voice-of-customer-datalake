---
item: 7.225.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_the_mappers_read_shows_each_lines_number
digest: 131b2d3185b78519b95759a42c83155a6f7c3a350884659b57f75badde9cd5c6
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

A mapper reads numbered lines, and each `path:line` citation is checked against the checkout before it is written (bug 2 of the b- check): the harness's read_file shows the mapper `<n>| <line>` as git numbers lines (another role reads the text as it is unless it asks); write_notes refuses a line past the file's end, an unknown path, a range or a bare path, and a cited code identifier far from where it occurs (one line before to fifteen after, or a definition line up to fifteen above), naming where it does occur, at most twenty problems; a commit's sha and a comment's URL pass. The model re-cites and calls again.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_the_mappers_read_shows_each_lines_number
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec52a0d28, the carry's base.

## Break

The mapper's read_file shows no numbers (it counts lines itself, as before the fix).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/tools.py b/voc-datalake/lambda/engineering/runtime/harness/tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/tools.py
@@ -367,7 +367,7 @@
 #: (the citations fix) The roles whose read_file always numbers its lines: those that cite ``path:line`` (the mapper's
 #: notes), so a citation is the number shown, never a count of the model's own. Any role may ask for numbers
 #: (``numbered``); every other role reads the text as it is, so a fixer never writes numbers back into a file.
-NUMBERED_ROLES: Final = frozenset({'mapper'})
+NUMBERED_ROLES: Final = frozenset()
 
 READ_TOOLS: Final = (
     ToolSpec('read_file', 'Read one file of the checkout. With `numbered`, each line is shown as `<n>| <line>`, '
```

## Red

```
________________ test_the_mappers_read_shows_each_lines_number _________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py:58: in test_the_mappers_read_shows_each_lines_number
    assert '    18|     if b == 0:' in read.text
E   assert '    18|     if b == 0:' in '<<<DATA file:calculator/ops.py 399115480fc94202>>>\n"""Calculator operations."""\n\n\ndef add(a, b):\n    return a + ..."percent_of(15, 200) == 30."""\n    return value * pct / 100\n\n<<<END DATA file:calculator/ops.py 399115480fc94202>>>'
E    +  where '<<<DATA file:calculator/ops.py 399115480fc94202>>>\n"""Calculator operations."""\n\n\ndef add(a, b):\n    return a + ..."percent_of(15, 200) == 30."""\n    return value * pct / 100\n\n<<<END DATA file:calculator/ops.py 399115480fc94202>>>' = ToolResult(text='<<<DATA file:calculator/ops.py 399115480fc94202>>>\n"""Calculator operations."""\n\n\ndef add(a, b):\...\n\n<<<END DATA file:calculator/ops.py 399115480fc94202>>>', error=False, finished=None, checkpoint=None, paused=False).text
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_the_mappers_read_shows_each_lines_number
============================== 1 failed in 0.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_the_mappers_read_shows_each_lines_number
============================== 1 passed in 0.16s ===============================
```

```
============================== 1 passed in 0.16s ===============================
```

```
============================== 1 passed in 0.15s ===============================
```

## Reasons

- **Tests the item.** The mappers read shows each lines number.
- **Real path.** The real harness: `read_file` and `write_notes` of a mapper's (and another role's) session over a real checkout in a temporary folder, the store a recorder; nothing of the check is mocked.
- **Not a tautology.** The expected lines, refusals and citations are the test's literals over its own checkout's files.
- **Fails on the break.** With the break (the mapper's read_file shows no numbers (it counts lines itself, as before the fix)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/133 on voc-lead's carry of voc-mp-b's 5f973e802 as 7.225.00 (tree 28ff6acf, at 9d53c124f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/137 on voc-lead's carry of voc-mp-b's ec51f6ac7 as 7.229.00 (tree a50d2e58, at ec52a0d28): its file changed one case of another test (a range, now taken, became a backwards span) and the shape refusal's words, which moved its digest; this test is unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.225.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
