---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_the_agents_render_has_no_approver_only_part_and_an_unmarked_one_is_the_same_bytes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_the_agents_render_has_no_approver_only_part_and_an_unmarked_one_is_the_same_bytes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

The agents' render keeps the kept line.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -237,7 +237,7 @@
     lines = [f'# {TITLES[kind]}: {name}', '']
     if kind == 'architecture' and pack.packages:
         lines += ['## Packages', '', *_package_table(pack.packages)]
-    origin = pack.kept.get(kind) if review else None
+    origin = pack.kept.get(kind)
     if origin is not None:
         commit = f'commit `{origin.built_from[:12]}`' if SHA.fullmatch(origin.built_from) else 'an unknown commit'
         lines += [(f'_Kept from version {origin.version} (built from {commit}): this refresh learned nothing new '
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py F    [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py:164: in test_the_agents_render_has_no_approver_only_part_and_an_unmarked_one_is_the_same_bytes
E   assert False
E    +  where False = all(<generator object test_the_agents_render_has_no_approver_only_part_and_an_unmarked_one_is_the_same_bytes.<locals>.<genexpr> at 0xf4698734f4c0>)
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py::test_the_agents_render_has_no_approver_only_part_and_an_unmarked_one_is_the_same_bytes
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_marks.py .    [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The agents' render has no approver-only part, and an unmarked pack renders the same bytes either way.
- **Real path.** The real `reduce_package`, `render`, `apply_edits` and pack.json round trip over the test's literal notes; nothing mocked.
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the kept line in, the agents' text has it (line 164).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
