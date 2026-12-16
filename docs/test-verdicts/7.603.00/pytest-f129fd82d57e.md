---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_link_row_that_is_no_routing_row_is_judged_as_it_is_never_by_its_saved_link
digest: be7054ecdf5bee6274bf87616644f01c026b755b567f3d5eed6da94e2e92b367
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_link_row_that_is_no_routing_row_is_judged_as_it_is_never_by_its_saved_link
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Every row with a saved link is judged by that link, routing row or not. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -163,1 +163,1 @@
-        routed = set(item) == set(routes.LINK_ROUTING_FIELDS) and item.get(routes.ROUTE_WORKSPACE_FIELD) == ws
+        routed = True  # voc-eval2 break
```

## Red

```
_ test_a_link_row_that_is_no_routing_row_is_judged_as_it_is_never_by_its_saved_link _
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:405: in test_a_link_row_that_is_no_routing_row_is_judged_as_it_is_never_by_its_saved_link
    assert (_links(check, links).get('differences') or [{}])[0].get('changed') == 1
E   AssertionError: assert None == 1
E    +  where None = <built-in method get of dict object at 0xfca400552a00>('changed')
E    +    where <built-in method get of dict object at 0xfca400552a00> = {}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_link_row_that_is_no_routing_row_is_judged_as_it_is_never_by_its_saved_link
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_link_row_that_is_no_routing_row_is_judged_as_it_is_never_by_its_saved_link
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 0.90s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (every row with a saved link is judged by that link, routing row or not.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (_links(check, links).get('differences') or [{}])[0].get('changed') == 1 fails: None (ready)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
