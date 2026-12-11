---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_edit_taking_the_new_wording_settles_the_rewording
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_edit_taking_the_new_wording_settles_the_rewording
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

An edit never settles a rewording.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -579,8 +579,7 @@
     # a dropped claim an edit now says again (or replaces) is no longer listed as dropped
     dropped = tuple(n for n in pack.dropped if (n.kind, n.key) not in agreed and n.id not in replaced)
     # (7.218.00) a likely rewording is settled by an edit that takes its wording or replaces the claim it rewords
-    reworded = tuple(f for f in pack.reworded if (f.claim.kind, f.claim.key) not in agreed
-                     and f.edit.id not in replaced and f.edit.id not in superseded)
+    reworded = pack.reworded
     return replace(pack, documents={kind: tuple(sorted(claims, key=_order)) for kind, claims in documents.items()},
                    flagged=flagged, dropped=dropped, dropped_since=pack.dropped_since if dropped else 0,
                    reworded=reworded)
```

## Red

```
__________ test_an_edit_taking_the_new_wording_settles_the_rewording ___________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:245: in test_an_edit_taking_the_new_wording_settles_the_rewording
    assert (edited.reworded, edited.documents['convention']) == ((), (taken,))
E   AssertionError: assert ((Flagged(cla... refused=0),)) == ((), (Note(ki... refused=0),))
E     
E     At index 0 diff: (Flagged(claim=Note(kind='convention', package='calculator', claim='percent_of(pct, value) returns value * pct / 100; its docstring gives the example percent_of(15, 200) == 30.', citations=('calculator/ops.py:23', 'calculator/ops.py:24', 'calculator/ops.py:25'), subject='percent_of semantics', author='', refused=0), edit=Note(kind='convention', package='calculator', claim='percent_of(pct, value) returns value * pct / 100, so percent_of(15, 200) == 30; the docstring gives this example.', citations=('calculator/ops.py:24', 'calculator/ops.py:25'), subject...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_edit_taking_the_new_wording_settles_the_rewording
============================== 1 failed in 0.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_edit_taking_the_new_wording_settles_the_rewording
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

```
============================== 1 passed in 0.38s ===============================
```

## Reasons

- **Tests the item.** An edit taking the new wording, replacing the kept claim or added, settles the rewording.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (an edit never settles a rewording), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.218.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
