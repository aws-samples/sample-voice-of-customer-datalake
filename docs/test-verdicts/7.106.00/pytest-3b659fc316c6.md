---
item: 7.106.00
test: voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
digest: 55e32a14ebe7803fa92cddcbb0c77b0456f18d109a00f1e9141470960158ea40
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-lead-3h/s3b
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace, a product-context upload of an image is refused up front, with the extractors' own message and the
code `image_in_workspace`, and nothing is written (images are not extracted in a workspace yet).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
```

A re-evaluation: the test's file changed in 7.194.00 (3h-S8 threads the extract, so two tests that pinned its refusal
in a workspace are gone and one assertion now names `JOB_ROUTES`), which moved this test's digest. The command was run
on a scratch tree at 5d114b8f9 whose `voc-datalake/lambda` was made equal to 7.194.00's carried staged tree (`diff -rq`
empty, caches aside). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython
3.15.2.

## Break

The refusal answers another code.

```diff
diff --git a/voc-datalake/lambda/api/product_context.py b/voc-datalake/lambda/api/product_context.py
--- a/voc-datalake/lambda/api/product_context.py
+++ b/voc-datalake/lambda/api/product_context.py
@@ -602,7 +602,7 @@
         )
 
     if workspace is not None and content_type in IMAGE_CONTENT_TYPES:
-        raise ValidationError(WORKSPACE_IMAGE_MESSAGE, code='image_in_workspace')
+        raise ValidationError(WORKSPACE_IMAGE_MESSAGE, code='unsupported_type')
 
     max_bytes, kind = _type_cap(content_type)
     # `_declared_size` answers None or a size of at least 1 byte, so the lower
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py F          [100%]
voc-datalake/lambda/api/test/test_product_routes_workspace.py:320: in test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
E   assert (400, "Images...pported_type') == (400, "Images...in_workspace')
E     
E     At index 2 diff: 'unsupported_type' != 'image_in_workspace'
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
========================= 1 failed, 1 warning in 0.84s =========================
```

## Green

After `product_context.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_product_routes_workspace.py .          [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: it asserts the 400, the extractors' exact message, the code `image_in_workspace`, and that the
  world's state is unchanged (nothing written).
- **real_path**: the real upload-url route runs in the test world over moto; the AWS store is the only fake.
- **fails_on_break**: with the wrong code, it is red at its own assertion (`'unsupported_type' !=
  'image_in_workspace'`).
- **not_tautology**: the status and code are literals. The message is the extractors' own words, read through
  `_extractor_image_message()`, and checked separately against the route's constant.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
