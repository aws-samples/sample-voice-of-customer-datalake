---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_source_the_sweep_took_is_judged_as_the_verify_judges_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_source_the_sweep_took_is_judged_as_the_verify_judges_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A copy past its ttl counts as still standing instead of swept. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_last_check.py
+++ b/voc-datalake/scripts/workspaces/migration_last_check.py
@@ -276,1 +276,1 @@
-            if m2.ttl_passed(item, at):
+            if not m2.ttl_passed(item, at):  # voc-eval2 break
```

## Red

```
________ test_a_source_the_sweep_took_is_judged_as_the_verify_judges_it ________
<scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py:156: in test_a_source_the_sweep_took_is_judged_as_the_verify_judges_it
    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1}}
E   AssertionError: assert {'status': 'r...ew': 0, ...}]} == {'status': 'r..._checked': 1}}
E     
E     Differing items:
E     {'status': 'refused'} != {'status': 'ready'}
E     Left contains 2 more items:
E     {'differences': [{'changed': 0,
E                       'family': 'participants',
E                       'gone': 1,...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_source_the_sweep_took_is_judged_as_the_verify_judges_it
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_last_check.py::test_a_source_the_sweep_took_is_judged_as_the_verify_judges_it
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a copy past its ttl counts as still standing instead of swept.).
- **real_path**: it drives the product's own code (migration_last_check.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the first assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1}} fails: refused, gone 1
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
