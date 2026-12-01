---
item: 7.207.00
test: voc-datalake/lambda/engineering/codekb/test/test_reader.py::test_a_db_with_an_extra_trigger_is_refused
digest: 4e33a31c6b428f779342d57e32e05f396d9111d9147a381ca2bca19f35dc0afc
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 6f7c469d0
tree: 1a457cf716380d53d74b376141f33305a132bb79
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

Every run below is this command, run from the root of a scratch tree at 6f7c469d0 (the staged change's base) whose
`voc-datalake/lambda` was made equal to the staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point
into that tree (`<scratch>`). `-p no:xdist` and `-rA` were added, and the author's test-only tree-sitter wheels were
put on `PYTHONPATH`. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The schema check no longer counts an extra trigger, in the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/codekb/schema.py
+++ b/voc-datalake/lambda/engineering/codekb/schema.py
@@ -105,1 +105,2 @@
-    problems += [f'unexpected {kind} {name}' for kind, name, _table, _sql in sorted(found - _REQUIRED - _STATS)]
+    problems += [f'unexpected {kind} {name}' for kind, name, _table, _sql in sorted(found - _REQUIRED - _STATS)
+                 if kind != 'trigger']
```

## Red

```
__________________ test_a_db_with_an_extra_trigger_is_refused __________________
<scratch>/voc-datalake/lambda/engineering/codekb/test/test_reader.py:38: in test_a_db_with_an_extra_trigger_is_refused
E   Failed: DID NOT RAISE KbError
FAILED <scratch>/voc-datalake/lambda/engineering/codekb/test/test_reader.py::test_a_db_with_an_extra_trigger_is_refused
============================== 1 failed in 0.30s ===============================
```

## Green

After `schema.py` was copied back and compared byte-identical to the staged file:

```
PASSED <scratch>/voc-datalake/lambda/engineering/codekb/test/test_reader.py::test_a_db_with_an_extra_trigger_is_refused
============================== 1 passed in 0.26s ===============================
```

```
============================== 1 passed in 0.26s ===============================
```

```
============================== 1 passed in 0.25s ===============================
```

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
