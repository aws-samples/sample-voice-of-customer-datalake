---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_record_past_the_page_cap_stops_by_name_before_any_token_is_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_record_past_the_page_cap_stops_by_name_before_any_token_is_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The record's page cap is off by one, so a two-page record under a cap of one is read whole and the token walk starts. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
@@ -195,1 +195,1 @@
-        check = _Check(ws, key, *_recorded(store, ws, renew, max_pages))
+        check = _Check(ws, key, *_recorded(store, ws, renew, max_pages + 1))  # voc-eval2 break
```

## Red

```
____ test_a_record_past_the_page_cap_stops_by_name_before_any_token_is_read ____
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:292: in test_a_record_past_the_page_cap_stops_by_name_before_any_token_is_read
    assert (answer, read) == ({'status': 'refused', 'reason': 'page_cap_reached'}, [])
E   AssertionError: assert ({'status': '...['MCPGTOKEN']) == ({'status': '...reached'}, [])
E     
E     At index 1 diff: ['MCPGTOKEN'] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_record_past_the_page_cap_stops_by_name_before_any_token_is_read
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_a_record_past_the_page_cap_stops_by_name_before_any_token_is_read
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the record's page cap is off by one, so a two-page record under a cap of one is read whole and the token walk starts.).
- **real_path**: it drives the product's own code (migration_last_check_tokens.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (answer, read) == ({'status': 'refused', 'reason': 'page_cap_reached'}, [])
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
