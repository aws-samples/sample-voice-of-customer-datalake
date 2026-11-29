---
item: 7.128.00
test: voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
digest: 1545819dd1a12b878a3fc317532a014a84c8b50b90092a04c55746d5b2f0ecd8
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

The per-minute extract limit taken out: its row and its window dropped from the limits.

```diff
diff --git a/voc-datalake/lambda/shared/product_proposals.py b/voc-datalake/lambda/shared/product_proposals.py
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -723,9 +723,7 @@
     ``EXTRACT_WINDOW``, 7.135.00: the UTC calendar minute let 12:00:59.9 and 12:01:00.1 both pass) and its count of
     ``now``'s UTC day, and the person's of that day, in ``workspace`` (``WS#{ws}#…``; None: the deployment's)."""
     day = f'{now:%Y-%m-%d}'
-    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#LAST'), 'sk': 'LAST'},
-             ONE_PER_WINDOW),
-            ({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
+    return (({'pk': scoped_pk(workspace, f'PRODUCTX#PROJECT#{project_id}#{day}'), 'sk': 'COUNT'},
              PROJECT_EXTRACTS_PER_DAY),
             ({'pk': scoped_pk(workspace, f'PRODUCTX#USER#{subject}#{day}'), 'sk': 'COUNT'}, PERSON_EXTRACTS_PER_DAY))
 
@@ -739,7 +737,7 @@
     require_deployment(workspace, PRODUCT_EXTRACT_STORE)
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
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py F           [100%]
voc-datalake/lambda/api/test/test_product_proposal_routes.py:161: in test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
voc-datalake/lambda/api/test/test_product_proposal_routes.py:96: in _second_extract_in_the_same_minute_is_a_429
E   AssertionError: assert (202, None) == (429, 'rate_limited')
E     
E     At index 0 diff: 202 != 429
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheExtract::test_the_429_holds_when_the_first_extract_starts_at_59_9_seconds
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `product_proposals.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py .           [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py .           [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py .           [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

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
- **Judged again** by voc-eval/66 on tree e65c0903 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
