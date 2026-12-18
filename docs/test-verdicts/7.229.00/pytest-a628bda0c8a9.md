---
item: 7.229.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec52a0d28, the carry's base.

## Break

A span is no citation (only `path:line` read), as before the fix.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/outputs.py b/voc-datalake/lambda/engineering/runtime/outputs.py
--- a/voc-datalake/lambda/engineering/runtime/outputs.py
+++ b/voc-datalake/lambda/engineering/runtime/outputs.py
@@ -161,7 +161,7 @@
         return None
     first = int(match[1])
     last = int(match[2]) if match[2] is not None else first
-    return (path, first, last) if first <= last else None
+    return (path, first, last) if first == last else None
 
 
 def numbered(text: str, first: int = 1) -> str:
```

## Red

```
_________ test_the_harness_takes_a_span_of_the_lines_a_claim_is_about __________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py:78: in test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
    assert not _write(w, _note('divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18-19')).error
E   assert not True
E    +  where True = ToolResult(text="write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...than the last), a full commit sha or a review comment's URL", error=True, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text="write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...than the last), a full commit sha or a review comment's URL", error=True, finished=None, checkpoint=None, paused=False) = _write(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...harness_takes_a_span_0/repo', home='<tmp>/test_the_harness_takes_a_span_0/home'), {'kind': 'convention', 'subject': 'operations', 'claim': 'divide() raises ZeroDivisionError when b is 0.', 'citations': ['calculator/ops.py:18-19']})
E    +      where {'kind': 'convention', 'subject': 'operations', 'claim': 'divide() raises ZeroDivisionError when b is 0.', 'citations': ['calculator/ops.py:18-19']} = _note('divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18-19')
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
============================== 1 failed in 0.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

## Reasons

- **Tests the item.** The harness takes a span of the lines a claim is about.
- **Real path.** The real `cited_span`, `CitationRules`, the refresh's `citation_check`, and the harness's `write_notes` over a real checkout in a temporary folder, with the run's end over moto; nothing of the rules mocked.
- **Not a tautology.** The expected spans, refusals and kept citations are the test's literals over its own files, not values computed.
- **Fails on the break.** With the break (a span is no citation (only `path:line` read), as before the fix), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/137 on voc-lead's carry of voc-mp-b's ec51f6ac7 as 7.229.00 (tree a50d2e58, at ec52a0d28), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/137 after voc-lead's landing fix (tree f48fa009, at ec52a0d28): the test file's helper `_cited` now builds its pack through 7.226.00's `_tests_pack` (jscpd's clone), which moved its digest; the steps and every assertion are the same. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.229.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
