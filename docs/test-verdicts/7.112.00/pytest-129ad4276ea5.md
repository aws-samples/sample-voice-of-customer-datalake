---
item: 7.112.00
test: voc-datalake/lambda/shared/test/test_product_extract.py::TestTheProposal::test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field
digest: 6e293234181f54cb213239722bb796639a8b05df3a20c1341222e75b37dd2fba
verdict: ACCEPT
evaluator: voc-eval/30
author: voc-p7109-02/author
sha: 6f8c7adfb
tree: 26ea026fdfb67be834328a5633154dc10c6a2259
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
@@ -483,7 +483,7 @@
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
_ TestTheProposal.test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field _
voc-datalake/lambda/shared/test/test_product_extract.py:417: in test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field
E   AssertionError: assert ('gap', '') == ('proposed', 'Orbit')
E     
E     At index 0 diff: 'gap' != 'proposed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_product_extract.py::TestTheProposal::test_an_answer_asked_for_without_the_schema_may_key_its_fields_by_field
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `product_extract.py` was copied back and `cmp` showed it byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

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
