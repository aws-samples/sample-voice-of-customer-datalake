"""Every attribute a persona row in ``voc-projects`` may store (8.00.00, G140; TENETS.md D7).

A persona is a row of its project's partition, ``PERSONA#{persona_id}``; the company persona library is the reserved
container ``company_personas`` (shared/company_personas.py), whose rows have the same shape. A persona's saved
revisions are rows of the project's version partition (shared/persona_history.py), not described here.
shared/test/test_data_catalogues.py keeps this list in step with the writers. Allowed values are read from the code
that enforces them.
"""
from __future__ import annotations

from typing import Final

from shared.ai_mode import MODES
from shared.catalogue_kit import Dataset, field
from shared.derivation import DERIVATION_FIELD
from shared.feedback import VALID_DATE_BASES
from shared.feedback_sampling import INPUT_FEATURE_REQUEST_IDS_FIELD, INPUT_FEEDBACK_IDS_FIELD
from shared.persona_evidence import EVIDENCE_FEEDBACK_IDS_FIELD
from shared.persona_gender import PERSONA_GENDERS
from shared.persona_import import SUPPORTED_INPUT_TYPES
from shared.review_citations import MARK_FIELD

#: The writers, in a persona's life order (the served catalogue's ``steps``).
STEPS: Final[dict[str, str]] = {
    'generation': "POST /projects/{id}/personas/generate and the library's POST /company-personas/generate: the "
                  'persona generator job (api/projects.py generate_personas, _build_persona_items)',
    'import': 'POST /projects/{id}/personas/import and POST /company-personas/import: a persona read from text, an '
              'image or a PDF (jobs/persona_importer/handler.py)',
    'copy': 'POST /projects/{id}/personas/copy and POST /projects/{id}/personas/{pid}/promote: a new persona copied '
            'from a project or the library (shared/persona_copy.py)',
    'edit': 'PUT /projects/{id}/personas/{pid} and PUT /company-personas/{pid}: the old persona kept as a revision '
            '(api/projects.py update_persona, shared/persona_history.py)',
    'notes': 'POST /projects/{id}/personas/{pid}/notes: a research note appended (api/projects.py add_persona_note)',
    'protection': 'PUT /projects/{id}/personas/{pid}/protection (shared/persona_replace.py set_protection)',
    'avatar': "POST …/personas/{pid}/regenerate-avatar: the assist job's new image (api/projects.py "
              'regenerate_persona_avatar)',
    'evidence_refresh': 'POST /projects/{id}/personas/{pid}/evidence/refresh: the newest matching reviews appended '
                        '(shared/persona_grounding.py refresh_evidence)',
    'retention': "voc-retention's erasure by email: a note author's address and a copier's sub removed "
                 '(jobs/retention/project_people.py, jobs/retention/person_walks.py)',
    'lineage': "voc-retention: an erased review's id taken out of the lists, and the row marked "
               '(jobs/retention/lineage.py)',
}

#: ``copied_from.scope``: where a copy came from (shared/persona_copy.py ``SourceScope``).
COPY_SCOPES: Final = ('company', 'project')
#: ``voice_id``: Nova Sonic's voices (shared/voice_sessions.py ``VOICES``, held there to the relay's own list).
VOICE_IDS: Final = ('tiffany', 'matthew', 'amy', 'olivia', 'kiara', 'arjun', 'ambre', 'florian', 'beatrice',
                    'lorenzo', 'tina', 'lennart', 'lupe', 'carlos', 'carolina', 'leo')

_NEW: Final = ('generation', 'import', 'copy')
_CONTENT: Final = ('generation', 'import', 'copy', 'edit')
_GEN: Final = ('generation', 'copy')
_GEN_LINEAGE: Final = ('generation', 'copy', 'lineage')
_AVATAR: Final = ('generation', 'import', 'copy', 'edit', 'avatar')

FIELDS: Final = (
    # keys and indexes
    field('pk', 'string', _NEW, "`PROJECT#{project_id}` (a workspace project: `WS#{ws}#PROJECT#{project_id}`): its "
          "project's partition; the company library's personas `PROJECT#company_personas` "
          '(`WS#{ws}#PROJECT#company_personas`)', always=True, key=True),
    field('sk', 'string', _NEW, '`PERSONA#{persona_id}`', always=True, key=True),
    field('gsi1pk', 'string', _NEW, "`{pk}#PERSONAS`: the project's persona listing (index gsi1-by-type)", key=True),
    field('gsi1sk', 'string', _NEW, 'When it was listed (its creation or copy time, gsi1-by-type)', key=True),
    # the persona
    field('persona_id', 'string', _NEW, '`persona_{stamp}_{suffix}` (a generated batch adds `_{n}`): it names its '
          'avatar object and its revisions', always=True),
    field('name', 'string', _CONTENT, "The persona's fictional name, as the model or a person wrote it (an "
          'import without one: `Imported Persona`)', pii='derived_text', always=True),
    field('gender', 'string', _GEN, 'The gender the generator stated with the name (7.627.00; absent when it '
          'stated none): its avatar prompt and its default voice follow it', values=PERSONA_GENDERS),
    field('tagline', 'string', _CONTENT, 'A one-line archetype label', pii='derived_text', always=True),
    field('confidence', 'string', _CONTENT, "How well the feedback supports it: the model's word, `medium` when it "
          'gave none (`low`, `medium` or `high` asked for, not checked)', always=True),
    field('feedback_count', 'number', _GEN, 'How many reviews the model said it rests on (else the reviews read '
          'divided by the personas asked for)'),
    # its eight sections, as the model or a person wrote them (nothing checks their inner keys)
    field('identity', 'map', _CONTENT, '`{age_range, location, occupation, income_bracket, education, '
          'family_status, bio}`', pii='derived_text', always=True),
    field('goals_motivations', 'map', _CONTENT, '`{primary_goal, secondary_goals, success_definition, '
          'underlying_motivations}`', pii='derived_text', always=True),
    field('pain_points', 'map', _CONTENT, '`{current_challenges, blockers, workarounds, emotional_impact}`',
          pii='derived_text', always=True),
    field('behaviors', 'map', _CONTENT, '`{current_solutions, tools_used, activity_frequency, tech_savviness, '
          'decision_style}`', pii='derived_text', always=True),
    field('context_environment', 'map', _CONTENT, '`{usage_context, devices, time_constraints, social_context, '
          'influencers}`', pii='derived_text', always=True),
    field('quotes', 'list', _CONTENT, "`[{text, context}]`: a generated persona's are exact quotes from the "
          "reviews it read (an erasure does not take them out); an imported one's, the source's words",
          pii='customer_text', always=True),
    field('scenario', 'map', _CONTENT, '`{title, narrative, trigger, outcome}`', pii='derived_text', always=True),
    field('research_notes', 'list', ('generation', 'import', 'copy', 'edit', 'notes', 'retention'), '`[{note_id, '
          'text, author, created_at, updated_at, tags}]`: notes members typed (empty on a new persona or a copy); '
          "`author` is free text (`anonymous` when not sent), made `Team member` when an erasure's address is in it",
          pii='personal', always=True),
    # what it was made from (TENETS.md D2, D4)
    field('supporting_evidence', 'list', _GEN, "The model's citations, as it wrote them (`Review #N` or prose)",
          pii='derived_text'),
    field('source_breakdown', 'map', _GEN, '`{source_platform: count}` of the reviews the generation read'),
    field('source_feedback_ids', 'list', _GEN, 'Display only: the first 20 reviews the generation read (the corpus '
          'is `input_feedback_ids`)'),
    field(INPUT_FEEDBACK_IDS_FIELD, 'list', _GEN_LINEAGE, 'The reviews it was written from (at most 500), in prompt '
          'order; an erased one is taken out'),
    field(EVIDENCE_FEEDBACK_IDS_FIELD, 'list', _GEN_LINEAGE, 'The reviews its `supporting_evidence` cites, resolved '
          'from `Review #N`; an erased one is taken out'),
    field(INPUT_FEATURE_REQUEST_IDS_FIELD, 'list', _GEN_LINEAGE, 'The feedback board requests its prompt read (at '
          'most 200); an erased one is taken out'),
    field('date_basis', 'string', _GEN, 'Which date the feedback window applied to', values=VALID_DATE_BASES),
    field(DERIVATION_FIELD, 'map', _GEN_LINEAGE, 'The company knowledge that reached its prompt (only when some '
          'did): `{sources, selected_document_count, feedback_count, persona_ids, visual_document_ids, '
          'product_context_included, memory_ids?, company_context_included?, web_search_count?}` '
          '(shared/derivation.py)'),
    field('ai_mode', 'string', _GEN, 'The way of working its requester asked in (8.00.00; absent: made before then, '
          "imported, or not recorded): the leadership view's With AI split", values=MODES),
    field('llm_metadata', 'map', ('generation', 'import', 'copy'), 'The model and prompt that wrote it: '
          '`{model, prompt_version, generation_time_ms}` (an import: `{model, prompt_version}`)'),
    field('imported_from', 'string', ('import', 'copy'), 'An imported persona: what it was read from',
          values=SUPPORTED_INPUT_TYPES),
    field('evidence', 'map', ('import', 'copy'), "An imported or copied persona's evidence marker "
          '`{source: import|copy, count, inherited, origin: generated|import|unknown}`: how many reviews are behind '
          'it (shared/persona_evidence_marker.py)'),
    field('methodology', 'map', ('import', 'copy'), "An imported or copied persona's methodology block "
          '`{step: personas, skipped, warnings, evidence}`, with a `no_evidence` warning when no review is behind it '
          '(shared/methodology.py)'),
    field('copied_from', 'map', ('copy', 'retention'), "A copy's provenance `{scope, persona_id, copied_at, "
          "copied_by, project_id?, project_name?}` (the project's fields when `scope` is `project`); `copied_by` is "
          "the copier's Cognito sub, removed by an erasure of that person", pii='personal', values=COPY_SCOPES),
    # its avatar
    field('avatar_url', 'string', _AVATAR, '`s3://{bucket}/avatars/{persona_id}/…` (a workspace: '
          '`ws/{ws}/avatars/…`), signed on read; null when it has none'),
    field('avatar_prompt', 'string', _AVATAR, 'The image prompt the model wrote from the persona; null when it has '
          'no avatar', pii='derived_text'),
    field('avatar_failed', 'boolean', ('generation', 'copy', 'avatar'), 'True when its avatar could not be made '
          '(not when avatars are off), so Regenerate is offered; removed once one is made'),
    # its life
    field('created_at', 'string', _NEW, 'When it was created (a copy: when it was copied; ISO 8601)', always=True),
    field('updated_at', 'string', ('generation', 'import', 'copy', 'edit', 'notes', 'protection', 'avatar'),
          'When a person last changed it (ISO 8601): not moved by an evidence refresh, retention or lineage',
          always=True),
    field('revision', 'number', ('edit',), 'Its edit counter (absent: 1): each edit saves the persona it '
          'replaces as that revision; a copy starts again at 1'),
    field('protected', 'boolean', ('protection', 'copy'), 'True: a replace-mode regeneration keeps it'),
    field('voice_id', 'string', ('edit', 'copy'), 'The voice it speaks with in a voice session; null or absent: '
          'the default (by its `gender`, else by its id)', values=VOICE_IDS),
    # its evidence after the generation
    field('evidence_updates', 'list', ('evidence_refresh', 'copy', 'lineage'), '`[{at, by: {sub, kind}, reason: '
          "manual_refresh, feedback_ids}]`: each refresh's newest matching reviews (at most 8 a refresh, the latest "
          "20 refreshes); `by.sub` is who asked; an erased review's id is taken out", pii='personal'),
    field('evidence_refreshed_at', 'string', ('evidence_refresh',), 'When a refresh last added reviews '
          '(ISO 8601; a copy has none until its own first refresh)'),
    # lineage
    field(MARK_FIELD, 'map', ('lineage', 'copy'), 'Set when an erasure took reviews out of its lists: `{count, '
          'job_id, mode, at, owed_by?}`, `count` adding up over runs'),
)

DATASET: Final = Dataset('personas', 'voc-projects', STEPS, FIELDS)
