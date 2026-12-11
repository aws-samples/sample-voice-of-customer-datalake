---
item: 7.245.00
test: voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py::test_the_source_platform_is_the_one_the_save_route_answers
digest: 80bd490edd40f5e467cb8bc1e61c730622de1cfde62a95f79afa5da2955df698
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

The recorded break replayed on this tree; the test red at its own assertion:

```
__________ test_the_source_platform_is_the_one_the_save_route_answers __________
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py:444: in test_the_source_platform_is_the_one_the_save_route_answers
    assert stored_key(item["source_platform_override"]) == app_source_platform("app_reviews_android", app_config)
E   AssertionError: assert 'Example Air_Android' == 'Example Air_android'
E     
E     - Example Air_android
E     ?             ^
E     + Example Air_Android
E     ?             ^
=========================== short test summary info ============================
FAILED voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py::test_the_source_platform_is_the_one_the_save_route_answers
============================== 1 failed in 0.29s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]

============================== 1 passed in 0.23s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]

============================== 1 passed in 0.23s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]

============================== 1 passed in 0.23s ===============================
```

## Reasons

- **Tests the item.** The source platform is the one the save route answers.
- **Real path.** The real helpers (`shared.source_platforms`, `shared.ingest_schemas`), the integrations handler's save route over its moto world, and each plugin's real stored key; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, answers and refusals are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the Android suffix is `_android`, not the `_Android` the plugin stores), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/156 on voc-lead's carry of voc-mp-e's 93406b2af as 7.245.00 (tree 63a6030d, at 5e5041841), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 11's frozen 1454d1a9e (its carries edited this test's file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 16's frozen sha (43aa2230c): the entry moved with the S7 stack's and the landing fixes' edits to its test file or the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
