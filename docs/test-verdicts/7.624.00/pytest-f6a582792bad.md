---
item: 7.624.00
test: voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py::TestAnItemSetAside::test_is_a_run_warning
digest: 566b28f8ae05035c584f98c59d375ba3161c0d7e407e2d1791f9febfdea09830
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 24fc181d1
tree: b1fb598e0d0c92e11783e21b446a580cd7d4241f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two importer data-loss fixes: the web reviews ingestor keeps a later page's reviews when a page fails, and no ingestor's watermark moves before the reviews it covers are sent.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py::TestAnItemSetAside::test_is_a_run_warning
```



## Break

The app reviews ingestor's hook for an item set aside records nothing, so no run warning names it.

```diff
diff --git a/voc-datalake/plugins/_shared/app_reviews_utils.py b/voc-datalake/plugins/_shared/app_reviews_utils.py
--- a/voc-datalake/plugins/_shared/app_reviews_utils.py
+++ b/voc-datalake/plugins/_shared/app_reviews_utils.py
@@ -295,7 +295,6 @@
     def report_set_aside(self, line: str) -> None:
         """An item SQS refused as malformed and the base set aside (7.624.00): a run warning, so a later part's
         completed row carries it with every part's."""
-        self.record_run_warning(line)
 
     def new_tally(self, app: AppT) -> StorefrontTally:
         """An empty storefront tally for one collection of *app*."""
```

## Red

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py F [100%]
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py:124: in test_is_a_run_warning
E   AssertionError: assert ([], []) == (['ios_123_r1...: raw/x'], [])
E     
E     At index 0 diff: [] != ['ios_123_r1: set aside, SQS refused it (MessageTooLong); its raw object: raw/x']
E     Use -v to get more diff
FAILED voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py::TestAnItemSetAside::test_is_a_run_warning
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `app_reviews_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

## Reasons

- **Tests the item.** Is a run warning.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the app reviews ingestor's hook for an item set aside records nothing, so no run warning names it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 2, set aside; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at 24fc181d1, tree b1fb598e): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
