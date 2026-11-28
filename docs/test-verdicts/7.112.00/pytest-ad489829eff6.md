---
item: 7.112.00
test: voc-datalake/lambda/shared/test/test_product_extract_fallback.py::TestTheStateInAnyCase::test_a_lifecycle_state_in_another_case_or_with_spaces_is_that_state[upper-case]
digest: 67ff59b73d03c179e93af8a3cac2a9b1480f42ea2519cd842eb64cfbf7b4b6c6
verdict: ACCEPT
evaluator: voc-eval/6
author: voc-p7109-02/author
sha: ecce2e15e525cb9a9979b95196802600d775a0a2
tree: a3bbc5b2335459ff601460b268423f6663e88b18
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An extract's `current_state` in another case or with spaces around it ("GA", " Beta ") is the state it names. Before,
such a value was a gap, and the Questions card asked the team for a state a source had given.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_product_extract_fallback.py::TestTheStateInAnyCase::test_a_lifecycle_state_in_another_case_or_with_spaces_is_that_state[upper-case]'
```

Every run below is this command, run from the root of a scratch tree: a clone with the change's staged
files (tree a3bbc5b2, on ecce2e15e) written into it from the staged blobs (`git show :PATH`). The author's tree was not edited.

Re-evaluated (voc-eval/6) on the release as moved onto ecce2e15e and renumbered 7.112.00, after its review round 1 (the second-layer matcher takes a marker with any short code; the test files' comments and fixtures renumbered): the same break, red at the same line with the same failure, restored byte for byte, green 3/3.

## Break

The state's case and spaces are no longer folded before the value is checked against the states.

```diff
diff --git a/voc-datalake/lambda/shared/product_extract.py b/voc-datalake/lambda/shared/product_extract.py
--- a/voc-datalake/lambda/shared/product_extract.py
+++ b/voc-datalake/lambda/shared/product_extract.py
@@ -425,7 +425,7 @@
     value = raw.get('value')
     if name == CURRENT_STATE and isinstance(value, str):
         # The schema leaves the state a string (7.109.01), so "GA" or " Beta" is the state the rules name (7.112.00).
-        value = value.strip().casefold()
+        value = value
     value = clean_patch_value(name, value)
     value = (value or '').strip()
     note = str(raw.get('note') or '').strip()[:MAX_NOTE_CHARS]
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py F       [100%]
_ TestTheStateInAnyCase.test_a_lifecycle_state_in_another_case_or_with_spaces_is_that_state[upper-case] _
voc-datalake/lambda/shared/test/test_product_extract_fallback.py:123: in test_a_lifecycle_state_in_another_case_or_with_spaces_is_that_state
E   AssertionError: assert ('gap', '') == ('proposed', 'ga')
E     
E     At index 0 diff: 'gap' != 'proposed'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_product_extract_fallback.py::TestTheStateInAnyCase::test_a_lifecycle_state_in_another_case_or_with_spaces_is_that_state[upper-case]
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `product_extract.py` was copied back and `cmp` showed it byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py .       [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py .       [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** A cited answer gives `current_state` as "GA". The test asserts the field comes back
  `proposed` with the state `ga`, the stored spelling, not a gap. Its sibling test (not registered) holds the other
  side: any other word is still a gap.
- **Real path.** The product's `validated` runs with `_field` and `clean_patch_value`; the source is an in-memory
  `Source` value, and there is no I/O to fake.
- **Not a tautology.** The input and the expected state are literals; the state's spelling comes from the item's
  list of states, not from the code under test.
- **Fails on the break.** Without the fold, "GA" is no state: line 123, `('gap', '')`.
- **Stable.** Green 3/3 after the restore; pure function, no clock or sleep.
- **Runs in the gate.** `brief` resolved the parametrized node; the file holds no skip or xfail mark.
