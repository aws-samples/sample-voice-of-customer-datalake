---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_form_imports_messages_carry_their_queued_time
digest: af4047769da188f0e0ef6af5bf40e56efa00d994e4f6d206e12f3f5d1b336875
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's (d) (12-15 18:05 "yes to (d)"; 18:21 "(2) yes: refuse messages queued before the erasure; after it, refuse only for a person's or item's erasure request, not a whole-source erase or reten…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_form_imports_messages_carry_their_queued_time
```



## Break

A form import keeps a message's carried ingested_at.

```diff
diff --git a/voc-datalake/lambda/api/feedback_form_handler.py b/voc-datalake/lambda/api/feedback_form_handler.py
--- a/voc-datalake/lambda/api/feedback_form_handler.py
+++ b/voc-datalake/lambda/api/feedback_form_handler.py
@@ -2493,7 +2493,7 @@
     if not PROCESSING_QUEUE_URL:
         return len(messages), []
     return send_batches(sqs, PROCESSING_QUEUE_URL,
-                        [json.dumps(workspace_payload(stamped(message), context), default=str)
+                        [json.dumps(workspace_payload({**stamped(message), **message}, context), default=str)  # voc-eval break
                          for message in messages], first=1)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py F               [100%]
voc-datalake/lambda/shared/test/test_queued_producers.py:65: in test_a_form_imports_messages_carry_their_queued_time
E   AssertionError: assert ['2026-12-15T...:00:00+00:00'] == ['2026-12-15T...:00:00+00:00']
E     
E     At index 1 diff: '2026-12-01T08:00:00+00:00' != '2026-12-15T12:00:00+00:00'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_queued_producers.py::test_a_form_imports_messages_carry_their_queued_time
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `feedback_form_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_queued_producers.py .               [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

## Reasons

- **Tests the item.** A form imports messages carry their queued time.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a form import keeps a message's carried ingested_at), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
