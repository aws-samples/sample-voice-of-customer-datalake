---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_routable_form_id_is_the_handlers_own
digest: f7cc98833fcaf5053423153132a1ef1a16280fe2ca6250cf91ea5646a5188fec
verdict: ACCEPT
evaluator: voc-eval/226
author: voc-mp-d/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-3, M1's last part: the dry run reads the people (default's members to be from the pool's admins and users, refusing with no enabled admin or an account in neither group owning rows), the tokens and grants, the review links and forms (refusing on an enabled form the public routes cannot route), the webhook senders and the freeze's estimate, each reading not made refusing, and the report and output naming counts and ids only, never a sub.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_routable_form_id_is_the_handlers_own
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

The public routes route a form id with capital hex digits too (the handler's pattern no longer the copy's).

```diff
diff --git a/voc-datalake/lambda/api/feedback_form_handler.py b/voc-datalake/lambda/api/feedback_form_handler.py
--- a/voc-datalake/lambda/api/feedback_form_handler.py
+++ b/voc-datalake/lambda/api/feedback_form_handler.py
@@ -360,7 +360,7 @@
 #: The shape a workspace's form has (new_form_id in a workspace), the only one the public routes look up (FORM#{id});
 #: every other id (a deployment form's `fd_` one, an 8-character one, a pin form's, a hand-seeded one) is the
 #: deployment's, with no voc-workspaces read.
-_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-f]{{{FORM_ID_BYTES * 2}}}')
+_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-fA-F]{{{FORM_ID_BYTES * 2}}}')
 
 
 def new_form_id(scope: WorkspaceScope | None = None) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_people_script.py:646: in test_the_routable_form_id_is_the_handlers_own
E   assert "_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-f]{{{FORM_ID_BYTES * 2}}}')" in '"""\nVoC Feedback Form API Lambda\nHandles: /feedback-forms/* - multiple forms management\n\nTwo paths (docs/multi-wo...   return null_origin_cors.apply(event, app.resolve(event, context))\n    finally:\n        null_origin_cors.reset()\n'
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_routable_form_id_is_the_handlers_own
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `feedback_form_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The routable form id is the handlers own.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the public routes route a form id with capital hex digits too (the handler's pattern no longer the copy's)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
