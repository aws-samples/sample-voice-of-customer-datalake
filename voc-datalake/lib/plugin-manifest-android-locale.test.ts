/**
 * The Android app form offers the review locale its ingestor reads (8.00.00, docs/mobile-app-reviews.md): `lang` and
 * `country`, both optional text fields of the manifest's `config`, which the app editor renders field by field. The
 * apps route checks them (lambda/shared/app_review_locale.py). Before, only an API caller could set them.
 */
import * as path from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadPlugins } from './plugin-loader';

const android = loadPlugins(path.join(__dirname, '../plugins')).find((plugin) => plugin.id === 'app_reviews_android');
const field = (key: string) => android?.config.find((entry) => entry.key === key);

describe('the Android app form', () => {
  it.each(['lang', 'country'])('offers %s as an optional, non-secret text field', (key) => {
    expect([field(key)?.type, field(key)?.required, field(key)?.secret]).toStrictEqual(['text', false, false]);
  });

  it('places the locale beside the package name', () => {
    expect(android?.config.map((entry) => entry.key).slice(1, 4)).toStrictEqual(['package_name', 'lang', 'country']);
  });
});
