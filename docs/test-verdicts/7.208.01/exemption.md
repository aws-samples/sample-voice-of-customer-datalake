---
item: 7.208.01
change: exemption all no-behaviour e446a7a3e5a4
proposed_by: voc-lead-3h/gate-d
reviewer: voc-eval/109
sha: f2a773310
tree: 4ae571fb20247a0546ec226e5ff5757d0ddb1e5b
---

## Reasons

Agreed. The change touches no product root: the gate program (scripts/feature_gate/), its tests,
docs/feature-tests/README.md, the CHANGELOG, the versions and the stack baseline's hashes. So no product suite has
anything to run.

I checked the settled change in a scratch tree holding the staged `scripts/`, `docs/feature-tests/` and CHANGELOG.md.
The gate's suite was 682 passed. Each of twelve breaks of the owner gap's rules turned named cases red at their own
assertions, and each restore was byte-identical, after which the suite was 682 passed again:
- the gap outliving its live verdict: `test_an_owner_gap_ends_when_its_live_verdict_holds`;
- the 14-day expiry off, and 15 days instead of 14: each 3 cases, `test_an_owner_gap_expires_14_days_after_its_approval`
  and `test_the_same_owner_gap_expires_as_the_clock_moves` among them;
- an approval in the future allowed: 2 cases;
- the gap closing every layer in the ratchet: 3 cases (the all-layers one on "unit is no longer a gap", the stats
  counts);
- the exemption proposer's root not checked: 6 cases; the gap's own proposer not checked against it (the reviewer
  still is): 4 cases;
- no reviewed exemption needed: 1 case; its own `layer` not held to `e2e`: 1 case; beside any exemption: 5 cases; no
  quote of the owner needed: 3 cases; its sha not checked: 2 cases.

The README's "An owner-approved gap" states these rules as the code has them, including what is checked for form only
and that nothing checks that the owner said it. The reason describes the change and names its tests' kinds accurately.
Its counts ("43 new owner-gap tests", "667 gate tests") are from before the should-fixes: the suite is 682 now, and the
expiry and the exemption-proposer rule came with them.
