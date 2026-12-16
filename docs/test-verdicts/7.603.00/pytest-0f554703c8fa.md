---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_an_expiry_that_is_not_a_number_counts_as_live_and_a_set_off_its_shape_is_not_read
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_an_expiry_that_is_not_a_number_counts_as_live_and_a_set_off_its_shape_is_not_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

An entry whose expiry is not a whole number is skipped instead of counted, so quiescence calls the relay quiet on a guess. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_quiet.py
+++ b/voc-datalake/scripts/workspaces/migration_quiet.py
@@ -182,1 +182,1 @@
-               if isinstance(expires, bool) or not isinstance(expires, (int, Decimal)) or expires > epoch)
+               if isinstance(expires, (int, Decimal)) and not isinstance(expires, bool) and expires > epoch)  # voc-eval2 break
```

## Red

```
_ test_an_expiry_that_is_not_a_number_counts_as_live_and_a_set_off_its_shape_is_not_read _
<scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py:58: in test_an_expiry_that_is_not_a_number_counts_as_live_and_a_set_off_its_shape_is_not_read
    assert quiet.voice_sessions_live(_live({'s1': 'soon', 's2': True}), NOW) == 2
E   AssertionError: assert 0 == 2
E    +  where 0 = <function voice_sessions_live at 0xf42452aea8d0>(<shared.test.test_migration_quiet_voice._Aggregates object at 0xf42452dcd010>, datetime.datetime(2026, 12, 14, 22, 0, tzinfo=datetime.timezone.utc))
E    +    where <function voice_sessions_live at 0xf42452aea8d0> = <module 'migration_quiet' from '<scratch>/voc-datalake/scripts/workspaces/migration_quiet.py'>.voice_sessions_live
E    +    and   <shared.test.test_migration_quiet_voice._Aggregates object at 0xf42452dcd010> = _live({'s1': 'soon', 's2': True})
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_an_expiry_that_is_not_a_number_counts_as_live_and_a_set_off_its_shape_is_not_read
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_quiet_voice.py::test_an_expiry_that_is_not_a_number_counts_as_live_and_a_set_off_its_shape_is_not_read
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (an entry whose expiry is not a whole number is skipped instead of counted, so quiescence calls the relay quiet on a guess.).
- **real_path**: it drives the product's own code (migration_quiet.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: the test's own `assert quiet.voice_sessions_live(_live({'s1': 'soon', 's2': True}), NOW) == 2` receives 0.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
