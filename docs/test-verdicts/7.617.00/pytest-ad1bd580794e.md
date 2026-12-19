---
item: 7.617.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_restricted_caller_naming_no_source_is_read_on_the_category_index[categories0-400]
digest: 80da31e672f1a0f4baf80c2c4a4ae38eb8d8af5ec77085cbd6caa79ec647aab1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_restricted_caller_naming_no_source_is_read_on_the_category_index[categories0-400]'
```



## Break

The filters drop the starter's captured category scope.

```diff
diff --git a/voc-datalake/lambda/shared/document_feedback.py b/voc-datalake/lambda/shared/document_feedback.py
--- a/voc-datalake/lambda/shared/document_feedback.py
+++ b/voc-datalake/lambda/shared/document_feedback.py
@@ -25,7 +25,6 @@
         'categories': doc_config.get('feedback_categories') or [],
         'days': validate_days(doc_config.get('days'), default=DOCUMENT_FEEDBACK_DAYS),
         'date_basis': validate_date_basis(doc_config.get('date_basis')),
-        category_access.SCOPE_CONFIG_KEY: doc_config.get(category_access.SCOPE_CONFIG_KEY),
     }
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:265: in test_a_restricted_caller_naming_no_source_is_read_on_the_category_index
E   assert (200, 1) == (400, 1)
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_a_restricted_caller_naming_no_source_is_read_on_the_category_index[categories0-400]
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `document_feedback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

## Reasons

- **Tests the item.** A restricted caller naming no source is read on the category index.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the filters drop the starter's captured category scope), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-d's shared feedback filters, 12-19 19:25) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
