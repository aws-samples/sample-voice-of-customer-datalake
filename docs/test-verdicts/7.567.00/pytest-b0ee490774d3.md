---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_runs_record_keeps_the_refusals_code_never_their_details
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_runs_record_keeps_the_refusals_code_never_their_details
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

The applied run's record keeps the switch_off list of function names next to the reason code.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -208,7 +208,7 @@
                      'delta_steps', 'delta_step', 'delta_reason', 'delta_status', 'changed', 'verify_reason',
                      'marked_at', 'freeze_kept', 'opening_reason', 'opening_stopped_at', 'opening_freeze_state',
                      'opening_step_reason', 'opening_held', HOLD_UNTIL, 'opening_begun',
-                     'hold_alarm_left')
+                     'hold_alarm_left', 'switch_off')  # voc-eval break
 
 
 @dataclass(frozen=True)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:85: in test_the_runs_record_keeps_the_refusals_code_never_their_details
E   AssertionError: assert not ({'release_detail', 'switch_off'} & {'changed', 'delta_reason', 'delta_status', 'delta_step', 'delta_steps', 'error_code', ...})
E    +  where {'changed', 'delta_reason', 'delta_status', 'delta_step', 'delta_steps', 'error_code', ...} = set(('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', ...))
E    +    where ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', ...) = <module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>.RUN_FIELDS
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_the_runs_record_keeps_the_refusals_code_never_their_details
========================= 1 failed, 1 warning in 0.44s =========================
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
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The runs record keeps the refusals code never their details.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the applied run's record keeps the switch_off list of function names next to the reason code), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
