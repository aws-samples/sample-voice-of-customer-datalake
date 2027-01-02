#!/usr/bin/env node

/**
 * The dev mock's app-review connector names (mock-app-names.js), as the API answers them
 * (lambda/api/integrations_handler.py save_app_config and the shared app_source_platform, 7.232.00):
 *
 * - `POST /integrations/{app_reviews_ios|app_reviews_android}/apps` refuses (400, nothing saved) a name whose reviews
 *   could never be imported: with a '#' (a fullwidth one too, after NFKC), of invisible characters only, or too long
 *   once its `_iOS` / `_Android` is added; its message says what to use;
 * - a name it takes is saved and answered with `source_platform`, `<name>_iOS` / `<name>_Android`, the name trimmed;
 * - a web review page answers its minted `source_id`; a review page's name is not held to the app rule.
 *
 * Boots mock-server.js on a free port. Run: node --test scripts/mock-app-names.test.mjs
 */

import { strict as assert } from 'node:assert'
import { describe, it } from 'node:test'
import { mockCaller, useMockServer } from './mock-server-harness.mjs'
import { APP_REVIEW_SUFFIXES, MAX_SOURCE_PLATFORM_LENGTH, appSourcePlatform, pyStrip, storedSourcePlatform } from '../mock-app-names.js'

const mock = useMockServer()
const call = mockCaller(mock)

const refusal = (most) => 'Reviews cannot be imported under that app_name: use visible text with no "#", at most '
  + `${most} characters once normalised.`

/** Saves `app` as a create; the [status, body] and whether the list then holds its name. */
async function create(source, app) {
  const [status, body] = await call('POST', `/integrations/${source}/apps`, { app, mode: 'create' })
  const [, listed] = await call('GET', `/integrations/${source}/apps`)
  return { status, body, stored: listed.apps.some((stored) => stored.app_name === app.app_name) }
}

describe('mock app-review connector names', () => {
  it('allows the API\'s 256 characters, the suffixes leaving 252 (iOS) and 248 (Android) for the name', () => {
    assert.equal(MAX_SOURCE_PLATFORM_LENGTH, 256)
    assert.deepEqual(APP_REVIEW_SUFFIXES, { app_reviews_ios: '_iOS', app_reviews_android: '_Android' })
  })

  for (const [label, name] of [
    ['a "#"', 'Example #1'],
    ['a fullwidth "#", after NFKC', 'Example \uFF031'],
    ['invisible characters only', '\u200B\u200D'],
  ]) {
    it(`refuses an iOS name with ${label}, saving nothing`, async () => {
      const result = await create('app_reviews_ios', { app_name: name, app_id: '555000111' })
      assert.deepEqual([result.status, result.body], [400, { success: false, error: refusal(252) }])
      assert.equal(result.stored, false)
    })
  }

  it('takes an iOS name of 252 characters and refuses 253, its _iOS past 256', async () => {
    const ok = await create('app_reviews_ios', { app_name: 'a'.repeat(252), app_id: '555000112' })
    assert.equal(ok.status, 200)
    assert.equal(ok.body.source_platform, `${'a'.repeat(252)}_iOS`)
    const long = await create('app_reviews_ios', { app_name: 'b'.repeat(253), app_id: '555000113' })
    assert.deepEqual([long.status, long.body.error, long.stored], [400, refusal(252), false])
  })

  it('names the Android limit with its own suffix (248)', async () => {
    const result = await create('app_reviews_android', { app_name: 'Example #2', package_name: 'com.example.two' })
    assert.deepEqual([result.status, result.body.error, result.stored], [400, refusal(248), false])
  })

  it('saves a plain name and answers the source its reviews are stored under, the name trimmed', async () => {
    const ios = await create('app_reviews_ios', { app_name: '  Example One ', app_id: '555000114' })
    assert.deepEqual([ios.status, ios.body.source_platform], [200, 'Example One_iOS'])
    const android = await create('app_reviews_android', { app_name: 'Example One', package_name: 'com.example.one' })
    assert.deepEqual([android.status, android.body.source_platform], [200, 'Example One_Android'])
  })

  it('answers a review page its minted source_id, its name not held to the app rule', async () => {
    const result = await create('web_reviews', { app_name: 'Example #3', url: 'https://reviews.example.com/three' })
    assert.equal(result.status, 200)
    assert.equal(result.body.source_platform, result.body.app.source_id)
    assert.match(result.body.source_platform, /^web_/)
  })
})

describe('the stored key, as the ingest schema cleans it', () => {
  it('drops control and invisible characters, applies NFKC and counts code points', () => {
    assert.equal(storedSourcePlatform('Ex\u0007am\u200Bple'), 'Example')
    assert.equal(storedSourcePlatform('\uFF21pp'), 'App')
    assert.equal(storedSourcePlatform('\u{1F600}'.repeat(256)), '\u{1F600}'.repeat(256))
    assert.equal(storedSourcePlatform('\u{1F600}'.repeat(257)), null)
  })

  it('checks the length before cleaning (260 raw, 250 clean) and after NFKC (15 raw, 270 after)', () => {
    assert.equal(storedSourcePlatform('a'.repeat(250) + '\u200B'.repeat(10)), null)
    assert.equal(storedSourcePlatform('\uFDFA'.repeat(15)), null)
    assert.equal(storedSourcePlatform('\uFDFA'.repeat(14)), '\uFDFA'.repeat(14).normalize('NFKC'))
  })

  it('strips as Python does: \\x1c-\\x1f and \\x85 go, \\uFEFF stays until the invisible characters are dropped', () => {
    assert.equal(pyStrip('\x1c\x85 Ex \x1f'), 'Ex')
    assert.equal(pyStrip('Ex \uFEFF'), 'Ex \uFEFF')
    assert.equal(appSourcePlatform('app_reviews_ios', { app_name: 'Ex \uFEFF' }), 'Ex _iOS')
    assert.equal(appSourcePlatform('app_reviews_ios', { app_name: '\x85' }), null)
  })

  it('names no source for another connector, a missing name or a name of spaces', () => {
    assert.equal(appSourcePlatform('webscraper', { app_name: 'Example' }), null)
    assert.equal(appSourcePlatform('app_reviews_ios', {}), null)
    assert.equal(appSourcePlatform('app_reviews_ios', { app_name: '   ' }), null)
  })
})
