---
item: 7.112.00
test: voc-datalake/lambda/shared/test/test_product_extract_fallback.py::TestTheSchemasRefusal::test_a_validation_error_that_only_names_a_format_or_a_tool_schema_is_not_asked_again[reformat-your-input]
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

The product extract asks again without its schema only when the model service refused the schema: a
ValidationException naming `output_config`, `json_schema` or the compiled grammar. An unrelated ValidationException
that merely holds the word "format" (the service's "please reformat your input") now fails the job at once instead of
being asked a second time.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_product_extract_fallback.py::TestTheSchemasRefusal::test_a_validation_error_that_only_names_a_format_or_a_tool_schema_is_not_asked_again[reformat-your-input]'
```

Every run below is this command, run from the root of a scratch tree: a clone with the change's staged
files (tree a3bbc5b2, on ecce2e15e) written into it from the staged blobs (`git show :PATH`). The author's tree was not edited.

Re-evaluated (voc-eval/6) on the release as moved onto ecce2e15e and renumbered 7.112.00, after its review round 1 (the second-layer matcher takes a marker with any short code; the test files' comments and fixtures renumbered): the same break, red at the same line with the same failure, restored byte for byte, green 3/3.

## Break

The bare word `format` is a schema-refusal word again, as it was from 7.104.00 to 7.109.01.

```diff
diff --git a/voc-datalake/lambda/shared/product_extract_model.py b/voc-datalake/lambda/shared/product_extract_model.py
--- a/voc-datalake/lambda/shared/product_extract_model.py
+++ b/voc-datalake/lambda/shared/product_extract_model.py
@@ -74,7 +74,7 @@
 #: request: …, please reformat your input and try again" and a refused document's or image's format name the one, and
 #: neither is about the schema. A refusal of ``output_config``'s effort is asked once more, without the schema, and
 #: raised as that second answer.
-_FORMAT_WORDS: Final = ('output_config', 'json_schema', 'compiled grammar')
+_FORMAT_WORDS: Final = ('output_config', 'json_schema', 'compiled grammar', 'format')
 
 
 class ModelTimedOut(Exception):
```

## Red

The refusal is taken for the schema's, the request is asked again without it (the log's "output_config.format
refused; the extract asks for its JSON in the prompt", then a second call that answers), and nothing is raised:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py F       [100%]
_ TestTheSchemasRefusal.test_a_validation_error_that_only_names_a_format_or_a_tool_schema_is_not_asked_again[reformat-your-input] _
voc-datalake/lambda/shared/test/test_product_extract_fallback.py:76: in test_a_validation_error_that_only_names_a_format_or_a_tool_schema_is_not_asked_again
E   Failed: DID NOT RAISE ClientError
FAILED voc-datalake/lambda/shared/test/test_product_extract_fallback.py::TestTheSchemasRefusal::test_a_validation_error_that_only_names_a_format_or_a_tool_schema_is_not_asked_again[reformat-your-input]
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `product_extract_model.py` was copied back and `cmp` showed it byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py .       [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract_fallback.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** The model service refuses the first request with its real "Malformed input request: …,
  please reformat your input and try again" wording. The test asserts that the refusal reaches the caller
  (`ClientError`) and that exactly one request was sent: the job fails at once, nothing is asked again.
- **Real path.** `stream_answer` runs with its retry and fallback logic; only the service client is a double (the
  network edge) and the usage meter's log is patched out.
- **Not a tautology.** The message is a literal copy of the service's wording; the call count is observed on the
  double.
- **Fails on the break.** With `format` matched again it fails at line 76: the second, schema-less request answers.
- **Stable.** Green 3/3 after the restore; the clock is injected (`clock=lambda: 0.0`), no sleep.
- **Runs in the gate.** `brief` resolved the parametrized node; the file holds no skip or xfail mark.
