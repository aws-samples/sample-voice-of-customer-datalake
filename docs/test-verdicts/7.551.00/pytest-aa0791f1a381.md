---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers[default-frozen]
digest: d14f25406e0efba081f435142c9a8776814a6704d63319525a4de4dd9d0cb952
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers[default-frozen]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the board seed asks the freeze only in the deployment's scope, so default's workspace is seeded under the freeze

```diff
diff --git a/voc-datalake/lambda/shared/feature_boards_access.py b/voc-datalake/lambda/shared/feature_boards_access.py
--- a/voc-datalake/lambda/shared/feature_boards_access.py
+++ b/voc-datalake/lambda/shared/feature_boards_access.py
@@ -132,7 +132,7 @@
         scope that does not seed (a public board page's: no board, so the visitor sees none), nor while M3's freeze
         holds the scope's writes (M3-2, 7.551.00, ``deployment_freeze.read_may_write``: a GET that writes skips only
         its write; the read answers with no board, and the first read after the freeze seeds)."""
-        if not self.seeds or not deployment_freeze.read_may_write(None if self.workspace is None else self.workspace.ws):
+        if not self.seeds or (self.workspace is None and not deployment_freeze.read_may_write(None)):  # voc-eval break
             return []
         return seed_if_empty(self.table, self._participants(),
                              lambda: len(list_requests(self.table, workspace=self.workspace)),
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py F           [100%]
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py:147: in test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers
E   AssertionError: assert True is False
E    +  where True = <MagicMock name='seed_if_empty' id='278997258009104'>.called
FAILED voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers[default-frozen]
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `feature_boards_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A scope with no board is seeded only where writes go on and the read answers.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the board seed asks the freeze only in the deployment's scope, so default's workspace is seeded under the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
