---
item: 7.225.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_camelcase_name_is_checked_only_in_backticks[prose]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_camelcase_name_is_checked_only_in_backticks[prose]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 9d53c124f, the carry's base.

## Break

A CamelCase name in prose is checked too, not only in backticks.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -193,7 +193,7 @@
     """The code identifiers ``claim`` names, each once, in order (their bare names: `divide()` is `divide`)."""
     in_code = {token for span in _CODE_SPAN.findall(claim) for token in _IDENTIFIER.findall(span)}
     found = (token for token in _IDENTIFIER.findall(claim)
-             if token.endswith('()') or '_' in token.strip('_') or (_CAMEL.search(token) and token in in_code))
+             if token.endswith('()') or '_' in token.strip('_') or _CAMEL.search(token))
     return list(dict.fromkeys(token.removesuffix('()') for token in found))
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py:170: in test_a_camelcase_name_is_checked_only_in_backticks
E   AssertionError: assert True is False
E    +  where True = ToolResult(text='write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...add a citation of the definition line of the body it is in)', error=True, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text='write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...add a citation of the definition line of the body it is in)', error=True, finished=None, checkpoint=None, paused=False) = _write(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...14/test_a_cam
E    +      where {'kind': 'convention', 'subject': 'operations', 'claim': 'The settings are written in TypeScript and kept on GitHub.', 'citations': ['calculator/settings.py:2']} = _note('The settings are written in TypeScript and kept on GitHub.', 'calculator/settings.py:2')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py::test_a_camelcase_name_is_checked_only_in_backticks[prose]
========================= 1 failed, 1 warning in 0.22s =========================
```

## Green

After `role_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_citations.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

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

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A camelcase name is checked only in backticks.
- **Real path.** The real harness: `read_file` and `write_notes` of a mapper's (and another role's) session over a real checkout in a temporary folder, the store a recorder; nothing of the check is mocked.
- **Not a tautology.** The expected lines, refusals and citations are the test's literals over its own checkout's files.
- **Fails on the break.** With the break (a CamelCase name in prose is checked too, not only in backticks), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/133 on voc-lead's carry of voc-mp-b's 5f973e802 as 7.225.00 (tree 28ff6acf, at 9d53c124f), the first record of this test: the Break, Red and Green above are this run's.
