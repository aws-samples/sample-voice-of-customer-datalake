---
item: 7.216.00
test: voc-datalake/lambda/engineering/knowledge/test/test_understand.py::test_a_shard_whose_notes_all_name_the_root_still_drafts_its_package
digest: c25a3989c1171dc651edd14529a0ed4f45ddcf0c42e462b548412f04065fdb09
verdict: ACCEPT
evaluator: voc-eval/121
author: voc-mp-b/author
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A mapper's notes go under its task's package: the board's claim names the map's shard, which the brief takes as a plain repository path only (as do the tool server's environment and a continuation's saved brief), and write_notes writes under it whatever package the model types, saying so when it overrides. In the session path a shard's notes labelled the root `.` are its package's own, while a note citing only code outside the package is still dropped. The run's end logs a mapper task whose notes are not under its package's key, every fanned-out package left with no notes of its own, and a package whose notes were all dropped, with why.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_understand.py::test_a_shard_whose_notes_all_name_the_root_still_drafts_its_package
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 67141373a, the carry's base.

## Break

The mapper's notes are parsed without `root_is_own`: a root-labelled note is the root's, as before the fix.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/mapper.py b/voc-datalake/lambda/engineering/knowledge/mapper.py
--- a/voc-datalake/lambda/engineering/knowledge/mapper.py
+++ b/voc-datalake/lambda/engineering/knowledge/mapper.py
@@ -106,4 +106,4 @@
     answer = model.complete(ModelRequest(agent=f'mapper:{shard.kind}', model_id=MAP_MODEL, system=SYSTEM,
                                          prompt=prompt, max_tokens=MAX_ANSWER_TOKENS))
     # (the shard's notes are its package's own: one labelled the root `.` is attributed to it, 7.216.00)
-    return parse_notes(answer, shard.package, prepared.rules, packages, root_is_own=True)
+    return parse_notes(answer, shard.package, prepared.rules, packages, root_is_own=False)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand.py F      [100%]
voc-datalake/lambda/engineering/knowledge/test/test_understand.py:120: in test_a_shard_whose_notes_all_name_the_root_still_drafts_its_package
E   AssertionError: assert set() == {'Commit mess... src/routes.'}
E     
E     Extra items in the right set:
E     'Reviewers ask for a test with each change.'
E     'Commit messages follow a type(scope) prefix.'
E     'Routes live under src/routes.'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_understand.py::test_a_shard_whose_notes_all_name_the_root_still_drafts_its_package
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `mapper.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand.py .      [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand.py .      [100%]
========================= 1 passed, 1 warning in 0.58s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_understand.py .      [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** In the session path, a package whose shards' notes all say `.` is still drafted with them as its own.
- **Real path.** The real session-path Understand (`understand_package`: `map_shard`, `parse_notes`, the reduce and the pack store) over moto, with the suite's recorded model.
- **Not a tautology.** The expected packages, keys, claims and log fields are the test's own literals, not values the code computed.
- **Fails on the break.** With the break (the mapper's notes are parsed without `root_is_own`: a root-labelled note is the root's, as before the fix.), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/121 on the carry of voc-mp-b's 120c2b530 as 7.216.00 (tree e02d94ed, at 67141373a), the first record of this test: the Break, Red and Green above are this run's.
