"""The Validate step's card carries forward to every new prototype version (8.00.00, G185; docs/project-workspace.md
→ Validate).

The card ("Tell us how it went", shared/prototype_validation.py) lives on one version's own pin form. Before 8.00.00 a
version built after the card was saved had a pin form with no card, so its testers saw none until someone saved the
card again. Now every new version takes it with it, wherever the version is made: a build or a feedback revision
(the document generator), Back to vN, a walkthrough save and an applied draft (shared/prototype_versions.py
``version_from_html``). A duplicated prototype (another project's copy) takes none: its project has its own step.

1. ``card_to_carry`` reads the project's block before the version's pin form is made: the card the step saved (its
   tasks, criteria and language, built and checked as the forms' own save checks them), and whether it is offered.
2. The new pin form is BORN carrying it (``CarriedCard.born_with``, through ``ensure_pin_form``'s one conditional
   put): a version 2 form at its first revision, so nothing is updated and no earlier revision needs a snapshot (no
   tester answered it).
3. Once the version's row is written, ``carry`` checks that the new form holds exactly that card (a replayed build
   whose form was made before the card, or a widget that degraded, holds none: nothing moves), points the block at
   it (``prototype_document_id``, ``form_id``; conditional on the revision read, and only while the block still
   names the form the card was read from), then stops offering the card on the version it left
   (``prototype_validation.close_card``), as a save does.

Best effort, like the pin widget itself: a version without its card is still a version, so a failed step is logged,
never a failed build, and the Validation tab's ``newer_version`` still says the card is on an older version.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import forms_v2 as fv2
from shared import project_validation as pv
from shared import prototype_validation as proto
from shared.exceptions import ConflictError, NotFoundError, ValidationError
from shared.logging import logger
from shared.ws_repo import WorkspaceScope

#: The block's ``reason`` when the card moved to a new version by itself.
REASON_CARD_CARRIED: Final = 'card_carried'


@dataclass(frozen=True)
class CarriedCard:
    """The card a project's Validate step saved: the form it is on now, its checked definition, whether offered."""

    previous_form_id: str
    definition: dict[str, Any]
    open: bool

    def born_with(self, item: dict[str, Any]) -> dict[str, Any]:
        """A new pin form ``item`` (shared/prototype_pins.py ``pin_form_item``) carrying the card from its first
        revision: version 2, so the version 1 fields go, as a save removes them."""
        kept = {name: value for name, value in item.items() if name not in fv2.V1_FIELDS}
        return {**kept, **self.definition, 'schema_version': fv2.SCHEMA_VERSION, 'revision': 1, 'write_count': 1,
                proto.OPEN_FIELD: self.open}


class _CardMoved(Exception):
    """The block names another form than the one the card was read from: someone saved the card meanwhile."""


def card_to_carry(projects_table: Any, project_id: str, *, workspace: WorkspaceScope | None) -> CarriedCard | None:
    """The card to carry onto the project's next version; None before the step saved one, for a project gone, or for
    a card whose questions no longer pass the forms' checks (its next save says why). A failed read is None too,
    logged: the version is built without its card."""
    try:
        block = pv.block_of(pv.read_meta(projects_table, project_id, workspace=workspace))
        previous, criteria = block.get('form_id'), block.get('criteria') or []
        if not isinstance(previous, str) or not previous or not criteria:
            return None
        language = str(block.get('form_language') or fv2.DEFAULT_LOCALE)
        definition = fv2.validate_definition(proto.definition_for(block.get('tasks') or [], criteria, language))
        fv2.validate_placeholders(definition, live=True)
    except (NotFoundError, ValidationError):
        return None
    except (ClientError, BotoCoreError):
        logger.warning('The validation card could not be read; the new version is built without it',
                       extra={'project_id': project_id})
        return None
    return CarriedCard(previous, definition, block.get('form_open') is True)


def _holds(form: Mapping[str, Any], card: CarriedCard) -> bool:
    return fv2.is_v2(form) and fv2.canonical(fv2.definition_of(form)) == fv2.canonical(card.definition)


def _moved_to(project_id: str, card: CarriedCard, *, tables: tuple[Any, Any], document_id: str, form_id: str,
              actor: Mapping[str, str], workspace: WorkspaceScope | None) -> bool:
    projects_table, forms_table = tables
    try:
        form = proto.read_pin_form(forms_table, form_id, workspace=workspace)
    except NotFoundError:
        return False
    if not _holds(form, card):
        return False

    def changes(stored: dict[str, Any]) -> dict[str, Any]:
        if stored.get('form_id') != card.previous_form_id:
            raise _CardMoved
        # A version made now carries the current pin widget, which draws the card (CARD_WIDGET_MARKER).
        return {'prototype_document_id': document_id, 'form_id': form_id, 'card_in_prototype': True}

    try:
        pv.update_block(projects_table, project_id, changes, actor=actor, reason=REASON_CARD_CARRIED,
                        workspace=workspace)
    except _CardMoved:
        return False
    if card.previous_form_id != form_id:
        proto.close_card(forms_table, card.previous_form_id, actor_sub=str(actor.get('sub') or ''),
                         workspace=workspace)
    return True


def carry(card: CarriedCard | None, project_id: str, *, tables: tuple[Any, Any], document_id: str, form_id: str,
          actor: Mapping[str, str], workspace: WorkspaceScope | None) -> bool:
    """Move the card to the new version ``document_id`` (its pin form ``form_id``); whether it moved. ``tables``:
    (voc-projects, voc-aggregates). Never raises: a failure is logged and the build stands."""
    if card is None:
        return False
    try:
        moved = _moved_to(project_id, card, tables=tables, document_id=document_id, form_id=form_id, actor=actor,
                          workspace=workspace)
    except (ClientError, BotoCoreError, ConflictError, NotFoundError):
        logger.warning('The validation card was not carried to the new prototype version',
                       extra={'project_id': project_id, 'document_id': document_id})
        return False
    if moved:
        logger.info('The validation card moved to the new prototype version',
                    extra={'project_id': project_id, 'document_id': document_id})
    return moved
