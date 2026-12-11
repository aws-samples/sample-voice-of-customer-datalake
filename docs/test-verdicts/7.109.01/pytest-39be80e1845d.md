---
item: 7.109.01
test: voc-datalake/lambda/shared/test/test_product_extract_validation.py::TestTheArray::test_each_entry_is_read_as_its_fields_and_a_field_with_none_is_a_gap
digest: 16a23136d1b6632fd4729ce22355bf9cd4382cb25c096ec2c037b9cb3fc307b3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-p7109-01/author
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

With the smaller schema the model answers `fields` as an array of entries, each naming its field. The extract's
validation (`shared/product_extract.py` `validated`) must read each entry as the field it names, keep every other
check as before, and treat a field with no entry as a gap. Otherwise a valid answer in the new shape would come back
as 12 gaps, and the proposal would be empty.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_product_extract_validation.py::TestTheArray::test_each_entry_is_read_as_its_fields_and_a_field_with_none_is_a_gap
```

Every run below is this command, run from the root of a scratch copy of the staged tree (`git archive
d8e9012ed0d371596f8044961a2a14a13ed737e3` into `<scratch>`, its `voc-datalake/.venv` a link to the worktree's
`<venv>`), prefixed with `nice -n 10`. The shared worktree was not edited.

## Break

The answer's fields are read as the old map keyed by field name and anything else as no field, so the array of entries the schema now asks for is ignored and every field comes back a gap.

```diff
diff --git a/voc-datalake/lambda/shared/product_extract.py b/voc-datalake/lambda/shared/product_extract.py
--- a/voc-datalake/lambda/shared/product_extract.py
+++ b/voc-datalake/lambda/shared/product_extract.py
@@ -482,7 +482,7 @@
     so its ``fields`` is the schema's array; one asked for in the prompt alone (the fallback,
     shared/product_extract_model.py) may key them by field instead (``_entries``)."""
     by_id = {source.source_id: source for source in sources}
-    answered = _entries(raw.get('fields'), keyed=not structured)
+    answered = raw.get('fields') if isinstance(raw.get('fields'), Mapping) else {}  # voc-eval break
     fields = {name: _field(name, answered.get(name), by_id, state) for name in FIELD_ORDER}
     return fields, _questions(raw.get('questions'), fields)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_validation.py F     [100%]
voc-datalake/lambda/shared/test/test_product_extract_validation.py:147: in test_each_entry_is_read_as_its_fields_and_a_field_with_none_is_a_gap
E   AssertionError: assert ('', '') == ('Orbit plans...ips', 'Orbit')
E     
E     At index 0 diff: '' != 'Orbit plans team trips'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_product_extract_validation.py::TestTheArray::test_each_entry_is_read_as_its_fields_and_a_field_with_none_is_a_gap
========================= 1 failed, 1 warning in 0.40s =========================
```

## Green

After `product_extract.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_validation.py .     [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_validation.py .     [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_validation.py .     [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The answer is an array of two entries (`one_liner`, `product_name`) in the shape the new
  schema asks for. The test checks three things: all 12 fields come back in the form's order, the two named fields
  carry the values the entries gave ('Orbit plans team trips', 'Orbit'), and every other field is a gap. That is
  the release's rule: a field's entry is read by its name, and a field with no entry is a gap. The other checks keep
  running on the way: the first entry's quote is verified against the deck source, so it stays `proposed`.
- **Real path.** The product's own `validated` runs, with `_entries` and `_field` and the citation check. The
  sources are in-memory `Source` values. There is no I/O to fake.
- **Not a tautology.** The expected values are the literal strings the test put in the answer. The gap set is the
  form's 12 fields minus the two answered. `FIELD_ORDER` is the form's field list: the specification of the output,
  not a value the code under test computes from its input.
- **Fails on the break.** With the 7.104.00 reading, the values are `('', '')` at line 147.
- **Stable.** Green 3/3 after the restore. No clock, sleep or I/O.
- **Runs in the gate.** `brief` resolved the node, its file holds no skip or xfail mark, and `check` (run after
  `accept`) reports no problem for this test.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.109.01, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.109.01, for its own evaluator, voc-e7109-01, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
