---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_a_call_still_live_counts_and_one_whose_stream_expired_does_not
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_a_call_still_live_counts_and_one_whose_stream_expired_does_not
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A voice call whose stream expires exactly now still counts as live, so quiescence waits on a call that has ended. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -182,1 +182,1 @@
-               if isinstance(expires, bool) or not isinstance(expires, (int, Decimal)) or expires > epoch)
+               if isinstance(expires, bool) or not isinstance(expires, (int, Decimal)) or expires >= epoch)  # voc-eval2 break
```

## Red

```
_____ test_a_call_still_live_counts_and_one_whose_stream_expired_does_not ______
<scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py:48: in test_a_call_still_live_counts_and_one_whose_stream_expired_does_not
    assert quiet.voice_sessions_live(aggregates, NOW) == 1
E   AssertionError: assert 2 == 1
E    +  where 2 = <function voice_sessions_live at 0xedac93e07740>(<shared.test.test_migration_quiet_voice._Aggregates object at 0xedac93ed9a90>, datetime.datetime(2026, 12, 14, 22, 0, tzinfo=datetime.timezone.utc))
E    +    where <function voice_sessions_live at 0xedac93e07740> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.voice_sessions_live
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_a_call_still_live_counts_and_one_whose_stream_expired_does_not
============================== 1 failed in 0.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_a_call_still_live_counts_and_one_whose_stream_expired_does_not
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.43s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a voice call whose stream expires exactly now still counts as live, so quiescence waits on a call that has ended.).
- **real_path**: it drives the product's own code (migration_quiet.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own `assert quiet.voice_sessions_live(aggregates, NOW) == 1` receives 2.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
