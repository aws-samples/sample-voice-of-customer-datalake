---
item: 7.168.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/64
sha: 2b972eaed
tree: d5d454782f53b6867ed1ab4939210a4732e9e6e5
---

## Reasons

A bug fix (no new route, row or resource): Administration's Needs attention counted a person with no saved way of working on every deployment, though only the engineering agents' dial reads it, so where those agents do not run it raised a false alert; the fix counts it, and reads the users for it, only on a deployment that runs them (isEngineeringAvailable). Its regression tests, Settings.test.tsx "counts no way of working on a deployment without the engineering agents, where it changes nothing" and "counts none from users already read elsewhere either, without the engineering agents", fail on the code before it.
