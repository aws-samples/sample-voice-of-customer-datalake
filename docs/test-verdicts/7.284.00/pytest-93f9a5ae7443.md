---
item: 7.284.00
test: voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_a_widened_read_is_bounded_in_bytes_and_refused_whole[one-byte-over]
digest: 5e662646c344fd9441a7107c24af803c84f9fac4e24327f9ba24a133c2b176da
verdict: ACCEPT
evaluator: voc-eval/204
author: voc-mp-b/author
sha: 59c4b8712
tree: 4d22fb4e26b9565d88bdd437f626ed52be81cf0e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Tenets flow's understander reads every package's approved knowledge pack (`read_pack`, the board's `knowledge_packages` and `knowledge` ops): only the Tenets draft task (a step asserting tenets.recorded) may read beyond its own paths, only its run's connection, approved packs only, fenced as data, at most 50 packages listed (saying how many were left out) and 200,000 bytes a pack (refused whole above it); its opening names the packages when its skill offers read_pack; a refusal is said, a board failure raised; no other role has read_pack.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_a_widened_read_is_bounded_in_bytes_and_refused_whole[one-byte-over]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59c4b8712, the carry's base.

## Break

A widened read is not bounded in bytes.

```diff
diff --git a/voc-datalake/lambda/engineering/board/api.py b/voc-datalake/lambda/engineering/board/api.py
--- a/voc-datalake/lambda/engineering/board/api.py
+++ b/voc-datalake/lambda/engineering/board/api.py
@@ -613,7 +613,7 @@
             raise BoardError('invalid', f'"package" is not a package with a knowledge pack: {exc}'[:MAX_TITLE]) from exc
         if pack is None:
             return {'version': None}
-        if widened and len(pack.text.encode()) > MAX_TENETS_PACK_BYTES:
+        if False:
             # (item 4: a widened read is bounded; refused whole, never cut, so the store's fences stay closed)
             raise BoardError('invalid', f'the pack of {package!r} is over the {MAX_TENETS_PACK_BYTES} bytes a Tenets '
                                         'read takes: read another package'[:MAX_TITLE])
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py F    [100%]
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py:129: in test_a_widened_read_is_bounded_in_bytes_and_refused_whole
E   assert 200 == 400
FAILED voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_a_widened_read_is_bounded_in_bytes_and_refused_whole[one-byte-over]
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `api.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py .    [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py .    [100%]
========================= 1 passed, 1 warning in 1.36s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py .    [100%]
========================= 1 passed, 1 warning in 1.91s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A widened read is bounded in bytes and refused whole.
- **Real path.** The real board API (`engineering/board/api.py`), the harness's knowledge tool and opening (`runtime/harness/knowledge_tools.py`, `converse_loop.py`), its board client and role table, over the suite's board store and transports; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, listings and texts are the test's literals over its own board and packs, not values computed.
- **Fails on the break.** With the break (a widened read is not bounded in bytes), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/204 on voc-lead's carry of voc-mp-b's f2a9da2ab as 7.284.00 (tree 4d22fb4e, at 59c4b8712), the first record of this test: the Break, Red and Green above are this run's.
