---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestFeedbackFiltersFromBody::test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused[sources-web-sources must be a list of strings, got str]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestFeedbackFiltersFromBody::test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused[sources-web-sources must be a list of strings, got str]'
```



## Break

A research or persona request's sources are dropped before they are checked.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -964,6 +964,7 @@
     ``sources``/``categories``/``sentiments`` default to "all" (empty lists) and
     ``days`` is validated with ``FEEDBACK_REQUEST_DAYS`` (30) as its default. Routes add their own extra fields.
     """
+    body = {**body, 'sources': None}  # voc-eval break
     return {
         # Each a list of strings within the caps, absent or null all, else a 400 (validate_string_list, 7.619.00).
         **{field: validate_string_list(body.get(field), field) for field in SELECTION_FIELDS},
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py F          [100%]
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py:322: in test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused
E   Failed: DID NOT RAISE ValidationError
FAILED voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestFeedbackFiltersFromBody::test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused[sources-web-sources must be a list of strings, got str]
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

## Reasons

- **Tests the item.** A list that is no list of strings within the caps is refused.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a research or persona request's sources are dropped before they are checked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.620.00 (at f4e0c9ce3, tree b8f070d4): train 7.620.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.627.00 (at 30e8fe5f7, tree fd23de09): train 7.627.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
