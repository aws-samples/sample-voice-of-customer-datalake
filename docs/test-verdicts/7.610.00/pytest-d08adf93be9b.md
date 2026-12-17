---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migration_counters.py::test_no_aggregator_found_refuses_by_that_name_before_any_client_is_asked
digest: 262f888fdb56c81edc9a9f7047767e32c37ca4496b42bac5ddc0e9082cda6f35
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_counters.py::test_no_aggregator_found_refuses_by_that_name_before_any_client_is_asked
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the old name In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_counters.py
+++ b/voc-datalake/scripts/workspaces/migration_counters.py
@@ -254,1 +254,1 @@
-            return {'status': REFUSED, 'reason': AGGREGATOR_NOT_FOUND}
+            return {'status': REFUSED, 'reason': ITERATOR_AGE_UNREAD}
```

## Red

```
___ test_no_aggregator_found_refuses_by_that_name_before_any_client_is_asked ___
<scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py:248: in test_no_aggregator_found_refuses_by_that_name_before_any_client_is_asked
    assert (step(_Held(), WS), aws.clients) == ({'status': 'refused', 'reason': 'aggregator_not_found'}, [])
E   AssertionError: assert ({'status': '..._unread'}, []) == ({'status': '...t_found'}, [])
E     
E     At index 0 diff: {'status': 'refused', 'reason': 'iterator_age_unread'} != {'status': 'refused', 'reason': 'aggregator_not_found'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_no_aggregator_found_refuses_by_that_name_before_any_client_is_asked
============================== 1 failed in 1.67s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_counters.py::test_no_aggregator_found_refuses_by_that_name_before_any_client_is_asked
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.56s ===============================
```

```
============================== 1 passed in 1.57s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the old name).
- **real_path**: it drives the product's own code (migration_counters.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ({'status': '..._unread'}, []) == ({'status': '...t_found'}, []))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
