---
item: 7.229.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_refresh_checks_a_spans_last_line[past-the-end]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_refresh_checks_a_spans_last_line[past-the-end]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ec52a0d28, the carry's base.

## Break

The refresh checks a span's first line against the file's end, not its last.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/understand.py b/voc-datalake/lambda/engineering/knowledge/understand.py
--- a/voc-datalake/lambda/engineering/knowledge/understand.py
+++ b/voc-datalake/lambda/engineering/knowledge/understand.py
@@ -107,7 +107,7 @@
         span = None if citation.startswith('https://') else cited_span(citation)
         if span is None or span[1] < 1:
             return None
-        path, _, last = span
+        path, last, _ = span
         if path not in sizes:
             return False if _owner(path, packages) == package else None
         if path not in lengths:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py:72: in test_the_refresh_checks_a_spans_last_line
E   AssertionError: assert True is False
E    +  where True = <function citation_check.<locals>.check at 0xe5c85659d2d0>('src/a.py:2-4')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py::test_the_refresh_checks_a_spans_last_line[past-the-end]
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `understand.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_ranged_citations.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The refresh checks a spans last line.
- **Real path.** The real `cited_span`, `CitationRules`, the refresh's `citation_check`, and the harness's `write_notes` over a real checkout in a temporary folder, with the run's end over moto; nothing of the rules mocked.
- **Not a tautology.** The expected spans, refusals and kept citations are the test's literals over its own files, not values computed.
- **Fails on the break.** With the break (the refresh checks a span's first line against the file's end, not its last), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/137 on voc-lead's carry of voc-mp-b's ec51f6ac7 as 7.229.00 (tree a50d2e58, at ec52a0d28), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/137 after voc-lead's landing fix (tree f48fa009, at ec52a0d28): the test file's helper `_cited` now builds its pack through 7.226.00's `_tests_pack` (jscpd's clone), which moved its digest; the steps and every assertion are the same. The Break, Red and Green above are this run's.
