---
item: 7.498.00
test: voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestTheDeploymentsErasure::test_the_person_s_copies_no_longer_name_them_the_rest_kept
digest: 158cdb6e0dcfe8f52eda6c5e7928d6431ee8da49502313c042e150b267c6893a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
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
@@ -157,7 +157,7 @@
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
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py:103: in test_the_person_s_copies_no_longer_name_them_the_rest_kept
E   AssertionError: assert (None, 'cf8f0...99c61048af5f') == (None, None)
E     
E     At index 1 diff: 'cf8f043e-7343-4dca-9281-99c61048af5f' != None
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py::TestTheDeploymentsErasure::test_the_person_s_copies_no_longer_name_them_the_rest_kept
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `person_walks.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_persona_copier_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The person s copies no longer name them the rest kept.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the personas walk skips the persona library in the deployment's own scope (workspaces' libraries still walked): the deployment library copy keeps its copier), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.498.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
