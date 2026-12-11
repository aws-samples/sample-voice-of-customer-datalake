---
item: 7.567.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_resume_whose_checkout_is_not_the_release_is_refused_before_the_switch_is_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_resume_whose_checkout_is_not_the_release_is_refused_before_the_switch_is_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 51's frozen tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 724b6aa1f.

## Break

The deploy checks read the projects' switch before they look at the release check's answer, so a checkout that is not the release still triggers the switch read.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -891,9 +891,9 @@
     workspace lands in default's keys. A begun step 7 is held to it too: its writes are the same."""
     shown = {key: held[key] for key in ('workspace_id', 'freeze_holder')}
     release = store.release_differs()
+    off = store.projects_switch()  # voc-eval break
     if release is not None:
         return {'status': m1.REFUSED, 'reason': RELEASE_NOT_DEPLOYED, 'release_detail': release, **shown}
-    off = store.projects_switch()
     if off:
         return {'status': m1.REFUSED, 'reason': PROJECTS_SWITCH_OFF, 'switch_off': list(off), **shown}
     return held
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:65: in test_a_resume_whose_checkout_is_not_the_release_is_refused_before_the_switch_is_read
E   AssertionError: assert ('refused', '...], ['switch']) == ('refused', '...oyed', [], [])
E     
E     At index 3 diff: ['switch'] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_resume_whose_checkout_is_not_the_release_is_refused_before_the_switch_is_read
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_resume_switch.py .          [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A resume whose checkout is not the release is refused before the switch is read.
- **Real path.** The real code runs: scripts/workspaces/migrate_switch.py and migrate_cutover.py with their AWS clients faked at the network edge (the functions' configurations, the stacks, the mark and the freeze rows in moto), and the API's shared/project_request_scope.py and deployment_freeze.py through the real handlers over moto's tables; nothing of the rule under test is mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the deploy checks read the projects' switch before they look at the release check's answer, so a checkout that is not the release still triggers the switch read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 51 as 7.567.00 (at 724b6aa1f, tree 2ed38228), the first record of this test. The Break, Red and Green above are this run's. The first half's breaks were pre-judged by voc-eval/248 on 9b39c653f (voc-lead.md 21:19); the Red here is this run's.
