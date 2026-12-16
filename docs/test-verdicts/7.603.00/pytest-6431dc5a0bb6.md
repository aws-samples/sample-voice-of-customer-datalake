---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_route_stamps_and_lists_only_a_token_naming_no_workspace
digest: ad6a7737d33179eb1ff73123d6a8d3881bc7691db354ed6c96d87c9c0984ab54
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_route_stamps_and_lists_only_a_token_naming_no_workspace
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Every token row naming any workspace is counted 'already', so another workspace's token is no longer counted 'elsewhere'. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -496,1 +496,1 @@
-            counts['already' if named else 'elsewhere'] += 1
+            counts['already'] += 1  # voc-eval2 break
```

## Red

```
_______ test_the_route_stamps_and_lists_only_a_token_naming_no_workspace _______
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py:91: in test_the_route_stamps_and_lists_only_a_token_naming_no_workspace
    assert {name: answer.get(name) for name in ('status', 'read', 'routed', 'already', 'elsewhere')} == {
E   AssertionError: assert {'status': 'r...eady': 2, ...} == {'status': 'r...eady': 1, ...}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'elsewhere': 0} != {'elsewhere': 1}
E     {'already': 2} != {'already': 1}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_route_stamps_and_lists_only_a_token_naming_no_workspace
============================== 1 failed in 0.60s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_route_stamps_and_lists_only_a_token_naming_no_workspace
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (every token row naming any workspace is counted 'already', so another workspace's token is no longer counted 'elsewhere'.).
- **real_path**: it drives the product's own code (migration_routes.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert {name: answer.get(name) for name in ('status', 'read', 'routed', 'already', 'elsewhere')} == {
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
