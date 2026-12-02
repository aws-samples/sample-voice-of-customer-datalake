---
item: 7.229.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
digest: 5fb985b5798b7b20fd701fcfab6c468b9262392d2dfcdcfc36664cac033bc651
verdict: ACCEPT
evaluator: voc-eval/137
author: voc-mp-b/author
sha: ec52a0d28
tree: f48fa009d94eb31027e15c11b762160c14ac8ddb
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
@@ -137,7 +137,7 @@
         return None
     first = int(match[1])
     last = int(match[2]) if match[2] is not None else first
-    return (path, first, last) if first <= last else None
+    return (path, first, last) if first == last else None
 
 
 def numbered(text: str, first: int = 1) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py:78: in test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
E   assert not True
E    +  where True = ToolResult(text="write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...than the last), a full commit sha or a review comment's URL", error=True, finished=None, checkpoint=None, paused=False).error
E    +    where ToolResult(text="write_notes refused: nothing was written; re-cite these by the numbers read_file shows (or narrow the...than the last), a full commit sha or a review comment's URL", error=True, finished=None, checkpoint=None, paused=False) = _write(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...31/test_the_h
E    +      where {'kind': 'convention', 'subject': 'operations', 'claim': 'divide() raises ZeroDivisionError when b is 0.', 'citations': ['calculator/ops.py:18-19']} = _note('divide() raises ZeroDivisionError when b is 0.', 'calculator/ops.py:18-19')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_harness_takes_a_span_of_the_lines_a_claim_is_about
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `outputs.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py . [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The harness takes a span of the lines a claim is about.
- **Real path.** The real `cited_span`, `CitationRules`, the refresh's `citation_check`, and the harness's `write_notes` over a real checkout in a temporary folder, with the run's end over moto; nothing of the rules mocked.
- **Not a tautology.** The expected spans, refusals and kept citations are the test's literals over its own files, not values computed.
- **Fails on the break.** With the break (a span is no citation (only `path:line` read), as before the fix), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/137 on voc-lead's carry of voc-mp-b's ec51f6ac7 as 7.229.00 (tree a50d2e58, at ec52a0d28), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/137 after voc-lead's landing fix (tree f48fa009, at ec52a0d28): the test file's helper `_cited` now builds its pack through 7.226.00's `_tests_pack` (jscpd's clone), which moved its digest; the steps and every assertion are the same. The Break, Red and Green above are this run's.
