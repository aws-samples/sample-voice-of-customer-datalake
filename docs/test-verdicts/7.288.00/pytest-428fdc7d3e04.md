---
item: 7.288.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_the_detail_names_ten_and_how_many_more_within_its_bound
digest: ee1c75ce9317d1018b18491ce49b424a64df12bb832ea10404e3ebbdd4bfc9a2
verdict: ACCEPT
evaluator: voc-eval/210
author: voc-mp-b/author
sha: d3b11c956
tree: fee474669d6476e4d0d39284e88cee2881c93a73
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Mac's bug B (its b- check of 7.279.00), fixed: a mapper's finish is refused while its last write_notes' notes were refused and none were written since (a refusal no retry fixes never holds it); one leading `/` on a cited path is read as the checkout's when the rest is a file the checkout holds (two, or an absolute path it does not hold, refused as before); a fanned-out package no mapper wrote notes for is named on the run's page beside its approval, only while the run still waits at that step, at most ten and how many more, once, within its bound, never over a detail written meanwhile.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_the_detail_names_ten_and_how_many_more_within_its_bound
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at d3b11c956, the carry's base.

## Break

Every undrafted package is named, not ten and how many more.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -431,7 +431,7 @@
     """The run's reason at a person (``before``) with the packages no mapper wrote notes for named after it, at most
     ``MAX_UNDRAFTED_NAMED`` (and how many more), within ``MAX_DETAIL``: ``before`` is shortened (with an ellipsis) so
     the sentence stays whole; ``before`` as it is when it names them already (a draft handed on twice)."""
-    named = ', '.join(unmapped[:MAX_UNDRAFTED_NAMED])
+    named = ', '.join(unmapped)
     more = len(unmapped) - MAX_UNDRAFTED_NAMED
     said = (f'Not drafted: {named}{f" and {more} more" if more > 0 else ""}: no mapper of this run wrote notes for '
             f'{"it" if len(unmapped) == 1 else "them"}, so {"its" if len(unmapped) == 1 else "their"} knowledge '
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py:160: in test_the_detail_names_ten_and_how_many_more_within_its_bound
E   AssertionError: assert 'packages/p9 and 2 more' in 'Waiting for your approval. Not drafted: packages/p0, packages/p1, packages/p2, packages/p3, packages/p4, packages/p5,... run wrote notes for them, so their knowledge pack stays as it was. Approve what was drafted, or run Understand again.'
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py::test_the_detail_names_ten_and_how_many_more_within_its_bound
========================= 1 failed, 1 warning in 0.24s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_refused_notes.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The detail names ten and how many more within its bound.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tools.py` finish) over the suite's checkout, and the run's end (`runtime/understand_end.py`) over moto's runs table; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, citations and page details are the test's literals, not values computed.
- **Fails on the break.** With the break (every undrafted package is named, not ten and how many more), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/210 on voc-lead's carry of voc-mp-b's db6b9d868 as 7.288.00 (tree fee47466, at d3b11c956), the first record of this test: the Break, Red and Green above are this run's.
