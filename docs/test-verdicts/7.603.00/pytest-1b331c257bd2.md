---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_quiescence_names_a_live_voice_call_and_a_set_it_could_not_read
digest: b0ac7244aaf4f97dac08b752d3ac104729f5b9427b3c4f2cf8d9f824480d54d7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_quiescence_names_a_live_voice_call_and_a_set_it_could_not_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The voice relay's calls are no longer a kind of work, so quiescence never names them and the freeze would not wait for a live call. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -96,2 +96,1 @@
-               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs', 'engineering_runs',
-               'voice_sessions')
+               'reprocess', 'runs', 'executions', 'import_files', 'scheduled_runs', 'job_runs', 'engineering_runs')  # voc-eval2 break
```

## Red

```
_____ test_quiescence_names_a_live_voice_call_and_a_set_it_could_not_read ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py:64: in test_quiescence_names_a_live_voice_call_and_a_set_it_could_not_read
    assert quiet.work_verdict({**counts, 'voice_sessions': 1}) == (False, 'running: voice_sessions: 1')
E   AssertionError: assert (True, 'nothi...ring_runs 0)') == (False, 'runn..._sessions: 1')
E     
E     At index 0 diff: True != False
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_quiescence_names_a_live_voice_call_and_a_set_it_could_not_read
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_quiescence_names_a_live_voice_call_and_a_set_it_could_not_read
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the voice relay's calls are no longer a kind of work, so quiescence never names them and the freeze would not wait for a live call.).
- **real_path**: it drives the product's own code (migration_quiet.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own `assert quiet.work_verdict({**counts, 'voice_sessions': 1}) == (False, 'running: voice_sessions: 1')` receives a quiet verdict.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
