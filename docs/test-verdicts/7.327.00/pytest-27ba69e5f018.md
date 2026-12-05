---
item: 7.327.00
test: voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_malformed_carried_position_fails_the_step[three-keys]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_malformed_carried_position_fails_the_step[three-keys]'
```

## Break

A carried position taken unchecked: `start = checked_position(carried)` made `start = carried`. In my scratch tree at the train's landing-fixes commit (3a35cad73, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/participants.py b/voc-datalake/lambda/jobs/retention/participants.py
index 8836c0d18..107db8615 100644
--- a/voc-datalake/lambda/jobs/retention/participants.py
+++ b/voc-datalake/lambda/jobs/retention/participants.py
@@ -382,7 +382,7 @@ class ParticipantEraser:
     def _asks_page(self, carried: object) -> dict[str, Any]:
         """One page of the asks' listing from ``carried`` (the module docstring): each ask whose sender's address is
         the erased one recorded, then cleared; the cursor's part for the next step (where it starts, whether done)."""
-        start = checked_position(carried)
+        start = carried
         resume: dict[str, Any] = {'ExclusiveStartKey': start} if start else {}
         # (the job's own scope, the deployment's here: a workspace's view would refuse the deployment's listing)
         page = table_view(job_scope(self._run), self._participants).query(
```

## Red

The test file run on this break (5 of 101 red: every malformed case); this test's section, red at its own assertion:

```
_ TestTheAsksSenders.test_a_malformed_carried_position_fails_the_step[three-keys] _
voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py:409: in test_a_malformed_carried_position_fails_the_step
    with pytest.raises(ValueError, match="asks' listing"):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE ValueError

FAILED voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py::TestTheAsksSenders::test_a_malformed_carried_position_fails_the_step[three-keys]
======================== 5 failed, 96 passed in 24.34s =========================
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

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.34s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_participant_erasure.py .    [100%]

============================== 1 passed in 0.34s ===============================
```

## Reasons

A carried position of the wrong shape fails the step (ValueError), never starts a query at it. Red when the position is taken unchecked.
