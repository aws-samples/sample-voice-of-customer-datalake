/**
 * (8.00.00, G173) voc-engineering-start and the way of working: a run's start reads the starter's way of working
 * (lambda/engineering/runtime/handler.py `_start_dial`, through connectors/dial.py) for the run's META, which its
 * conductor follows (flow/dial_steps.py). One GetItem on voc-aggregates, in the people's flag partitions alone and of
 * the row's `mode` alone, as the broker's own statement; the supervisor reads none.
 */
import { describe, expect, it } from 'vitest';

import {
  AGGREGATES_TABLE_ARN, engineeringOnStack, policyText, roleStatementCount,
} from '../test-support/engineering-runtime-fixture';
import { WAY_OF_WORKING_READ_CONDITION } from '../test-support/iam-statements';

describe('the way of working at an engineering run\'s start', () => {
  const on = engineeringOnStack();

  it('lets a start read the starter\'s mode alone, in the people\'s flag partitions', () => {
    expect(roleStatementCount(on.template, 'EngineeringStartRole', {
      Sid: 'StartReadsTheWayOfWorking', Action: 'dynamodb:GetItem', Resource: AGGREGATES_TABLE_ARN,
      Condition: WAY_OF_WORKING_READ_CONDITION,
    })).toBe(1);
  });

  it('gives the supervisor no read of anyone\'s way of working', () => {
    expect(policyText(on.template, 'EngineeringSupervisorRole')).not.toContain('USERFLAGS#');
  });
});
