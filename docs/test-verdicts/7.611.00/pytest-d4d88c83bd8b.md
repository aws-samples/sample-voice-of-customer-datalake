---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_label_of_names_an_item_only_for_a_key_that_holds_its_id[silver-source0-None]
digest: e00942d507a66c91d3c119e98b1ad2ea192dc4a87f7f8cd471243e2c29f5bdba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 387aff953
tree: 2bcdc771c35a0abd96996227938679cc687bd7ce
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_label_of_names_an_item_only_for_a_key_that_holds_its_id[silver-source0-None]'
```



## Break

A Silver key's platform segment is no longer held to the plain-name rule.

```diff
diff --git a/voc-datalake/lambda/shared/gone_labels.py b/voc-datalake/lambda/shared/gone_labels.py
--- a/voc-datalake/lambda/shared/gone_labels.py
+++ b/voc-datalake/lambda/shared/gone_labels.py
@@ -77,7 +77,7 @@
     parts = source.split('/')
     if family == 'silver' and len(parts) >= _SILVER_PARTS and source.startswith(SILVER_PREFIX):
         platform, feedback_id = parts[1], parts[2]
-        return (platform, feedback_id) if _PLAIN.match(platform) and _PLAIN.match(feedback_id) else None
+        return (platform, feedback_id) if _PLAIN.match(feedback_id) else None  # voc-eval break
     if family == 'raw' and source.startswith(LABELLED['raw']):
         archive = parse_item_key(source)
         platform = parts[1]
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:343: in test_label_of_names_an_item_only_for_a_key_that_holds_its_id
E   AssertionError: assert ('h.dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa') == None
E    +  where ('h.dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa') = <function label_of at 0xfa2830d42610>('silver', 'silver/h.dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/0123456789abcdef.json')
E    +    where <function label_of at 0xfa2830d42610> = gone_labels.label_of
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_label_of_names_an_item_only_for_a_key_that_holds_its_id[silver-source0-None]
========================= 1 failed, 1 warning in 0.15s =========================
```

## Green

After `gone_labels.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.11s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.10s =========================
```

## Reasons

- **Tests the item.** Label of names an item only for a key that holds its id.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a Silver key's platform segment is no longer held to the plain-name rule), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). This case's break is the plain-name rule of its own platform segment, the rule this case pins (its function was pre-judged GO at 40167f218 on another case).
- **Judged again** by voc-eval2/1 on tree 7f93c54a at ab314f6812627aaad5376a2c10408a43b9527db3 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-eval's 07:19 claim (voc-mp-d's four carried as ab314f681).
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's last two (at 387aff953, tree 2bcdc771), for its own evaluator, voc-eval2: train carry of voc-mp-d's last two edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
