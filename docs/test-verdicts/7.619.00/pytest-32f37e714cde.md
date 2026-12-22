---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_a_saved_list_that_is_no_list_of_strings_is_refused_before_the_read
digest: 4931a014ab04946c3e7cfccdf7941c42d4f87b51a7d3bd9c5a922202e0345c38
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_a_saved_list_that_is_no_list_of_strings_is_refused_before_the_read
```



## Break

'{field} must be a list of stri' made 'voc-eval' (line 306).

```diff
diff --git a/voc-datalake/lambda/shared/api.py b/voc-datalake/lambda/shared/api.py
--- a/voc-datalake/lambda/shared/api.py
+++ b/voc-datalake/lambda/shared/api.py
@@ -303,7 +303,7 @@
     if value is None:
         return []
     if not isinstance(value, list):
-        raise ValidationError(f'{field} must be a list of strings, got {type(value).__name__}')
+        raise ValidationError(f'voc-eval')
     if len(value) > MAX_SELECTION_ENTRIES:
         raise ValidationError(f'{field} must hold at most {MAX_SELECTION_ENTRIES} entries')
     if not all(isinstance(entry, str) for entry in value):
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py F       [100%]
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py:757: in test_a_saved_list_that_is_no_list_of_strings_is_refused_before_the_read
E   assert "This project...ers: voc-eval" == "This project...ings, got str"
E     
E     - This project's saved filters: sources must be a list of strings, got str
E     + This project's saved filters: voc-eval
FAILED voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py::TestRunResearch::test_a_saved_list_that_is_no_list_of_strings_is_refused_before_the_read
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_2672_3893.py .       [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

## Reasons

- **Tests the item.** A saved list that is no list of strings is refused before the read.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('{field} must be a list of stri' made 'voc-eval' (line 306)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
