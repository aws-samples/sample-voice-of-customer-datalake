import { describe, expect, it, vi } from 'vitest';
import { countModelCheck, MODEL_CHECK_FALL_METRIC, MODEL_REFUSED_METRIC } from './model-fallback.js';
import {
  NO_MODEL,
  NOT_LISTED,
  PASSES,
  RANKED,
  TRANSIENT,
  UNKNOWN_DEPLOYMENT,
  deploymentOf,
  ofThisRelease,
  statusUsable,
  usable,
  verdictsOf,
  walk,
} from './model-pick.js';

/**
 * The shared cases (lambda/shared/test/model_pick_cases.json), which shared/test/test_model_pick.py runs too: a rule of
 * the walk, a status or a rank changed in one language and not the other is red.
 */
interface WalkCase {
  name: string;
  row: unknown;
  primary: string;
  fallbacks: string[];
  allowed: string[] | null;
  home: string | null;
  expect: string[];
}
interface Fixture {
  statuses: { usable: string[]; not_usable: string[] };
  release: { now: string; rows: { name: string; row: unknown; this_release: boolean }[] };
  counts: { namespace: string; refused: string; fall: string; overruled: string; dimensions: string[][];
    deployment: { variable: string; unknown: string } };
  ranked: Record<string, [string, number]>;
  cases: WalkCase[];
}

const fixture = JSON.parse(Object.values(
  import.meta.glob<string>('../../../shared/test/model_pick_cases.json', { eager: true, query: '?raw', import: 'default' }),
)[0] ?? '{}') as Fixture;

describe('the shared cases (model_pick_cases.json), as Python runs them', () => {
  it('reads a fixture that holds cases (an emptied one is red, never a silent pass)', () => {
    expect(fixture.cases.length).toBeGreaterThan(0);
  });

  it.each(fixture.cases.map((testCase) => [testCase.name, testCase] as const))('%s', (_name, testCase) => {
    const allowed = testCase.allowed === null ? undefined : new Set(testCase.allowed);
    expect(walk(testCase.primary, testCase.fallbacks, verdictsOf(testCase.row), RANKED, allowed,
      testCase.home ?? undefined)).toStrictEqual(testCase.expect);
  });

  it('holds its rank table to the fixture\'s, which the Python suite holds to model_config.py RANKED', () => {
    expect(Object.fromEntries(Object.entries(RANKED).map(([id, [line, rank]]) => [id, [line, rank]])))
      .toStrictEqual(fixture.ranked);
  });

  it('reads every status in the fixture\'s table as Python does', () => {
    expect(fixture.statuses.usable.map(statusUsable)).toStrictEqual(fixture.statuses.usable.map(() => true));
    expect(fixture.statuses.not_usable.map(statusUsable)).toStrictEqual(fixture.statuses.not_usable.map(() => false));
    expect(new Set(fixture.statuses.usable.filter((status) => status !== PASSES && status !== NOT_LISTED)))
      .toStrictEqual(TRANSIENT);
  });

  it.each(fixture.release.rows.map((row) => [row.name, row] as const))('release: %s', (_name, row) => {
    expect(ofThisRelease(row.row, fixture.release.now)).toBe(row.this_release);
  });

  it('names the deployment as the counts table says', () => {
    expect([deploymentOf({ [fixture.counts.deployment.variable]: ' voc-aggregates-x ' }), deploymentOf({})])
      .toStrictEqual(['voc-aggregates-x', fixture.counts.deployment.unknown]);
    expect(UNKNOWN_DEPLOYMENT).toBe(fixture.counts.deployment.unknown);
  });

  it('writes each count in the counts table\'s namespace, names and dimensions (the alarms read them)', () => {
    // (the chat writes the refusal and the fall; the overrule is the data path's, which the stream has none of)
    const log = vi.spyOn(console, 'log').mockImplementation(() => undefined);
    try {
      countModelCheck(MODEL_REFUSED_METRIC, 'chat');
      countModelCheck(MODEL_CHECK_FALL_METRIC, 'chat');
      const written = log.mock.calls.map(([line]) => {
        const { _aws: { CloudWatchMetrics: [emf] } } = JSON.parse(String(line)) as {
          _aws: { CloudWatchMetrics: [{ Namespace: string; Dimensions: string[][]; Metrics: { Name: string }[] }] };
        };
        return [emf.Namespace, emf.Metrics.map((metric) => metric.Name), emf.Dimensions];
      });
      const { namespace, refused, fall, dimensions } = fixture.counts;
      expect(written).toStrictEqual([[namespace, [refused], dimensions], [namespace, [fall], dimensions]]);
    } finally {
      log.mockRestore();
    }
  });
});

describe('model-pick', () => {
  it('reads no check yet as every model usable, and a row as ruling once there', () => {
    expect([usable(undefined, 'any'), usable(verdictsOf({ models: { m: { status: 'no_quota' } } }), 'm')])
      .toStrictEqual([true, false]);
  });

  it('reads a row that is not a check as no check, and one with no models as holding none', () => {
    expect([verdictsOf(undefined), verdictsOf(null), verdictsOf({ pk: 'x' })]).toStrictEqual([undefined, undefined, {}]);
  });

  it('never raises on a damaged status, and reads it as not usable', () => {
    expect(verdictsOf({ models: { m: { status: ['available'] }, n: { status: { S: 'available' } }, o: 'x' } }))
      .toStrictEqual({ m: false, n: false, o: false });
  });

  it('reads only a verdict the row holds, never an inherited property, as Python\'s dict.get', () => {
    expect([usable({}, 'constructor'), usable({ x: false }, 'toString'), usable({ x: false }, 'x')])
      .toStrictEqual([true, true, false]);
  });

  it('refuses in the Python module\'s words', () => {
    expect(NO_MODEL).toBe(
      'No model is available for this right now: check Administration -> AI models (GET /settings/model lists what can run).');
  });
});
