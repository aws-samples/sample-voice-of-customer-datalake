---
item: 7.614.00
test: voc-datalake/frontend/e2e/tests/workspace-says-what-holds.spec.ts::a workspace says what the server holds (7.614.00) > the workspace delete dialog says when nobody can open it, not "now"
digest: e7cb97fc7ab1d60ccd888dc76e7f6abe7f21912ed811276a4b64096edad1b85a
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
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/workspace-says-what-holds.spec.ts -g '(^| )a workspace says what the server holds \(7\.614\.00\) the workspace delete dialog says when nobody can open it, not "now"$'
```

Every run below is this command, on the dev mock of a scratch tree whose files were made equal to the `sha` above, through the repository's own `scripts/mock-e2e.sh`: a fresh mock and Vite each run, this Playwright command from the e2e folder with the mock's ports, `--reporter=line --retries=0` appended (no retry), its switched pass stubbed. The author's tree was not edited.

## Break

The dialog's window is not the API's membership window: it says 60 seconds, the API's is 30.

```diff
diff --git a/voc-datalake/frontend/src/api/workspaceDeleteApi.ts b/voc-datalake/frontend/src/api/workspaceDeleteApi.ts
--- a/voc-datalake/frontend/src/api/workspaceDeleteApi.ts
+++ b/voc-datalake/frontend/src/api/workspaceDeleteApi.ts
@@ -47,4 +47,4 @@
  * dialog says it, never "now", and that a chat answer already running can still finish and a download link already
  * given works until it expires: those are not held to this window (7.614.00).
  */
-export const MEMBERSHIP_TTL_SECONDS = 30
+export const MEMBERSHIP_TTL_SECONDS = 60  // voc-eval break
```

## Red

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:86:3 › a workspace says what the server holds (7.614.00) › the workspace delete dialog says when nobody can open it, not "now"
  1) [admin] › tests/workspace-says-what-holds.spec.ts:86:3 › a workspace says what the server holds (7.614.00) › the workspace delete dialog says when nobody can open it, not "now"
    Error: expect(locator).toContainText(expected) failed
      - Expect "toContainText" getByRole('dialog', { name: 'Acme Outfitters Kiosk is being deleted', exact: true }).getByRole('status') with timeout 15000ms
      - waiting for getByRole('dialog', { name: 'Acme Outfitters Kiosk is being deleted', exact: true }).getByRole('status')
           - unexpected value "Within 60 seconds nobody can open it any more; a chat answer already running can still finish, and a download link already given works until it expires.Its data is deleted in the background, starting at about 7:16 AM (some 20 minutes from now)."
       98 |
       99 |     const done = dialogNamed(page, `${KIOSK.name} is being deleted`).getByRole('status')
    > 100 |     await expect(done).toContainText('Within 30 seconds nobody can open it any more')
      101 |     await expect(done).not.toContainText('gone for every member now')
      102 |   })
      103 | })
  1 failed
    [admin] › tests/workspace-says-what-holds.spec.ts:86:3 › a workspace says what the server holds (7.614.00) › the workspace delete dialog says when nobody can open it, not "now"
```

## Green

After `workspaceDeleteApi.ts` was copied back and compared byte-identical, three runs, each on a fresh mock and Vite, with no retry:

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:86:3 › a workspace says what the server holds (7.614.00) › the workspace delete dialog says when nobody can open it, not "now"
  1 passed (3.0s)
```

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:86:3 › a workspace says what the server holds (7.614.00) › the workspace delete dialog says when nobody can open it, not "now"
  1 passed (2.9s)
```

```
[1/1] [admin] › tests/workspace-says-what-holds.spec.ts:86:3 › a workspace says what the server holds (7.614.00) › the workspace delete dialog says when nobody can open it, not "now"
  1 passed (2.7s)
```

## Reasons

- **Tests the item.** The workspace delete dialog says when nobody can open it, not "now".
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (the dialog's window is not the API's membership window: it says 60 seconds, the API's is 30), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore.
- **Runs in the gate.** `brief` resolved the test; it carries no skip or only mark.
- Recorded by voc-eval/248 as 7.614.00's e2e (voc-mp-d's 3a7aede7a, pre-judged GO at 06:27) at 83d086ada. The break is the product-code one of the rule this test was pre-judged on (the dialog's window, not the locale's words, which the gate does not count as product code), through scripts/mock-e2e.sh's two passes.
