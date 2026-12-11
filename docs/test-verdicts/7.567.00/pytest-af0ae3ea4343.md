---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_wired_release_check_reads_the_functions_and_the_checkout
digest: f975b826f2cdbd793b4e9eebe5cf941ebbce219740e04b4f2214f27900e7dfe6
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 724b6aa1f
tree: 2ed38228b94baf5f87e9a23cf73d0ba85d90ea05
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The route split's slice B, its first half (docs/multi-workspace.md, the cut-over's precondition (e4); B1, question 1 of 2026-12-10): the projects' switch (PROJECTS_RESOLVE=true, -c…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_wired_release_check_reads_the_functions_and_the_checkout
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

store_for's release check reads only the first resource of the stacks, so a function on an older release goes unseen.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1055,7 +1055,7 @@
         mark_opening_begun=lambda freeze_holder, at: set_freeze_attributes(workspaces, freeze_holder,
                                                                            {OPENING_BEGUN_AT: at}),
         schedule_hold=alarm.schedule, delete_hold_schedule=alarm.delete,
-        release_differs=lambda: release_differs(aws.client('lambda'), deployment.resources,
+        release_differs=lambda: release_differs(aws.client('lambda'), deployment.resources[:1],  # voc-eval break
                                                 checkout=m1.checkout_commit, version=m1.checkout_version),
         projects_switch=lambda: switch.switch_off(switch.function_switches(aws.client('lambda'),
                                                                            deployment.resources)))
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:185: in test_the_wired_release_check_reads_the_functions_and_the_checkout
E   assert None == "the checkout (7.586.0) and the release differ: ['7.585.0'] deployed"
E    +  where None = <function store_for.<locals>.<lambda> at 0xee7ac702d430>()
E    +    where <function store_for.<locals>.<lambda> at 0xee7ac702d430> = Store(default_holder=<function store_for.<locals>.<lambda> at 0xee7ac702c9e0>, meta=<function store_for.<locals>.<lamb...ore_for.<locals>.<lambda> at 0xee7ac702d430>, projects_switch=<function store_for.<locals>.<lambda> at 0xee7ac702d4e0>).release_differs
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_wired_release_check_reads_the_functions_and_the_checkout
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The wired release check reads the functions and the checkout.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (store_for's release check reads only the first resource of the stacks, so a function on an older release goes unseen), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
