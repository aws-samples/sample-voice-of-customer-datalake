---
item: 7.258.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/172
sha: c1234825a
tree: 6d907a1fd7844e49b523e4f90fe32a0720aeb851
---

## Reasons

A bug fix: a plan step's create_agent, create_workflow and duplicate_workflow from a workspace that still shares the deployment's data created the deployment's automation, around the refusal 7.240.00 gave the web app (the agents API's calls carry no workspace header). The plan step now refuses them with the server's sentence, nothing sent; nothing else changes. The registered tests are its regression tests.

Agreed. A plan approved in such a workspace made the deployment's automation where the web app refuses it: a wrong result, an approved write going around a refusal. The release refuses those three creates in the plan step, adds one GetItem of a workspace's META held to pk, sk and slug, and changes nothing else. Its regression tests are accepted, each red at its own assertion on a one-rule break (create_agent, create_workflow or duplicate_workflow not refused; default sharing; the flip ignored; a create outside any workspace refused; the copy's flip set; the slug read widened). Three of the refusal's fail-closed rules are pinned only by unregistered tests (a workspace the approver may not enter goes on; no sharing read fails open; a missing slug read as default): for Open.
