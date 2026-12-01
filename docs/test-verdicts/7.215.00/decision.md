---
item: 7.215.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/wasmtrap
reviewer: voc-eval/118
sha: 67dc27ecc
tree: e8148fd5d5b7846989dd190299cfbf6f402e3f0f
---

## Reasons

Test tooling only: the frontend, CDK and stream suites' vitest.config.ts start their workers with --disable-wasm-trap-handler (never under Stryker), which stops a worker dying with SIGSEGV as it starts. No product root changes (no app code, route, stored data or stack), so it adds or changes no behaviour of the product. Its six worker-flags specs pin the configs, but a config is test tooling, which the gate does not take as a regression break; they run in validate.sh's three vitest steps.

Agreed. Under voc-datalake, the staged change is the three vitest.config.ts files (one `execArgv` line each), the three worker-flags spec files, the version files and the stack baseline's four template hashes. That code is 2c58e9248's. Nothing changes in the app, a route, stored data or a stack.

I tried the other kind first and it doesn't hold. Breaking the frontend and CDK configs is refused by the gate as "not product code". The stream config's break was accepted only because it sits under lambda/, though it is test tooling too; that acceptance went with the six specs out of the registry. So the fix has no product break for a regression test to go red on, and no-behaviour is the honest kind.
