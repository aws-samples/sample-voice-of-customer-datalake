---
item: 7.439.00
test: voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
digest: e3c4b81e326ceba613225aededcac8dfcc45c3cc75560b6937a70d88bb904f2f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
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
@@ -1721,7 +1721,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py F           [100%]
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py:93: in test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos
E   AssertionError: assert 'logo_url' not in {'tokens': {'colors': [], 'typography': []}, 'guidelines': 'Calm.', 'components': [], 'references': [], ...}
FAILED voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `settings_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py .           [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Get promotes no pending key that is not an uploaded logos.
- **Real path.** The real settings API handler (api/settings_handler.py) and shared/company_logo.py, driven through the route against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (gET promotes whatever key the row names as pending, a reference's included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.439.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.
