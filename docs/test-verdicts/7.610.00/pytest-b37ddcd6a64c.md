---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_ttl_read_refused_is_the_error_status_never_a_refusal
digest: 64fdabdac47f86a655c68cf12e1109b4b9cc2e7fdcffca3e65c003f1db15e9a0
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_ttl_read_refused_is_the_error_status_never_a_refusal
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the TTL never read (its read skipped, the two lines joined): a refusal row instead of its error In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -1000,2 +1000,1 @@
-                  erasure_reaches_check(release.passed), retention_check(readers.retention_state()),
-                  *([projects_ttl_check(readers.projects_ttl())] if projects_ttl else [])]
+                  erasure_reaches_check(release.passed), retention_check(readers.retention_state()), *([projects_ttl_check(None)] if projects_ttl else [])]
```

## Red

```
_________ test_a_ttl_read_refused_is_the_error_status_never_a_refusal __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:621: in test_a_ttl_read_refused_is_the_error_status_never_a_refusal
    assert report['status'] == 'error'
E   AssertionError: assert 'refused' == 'error'
E     
E     - error
E     + refused
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_ttl_read_refused_is_the_error_status_never_a_refusal
============================== 1 failed in 2.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_ttl_read_refused_is_the_error_status_never_a_refusal
============================== 1 passed in 2.23s ===============================
```

```
============================== 1 passed in 2.19s ===============================
```

```
============================== 1 passed in 2.18s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the TTL never read (its read skipped, the two lines joined): a refusal row instead of its error).
- **real_path**: it drives the product's own code (migrate_default.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert 'refused' == 'error')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
