---
item: 7.210.00
test: voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py::test_the_agents_read_holds_no_flagged_or_dropped_claim
digest: 68926301efd8a6dfc4efbfcc30ab9133e4f7442cdda747bd33574c6d3e84adc2
verdict: ACCEPT
evaluator: voc-eval/248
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

A knowledge-base refresh's draft shows what it kept and dropped, for the approver only: a kept document names the version and commit its claims come from (carried through each refresh that keeps it again); a document learned again lists the previous version's machine claims it did not find again, under 'Dropped since version N' (never a person's edit, never a claim found again but flagged); a kept citation the refresh's commit no longer holds (a deleted file, a line past its end, checked against the run's files, within read bounds, the package's own paths only) is marked in its footnote. The marks survive pack.json (malformed ones dropped) and an edit, and none of it is in what agents receive.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py::test_the_agents_read_holds_no_flagged_or_dropped_claim
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c86d8cde6, the carry's base.

## Break

The agents' read renders the approver's parts too (`review=True`).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/store.py b/voc-datalake/lambda/engineering/knowledge/store.py
--- a/voc-datalake/lambda/engineering/knowledge/store.py
+++ b/voc-datalake/lambda/engineering/knowledge/store.py
@@ -442,7 +442,7 @@
         if approved is None:
             return None
         fence = nonce()
-        blocks = [data_block(f'knowledge-pack-{kind}', render(approved.pack, kind, review=False), fence)
+        blocks = [data_block(f'knowledge-pack-{kind}', render(approved.pack, kind, review=True), fence)
                   for kind in KINDS]
         return AgentPack(approved.version.version, '\n\n'.join(blocks))
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py:41: in test_the_agents_read_holds_no_flagged_or_dropped_claim
E   AssertionError: assert '## Flagged ... not applied' not in '<<<DATA kno...475d58278>>>'
E     
E     '## Flagged for rev...n edit, not applied' is contained here:
E        person)
E       
E       ## Flagged for review: contradicts an edit, not applied
E       
E       - **errors**: Errors are returned as values.[^1]...
FAILED voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py::test_the_agents_read_holds_no_flagged_or_dropped_claim
```

## Green

After `store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py . [100%]
========================= 1 passed, 1 warning in 0.60s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py . [100%]
========================= 1 passed, 1 warning in 0.59s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_agent_pack_review_sections.py . [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The agents' read of the approved pack holds no flagged or dropped claim.
- **Real path.** The real knowledge store over the suite's moto table and the real renders.
- **Not a tautology.** The expected versions, commits, claims, citations and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the approver's parts in, the agents read them (line 41).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (tree 881b4473, at c86d8cde6): the same behaviour break; the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.210.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
