"""Every attribute a project's document row in ``voc-projects`` may store (8.00.00, G140; TENETS.md D7).

A document is a row of its project's partition with a ``document_id``: a custom document (``DOC#{id}``), a saved focus
group, a voice interview, a decision or a Validate step's record (``DOC#``), research (``RESEARCH#``), a product report
(``PRODUCT_REPORT#``), and the version
series of a PR/FAQ, a PRD or a prototype (``PRFAQ#``, ``PRD#``, ``PROTOTYPE#``: one row per version,
shared/document_versions.py). Its saved revisions and version counters are rows of the version partition, not
described here. shared/test/test_data_catalogues.py runs the REST writers (a custom document, a hand-written PR/FAQ,
their edits), the focus group's and the document generator's item builders, and fails when one stores an attribute
that has no entry here. Allowed values are read from the code that enforces them.
"""
from __future__ import annotations

from typing import Final

from shared.ai_mode import MODES
from shared.catalogue_kit import Dataset, field
from shared.derivation import DERIVATION_FIELD
from shared.document_history import EDIT_KIND_EDIT, EDIT_KIND_RESTORE, EDIT_KIND_REVISE
from shared.feedback_sampling import INPUT_FEATURE_REQUEST_IDS_FIELD, INPUT_FEEDBACK_IDS_FIELD
from shared.human_documents import ORIGIN_HUMAN
from shared.review_citations import MARK_FIELD

#: The writers (the served catalogue's ``steps``).
STEPS: Final[dict[str, str]] = {
    'create': 'POST /projects/{id}/documents: a custom document, a hand-written PR/FAQ or PRD, a saved focus group '
              '(api/projects.py create_document, shared/human_documents.py, shared/focus_group_documents.py)',
    'generation': 'A job that writes a document: the document generator (PR/FAQ, PRD, prototype, product report), '
                  'research, a documents merge, a voice interview, a Validate step (jobs/, research/, shared/)',
    'versioning': 'A version series: the next version of a PR/FAQ, PRD or prototype (shared/document_versions.py)',
    'edit': 'PUT /projects/{id}/documents/{doc} and Restore: a new version, or a revision of a custom or research '
            'document (shared/document_history.py)',
    'lineage': "voc-retention: an erased review's id taken out of the lists, and the row marked "
               '(jobs/retention/lineage.py)',
}

EDIT_KINDS: Final = tuple(sorted((EDIT_KIND_EDIT, EDIT_KIND_RESTORE, EDIT_KIND_REVISE)))

_C: Final = ('create', 'generation')
_V: Final = ('versioning',)

FIELDS: Final = (
    # keys and indexes
    field('pk', 'string', _C, "`PROJECT#{project_id}` (a workspace project: `WS#{ws}#PROJECT#{project_id}`): its "
          "project's partition", always=True, key=True),
    field('sk', 'string', _C, '`DOC#{id}`, `RESEARCH#{id}`, `PRODUCT_REPORT#{id}`, or a version of a series: '
          '`PRFAQ#{id}`, `PRD#{id}`, `PROTOTYPE#{id}`', always=True, key=True),
    field('gsi1pk', 'string', _C, "`{pk}#DOCUMENTS`: the project's document listing (index gsi1-by-type)",
          key=True),
    field('gsi1sk', 'string', _C, 'When it was listed (gsi1-by-type)', key=True),
    # the document
    field('document_id', 'string', _C, 'The document id (a version of a series: its own id)', always=True),
    field('document_type', 'string', _C, 'What it is: `custom`, `focus_group`, `prfaq`, `prd`, `prototype`, '
          '`research`, a decision, a voice interview or a Validate step record, among others'),
    field('title', 'string', ('create', 'generation', 'edit'), 'Its title (a version: `Title (vN)`)',
          pii='derived_text'),
    field('content', 'string', ('create', 'generation', 'edit'), 'Its text (markdown); a prototype keeps its HTML '
          'in the raw bucket instead. A review it cites is written `[fb:<id>]` (docs/project-workspace.md, '
          'Lineage)', pii='derived_text'),
    field('created_at', 'string', _C, 'When it (this version) was written (ISO 8601)'),
    field('updated_at', 'string', ('create', 'generation', 'edit'), 'When it last changed (ISO 8601)'),
    field('created_by_sub', 'string', ('create', 'generation'), 'Who created it, a person', pii='personal'),
    field('origin', 'string', ('create',), '`human`: a hand-written PR/FAQ or PRD (since 8.01.00 it may cite '
          'reviews, its `input_feedback_ids`)', values=(ORIGIN_HUMAN,)),
    field('ai_mode', 'string', ('generation', 'edit'), 'The way of working an AI-made one was asked in (8.01.00; '
          "absent: made before then, or not recorded): the leadership view's With AI split", values=MODES),
    field('synthetic', 'boolean', ('create', 'generation'), 'True for what personas said (a focus group, a voice '
          'interview, a synthetic validation run): never evidence'),
    # a version series
    field('base_title', 'string', _V, 'The series title, without its version'),
    field('version', 'number', _V, 'Its version in the series (1, 2, ...)'),
    field('version_allocation_id', 'string', _V, 'What allocated the version (a job, an edit, a restore): a retry '
          'answers the same version'),
    # how it was made (TENETS.md D2, D4)
    field('job_id', 'string', ('generation',), 'The job that wrote it'),
    field('feature_idea', 'string', ('generation',), 'The brief a PR/FAQ or PRD was written from',
          pii='derived_text'),
    field(DERIVATION_FIELD, 'map', ('create', 'generation'), 'What it was made from: source documents, personas, '
          'research, its model and prompt (shared/derivation.py); a focus group: its personas, documents, library '
          'items, rounds and how many reviews it cited'),
    field('analysis', 'map', ('generation',), "The generator's analysis of the feedback it read"),
    field('methodology', 'map', ('create', 'generation'), 'The methodology block: the steps skipped, the evidence, '
          'the warnings (shared/methodology.py)'),
    field(INPUT_FEEDBACK_IDS_FIELD, 'list', ('create', 'generation', 'lineage'), 'The reviews it was written from '
          '(at most 500), in prompt order; an erased one is taken out'),
    field(INPUT_FEATURE_REQUEST_IDS_FIELD, 'list', ('generation', 'lineage'), 'The feedback board requests it read'),
    field('feedback_items_used', 'number', ('generation',), 'How many reviews reached its prompts'),
    field('context_truncated', 'boolean', ('generation',), 'True when its prompts saw less than the filters '
          'matched'),
    field('date_basis', 'string', ('generation',), 'Which date the feedback window applied to: `imported` or '
          '`review`'),
    # edits and versions
    field('revision', 'number', ('edit',), 'A custom or research document: its revision, each edit saving the '
          'one it replaces'),
    field('edit_kind', 'string', ('edit',), 'How this version or revision was made', values=EDIT_KINDS),
    field('edited_by', 'map', ('edit',), '`{sub, kind}`: who saved a revise pass', pii='personal'),
    field('edited_from_id', 'string', ('edit',), 'The version it was edited from'),
    field('revise_job_id', 'string', ('edit',), 'The Revise from comments pass it saves'),
    field('llm_metadata', 'map', ('edit',), "A revise pass's model and prompt version"),
    field('restored_from_id', 'string', ('edit',), 'The version a Restore copied'),
    field('restored_from_version', 'number', ('edit',), 'The version number a Restore copied'),
    # type-specific
    field('prototype_format', 'string', ('generation', 'edit'), "A prototype's format: its HTML, or an early JSON "
          'screen spec'),
    field('prototype_etag', 'string', ('generation', 'edit'), "A prototype's HTML object version"),
    field('merge_instructions', 'string', ('generation',), "A documents merge's instructions", pii='derived_text'),
    field('source_documents', 'list', ('generation',), 'The documents a merge read'),
    field('decision', 'map', ('create', 'edit'), 'A decision record: its verdict, rationale and history '
          '(shared/decision_records.py)', pii='derived_text'),
    # lineage
    field(MARK_FIELD, 'map', ('lineage',), 'Set when an erasure took cited reviews out: how many, its job and '
          'when'),
)

DATASET: Final = Dataset('documents', 'voc-projects', STEPS, FIELDS)
