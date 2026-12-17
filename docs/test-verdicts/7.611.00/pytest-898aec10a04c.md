---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
digest: 0e44dfe06e5aee461ea998a8e34ae224f3cd530c5dbfefcbfc1ea45104669c06
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: ab314f6812627aaad5376a2c10408a43b9527db3
tree: 7f93c54a69506de54aa49d11650de9d2bd8c578e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
```



## Break

The copy tombstone's HMAC also covers the current time, so a rerun writes a second tombstone.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -166,5 +166,5 @@
 
 def copy_tombstone_sk(ws: str, family: str, copy: str, secret: str) -> str:
     """The copy's tombstone's sort key: its place and family, and the HMAC of its key under the erasure's secret."""
-    digest = hmac.new(bytes.fromhex(secret), copy.encode(), hashlib.sha256).hexdigest()
+    digest = hmac.new(bytes.fromhex(secret), copy.encode() + datetime.now(UTC).isoformat().encode(), hashlib.sha256).hexdigest()  # voc-eval break
     return f'{ws}#{family}#{digest}'
```

## Red

```
_______________ test_a_rerun_of_a_key_keeps_its_first_tombstone ________________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:330: in test_a_rerun_of_a_key_keeps_its_first_tombstone
    assert _copy_tombstones(aws) == first
E   AssertionError: assert [{'pk': 'AUDI...': 's3', ...}] == [{'pk': 'AUDI...': 's3', ...}]
E     
E     Left contains one more item: {'pk': 'AUDIT#tombstone#migration_copy', 'sk': 'ws_01MA1XZ816NA6FJ23S3RY0T4DM#silver#f415856aebb417e5fdd4c32312d88cc32176ee6a02d7ef1f80e2b8fbeb2f0bbd', 'source': 'migration_copy', 'store': 's3', ...}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
============================== 1 failed in 0.96s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

```
============================== 1 passed in 0.93s ===============================
```

## Reasons

- **Tests the item.** A rerun of a key keeps its first tombstone.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the copy tombstone's HMAC also covers the current time, so a rerun writes a second tombstone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
