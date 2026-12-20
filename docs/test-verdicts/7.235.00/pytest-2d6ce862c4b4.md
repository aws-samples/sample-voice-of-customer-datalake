---
item: 7.235.00
test: voc-datalake/lambda/api/test/test_participants_read_gate.py::test_a_project_link_answers_its_view_to_an_administrator_only
digest: 9adbbd577d76e1397ea781a0df7d595fe7a4666791277ea85f07172271eed487
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 0e0dec2a1a08758359667afb74b4ccca69b7b499
tree: 15c13dce748602ac6a6f483aafdfccd747c4875f
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Only a deployment administrator reads the deployment's participants (the owner's privacy fix): each of the seven reads (lists, a list, people, a person, a project's people, asks, an ask) refuses anyone else, a workspace's member included, with a 403 that says why and reads nothing, and the gate stays after the flip; three writes (the project link, the person PUT, the list PUT) answer the stored rows to an administrator only; the web app shows a non-administrator why, never an empty list, and the nav hides Participants from them; the assistant's tool reports the refusal in the API's words.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_read_gate.py::test_a_project_link_answers_its_view_to_an_administrator_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1d3340636, the carry's base.

## Break

A project link answers its view of the linked people to anyone.

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -157,7 +157,7 @@
     # (the owner's privacy fix: the project's view names every linked person's email, a read of the deployment's
     # participants, so only an administrator is answered it; anyone else, what their own input did, never who was
     # already a person: the email probes)
-    if admin:
+    if True:
         return {**_project_view(table, project_id), 'created': intake.created, 'rejected': intake.rejected}
     return {'accepted': intake.accepted, 'rejected': intake.rejected}
 
```

## Red

```
________ test_a_project_link_answers_its_view_to_an_administrator_only _________
<scratch>/voc-datalake/lambda/api/test/test_participants_read_gate.py:132: in test_a_project_link_answers_its_view_to_an_administrator_only
    assert owner == {'accepted': 1, 'rejected': []}
E   AssertionError: assert {'lists': [],...ated': 1, ...} == {'accepted': ...rejected': []}
E     
E     Omitting 1 identical items, use -vv to show
E     Left contains 4 more items:
E     {'created': 1,
E      'lists': [],
E      'people': [{'company': '',
E                  'created_at': '2026-12-20T12:00:01.646188+00:00',...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/api/test/test_participants_read_gate.py::test_a_project_link_answers_its_view_to_an_administrator_only
============================== 1 failed in 2.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_participants_read_gate.py::test_a_project_link_answers_its_view_to_an_administrator_only
============================== 1 passed in 1.98s ===============================
```

```
============================== 1 passed in 1.97s ===============================
```

```
============================== 1 passed in 1.98s ===============================
```

## Reasons

- **Tests the item.** A project link answers its view to an administrator only.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and the real gate; the AST tests read the repository's own route files; nothing of the gate mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals and the gate's own constant, not values computed.
- **Fails on the break.** With the break (a project link answers its view of the linked people to anyone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/143 on voc-lead's carry of voc-mp-b's 8b1d68020 as 7.235.00 (tree 30c36c4a, at 1d3340636), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/194 on voc-lead's carry of the email probes as 7.276.00 (tree 74215924, at 33fa45225): its file or one it imports changed (the participants routes' non-administrator answers, and the guard's ratchet for participants_routes.py 25 -> 26), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/208 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree 98e55fcb, at 8c628a660): its file or one it imports changed (the asks' new routes and the guard's ratchets), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 15c13dce at 0e0dec2a1a08758359667afb74b4ccca69b7b499 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
