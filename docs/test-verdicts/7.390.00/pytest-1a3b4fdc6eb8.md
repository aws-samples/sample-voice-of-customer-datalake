---
item: 7.390.00
test: voc-datalake/lambda/api/test/test_scrapers_handler.py::TestScraperNamesReservedAsSourceIds::test_a_new_scraper_with_no_name_whose_host_is_a_reserved_id_is_a_400_that_says_to_name_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_scrapers_handler.py::TestScraperNamesReservedAsSourceIds::test_a_new_scraper_with_no_name_whose_host_is_a_reserved_id_is_a_400_that_says_to_name_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

A scraper with no name is judged by nothing, not by the host its items take.

```diff
diff --git a/voc-datalake/lambda/shared/scraper_limits.py b/voc-datalake/lambda/shared/scraper_limits.py
--- a/voc-datalake/lambda/shared/scraper_limits.py
+++ b/voc-datalake/lambda/shared/scraper_limits.py
@@ -69,7 +69,7 @@
         name = config.get('name')
         raw = [name] if isinstance(name, str) else []
     else:
-        raw = _url_hosts(config)
+        raw = []
     return [source for source in map(_stored, raw) if source is not None]
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py F                  [100%]
voc-datalake/lambda/api/test/test_scrapers_handler.py:228: in test_a_new_scraper_with_no_name_whose_host_is_a_reserved_id_is_a_400_that_says_to_name_it
E   assert (200, False, True) == (400, True, False)
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_scrapers_handler.py::TestScraperNamesReservedAsSourceIds::test_a_new_scraper_with_no_name_whose_host_is_a_reserved_id_is_a_400_that_says_to_name_it
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `scraper_limits.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py .                  [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py .                  [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_scrapers_handler.py .                  [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A new scraper with no name whose host is a reserved id is a 400 that says to name it.
- **Real path.** The real code under test (the retention worker's erasures through its handler over moto, the source profiles' save rules, the scrapers API's own routes): nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (a scraper with no name is judged by nothing, not by the host its items take), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.390.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.390.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.390.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
