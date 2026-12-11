---
item: 7.348.00
test: voc-datalake/lambda/shared/test/test_radar_brand_list.py::TestAWorkspacesListAtASave::test_the_save_reads_the_list_consistently_and_matches_by_key
digest: 0b528090b65580706cacc39a9f4f902f97e28cf71e0307854b99949760188eb7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

Radar's brand claims in a workspace, R3b, the last slice, after 7.339.00 (R3a): what 7.339.00's records review and its own reviews left, and the source profiles' and the walk's tidy-up.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_radar_brand_list.py::TestAWorkspacesListAtASave::test_the_save_reads_the_list_consistently_and_matches_by_key
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 5's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 9b4c9ecb6, train 5's frozen tip.

## Break

A Radar brand list is read eventually consistent again, so a brand added a moment ago can be refused.

```diff
diff --git a/voc-datalake/lambda/shared/radar_brands.py b/voc-datalake/lambda/shared/radar_brands.py
--- a/voc-datalake/lambda/shared/radar_brands.py
+++ b/voc-datalake/lambda/shared/radar_brands.py
@@ -244,7 +244,7 @@
     when none is saved); ValueError when the stored row is malformed. Read strongly consistent, so a brand added a
     moment ago is seen by a source's save and by the processor's fresh re-read alike (its readers cache or read it
     once per run, so the half read unit more is small)."""
-    item = get_scoped_item(table, radar_settings_key('brands', workspace=workspace), workspace, ConsistentRead=True)
+    item = get_scoped_item(table, radar_settings_key('brands', workspace=workspace), workspace, ConsistentRead=False)
     if not item:
         return []
     return validate_brand_list({'brands': item.get('brands', [])})
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_radar_brand_list.py F               [100%]
voc-datalake/lambda/shared/test/test_radar_brand_list.py:162: in test_the_save_reads_the_list_consistently_and_matches_by_key
E   assert False is True
FAILED voc-datalake/lambda/shared/test/test_radar_brand_list.py::TestAWorkspacesListAtASave::test_the_save_reads_the_list_consistently_and_matches_by_key
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `radar_brands.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_radar_brand_list.py .               [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_radar_brand_list.py .               [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_radar_brand_list.py .               [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The save reads the list consistently and matches by key.
- **Real path.** The real routes (`api/radar_handler.py`, the workspace layer) and `shared/radar_brands.py` over a moto voc-radar and voc-aggregates; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers and keys are the test's literals, not values computed by the code under test.
- **Fails on the break.** With the break (a Radar brand list is read eventually consistent again, so a brand added a moment ago can be refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/234 on voc-lead's train 5 as 7.348.00 (at 9b4c9ecb6, tree f9d22273), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.348.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
