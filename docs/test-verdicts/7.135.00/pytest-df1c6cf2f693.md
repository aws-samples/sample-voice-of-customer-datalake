---
item: 7.135.00
test: voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py::TestTheExtract::test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429
digest: 49bbda23c244235b4e3b64e1b1c2853610b2f32b130cdc04bfdddf7dd1c00a8e
verdict: ACCEPT
evaluator: voc-eval/66
author: voc-mp-b/author
sha: 38d1567e9
tree: e65c0903918b743ff05d1e294aecaf230451adb0
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The product extract's "at most 1 a minute" per project is now a rolling 60 seconds, not the UTC calendar minute.
Before, an extract at 12:00:59.9 and another at 12:01:00.1 were counted in two different minute keys, and both
passed. Now the second is a 429 with the same words, and nothing is started. Extracts 60 s or more apart still pass,
and the daily caps are unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py::TestTheExtract::test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429
```

A re-evaluation after the carry. This release was accepted as 7.137.00 on 74efdaecb and carried onto fc9db36c6 as
7.135.00. The test's digest moved: its docstring names 7.135.00, and it imports `shared/aws.py`, which FP1 changed
on the line. The command was run on a scratch tree at fc9db36c6 plus the carried staged lambda files
(`shared/aws.py`, `shared/product_proposals.py`, the test file, `api/test/test_product_routes_workspace.py`,
`jobs/workspace_delete/test/families.py`, `shared/test/test_product_proposals.py`), each checked byte-equal with
`cmp`. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The per-minute limit put back as it was before 7.135.00: counted under the UTC minute's key, with no rolling window.

```diff
diff --git a/voc-datalake/lambda/shared/product_proposals.py b/voc-datalake/lambda/shared/product_proposals.py
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -723,7 +723,7 @@
     ``EXTRACT_WINDOW``, 7.135.00: the UTC calendar minute let 12:00:59.9 and 12:01:00.1 both pass) and its count of
     ``now``'s UTC day, and the person's of that day, in ``workspace`` (``WS#{ws}#…``; None: the deployment's)."""
     day = f'{now:%Y-%m-%d}'
-    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
+    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{now:%Y%m%d%H%M}'), 'sk': 'COUNT'},
              ONE_PER_WINDOW),
             ({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
              PROJECT_EXTRACTS_PER_DAY),
@@ -739,7 +739,7 @@
     require_deployment(workspace, PRODUCT_EXTRACT_STORE)
     message = (f'Too many extracts: at most {ONE_PER_WINDOW} a minute and {PROJECT_EXTRACTS_PER_DAY} a day per '
                f'project, {PERSON_EXTRACTS_PER_DAY} a day per person. Try again later.')
-    windows = (EXTRACT_WINDOW, None, None)
+    windows = (None, None, None)
     count_once(aggregates, [Counter(key, limit, 'rate_limited', message, window)
                             for (key, limit), window in zip(
                                 extract_counter_keys(project_id, subject, now, workspace=workspace), windows,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py F    [100%]
voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py:45: in test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429
E   AssertionError: assert (202, None) == (429, 'rate_limited')
E     
E     At index 0 diff: 202 != 429
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py::TestTheExtract::test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `product_proposals.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py .    [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py .    [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py .    [100%]
========================= 1 passed, 1 warning in 1.12s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the test asserts what the editor gets for a second extract 0.2 s later across a minute boundary:
  - a 429 with code `rate_limited`;
  - the exact refusal message;
  - no job started;
  - the lock given back.

  The first extract is a 202. That is the release's promise.
- **real_path**: the real projects route and the real `count_once` conditional updates run, on moto's DynamoDB
  tables. The clock is the only fake (time_machine, stopped, then moved by hand), and the clock is the edge.
- **fails_on_break**: with the pre-release calendar-minute counter, the second extract is 202. The test is red at
  its own assertion.
- **not_tautology**: the status, code, message and instants are the test's literals.
- **stable_3x**: three green runs, 1 passed each, with no sleep.
- **runs_in_gate**: a method of `TestTheExtract` in `api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval/66 on tree e65c0903 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
