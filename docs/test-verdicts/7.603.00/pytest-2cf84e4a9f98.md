---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_first_covering_run_by_its_start_is_the_one_named
digest: 575fff54a97fa9288d113bd46b2a9fa6558d88788bc68796ce0e16034dc4c92d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_first_covering_run_by_its_start_is_the_one_named
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The latest covering run is named instead of the first by its start. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -175,1 +175,1 @@
-    return min(covering, key=lambda run: run.started) if covering else None
+    return max(covering, key=lambda run: run.started) if covering else None  # voc-eval2 break
```

## Red

```
__________ test_the_first_covering_run_by_its_start_is_the_one_named ___________
<scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py:154: in test_the_first_covering_run_by_its_start_is_the_one_named
    assert run_covering([RUN, later], RAW, COPIED) is RUN
E   AssertionError: assert SourceRun(prefixes=('raw/web/', 'silver/web/'), started=datetime.datetime(2026, 12, 12, 0, 0, tzinfo=datetime.timezone.utc), cover={'pk': 'later'}) is SourceRun(prefixes=('raw/web/', 'silver/web/'), started=datetime.datetime(2026, 12, 10, 0, 0, tzinfo=datetime.timezone.utc), cover={'pk': 'AUDIT#retention'})
E    +  where SourceRun(prefixes=('raw/web/', 'silver/web/'), started=datetime.datetime(2026, 12, 12, 0, 0, tzinfo=datetime.timezone.utc), cover={'pk': 'later'}) = run_covering([SourceRun(prefixes=('raw/web/', 'silver/web/'), started=datetime.datetime(2026, 12, 10, 0, 0, tzinfo=datetime.timezon...', 'silver/web/'), started=datetime.datetime(2026, 12, 12, 0, 0, tzinfo=datetime.timezone.utc), cover={'pk': 'later'})], 'raw/web/2026/01/01/msg_1/0123456789abcdef.json', datetime.datetime(2026, 11, 2, 9, 0, tzinfo=datetime.timezone.utc))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_first_covering_run_by_its_start_is_the_one_named
============================== 1 failed in 0.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_first_covering_run_by_its_start_is_the_one_named
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the latest covering run is named instead of the first by its start.).
- **real_path**: it drives the product's own code (gone_labels.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert run_covering([RUN, later], RAW, COPIED) is RUN
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
