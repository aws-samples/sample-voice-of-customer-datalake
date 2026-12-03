---
item: 7.244.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_a_contradiction_that_is_not_the_same_fact_still_reads_contradicts
digest: 7f4df96ecf57500f22cf15fa808aa21f5102dc9179a1bbaceb003a40f96af7af
verdict: ACCEPT
evaluator: voc-eval/155
author: voc-mp-b/author
sha: 800d303ba
tree: dead1e20da6816ac7bcd2ff1e18a91a0cbecfe74
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A refreshed claim that is the same fact as a kept one, though 7.218.00's rules read it as opposing, is flagged as differing, not as contradicting: it stays flagged and unapplied, and the mark is kept in pack.json; a contradiction that is not the same fact still reads contradicts, a real one is never said again nor applied, and a rewording that does not oppose is still said again.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_a_contradiction_that_is_not_the_same_fact_still_reads_contradicts
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 800d303ba, the carry's base.

## Break

No pair contradicts: an opposing claim that is not the same fact reads as only differing.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -511,7 +511,7 @@
     a contradiction from a rewording, so the pair reads as differing (7.231.00's heading: the approver checks whether
     it adds or replaces): still flagged, with the same weight, never applied and never "said again". Four rules that
     tried to decide it by shared words each missed a real contradiction or opposed a rewording (review rounds)."""
-    return opposes(claim, kept) and not same_fact(claim, kept)
+    return False
 
 
 def _against_each(contradicted: Sequence[Flagged], held: Sequence[Note], since: int) -> list[Flagged]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py:54: in test_a_contradiction_that_is_not_the_same_fact_still_reads_contradicts
E   assert "contradicts version 8's claim" in '# Architecture: `calculator`\n\n- **module layout**: The handler validates its input.[^1]\n\n## Flagged for review: d...ffers from: "The handler validates its input."[^1])\n\n[^1]: `calculator/ops.py:1`\n[^2]: `calculator/__init__.py:1`\n'
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_a_contradiction_that_is_not_the_same_fact_still_reads_contradicts
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py . [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py . [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py . [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A contradiction that is not the same fact still reads contradicts.
- **Real path.** The real knowledge reduce (`engineering/knowledge/reduce.py`) over the suite's packs and refreshed claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected marks and outcomes are the test's literals over its own claims, not values computed.
- **Fails on the break.** With the break (no pair contradicts: an opposing claim that is not the same fact reads as only differing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/155 on voc-lead's carry of voc-mp-b's 030c9309d as 7.244.00 (tree dead1e20, at 800d303ba), the first record of this test: the Break, Red and Green above are this run's.
