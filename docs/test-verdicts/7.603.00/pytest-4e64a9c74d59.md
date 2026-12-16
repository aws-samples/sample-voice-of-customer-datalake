---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_a_registry_or_claim_off_refuses_by_count_never_by_id
digest: cdda4fd1af8c78d7cd669627cbfb21198c31d167fb568ed2d6aa4083fceae0aa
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_a_registry_or_claim_off_refuses_by_count_never_by_id
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A project in default's registry with no claim naming default is no longer counted, so a registry id left unclaimed passes. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -242,1 +242,1 @@
-              'unclaimed': len(default - claimed), 'claimed_outside': len(claimed - default)}
+              'unclaimed': 0, 'claimed_outside': len(claimed - default)}  # voc-eval2 break
```

## Red

```
__________ test_a_registry_or_claim_off_refuses_by_count_never_by_id ___________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py:80: in test_a_registry_or_claim_off_refuses_by_count_never_by_id
    assert answer == {'status': 'refused', 'reason': 'projects_differ', 'missing': 0, 'extra': 0, 'unclaimed': 1,
E   AssertionError: assert {'status': 'r...verified': 1}} == {'status': 'r...xtra': 0, ...}
E     
E     Differing items:
E     {'status': 'ready'} != {'status': 'refused'}
E     Left contains 1 more item:
E     {'summary': {'projects_verified': 1}}
E     Right contains 5 more items:
E     {'claimed_outside': 0,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_a_registry_or_claim_off_refuses_by_count_never_by_id
============================== 1 failed in 1.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_a_registry_or_claim_off_refuses_by_count_never_by_id
============================== 1 passed in 1.18s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.43s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a project in default's registry with no claim naming default is no longer counted, so a registry id left unclaimed passes.).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own `assert answer == {... 'unclaimed': 1 ...}` receives a ready answer.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
