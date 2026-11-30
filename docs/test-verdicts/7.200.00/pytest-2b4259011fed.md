---
item: 7.200.00
test: voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_project_skipped_as_live_is_not_counted_as_removed
digest: 005a6775c318402f4539f493c1a68b77752abac29ed951adb516a530fc3e0274
verdict: ACCEPT
evaluator: voc-eval/105
author: voc-mp-d/author
sha: b77f0f3fa
tree: b92f7446ab756d98fc3594dc8d40c9a92cda6a9f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete takes its documents' comment threads with it (TENETS.md D5, the owner's answer): after its review links, each series the project's documents name or the deployment's series registry lists is recorded once (`AUDIT#delete` kind `comment_series`, its ids and `threads_deleted`, no content), its comment partition deleted, then its registry row last. A deployment thread is put only in a transaction that checks the project has no delete begun, so no thread outlives its registry row (a conflict is tried again, up to 3 times). A one-off script sweeps what projects deleted before left: dry run by default, `--apply` in the delete's order, a project with no META fenced first and only with `--include-missing-meta`, every removal recorded once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_project_skipped_as_live_is_not_counted_as_removed
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b77f0f3fa, the carry's base.

## Break

A skipped project is counted as removed.

```diff
diff --git a/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py b/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
--- a/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
+++ b/voc-datalake/scripts/projects/sweep_deleted_project_reviews.py
@@ -217,7 +217,7 @@
     lines = [f'{p.project_id}: {len(p.links)} link(s) ({p.live_link_rows} link row(s) still there), '
              f'{len(p.threads)} series, {sum(p.threads.values())} thread(s)'
              f'{" (no META: only with --include-missing-meta)" if p.meta_missing else ""}' for p in leftovers]
-    swept = [p for p in leftovers if (include_missing_meta or not p.meta_missing) and not p.skipped]
+    swept = [p for p in leftovers if (include_missing_meta or not p.meta_missing) ]
     lines.append(f'{len(swept)} deleted project(s); {verb} {sum(len(p.links) for p in swept)} link(s) and '
                  f'{sum(sum(p.threads.values()) for p in swept)} thread(s) in {sum(len(p.threads) for p in swept)} '
                  'series')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py F [100%]
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py:152: in test_a_project_skipped_as_live_is_not_counted_as_removed
E   AssertionError: assert ['1 project(s...issing-meta)'] == ['1 deleted p... read (live)']
E     
E     At index 0 diff: '1 project(s) skipped: their META appeared since the read (live)' != '1 deleted project(s); removed 1 link(s) and 2 thread(s) in 1 series'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py::test_a_project_skipped_as_live_is_not_counted_as_removed
========================= 1 failed, 1 warning in 0.62s =========================
```

## Green

After `sweep_deleted_project_reviews.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_sweep_deleted_project_reviews_script.py . [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A project skipped as live (its META appeared) is not counted as removed.
- **Real path.** The real sweep script, loaded from its path, over a moto voc-projects table, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With it counted, the totals say 2 projects (line 152).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/105 on voc-lead's carry of 7.189.00 as 7.202.00 (tree b92f7446, at b77f0f3fa; its shared one-off command line moved this test's digest): the same behaviour break; the Break, Red and Green above are this run's.
