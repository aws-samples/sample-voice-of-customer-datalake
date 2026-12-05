---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
digest: 5afb8fa95139451014b1b96a887e9ffae070e0f327da381b108d506148a58935
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure by email removes the address from the asks its holder sent (7.287.00's follow-up): the deployment's erasure job walks the asks' listing a page a step, records each ask it clears (never the address) and removes the sender's address only while the ask still holds it; an ask still sending sends its later emails without a Reply-To; the erasure panel counts the asks cleared.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
```

## Break

The address compared as stored, not by the guard's rule (any case, spaces around): `guard_address(sender) == self._address` made `sender == self._address` in `jobs/retention/participants.py`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
index 8836c0d18..e7722d584 100644
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -391,7 +391,7 @@ class ParticipantEraser:
             ExpressionAttributeNames={'#k': 'pk', '#sk': 'sk', '#e': SENDER_EMAIL_FIELD}, **resume)
         for row in page.get('Items', []):
             sender = row.get(SENDER_EMAIL_FIELD)
-            if isinstance(sender, str) and guard_address(sender) == self._address:
+            if isinstance(sender, str) and sender == self._address:
                 self._clear_sender(row, sender)
         last = page.get('LastEvaluatedKey')
         return {_ASKS_AFTER: last, _ASKS_DONE: last is None}
```

## Red

The test file run on this break (1 of 101 red, this one); this test's section, red at its own assertion:

```
_ TestTheAsksSenders.test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each _
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:312: in test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
    assert [_sender(people, ask_id) for ask_id in mine] == [None, None]
E   AssertionError: assert [None, 'Partn...@Example.COM'] == [None, None]
E     
E     At index 1 diff: 'Partner.Contact@Example.COM' != None
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_the_deployments_erasure_removes_the_address_from_each_of_its_holders_asks_and_records_each
======================== 1 failed, 100 passed in 20.70s ========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.43s ===============================
```

## Reasons

The release's promise: the real erasure job over moto's tables clears the erased address from each ask whose sender it is, spelled in another case or with spaces too, records each ask cleared (the record naming the ask, the job and the field, not the address) and counts them; other asks keep theirs. Red on the case break: the differently spelled ask keeps the address.
