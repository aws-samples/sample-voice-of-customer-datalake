---
item: 7.626.00
test: voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_the_export_writes_it_whole_without_the_key
digest: ff16a530d971aba25657d5fd93677a3c3de2babc37044caf8cbbf0e70cd2765f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4adc07031
tree: 63fc24b3ccda345f543cbdb534ab3fe29ec0c7f4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The importers run within their time: an app store collection stops before its part's time limit without moving its watermarks past what it read, and a webscraper that runs out of time resumes where i…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_the_export_writes_it_whole_without_the_key
```



## Break

The workspace export writes every feedback row with a normalized_text key, empty when the item has none, so an item whose translation failed is not written as it is stored.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_export/entities.py b/voc-datalake/lambda/jobs/workspace_export/entities.py
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -553,7 +553,7 @@
         day, last_day = str(cursor['day']), str(cursor['last'])
         page = self._feedback.query('gsi1pk', date_pk(self.scope, day), IndexName=FEEDBACK_BY_DATE_INDEX,
                                     Limit=PAGE_LIMIT, **start(cursor.get('start')))
-        rows = [Row(item, {'day': day, 'last': last_day, 'start': key(item, FEEDBACK_BY_DATE_POSITION)})
+        rows = [Row(item | {'normalized_text': item.get('normalized_text')}, {'day': day, 'last': last_day, 'start': key(item, FEEDBACK_BY_DATE_POSITION)})
                 for item in items(page)]
         following = last_key(page)
         if following is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py F        [100%]
voc-datalake/lambda/api/test/test_failed_translation_readers.py:30: in test_the_export_writes_it_whole_without_the_key
E   AssertionError: assert ({'pk': 'FEED...', ...}, True) == ({'pk': 'FEED..., ...}, False)
E     
E     At index 0 diff: {'pk': 'FEEDBACK#1', 'sk': 'x', 'original_text': 'Lieferung kam zu spät', 'original_language': 'de', 'title': 'Paket', 'problem_summary': 'late parcel', 'gsi1pk': 'x', 'gsi1sk': 'x', 'normalized_text': None} != {'pk': 'FEEDBACK#1', 'sk': 'x', 'original_text': 'Lieferung kam zu spät', 'original_language': 'de', 'title': 'Paket', 'problem_summary': 'late parcel', 'gsi1pk': 'x'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_the_export_writes_it_whole_without_the_key
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `entities.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** The export writes it whole without the key.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the workspace export writes every feedback row with a normalized_text key, empty when the item has none, so an item whose translation failed is not written as it is stored), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's outlier fix, its readers; voc-lead 12-21 18:58) at 70aceb5cd with 7.626.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 4adc07031, tree 63fc24b3): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 4adc07031, tree 63fc24b3): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
