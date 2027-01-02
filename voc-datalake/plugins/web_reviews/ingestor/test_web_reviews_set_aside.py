"""A web reviews run whose one review SQS refuses as malformed sets it aside and moves on (7.624.00).

The review is named on the run's row with its raw key, before the run's own errors (a blocked target here), and the
target's watermarks move, so the next run does not read the same page again for it.
"""
import json
from unittest.mock import patch

from test_web_reviews_handler import URL, WatermarkTable, ingestor, page, target_config, wm
from web_items import target_from_config

from _shared.base_ingestor import BaseIngestor
from _shared.test.workspace_fixtures import WS
from shared.test.source_profile_fixtures import seeded_source_profiles

BLOCKED = 'https://www.trustpilot.com/review/blocked.example'
WALL = page(url=BLOCKED, status=403, text='', jsonld=(), html='<script src="https://ct.captcha-delivery.com/c.js">')


def test_a_refused_review_is_set_aside_beside_the_runs_own_errors_and_the_watermarks_move():
    table = WatermarkTable()
    rows: list[dict] = []

    def queue(**kwargs) -> dict:
        texts = {e['Id']: json.loads(e['MessageBody'])['text'] for e in kwargs['Entries']}
        bad = [i for i, text in texts.items() if text == 'Lost my bag.']
        return {'Successful': [{'Id': i} for i in texts if i not in bad],
                'Failed': [{'Id': i, 'SenderFault': True, 'Code': 'InvalidMessageContents', 'Message': 'm'}
                           for i in bad]}

    configs = [target_config(), target_config(id='t2', app_name='Walled', url=BLOCKED)]
    # (both targets' sources keep their raw copy in the workspace: a source with no profile there keeps none)
    keep_raw = [{'id': target_from_config(config).source_platform, 'pii': 'allow'} for config in configs]
    with seeded_source_profiles(workspaces={WS: keep_raw}), \
            ingestor(configs, {URL: page(), BLOCKED: WALL}, table=table) as ingesting, \
            patch.object(BaseIngestor, '_update_source_run_status', lambda _self, updates: rows.append(updates)), \
            patch('_shared.base_ingestor.RAW_DATA_BUCKET', 'raw-bucket'), patch('_shared.sqs_utils.metrics'):
        ingesting._sqs.send_message_batch.side_effect = queue
        result = ingesting.run()
    [completed] = [row for row in rows if row.get('status') == 'completed']
    assert (result['status'], len(completed['errors']), completed['errors'][0]) == (
        'success', 2, 'Walled: blocked by DataDome')
    assert completed['errors'][1].startswith('web_')
    said = ' set aside, SQS refused it (InvalidMessageContents); its raw object: raw/web_trustpilot_trustpilot/'
    assert (said in completed['errors'][1], completed['errors'][1].endswith('.json')) == (True, True)
    assert wm('target_t1_newest_review') in table.values
