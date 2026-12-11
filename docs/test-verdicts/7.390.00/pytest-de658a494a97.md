---
item: 7.390.00
test: voc-datalake/lambda/api/test/test_scrapers_handler.py::TestScraperNamesReservedAsSourceIds::test_a_new_scraper_named_after_an_apps_own_source_is_a_400_naming_the_app[feature_requests]
digest: 7820a3486de879e82d8e3a71918aaf850157fe467b270df3d743404b91045d2e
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

7.338.00's follow-ups, the three it named: one field name for one action on the platform's records, the other record sources reserved, and the scraper with no name whose URL's host took a reserved id.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_scrapers_handler.py::TestScraperNamesReservedAsSourceIds::test_a_new_scraper_named_after_an_apps_own_source_is_a_400_naming_the_app[feature_requests]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

A new scraper may take an app's own source id (`feature_requests`, `feedback_form`) again.

```diff
diff --git a/voc-datalake/lambda/shared/source_profiles.py b/voc-datalake/lambda/shared/source_profiles.py
--- a/voc-datalake/lambda/shared/source_profiles.py
+++ b/voc-datalake/lambda/shared/source_profiles.py
@@ -161,7 +161,7 @@
         return 'whole-file uploads'
     if source_id in RECORD_SOURCE_IDS:
         return "the platform's own records"
-    return APP_RECORD_SOURCES.get(source_id) if scraper else None
+    return None
 
 
 _CACHE_TTL_SECONDS: Final = 300
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py F                  [100%]
voc-datalake/lambda/api/test/test_scrapers_handler.py:214: in test_a_new_scraper_named_after_an_apps_own_source_is_a_400_naming_the_app
E   assert (200, False, True) == (400, True, False)
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_scrapers_handler.py::TestScraperNamesReservedAsSourceIds::test_a_new_scraper_named_after_an_apps_own_source_is_a_400_naming_the_app[feature_requests]
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `source_profiles.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py .                  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py .                  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py .                  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A new scraper named after an apps own source is a 400 naming the app.
- **Real path.** The real code under test (the retention worker's erasures through its handler over moto, the source profiles' save rules, the scrapers API's own routes): nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a new scraper may take an app's own source id (`feature_requests`, `feedback_form`) again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.390.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.390.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.390.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
