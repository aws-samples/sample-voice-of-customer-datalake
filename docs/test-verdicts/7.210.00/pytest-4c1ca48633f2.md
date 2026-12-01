---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_marked_pack_json_off_its_shape_reads_without_the_bad_marks
digest: daff918012b6bba3a2ff52bb865c01443d4259f2b28255a954b2be7fbdbdebb4
verdict: ACCEPT
evaluator: voc-eval/111
author: voc-mp-b/author
sha: c86d8cde6
tree: 881b447345982b26a0e5c8eb368eef79cfa831fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A knowledge-base refresh's draft shows what it kept and dropped, for the approver only: a kept document names the version and commit its claims come from (carried through each refresh that keeps it again); a document learned again lists the previous version's machine claims it did not find again, under 'Dropped since version N' (never a person's edit, never a claim found again but flagged); a kept citation the refresh's commit no longer holds (a deleted file, a line past its end, checked against the run's files, within read bounds, the package's own paths only) is marked in its footnote. The marks survive pack.json (malformed ones dropped) and an edit, and none of it is in what agents receive.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_marked_pack_json_off_its_shape_reads_without_the_bad_marks
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

`kept` entries of any kind are read back, not only a document kind's.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -350,7 +350,7 @@
     """``pack.json``'s ``kept`` back, each well-formed entry of a document kind (the rest dropped)."""
     kept: dict[str, Origin] = {}
     for kind, origin in (raw.items() if isinstance(raw, dict) else ()):
-        if kind in KINDS and isinstance(origin, dict):
+        if isinstance(origin, dict):
             version, built_from = _version(origin.get('version')), origin.get('built_from')
             if version and isinstance(built_from, str):
                 kept[kind] = Origin(version, built_from[:64])
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py F    [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py:135: in test_a_marked_pack_json_off_its_shape_reads_without_the_bad_marks
E   AssertionError: assert ({'nonsense':...web/x.ts:1',)) == ({}, (), ('pa...web/x.ts:1',))
E     
E     At index 0 diff: {'nonsense': Origin(version=1, built_from='aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa')} != {}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_a_marked_pack_json_off_its_shape_reads_without_the_bad_marks
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A pack.json whose marks are off their shape reads without the bad marks.
- **Real path.** The real `reduce_package`, `render`, `apply_edits` and pack.json round trip over the test's literal notes; nothing mocked.
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With any kind read, the nonsense entry stays (line 135).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
