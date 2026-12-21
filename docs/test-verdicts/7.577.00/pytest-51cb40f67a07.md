---
item: 7.577.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves]
digest: 05f75abfdfc1d31e070200bf5019dca2183c41712ea7c744dba9265cec1e67a9
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A's rest, slice 1 (7.577.00, voc-mp-e's working 7.598.00): M1 places the engineering agents' rows as
moving (E1's step copies voc-engineering's `WS#default#…` into default's id), so they no longer refuse as a blocker.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves]'
```

Run from the root of a scratch tree whose files were made equal to voc-lead's train 56 (0cee5f603, tree 2dbe9b42f), the
gate's own pinned command.

## Break

7.577.00's own change put back: voc-engineering's `WS#default#` rows are the engineering family's blocker again, not
moving. (The call is split over two lines only so the gate's comments-only check, which takes a line starting with `*` for a comment, sees the changed code: Python's star-unpacking, not a comment. The behaviour is the one-line change's.) In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -336,7 +336,8 @@
     # the engineering agents' rows under their literal scope (3g3-c Option A): M2's ``engineering`` step copies them
     # into default's id (migrate_copy.py); they move since default's delete sweeps voc-engineering and an erasure by
     # email reaches the copies (the agents' memory erasure walks default's id too: 3g3-c part 3, 7.424.00, D5)
-    *_forms('voc-engineering', MOVES, 'engineering', 'WS#default#', personal=True),
+    *_forms('voc-engineering',  # voc-eval2 break
+            BLOCKER, 'engineering', 'WS#default#', personal=True),  # voc-eval2 break
     # the agents' memory erasure's tombstones and its delete records (engineering/agent_memory/erasure.py): the
     # deployment's audit, kept, as every table's
     *_forms('voc-engineering', KEPT, 'audit', 'AUDIT#', personal=True),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:1922: in test_each_deployment_form_is_its_family
E   AssertionError: assert ('engineering', 'blocker') == ('engineering', 'moves')
E     
E     At index 1 diff: 'blocker' != 'moves'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-moves]
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `migration_families.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

- **tests_item**: the case pins 7.577.00's rule for this form: a voc-engineering row under `WS#default#` is the
  engineering family's, and it moves. It replaces 7.396.00's `…-engineering-blocker` case, whose outcome this release
  changed (its retire, `docs/test-verdicts/7.396.00/retire-412e8e9df4a7.md`).
- **real_path**: it drives M1's own placement of a deployment form (migration_families.py `FORMS`) through the script.
- **fails_on_break**: with 7.577.00's own change put back it fails at its own assertion on the form's kind (Red below).
- **not_tautology**: the expected family and kind are the case's literals; the break changes only the product line.
- **stable_3x**: three green runs alone on the tree as it is.
- **runs_in_gate**: a parametrized pytest case of the migration suite, named by its id.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.618.00 (at 0e0dec2a1, tree 15c13dce): train 7.618.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.623.00 (at b737a8ada, tree febaa49f): train 7.623.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.624.00 (at d66fc1a34, tree 25887c96): train 7.624.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
