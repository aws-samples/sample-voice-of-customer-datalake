---
item: 7.106.00
test: voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
digest: 991d3b7fed07e043a4620e0bfed9b4e68ad8f66052aee6f594c80c897053ce82
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/s3b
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
_ test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing _
<scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py:320: in test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
    assert (status, answer['error'], answer.get('code')) == (400, _extractor_image_message(), 'image_in_workspace')
E   assert (400, "Images...pported_type') == (400, "Images...in_workspace')
E     
E     At index 2 diff: 'unsupported_type' != 'image_in_workspace'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
============================== 1 failed in 1.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_product_routes_workspace.py::test_the_upload_refuses_an_image_in_a_workspace_with_the_extractors_message_and_writes_nothing
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.14s ===============================
```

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
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.106.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
