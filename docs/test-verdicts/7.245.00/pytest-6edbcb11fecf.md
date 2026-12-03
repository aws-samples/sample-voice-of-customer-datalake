---
item: 7.245.00
test: voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py::test_the_source_platform_is_the_one_the_save_route_answers
digest: 944742e7070e73de4ea2737bae3e26ffe750ff281fddcd50f635603ede625357
verdict: ACCEPT
evaluator: voc-eval/156
author: voc-mp-e/author
sha: 5e5041841
tree: 63a6030d542aa472548ddee1f062d7fd1d9c4848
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py::test_the_source_platform_is_the_one_the_save_route_answers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 5e5041841, the carry's base.

## Break

The Android suffix is `_android`, not the `_Android` the plugin stores.

```diff
diff --git a/voc-datalake/lambda/shared/source_platforms.py b/voc-datalake/lambda/shared/source_platforms.py
--- a/voc-datalake/lambda/shared/source_platforms.py
+++ b/voc-datalake/lambda/shared/source_platforms.py
@@ -24,7 +24,7 @@
 from shared.web_review_targets import is_web_review_source_id
 
 #: The suffix each app-review plugin puts after the app's name.
-APP_REVIEW_SUFFIXES: Final = {'app_reviews_ios': '_iOS', 'app_reviews_android': '_Android'}
+APP_REVIEW_SUFFIXES: Final = {'app_reviews_ios': '_iOS', 'app_reviews_android': '_android'}
 
 
 def app_source_platform(source: str, app_config: Mapping[str, object]) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py F [100%]
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py:444: in test_the_source_platform_is_the_one_the_save_route_answers
E   AssertionError: assert 'Example Air_Android' == 'Example Air_android'
E     
E     - Example Air_android
E     ?             ^
E     + Example Air_Android
E     ?             ^
FAILED voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py::test_the_source_platform_is_the_one_the_save_route_answers
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `source_platforms.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The source platform is the one the save route answers.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the Android suffix is `_android`, not the `_Android` the plugin stores), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
