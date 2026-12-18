---
item: 7.245.00
test: voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py::test_the_source_platform_is_the_one_the_save_route_answers
digest: 65e6f01189c06a60458fe95e234ad3dd7cd7b397a63c8496d4d133cd4f6c204e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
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
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py:446: in test_the_source_platform_is_the_one_the_save_route_answers
E   AssertionError: assert 'Example Air_Android' == 'Example Air_android'
E     
E     - Example Air_android
E     ?             ^
E     + Example Air_Android
E     ?             ^
FAILED voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py::test_the_source_platform_is_the_one_the_save_route_answers
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `source_platforms.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_android/ingestor/test_app_reviews_android_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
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
- **Judged again** by voc-eval2/1 on tree 87e705c5 at ad1817090 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at ad1817090 as 7.245.00, taken for voc-eval3/1 (voc-eval's 19:13 split, agreed at 19:13, which gave voc-eval2 the moved entries outside voc-eval's items' files): a later carry or train 58's landing fix edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8), for its own evaluator, voc-eval2: train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
