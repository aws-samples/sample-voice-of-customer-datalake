---
item: 7.235.00
test: voc-datalake/frontend/e2e/tests/participants-readers.spec.ts::participants readers > a non-administrator reads why on the asks, not an empty list
digest: d0eba8d162c33e56b45b73c4e7fa1e0bb9cc7cf249a08a83b70c2eccb594edf1
verdict: ACCEPT
evaluator: voc-eval/143
author: voc-mp-b/author
sha: 1d3340636
tree: 30c36c4ad49cc8e653cc075c6a19efa749d6c024
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Only a deployment administrator reads the deployment's participants: a non-administrator's participants reads are refused with a 403 that says why, and the web app shows that reason in an alert on each tab, never the tab's empty state nor a retry.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/participants-readers.spec.ts -g '(^| )participants readers a non-administrator reads why on the asks, not an empty list$'
```

Run on the dev mock of a scratch tree whose `voc-datalake/frontend` was made equal to the carry's staged tree (the
`tree` above), through the repository's own `scripts/mock-e2e.sh` (a fresh mock API and vite for each run, on ports
of its own), its Playwright command narrowed to this test: `npx playwright test -c playwright.config.ts
--reporter=line --retries=0 --workers=1 -g '<the title>' tests/participants-readers.spec.ts`, from the scratch tree's
`e2e` folder. The author's tree was not edited; the servers were stopped after each run.

## Break

The asks list hands its refusal notice no error, so a refused read shows the retry, not why.

```diff
diff --git a/voc-datalake/frontend/src/pages/Participants/AsksList.tsx b/voc-datalake/frontend/src/pages/Participants/AsksList.tsx
--- a/voc-datalake/frontend/src/pages/Participants/AsksList.tsx
+++ b/voc-datalake/frontend/src/pages/Participants/AsksList.tsx
@@ -43,7 +43,7 @@
   const asks = useQuery({ queryKey: participantsKeys.asks(projectId), queryFn: () => participantsApi.getAsks(projectId) })
 
   if (asks.isPending) return <p role="status" className="text-sm text-muted">{t('loading')}</p>
-  if (asks.isError) return <ParticipantsReadFailed error={asks.error} onRetry={() => void asks.refetch()} retrying={asks.isFetching} message={t('asks.loadFailed')} />
+  if (asks.isError) return <ParticipantsReadFailed error={undefined} onRetry={() => void asks.refetch()} retrying={asks.isFetching} message={t('asks.loadFailed')} />
   return (
     <>
       {asks.data.length === 0 ? <p className="card text-sm text-muted">{t('asks.empty')}</p> : (
```

## Red

```
[1/1] [admin] › tests/participants-readers.spec.ts:55:3 › participants readers › a non-administrator reads why on the asks, not an empty list
  1) [admin] › tests/participants-readers.spec.ts:55:3 › participants readers › a non-administrator reads why on the asks, not an empty list
    Error: expect(locator).toBeVisible() failed
    Locator: getByRole('alert').filter({ hasText: 'only an administrator can see people, lists and asks' })
    Expected: visible
    Timeout: 15000ms
    Error: element(s) not found
      34 |   await page.goto(site(`/participants/${tab}`), { waitUntil: 'domcontentloaded' })
      35 |   await expect(page.getByRole('heading', { name: 'Participants', level: 1 })).toBeVisible()
    > 36 |   await expect(page.getByRole('alert').filter({ hasText: ADMIN_ONLY })).toBeVisible()
      37 |   await expect(page.getByText(EMPTY[tab])).toHaveCount(0)
      38 |   await expect(page.getByRole('button', { name: 'Try again' })).toHaveCount(0)
      39 | }
  1 failed
    [admin] › tests/participants-readers.spec.ts:55:3 › participants readers › a non-administrator reads why on the asks, not an empty list
```

The spec's own `toBeVisible()` on the refusal's alert failed: the tab showed no reason.

## Green

Restored from a byte copy (compared equal), then three runs, each on a fresh mock and vite, with no retry:

```
  1 passed (2.5s)
```

```
  1 passed (2.5s)
```

```
  1 passed (2.4s)
```

## Reasons

- **tests_item**: a non-administrator's asks tab reads why it is refused, in an alert, and neither the tab's empty
  state nor a retry: the item's "a refused read is not no participants".
- **real_path**: the real app (vite over the scratch frontend) against the dev mock, which refuses the non-admin
  user's participants reads with the API's own 403 and sentence; the spec marks those calls as that user.
- **fails_on_break**: with the break, the alert's `toBeVisible()` fails at its own step.
- **not_tautology**: the refusal's words and the empty states are the spec's literals and the mock's answers.
- **stable_3x**: three green runs, 1 passed each, with `--retries=0`; the waits are Playwright's own locator
  assertions.
- **runs_in_gate**: a test in the mock run's spec list (e2e/lib/mock-specs.ts has `participants-readers`), named by
  `-g`; its skip (on the mock, a project other than admin) did not fire for the admin project.
