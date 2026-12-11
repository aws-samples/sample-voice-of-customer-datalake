---
item: 7.135.00
test: voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py::TestTheExtract::test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429
digest: 17a590ef21b0dcb92c15abc950bb4d5855667c511237dd9cf9327d53026d809a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

The per-minute limit put back as it was before 7.135.00: counted under the UTC minute's key, with no rolling window. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -716,7 +716,7 @@
     ``EXTRACT_WINDOW``, 7.135.00: the UTC calendar minute let 12:00:59.9 and 12:01:00.1 both pass) and its count of
     ``now``'s UTC day, and the person's of that day, in ``workspace`` (``WS#{ws}#…``; None: the deployment's)."""
     day = f'{now:%Y-%m-%d}'
-    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
+    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{now:%Y%m%d%H%M}'), 'sk': 'COUNT'},
              ONE_PER_WINDOW),
             ({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
              PROJECT_EXTRACTS_PER_DAY),
@@ -731,6 +731,6 @@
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
E   AssertionError: assert (202, None) == (429, 'rate_limited')
E     
E     At index 0 diff: 202 != 429
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py::TestTheExtract::test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429
============================== 1 failed in 0.85s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_extract_rolling_minute.py::TestTheExtract::test_a_second_extract_0_2_seconds_later_across_a_minute_boundary_is_a_429
============================== 1 passed in 0.81s ===============================
```

```
============================== 1 passed in 0.96s ===============================
```

```
============================== 1 passed in 1.26s ===============================
```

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
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.135.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
