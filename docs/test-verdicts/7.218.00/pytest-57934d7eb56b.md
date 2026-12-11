---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_each_of_the_b_checks_three_rewordings_is_listed_beside_its_kept_claim_never_flagged_never_applied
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_each_of_the_b_checks_three_rewordings_is_listed_beside_its_kept_claim_never_flagged_never_applied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

A rewording says no version.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -378,7 +378,7 @@
         held = contested.get(kind, [])
         if previous is not None:
             mapped, said_in_other_words = _settled(held, mapped, _pairs(previous.documents.get(kind, ())), check,
-                                                   base.version if base is not None else 0)
+                                                   0)
             reworded.extend(said_in_other_words)
         said_again = _pairs(previous.documents.get(kind, ())) if held and previous is not None else frozenset()
         claims, contradicted = _document(mapped, [*held, *own_edits], said_again=said_again,
```

## Red

```
_ test_each_of_the_b_checks_three_rewordings_is_listed_beside_its_kept_claim_never_flagged_never_applied _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:106: in test_each_of_the_b_checks_three_rewordings_is_listed_beside_its_kept_claim_never_flagged_never_applied
    assert [(f.claim, f.edit, f.since) for f in pack.reworded] == [(PERCENT_V6, PERCENT_V1, 1)]
E   AssertionError: assert [(Note(kind='...efused=0), 0)] == [(Note(kind='...efused=0), 1)]
E     
E     At index 0 diff: (Note(kind='convention', package='calculator', claim='percent_of(pct, value) returns value * pct / 100; its docstring gives the example percent_of(15, 200) == 30.', citations=('calculator/ops.py:23', 'calculator/ops.py:24', 'calculator/ops.py:25'), subject='percent_of semantics', author='', refused=0), Note(kind='convention', package='calculator', claim='percent_of(pct, value) returns value * pct / 100, so percent_of(15, 200) == 30; the docstring gives this example.', citations=('calculator/ops.py:24', 'calculator/ops.py:25'), subject='percent_of semant...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_each_of_the_b_checks_three_rewordings_is_listed_beside_its_kept_claim_never_flagged_never_applied
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_each_of_the_b_checks_three_rewordings_is_listed_beside_its_kept_claim_never_flagged_never_applied
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** Each of the b- check's three rewordings is listed beside its kept claim, never flagged, never applied, with the version it was said since.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (a rewording says no version), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.218.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
