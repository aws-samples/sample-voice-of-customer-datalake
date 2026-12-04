---
item: 7.281.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
digest: 5ba26be6fca566ba7324c79ab04a9eb91acba5ad8f6d5a28fce8db0afe5f775d
verdict: ACCEPT
evaluator: voc-eval/216
author: voc-mp-e/author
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

7.276.00's email-probe follow-ups: an ask naming a list another user made is answered as an unknown list; `accepted` counts a person id and its own address apart, as any two; a capped sender's skipped (unsubscribed) recipient is charged on their own count, as an emailed one is.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

An ask naming another user's list is taken (its size measurable against the sender's cap).

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -213,8 +213,7 @@
     list_ids = id_list(body.get('list_ids'), 'list_ids', LIST_PREFIX, MAX_LIST_IDS)
     person_ids = id_list(body.get('person_ids'), 'person_ids', PERSON_PREFIX, MAX_RECIPIENTS)
     lists = get_lists(table, list_ids, workspace=None)
-    if len(lists) != len(list_ids) or (owner is not None and any(item.get('created_by') != owner
-                                                                 for item in lists.values())):
+    if len(lists) != len(list_ids):
         raise NotFoundError(LIST_NOT_FOUND)
     ordered: dict[str, None] = {}
     for list_id in list_ids:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py F         [100%]
voc-datalake/lambda/api/test/test_participants_email_probes.py:176: in test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
E   AssertionError: assert (400, {'succe..._recipients'}) == (404, {'succe...t not found'})
E     
E     At index 0 diff: 400 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `participants_ask_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An ask naming another users list is answered as an unknown list.
- **Real path.** The real participants routes (`shared/participants_routes.py`, `participants_ask_routes.py`), the intake, the store and the send's charge through the API handler, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses and bodies are the test's literals over its own fixtures (a known and a new address), not values computed.
- **Fails on the break.** With the break (an ask naming another user's list is taken (its size measurable against the sender's cap)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree 02093e81, at 1f718b081): the first record of this test. The Break, Red and Green above are this run's.
- **Judged** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree a27be7a5, at 1f718b081): the first record of this test. The Break, Red and Green above are this run's. Recorded again on a27be7a5 after the landing lint fixes in its file (the same breaks).
- **Re-recorded** by voc-eval/205 on voc-lead's carry of voc-mp-e's person-id refusal as 7.285.00 (tree c4cf51c0, at 5a0546dd9): its file changed (a person id refused to anyone but an administrator), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/206 on 7.285.00's landing tree a42ed61b (at 5a0546dd9): its file changed (the landing review's new test beside it), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
