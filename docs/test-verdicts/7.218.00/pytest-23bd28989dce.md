---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

The approver's section not rendered.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -578,7 +578,7 @@
         lines += _contradictions([f for f in contradicted if not f.edit.author and f.since == since], numbers)
     said_again = [f for f in pack.reworded if f.claim.kind == kind] if review else []
     if said_again:
-        lines += ['', REWORDED, '', REWORDED_HELP, '', *_rewordings(said_again, numbers)]
+        pass
     dropped = [n for n in pack.dropped if n.kind == kind] if review else []
     if dropped:
         lines += ['', f'## Dropped since version {pack.dropped_since}: not found again by this refresh', '']
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:223: in test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
E   AssertionError: assert 1 == 2
E    +  where 1 = len(['# Conventions: `calculator`\n\n- **percent\\_of semantics**: percent\\_of(pct, value) returns value \\* pct / 100, s...200) == 30; the docstring gives this example.[^1][^2]\n\n[^1]: `calculator/ops.py:24`\n[^2]: `calculator/ops.py:25`\n'])
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The approver sees both claims and how to take the new wording; the agents' read shows neither.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (the approver's section not rendered), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
