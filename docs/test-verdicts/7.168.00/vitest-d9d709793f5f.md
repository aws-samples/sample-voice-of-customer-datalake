---
item: 7.168.00
test: voc-datalake/frontend/src/pages/Settings/Settings.test.tsx::needs attention > counts no way of working on a deployment without the engineering agents, where it changes nothing
digest: 8ad24ff0dfb14ffd05d97c81c39de14658bb0c72c797a54f903af5ad1aec6cca
verdict: ACCEPT
evaluator: voc-eval/118
author: voc-mp-c/author
sha: 67dc27ecc
tree: eb0ffb2b045b3ed4891a68c4570a27e8539418ef
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A fix: Administration's "Needs attention" no longer asks an administrator to set a person's way of working with AI on a deployment where that setting changes nothing. The "no way of working set" item, and its badge on Privacy & access, count only on a deployment that runs the engineering agents (`isEngineeringAvailable`), whether or not the Agents menu shows; the users are read for it only there, and users another page read are not counted without it either.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/pages/Settings/Settings.test.tsx -t '^needs attention > counts no way of working on a deployment without the engineering agents, where it changes nothing$'
```

Every run below is this command, from the root of a scratch tree whose `voc-datalake/frontend/src` was made equal to
the author's staged tree (e03bda3b; nothing unstaged), with the same top-level frontend files (only the version in
package.json and its lock differ). The whole file passed 35 there before the breaks. The author's tree was not edited.
The three green runs add `--reporter=verbose` (the same selection; vitest 5 prints the passing test's own line only
with it when not on a terminal). Recorded at 73c55ea39 (origin, an ancestor of the author's HEAD), as the author asked.

## Break

The users are read for any administrator again (`enabled: admin`), whatever the deployment runs; the count keeps its gate.

```diff
diff --git a/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts b/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts
--- a/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts
+++ b/voc-datalake/frontend/src/pages/Settings/useAdminAttention.ts
@@ -69,7 +69,7 @@
   const admin = ready && viewer.isAdmin
   const agents = admin && viewer.agentsShown
   const ways = admin && isEngineeringAvailable()
-  const users = useQuery({ queryKey: usersKey(), queryFn: () => api.getUsers(), enabled: ways })
+  const users = useQuery({ queryKey: usersKey(), queryFn: () => api.getUsers(), enabled: admin })
   const sources = useQuery({ queryKey: sourcesStatusKey(), queryFn: () => api.getSourcesStatus(), enabled: ready })
   const capacity = useModelCapacity(admin)
   const connections = useQuery({ queryKey: engineeringConnectionsKeys.list(), queryFn: engineeringConnectionsApi.list, enabled: agents })
```

## Red

```
     × counts no way of working on a deployment without the engineering agents, where it changes nothing 163ms
 Test Files  1 failed (1)
      Tests  1 failed | 34 skipped (35)
 FAIL  src/pages/Settings/Settings.test.tsx > needs attention > counts no way of working on a deployment without the engineering agents, where it changes nothing
AssertionError: expected "vi.fn()" to not be called at all, but actually been called 1 times
Received:
 ❯ src/pages/Settings/Settings.test.tsx:223:30
```

## Green

After the file was copied back and compared byte-identical:

```
✓ src/pages/Settings/Settings.test.tsx > needs attention > counts no way of working on a deployment without the engineering agents, where it changes nothing 160ms
 Test Files  1 passed (1)
      Tests  1 passed | 34 skipped (35)
```

```
✓ src/pages/Settings/Settings.test.tsx > needs attention > counts no way of working on a deployment without the engineering agents, where it changes nothing 155ms
 Test Files  1 passed (1)
      Tests  1 passed | 34 skipped (35)
```

```
✓ src/pages/Settings/Settings.test.tsx > needs attention > counts no way of working on a deployment without the engineering agents, where it changes nothing 156ms
 Test Files  1 passed (1)
      Tests  1 passed | 34 skipped (35)
```

## Reasons

- **Tests the item.** On a deployment without the engineering agents, an administrator on a taxonomy tab sees the Sources badge (the paused source still counts) and an unbadged Privacy & access tab, and no users are read. That is the fix's promise: no false alert, and no read, where the setting changes nothing.
- **Real path.** The real Settings page and `useAdminAttention` render in the suite's DOM with a real query client;
  only the API client is mocked at its edge, and the runtime config's `isEngineeringAvailable`, which is the
  deployment's feature flag.
- **Not a tautology.** The texts and names are literals; the strip and the tabs are read from the DOM, and the read is
  observed on the mock.
- **Fails on the break.** With the users read for any administrator, the last assertion fails (`getUsers` called). With the whole gate undone, the badge check fails first.
- **Stable.** Green 3/3 after the restore, and the whole file 35 passed before the breaks; no timers or sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
- **Judged again** by voc-eval/118 on voc-lead's carry of voc-mp-e's 2c58e9248 as 7.215.00 (tree eb0ffb2b, at 67dc27ecc): the suite's vitest.config.ts now starts its workers with --disable-wasm-trap-handler, which moved the digest; the test is unchanged. The same break; the Break, Red and Green above are this run's.
