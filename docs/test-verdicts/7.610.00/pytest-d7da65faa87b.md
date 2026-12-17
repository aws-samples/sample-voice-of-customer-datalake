---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_resume_refused_under_the_lock_records_the_ttls_code
digest: 8604c0ed1fb3cc64d018dde8d27db956680ed74ee0efa0dab680c2485f135cea
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: d07d4817f
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_resume_refused_under_the_lock_records_the_ttls_code
```



## Break

Resume's refusal carries no code.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1017,7 +1017,7 @@
     description = store.projects_ttl()
     check = m1.projects_ttl_check(description)
     return None if check.passed else {'status': m1.REFUSED, 'reason': PROJECTS_TTL_ON, 'ttl_detail': check.detail,
-                                      TTL_STATUS: ttl_status_code(description)}
+                                      }  # voc-eval break
 
 
 def ttl_status_code(description: Mapping[str, Any] | None) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:123: in test_a_resume_refused_under_the_lock_records_the_ttls_code
E   AssertionError: assert ('projects_tt..., None, False) == ('projects_tt...ABLED', False)
E     
E     At index 1 diff: None != 'DISABLED'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_resume_refused_under_the_lock_records_the_ttls_code
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

- **Tests the item.** A resume refused under the lock records the ttls code.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (resume's refusal carries no code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's rework at d07d4817f (7.610.00). The break is one I pre-judged a0fcf17b9 on (GO), placed in today's file.
