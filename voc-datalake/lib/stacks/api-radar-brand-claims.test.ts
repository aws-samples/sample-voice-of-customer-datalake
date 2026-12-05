/**
 * Radar's brand claims, R3a: a workspace's scraper, app connector, review page or upload may name only a brand of
 * its own Radar brand list (lambda/shared/workspace_request.py `check_radar_brand`). The three APIs that save one
 * read that list: one GetItem on a workspace's `WS#{ws}#SETTINGS#radar` partition, and nothing else of voc-radar.
 */

import { describe, it, expect, beforeAll } from 'vitest';

import { apiTemplate, policyStatementsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

const ROLES = ['IntegrationsLambdaRole', 'ScrapersLambdaRole', 'ManualImportLambdaRole'] as const;

describe('the source saves that read a workspace\'s Radar brand list', () => {
  it.each(ROLES)('%s reads one workspace\'s Radar settings partition only, by GetItem', (role) => {
    const radar = policyStatementsOf(apiTemplate(), role).filter((s) => s.resource.includes('Radar'));
    expect(radar.map((s) => [s.actions, s.condition])).toStrictEqual([[
      ['dynamodb:GetItem'],
      { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#ws_${'?'.repeat(26)}#SETTINGS#radar`] } },
    ]]);
  });

  it.each(['voc-integrations-api', 'voc-scrapers-api', 'voc-manual-import-api'])('%s names voc-radar', (service) => {
    expect(serviceEnvironment(apiTemplate(), service)).toHaveProperty('RADAR_TABLE');
  });
});
