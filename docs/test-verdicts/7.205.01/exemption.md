---
item: 7.205.01
change: exemption all no-behaviour 90431ddd6cfd
proposed_by: voc-lead-3h/gate-b
reviewer: voc-eval/107
sha: 6f7c469d0
tree: 9db7f216a53ae330419241b1051c013081c095f4
---

## Reasons

Agreed. The gate patch touches no product root: the gate program (scripts/feature_gate/), its tests,
docs/feature-tests/README.md, the CHANGELOG and the versions. So no product suite has anything to run. (The tree
above also stages 7.204.00 and 7.205.00, whose product changes are their own items.)

I checked it in a scratch tree holding the staged `scripts/`, `docs/feature-tests/` and CHANGELOG.md. The gate's suite
(`pytest -c scripts/feature_gate/pytest.ini scripts/feature_gate/test`) was 620 passed. Each of eight breaks turned
named cases red at their own assertions, and each restore was byte-identical, after which the suite was 620 passed
again:
- a rejection's `at` not held to a sha's form: the 'yesterday', 'abc12' and 'ABCDEF12' rows (3);
- `at` made strict again (a short sha refused): `test_a_rejection_at_a_commit_unknown_here_holds[abcdef12]` among 8;
- the recorder allowed to share the proposer's root: the `recorded_by` and `refuses_the_exemptions_proposer` cases (5);
- the release check off: the 4 `sha_must_hold_the_items_release` cases and `refuses_a_deploy_without_the_release`;
- the run id matched as a substring again: `test_a_live_verdicts_run_is_matched_as_a_whole_id`;
- a fenced heading counted as the release: its fenced case;
- G8's first, the link check removed:
  `test_a_live_verdicts_evidence_staged_as_a_file_but_a_link_on_disk_never_counts`, now red at its own assertion,
  since its outside file names the run and the sha;
- G8's second, the on-disk check removed: the deleted-file case and
  `test_a_live_verdicts_evidence_that_cannot_be_read_is_a_problem_not_a_crash`, red at their assertions, no longer a
  crash.

So both of my 7.202.01 follow-ups are closed. The README describes the five rules as the code has them, and names what
stays allowed pending the owner: a run before the review, a future `time`, and nothing proving the run was the `b-`
check. The exemption's reason describes the change and its tests accurately.
