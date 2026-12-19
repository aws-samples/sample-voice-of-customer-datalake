---
item: 7.616.00
test: voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_deployments_document_asking_for_board_requests_starts_unread_with_no_review
digest: 67b01f7d2ac209a563bec0c85c2a59381b9a6bd9a09b173556fa1992a4b19144
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_deployments_document_asking_for_board_requests_starts_unread_with_no_review
```



## Break

Board requests do not count as evidence.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1974,7 +1974,7 @@
         items, ('PERSONA#',), 'persona_id', doc_config.get('selected_persona_ids'))
     documents = bool(sources.get('documents') or sources.get('research')) and _selected(
         items, REFERENCE_DOCUMENT_PREFIXES, 'document_id', doc_config.get('selected_document_ids'))
-    return personas or documents or bool(sources.get(DATA_SOURCE_KEY))
+    return personas or documents  # voc-eval break
 
 
 def ensure_document_feedback(doc_config: Mapping[str, Any], project_items: Iterable[Mapping[str, Any]], *,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_generator_routes_workspace.py:254: in test_the_deployments_document_asking_for_board_requests_starts_unread_with_no_review
E   assert (400, 1) == (200, 0)
E     
E     At index 0 diff: 400 != 200
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_generator_routes_workspace.py::test_the_deployments_document_asking_for_board_requests_starts_unread_with_no_review
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_generator_routes_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

## Reasons

- **Tests the item.** The deployments document asking for board requests starts unread with no review.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (board requests do not count as evidence), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
