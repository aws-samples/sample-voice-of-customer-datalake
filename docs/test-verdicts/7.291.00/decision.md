---
item: 7.291.00
change: kind feature -> plumbing
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/215
sha: b2146e06e
tree: 53fe1cb0b92ecb3bb32a27c260b0db991948982f
---

## Reasons

The platform's Node runtime and its pin, no behaviour change: the three Node Lambdas run nodejs24.x (was nodejs26.x), CI sets up exactly 24.22.3, engines.node and the lockfiles take 24 and no other, .nvmrc and .node-version name the pin, the docs say 24. No route, page, data or flow changes; the same code runs on 24.22.3, which every suite and the CDK tests run on. Pinned at the unit layer by the two accepted TestNodePin tests (the Node Lambdas run the pin's major; every package takes it and no other). The live check stays the Mac's deploy of b- on 24.22.3, after the landing.

Agreed. Nothing a person does changes: the item moves the Node the platform runs on and pins it, and the same code runs on 24.22.3 in every suite and the CDK tests. The unit layer holds by the two accepted TestNodePin tests, each red at its own assertion on its rule's break (the plan step's Lambda on another major; the stream package's engines taking Node 25). Its three other TestNodePin tests (both pin files, every workflow, the agent images) stay registered unaccepted: they read only files the gate does not count as product code, so no allowed break reaches them; widening the gate's roots is a follow-up of its own. The dropped `platform-only` exemption could never have closed the e2e layer, and a plumbing item has none to close.
