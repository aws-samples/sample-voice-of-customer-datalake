---
item: 7.424.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestTheScopes::test_without_the_setting_the_walk_is_defaults_alone
digest: 3f26ba0002be7c80cacfcb827f99b765761ae718ee1c157f1b39091a3a650160
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-l/author
sha: 8df117e84
tree: 54ab55a5497343599c21fa03e3a821c7a916a453
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering agents per workspace, 3g3-c Option A, part 3: the engineering scope's workspace's export carries its engineering rows and lists its objects, an erasure reaches both scopes, and the ha…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestTheScopes::test_without_the_setting_the_walk_is_defaults_alone
```

## Break

In `voc-datalake/lambda/jobs/retention/engineering_lineage.py`, `return tuple(dict.fromkeys((DEFAULT_ENGINEERING_SCOPE, scope)))` became `return (DEFAULT_ENGINEERING_SCOPE, scope)  # voc-eval3 break: default twice without the setting`. In my scratch tree at train 23's frozen sha (05fd5383d, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte. (Refitted at train 57, to the code as 3g3-c slice 2b left it: the same break of the same rule; the line itself is unchanged and is now at line 107; only the comment after it was reworded.)

```diff
--- a/voc-datalake/lambda/jobs/retention/engineering_lineage.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_lineage.py
@@ -107,1 +107,1 @@
-    return tuple(dict.fromkeys((DEFAULT_ENGINEERING_SCOPE, scope)))
+    return (DEFAULT_ENGINEERING_SCOPE, scope)  # voc-eval2 break: default twice without the setting
```

## Red

```
E   AssertionError: assert ('default', 'default') == ('default',)
E     
E     Left contains one more item: 'default'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestTheScopes::test_without_the_setting_the_walk_is_defaults_alone
============================== 1 failed in 0.20s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_engineering_erasure_scopes.py::TestTheScopes::test_without_the_setting_the_walk_is_defaults_alone
============================== 1 passed in 0.16s ===============================
```

```
============================== 1 passed in 0.17s ===============================
```

```
============================== 1 passed in 0.16s ===============================
```

## Reasons

Without the setting the erasure walks `default` alone, byte for byte as before: the plumbing decision's no-flag claim on the erasure side. Red on this break at its own assertion (1 red in the run). Real path: the job's own code (the delete sweep, the export, the retention erasure) over moto's tables and buckets, the engineering scope set by the setting as the deployment would set it; nothing of the rule under test mocked but the one injected table answer the outside-row case needs. Not a tautology: the expected rows, objects and scopes are the test's own fixtures (the scope's id, `default`, another workspace), never values the code computed. Green 3/3 after the restore; no clock or sleep. Plumbing behind ENGINEERING_WORKSPACE (no deployment sets it): pre-judged on voc-mp-l's patch with its CDK cases too (voc-eval3's 18:05 line) and run again here.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d) with voc-mp-j's landing fix staged (tree 605ae714: the retention people-fields policy moved to its own construct, the split CDK tests, person_fields.py's public listing_pk): the entry moved with the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 39's freeze (b00a9ee68, voc-lead's landing fix staged: tree 529f652d): train 39's test changes moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's landing fix (6e6183324 with voc-lead's 11:22 fixes staged, tree efe02c90); replayed once on that tree, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 54ab55a5 at 8df117e84 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.424.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
