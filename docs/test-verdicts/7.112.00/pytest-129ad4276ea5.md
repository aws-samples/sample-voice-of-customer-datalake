---
item: 7.112.00
test: voc-datalake/lambda/shared/test/test_product_extract.py::TestTheProposal::test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field
digest: fed0a3a78640a44e3425ebc9900a846fb70bf17ee253bfca63b78cf92618f1e4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-p7109-02/author
sha: b737a8ada
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

When the schema was refused and the extract asked for its JSON in the prompt alone, the model may answer with
`fields` as an object keyed by field (the older shape). Such an answer is now read field by field, where before every
field came back a gap. An answer the schema held is still read only as the schema's array.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_product_extract.py::TestTheProposal::test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field
```

Every run below is this command, run from the root of a scratch tree: a clone with the change's staged
files (tree a3bbc5b2, on ecce2e15e) written into it from the staged blobs (`git show :PATH`). The author's tree was not edited.

Re-evaluated (voc-eval/6) on the release as moved onto ecce2e15e and renumbered 7.112.00, after its review round 1 (the second-layer matcher takes a marker with any short code; the test files' comments and fixtures renumbered): the same break, red at the same line with the same failure, restored byte for byte, green 3/3.

## Break

`validated` reads every answer as the schema's array again, whether or not the schema held it.

```diff
diff --git a/voc-datalake/lambda/shared/product_extract.py b/voc-datalake/lambda/shared/product_extract.py
--- a/voc-datalake/lambda/shared/product_extract.py
+++ b/voc-datalake/lambda/shared/product_extract.py
@@ -487,7 +487,7 @@
     so its ``fields`` is the schema's array; one asked for in the prompt alone (the fallback,
     shared/product_extract_model.py) may key them by field instead (``_entries``)."""
     by_id = {source.source_id: source for source in sources}
-    answered = _entries(raw.get('fields'), keyed=not structured)
+    answered = _entries(raw.get('fields'), keyed=False)
     fields = {name: _field(name, answered.get(name), by_id, state) for name in FIELD_ORDER}
     return fields, _questions(raw.get('questions'), fields)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py F                [100%]
voc-datalake/lambda/shared/test/test_product_extract.py:447: in test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field
E   AssertionError: assert ('gap', '') == ('proposed', 'Orbit')
E     
E     At index 0 diff: 'gap' != 'proposed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_product_extract.py::TestTheProposal::test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `product_extract.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

## Reasons

- **Tests the item.** The whole extract runs with a schema-less answer (`structured` False) keyed by field. The test
  asserts the stored proposal: it records `structured` False, the two answered fields carry their values and status,
  the cited quote is kept and verified against the source, and the other ten fields are gaps.
- **Real path.** `product_extract.run` runs over the test world's table and object store, with only the model call
  (`stream_answer`, the network edge) patched to return the answer.
- **Not a tautology.** The expected values are the test's literals; the proposal is read back from the store.
- **Fails on the break.** Read as an array only, the keyed answer is all gaps: line 417, `('gap', '')`.
- **Stable.** Green 3/3 after the restore; no clock, sleep or randomness in the asserted values.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/30, tree 26ea026f: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/product_extract.py) red at line 443, green 3/3 (0.51, 0.46, 0.47 s).
- **Judged again** (voc-eval/30, tree 26ea026f: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/shared/product_extract.py) red at line 447, green 3/3 (0.59, 0.55, 0.56 s).
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.112.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.623.00 (at b737a8ada, tree febaa49f): train 7.623.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
