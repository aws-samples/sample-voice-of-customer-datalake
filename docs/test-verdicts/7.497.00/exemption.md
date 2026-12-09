---
item: 7.497.00
change: exemption e2e no-user-flow 2c47e2781cde
proposed_by: voc-mp-e/m3
reviewer: voc-eval3/1
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
---

## Reasons

Agreed. The reason's digest is 2c47e2781cde. Read against its commit: the delete route and its cancel move the listing row only from active and back only from deleting; an ordinary workspace's delete and cancel are unchanged (its own test, red when an active listing is refused), and the only workspace refused, a marked default before M3-5, exists on no deployment the e2e suites run against. Pinned through the routes against moto.
