---
item: 7.582.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestThePager::test_a_page_at_a_time_ends_with_the_kept_manifest_spread_over_pages
digest: 9453616e19a414638468968996a1488cd4c6bf211842c9e06d5b2f6cc230dd2d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestThePager::test_a_page_at_a_time_ends_with_the_kept_manifest_spread_over_pages
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

a page that deleted anything reports the prefix finished, so every version after the first deleting page stays.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_objects.py b/voc-datalake/lambda/jobs/retention/engineering_objects.py
--- a/voc-datalake/lambda/jobs/retention/engineering_objects.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_objects.py
@@ -100,7 +100,7 @@
                 'Objects': [{'Key': entry['Key'], 'VersionId': entry['VersionId']} for entry in gone], 'Quiet': True})
             if response.get('Errors'):
                 raise RuntimeError(f'{len(response["Errors"])} engineering object versions could not be deleted')
-        more = bool(page.get('IsTruncated'))
+        more = bool(page.get('IsTruncated')) and not gone  # voc-eval break
         resume = dict(after) if after is not None else None
         if more and not gone:
             key, version = page.get('NextKeyMarker'), page.get('NextVersionIdMarker')
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py:321: in test_a_page_at_a_time_ends_with_the_kept_manifest_spread_over_pages
E   assert (False, 2) == (False, 6)
E     
E     At index 1 diff: 2 != 6
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestThePager::test_a_page_at_a_time_ends_with_the_kept_manifest_spread_over_pages
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `engineering_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A page at a time ends with the kept manifest spread over pages.
- **Real path.** The real retention handler's engineering objects walk (lambda/jobs/retention/engineering_objects.py, engineering_actors.py) runs over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a page that deleted anything reports the prefix finished, so every version after the first deleting page stays), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.582.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on bee37161e (as 7.604.00, working), on this same break or its refit.
