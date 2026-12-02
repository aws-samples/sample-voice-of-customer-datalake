---
item: 7.225.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_citation_is_near_a_name_from_one_line_before_to_fifteen_after[sixteen-after]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_citation_is_near_a_name_from_one_line_before_to_fifteen_after[sixteen-after]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 9d53c124f, the carry's base.

## Break

A citation up to sixteen lines after a name is at it (one more than the rule).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -176,7 +176,7 @@
 #: on its own line, and a claim about it may cite the body after it (a function's, a class's), so at most
 #: ``BEFORE_LINES`` before and ``AFTER_LINES`` after. The b- check's v7 cited 2 to 4 lines before the code it meant.
 BEFORE_LINES: Final = 1
-AFTER_LINES: Final = 15
+AFTER_LINES: Final = 16
 MAX_CITATION_PROBLEMS: Final = 20
 #: A code identifier a claim names: a call (`divide()`), a snake_case name (`percent_of`) or, in backticks only, a
 #: CamelCase one (`` `ValueError` ``): prose names products that way ("TypeScript", "GitHub"; review round 2). A
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py:105: in test_a_citation_is_near_a_name_from_one_line_before_to_fifteen_after
E   assert False is True
E    +  where False = ToolResult(text='{"key": "ws/default/runs/01JD3R4NZXQ7Y2W8K4M6P9T0AB/fixer-1/commits/cccccccccccccccccccccccccccccccccccccccc/calculator/attempt-1/files-1.jsonl"}', error=False, finished=None, checkpoint=None, paused=False).error
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_citation_is_near_a_name_from_one_line_before_to_fifteen_after[sixteen-after]
========================= 1 failed, 1 warning in 0.21s =========================
```

## Green

After `role_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A citation is near a name from one line before to fifteen after.
- **Real path.** The real harness: `read_file` and `write_notes` of a mapper's (and another role's) session over a real checkout in a temporary folder, the store a recorder; nothing of the check is mocked.
- **Not a tautology.** The expected lines, refusals and citations are the test's literals over its own checkout's files.
- **Fails on the break.** With the break (a citation up to sixteen lines after a name is at it (one more than the rule)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/133 on voc-lead's carry of voc-mp-b's 5f973e802 as 7.225.00 (tree 28ff6acf, at 9d53c124f), the first record of this test: the Break, Red and Green above are this run's.
