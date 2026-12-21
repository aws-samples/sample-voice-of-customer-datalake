---
item: 7.626.00
test: voc-datalake/lambda/api/test/test_failed_translation_readers.py::test_the_export_writes_it_whole_without_the_key
digest: 187439b2aa54407cc904283b9460dca512157dea6dadc3191e7459605f50ba81
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `entities.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_failed_translation_readers.py .        [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **Tests the item.** The export writes it whole without the key.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the workspace export writes every feedback row with a normalized_text key, empty when the item has none, so an item whose translation failed is not written as it is stored), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.626.00's (voc-mp-d's outlier fix, its readers; voc-lead 12-21 18:58) at 70aceb5cd with 7.626.00's working tree.
