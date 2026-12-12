---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers[default-frozen]
digest: 3708887b134c5f978e36871c9059986859827903bc7fc3dd2bc7e43c6c270c0d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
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
@@ -133,7 +133,7 @@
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
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py:152: in test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers
E   AssertionError: assert True is False
E    +  where True = <MagicMock name='seed_if_empty' id='262406054952448'>.called
FAILED voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_a_scope_with_no_board_is_seeded_only_where_writes_go_on_and_the_read_answers[default-frozen]
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `feature_boards_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.44s =========================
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
- **Judged again** by voc-eval2/1 on tree 018f9f96 at 1538fac19 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 55 (at 1538fac19), for its own evaluator, voc-eval2: 7.576.00 (7.575.00's fix) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
