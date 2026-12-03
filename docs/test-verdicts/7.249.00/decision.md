---
item: 7.249.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/160
sha: c234f26e2
tree: 401c4335d309520ae78e953acc9a73908da9a932
---

## Reasons

Tests only, in three new test modules (api/test/test_research_route_rules_workspace.py, jobs/persona_generator/test/test_persona_save_workspace.py, research/test/test_research_step_status_workspace.py); no production code changes, so the item adds or changes no product behaviour. They pin rules 7.237.00 brought (its Open, 'Rules no registered test pins'), so they and three existing tests are registered for 7.237.00: the research route's board refusal, no-feedback pre-check and methodology read in a workspace, the persona save's writable check, the kept-personas read (additive), the research steps' job-status writes (the shared model-call helper's, the synthesis and validation steps' own, and the error step's). Each is red when its call's workspace is turned to None and green on the code. The rest is the CHANGELOG, the version files, the baseline's template hashes and the registry.

Agreed. The staged change (`git diff --cached --stat HEAD`) is three new test modules, CHANGELOG, the version files, the baseline and the registry: no production code, so no behaviour a person or a caller sees changes, in any layer. The 8 tests it registers under 7.237.00 are accepted there, each red at its own assertion on a break that hands its call no workspace (the board refusal, the no-feedback check, the methodology read, the persona save's project check, the kept-personas read, the model step's, the synthesis and validation steps' and the error step's job-status writes); they close my 7.237.00 findings (b) and (c).
