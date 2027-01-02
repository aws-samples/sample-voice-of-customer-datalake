/**
 * A role's use of the deployment's key for one DynamoDB table's rows: through DynamoDB alone (`kms:ViaService`) and
 * for that table alone (DynamoDB puts the table's name in the encryption context).
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';

/** The statement allowing `actions` on `key`, through DynamoDB in `region`, for `table`'s rows only. */
export function tableKeyStatement(sid: string, actions: string[], key: kms.IKey, table: dynamodb.ITable,
  region: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid,
    actions,
    resources: [key.keyArn],
    conditions: {
      StringEquals: {
        'kms:ViaService': `dynamodb.${region}.amazonaws.com`,
        'kms:EncryptionContext:aws:dynamodb:tableName': table.tableName,
      },
    },
  });
}
