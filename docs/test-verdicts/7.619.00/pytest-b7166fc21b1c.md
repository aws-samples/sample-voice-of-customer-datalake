---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestCreateProject::test_the_saved_filters_lists_are_checked_and_other_keys_kept
digest: df173aff56e5f4dd7b2cc93f76cc59bb217d07bdb73e4ba696884ba4c4aa32ff
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 30e8fe5f7
tree: fd23de09fae26c5de7f37d2dd441d35c627b713e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestCreateProject::test_the_saved_filters_lists_are_checked_and_other_keys_kept
```



## Break

'filters' made 'voc-eval' (line 598).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -596,7 +596,7 @@
         body.get('visibility', project_access.DEFAULT_NEW_PROJECT_VISIBILITY)
     )
     purpose = _validated_purpose(body.get('purpose', ''))
-    saved_filters = validated_project_filters(body.get('filters'))
+    saved_filters = validated_project_filters(body.get('voc-eval'))
 
     now_dt = datetime.now(UTC)
     now = now_dt.isoformat()
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py F          [100%]
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py:544: in test_the_saved_filters_lists_are_checked_and_other_keys_kept
E   AssertionError: assert {} == {'sources': [...[], 'days': 7}
E     
E     Right contains 3 more items:
E     {'categories': [], 'days': 7, 'sources': ['web']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestCreateProject::test_the_saved_filters_lists_are_checked_and_other_keys_kept
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

## Reasons

- **Tests the item.** The saved filters lists are checked and other keys kept.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('filters' made 'voc-eval' (line 598)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
