/**
 * What a manifest promises that the synth now holds (8.00.00, docs/plugin-architecture.md):
 *
 * - `minPlatformVersion` is compared with the platform's release (the repo-root package.json `version`): a manifest
 *   that needs a later platform fails the load, so the synth stops before it deploys a plugin the platform cannot run.
 *   Before, the field was only format-checked.
 * - `integrity`, when recorded, is verified on every load, so the synth fails when the plugin's code no longer matches
 *   it. Before, only `validate-plugins.ts --verify-integrity` checked it, and the synth never did.
 *
 * Real folders on disk (the main loader suite mocks `fs`).
 */
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { generateIntegrityHashes, loadPlugins } from './plugin-loader';

const PLUGIN = 'demo_plugin';
const AGGREGATE_LOAD_ERROR = /^Failed to load 1 plugin\(s\)$/;

const dir = { current: '' };

function writeManifest(extra: Record<string, unknown> = {}): void {
  writeFileSync(join(dir.current, PLUGIN, 'manifest.json'), JSON.stringify({
    id: PLUGIN, name: 'Demo', icon: 'Synthetic', infrastructure: { ingestor: { enabled: true } }, ...extra,
  }));
}

function writeHandler(body: string): void {
  writeFileSync(join(dir.current, PLUGIN, 'ingestor', 'handler.py'), body);
}

beforeEach(() => {
  dir.current = mkdtempSync(join(tmpdir(), 'voc-synth-checks-'));
  mkdirSync(join(dir.current, PLUGIN, 'ingestor'), { recursive: true });
  writeHandler('print(1)\n');
});

afterEach(() => {
  rmSync(dir.current, { recursive: true, force: true });
});

describe('minPlatformVersion', () => {
  it('fails the load when the manifest needs a later platform', () => {
    writeManifest({ minPlatformVersion: '8.1.0' });
    expect(() => loadPlugins(dir.current, { platformVersion: '8.0.0' })).toThrow(AGGREGATE_LOAD_ERROR);
  });

  it('compares each part as a number, not as text', () => {
    writeManifest({ minPlatformVersion: '8.10.0' });
    expect(() => loadPlugins(dir.current, { platformVersion: '8.9.0' })).toThrow(AGGREGATE_LOAD_ERROR);
  });

  it.each([
    ['the same release, padded', '8.00.00'],
    ['an earlier release', '7.99.0'],
  ])('loads a manifest that needs %s', (_label, needed) => {
    writeManifest({ minPlatformVersion: needed });
    expect(loadPlugins(dir.current, { platformVersion: '8.0.0' }).map((plugin) => plugin.id)).toStrictEqual([PLUGIN]);
  });

  it('holds a manifest to the platform release when none is given', () => {
    writeManifest({ minPlatformVersion: '999.0.0' });
    expect(() => loadPlugins(dir.current)).toThrow(AGGREGATE_LOAD_ERROR);
  });
});

describe('integrity at load', () => {
  it('loads a plugin whose code matches its recorded hash', () => {
    writeManifest();
    generateIntegrityHashes(PLUGIN, dir.current);
    expect(loadPlugins(dir.current).map((plugin) => plugin.integrity?.ingestor === undefined)).toStrictEqual([false]);
  });

  it('fails the load when the code changed after its hash was recorded', () => {
    writeManifest();
    generateIntegrityHashes(PLUGIN, dir.current);
    writeHandler('print(2)\n');
    expect(() => loadPlugins(dir.current)).toThrow(AGGREGATE_LOAD_ERROR);
  });

  it('does not check a plugin that records no hash', () => {
    writeManifest();
    writeHandler('print(3)\n');
    expect(loadPlugins(dir.current).map((plugin) => plugin.id)).toStrictEqual([PLUGIN]);
  });
});
