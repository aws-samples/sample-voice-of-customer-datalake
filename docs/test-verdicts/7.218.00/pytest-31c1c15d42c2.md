---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_a_rewording_said_by_two_map_tasks_is_listed_once_with_both_citations
digest: 579fc81bb518f3aebcca0c5a5a42279cb7ce5eb2f88708769fb558eca31d147d
verdict: ACCEPT
evaluator: voc-eval/124
author: voc-mp-b/author
sha: ff5ea2493
tree: 6bd1e186b1fbabd53ff9d271f3e139866c748eea
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A refresh's likely rewording of a kept claim is never flagged as a contradiction and never applied: on a kept machine claim's subject, what is new is flagged when it opposes the kept claim (a negation over shared words, a quantifier of another class, another value on the same anchor, or a word of OPPOSITES); left out when it has no live citation; listed beside the kept claim under "Said again in other words by this refresh (not applied)" when every claim of it is the same fact (a shared value, two shared content words, the same numbers); and flagged as before otherwise. A person's edit is outside the rule. pack.json keeps the rewordings, an older one reads unchanged, the agents' read shows none, and an edit taking the new wording settles it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_a_rewording_said_by_two_map_tasks_is_listed_once_with_both_citations
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

A rewording two map tasks said listed twice (not merged).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -419,7 +419,7 @@
             continue
         left_out.update((subject, n.key) for n in new)
         # (merged by key, as the document's claims are: one rewording said by two map tasks is listed once)
-        reworded.extend(Flagged(n, kept_claim, since) for n in _merged(live)
+        reworded.extend(Flagged(n, kept_claim, since) for n in live
                         if (kept_claim := matched[n.key]) is not None)
     return [n for n in mapped if (n.subject, n.key) not in left_out], reworded
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:187: in test_a_rewording_said_by_two_map_tasks_is_listed_once_with_both_citations
E   AssertionError: assert [('percent_of...ops.py:26',))] == [('percent_of.../ops.py:26'))]
E     
E     At index 0 diff: ('percent_of(pct, value) returns value * pct / 100; its docstring gives the example percent_of(15, 200) == 30.', ('calculator/ops.py:23', 'calculator/ops.py:24', 'calculator/ops.py:25')) != ('percent_of(pct, value) returns value * pct / 100; its docstring gives the example percent_of(15, 200) == 30.', ('calculator/ops.py:23', 'calculator/ops.py:24', 'calculator/ops.py:25', '
E     Left contains one more item: ('percent_of(pct, value) returns value * pct / 100; its docstring gives the example percent_of(15, 200) == 30.', ('calculator/ops.py:26',))
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_a_rewording_said_by_two_map_tasks_is_listed_once_with_both_citations
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A rewording said by two map tasks is listed once, with both citations.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (a rewording two map tasks said listed twice (not merged)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
