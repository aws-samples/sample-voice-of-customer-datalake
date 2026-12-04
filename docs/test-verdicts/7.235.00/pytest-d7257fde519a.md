---
item: 7.235.00
test: voc-datalake/lambda/api/test/test_participants_read_gate.py::test_an_administrator_reads_every_participants_route
digest: f0988fff5e8ded5fb9938b0b7394d74d3490f2d8ec660e8510f157f287357fc4
verdict: ACCEPT
evaluator: voc-eval/216
author: voc-mp-b/author
sha: 8d7e16989
tree: 42351483162fafede37b7c9b7a3e76aeee43a4ac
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_read_gate.py::test_an_administrator_reads_every_participants_route
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1d3340636, the carry's base.

## Break

The read gate refuses everyone, an administrator too.

```diff
diff --git a/voc-datalake/lambda/shared/participants_access.py b/voc-datalake/lambda/shared/participants_access.py
--- a/voc-datalake/lambda/shared/participants_access.py
+++ b/voc-datalake/lambda/shared/participants_access.py
@@ -49,7 +49,7 @@
 def require_participants_reader(event: dict[str, Any]) -> None:
     """Refuse a caller who may not read the deployment's participants: anyone but a deployment administrator
     (``AuthorizationError``, a 403 with ``PARTICIPANTS_ADMIN_ONLY``)."""
-    if not api.is_admin(event):
+    if True:
         raise AuthorizationError(PARTICIPANTS_ADMIN_ONLY)
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py F            [100%]
voc-datalake/lambda/api/test/test_participants_read_gate.py:59: in test_an_administrator_reads_every_participants_route
E   AssertionError: /participants/lists
E   assert 403 == 200
FAILED voc-datalake/lambda/api/test/test_participants_read_gate.py::test_an_administrator_reads_every_participants_route
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `participants_access.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_read_gate.py .            [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An administrator reads every participants route.
- **Real path.** The real engagement handler (`engagement_handler.lambda_handler` and the suite's `call`) over the moto world of the engagement fixtures, with the real participants routes and the real gate; the AST tests read the repository's own route files; nothing of the gate mocked.
- **Not a tautology.** The expected statuses, refusal and stored rows are the test's literals and the gate's own constant, not values computed.
- **Fails on the break.** With the break (the read gate refuses everyone, an administrator too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/143 on voc-lead's carry of voc-mp-b's 8b1d68020 as 7.235.00 (tree 30c36c4a, at 1d3340636), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/194 on voc-lead's carry of the email probes as 7.276.00 (tree 74215924, at 33fa45225): its file or one it imports changed (the participants routes' non-administrator answers, and the guard's ratchet for participants_routes.py 25 -> 26), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/208 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree 98e55fcb, at 8c628a660): its file or one it imports changed (the asks' new routes and the guard's ratchets), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
