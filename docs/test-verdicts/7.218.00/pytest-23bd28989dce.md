---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
digest: 392f85763948e630a57d8e119bde47025cf9774963c77cee47df7a0afa9bfe35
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

A refresh's likely rewording of a kept claim is never flagged as a contradiction and never applied: on a kept machine claim's subject, what is new is flagged when it opposes the kept claim (a negation over shared words, a quantifier of another class, another value on the same anchor, or a word of OPPOSITES); left out when it has no live citation; listed beside the kept claim under "Said again in other words by this refresh (not applied)" when every claim of it is the same fact (a shared value, two shared content words, the same numbers); and flagged as before otherwise. A person's edit is outside the rule. pack.json keeps the rewordings, an older one reads unchanged, the agents' read shows none, and an edit taking the new wording settles it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

The approver's section not rendered. (Refitted at train 47's (A), 688a5a0a4: the same changed lines, the context lines around them that later carries reworded left out.)

```diff
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -699,6 +699,6 @@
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
_ test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:223: in test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
    assert len(section) == 2
E   AssertionError: assert 1 == 2
E    +  where 1 = len(['# Conventions: `calculator`\n\n- **percent\\_of semantics**: percent\\_of(pct, value) returns value \\* pct / 100, s...200) == 30; the docstring gives this example.[^1][^2]\n\n[^1]: `calculator/ops.py:24`\n[^2]: `calculator/ops.py:25`\n'])
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
============================== 1 failed in 0.55s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_approver_sees_both_claims_and_how_to_take_the_new_wording_and_the_agents_read_neither
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

## Reasons

- **Tests the item.** The approver sees both claims and how to take the new wording; the agents' read shows neither.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (the approver's section not rendered), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.218.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
