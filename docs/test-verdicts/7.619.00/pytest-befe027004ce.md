---
item: 7.619.00
test: voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestFeedbackFiltersFromBody::test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused[sources-web-sources must be a list of strings, got str]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestFeedbackFiltersFromBody::test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused[sources-web-sources must be a list of strings, got str]'
```



## Break

A research or persona request's sources are dropped before they are checked.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -963,6 +963,7 @@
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
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py:319: in test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused
E   Failed: DID NOT RAISE ValidationError
FAILED voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py::TestFeedbackFiltersFromBody::test_a_list_that_is_no_list_of_strings_within_the_caps_is_refused[sources-web-sources must be a list of strings, got str]
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_projects_mutation_1_1265.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

## Reasons

- **Tests the item.** A list that is no list of strings within the caps is refused.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a research or persona request's sources are dropped before they are checked), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.619.00's (voc-mp-d's two hand-overs, 12-20 05:34 and 06:26) at d127bfa7c with 7.619.00's tree.
