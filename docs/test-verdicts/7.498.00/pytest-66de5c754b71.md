---
item: 7.498.00
test: voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestTheDeploymentsErasure::test_the_person_s_copies_no_longer_name_them_the_rest_kept
digest: 2d28f1ed2be308d6cb53747340027fdc0b761c209593450dd6fdede5e009faff
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-i/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 2: an erasure by email takes the person off the last fields TENETS.md D5 named as not stripped that an address leads to: a copied persona's copier, plan mode's approver, and a d…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestTheDeploymentsErasure::test_the_person_s_copies_no_longer_name_them_the_rest_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

the personas walk skips the persona library in the deployment's own scope (workspaces' libraries still walked): the deployment library copy keeps its copier

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_walks.py b/voc-datalake/lambda/jobs/retention/person_walks.py
--- a/voc-datalake/lambda/jobs/retention/person_walks.py
+++ b/voc-datalake/lambda/jobs/retention/person_walks.py
@@ -166,7 +166,7 @@
     if not part['listed']:
         page = registry_page(view, scope, part['from'])
         return {**part, 'ids': page.ids, 'from': page.following, 'listed': page.following is None}
-    if not part['library']:
+    if not part['library'] and scope is not None:  # voc-eval break
         return {**part, 'ids': [COMPANY_PERSONAS_CONTAINER], 'library': True}
     return None
 
```

## Red

```
_ TestTheDeploymentsErasure.test_the_person_s_copies_no_longer_name_them_the_rest_kept _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py:103: in test_the_person_s_copies_no_longer_name_them_the_rest_kept
    assert _copiers(aws, ws) == (None, None)
E   AssertionError: assert (None, 'ebd21...9874aa93f115') == (None, None)
E     
E     At index 1 diff: 'ebd21c65-652f-4131-a4b9-9874aa93f115' != None
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestTheDeploymentsErasure::test_the_person_s_copies_no_longer_name_them_the_rest_kept
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestTheDeploymentsErasure::test_the_person_s_copies_no_longer_name_them_the_rest_kept
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

## Reasons

- **Tests the item.** The person s copies no longer name them the rest kept.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the personas walk skips the persona library in the deployment's own scope (workspaces' libraries still walked): the deployment library copy keeps its copier), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.498.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
