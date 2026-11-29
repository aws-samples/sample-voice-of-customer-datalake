---
item: 7.106.00
test: voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
digest: 28abe39af28c5bbddbd3c758a305520f931c744794b89c2929ebd7a5b3a7d99e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/s3b
sha: 431b352de
tree: 449212805cd82954d39ea16c43ef780d9d677533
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

A re-evaluation: the test's file changed in 7.137.00 (another test's counter key), which moved this test's digest.
The command was run on a scratch tree at 74efdaecb plus 7.137.00's staged lambda files, each checked byte-equal with
`cmp`. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The refusal answers another code, in the scratch tree:

```diff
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

Not the recorded break: switching the refusal off entirely (`if False and …`) is also red, but as a `KeyError:
'error'` at line 320 (the upload's 200 answer has no `error`), raised before the comparison. A note for the test's
author: `answer.get('error')` there would make that break red at the assertion too.

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item
_ test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing _
<scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py:320: in test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
E   assert (400, "Images...pported_type') == (400, "Images...in_workspace')
E     
E     At index 2 diff: 'unsupported_type' != 'image_in_workspace'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
============================== 1 failed in 0.82s ===============================
```

## Green

Restored from a byte copy (no diff against the tree's HEAD for that file), then three runs:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
============================== 1 passed in 0.80s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
============================== 1 passed in 0.79s ===============================
```

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **tests_item**: it asserts the 400, the extractors' exact message, the code `image_in_workspace`, and that the
  world's state is unchanged (nothing written).
- **real_path**: the real upload-url route runs in the test world over moto; the AWS store is the only fake.
- **fails_on_break**: with the wrong code, it is red at its own assertion (`'unsupported_type' !=
  'image_in_workspace'`).
- **not_tautology**: the status and code are literals. The message is the extractors' own words, read through
  `_extractor_image_message()`, and checked separately against the route's constant.
- **stable_3x**: three green runs, 1 passed each, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
