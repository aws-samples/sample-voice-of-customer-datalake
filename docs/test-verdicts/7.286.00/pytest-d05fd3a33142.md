---
item: 7.286.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_s0s_gap_check_alone_walks_the_registry_and_writes_nothing
digest: d12237cec430edee8b79093cd2283b5bd3fd8e2c745df3086492cbd797605570
verdict: ACCEPT
evaluator: voc-eval/219
author: voc-mp-d/author
sha: 3682cac03
tree: 58847d324ffd986b886aa133580ef8623e742835
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The migration's dry run (scripts/workspaces/migrate_default.py, 3h-M1a), an operator script that changes nothing: it checks M1's preconditions in order and names each that fails (exit 0 ready only when every check passed and none is left unbuilt, 1 refused, 2 an AWS error, S0's own caught error included); a checkout that is not the release leaves the code checks not judged; a deployment that switched already has S0's gap check walked again; a failure queue not found refuses; S0's check runs as a dry run, writing nothing; the projects handler's NOT_YET is read in an operator's shell with no environment.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_s0s_gap_check_alone_walks_the_registry_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 44ba4ee03, the carry's base.

## Break

S0's gap check alone walks nothing (answers every project listed).

```diff
diff --git a/voc-datalake/scripts/projects/switch_projects.py b/voc-datalake/scripts/projects/switch_projects.py
--- a/voc-datalake/scripts/projects/switch_projects.py
+++ b/voc-datalake/scripts/projects/switch_projects.py
@@ -303,7 +303,7 @@
     """Step 5 alone, walked to its end: None when every live project is listed in ``PROJECT_IDS``, else the walk's
     refusal, as ``run_check`` names it. For the migration's dry run on a deployment that switched already, whose
     ``run_check`` stops at ``already_switched`` before the walk. Writes nothing."""
-    return _walk(table, {'steps': 0, 'listed': 0, MALFORMED_ID_COUNTER: 0}, max_steps)
+    return None
 
 
 def summary(outcome: Mapping[str, Any]) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:422: in test_s0s_gap_check_alone_walks_the_registry_and_writes_nothing
E   AssertionError: assert None == 'incomplete'
E    +  where None = <function gap_check at 0xf5b6943b3690>(dynamodb.Table(name='projects'))
E    +    where <function gap_check at 0xf5b6943b3690> = <module 'switch_projects' from '<scratch>/voc-datalake/scripts/projects/switch_projects.py'>.gap_check
E    +      where <module 'switch_projects' from '<scratch>/voc-datalake/scripts/projects/switch_projects.py'> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>.s0
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_s0s_gap_check_alone_walks_the_registry_and_writes_nothing
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `switch_projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** S0s gap check alone walks the registry and writes nothing.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, its checks, report and main) and S0's check and gap walk (`scripts/projects/switch_projects.py`), over the suite's readers and moto's AWS; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, check names and details are the test's literals over its own readers, not values computed.
- **Fails on the break.** With the break (s0's gap check alone walks nothing (answers every project listed)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/207 on voc-lead's carry of voc-mp-d's e557e2650 as 7.286.00 (tree 1b965fca, at 44ba4ee03), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/218 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 4a9f68d6, at 3682cac03): its file changed (the families' tests and the readers' new family reader), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/219 on voc-lead's carry of voc-mp-d's 3h-M1b-1 as 7.293.00 (tree 58847d32, at 3682cac03): its file changed (the families' tests and the readers' new family reader), which moved its digest; recorded on the tree with voc-lead's landing fix to migration_families.py. The Break, Red and Green above are this run's.
