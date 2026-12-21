---
item: 7.109.01
test: voc-datalake/lambda/shared/test/test_product_extract.py::TestThePrompt::test_the_schema_stays_small_enough_for_bedrock_to_compile
digest: fed0a3a78640a44e3425ebc9900a846fb70bf17ee253bfca63b78cf92618f1e4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-p7109-01/author
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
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

The product extract's answer schema is small enough for the model service to compile: `fields` is an array of
entries, each naming its field, in place of 7.104.00's 12 named field objects, whose compiled grammar the service
refused on every model. This is a re-acceptance. The test's body is unchanged, but its file's fixtures changed with
7.112.00's fence, so its digest did.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_product_extract.py::TestThePrompt::test_the_schema_stays_small_enough_for_bedrock_to_compile
```

Every run below is this command, run from the root of a scratch tree: a clone with 7.112.00's staged
files (tree a3bbc5b2, on ecce2e15e) written into it from the staged blobs (`git show :PATH`), the tree this test's file now has. The author's tree
was not edited.

Re-evaluated (voc-eval/6) on the release as moved onto ecce2e15e and renumbered 7.112.00, after its review round 1 (the second-layer matcher takes a marker with any short code; the test files' comments and fixtures renumbered): the same break, red at the same line with the same failure, restored byte for byte, green 3/3.

## Break

`proposal_schema` gets back 7.104.00's body: `fields` is an object of 12 named field entries, with `current_state`'s
lifecycle states as an enum.

```diff
diff --git a/voc-datalake/lambda/shared/product_extract.py b/voc-datalake/lambda/shared/product_extract.py
--- a/voc-datalake/lambda/shared/product_extract.py
+++ b/voc-datalake/lambda/shared/product_extract.py
@@ -376,15 +376,20 @@
     citation = {'type': 'object', 'additionalProperties': False, 'required': ['source_id', 'quote', 'page'],
                 'properties': {'source_id': _string(), 'quote': _string(),
                                'page': {'anyOf': [{'type': 'integer'}, {'type': 'null'}]}}}
-    entry = {'type': 'object', 'additionalProperties': False,
-             'required': ['field', 'status', 'value', 'citations', 'confidence', 'note'],
-             'properties': {'field': _string(enum=list(FIELD_ORDER)), 'status': _string(enum=list(FIELD_STATUSES)),
-                            'value': _string(), 'citations': {'type': 'array', 'items': citation},
-                            'confidence': _string(enum=list(CONFIDENCES)), 'note': _string()}}
+
+    def entry(value: dict[str, Any]) -> dict[str, Any]:
+        return {'type': 'object', 'additionalProperties': False,
+                'required': ['status', 'value', 'citations', 'confidence', 'note'],
+                'properties': {'status': _string(enum=list(FIELD_STATUSES)), 'value': value,
+                               'citations': {'type': 'array', 'items': citation},
+                               'confidence': _string(enum=list(CONFIDENCES)), 'note': _string()}}
+    fields = {name: entry(_string(enum=[*LIFECYCLE_STATES, '']) if name == CURRENT_STATE else _string())
+              for name in FIELD_ORDER}
     question = {'type': 'object', 'additionalProperties': False, 'required': ['field', 'question'],
                 'properties': {'field': _string(enum=list(FIELD_ORDER)), 'question': _string()}}
     return {'type': 'object', 'additionalProperties': False, 'required': ['fields', 'questions'],
-            'properties': {'fields': {'type': 'array', 'items': entry},
+            'properties': {'fields': {'type': 'object', 'additionalProperties': False, 'required': list(FIELD_ORDER),
+                                      'properties': fields},
                            'questions': {'type': 'array', 'items': question}}}
 
 
```

## Red

```
___ TestThePrompt.test_the_schema_stays_small_enough_for_bedrock_to_compile ____
<scratch>/voc-datalake/lambda/shared/test/test_product_extract.py:289: in test_the_schema_stays_small_enough_for_bedrock_to_compile
    assert len(json.dumps(extract.proposal_schema())) < 2500
E   assert 8506 < 2500
E    +  where 8506 = len('{"type": "object", "additionalProperties": false, "required": ["fields", "questions"], "properties": {"fields": {"typ...iators", "known_limitations", "non_goals", "success_metrics", "free_form_notes"]}, "question": {"type": "string"}}}}}}')
E    +    where '{"type": "object", "additionalProperties": false, "required": ["fields", "questions"], "properties": {"fields": {"typ...iators", "known_limitations", "non_goals", "success_metrics", "free_form_notes"]}, "question": {"type": "string"}}}}}}' = <function dumps at 0xf84895fd0eb0>({'type': 'object', 'additionalProperties': False, 'required': ['fields', 'questions'], 'properties': {'fields': {'type...: ['field', 'question'], 'properties': {'field': {'type': 'string', 'enum': [...]}, 'question': {'type': 'string'}}}}}})
E    +      where <function dumps at 0xf84895fd0eb0> = json.dumps
E    +      and   {'type': 'object', 'additionalProperties': False, 'required': ['fields', 'questions'], 'properties': {'fields': {'type...: ['field', 'question'], 'properties': {'field': {'type': 'string', 'enum': [...]}, 'question': {'type': 'string'}}}}}} = <function proposal_schema at 0xf84893d33b60>()
E    +        where <function proposal_schema at 0xf84893d33b60> = extract.proposal_schema
FAILED <scratch>/voc-datalake/lambda/shared/test/test_product_extract.py::TestThePrompt::test_the_schema_stays_small_enough_for_bedrock_to_compile
============================== 1 failed in 1.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_product_extract.py::TestThePrompt::test_the_schema_stays_small_enough_for_bedrock_to_compile
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.40s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

## Reasons

- **Tests the item.** It bounds the JSON size of the schema the product sends (under 2,500 characters), the
  measured line between the refused 8.5k schema and the accepted 1.4k one. The break, 7.104.00's schema, measures
  8,506 and is refused.
- **Real path.** The product's own `proposal_schema` runs; there is no I/O.
- **Not a tautology.** The bound is a literal from a measurement against the service, recorded in the test; it is
  not computed by the code under test.
- **Fails on the break.** Line 259: `8506 < 2500`.
- **Stable.** Green 3/3 after the restore; a pure function.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark. Its body is the one the
  earlier ACCEPT judged; only the file's fixtures moved, which is why the digest changed and this verdict replaces
  the earlier one.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.109.01, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
