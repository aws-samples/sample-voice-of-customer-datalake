---
item: 7.277.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_the_mock_shows_the_rewordings_line_the_runtime_writes
digest: 73caadacc29d18d5a5fd72d908908b6cc3a74e2b507554d38665172c57c25ba0
verdict: ACCEPT
evaluator: voc-eval/196
author: voc-mp-b/author
sha: b36240827
tree: dc2b962b389189bf2274e2e880c05d000d70f5fc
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
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py:73: in test_the_mock_shows_the_rewordings_line_the_runtime_writes
E   assert '_Check that the two say the same. The kept claim stands; to use the new wording instead, edit the kept claim to it._' in "// A repository's knowledge pack, its tenets and the pull request of the approved docs (7.52.00;\n// lambda/shared/ag...route.answer());\n  else shared.collectJson(req, res, (body) => send(...route.body(body ?? {})));\n  return true;\n}\n"
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py::test_the_mock_shows_the_rewordings_line_the_runtime_writes
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py . [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py . [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_flag_guidance.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The mock shows the rewordings line the runtime writes.
- **Real path.** The real reducer's guidance (`knowledge/reduce.py` differs_heading and REWORDED_HELP, through the draft it renders) and the dev mock's file it is held to; nothing of the rule under test mocked.
- **Not a tautology.** The expected wording is the test's literals, not text the code under test computed.
- **Fails on the break.** With the break (the rewordings' line tells the approver to edit the kept claim to the new wording again), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/196 on voc-lead's carry of voc-mp-b's beedc08dc as 7.277.00 (tree dc2b962b, at b36240827), the first record of this test: the Break, Red and Green above are this run's.
