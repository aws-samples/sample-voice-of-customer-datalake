---
item: 7.624.00
test: voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py::TestAnItemSetAside::test_is_a_run_warning
digest: e1f1830a2bc9f62784c45423788af1cec020199d424ab19c961444dd704f8ca2
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: d66fc1a34
tree: 25887c961b6240a9060217009c6c052f3427e417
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
========================= 1 failed, 1 warning in 0.26s =========================
```

## Green

After `app_reviews_utils.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/plugins/app_reviews_ios/ingestor/test_handler_mutation.py . [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** Is a run warning.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the app reviews ingestor's hook for an item set aside records nothing, so no run warning names it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.624.00's (voc-mp-d's part 2, set aside; voc-lead's split, 12-21 10:22) at d66fc1a34 with 7.624.00's working tree.
