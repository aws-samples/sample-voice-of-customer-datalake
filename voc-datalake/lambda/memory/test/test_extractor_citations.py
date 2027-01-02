"""The memory extractor indexes every memory it writes by the reviews its source cites (8.00.00, W7b item 6;
memory/extractor/handler.py ``index_learned``, shared/review_citations.py), against moto: a session's tool results and
an agent run's citations are its source's; a review an erasure has marked is taken out of the memory as it is written,
and its index row is left (the extractor deletes nothing)."""
import json

from memory.extractor import handler as extractor
from memory.test.test_extractor import OWNER, PERSONAL_PK, _session, _sqs_event
from shared import review_citations as citations
from shared.review_quotes import ERASED_TEXT, quote_grams
from shared.test.memory_fixtures import model_reply

REVIEW = 'The checkout page froze twice and I lost my whole basket of groceries'
MESSAGES = [
    {'role': 'user', 'content': 'Why do people abandon checkout?'},
    {'role': 'tool', 'content': json.dumps({'items': [{'feedback_id': 'f1', 'original_text': REVIEW}]})},
    {'role': 'assistant', 'content': f'One said: {REVIEW}'},
    {'role': 'user', 'content': 'Our customers abandon checkout when the page freezes'},
]
REPLY = model_reply([
    {'statement': f'Customers abandon checkout: "{REVIEW}"', 'kind': 'customer', 'scope': 'company',
     'confidence': 0.9, 'retention': 'decay'},
])


def _run_session(world, worker_context):
    _session(world, MESSAGES)
    world.converse.return_value = REPLY
    assert extractor.lambda_handler(_sqs_event({'kind': 'session', 'session_id': 'conv1', 'owner_sub': OWNER}),
                                    worker_context) == {'batchItemFailures': []}
    [company] = world.memories()
    return company


def test_a_memory_learned_from_a_session_is_indexed_by_the_reviews_its_tools_read(world, worker_context):
    company = _run_session(world, worker_context)
    [row] = citations.citations(world.aggregates, citations.MEMORIES, 'f1', scope=None)
    assert citations.artifact_of(row) == {'pk': company['pk'], 'sk': company['sk']}
    assert (company['cited_feedback_ids'], bool(company['citations_indexed'])) == ({'f1'}, True)
    assert world.memories(PERSONAL_PK) == []


def test_a_review_an_erasure_marked_is_taken_out_as_the_memory_is_written(world, worker_context):
    citations.put_erased(world.aggregates, 'f1', {'job_id': 'er_00000000aaaa', 'mode': 'erase'},
                         quote_grams('f1', [REVIEW]), scope=None)
    company = _run_session(world, worker_context)
    assert (company['statement'], 'embedding' in company) == (f'Customers abandon checkout: "{ERASED_TEXT}"', False)
    assert company['erased_evidence']['job_id'] == 'er_00000000aaaa'
    assert len(citations.citations(world.aggregates, citations.MEMORIES, 'f1', scope=None)) == 1


def test_an_agent_runs_citations_index_its_memory(world, worker_context):
    world.converse.return_value = REPLY
    extractor.lambda_handler(_sqs_event({'kind': 'agent_run', 'ref': 'ar_1', 'agent_id': 'ag_1',
                                         'text': 'Reviewed [fb:f2] and [fb:f3]'}), worker_context)
    [row] = world.memories()
    assert row['cited_feedback_ids'] == {'f2', 'f3'}
