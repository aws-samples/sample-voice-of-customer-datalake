---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestCreateProject::test_the_saved_filters_lists_are_checked_and_other_keys_kept
digest: 447009e9e4ed57f27b2bb7c0c692b533689df2a870735d92f339628f11c5a504
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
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
@@ -595,7 +595,7 @@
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
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py:541: in test_the_saved_filters_lists_are_checked_and_other_keys_kept
E   AssertionError: assert {} == {'sources': [...[], 'days': 7}
E     
E     Right contains 3 more items:
E     {'categories': [], 'days': 7, 'sources': ['web']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestCreateProject::test_the_saved_filters_lists_are_checked_and_other_keys_kept
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** The saved filters lists are checked and other keys kept.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('filters' made 'voc-eval' (line 598)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
