/**
 * list_scrapers says when each connector and scraper last imported, scheduled or by hand (GET /scrapers/connectors
 * `last_import_at`, GET /scrapers `last_run`, from their _last_run watermarks): passed through as the API answers them,
 * and left out for one that never imported (null).
 */
import { describe, expect, it } from 'vitest';
import { fakeContext, fakeDeps, serverTool } from '../test-fixtures.js';

describe('list_scrapers and the last imports', () => {
  it('passes each connector\'s last_import_at and each scraper\'s last_run through, and leaves out a never', async () => {
    const deps = fakeDeps({
      'GET /scrapers': { scrapers: [{ id: 'sc1', name: 'Reviews', last_run: '2026-12-02T06:00:00+00:00' }] },
      'GET /scrapers/connectors': { connectors: [
        { source: 'app_reviews_ios', id: 'ios1', app_name: 'Example Air', last_import_at: '2026-12-02T18:04:00+00:00' },
        { source: 'app_reviews_android', id: 'and1', app_name: 'Our app', last_import_at: null },
      ] },
    });
    const answer: unknown = JSON.parse((await serverTool(deps, 'list_scrapers').execute({}, fakeContext('chat'))).content);
    const connectors: unknown = Reflect.get(Object(answer), 'connectors');
    const scrapers: unknown = Reflect.get(Object(answer), 'scrapers');
    expect(connectors).toStrictEqual([
      { source: 'app_reviews_ios', id: 'ios1', app_name: 'Example Air', last_import_at: '2026-12-02T18:04:00+00:00' },
      { source: 'app_reviews_android', id: 'and1', app_name: 'Our app' },
    ]);
    expect(scrapers).toStrictEqual([{ id: 'sc1', name: 'Reviews', last_run: '2026-12-02T06:00:00+00:00' }]);
  });
});
