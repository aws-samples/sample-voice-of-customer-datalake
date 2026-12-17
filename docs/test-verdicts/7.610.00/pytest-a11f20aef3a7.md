---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_tail_is_never_held_by_the_ttl[apply]
digest: feba9ef395ca9174e4e4302148cc5140f454c4f9b2ff93d0f42279b4162def09
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_tail_is_never_held_by_the_ttl[apply]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the tail reads the TTL In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -245,1 +245,1 @@
-    return {} if checked.get(TAIL) else cutover.ttl_warning(store)
+    return cutover.ttl_warning(store)
```

## Red

```
________________ test_the_tail_is_never_held_by_the_ttl[apply] _________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:842: in test_the_tail_is_never_held_by_the_ttl
    assert getattr(world, 'ttl_reads', 0) == 0
E   AssertionError: assert 2 == 0
E    +  where 2 = getattr(<shared.test.test_migrate_rollback.Rollback object at 0xf4934c63d940>, 'ttl_reads', 0)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_tail_is_never_held_by_the_ttl[apply]
============================== 1 failed in 1.83s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_tail_is_never_held_by_the_ttl[apply]
============================== 1 passed in 1.79s ===============================
```

```
============================== 1 passed in 1.84s ===============================
```

```
============================== 1 passed in 1.76s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the tail reads the TTL).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert 2 == 0)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
