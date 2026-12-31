"""A whole file's records without the erased person's (8.00.00, G91; shared/whole_file_rows.py)."""
from __future__ import annotations

import json

from shared.whole_file_rows import without_rows


def _rewritten(body: bytes, extension: str, value: str, field: str) -> tuple[bytes, int]:
    """The file without the matching records, which it can judge."""
    result = without_rows(body, extension, value, field)
    assert result is not None
    return result

def test_a_csv_keeps_its_header_and_every_row_but_the_matching_ones() -> None:
    body = b'id,author,text\r\n1,Pat,Late\r\n2,Ann,Fine\r\n3, Pat ,Again\r\n'
    out, removed = _rewritten(body, '.csv', 'Pat', 'author')
    assert removed == 2
    assert out == b'id,author,text\r\n2,Ann,Fine\r\n'


def test_an_email_matches_case_insensitively_and_a_part_of_a_value_never() -> None:
    body = b'email;text\nPAT@Example.com;a\npat@example.com.au;b\nann@example.com;Pat@example.com wrote\n'
    out, removed = _rewritten(body, '.csv', 'pat@example.com', 'email')
    assert removed == 1
    assert out.decode() == 'email;text\npat@example.com.au;b\nann@example.com;Pat@example.com wrote\n'


def test_an_author_never_matches_a_longer_name() -> None:
    body = b'author,text\nAnna,a\n'
    assert without_rows(body, '.csv', 'Ann', 'author') == (body, 0)


def test_a_json_upload_drops_the_matching_items_and_keeps_its_other_fields() -> None:
    document = {'job_id': 'j1', 'items': [{'id': '1', 'meta': {'email': 'pat@example.com'}}, {'id': '2'}],
                'uploaded_by': 'admin'}
    out, removed = _rewritten(json.dumps(document).encode(), '.json', 'Pat@example.com', 'email')
    assert removed == 1
    assert json.loads(out) == {'job_id': 'j1', 'items': [{'id': '2'}], 'uploaded_by': 'admin'}


def test_a_paste_file_drops_the_matching_final_review() -> None:
    document = {'job_id': 'j1', 'final_reviews': [{'author': 'Pat', 'text': 'x'}, {'author': 'Ann', 'text': 'y'}]}
    out, removed = _rewritten(json.dumps(document).encode(), '.json', 'Pat', 'author')
    assert (removed, json.loads(out)['final_reviews']) == (1, [{'author': 'Ann', 'text': 'y'}])


def test_a_jsonl_file_drops_the_matching_lines_and_keeps_one_it_cannot_parse() -> None:
    body = b'{"author": "Pat"}\nnot json Pat\n{"author": "Ann"}\n'
    out, removed = _rewritten(body, '.jsonl', 'Pat', 'author')
    assert (removed, out) == (1, b'not json Pat\n{"author": "Ann"}\n')


def test_a_file_with_no_match_comes_back_as_it_was() -> None:
    body = b'\xef\xbb\xbfid,text\n1,ok\n'
    assert without_rows(body, '.csv', 'Pat', 'author') == (body, 0)


def test_a_kind_it_does_not_read_or_text_it_cannot_judge_is_none() -> None:
    assert without_rows(b'PK\x03\x04', '.xlsx', 'Pat', 'author') is None
    assert without_rows(b'\xff\xfe\x00', '.csv', 'Pat', 'author') is None
    assert without_rows(b'{not json', '.json', 'Pat', 'author') is None
    assert without_rows(b'"just a string"', '.json', 'Pat', 'author') is None


def test_a_row_id_is_matched_in_the_id_column_only_never_a_rating_equal_to_it() -> None:
    """8.00.00 review (metrics-feedback-07, D1): an erasure by CSV row id ``3`` leaves out the row whose id is 3, never
    another customer's row rated 3."""
    body = b'review_id,rating,text\n3,5,Late\n7,3,Fine\n'
    out, removed = _rewritten(body, '.csv', '3', 'csv_row_id')
    assert (removed, out) == (1, b'review_id,rating,text\n7,3,Fine\n')


def test_an_author_is_matched_in_an_author_column_never_an_assignee_of_the_same_name() -> None:
    body = b'Author,Assignee,text\nPat,Ann,a\nBo,Pat,b\n'
    out, removed = _rewritten(body, '.csv', 'Pat', 'author')
    assert (removed, out) == (1, b'Author,Assignee,text\nBo,Pat,b\n')
    records = [{'author': 'Pat', 'id': '1'}, {'author': 'Bo', 'agent': 'Pat', 'id': '2'}]
    out, removed = _rewritten(json.dumps({'items': records}).encode(), '.json', '2', 'source_id')
    assert (removed, json.loads(out)['items']) == (1, [records[0]])


def test_a_file_whose_columns_do_not_name_the_field_leaves_nothing_out() -> None:
    """A form import's questions, an explicit column map's headers: the value is found in no column of its field, so
    the file comes back as it was and the run keeps it listed for review."""
    body = b'Your name,How likely,Comment\nPat,3,ok\n'
    assert without_rows(body, '.csv', 'Pat', 'author') == (body, 0)
    assert without_rows(body, '.csv', '3', 'csv_row_id') == (body, 0)


def test_a_field_with_no_rule_cannot_be_judged() -> None:
    assert without_rows(b'id,text\n1,ok\n', '.csv', '1', 'phone') is None
