---
item: 7.277.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_the_mock_shows_the_rewordings_line_the_runtime_writes
digest: a8d748d34e397fd8e6d455a4999e262f5c1feaa9d58ee1fa2b976c5c1cd3695d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

No flag's guidance in an engineering knowledge draft tells the approver to edit a claim (a draft is approved or rejected, never edited): the "differs" heading says approving applies the rest of the draft and keeps the version's claim as it is, and rejecting applies nothing; the rewordings' line says the kept claim stands when approved and the new wording is not applied; the dev mock shows the same line.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_the_mock_shows_the_rewordings_line_the_runtime_writes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b36240827, the carry's base.

## Break

The rewordings' line tells the approver to edit the kept claim to the new wording again.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -654,8 +654,8 @@
 #: people and read by no refresh, so the help offers nothing a rejection cannot do).
 REWORDED: Final = '## Said again in other words by this refresh (not applied)'
 #: (it says what the rule cannot: a word swapped for its contrary reads as a rewording, so the approver checks)
-REWORDED_HELP: Final = ('_Check that the two say the same. The kept claim stands when you approve; the new wording '
-                        'is not applied._')
+REWORDED_HELP: Final = ('_Check that the two say the same. The kept claim stands; to use the new wording instead, '
+                        'edit the kept claim to it._')
 
 
 def _package_table(packages: Sequence[Package]) -> list[str]:
```

## Red

```
__________ test_the_mock_shows_the_rewordings_line_the_runtime_writes __________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py:73: in test_the_mock_shows_the_rewordings_line_the_runtime_writes
    assert REWORDED_HELP in shown
E   assert '_Check that the two say the same. The kept claim stands; to use the new wording instead, edit the kept claim to it._' in "// A repository's knowledge pack, its tenets and the pull request of the approved docs (7.52.00;\n// lambda/shared/ag...route.answer());\n  else shared.collectJson(req, res, (body) => send(...route.body(body ?? {})));\n  return true;\n}\n"
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_the_mock_shows_the_rewordings_line_the_runtime_writes
============================== 1 failed in 0.35s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_the_mock_shows_the_rewordings_line_the_runtime_writes
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** The mock shows the rewordings line the runtime writes.
- **Real path.** The real reducer's guidance (`knowledge/reduce.py` differs_heading and REWORDED_HELP, through the draft it renders) and the dev mock's file it is held to; nothing of the rule under test mocked.
- **Not a tautology.** The expected wording is the test's literals, not text the code under test computed.
- **Fails on the break.** With the break (the rewordings' line tells the approver to edit the kept claim to the new wording again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/196 on voc-lead's carry of voc-mp-b's beedc08dc as 7.277.00 (tree dc2b962b, at b36240827), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.277.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
