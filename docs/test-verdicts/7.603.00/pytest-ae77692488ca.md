---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_every_part_renews_the_runs_own_hold
digest: ef74d5868eedeb2408b5a166a02781336259225bf0704de7687b15578db4564f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_every_part_renews_the_runs_own_hold
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Each part renews the hold as default's id instead of the run's own holder. (Refitted on the carried tree: reread_participants gained the same renew line; anchored on _run's next line; the pre-judge broke the same rule before the line moved.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_m3_checks.py
+++ b/voc-datalake/scripts/workspaces/migration_m3_checks.py
@@ -90,2 +90,2 @@
-    renew = partial(held.renew_lock, holder)
-    ready: list[tuple[str, Mapping[str, Any]]] = []
+    renew = partial(held.renew_lock, default)  # voc-eval2 break
+    ready: list[tuple[str, Mapping[str, Any]]] = []
```

## Red

```
___________________ test_every_part_renews_the_runs_own_hold ___________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py:196: in test_every_part_renews_the_runs_own_hold
    assert held.renewed == [HOLDER] * (len(VERIFY_PARTS) + len(LAST_CHECK_PARTS))
E   AssertionError: assert ['ws_01JC3Q8Z...5B6C7D8', ...] == ['migration-m...-run123', ...]
E     
E     At index 0 diff: 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8' != 'migration-m3-run123'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_every_part_renews_the_runs_own_hold
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_m3_checks.py::test_every_part_renews_the_runs_own_hold
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (each part renews the hold as default's id instead of the run's own holder. (Refitted on the carried tree: reread_participants gained the same renew line; anchored on _run's next line; the pre-judge broke the same rule before the line moved.)).
- **real_path**: it drives the product's own code (migration_m3_checks.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert held.renewed == [HOLDER] * (len(VERIFY_PARTS) + len(LAST_CHECK_PARTS)) fails: DEFAULT renewed
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
