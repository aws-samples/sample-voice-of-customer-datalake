---
item: 7.240.00
test: voc-datalake/frontend/src/assistant/approvals/agentExecutors.test.ts::createAgent > refuses in a workspace that still shares the deployment's data, saying why, and sends nothing
digest: e282f6709f66699c703d9d119c1f02b02576ffdaff136c54ac44952bce0477f0
verdict: ACCEPT
evaluator: voc-eval/161
author: voc-mp-c/author
sha: bc32924cd
tree: 226e963e0158d6e9a0e44c4aad44ec4f19647f0c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Before the flip, a workspace other than default refuses the deployment's writes: the new-automation header and the assistant's create_agent say why and send nothing; the engagement API may read the workspaces table only for the workspace a write names.

## Command

```bash
bash scripts/pinned.sh npx --prefix voc-datalake/frontend vitest run --root voc-datalake/frontend src/assistant/approvals/agentExecutors.test.ts -t '^createAgent > refuses in a workspace that still shares the deployment'"'"'s data, saying why, and sends nothing$'
```

Every run below is this command (the three green runs with `--reporter=verbose` added: the same selection), from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above). The author's tree was not edited. Recorded at bc32924cd, the carry's base.

## Break

The assistant's create_agent sends in such a workspace.

```diff
diff --git a/voc-datalake/frontend/src/assistant/approvals/agentExecutors.ts b/voc-datalake/frontend/src/assistant/approvals/agentExecutors.ts
--- a/voc-datalake/frontend/src/assistant/approvals/agentExecutors.ts
+++ b/voc-datalake/frontend/src/assistant/approvals/agentExecutors.ts
@@ -29,7 +29,6 @@
   // As the Agents page's dialog: in a workspace that still shares the deployment's data the automation would be the
   // deployment's, and its call carries no workspace for the server to refuse (3g3-ui-agents).
   // The server's refusal's shape, so the card and the model read the same sentence (safeError.ts).
-  if (await automationRefusedNow(ctx.queryClient)) throw new ApiError(400, sharedUntilSwitchedText(), SHARED_UNTIL_SWITCHED_CODE)
   const agent = await agentsApi.create(args)
   void invalidateKeys(ctx.queryClient, keysFor.agents())
   return { summary: `Created agent "${agent.name}" (${agent.agent_id}), disabled.`, data: { agent_id: agent.agent_id } }
```

## Red

```
     × refuses in a workspace that still shares the deployment's data, saying why, and sends nothing 5ms
 Test Files  1 failed (1)
      Tests  1 failed | 2 skipped (3)
 FAIL  src/assistant/approvals/agentExecutors.test.ts > createAgent > refuses in a workspace that still shares the deployment's data, saying why, and sends nothing
AssertionError: expected 'The action failed before the server a…' to match /^Projects, people and agents are shar…/
- Expected:
+ Received:
 ❯ src/assistant/approvals/agentExecutors.test.ts:50:39
```

The failure is the test's own expectation, shown above.

## Green

After `agentExecutors.ts` was copied back and compared byte-identical to the staged file:

```
 ✓ src/assistant/approvals/agentExecutors.test.ts > createAgent > refuses in a workspace that still shares the deployment's data, saying why, and sends nothing 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/approvals/agentExecutors.test.ts > createAgent > refuses in a workspace that still shares the deployment's data, saying why, and sends nothing 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

```
 ✓ src/assistant/approvals/agentExecutors.test.ts > createAgent > refuses in a workspace that still shares the deployment's data, saying why, and sends nothing 4ms
 Test Files  1 passed (1)
      Tests  1 passed | 2 skipped (3)
```

## Reasons

- **Tests the item.** Refuses in a workspace that still shares the deployment's data, saying why, and sends nothing.
- **Real path.** The real routes, dialogs and hooks (participants routes over the suite's moto world; Projects, Agents and the assistant's executors over their mocked API; the CDK stack synthesised); nothing of the refusal under test mocked.
- **Not a tautology.** The expected texts and states are literals of the test, read from the DOM or the rules'
  answer, not values the code under test computed.
- **Fails on the break.** With the break (the assistant's create_agent sends in such a workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore, and its file passed before the breaks; no sleep.
- **Runs in the gate.** `brief` resolved the title, and the file holds no skip or only mark.
