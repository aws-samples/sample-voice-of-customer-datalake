---
item: 7.225.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_name_in_a_path_or_after_a_module_is_not_checked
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_name_in_a_path_or_after_a_module_is_not_checked
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec52a0d28, the carry's base.

## Break

A name after a dot, a `/` or a `:` is checked as the claim's own identifier.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -239,7 +239,7 @@
 #: A code identifier a claim names: a call (`divide()`), a snake_case name (`percent_of`) or, in backticks only, a
 #: CamelCase one (`` `ValueError` ``): prose names products that way ("TypeScript", "GitHub"; review round 2). A
 #: name after a dot, a ``/`` or a ``:`` is a member's, a path's or a module's part: its own definition may be anywhere.
-_IDENTIFIER: Final = re.compile(r'(?<![\w./:])[A-Za-z_]\w*(?:\(\))?')
+_IDENTIFIER: Final = re.compile(r'(?<![\w])[A-Za-z_]\w*(?:\(\))?')
 _CODE_SPAN: Final = re.compile(r'`([^`\n]*)`')
 #: The citations the run's end keeps (knowledge/notes.py ``CitationRules``) besides ``path:line`` and
 #: ``path:first-last``: a full commit sha
```

## Red

```
____________ test_a_name_in_a_path_or_after_a_module_is_not_checked ____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py:207: in test_a_name_in_a_path_or_after_a_module_is_not_checked
    assert not _write(w, _note(claim, 'calculator/settings.py:30')).error
E   AssertionError: assert not True
E    +  where True = ToolResult(text='write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...add a citation of the definition line of the body it is in)', error=True, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text='write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...add a citation of the definition line of the body it is in)', error=True, finished=None, checkpoint=None, paused=False) = _write(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...7/test_a_name_in_a_path_or_after0/repo', home='<tmp>/home'), {'kind': 'convention', 'subject': 'operations', 'claim': 'The settings sit beside `src/my_module/x.py` and use crate::my_module for parsing.', 'citations': ['calculator/settings.py:30']})
E    +      where {'kind': 'convention', 'subject': 'operations', 'claim': 'The settings sit beside `src/my_module/x.py` and use crate::my_module for parsing.', 'citations': ['calculator/settings.py:30']} = _note('The settings sit beside `src/my_module/x.py` and use crate::my_module for parsing.', 'calculator/settings.py:30')
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_name_in_a_path_or_after_a_module_is_not_checked
============================== 1 failed in 0.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_name_in_a_path_or_after_a_module_is_not_checked
============================== 1 passed in 0.17s ===============================
```

```
============================== 1 passed in 0.16s ===============================
```

```
============================== 1 passed in 0.18s ===============================
```

## Reasons

- **Tests the item.** A name in a path or after a module is not checked.
- **Real path.** The real harness: `read_file` and `write_notes` of a mapper's (and another role's) session over a real checkout in a temporary folder, the store a recorder; nothing of the check is mocked.
- **Not a tautology.** The expected lines, refusals and citations are the test's literals over its own checkout's files.
- **Fails on the break.** With the break (a name after a dot, a `/` or a `:` is checked as the claim's own identifier), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/133 on voc-lead's carry of voc-mp-b's 5f973e802 as 7.225.00 (tree 28ff6acf, at 9d53c124f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/137 on voc-lead's carry of voc-mp-b's ec51f6ac7 as 7.229.00 (tree a50d2e58, at ec52a0d28): its file changed one case of another test (a range, now taken, became a backwards span) and the shape refusal's words, which moved its digest; this test is unchanged. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.225.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
