"""The Validate card carries forward to every new prototype version (G185, shared/validation_card_carry.py): the new
version's pin form is born with it, the block moves to it and the version it left stops offering it; a version made
before the card, a card moved meanwhile and a project with no card move nothing."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import forms_v2 as fv2
from shared import project_validation as pv
from shared import prototype_pins
from shared import prototype_validation as proto
from shared import validation_card_carry as carry_mod
from shared.test.moto_tables import create_pk_sk_table, create_projects_table_with_meta

PROJECT = 'p1'
OLD_DOC, NEW_DOC = 'prototype_old111', 'prototype_new222'
OLD_FORM, NEW_FORM = prototype_pins.pin_form_id(OLD_DOC), prototype_pins.pin_form_id(NEW_DOC)
TASKS = [{'id': 't00aa11', 'text': 'Find last month\'s invoice'}]
CRITERIA = [{'id': 'c00aa11', 'text': 'Finding an invoice is quick', 'target': Decimal('4')}]
ACTOR = {'sub': 'user-1', 'kind': 'user'}


class World:
    def __init__(self) -> None:
        self.projects = create_projects_table_with_meta('test-projects', PROJECT)
        self.forms = create_pk_sk_table('test-aggregates')
        prototype_pins.ensure_pin_form(self.forms, PROJECT, OLD_DOC, 'Checkout', workspace=None)
        proto.save_questions(self.forms, OLD_FORM, proto.definition_for(TASKS, CRITERIA, 'es'), open_card=True,
                             actor_sub='user-1', workspace=None)
        self.save_block({'tasks': TASKS, 'criteria': CRITERIA, 'prototype_document_id': OLD_DOC, 'form_id': OLD_FORM,
                         'form_open': True, 'form_language': 'es'})

    def save_block(self, changes: dict[str, Any]) -> None:
        pv.update_block(self.projects, PROJECT, lambda _stored: changes, actor=ACTOR, reason=pv.REASON_FORM_SAVED,
                        workspace=None)

    def block(self) -> dict[str, Any]:
        return pv.block_of(pv.read_meta(self.projects, PROJECT, workspace=None))

    def form(self, form_id: str) -> dict[str, Any]:
        return proto.read_pin_form(self.forms, form_id, workspace=None)

    def build(self, card: carry_mod.CarriedCard | None) -> bool:
        """A new version: its form born with ``card`` (as ensure_pin_form makes it), then the carry."""
        prototype_pins.ensure_pin_form(self.forms, PROJECT, NEW_DOC, 'Checkout', workspace=None,
                                       shape=card.born_with if card is not None else None)
        return carry_mod.carry(card, PROJECT, tables=(self.projects, self.forms), document_id=NEW_DOC,
                               form_id=NEW_FORM, actor=ACTOR, workspace=None)


@pytest.fixture
def world():
    with mock_aws():
        yield World()


def test_a_new_version_is_born_with_the_card_and_the_old_one_stops_offering_it(world: World):
    card = carry_mod.card_to_carry(world.projects, PROJECT, workspace=None)
    assert card is not None
    assert (card.previous_form_id, card.open) == (OLD_FORM, True)

    assert world.build(card) is True

    new = world.form(NEW_FORM)
    assert proto.asks_questions(new)
    assert (new['schema_version'], new['revision'], new['write_count']) == (fv2.SCHEMA_VERSION, 1, 1)
    assert not set(fv2.V1_FIELDS) & set(new)
    # The same card, in the language it was saved in, on the new version's own form.
    assert fv2.canonical(fv2.definition_of(new)) == fv2.canonical(fv2.definition_of(world.form(OLD_FORM)))
    assert new['questions'][0]['headline'] == {'es': "Find last month's invoice"}
    assert world.form(OLD_FORM)[proto.OPEN_FIELD] is False
    block = world.block()
    assert (block['form_id'], block['prototype_document_id'], block['card_in_prototype'], block['reason']) == (
        NEW_FORM, NEW_DOC, True, carry_mod.REASON_CARD_CARRIED)


def test_a_closed_card_is_carried_closed(world: World):
    world.save_block({'form_open': False})
    card = carry_mod.card_to_carry(world.projects, PROJECT, workspace=None)
    assert card is not None
    assert world.build(card) is True
    assert world.form(NEW_FORM)[proto.OPEN_FIELD] is False
    assert not proto.asks_questions(world.form(NEW_FORM))


def test_no_card_saved_carries_nothing(world: World):
    world.save_block({'form_id': None})
    assert carry_mod.card_to_carry(world.projects, PROJECT, workspace=None) is None
    assert world.build(None) is False
    assert not fv2.is_v2(world.form(NEW_FORM))
    assert world.block()['prototype_document_id'] == OLD_DOC


def test_a_card_saved_meanwhile_on_another_version_is_left_where_it_is(world: World):
    card = carry_mod.card_to_carry(world.projects, PROJECT, workspace=None)
    world.save_block({'form_id': 'pf_someoneelse000'})

    assert world.build(card) is False
    assert world.block()['form_id'] == 'pf_someoneelse000'
    assert world.form(OLD_FORM)[proto.OPEN_FIELD] is True


def test_a_form_made_before_the_card_moves_nothing(world: World):
    """A replayed build whose form exists already, without the card: the conditional put keeps it, so nothing moves."""
    prototype_pins.ensure_pin_form(world.forms, PROJECT, NEW_DOC, 'Checkout', workspace=None)
    card = carry_mod.card_to_carry(world.projects, PROJECT, workspace=None)

    assert world.build(card) is False
    assert world.block()['form_id'] == OLD_FORM
    assert world.form(OLD_FORM)[proto.OPEN_FIELD] is True


def test_a_failed_read_builds_without_the_card(world: World):
    class Broken:
        def get_item(self, **_: Any) -> dict:
            raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'down'}}, 'GetItem')

    assert carry_mod.card_to_carry(Broken(), PROJECT, workspace=None) is None


def test_the_close_names_only_the_attributes_the_generator_may_update():
    """LOCKSTEP with lib/stacks/api-job-lambdas.ts CLOSE_CARD_ATTRIBUTES (the document generator's UpdateItem grant,
    pinned by lib/stacks/api-stack-lambda-iam.test.ts)."""
    assert proto.CLOSE_CARD_ATTRIBUTES == (
        'form_type', 'pk', 'sk', 'updated_at', 'updated_by', 'validation_open', 'write_count')
    calls: list[dict[str, Any]] = []

    class Recording:
        def update_item(self, **kwargs: Any) -> dict:
            calls.append(kwargs)
            return {}

    proto.close_card(Recording(), OLD_FORM, actor_sub='user-1', workspace=None)
    [request] = calls
    named = {*request['Key'], *request['ExpressionAttributeNames'].values()}
    assert named == set(proto.CLOSE_CARD_ATTRIBUTES)
    assert request['ReturnValues'] == 'NONE'
