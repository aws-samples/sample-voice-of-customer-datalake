---
item: 7.276.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_administrator_still_sees_what_is_known
digest: 279a27b07c7ba4c7eea79e6f2cc3cf56f6c2ece21958de5d43a74dbf066b9c6f
verdict: ACCEPT
evaluator: voc-eval/195
author: voc-mp-e/author
sha: 33fa45225
tree: 5e9aa1904a2ba2fd4e903fec5ab487c071513622
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

For anyone but a deployment administrator, a participants write never tells whether an email is already one of the deployment's people: a person's add answers 201 with what was sent (never the 409); a list's members and a project's link answer how many went ahead and what was refused; the fields are checked and the external rule asked before the lookup; an ask naming lists answers no counts and is capped on the people named. An administrator's answers are unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_administrator_still_sees_what_is_known
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 33fa45225, the carry's base.

## Break

An administrator's add of a known address is answered as anyone else's (201), not the 409.

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -253,7 +253,7 @@
     sub = _sub()
     fields = person_fields(body)
     admin = may_read_participants(_event())
-    if admin:
+    if False:
         item = create_person(table, email=email, email_lc=email_lc, fields=fields, origin='manual',
                              created_by=sub, workspace=None)
     else:
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py F         [100%]
voc-datalake/lambda/api/test/test_participants_email_probes.py:151: in test_an_administrator_still_sees_what_is_known
E   assert 201 == 409
FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_an_administrator_still_sees_what_is_known
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `participants_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An administrator still sees what is known.
- **Real path.** The real participants routes (`shared/participants_routes.py`, `participants_ask_routes.py`) through the API handler, the intake and the store, over the suite's in-memory tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses and bodies are the test's literals over its own fixtures (a known and a new address), not values computed.
- **Fails on the break.** With the break (an administrator's add of a known address is answered as anyone else's (201), not the 409), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/195 on voc-lead's carry of the email probes (voc-mp-e's patch on voc-mp-b's work) as 7.276.00 (tree 5e9aa190, at 33fa45225), the first record of this test: the Break, Red and Green above are this run's.
