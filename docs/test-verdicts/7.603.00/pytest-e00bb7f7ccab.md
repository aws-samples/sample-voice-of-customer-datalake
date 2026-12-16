---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_stamps_are_one_closed_list_and_none_is_a_routing_field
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_stamps_are_one_closed_list_and_none_is_a_routing_field
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The closed stamp list's last entry becomes 'scope', a routing field, so the stamps and routing fields overlap. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_routes.py
+++ b/voc-datalake/scripts/workspaces/migration_routes.py
@@ -180,1 +180,1 @@
-                             'chain_open_until', 'consent_challenge_sha256')
+                             'chain_open_until', 'scope')  # voc-eval2 break
```

## Red

```
_______ test_the_stamps_are_one_closed_list_and_none_is_a_routing_field ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py:91: in test_the_stamps_are_one_closed_list_and_none_is_a_routing_field
    assert not set(stamps) & set(routing)
E   AssertionError: assert not ({'chain_open_until', 'eng_count', 'eng_window', 'last_used_at', 'origin_jtis', 'rate_count', ...} & {'client_id', 'created_by', 'created_by_username', 'expires_at', 'kind', 'minted_by_admin', ...})
E    +  where {'chain_open_until', 'eng_count', 'eng_window', 'last_used_at', 'origin_jtis', 'rate_count', ...} = set(('last_used_at', 'rate_count', 'rate_window', 'eng_count', 'eng_window', 'origin_jtis', ...))
E    +  and   {'client_id', 'created_by', 'created_by_username', 'expires_at', 'kind', 'minted_by_admin', ...} = set(('pk', 'sk', 'workspace', 'created_by', 'created_by_username', 'kind', ...))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_stamps_are_one_closed_list_and_none_is_a_routing_field
============================== 1 failed in 0.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_last_check.py::test_the_stamps_are_one_closed_list_and_none_is_a_routing_field
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the closed stamp list's last entry becomes 'scope', a routing field, so the stamps and routing fields overlap.).
- **real_path**: it drives the product's own code (migration_routes.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert not set(stamps) & set(routing)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
