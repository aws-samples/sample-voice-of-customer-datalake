---
item: 7.238.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/146
sha: c59b16400
tree: df3114db73e374e886a4e15c92a860c9ccd9c64b
---

## Reasons

The release fixes a bug: the Radar release extract asked for the surface 'utilities', which the model settings do not know, so an administrator's Utility pick never reached it. The guard (a source check over every surface name the Lambdas give) is the regression test that keeps the bug from coming back; no new behaviour is added. A fix needs an accepted regression test, which the two registered tests are.

Agreed. The extract's surface name reached no administrator's pick, a wrong result, and the release makes it the one the settings hold; the runtime warning is a log line for a computed name, not a capability. On the code before (HEAD's extract.py and model_config.py), the regression test is red at its own assertion (the extract ran on the default model, not the Utility pick) and the source check names the extract's `utilities`.
