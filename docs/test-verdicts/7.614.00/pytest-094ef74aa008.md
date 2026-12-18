---
item: 7.614.00
test: voc-datalake/lambda/api/test/test_chat_workspace.py::test_a_failed_status_read_for_a_platform_admin_is_the_routes_service_error
digest: 73058aaf8a4f0b9534b74ac6d4e49e280a57155c75ea13cd6fc434f3b665b072
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 83d086ada
tree: 6606b8aae2d6969e3ff57d543d529769d4f6592e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_chat_workspace.py::test_a_failed_status_read_for_a_platform_admin_is_the_routes_service_error
```



## Break

A failed read of the workspace's status counts it live.

```diff
diff --git a/voc-datalake/lambda/shared/request_workspace.py b/voc-datalake/lambda/shared/request_workspace.py
--- a/voc-datalake/lambda/shared/request_workspace.py
+++ b/voc-datalake/lambda/shared/request_workspace.py
@@ -178,7 +178,7 @@
         return is_active(_workspaces_table(), ws)
     except (ClientError, BotoCoreError) as exc:
         logger.exception('Error reading the workspace status')
-        raise ServiceError(public_error) from exc
+        return True  # voc-eval break
 
 
 def current_role(ws: str, sub: str) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py F                    [100%]
voc-datalake/lambda/api/test/test_chat_workspace.py:352: in test_a_failed_status_read_for_a_platform_admin_is_the_routes_service_error
E   assert (200, None) == (500, False)
E     
E     At index 0 diff: 200 != 500
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_chat_workspace.py::test_a_failed_status_read_for_a_platform_admin_is_the_routes_service_error
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `request_workspace.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

## Reasons

- **Tests the item.** A failed status read for a platform admin is the routes service error.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a failed read of the workspace's status counts it live), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO). Recorded again at 83d086ada with voc-mp-d's 3a7aede7a and b94df5d6a in the tree (the e2e's shared signInAsMockCaller and the jscpd helpers moved its digest; both test-only, pre-judged GO): the same break.
