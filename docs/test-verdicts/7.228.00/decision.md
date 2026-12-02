---
item: 7.228.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/devwin
reviewer: voc-eval/136
sha: 010e34949
tree: c5417871847f09e6a31a7e262589d32630298583
---

## Reasons

The project's own tooling and its README: npm run dev failed on Windows with spawn EINVAL (scripts/dev-with-mock.mjs spawned npm.cmd without a shell), fixed in scripts/, which is no product root. No change to the app's code, routes or data; the web app's bundle takes two patch-level dependency fixes (fast-xml-parser 5.12.1 and fast-xml-builder 1.3.2, recorded under Security in the CHANGELOG). Recorded like 7.214.00, 7.215.00 and 7.217.00's tooling fixes.

Agreed. The fix is in scripts/, which is no product root, and its reason now says what the deployed bundle takes: two patch-level dependency fixes. fast-xml-parser 5.12.1 and fast-xml-builder 1.3.2 are runtime dependencies under @aws-amplify/storage. Neither is the app's code, a route or its data, and both are recorded under Security. So the item adds or changes no product behaviour of its own, as 7.214.00, 7.215.00 and 7.217.00's tooling fixes did. Only the CHANGELOG, the registry and this record moved from the tree I first reviewed (49a30fcf).
