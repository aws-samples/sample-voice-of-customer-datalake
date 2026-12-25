/**
 * Which region the suite's read-only AWS CLI calls go to (lib/aws.ts): E2E_AWS_REGION, else the AWS CLI's own
 * AWS_REGION / AWS_DEFAULT_REGION, else us-east-1, where a new deployment goes.
 *   npx playwright test -c playwright.unit.config.ts unit/aws-region.spec.ts
 */
import { expect, test } from '@playwright/test'
import { deploymentRegion } from '../lib/aws'

test('an explicit E2E_AWS_REGION wins over the AWS CLI variables', () => {
  expect(deploymentRegion({ E2E_AWS_REGION: 'us-west-2', AWS_REGION: 'eu-west-1', AWS_DEFAULT_REGION: 'eu-central-1' }))
    .toBe('us-west-2')
})

test('then AWS_REGION, then AWS_DEFAULT_REGION', () => {
  expect(deploymentRegion({ AWS_REGION: 'eu-west-1', AWS_DEFAULT_REGION: 'eu-central-1' })).toBe('eu-west-1')
  expect(deploymentRegion({ AWS_DEFAULT_REGION: 'eu-central-1' })).toBe('eu-central-1')
})

test('with none set (or only empty ones) it is us-east-1, the region a new deployment goes to', () => {
  expect(deploymentRegion({})).toBe('us-east-1')
  expect(deploymentRegion({ E2E_AWS_REGION: '', AWS_REGION: ' ' })).toBe('us-east-1')
})
