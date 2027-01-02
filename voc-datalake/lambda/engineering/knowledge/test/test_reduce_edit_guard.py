"""An edit never takes a person's claim out through a likely rewording (7.222.00, voc-eval/124's gap in 7.218.00).

``apply_edits`` takes out the kept claim a rewording names when an edit says the rewording's wording, so the two are
never both published, but only when that claim is no person's (``not f.edit.author``). A ``pack.json`` read back
resolves a rewording's claim among all the document's notes, so a stored rewording can name a person's edit. In a file
of its own, so 7.218.00's accepted tests in test_reduce_paraphrase.py keep their digests.
"""
from __future__ import annotations

from dataclasses import replace

from engineering.knowledge.reduce import Edit, Flagged, apply_edits, from_json, reduce_package, to_json
from engineering.knowledge.test.fixtures import rules
from engineering.knowledge.test.test_reduce_paraphrase import CALC, LAYOUT_V1, LAYOUT_V6, note


def test_an_edit_saying_a_rewording_of_a_persons_claim_never_takes_the_persons_claim_out() -> None:
    person = note('architecture', 'module layout', LAYOUT_V1.claim, author='admin-1')
    stored = to_json(replace(reduce_package(CALC, []), documents={'architecture': (person,)},
                             reworded=(Flagged(LAYOUT_V6, person, 1),)))
    pack = from_json(stored)
    assert [(f.claim, f.edit) for f in pack.reworded] == [(LAYOUT_V6, person)]   # (the pair, as read back)
    taken = note('architecture', 'module layout', LAYOUT_V6.claim, author='admin-2')
    edited = apply_edits(pack, [Edit(taken)], rules=rules())
    assert set(edited.documents['architecture']) == {person, taken}
