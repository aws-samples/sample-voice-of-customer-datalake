---
item: 7.235.00
test: voc-datalake/lambda/api/test/test_participants_read_gate.py::test_a_persons_edit_answers_the_stored_person_to_an_administrator_only
digest: 95eabe886329901f783ef66150cb7aa3ebf5eda7d26ec8dece9dd99fcbf490da
verdict: ACCEPT
evaluator: voc-eval/208
author: voc-mp-b/author
sha: 8c628a660
tree: 98e55fcb20a621bb151551fb3f5bd5656bb1034c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_read_gate.py::test_a_persons_edit_answers_the_stored_person_to_an_administrator_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1d3340636, the carry's base.

## Break

A person's edit answers the stored person to anyone.

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -297,7 +297,7 @@
     item = update_person(_table(), _person_id(person_id), fields, workspace=None)
     # (the privacy fix, round 1: the stored person, its email and notes among them, is an administrator's to read;
     # anyone else is answered only what they sent)
-    if may_read_participants(_event()):
+    if True:
         return {'person': person_view(item)}
     return {'person': {'person_id': item['person_id'], **fields}}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py F            [100%]
voc-datalake/lambda/api/test/test_participants_read_gate.py:144: in test_a_persons_edit_answers_the_stored_person_to_an_administrator_only
E   AssertionError: assert {'person_id':...ple Air', ...} == {'person_id':...'Example Air'}
E     
E     Omitting 2 identical items, use -vv to show
E     Left contains 11 more items:
E     {'created_at': '2026-12-04T12:00:00.764986+00:00',
E      'created_by': 'admin-sub',
E      'email': 'pat@example.com',
E      'list_ids': [],...
FAILED voc-datalake/lambda/api/test/test_participants_read_gate.py::test_a_persons_edit_answers_the_stored_person_to_an_administrator_only
```

## Green

After `participants_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A persons edit answers the stored person to an administrator only.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and the real gate; the AST tests read the repository's own route files; nothing of the gate mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals and the gate's own constant, not values computed.
- **Fails on the break.** With the break (a person's edit answers the stored person to anyone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/143 on voc-lead's carry of voc-mp-b's 8b1d68020 as 7.235.00 (tree 30c36c4a, at 1d3340636), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/194 on voc-lead's carry of the email probes as 7.276.00 (tree 74215924, at 33fa45225): its file or one it imports changed (the participants routes' non-administrator answers, and the guard's ratchet for participants_routes.py 25 -> 26), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/208 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree 98e55fcb, at 8c628a660): its file or one it imports changed (the asks' new routes and the guard's ratchets), which moved its digest. The Break, Red and Green above are this run's.
