---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_tokens_route_not_done_stops_by_name[no-closing-record]
digest: d9bd4bd27bd4fe038de0174cf8f417bb49fae28fb0b36afabdf2760097fbdfc9
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_tokens_route_not_done_stops_by_name[no-closing-record]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A missing closing record no longer stops the check, so a route with no closing record is treated as done. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
@@ -193,1 +193,1 @@
-        if closing is None or closing.get('done') is not True:
+        if closing is not None and closing.get('done') is not True:  # voc-eval2 break
```

## Red

```
________ test_a_tokens_route_not_done_stops_by_name[no-closing-record] _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:206: in test_a_tokens_route_not_done_stops_by_name
    assert _checked(check, world) == {'status': 'refused', 'reason': 'tokens_route_not_done'}
E   AssertionError: assert {'status': 'r..._checked': 3}} == {'status': 'r...ute_not_done'}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'tokens_checked': 3}}
E     Right contains 1 more item:
E     {'reason': 'tokens_route_not_done'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_tokens_route_not_done_stops_by_name[no-closing-record]
============================== 1 failed in 1.19s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_tokens_route_not_done_stops_by_name[no-closing-record]
============================== 1 passed in 1.14s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a missing closing record no longer stops the check, so a route with no closing record is treated as done.).
- **real_path**: it drives the product's own code (migration_last_check_tokens.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _checked(check, world) == {'status': 'refused', 'reason': 'tokens_route_not_done'}
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
