---
item: 7.276.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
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

For anyone but a deployment administrator, a participants write never tells whether an email is already one of the deployment's people: a person's add answers 201 with what was sent (never the 409); a list's members and a project's link answer how many went ahead and what was refused; the address, its fields and the external rule are checked before the lookup; an ask naming lists answers no counts and is capped on the people named. An administrator's answers are unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1f718b081, the carry's base.

## Break

A non-administrator's ask naming a list keeps its counts.

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -248,7 +248,7 @@
 def _shown(view: dict[str, Any], body: Mapping[str, Any], admin: bool) -> dict[str, Any]:
     """An ask's view as its caller is answered it: without ``counts`` for anyone but an administrator when it names
     lists (the email probes: a count of a list's members is a read of the deployment's participants)."""
-    if body.get('list_ids') and not admin:
+    if False:
         view.pop('counts', None)
     return view
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py F         [100%]
voc-datalake/lambda/api/test/test_participants_email_probes.py:140: in test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
E   AssertionError: assert 'counts' not in {'ask_id': 'ask_b0b668f558c64207', 'subject': 'Your opinion', 'message': 'Tell us more.', 'link': {'kind': 'form', 'form_id': 'form-1', 'url': 'https://abc123.execute-api.us-east-1.amazonaws.com/v1/feedback-forms/form-1/iframe'}, ...}
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `participants_ask_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.75s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A new ask naming a list answers no count to a non administrator.
- **Real path.** The real participants routes (`shared/participants_routes.py`, `participants_ask_routes.py`), the intake, the store and the send's charge through the API handler, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses and bodies are the test's literals over its own fixtures (a known and a new address), not values computed.
- **Fails on the break.** With the break (a non-administrator's ask naming a list keeps its counts), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree 02093e81, at 1f718b081): its file and the rules it holds moved (the follow-ups moved the checks before the lookup into the intake). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/201 on voc-lead's carry of voc-mp-e's 7.276.00 follow-ups as 7.281.00 (tree a27be7a5, at 1f718b081): its file and the rules it holds moved (the follow-ups moved the checks before the lookup into the intake). The Break, Red and Green above are this run's. Recorded again on a27be7a5 after the landing lint fixes in its file (the same breaks).
- **Re-recorded** by voc-eval/205 on voc-lead's carry of voc-mp-e's person-id refusal as 7.285.00 (tree c4cf51c0, at 5a0546dd9): its file changed (a person id refused to anyone but an administrator), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/206 on 7.285.00's landing tree a42ed61b (at 5a0546dd9): its file changed (the landing review's new test beside it), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/211 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 738d33ed, at d3f02b10e): its file or one it imports changed (the participants routes, asks and send job of the follow-ups), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/212 on voc-lead's carry of voc-mp-e's follow-ups-2 as 7.289.00 (tree 97b4b770, at d3f02b10e): its file changed with voc-lead's landing lint fixes, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/213 on voc-lead's carry of voc-mp-e's follow-ups-3 as 7.290.00 (tree 4aca36de, at 03eb5bfa5): its file or one it imports changed (the by-id writes on the admin gate, the skip's charge inlined, four tests made to say what they mean), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/216 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree 42351483, at 8d7e16989): its file or one it imports changed (a list anyone else names must be their own), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.329.00 (list-owner-2) changed test_participants_email_probes.py (three new tests and their helpers), so this test's digest moved; its assertions are unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.276.00, for its own evaluator, as voc-lead split train 28's moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.276.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
