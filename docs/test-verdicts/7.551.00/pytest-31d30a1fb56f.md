---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_the_design_systems_landed_logo_is_shown_and_promoted_only_where_writes_go_on[default-frozen]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_the_design_systems_landed_logo_is_shown_and_promoted_only_where_writes_go_on[default-frozen]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the design system's landed logo asks the freeze only in the deployment's scope, so it is promoted in default's workspace

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1724,7 +1724,7 @@
     current = company_logo.uploaded_logo_key(item.get(LOGO_KEY_ATTR), workspace)
     pending = company_logo.uploaded_logo_key(item.get(LOGO_PENDING_KEY_ATTR), workspace)
     if pending and _uploaded(pending):
-        if not deployment_freeze.read_may_write(None if workspace is None else workspace.ws):
+        if workspace is None and not deployment_freeze.read_may_write(None):  # voc-eval break
             return pending
         try:
             table_view(workspace, table).update_item(
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py F           [100%]
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py:70: in test_the_design_systems_landed_logo_is_shown_and_promoted_only_where_writes_go_on
E   AssertionError: assert True is False
E    +  where True = <MagicMock name='mock.update_item' id='249180543446592'>.called
E    +    where <MagicMock name='mock.update_item' id='249180543446592'> = <MagicMock id='249180543444576'>.update_item
FAILED voc-datalake/lambda/api/test/test_freeze_reads_that_write.py::test_the_design_systems_landed_logo_is_shown_and_promoted_only_where_writes_go_on[default-frozen]
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_reads_that_write.py .           [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The design systems landed logo is shown and promoted only where writes go on.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the design system's landed logo asks the freeze only in the deployment's scope, so it is promoted in default's workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
