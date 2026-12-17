---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_ttl_read_refused_is_the_error_status_never_a_refusal
digest: 391f893dfccc54681dc9b50b5281a1c3b612512879e83728002bc2dc3a1b7744
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 3be05141f
tree: 18f39ddace977cf0a5db1600c734ace68f01ac34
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

The TTL never read (its read skipped, the two lines joined): a refusal row instead of its error In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -997,8 +997,7 @@
                   queues_check(depths, prefix, samples, held), work_check(work, samples),
                   schedules_check(readers.schedules, max_pages, own_schedules(readers, own_lock_holder)),
                   migration_lock_check(readers.lock_holder, own_lock_holder),
-                  erasure_reaches_check(release.passed), retention_check(readers.retention_state()),
-                  *([projects_ttl_check(readers.projects_ttl())] if projects_ttl else [])]
+                  erasure_reaches_check(release.passed), retention_check(readers.retention_state()), *([projects_ttl_check(None)] if projects_ttl else [])]
         counts, why = family_counts(readers.family_rows, max_pages)
         prefixes, objects = prefixes_check(readers.prefixes, max_pages)
         members, member_subs, members_info = members_check(readers, max_pages)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:621: in test_a_ttl_read_refused_is_the_error_status_never_a_refusal
E   AssertionError: assert 'refused' == 'error'
E     
E     - error
E     + refused
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_ttl_read_refused_is_the_error_status_never_a_refusal
========================= 1 failed, 1 warning in 0.68s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.58s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
