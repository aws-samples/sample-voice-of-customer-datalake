---
item: 7.217.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/122
sha: e4d20681b
tree: 0c71810a5878b3aed58b713ef156851fd5e7bdf8
---

## Reasons

Tooling only: scripts/mock-e2e.sh (the opt-in dev-mock e2e step) starts the mock with PORT=0 and Vite with no --port (its own search, strict on a given port) and reads the ports they bound from their ready lines, and lib/stacks/voice-relay.test.ts starts the relay bundle with PORT=0 through a test-side wrapper that prints the port its server bound, instead of probing a free port and binding it later. No product root changes (no app code, route, stored data, stack, mock route or relay code), so no behaviour of the product is added or changed; 7.214.00, the same fix for the mock tests, landed as no-behaviour.

Agreed. The staged change is 94715c4c9's three tooling files: scripts/mock-e2e.sh, scripts/mock-e2e.test.mjs and lib/stacks/voice-relay.test.ts (a test). They differ from that commit only in one comment line each, the release number 7.218.00 renumbered to 7.217.00. Beyond those it changes only the CHANGELOG, the six version files, the baseline's four template hashes (which move with the version), the registry and this record. No product file changes: no app code, mock route or relay code.
