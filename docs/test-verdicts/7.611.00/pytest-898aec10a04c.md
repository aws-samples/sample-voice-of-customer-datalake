---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
digest: e00942d507a66c91d3c119e98b1ad2ea192dc4a87f7f8cd471243e2c29f5bdba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 387aff953
tree: 2bcdc771c35a0abd96996227938679cc687bd7ce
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
@@ -167,7 +167,7 @@
 
 def copy_tombstone_sk(ws: str, family: str, copy: str, secret: str) -> str:
     """The copy's tombstone's sort key: its place and family, and the HMAC of its key under the erasure's secret."""
-    digest = hmac.new(bytes.fromhex(secret), copy.encode(), hashlib.sha256).hexdigest()
+    digest = hmac.new(bytes.fromhex(secret), copy.encode() + datetime.now(UTC).isoformat().encode(), hashlib.sha256).hexdigest()  # voc-eval break
     return f'{ws}#{family}#{digest}'
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:330: in test_a_rerun_of_a_key_keeps_its_first_tombstone
E   AssertionError: assert [{'pk': 'AUDI...': 's3', ...}] == [{'pk': 'AUDI...': 's3', ...}]
E     
E     At index 0 diff: {'pk': 'AUDIT#tombstone#migration_copy', 'sk': 'ws_01MA1XZ7S1HTK3QR6HS01T5TEG#silver#4afa55d1f6f54f0f55f7dfcc0381b116316d55e26d433e4402ae0e0700e8fc1a', 'source': 'migration_copy', 'store': 's3', 'family': 'silver', 'mode': 'erase_gone_copies', 'run_id': 'eg_0123456789ab', 'job_id': 'eg_0123456789ab', 'legal_basis': 'basis', 'deleted_at': '2026-12-17T12:00:00.300196+00:00', '
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.37s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's last two (at 387aff953, tree 2bcdc771), for its own evaluator, voc-eval2: train carry of voc-mp-d's last two edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
