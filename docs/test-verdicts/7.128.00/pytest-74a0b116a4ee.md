---
item: 7.128.00
test: voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
digest: 9862a5c605613524af055f28453f948e124834dad8533a1159ee592358b28685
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

The Product tab's test that a second extract in the same minute is a 429 no longer fails under load. It runs at a
stopped clock inside one UTC minute, instead of the suite's ticking clock, which could carry the two calls across a
minute boundary. The registered test pins the minute's last tenth of a second (:59.9): both calls must still count in
that one minute. No product code changes.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
```

The command was run on a scratch tree: 91bb708de (the commit the change is staged on, a descendant of 431b352de)
plus the staged test file, checked byte-equal with `cmp`. `-c`, `--rootdir` and the node id point into that tree
(`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The per-minute extract limit taken out: its row and its window dropped from the limits. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -716,9 +716,7 @@
     ``EXTRACT_WINDOW``, 7.135.00: the UTC calendar minute let 12:00:59.9 and 12:01:00.1 both pass) and its count of
     ``now``'s UTC day, and the person's of that day, in ``workspace`` (``WS#{ws}#…``; None: the deployment's)."""
     day = f'{now:%Y-%m-%d}'
-    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
-             ONE_PER_WINDOW),
-            ({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
+    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
              PROJECT_EXTRACTS_PER_DAY),
             ({'pk': scoped_pk(workspace, f'PRODUCTX#USER#{subject}#{day}'), 'sk': 'COUNT'}, PERSON_EXTRACTS_PER_DAY))
 
@@ -729,6 +729,6 @@
     message = (f'Too many extracts: at most {ONE_PER_WINDOW} a minute and {PROJECT_EXTRACTS_PER_DAY} a day per '
                f'project, {PERSON_EXTRACTS_PER_DAY} a day per person. Try again later.')
-    windows = (EXTRACT_WINDOW, None, None)
+    windows = (None, None)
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
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
============================== 1 failed in 0.97s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.82s ===============================
```

## Reasons

- **tests_item**: the test asserts what a second extract in the same minute gets: 429 with code `rate_limited`, the
  first one 202, and the lock given back (`lock_id` gone). It does so at a minute's last tenth of a second, with the
  clock stopped, which is the item: the 429 holds whatever the run's timing.
- **real_path**: the real projects handler route and the real limits, counted in moto's DynamoDB tables. The clock
  is the only thing faked (time_machine, stopped), and the clock is the edge.
- **fails_on_break**: without the per-minute counter, the second extract is 202. The test is red at its own
  assertion, `(202, None) != (429, 'rate_limited')`.
- **not_tautology**: 429, `rate_limited` and the instant are the test's literals, never values computed by the code
  under test.
- **stable_3x**: three green runs, 1 passed each. There is no sleep, and the stopped clock (`tick=False`) means no
  wall-clock dependence; this is the release's point.
- **runs_in_gate**: a method of `TestTheExtract`, with the class's `project` fixture and no skip mark, in a `test/`
  folder under the testpaths. The brief resolves it.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.128.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
