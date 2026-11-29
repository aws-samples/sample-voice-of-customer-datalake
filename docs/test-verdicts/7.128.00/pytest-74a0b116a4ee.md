---
item: 7.128.00
test: voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
digest: c7beb46fe93e292dd4eda0f7047e2b07be7a78c29952e70fb34ea7d68f8ddc90
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 431b352de
tree: 80ad4459327bb19a9fde3b9d9a01a95884af571b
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

The per-minute extract limit taken out (its counter dropped from the limits), in the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -716,9 +716,7 @@
     """The extract limits' counters and their limits in voc-aggregates: the project's of ``now``'s UTC minute and day
     and the person's of its day, in ``workspace`` (``WS#{ws}#…``; None: the deployment's)."""
     day = f'{now:%Y-%m-%d}'
-    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{now:%Y%m%d%H%M}'), 'sk': 'COUNT'},
-             EXTRACTS_PER_MINUTE),
-            ({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
+    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
              PROJECT_EXTRACTS_PER_DAY),
             ({'pk': scoped_pk(workspace, f'PRODUCTX#USER#{subject}#{day}'), 'sk': 'COUNT'}, PERSON_EXTRACTS_PER_DAY))
```

On the earlier staged tree (b4d599d8), the same break crashed with `KeyError: 'code'` on the 202 body, before the
comparison. The author's final tree reads `body.get('code')`, so the break is now red at the assertion itself
(below).

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
_ TestTheExtract.test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds _
<scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py:161: in test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
<scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py:96: in _second_extract_in_the_same_minute_is_a_429
E   AssertionError: assert (202, None) == (429, 'rate_limited')
E     
E     At index 0 diff: 202 != 429
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
============================== 1 failed in 0.83s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged tree's file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
============================== 1 passed in 0.78s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
============================== 1 passed in 0.77s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
============================== 1 passed in 0.75s ===============================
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
