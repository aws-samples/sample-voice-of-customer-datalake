---
item: 7.287.00
test: voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_finished_ask_cannot_be_cancelled_and_a_sending_one_cannot_be_deleted
digest: 73a24a8525c9a96952642021f907b136a067940b7d3194e25ffcf18079212311
verdict: ACCEPT
evaluator: voc-eval/209
author: voc-mp-e/author
sha: 8c628a660
tree: f94880710f787d8b2a1a597283aa2052781fbc1d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An ask's sender (or an administrator) can cancel it while it is queued or sending: the send job reads the ask before each email, stops before the next one and settles what is still queued cancelled, and a cancel always stands over the job's own status write; a finished or cancelled ask can be deleted (its recipients, mirrors and RESPONSE tokens removed, every UNSUB token kept, one tombstone that a retry never overwrites, nothing recreated by a late write), a sending or still-settling one cannot; `dry_run: true` on the ask's POST (an administrator's; anyone else's a 403) runs every check and writes and sends nothing; a delete's record is an AUDIT#delete row written once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_finished_ask_cannot_be_cancelled_and_a_sending_one_cannot_be_deleted
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8c628a660, the carry's base.

## Break

A finished ask's cancel is refused as ask_sending (the delete's code), not ask_finished.

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -373,7 +373,7 @@
     table = _table()
     event = _event()
     if ask.get('status') not in CANCELLABLE or not cancel_ask(table, ask_id, get_caller_subject(event)):
-        raise ConflictError('ask_finished')
+        raise ConflictError('ask_sending')
     logger.info('Ask cancelled', extra={'ask_id': ask_id})
     view = ask_view(get_ask(table, ask_id) or ask)
     if not may_read_participants(event):
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py F           [100%]
voc-datalake/lambda/api/test/test_participants_ask_cancel.py:100: in test_a_finished_ask_cannot_be_cancelled_and_a_sending_one_cannot_be_deleted
E   AssertionError: assert (409, 'ask_sending') == (409, 'ask_finished')
E     
E     At index 1 diff: 'ask_sending' != 'ask_finished'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_participants_ask_cancel.py::test_a_finished_ask_cannot_be_cancelled_and_a_sending_one_cannot_be_deleted
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `participants_ask_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_ask_cancel.py .           [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A finished ask cannot be cancelled and a sending one cannot be deleted.
- **Real path.** The real participants ask routes, store and send job (`participants_ask_routes.py`, `participants_asks.py`, `participants_send.py`) through the API handler and the job's handler, over the suite's tables and SES stub; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, codes, counts and rows are the test's literals over its own ask, not values computed.
- **Fails on the break.** With the break (a finished ask's cancel is refused as ask_sending (the delete's code), not ask_finished), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/209 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree f9488071, at 8c628a660), the first record of this test: the Break, Red and Green above are this run's.
