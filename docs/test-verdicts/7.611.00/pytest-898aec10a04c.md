---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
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
@@ -145,7 +145,7 @@
 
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
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:328: in test_a_rerun_of_a_key_keeps_its_first_tombstone
E   AssertionError: assert [{'pk': 'AUDI...': 's3', ...}] == [{'pk': 'AUDI...': 's3', ...}]
E     
E     Left contains one more item: {'pk': 'AUDIT#tombstone#migration_copy', 'sk': 'ws_01MA1XZ7R1ND0SF46KZMKYF56K#silver#48d0d30afb55cdef298f92bc0a36cd4dc1ee02553b2008f6c4bcb7cb34deed50', 'source': 'migration_copy', 'store': 's3', ...}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_rerun_of_a_key_keeps_its_first_tombstone
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

- **Tests the item.** A rerun of a key keeps its first tombstone.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the copy tombstone's HMAC also covers the current time, so a rerun writes a second tombstone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
