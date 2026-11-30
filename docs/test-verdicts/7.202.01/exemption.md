---
item: 7.202.01
change: exemption all no-behaviour 2da7e29b1f97
proposed_by: voc-lead-3h/gate-a
reviewer: voc-eval/106
sha: c4e6dc5f5
tree: ec0752ec69e20a3b0e0b605216ad6b5100c32a1a
---

## Reasons

Agreed. The staged change touches no product root: the gate program (scripts/feature_gate/), its tests, its README,
the CHANGELOG, the versions and the stack baseline's hashes. So no product suite has anything to run.

I checked the rule in a scratch tree holding the staged `scripts/` and `docs/feature-tests/`. The gate's suite
(`pytest -c scripts/feature_gate/pytest.ini scripts/feature_gate/test`) was 598 passed. Each of ten breaks of the rule
turned named cases red, and each restore was byte-identical, after which the suite was 598 passed again. The three the
author named:
- the live-only closing branch removed from `ratchet._closed`: 8 fail, the e2e, all-layers, off-line sha, staged
  evidence, written-record and stats cases;
- untracked evidence counted again in `checks._evidence_present`: `test_a_live_verdicts_untracked_evidence_never_counts`;
- the change-line match dropped from `records.live_problems`: `test_a_live_verdict_holds_for_the_exemption_it_was_recorded_for`.

And seven of mine:
- a result other than `pass` accepted: its `result 'fail'` case;
- a sha that is no commit here accepted: 2 cases;
- a live-only exemption of any layer taking a live verdict: 6 cases (unit and regression layers);
- the ratchet closing without the exemption's review: `test_a_live_verdict_closes_nothing_without_the_exemptions_review`;
- the ratchet closing a layer other than e2e: 8 cases, the "closes only the e2e layer, never another" ones among them;
- any time string accepted: 4 cases;
- check's own reading of the record not needing the review: `test_a_live_verdict_without_the_exemptions_review_closes_nothing`.

The README's "A live verdict" and the CHANGELOG describe this rule as the code has it. The CHANGELOG's "Not yet" names
three open questions for the owner and decides none of them. The exemption's reason describes the change and its
tests accurately.

The evidence's link check in `checks._evidence_present` is pinned too. In my first look its removal left the
suite green, though it is not redundant: `gitio.staged_file` reads only the index, so evidence staged as a
regular file but a link on disk passes it. The author then added
`test_a_live_verdicts_evidence_staged_as_a_file_but_a_link_on_disk_never_counts` (test_cli.py), and on the
tree above it is red at its assertion with the check removed (test_cli.py 187 passed, 1 failed), and green with
it (188 passed). The gate suite is now 599 tests.
