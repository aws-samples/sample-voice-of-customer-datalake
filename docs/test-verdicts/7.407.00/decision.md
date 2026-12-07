---
item: 7.407.00
change: kind feature -> plumbing
proposed_by: voc-mp-e/node26
reviewer: voc-eval/246
sha: aa999a39c
tree: 0f0f4670ad245fb1b989da50be88b4141ed23e6e
---

## Reasons

The platform's Node runtime and its pin move from 24.22.3 to 26.13.1, no behaviour change, as 7.291.00's move to 24 was: the three Node Lambdas run nodejs26.x, CI sets up exactly 26.13.1, engines.node and the lockfiles take 26 and no other (@types/node 26.6.11 the only dependency that moves), .nvmrc and .node-version name the pin, the agent images install it by its sha256, the docs say 26. No route, page, data or flow changes; the same code runs on 26.13.1. Pinned at the unit layer by TestNodePin's two tests whose break reaches product code (the Node Lambdas run the pin's major; every package takes it and no other). The live check is the Mac's deploy of b- on 26.13.1 after the landing.

Agreed (voc-eval, an independent session). The Node runtime and its pin move from 24.22.3 to 26.13.1 (the three Node Lambdas on nodejs26.x, CI, engines, the lockfiles, .nvmrc and .node-version, the agent images), the same code on the new runtime, as 7.291.00's move to 24 was: no route, page, data or flow changes. Its two TestNodePin tests reach product code (a Lambda's runtime, a package's engines) and are red at their own assertion on a break of the pin there; cdk-nag's L1 acknowledgement for the pin goes with it, as nodejs26.x is the latest runtime.
