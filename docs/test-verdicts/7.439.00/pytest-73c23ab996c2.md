---
item: 7.439.00
test: voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 26's frozen tip (the `tree` above) with its two staged landing-fix files copied in, on Python 3.15.2. The author's tree was not edited. Recorded at 296ec03c9.

## Break

A save carries over any key the row names, a reference's included.

```diff
diff --git a/voc-datalake/lambda/api/settings_handler.py b/voc-datalake/lambda/api/settings_handler.py
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -1810,7 +1810,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py F           [100%]
voc-datalake/lambda/api/test/test_settings_logo_key_shape.py:107: in test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos
E   AssertionError: assert 'logo_s3_key' not in {'pk': 'SETTINGS#design_system', 'sk': 'config', 'tokens': {'colors': [], 'typography': []}, 'guidelines': 'Bold.', ...}
E    +  where 'logo_s3_key' = settings_handler.LOGO_KEY_ATTR
FAILED voc-datalake/lambda/api/test/test_settings_logo_key_shape.py::test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos[logo_preview_ref_0000000000a1.png]
========================= 1 failed, 1 warning in 0.79s =========================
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
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A save carries over no key that is not an uploaded logos.
- **Real path.** The real settings API handler (api/settings_handler.py) and shared/company_logo.py, driven through the route against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a save carries over any key the row names, a reference's included), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 26 as 7.439.00 (at 296ec03c9, tree 61b26226), the first record of this test. The Break, Red and Green above are this run's.
