"""8.00.00, the morning brief (docs/multi-workspace.md, the row families' "Morning brief"): the rules of the ``briefs``
copy step that the generic engine (migration_copy.py) does not hold. The step is scripts/workspaces/migrate_copy.py's;
this module holds the decisions.

Since 8.00.00 (3h-S10) a workspace's brief is its own: one partition, ``WS#{ws}#BRIEF`` (shared/briefing_store.py
``brief_partition``), holding its members' briefs ``USER#{sub}#{local day}`` (each with its ``day``), its scope groups'
org layers ``ORG#{scope_hash}#{UTC day}``, its subscriber index ``SUB#{sub}`` and its members' preferences
``PREF#{sub}`` (shared/briefing_prefs.py ``preferences_key``). So, once the deployment has moved, default reads ITS
OWN rows, and the move copies the deployment's there (voc-aggregates):

- **A person's briefs** (the family ``briefs``): ``BRIEF#{sub}`` / ``{day}`` as ``WS#{d}#BRIEF`` /
  ``USER#{sub}#{day}``, with ``day`` set, every other attribute as it is (the cards, the headline, the status, the
  card states: a reader's seen and dismissed cards stay so).
- **The subscriber index** (``brief_subscribers``): ``BRIEFSUB`` / ``USER#{sub}`` as ``WS#{d}#BRIEF`` / ``SUB#{sub}``,
  so default's dispatch builds and mails the brief of everyone who had the scheduled brief on.
- **A person's brief preferences** (``brief_preferences``): ``USERCTX#{sub}`` / ``briefing`` as ``WS#{d}#BRIEF`` /
  ``PREF#{sub}`` (their language, hour, time zone and instructions). The rest of a person's ``USERCTX#{sub}`` keeps
  its own rule (``config``: ``user_contexts``; the onboarding rows: theirs, kept).
- **A person's briefs' citation index** (``brief_citations``, 8.00.00 W7b: shared/briefing_citations.py):
  ``BRIEFCITE#{feedback_id}`` / ``BRIEF#{sub}#{day}`` as ``WS#{d}#BRIEFCITE`` / ``{feedback_id}#USER#{sub}#{day}``,
  naming the copied brief (``brief_pk``, ``brief_sk``), so an erasure of default's copy of the review reaches default's
  copy of the brief. The step refuses until voc-retention's backfill has indexed every brief written before 8.00.00
  (``brief_citations_not_indexed``: migrate_copy.py), so no brief is copied without its index. An org layer's index
  rows are rebuilt with it (``brief_org_citations``); an erasure's marks expire where they are (``brief_erasure_marks``).
- **Not copied, rebuilt:** the org layers (``BRIEFORG#{hash}`` / ``{day}``), built once a day per scope group from the
  scope's own feedback, so default's builder makes its own (migration_families.py ``brief_org_layers``).
- **Reached with no listing:** default's hard delete removes ``WS#{d}#BRIEF`` whole (jobs/workspace_delete/sweeps.py),
  so no row is listed. Nothing of the deployment's is deleted (TENETS.md D1, D5: the reviewed cleanup's).
- **Refused before any write** (in the dry run too): a brief, a subscriber or a preferences row naming no person
  (``brief_without_person``: no key for it in default), and a brief whose sort key is not a day (``brief_not_a_day``).

LOCKSTEP with lambda/shared/briefing_store.py (``WORKSPACE_PART``, ``READER_SK_PREFIX``,
``WORKSPACE_SUBSCRIBER_SK_PREFIX``, ``PREFERENCES_SK_PREFIX``) and lambda/shared/briefing_citations.py
(``CITE_PK_PREFIX``, ``WORKSPACE_PART``): the keys below are the ones they build.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

import migration_copy as copier

from shared.timestamps import ISO_DAY_RE

BRIEFS: Final = 'briefs'
SUBSCRIBERS: Final = 'brief_subscribers'
PREFERENCES: Final = 'brief_preferences'
CITATIONS: Final = 'brief_citations'
FAMILIES: Final = (BRIEFS, SUBSCRIBERS, PREFERENCES, CITATIONS)

#: The deployment's forms (shared/briefing_store.py, shared/briefing_prefs.py).
BRIEF_PK_PREFIX: Final = 'BRIEF#'
SUBSCRIBER_SK_PREFIX: Final = 'USER#'
USER_CONTEXT_PK_PREFIX: Final = 'USERCTX#'
#: A workspace's (LOCKSTEP, above).
WORKSPACE_PART: Final = 'BRIEF'
READER_SK_PREFIX: Final = 'USER#'
WORKSPACE_SUBSCRIBER_SK_PREFIX: Final = 'SUB#'
PREFERENCES_SK_PREFIX: Final = 'PREF#'
CITE_PK_PREFIX: Final = 'BRIEFCITE#'
WORKSPACE_CITE_PART: Final = 'BRIEFCITE'

WITHOUT_PERSON: Final = 'brief_without_person'
NOT_A_DAY: Final = 'brief_not_a_day'
WITHOUT_REVIEW: Final = 'brief_citation_without_review'


class BriefRefused(copier.FamilyRefused):
    """A brief the step will not copy (the family ``briefs``), named in migrate_copy.py ``REFUSALS``."""

    of = BRIEFS


class SubscriberRefused(copier.FamilyRefused):
    """A subscriber row the step will not copy (``brief_subscribers``), named in ``REFUSALS``."""

    of = SUBSCRIBERS


class PreferencesRefused(copier.FamilyRefused):
    """A preferences row the step will not copy (``brief_preferences``), named in ``REFUSALS``."""

    of = PREFERENCES


class CitationRefused(copier.FamilyRefused):
    """A citation index row the step will not copy (``brief_citations``), named in ``REFUSALS``."""

    of = CITATIONS


#: The step's refusals, one per family (a family's own class, so the step stops on it by name even when this module
#: and the engine were loaded apart: migration_copy.py ``FamilyRefused``).
REFUSALS: Final = (BriefRefused, SubscriberRefused, PreferencesRefused, CitationRefused)


def brief_partition(ws: str) -> str:
    """Default's one brief partition, ``WS#{d}#BRIEF`` (ValueError for a text that is not a workspace id)."""
    return copier.default_prefix(ws) + WORKSPACE_PART


def _workspace_of(copied: Mapping[str, Any]) -> str:
    """The workspace id of a copy ``copied_item`` made (its ``pk`` always starts ``WS#{ws}#``)."""
    return str(copied['pk']).split('#', 2)[1]


def _person(refused: type[copier.FamilyRefused], value: str, prefix: str) -> str:
    """The sub after ``prefix`` in a source key; ``refused`` (``brief_without_person``) when none, or one with ``#``."""
    person = value.removeprefix(prefix) if value.startswith(prefix) else ''
    if not person or '#' in person:
        raise refused(WITHOUT_PERSON)
    return person


def _rekeyed(copied: dict[str, Any], sk: str, **more: Any) -> dict[str, Any]:
    return {**copied, 'pk': brief_partition(_workspace_of(copied)), 'sk': sk, **more}


def brief_item(copied: dict[str, Any]) -> dict[str, Any]:
    """A person's brief of a day as default's ``USER#{sub}#{day}``, with its ``day``."""
    source = copied[copier.MIGRATED_FROM]
    sub = _person(BriefRefused, str(source.get('pk', '')), BRIEF_PK_PREFIX)
    day = str(source.get('sk', ''))
    if not ISO_DAY_RE.match(day):
        raise BriefRefused(NOT_A_DAY)
    return _rekeyed(copied, f'{READER_SK_PREFIX}{sub}#{day}', day=day)


def subscriber_item(copied: dict[str, Any]) -> dict[str, Any]:
    """A subscriber's index row as default's ``SUB#{sub}``."""
    sub = _person(SubscriberRefused, str(copied[copier.MIGRATED_FROM].get('sk', '')), SUBSCRIBER_SK_PREFIX)
    return _rekeyed(copied, f'{WORKSPACE_SUBSCRIBER_SK_PREFIX}{sub}')


def preferences_item(copied: dict[str, Any]) -> dict[str, Any]:
    """A person's brief preferences as default's ``PREF#{sub}``."""
    sub = _person(PreferencesRefused, str(copied[copier.MIGRATED_FROM].get('pk', '')), USER_CONTEXT_PK_PREFIX)
    return _rekeyed(copied, f'{PREFERENCES_SK_PREFIX}{sub}')


def citation_item(copied: dict[str, Any]) -> dict[str, Any]:
    """A person's brief's index row of a review as default's ``WS#{d}#BRIEFCITE`` / ``{id}#USER#{sub}#{day}``,
    naming default's copy of the brief."""
    source = copied[copier.MIGRATED_FROM]
    feedback_id = str(source.get('pk', '')).removeprefix(CITE_PK_PREFIX)
    if not str(source.get('pk', '')).startswith(CITE_PK_PREFIX) or not feedback_id \
            or copied.get('feedback_id') != feedback_id:
        raise CitationRefused(WITHOUT_REVIEW)
    sub = _person(CitationRefused, str(copied.get('brief_pk', '')), BRIEF_PK_PREFIX)
    day = str(copied.get('brief_sk', ''))
    if not ISO_DAY_RE.match(day) or str(source.get('sk')) != f'{BRIEF_PK_PREFIX}{sub}#{day}':
        raise CitationRefused(NOT_A_DAY)
    ws = _workspace_of(copied)
    brief_sk = f'{READER_SK_PREFIX}{sub}#{day}'
    return {**copied, 'pk': copier.default_prefix(ws) + WORKSPACE_CITE_PART, 'sk': f'{feedback_id}#{brief_sk}',
            'brief_pk': brief_partition(ws), 'brief_sk': brief_sk}


#: Each family's rule, as migrate_copy.py ``COPY_TRANSFORMS`` takes them.
TRANSFORMS: Final[Mapping[str, copier.Transform]] = {
    BRIEFS: brief_item, SUBSCRIBERS: subscriber_item, PREFERENCES: preferences_item, CITATIONS: citation_item}
