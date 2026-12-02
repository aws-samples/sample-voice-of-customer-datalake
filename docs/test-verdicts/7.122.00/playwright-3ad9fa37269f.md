---
item: 7.122.00
test: voc-datalake/frontend/e2e/tests/source-default-pii.spec.ts::sources without a profile: redact by default > mock: the legacy hint, Add at Redact, switch the default, save, reload; the contact notice
digest: 276d4458efb56cc94ce4c2b9995712e528f3033d0923c1c7311a7a9b8ec13c8b
verdict: ACCEPT
evaluator: voc-eval/123
author: voc-p7110-00/author
sha: e60e59184
tree: 862d772b2e71e1125d6e6933e3c0e0643428151d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---
## Item

Privacy by default: on the Sources page an admin sees what sources without a profile get. An older deployment shows
the legacy hint (it keeps "Keep as received" until switched), a new profile starts at Redact, and switching the
default to Redact and saving sends it with the profiles and keeps it after a reload, the hint gone. A form's contact
answers carry a notice that names are dropped and emails replaced, with a link to change the forms' policy.

## Command

```bash
bash scripts/pinned.sh env E2E_MOCK=1 npx --prefix voc-datalake/frontend/e2e playwright test -c voc-datalake/frontend/e2e/playwright.config.ts voc-datalake/frontend/e2e/tests/source-default-pii.spec.ts -g '(^| )sources without a profile: redact by default mock: the legacy hint, Add at Redact, switch the default, save, reload; the contact notice$'
```

Every run below selected this one test the same way, on the dev mock on its own port pair: the mock
(`PORT=3418 node mock-server.js`) and the web app (`npx vite --port 5418 --strictPort`, its API at the mock) started
from `voc-datalake/frontend`, and from `voc-datalake/frontend/e2e`:
`E2E_MOCK=1 E2E_SITE=http://localhost:5418 E2E_API=http://localhost:3418 E2E_OUT=<scratch> npx playwright test tests/source-default-pii.spec.ts`
(the spec holds this one test). The test saves to the mock, which keeps its state in its process, so the mock was
restarted fresh before every run. The runs used the staged tree d71d245a (on 431b352de) in the author's worktree,
the one place with this e2e folder's dependencies installed. The file was compared with `cmp` against the staged
blob after the restore. It went green once before the break.

## Break

The Sources page saves the profiles only, never the default the admin switched (`settingsToWire`):

```diff
diff --git a/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx b/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx
--- a/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx
+++ b/voc-datalake/frontend/src/components/SourcesManager/SourcesManager.tsx
@@ -61,5 +61,5 @@
 function settingsToWire({ profiles, defaultPii }: SourcesDraft, read: PiiPolicy | null): SourceSettingsWire {
   const sources = toWire(profiles)
-  return defaultPii === null || defaultPii === read ? { sources } : { sources, default_pii: defaultPii, default_pii_read: read }
+  return { sources }
 }
 
```

## Red

```
Running 1 test using 1 worker
  ✘  1 [admin] › tests/source-default-pii.spec.ts:41:3 › sources without a profile: redact by default › mock: the legacy hint, Add at Redact, switch the default, save, reload; the contact notice (4.2s)
    Error: source-default-pii: <scratch>/screens/admin-dark-source-default-pii.png
    expect(received).toEqual(expected) // deep equality
    - Array []
    + Array [
    +   "Error: PUT /settings/sources body",
    + ]
  1 failed
```

The step's first failing assertion is the PUT body's `default_pii: 'redact'` (`expect(body, 'PUT /settings/sources
body').toMatchObject(...)`), which the spec collects through its `assertStep` helper.

## Green

After `SourcesManager.tsx` was written back from the staged blob and `cmp` showed it byte-identical (a fresh mock for
each run):

```
  ✓  1 [admin] › tests/source-default-pii.spec.ts:41:3 › sources without a profile: redact by default › mock: the legacy hint, Add at Redact, switch the default, save, reload; the contact notice
  1 passed (8.5s)
```

```
  ✓  1 [admin] › tests/source-default-pii.spec.ts:41:3 › sources without a profile: redact by default › mock: the legacy hint, Add at Redact, switch the default, save, reload; the contact notice
  1 passed (9.3s)
```

```
  ✓  1 [admin] › tests/source-default-pii.spec.ts:41:3 › sources without a profile: redact by default › mock: the legacy hint, Add at Redact, switch the default, save, reload; the contact notice
  1 passed (8.3s)
```

## Reasons

- **Tests the item.** Through the real page, the test sees the legacy hint and the old default checked, adds a source
  that starts at Redact, switches the default and the forms source to Redact, saves, and asserts the PUT body
  (`default_pii: 'redact'`, the new profile and the forms source at Redact) and its 200. After a reload it sees the
  default kept and the hint gone, then the form builder's contact notice and its link to the policies.
- **Real path.** The real web build in a browser against the dev mock (which serves the PII default and its 409), the
  e2e suite's mock lane.
- **Not a tautology.** The texts, values and the link are literals; the body is the request the page sent, seen on
  the network.
- **Fails on the break.** With the default left out of the save, the PUT body check fails.
- **Stable.** Green 3/3, each on a fresh mock; Playwright's web-first expectations, no sleep.
- **Runs in the gate.** `brief` resolved the title; the spec is in the mock list (`e2e/lib/env.ts`).
- **Judged again** by voc-eval/28 on 7.133.00's committed tree (494f2e2d; its digest moved with e2e/lib/env.ts): the same break, the save dropping the changed default, red at the PUT body check, then green 3/3 (8.3, 8.4, 8.5 s), a fresh mock for each run.
- **Judged again** by voc-eval/67 on voc-lead's carry of 7.170.00 (tree 804db9ff, at 521b43e37; the spec or a file it imports moved, so its digest did): the same break, red at the step's own `PUT /settings/sources body` check (4.2s), then green 3/3 (7.7 s, 7.6 s, 7.5 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/88 on voc-lead's carry of 7.158.00 as 7.182.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 3b498d62, at b8936e74e; the spec or a file it imports moved, so its digest did): the same break, red at the step's own `PUT /settings/sources body` check (4.2s), then green 3/3 (7.7 s, 7.5 s, 7.6 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/95 on voc-lead's carry of 7.188.00 onto 7.186.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 1932f7f5, at a6f0f548a; the spec or a file it imports moved, so its digest did): the same break, red at the step's own `PUT /settings/sources body` check (4.4s), then green 3/3 (8.0 s, 7.7 s, 7.8 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/111 on voc-lead's carry of 7.175.00 as 7.210.00 (env.ts's MOCK_SPEC_NAMES merged with both names; tree 881b4473, at c86d8cde6; the spec or a file it imports moved, so its digest did): the same break, red at the step's own `PUT /settings/sources body` check (4.9s), then green 3/3 (10.9 s, 10.5 s, 8.2 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/113 on voc-lead's carry of 7.177.00 as 7.212.00 (env.ts's MOCK_SPEC_NAMES gains knowledge-reject; tree bf2cfac6, at 560b1667f; the spec or a file it imports moved, so its digest did): the same break, red at the step's own `PUT /settings/sources body` check (4.3s), then green 3/3 (7.8 s, 8.3 s, 7.7 s), with the brief's exact mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
- **Judged again** by voc-eval/123 on voc-lead's carry of voc-mp-e's 9f776afc6 as 7.217.01 (MOCK_SPEC_NAMES moved out of env.ts into e2e/lib/mock-specs.ts, which no digest reads; env.ts changed once, so the spec's digest did; tree 862d772b, at e60e59184): the same break, red at the step's own `PUT /settings/sources body` check (4.3s), then green 3/3 (7.7s, 7.7s, 8.8s), with the brief's mock commands, a fresh mock each run, in a scratch tree equal to the staged web app and mocks.
