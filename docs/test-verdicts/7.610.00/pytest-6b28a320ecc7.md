---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_ttl_read_that_fails_is_coded_with_its_aws_code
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_ttl_read_that_fails_is_coded_with_its_aws_code
```



## Break

The warning a begun step 7 and the rollback report carries no code.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1034,7 +1034,7 @@
 
 def ttl_warned(checked: Mapping[str, Any]) -> dict[str, Any]:
     """The TTL's warning in a run's checks (``ttl_warning``'s keys), for its report; empty when none."""
-    return {key: checked[key] for key in (TTL_WARNING, 'ttl_detail', TTL_STATUS) if key in checked}
+    return {key: checked[key] for key in (TTL_WARNING, 'ttl_detail') if key in checked}  # voc-eval break
 
 
 def ttl_warning(store: Store) -> dict[str, Any]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:129: in test_a_ttl_read_that_fails_is_coded_with_its_aws_code
E   AssertionError: {'status': 'ready', 'step': 'resume', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}
E   assert None == 'not_read.AccessDeniedException'
E    +  where None = <built-in method get of dict object at 0xe52636792b80>('ttl_status')
E    +    where <built-in method get of dict object at 0xe52636792b80> = {'status': 'ready', 'step': 'resume', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_ttl_read_that_fails_is_coded_with_its_aws_code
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

- **Tests the item.** A ttl read that fails is coded with its aws code.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the warning a begun step 7 and the rollback report carries no code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's rework at d07d4817f (7.610.00). The break is one I pre-judged a0fcf17b9 on (GO), placed in today's file.
