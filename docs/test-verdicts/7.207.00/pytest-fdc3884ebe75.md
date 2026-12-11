---
item: 7.207.00
test: voc-datalake/lambda/engineering/codekb/test/test_reader.py::test_a_db_with_an_extra_trigger_is_refused
digest: 9a3a5e5273c4698372bad6d6bd683da52e51c21ef933f4c98d7d61ab852a9687
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

KB-2's reader opens a code knowledge base file as untrusted. It refuses one whose `sqlite_schema` is not the KB's own
schema entry for entry: no extra table, trigger, view or index. A planted trigger could otherwise run when the KB is
read or written.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/codekb/test/test_reader.py::test_a_db_with_an_extra_trigger_is_refused
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e60e59184, the carry's base.
`voc-datalake/lambda` was made equal to the staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point
into that tree (`<scratch>`). `-p no:xdist` and `-rA` were added, and the author's test-only tree-sitter wheels were
put on `PYTHONPATH`. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The schema check no longer counts an extra trigger, in the scratch tree:

```diff
diff --git a/voc-datalake/lambda/engineering/codekb/schema.py b/voc-datalake/lambda/engineering/codekb/schema.py
--- a/voc-datalake/lambda/engineering/codekb/schema.py
+++ b/voc-datalake/lambda/engineering/codekb/schema.py
@@ -102,7 +102,8 @@
     """What differs from ``voc-kb/1`` (empty when the file's schema is exactly it)."""
     found = entries(conn)
     problems = [f'missing {kind} {name}' for kind, name, _table, _sql in sorted(_REQUIRED - found)]
-    problems += [f'unexpected {kind} {name}' for kind, name, _table, _sql in sorted(found - _REQUIRED - _STATS)]
+    problems += [f'unexpected {kind} {name}' for kind, name, _table, _sql in sorted(found - _REQUIRED - _STATS)
+                 if kind != 'trigger']
     application_id = conn.execute('PRAGMA application_id').fetchone()[0]
     if application_id != APPLICATION_ID:
         problems.append(f'application_id {application_id:#x}, not {APPLICATION_ID:#x}')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/codekb/test/test_reader.py F             [100%]
voc-datalake/lambda/engineering/codekb/test/test_reader.py:38: in test_a_db_with_an_extra_trigger_is_refused
E   Failed: DID NOT RAISE KbError
FAILED voc-datalake/lambda/engineering/codekb/test/test_reader.py::test_a_db_with_an_extra_trigger_is_refused
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `schema.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/codekb/test/test_reader.py .             [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/codekb/test/test_reader.py .             [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/codekb/test/test_reader.py .             [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a real KB file with one trigger added (one that would delete the `files` rows) is refused by
  `open_kb`, with the trigger named in the error.
- **real_path**: the real `open_kb` and `schema_problems` on a real SQLite file, built by the real indexer and edited
  by the test. Nothing is faked.
- **fails_on_break**: with triggers not counted, the file opens. That is red at the test's `pytest.raises`.
- **not_tautology**: the trigger and the expected message are the test's literals.
- **stable_3x**: three green runs, each alone, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function under the testpaths, with no skip mark. Like the file's others it
  builds its KB with tree-sitter, so the gate's environment needs it (the Mac's install is asked).
- **Re-recorded** by voc-eval/123 on the carry of voc-mp-e's 9f776afc6 as 7.217.01 (tree 862d772b, at e60e59184): the roadmap gate's digest rules changed (G5 takes a module imported from its package; G6 adds the files a test drives), which moved its digest; this test is unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.207.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
