---
item: 7.290.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
digest: 16c5e0a37cfedebada5d8eb2772ea5da5259a22267069fb09703dc0cb69db63e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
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

7.289.00's follow-ups, no behaviour change but the by-id refusal's message: a member's removal and a person's edit by id are refused to anyone but an administrator by the deployment's own admin gate (a 403, "Admin access required", before anything is read or written), the skip's charge is the send's own claim inlined, and four tests say what they mean.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 03eb5bfa5, the carry's base.

## Break

Anyone may remove a member by id (the removal's administrator check dropped).

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -223,7 +223,6 @@
 @tracer.capture_method
 def delete_member(list_id: str, person_id: str):
     # (the email probes: a removal by a held id, then an ask on the list, would test that id against an address)
-    require_admin(_event())
     table = _table()
     require_list(table, _list_id(list_id), workspace=None)
     if remove_member(table, list_id, _person_id(person_id), workspace=None):
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py F         [100%]
voc-datalake/lambda/api/test/test_participants_email_probes.py:273: in test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
E   AssertionError: /participants/lists/lst_c73d1c88990bdc37/members/per_afc9491385a73fbf
E   assert (200, None) == (403, 'Admin access required')
E     
E     At index 0 diff: 200 != 403
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `participants_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A members removal and a persons edit by id are refused to anyone but an administrator.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and the deployment's admin gate; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals, not values computed.
- **Fails on the break.** With the break (anyone may remove a member by id (the removal's administrator check dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5), the first record of this test under this item: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py (three new tests and their helpers), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.290.00, for its own evaluator, as voc-lead split train 28's moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.290.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
