---
item: 7.169.00
test: voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheProposal::test_the_latest_proposal_names_the_prompt_its_extract_ran_with
digest: 9862a5c605613524af055f28453f948e124834dad8533a1159ee592358b28685
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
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

A small API addition for live checks: the latest product proposal (`GET /projects/{id}/product-proposals/latest`, and MCP's `product_get`, which answers the same) names the prompt its extract ran with (`prompt_version`, product-extract@3 since 7.112.00), null on a row written without one. Nothing new is stored: the extract already writes it on each proposal row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheProposal::test_the_latest_proposal_names_the_prompt_its_extract_ran_with
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's staged tree (65ed45c1; nothing unstaged), on Python 3.15.2. The author's tree was not edited. Recorded at 73c55ea39 (origin, an ancestor of the author's HEAD), as the author asked.

## Break

`proposal_dto` answers `prompt_version` as None whatever the row holds. (The key is kept: dropped, the test would fail only by a KeyError before its assertion.)

```diff
diff --git a/voc-datalake/lambda/shared/product_proposals.py b/voc-datalake/lambda/shared/product_proposals.py
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -290,7 +290,7 @@
                for source in (listed if isinstance(listed, list) else []) if isinstance(source, dict)]
     return {'proposal_id': row.get('proposal_id'), 'status': row.get('status'), 'job_id': row.get('job_id'),
             'created_at': row.get('created_at'), 'model_id': model.get('id'), 'effort': model.get('effort'),
-            'prompt_version': row.get('prompt_version'), 'sources': sources,
+            'prompt_version': None, 'sources': sources,
             'skipped_sources': _plain(row.get('skipped_sources') or []), 'fields': fields,
             'questions': _plain(row.get('questions') or [])}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py F           [100%]
voc-datalake/lambda/api/test/test_product_proposal_routes.py:229: in test_the_latest_proposal_names_the_prompt_its_extract_ran_with
E   AssertionError: assert (200, None) == (200, 'product-extract@3')
E     
E     At index 1 diff: None != 'product-extract@3'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_product_proposal_routes.py::TestTheProposal::test_the_latest_proposal_names_the_prompt_its_extract_ran_with
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `product_proposals.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py .           [100%]
========================= 1 passed, 1 warning in 2.29s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py .           [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_proposal_routes.py .           [100%]
========================= 1 passed, 1 warning in 1.01s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A viewer reads the latest proposal of a project whose proposal row was written with the extract's own `PROMPT_VERSION`; the answer must name it, `product-extract@3`.
- **Real path.** The projects API's route runs end to end (the handler, the project gate and `proposal_dto`) over moto tables, the store edge; the row is seeded as the extract writes it.
- **Not a tautology.** The expected value is a literal of the test (`'product-extract@3'`), not one the code under
  test computed.
- **Fails on the break.** With the field answered as None, the route test's assertion fails.
- **Stable.** Green 3/3 after the restore (and its file, 32 passed, before the break); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/66 on tree e65c0903 (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.169.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
