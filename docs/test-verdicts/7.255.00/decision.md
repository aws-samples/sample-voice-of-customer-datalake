---
item: 7.255.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval/167
sha: f9a8d126c
tree: 5d0434a4de7d1e82c25dbae8d5f973ef7f6e5a69
---

## Reasons

Test tooling with no product behaviour: the eval harness's case fixtures gain a failing route ($error) and the cases a seventh case (lambda/stream/src/evals), run by the evals' own tests and the opt-in command; nothing a person does in the app reaches them, and nothing deployed changes (the stream Lambda's bundle has no new entry; the stack templates differ only by the version string). Its unit tests pin the route failure both ways and the case's run.

Agreed. The change is the eval harness under `lambda/stream/src/evals` (case.ts, runner.ts, cases.json and their tests), run by the evals' own tests and the opt-in command. On voc-mp-c's doubt about the stream Lambda's asset: the function is a NodejsFunction (`lib/stacks/api-assistant-lambdas.ts`), whose asset hash in the pinned aws-cdk-lib is the bundle's output (`assetHashType: options.assetHash ? CUSTOM : OUTPUT`, aws-lambda-nodejs/lib/bundling.js); its esbuild entry is `src/handler.ts`, and nothing outside `src/evals` imports from it (the one mention is a comment in tools/test-fixtures.ts), so the deployed bundle and its asset hash are unchanged. The baseline's four moved template hashes are the version string's: the same four stacks move on a tests-only release (7.252.00) and on one that edits the stream's bundled source (7.254.00), so the baseline does not see the stream's code either way. The route failure is pinned by accepted tests red at their own assertions (a `$error` answered as a value; a malformed one taken).
