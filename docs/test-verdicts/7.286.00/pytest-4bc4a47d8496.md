---
item: 7.286.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_checkout_that_is_not_the_release_is_refused_and_its_code_checks_not_judged[a-dirty-checkout]
digest: a8adb553d86e7157f9650ac728d6f5d55ef57f100a8b56e46b7e45747c3cc145
verdict: ACCEPT
evaluator: voc-eval/207
author: voc-mp-d/author
sha: 44ba4ee03
tree: 1b965fca2cbe91ef7b3ca094ae5a834cdb12c5ba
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_checkout_that_is_not_the_release_is_refused_and_its_code_checks_not_judged[a-dirty-checkout]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 44ba4ee03, the carry's base.

## Break

A checkout that is not the release still has its code checks judged.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -286,7 +286,7 @@
         outcome = readers.s0_outcome()
         if outcome.get('status') == s0.ERROR:  # S0 caught its own AWS error: the dry run's too, never a refusal
             return report(ERROR, [], error_code=outcome.get('error_code'))
-        checks = [release, s0_check(outcome, readers.s0_gap), not_yet_check(not_yet if release.passed else None),
+        checks = [release, s0_check(outcome, readers.s0_gap), not_yet_check(not_yet),
                   slug_check(readers.slug_holder(DEFAULT_WORKSPACE_SLUG), release.passed),
                   claims_check(readers.claims, max_pages),
                   queues_check(readers.queue_depths(), prefix), retention_check(readers.retention_state()),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:150: in test_a_checkout_that_is_not_the_release_is_refused_and_its_code_checks_not_judged
E   AssertionError: assert {'preconditio...aded: GET /x'} == {'preconditio... the release'}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'detail': '1 routes not threaded: GET /x'} != {'detail': 'not judged: the checkout is not the release'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_checkout_that_is_not_the_release_is_refused_and_its_code_checks_not_judged[a-dirty-checkout]
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
voc-datalake/.venv/lib/python3.15/site-packages/_hypothesis_pytestplugin.py:458
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A checkout that is not the release is refused and its code checks not judged.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`, its checks, report and main) and S0's check and gap walk (`scripts/projects/switch_projects.py`), over the suite's readers and moto's AWS; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, check names and details are the test's literals over its own readers, not values computed.
- **Fails on the break.** With the break (a checkout that is not the release still has its code checks judged), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/207 on voc-lead's carry of voc-mp-d's e557e2650 as 7.286.00 (tree 1b965fca, at 44ba4ee03), the first record of this test: the Break, Red and Green above are this run's.
