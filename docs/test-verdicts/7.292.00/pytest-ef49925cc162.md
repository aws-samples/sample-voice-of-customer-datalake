---
item: 7.292.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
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

For anyone but an administrator, a list they name or change must be their own: a members add, a list's edit, the people POST's `list_ids` and a project link's `list_ids` answer another's list as an unknown one, `404 List not found`, with nothing written (one of theirs beside one of the caller's own as well); an administrator's answers are unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8d7e16989, the carry's base.

## Break

Anyone may name or change any list (the ownership check answers nothing).

```diff
diff --git a/voc-datalake/lambda/shared/participants_access.py b/voc-datalake/lambda/shared/participants_access.py
--- a/voc-datalake/lambda/shared/participants_access.py
+++ b/voc-datalake/lambda/shared/participants_access.py
@@ -68,7 +68,7 @@
     owner then emails, and rename it. Asked after the list was read (an unknown list is the same 404). Fails closed: a
     list that names no maker (a legacy row) is no one's but an administrator's, and a caller with no subject owns
     nothing."""
-    if api.is_admin(event):
+    if True:
         return
     caller = api.get_caller_subject(event)
     if not caller or any(item.get('created_by') != caller for item in lists):
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py F         [100%]
voc-datalake/lambda/api/test/test_participants_email_probes.py:294: in test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
E   AssertionError: (['lst_5ab0cb20c184ce26', 'lst_99d54fdb219c3bdd'], '/participants/people')
E   assert (201, None) == (404, 'List not found')
E     
E     At index 0 diff: 201 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `participants_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A list someone else made is answered as an unknown one wherever it is named.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and `participants_access.refuse_others_lists`; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals, not values computed.
- **Fails on the break.** With the break (anyone may name or change any list: the ownership check answers nothing), the test fails at its own assertion; the members add's and the list's edit's own calls dropped alone, `own_lists`' check dropped (the people POST's and the project link's list_ids), and the check's `any` made `all` make it fail at its own assertion too.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/217 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree fdd2f844, at 8d7e16989): voc-lead's landing fix moved the link's and the person's create list check into `participants_access.own_lists` and its keyword-ratchet count, which moved its file or the code under it. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py and the lines around the recorded break, so the same break (every caller treated as an administrator) was made again on today's code; the diff above is the new one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.292.00, for its own evaluator, as voc-lead split train 28's moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.292.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
