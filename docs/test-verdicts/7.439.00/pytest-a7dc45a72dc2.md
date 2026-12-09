---
item: 7.439.00
test: voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
digest: 48181fec62fc152f61ccaa6fca93953be3cd1aebc64fe8ef543ef52d124b8685
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 07e3d7e4e
tree: 5f4804ab825faa83421cbbd97a6b4482f40a01e1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context: the settings API takes a company-logo key by the prototype reader's rule, so the two agree on every key a design-system row may hold (the item 3h-S7 left: voc-mp-g's "the settings AP…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 26's frozen tip (the `tree` above) with its two staged landing-fix files copied in, on Python 3.15.2. The author's tree was not edited. Recorded at 296ec03c9.

## Break

GET promotes whatever key the row names as pending, a reference's included.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1717,7 +1717,7 @@
         return None
     item = company_context.get_design_system_row(table, workspace=workspace)
     current = company_logo.uploaded_logo_key(item.get(LOGO_KEY_ATTR), workspace)
-    pending = company_logo.uploaded_logo_key(item.get(LOGO_PENDING_KEY_ATTR), workspace)
+    pending = item.get(LOGO_PENDING_KEY_ATTR)  # voc-eval break
     if pending and _uploaded(pending):
         try:
             table_view(workspace, table).update_item(
```

## Red

```
_ test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png] _
<scratch>/voc-datalake/lambda/api/test/test_settings_logo_key_shape.py:93: in test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos
    assert 'logo_url' not in body
E   AssertionError: assert 'logo_url' not in {'tokens': {'colors': [], 'typography': []}, 'guidelines': 'Calm.', 'components': [], 'references': [], ...}
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

## Reasons

- **Tests the item.** Get promotes no pending key that is not an uploaded logos.
- **Real path.** The real settings API handler (api/settings_handler.py) and shared/company_logo.py, driven through the route against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (gET promotes whatever key the row names as pending, a reference's included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.439.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.439.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 5f4804ab at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
