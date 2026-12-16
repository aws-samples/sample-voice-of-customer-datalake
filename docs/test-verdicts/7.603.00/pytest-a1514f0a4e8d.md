---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_projects_registry_and_claims_verify_clean_after_m2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_projects_registry_and_claims_verify_clean_after_m2
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The claims walk counts the claims naming any workspace but default's, so default's own claims read as missing and a clean M2 copy refuses. (Refitted on the carried tree: The claim's workspace field is now read through WORKSPACE_FIELD in _claimed_by; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_verify.py
+++ b/voc-datalake/scripts/workspaces/migration_verify.py
@@ -227,1 +227,1 @@
-            if pk.startswith(CLAIM_PREFIX) and item.get('sk') == CLAIM_SK and item.get(WORKSPACE_FIELD) == ws:
+            if pk.startswith(CLAIM_PREFIX) and item.get('sk') == CLAIM_SK and item.get(WORKSPACE_FIELD) != ws:  # voc-eval2 break
```

## Red

```
_________ test_the_projects_registry_and_claims_verify_clean_after_m2 __________
<scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py:66: in test_the_projects_registry_and_claims_verify_clean_after_m2
    assert verify.verify_projects(store, deployment.ws, lambda: True) == {
E   AssertionError: assert {'status': 'r...xtra': 0, ...} == {'status': 'r...verified': 1}}
E     
E     Differing items:
E     {'status': 'refused'} != {'status': 'ready'}
E     Left contains 5 more items:
E     {'claimed_outside': 0,
E      'extra': 0,
E      'missing': 0,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_projects_registry_and_claims_verify_clean_after_m2
============================== 1 failed in 1.32s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_verify_steps.py::test_the_projects_registry_and_claims_verify_clean_after_m2
============================== 1 passed in 1.28s ===============================
```

```
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 1.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the claims walk counts the claims naming any workspace but default's, so default's own claims read as missing and a clean M2 copy refuses. (Refitted on the carried tree: The claim's workspace field is now read through WORKSPACE_FIELD in _claimed_by; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_verify.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert verify.verify_projects(...) == {'status': 'ready', 'summary': {'projects_verified': 1}} receives a projects_differ refusal
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
