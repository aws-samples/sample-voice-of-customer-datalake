---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttls_code_names_what_it_read_as[disabled]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttls_code_names_what_it_read_as[disabled]'
```



## Break

DynamoDB's status is recorded in another case than DynamoDB names it.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1029,7 +1029,7 @@
     status = description.get('TimeToLiveStatus')
     if not isinstance(status, str) or not status:
         return 'no_status'
-    return 'ENABLED_elsewhere' if status == 'ENABLED' else str(_code(status))
+    return 'ENABLED_elsewhere' if status == 'ENABLED' else str(_code(status)).lower()  # voc-eval break
 
 
 def ttl_warned(checked: Mapping[str, Any]) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:109: in test_the_ttls_code_names_what_it_read_as
E   AssertionError: assert 'disabled' == 'DISABLED'
E     
E     - DISABLED
E     + disabled
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_ttls_code_names_what_it_read_as[disabled]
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

- **Tests the item.** The ttls code names what it read as.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (dynamoDB's status is recorded in another case than DynamoDB names it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's rework at d07d4817f (7.610.00). The break is one I pre-judged a0fcf17b9 on (GO), placed in today's file.
