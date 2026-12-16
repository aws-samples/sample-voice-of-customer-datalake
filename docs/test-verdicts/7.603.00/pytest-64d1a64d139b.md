---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_check_reads_only_the_tokens_and_their_record_never_a_platform_admin_row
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_check_reads_only_the_tokens_and_their_record_never_a_platform_admin_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The token walk projects the secret's hash beside the routing fields, so the check reads more than the routing fields. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check_tokens.py
@@ -169,1 +169,1 @@
-                                        routes.TOKEN_ROUTING_FIELDS, cursor)
+                                        (*routes.TOKEN_ROUTING_FIELDS, 'secret_hash'), cursor)  # voc-eval2 break
```

## Red

```
_ test_the_check_reads_only_the_tokens_and_their_record_never_a_platform_admin_row _
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:236: in test_the_check_reads_only_the_tokens_and_their_record_never_a_platform_admin_row
    assert projected == {check.routes.TOKEN_ROUTING_FIELDS}   # only the routing fields: never a secret's hash
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert {('pk', 'sk',... 'kind', ...)} == {('pk', 'sk',... 'kind', ...)}
E     
E     Extra items in the left set:
E     ('pk', 'sk', 'workspace', 'created_by', 'created_by_username', 'kind', ...)
E     Extra items in the right set:
E     ('pk', 'sk', 'workspace', 'created_by', 'created_by_username', 'kind', ...)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_check_reads_only_the_tokens_and_their_record_never_a_platform_admin_row
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_check_reads_only_the_tokens_and_their_record_never_a_platform_admin_row
============================== 1 passed in 0.69s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the token walk projects the secret's hash beside the routing fields, so the check reads more than the routing fields.).
- **real_path**: it drives the product's own code (migration_last_check_tokens.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert projected == {check.routes.TOKEN_ROUTING_FIELDS}   # only the routing fields: never a secret's hash
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
