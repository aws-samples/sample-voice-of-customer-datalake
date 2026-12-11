---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_routable_form_id_is_the_handlers_own
digest: 70db2830ddea88c5e6fe06543b9a1b3a73a71a55a50e87017cf0f534566a3d48
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
index cb73602b5..2e6a1ccae 100644
--- a/voc-datalake/lambda/api/feedback_form_handler.py
+++ b/voc-datalake/lambda/api/feedback_form_handler.py
@@ -361,7 +361,7 @@ FORM_ID_BYTES = 16
 #: pin form (shared/prototype_pins.py, `pf_`: a workspace version's has a lookup row since 3h-S7's submit part, a
 #: deployment's none); every other id (a deployment form's `fd_` one, an 8-character one, a hand-seeded one) is the
 #: deployment's, with no voc-workspaces read.
-_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-f]{{{FORM_ID_BYTES * 2}}}|pf_[0-9a-f]{{16}}')
+_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-fA-F]{{{FORM_ID_BYTES * 2}}}|pf_[0-9a-f]{{16}}')
 
 
 def new_form_id(scope: WorkspaceScope | None = None) -> str:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
________________ test_the_routable_form_id_is_the_handlers_own _________________
voc-datalake/lambda/shared/test/test_migration_people_script.py:649: in test_the_routable_form_id_is_the_handlers_own
    assert ("_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-f]{{{FORM_ID_BYTES * 2}}}|pf_[0-9a-f]{{16}}')"
E   assert "_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-f]{{{FORM_ID_BYTES * 2}}}|pf_[0-9a-f]{{16}}')" in '"""\nVoC Feedback Form API Lambda\nHandles: /feedback-forms/* - multiple forms management\n\nTwo paths (docs/multi-wo...   return null_origin_cors.apply(event, app.resolve(event, context))\n    finally:\n        null_origin_cors.reset()\n'
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_the_routable_form_id_is_the_handlers_own
============================== 1 failed in 0.35s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.31s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.31s ===============================
```

## Reasons

- **Tests the item.** The routable form id is the handlers own.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the public routes route a form id with capital hex digits too (the handler's pattern no longer the copy's)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (the landing fixes moved this test's digest: it now pins 7.352.00's routable pattern, which also routes a pf_ pin form id): the recorded break remade by hand on today's line, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
