---
item: 7.279.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
digest: c776afcb47f2ffa7540198c77286cc8d878601aed1b5e5b34e443bbc61259a4a
verdict: ACCEPT
evaluator: voc-eval/203
author: voc-mp-c/author
sha: beef518c6
tree: a31174418d36516f65d33faff1402da71822ab04
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The knowledge findings of the Mac's live run of 7.261.00, fixed: the mapper's skill (v5) writes a worked example only as the cited lines show it; the harness's write_notes requires a subject the knowledge store keeps (a few lower-case words, at most 80 characters and 6 digits, nothing its redaction would take); write_tenets refuses a summary naming a commit that is not the run's (a prefix of the run's commit is its own).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at beef518c6, the carry's base.

## Break

A commit is foreign unless it is the run's whole commit (a prefix of it counts as foreign).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py b/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
@@ -77,7 +77,7 @@
     """(the Mac's live run of 7.261.00: a tenets summary said "the checkout at 90da053", the run's commit being
     8d7711207860) Each commit-like token of ``summary`` that ``commit`` (the run's) does not start with."""
     own = commit.lower()
-    return [token for token in _COMMIT_LIKE.findall(summary) if not own.startswith(token.lower())]
+    return [token for token in _COMMIT_LIKE.findall(summary) if own != token.lower()]
 
 
 def handlers(context: Built, result: Callable[..., Built], record: Record) -> dict[str, Tool]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py:94: in test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
E   AssertionError: assert [['8d77112'],...0da053'], ...] == [[], [], [], ...0da053'], ...]
E     
E     At index 0 diff: ['8d77112'] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
========================= 1 failed, 1 warning in 0.23s =========================
```

## Green

After `tenets_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** 3 a commit is foreign unless the runs commit starts with it.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tenets_tools.py` write_tenets), the knowledge store's reader (`knowledge/notes.py`) and the shipped mapper skill, over the suite's run context; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, kept subjects and commits are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a commit is foreign unless it is the run's whole commit (a prefix of it counts as foreign)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/203 on voc-lead's carry of voc-mp-c's 7e749f7f9 as 7.283.00 (tree a3117441, at beef518c6): its file changed (test_1's rewrite beside it), which moved its digest. The Break, Red and Green above are this run's.
