---
item: 7.112.00
test: voc-datalake/lambda/api/test/test_product_context_injection.py::TestExtractedBodiesAreFenced::test_each_block_takes_a_random_code_that_no_document_can_spell
digest: 2b23705dd19d64cb7715e8fa3644128517358f67a80b0663a814697cfd9635f9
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

The PRD / PR-FAQ block fences each internal document with the random code of that block (a new code each time the
block is built), so a document cannot spell its own fence's end. A marker a document spells is removed from its
text, and the notice says only the END line with the same code closes a block.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_context_injection.py::TestExtractedBodiesAreFenced::test_each_block_takes_a_random_code_that_no_document_can_spell
```

Every run below is this command, run from the root of a scratch tree: a clone with the change's staged
files (tree a3bbc5b2, on ecce2e15e) written into it from the staged blobs (`git show :PATH`). The author's tree was not edited.

Re-evaluated (voc-eval/6) on the release as moved onto ecce2e15e and renumbered 7.112.00, after its review round 1 (the second-layer matcher takes a marker with any short code; the test files' comments and fixtures renumbered): the same break, red at the same line with the same failure, restored byte for byte, green 3/3.

## Break

The fence's code is no longer drawn per block: `source_fence` returns one fixed code.

```diff
diff --git a/voc-datalake/lambda/shared/product_sources.py b/voc-datalake/lambda/shared/product_sources.py
--- a/voc-datalake/lambda/shared/product_sources.py
+++ b/voc-datalake/lambda/shared/product_sources.py
@@ -232,7 +232,7 @@
 def source_fence() -> str:
     """A new prompt's fence (7.112.00): the random code its source blocks' markers carry (``source_block``), one for
     each prompt, drawn as it is built: every source it quotes was written before the code existed."""
-    return secrets.token_hex(_FENCE_BYTES)
+    return 'f' * 32
 
 
 def source_block(text: str, fence: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_injection.py F         [100%]
=================================== FAILURES ===================================
_ TestExtractedBodiesAreFenced.test_each_block_takes_a_random_code_that_no_document_can_spell _
voc-datalake/lambda/api/test/test_product_context_injection.py:261: in test_each_block_takes_a_random_code_that_no_document_can_spell
    assert fence_lines(second) != (begin, end)
E   AssertionError: assert ('<<<BEGIN UNTRUSTED UPLOADED DOCUMENT ffffffffffffffffffffffffffffffff>>>', '<<<END UNTRUSTED UPLOADED DOCUMENT ffffffffffffffffffffffffffffffff>>>') != ('<<<BEGIN UNTRUSTED UPLOADED DOCUMENT ffffffffffffffffffffffffffffffff>>>', '<<<END UNTRUSTED UPLOADED DOCUMENT ffffffffffffffffffffffffffffffff>>>')
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_product_context_injection.py::TestExtractedBodiesAreFenced::test_each_block_takes_a_random_code_that_no_document_can_spell
========================= 1 failed, 1 warning in 0.64s =========================
```

## Green

After `product_sources.py` was copied back and `cmp` showed it byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_injection.py .         [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_injection.py .         [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_context_injection.py .         [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** It builds the block twice from a document that spells an END marker with a guessed code and
  an instruction after it. It asserts that the two blocks' markers differ, that the block ends with the document's
  text, the guessed marker removed and the instruction kept inside the fence before the real END, that there is
  exactly one END marker, and the notice's words.
- **Real path.** `api/product_context.py` `build_product_context_block` runs with S3 and DynamoDB mocked (the store
  edge); the fence is the product's `source_block`.
- **Not a tautology.** The expected tail is built from the test's own literals and the markers read from the block;
  the difference between two builds is observed, not computed by the code under test.
- **Fails on the break.** With one fixed code it fails at line 261: both builds carry the same markers.
- **Stable.** Green 3/3 after the restore; two independent 16-byte draws, no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
