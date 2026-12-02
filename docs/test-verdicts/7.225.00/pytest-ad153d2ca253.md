---
item: 7.225.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_the_mappers_read_shows_each_lines_number
digest: a2427cad7a4655bbec918b92fd08c75a63926809ce19ef3fcaedd94eb3ce02ab
verdict: ACCEPT
evaluator: voc-eval/133
author: voc-mp-b/author
sha: 9d53c124f
tree: 28ff6acfbbf40889aa6a7a23c414c81237b170c3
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

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 9d53c124f, the carry's base.

## Break

The mapper's read_file shows no numbers (it counts lines itself, as before the fix).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/tools.py b/voc-datalake/lambda/engineering/runtime/harness/tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/tools.py
@@ -364,7 +364,7 @@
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py:58: in test_the_mappers_read_shows_each_lines_number
E   assert '    18|     if b == 0:' in '<<<DATA file:calculator/ops.py 6637df62162e51df>>>\n"""Calculator operations."""\n\n\ndef add(a, b):\n    return a + ..."percent_of(15, 200) == 30."""\n    return value * pct / 100\n\n<<<END DATA file:calculator/ops.py 6637df62162e51df>>>'
E    +  where '<<<DATA file:calculator/ops.py 6637df62162e51df>>>\n"""Calculator operations."""\n\n\ndef add(a, b):\n    return a + ..."percent_of(15, 200) == 30."""\n    return value * pct / 100\n\n<<<END DATA file:calculator/ops.py 6637df62162e51df>>>' = ToolResult(text='<<<DATA file:calculator/ops.py 6637df62162e51df>>>\n"""Calculator operations."""\n\n\ndef add(a, b):\...\n\n<<<END DATA file:c
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_the_mappers_read_shows_each_lines_number
========================= 1 failed, 1 warning in 0.22s =========================
```

## Green

After `tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The mappers read shows each lines number.
- **Real path.** The real harness: `read_file` and `write_notes` of a mapper's (and another role's) session over a real checkout in a temporary folder, the store a recorder; nothing of the check is mocked.
- **Not a tautology.** The expected lines, refusals and citations are the test's literals over its own checkout's files.
- **Fails on the break.** With the break (the mapper's read_file shows no numbers (it counts lines itself, as before the fix)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/133 on voc-lead's carry of voc-mp-b's 5f973e802 as 7.225.00 (tree 28ff6acf, at 9d53c124f), the first record of this test: the Break, Red and Green above are this run's.
