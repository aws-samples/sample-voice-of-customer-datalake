---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_newest_version_is_the_latest_dated_and_none_when_any_is_undated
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_newest_version_is_the_latest_dated_and_none_when_any_is_undated
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The oldest version's time is taken as the newest. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -182,1 +182,1 @@
-    return max(times) if times and len(times) == len(versions) else None
+    return min(times) if times and len(times) == len(versions) else None  # voc-eval2 break
```

## Red

```
___ test_the_newest_version_is_the_latest_dated_and_none_when_any_is_undated ___
<scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py:167: in test_the_newest_version_is_the_latest_dated_and_none_when_any_is_undated
    assert newest_version(_versions(COPIED, datetime(2026, 12, 1, tzinfo=UTC))) == datetime(2026, 12, 1, tzinfo=UTC)
E   AssertionError: assert datetime.datetime(2026, 11, 2, 9, 0, tzinfo=datetime.timezone.utc) == datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc)
E    +  where datetime.datetime(2026, 11, 2, 9, 0, tzinfo=datetime.timezone.utc) = newest_version([{'Key': 'k', 'LastModified': datetime.datetime(2026, 11, 2, 9, 0, tzinfo=datetime.timezone.utc)}, {'Key': 'k', 'LastModified': datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc)}])
E    +    where [{'Key': 'k', 'LastModified': datetime.datetime(2026, 11, 2, 9, 0, tzinfo=datetime.timezone.utc)}, {'Key': 'k', 'LastModified': datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc)}] = _versions(datetime.datetime(2026, 11, 2, 9, 0, tzinfo=datetime.timezone.utc), datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc))
E    +      where datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc) = datetime(2026, 12, 1, tzinfo=datetime.timezone.utc)
E    +  and   datetime.datetime(2026, 12, 1, 0, 0, tzinfo=datetime.timezone.utc) = datetime(2026, 12, 1, tzinfo=datetime.timezone.utc)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_newest_version_is_the_latest_dated_and_none_when_any_is_undated
============================== 1 failed in 0.65s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_gone_labels.py::test_the_newest_version_is_the_latest_dated_and_none_when_any_is_undated
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the oldest version's time is taken as the newest.).
- **real_path**: it drives the product's own code (gone_labels.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert newest_version(_versions(COPIED, datetime(2026, 12, 1, tzinfo=UTC))) == datetime(2026, 12, 1, tzinfo=UTC)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
