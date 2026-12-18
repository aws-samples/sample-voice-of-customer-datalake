---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_skills_differences_are_named_part_by_part
digest: 555c4e14e4f11b4c6308cd94c5cc3c08fed3e331f7c18e78264b2f624fdffaaa
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_skills_differences_are_named_part_by_part
```



## Break

The limits name no part a skill differs in.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -860,7 +860,7 @@
 
 
 def _differences(mine: Skill, theirs: Skill) -> str:
-    parts = [part.replace('_', ' ') for part in _SKILL_PARTS if getattr(mine, part) != getattr(theirs, part)]
+    parts = []  # voc-eval break
     text = (mine.instructions, mine.examples) != (theirs.instructions, theirs.examples)
     if not parts:
         return 'the same model, effort, harness and tools: the skill text differs' if text else 'the same skill'
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:440: in test_a_skills_differences_are_named_part_by_part
E   AssertionError: assert ['the same mo...text differs'] == ['the same mo...e skill text']
E     
E     At index 1 diff: 'the same skill' != 'its tool policy differs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_skills_differences_are_named_part_by_part
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A skills differences are named part by part.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the limits name no part a skill differs in), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
