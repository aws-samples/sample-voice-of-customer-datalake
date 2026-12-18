---
item: 7.229.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_a_span_running_on_past_the_window_is_still_near
digest: 4f8d90c41ab9c2df9820ca1ace512082a0dc05c87e92a04a96082b039eaa0305
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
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

A citation of lines together, `path:first-last`, is kept whole (the Mac's b- check of 7.223.00, where ranged citations were dropped): one reading of a line or span (`outputs.cited_span`, a backwards span none) at the harness's write_notes check, the run's end and the refresh's check; a span is kept when both ends lie in what was shown, refused past the file's end by its last line or from line 0, and near a name when any of its lines is; the refusal shows a span as it was cited.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_a_span_running_on_past_the_window_is_still_near
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec52a0d28, the carry's base.

## Break

A span is near a name only when its last line is within the window after it.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -270,7 +270,7 @@
     """A cited line, or any line of a cited span ``first``-``last`` (one line: both the same), is at an occurrence of a
     name: at most ``BEFORE_LINES`` before it or ``AFTER_LINES`` after it, or a definition line (``_DEFINITION``) at
     most ``AFTER_LINES`` above it (a claim about a function may cite its ``def``; review round 1)."""
-    if first <= occurs + AFTER_LINES and last >= occurs - BEFORE_LINES:
+    if last <= occurs + AFTER_LINES and last >= occurs - BEFORE_LINES:
         return True
     # (the span's lines that may be a definition above the occurrence: at most AFTER_LINES of them)
     return any(_DEFINITION.match(lines[cited - 1])
```

## Red

```
_____________ test_a_span_running_on_past_the_window_is_still_near _____________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py:129: in test_a_span_running_on_past_the_window_is_still_near
    assert not _write(w, _note('alpha_value starts at 1.', 'calculator/settings.py:1-30')).error
E   AssertionError: assert not True
E    +  where True = ToolResult(text='write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...add a citation of the definition line of the body it is in)', error=True, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text='write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...add a citation of the definition line of the body it is in)', error=True, finished=None, checkpoint=None, paused=False) = _write(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...an_running_on_past_th0/repo', home='<tmp>/test_a_span_running_on_past_th0/home'), {'kind': 'convention', 'subject': 'operations', 'claim': 'alpha_value starts at 1.', 'citations': ['calculator/settings.py:1-30']})
E    +      where {'kind': 'convention', 'subject': 'operations', 'claim': 'alpha_value starts at 1.', 'citations': ['calculator/settings.py:1-30']} = _note('alpha_value starts at 1.', 'calculator/settings.py:1-30')
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_a_span_running_on_past_the_window_is_still_near
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_a_span_running_on_past_the_window_is_still_near
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.67s ===============================
```

## Reasons

- **Tests the item.** A span running on past the window is still near.
- **Real path.** The real `cited_span`, `CitationRules`, the refresh's `citation_check`, and the harness's `write_notes` over a real checkout in a temporary folder, with the run's end over moto; nothing of the rules mocked.
- **Not a tautology.** The expected spans, refusals and kept citations are the test's literals over its own files, not values computed.
- **Fails on the break.** With the break (a span is near a name only when its last line is within the window after it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/137 on voc-lead's carry of voc-mp-b's ec51f6ac7 as 7.229.00 (tree a50d2e58, at ec52a0d28), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/137 after voc-lead's landing fix (tree f48fa009, at ec52a0d28): the test file's helper `_cited` now builds its pack through 7.226.00's `_tests_pack` (jscpd's clone), which moved its digest; the steps and every assertion are the same. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.229.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
