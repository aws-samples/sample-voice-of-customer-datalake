/**
 * Regression + drift guard for the shared Python layer bundling recipe
 * (issue #194).
 *
 * The recipe intentionally exists in two places — pythonLayerCode() for CDK
 * synth-time bundling and scripts/build-layers.sh for manual builds. These
 * tests fail if either copy loses one of the load-bearing pieces (throwaway
 * venv, boto3/botocore strip, quiet flags) or if the two copies drift apart,
 * and they enforce the "no inline pip install in stacks" rule the helper's
 * doc comment promises.
 */
import { describe, it, expect } from 'vitest';
import * as fs from 'fs';
import * as path from 'path';
import { z } from 'zod';
import {
  BUILD_VENV, BUILD_VENV_SETUP, LAYER_BUILD_STAMP, LAYER_STRIP, SDK_LAYERS, layerStripSteps, pythonLayerCode,
} from './python-layer-bundling';

// AssetCode keeps its constructor args in TypeScript-private fields, which
// still exist at runtime; parse them with Zod instead of reaching in with
// type assertions.
const assetCodeSchema = z.object({
  path: z.string(),
  options: z.object({
    exclude: z.array(z.string()),
    bundling: z.object({
      platform: z.string(),
      command: z.array(z.string()),
    }),
  }),
});

function parseLayerCode(layerDir: string): z.infer<typeof assetCodeSchema> {
  return assetCodeSchema.parse(pythonLayerCode(layerDir));
}

// The pieces of the recipe that fix issue #194. If any of these disappears,
// the mismatched-botocore bug or the build noise comes back.
const REQUIRED_RECIPE_TOKENS = [
  'python -m venv',              // throwaway venv: kills pip's resolver ERROR
  '--quiet',
  '--no-cache-dir',              // kills the unwritable ~/.cache WARNING
  '--root-user-action=ignore',   // kills the root-user WARNING
  '--disable-pip-version-check', // kills the self-update notice
];

describe('pythonLayerCode', () => {
  const parsed = parseLayerCode('lambda/layers/processing-deps');
  const command = parsed.options.bundling.command.join(' ');

  it('targets ARM64 and installs from requirements.txt via a throwaway venv', () => {
    expect(parsed.options.bundling.platform).toBe('linux/arm64');
    expect(command).toContain(`${BUILD_VENV}/bin/pip install -r requirements.txt`);
    for (const token of REQUIRED_RECIPE_TOKENS) {
      expect(command).toContain(token);
    }
  });

  it('builds the venv in a private mktemp dir, never a fixed world-writable path', () => {
    expect(command).toContain(`${BUILD_VENV_SETUP} && python -m venv ${BUILD_VENV}`);
    expect(command).not.toMatch(/\/tmp\//);
  });

  it('strips boto3/botocore so the runtime-provided matched pair wins', () => {
    expect(command).toMatch(/rm -rf [^&]*\/python\/boto3 /);
    expect(command).toContain('/python/botocore');
    expect(command).toContain('/python/boto3-*');
    expect(command).toContain('/python/botocore-*');
  });

  it('strips the whole runtime-provided SDK closure, so no layer copy shadows the runtime\'s', () => {
    // The Lambda Python 3.15 runtime's own site-packages (scripts/audit/layer_dists.py RUNTIME_PROVIDED).
    for (const entry of ['s3transfer', 'jmespath', 'dateutil', 'python_dateutil-*', 'six.py', 'six-*', 'urllib3', 'urllib3-*']) {
      expect(command).toContain(`/asset-output/python/${entry} `);
    }
  });

  it('drops what never runs in Lambda: console scripts, type stubs, packaged tests', () => {
    expect(command).toContain(layerStripSteps('/asset-output/python'));
    expect(command).toContain('-name "*.pyi" -type f -delete');
    expect(command).toContain('-mindepth 2 -type d -name tests -prune');
    expect(LAYER_STRIP.filter((entry) => entry === 'bin' || entry === '*-stubs')).toStrictEqual(['bin', '*-stubs']);
  });

  it('keeps bytecode and package metadata', () => {
    expect(command).not.toMatch(/\.pyc|dist-info|__pycache__/);
  });

  it('excludes local build output so deploys never ship a stale nested copy', () => {
    expect(parsed.options.exclude).toContain('python');
    expect(parsed.options.exclude).toContain(LAYER_BUILD_STAMP);
    expect(parsed.options.exclude).toContain('**/.DS_Store');
  });
});

describe('pythonLayerCode for a layer that ships its own SDK (7.614.00, keepSdk)', () => {
  const kept = assetCodeSchema.parse(pythonLayerCode('lambda/layers/bedrock-sdk-deps', { keepSdk: true }));
  const command = kept.options.bundling.command.join(' ');

  it('keeps boto3, botocore and their closure (a matched pair, vendored together)', () => {
    for (const entry of ['boto3', 'botocore', 's3transfer', 'jmespath', 'dateutil', 'six.py', 'urllib3']) {
      expect(command).not.toContain(`/asset-output/python/${entry} `);
    }
  });

  it('still drops what never runs (console scripts, type stubs, packaged tests)', () => {
    expect(command).toContain(layerStripSteps('/asset-output/python', true));
    expect(command).toContain('/asset-output/python/bin');
    expect(command).toContain('-name "*.pyi" -type f -delete');
  });

  it('is the same recipe otherwise (the throwaway venv, the quiet flags, arm64)', () => {
    expect(kept.options.bundling.platform).toBe('linux/arm64');
    for (const token of REQUIRED_RECIPE_TOKENS) expect(command).toContain(token);
  });

  it('is refused for a layer build-layers.sh would strip the SDK of (one not in SDK_LAYERS)', () => {
    expect(() => pythonLayerCode('lambda/layers/processing-deps', { keepSdk: true })).toThrow(/SDK_LAYERS/);
  });
});

describe('lockstep with scripts/build-layers.sh', () => {
  const script = fs.readFileSync(path.join(process.cwd(), 'scripts', 'build-layers.sh'), 'utf8');

  it('manual builds use the same venv + flags recipe', () => {
    for (const token of [...REQUIRED_RECIPE_TOKENS, BUILD_VENV_SETUP, `${BUILD_VENV}/bin/pip install`]) {
      expect(script).toContain(token);
    }
  });

  it('manual builds never use a fixed path under /tmp either', () => {
    expect(script).not.toMatch(/\/tmp\//);
  });

  it('manual builds run the identical strip steps', () => {
    expect(script).toContain(layerStripSteps('/var/task/python'));
  });

  it('manual builds keep the SDK of exactly the layers the stacks build with keepSdk (7.614.00)', () => {
    expect(script).toContain(layerStripSteps('/var/task/python', true));
    expect(script).toContain(`SDK_LAYERS="${SDK_LAYERS.join(' ')}"`);
    expect(SDK_LAYERS).toStrictEqual(['bedrock-sdk-deps']);
  });

  it('manual builds build every layer dir, the split ones included', () => {
    expect(script).toContain('for layer_dir in "$LAYERS_DIR"/*/; do');
  });

  it('manual builds write the stamp the CDK asset excludes', () => {
    expect(script).toContain(`STAMP_NAME="${LAYER_BUILD_STAMP}"`);
  });

  it('manual builds strip boto3/botocore too', () => {
    expect(script).toMatch(/rm -rf [^"]*\/python\/boto3 /);
    expect(script).toContain('/python/botocore');
    expect(script).toContain('/python/boto3-*');
    expect(script).toContain('/python/botocore-*');
  });
});

describe('layer source dirs', () => {
  // pythonLayerCode() deploys ONLY pip-installed dependencies. Anything else
  // placed in a layer dir would silently not ship — fail loudly instead.
  const allowedEntries = new Set(['requirements.txt', 'python', LAYER_BUILD_STAMP, 'README.md', '.DS_Store']);
  const layersRoot = path.join(process.cwd(), 'lambda', 'layers');

  for (const layerDir of fs.readdirSync(layersRoot).filter((entry) => !entry.startsWith('.'))) {
    it(`${layerDir} contains no first-party files that would silently not deploy`, () => {
      const entries = fs.readdirSync(path.join(layersRoot, layerDir));
      const unexpected = entries.filter((entry) => !allowedEntries.has(entry));
      expect(unexpected).toStrictEqual([]);
    });
  }
});

describe('stacks use the shared helper', () => {
  it('no stack defines an inline pip install', () => {
    const stacksDir = path.join(process.cwd(), 'lib', 'stacks');
    const offenders = fs.readdirSync(stacksDir)
      // Non-test sources only, matching lambda-asset-excludes.test.ts — a
      // stack test may legitimately mention "pip install" in a string.
      .filter((file) => file.endsWith('.ts') && !file.endsWith('.test.ts'))
      .filter((file) => fs.readFileSync(path.join(stacksDir, file), 'utf8').includes('pip install'));
    expect(offenders).toStrictEqual([]);
  });
});
