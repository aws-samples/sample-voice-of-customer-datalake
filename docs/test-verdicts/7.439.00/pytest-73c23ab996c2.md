---
item: 7.439.00
test: voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 26's frozen tip (the `tree` above) with its two staged landing-fix files copied in, on Python 3.15.2. The author's tree was not edited. Recorded at 296ec03c9.

## Break

A save carries over any key the row names, a reference's included.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1806,7 +1806,7 @@
     # tokens never drops the company logo — unless the draft carries a reference's logo.
     existing = company_context.get_design_system_row(table, workspace=scope.workspace)
     kept = {attr: existing[attr] for attr in (LOGO_KEY_ATTR, LOGO_PENDING_KEY_ATTR)
-            if company_logo.uploaded_logo_key(existing.get(attr), scope.workspace)}
+            if existing.get(attr)}
     if drafted_logo:
         kept = {LOGO_KEY_ATTR: drafted_logo}
     company_context.put_design_system(table, {
```

## Red

```
_ test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png] _
<scratch>/voc-datalake/lambda/api/test/test_settings_logo_key_shape.py:107: in test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos
    assert settings_handler.LOGO_KEY_ATTR not in item
E   AssertionError: assert 'logo_s3_key' not in {'pk': 'SETTINGS#design_system', 'sk': 'config', 'tokens': {'colors': [], 'typography': []}, 'guidelines': 'Bold.', ...}
E    +  where 'logo_s3_key' = settings_handler.LOGO_KEY_ATTR
FAILED <scratch>/voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
============================== 1 failed in 0.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
============================== 1 passed in 1.03s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.76s ===============================
```

## Reasons

- **Tests the item.** A save carries over no key that is not an uploaded logos.
- **Real path.** The real settings API handler (api/settings_handler.py) and shared/company_logo.py, driven through the route against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a save carries over any key the row names, a reference's included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.439.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 28 (at f8fa1920e) as 7.439.00, taken for voc-eval/248 (the Mac's 13:50 split): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 5f4804ab at 07e3d7e4e (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
