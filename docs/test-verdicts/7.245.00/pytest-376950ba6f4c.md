---
item: 7.245.00
test: voc-datalake/lambda/api/test/test_app_configs.py::TestSaveAppConfig::test_a_blank_app_name_is_a_400[app_reviews_ios]
digest: f4e93681cc04f66fae22f8ef3bf57b5ae2bd70a2372a27dcccf637c5815c3583
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A plan's create_app_connector step can output source_platform, the source the connector's reviews are stored under: the save route answers it (the app's name and platform, or a web target's minted source_id), computed as the ingest model stores it (control characters stripped before the name is normalised); a name no review could be stored under, or a blank one, is refused; the plan takes it from a connector save's answer only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_app_configs.py::TestSaveAppConfig::test_a_blank_app_name_is_a_400[app_reviews_ios]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5e5041841, the carry's base.

## Break

A blank (whitespace) app name is saved.

```diff
diff --git a/voc-datalake/lambda/api/integrations_handler.py b/voc-datalake/lambda/api/integrations_handler.py
--- a/voc-datalake/lambda/api/integrations_handler.py
+++ b/voc-datalake/lambda/api/integrations_handler.py
@@ -884,7 +884,7 @@
         app_config['id'] = str(uuid.uuid4())[:8]
     name = app_config.get('app_name')
     # A name of spaces too: an app-review plugin strips it, so its reviews would import as plain `_iOS` / `_Android`.
-    if not name or (isinstance(name, str) and not name.strip()):
+    if not name:
         raise ValidationError('app_name is required')
     _check_app_review_name(source, app_config)
     app_config = _validated_app_config(source, app_config)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_app_configs.py F                       [100%]
voc-datalake/lambda/api/test/test_app_configs.py:122: in test_a_blank_app_name_is_a_400
E   assert 'app_name is required' in '{"success": false, "error": "Reviews cannot be imported under that app_name: use visible text with no \\"#\\", at most 252 characters once normalised."}'
E    +  where '{"success": false, "error": "Reviews cannot be imported under that app_name: use visible text with no \\"#\\", at most 252 characters once normalised."}' = <function dumps at 0xfdd3dc4150c0>({'success': False, 'error': 'Reviews cannot be imported under that app_name: use visible text with no "#", at most 252 characters once normalised.'})
E    +    where <function dumps at 0xfdd3dc4150c0> = json.dumps
FAILED voc-datalake/lambda/api/test/test_app_configs.py::TestSaveAppConfig::test_a_blank_app_name_is_a_400[app_reviews_ios]
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `integrations_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_app_configs.py .                       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_app_configs.py .                       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_app_configs.py .                       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A blank app name is a 400.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a blank (whitespace) app name is saved), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.245.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
