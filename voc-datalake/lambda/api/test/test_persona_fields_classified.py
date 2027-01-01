"""A generated persona's item holds only fields the workspace export classifies (7.619.00).

``_build_persona_items`` builds the items the save writes later, which the static check
(jobs/workspace_export/test/test_project_fields.py) does not read as a write: its ``supporting_evidence`` and
``evidence_feedback_ids`` reached a workspace export as ``unclassified:*``. So it is run here, with a persona carrying
every section the prompt asks for."""
from datetime import UTC, datetime

import projects
from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED

FEEDBACK = [{'feedback_id': f'fb-{n}', 'source_platform': 'web'} for n in range(1, 4)]
PERSONA = {
    'name': 'Sample Persona', 'tagline': 'Plans every trip', 'confidence': 'high', 'feedback_count': 3,
    'identity': {'age_range': '30s'}, 'goals_motivations': {'primary_goal': 'speed'},
    'pain_points': {'current_challenges': ['crashes']}, 'behaviors': {'usage': 'daily'},
    'context_environment': {'device': 'phone'}, 'quotes': [{'text': 'It crashed'}],
    'scenario': {'title': 'Booking'}, 'supporting_evidence': ['Review #2'],
    # 7.627.00: the gender the generator states with the name (its avatar and default voice follow it).
    'gender': 'female',
}


def test_every_field_a_generated_persona_gets_is_exported_or_excluded():
    [(_persona_id, _parsed, item)] = projects._build_persona_items(
        'proj-1', [PERSONA], FEEDBACK, persona_count=1, source_breakdown={'web': 3}, llm_time=1,
        now_dt=datetime(2026, 12, 20, tzinfo=UTC), model_id='model', date_basis='imported',
        input_ids=[f['feedback_id'] for f in FEEDBACK], items_seen=3, workspace=None,
    )
    assert {'supporting_evidence', 'evidence_feedback_ids', 'gender'} <= set(item)
    assert sorted(set(item) - EXPORTED - EXCLUDED) == []
