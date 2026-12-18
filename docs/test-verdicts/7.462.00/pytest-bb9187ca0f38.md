---
item: 7.462.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnotherPersonsAgent::test_a_stale_username_of_the_person_beside_it_is_removed_and_it_stays_on
digest: 8275d1f7c7af7cc3b86d452a923044bcf681b9d33df3fa2d408a94d4d3d250c6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-j/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnotherPersonsAgent::test_a_stale_username_of_the_person_beside_it_is_removed_and_it_stays_on
```

## Break

In `voc-datalake/lambda/jobs/retention/person_fields.py`, `matched[('owner_username',)] = str(row['owner_username'])` became `pass  # voc-eval3 break`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index fa9e8ca31..467858e4a 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -289,7 +289,7 @@
     matched = _matched_paths(row, people, usernames)
     owner = _owner_read(row, people, usernames)
     if owner is None and row.get('sk') == META_SK and _names_the_person(row.get('owner_username'), (), usernames):
-        matched[('owner_username',)] = str(row['owner_username'])
+        pass  # voc-eval3 break
     if not matched and owner is None:
         return
     started()
```

## Red

```
_ TestAnotherPersonsAgent.test_a_stale_username_of_the_person_beside_it_is_removed_and_it_stays_on _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py:159: in test_a_stale_username_of_the_person_beside_it_is_removed_and_it_stays_on
    assert (meta['enabled'], meta['owner_sub'], 'owner_username' in meta) == (True, blake, False)
E   AssertionError: assert (True, '72e58...2522ef', True) == (True, '72e58...522ef', False)
E     
E     At index 2 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnotherPersonsAgent::test_a_stale_username_of_the_person_beside_it_is_removed_and_it_stays_on
============================== 1 failed in 1.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnotherPersonsAgent::test_a_stale_username_of_the_person_beside_it_is_removed_and_it_stays_on
============================== 1 passed in 1.37s ===============================
```

```
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.38s ===============================
```

## Reasons

An agent once enabled by the person as an engineering agent, then given another owner by hand: it runs as its ``owner_sub``, so only the person's leftover ``owner_username`` goes. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 30's frozen sha (5a86bab0d) with voc-mp-k's landing fix staged (tree ad970e4a): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
