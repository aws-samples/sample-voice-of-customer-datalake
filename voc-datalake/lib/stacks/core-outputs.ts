/**
 * VocCoreStack's outputs: the names, ids and URLs frontend/scripts/deploy.sh, the docs and the operator read. Created
 * on the stack itself with the ids they always had (an output's id is its OutputKey), by core-stack.ts at the point
 * they always were, so the template is unchanged.
 */
import * as cdk from 'aws-cdk-lib';
import { requireMfaEnabled } from '../utils/require-mfa';
import type { CoreAuth } from './core-auth';
import type { VocCoreStack } from './core-stack';

/** The stack's outputs. `prefixed` namespaces the one hand-written export name (VocStack.prefixed). */
export function addCoreOutputs(stack: VocCoreStack, auth: CoreAuth, prefixed: (name: string) => string): void {
  // Storage outputs
  new cdk.CfnOutput(stack, 'FeedbackTableName', { value: stack.feedbackTable.tableName });
  new cdk.CfnOutput(stack, 'FeedbackTableArn', { value: stack.feedbackTable.tableArn });
  new cdk.CfnOutput(stack, 'AggregatesTableName', { value: stack.aggregatesTable.tableName });
  new cdk.CfnOutput(stack, 'WatermarksTableName', { value: stack.watermarksTable.tableName });
  new cdk.CfnOutput(stack, 'ProjectsTableName', { value: stack.projectsTable.tableName });
  new cdk.CfnOutput(stack, 'JobsTableName', { value: stack.jobsTable.tableName });
  new cdk.CfnOutput(stack, 'ConversationsTableName', { value: stack.conversationsTable.tableName });
  new cdk.CfnOutput(stack, 'IdempotencyTableName', { value: stack.idempotencyTable.tableName });
  new cdk.CfnOutput(stack, 'MemoryTableName', { value: stack.memoryTable.tableName });
  new cdk.CfnOutput(stack, 'AgentsTableName', { value: stack.agentsTable.tableName });
  new cdk.CfnOutput(stack, 'RadarTableName', { value: stack.radarTable.tableName });
  new cdk.CfnOutput(stack, 'ParticipantsTableName', { value: stack.participantsTable.tableName });
  new cdk.CfnOutput(stack, 'FeatureRequestsTableName', { value: stack.featureRequestsTable.tableName });
  new cdk.CfnOutput(stack, 'DesignIntegrationsParameterName', { value: stack.designIntegrationsParameterName });
  new cdk.CfnOutput(stack, 'KmsKeyArn', { value: stack.kmsKey.keyArn });
  new cdk.CfnOutput(stack, 'RawDataBucketName', { value: stack.rawDataBucket.bucketName });
  new cdk.CfnOutput(stack, 'RawDataBucketArn', { value: stack.rawDataBucket.bucketArn });
  new cdk.CfnOutput(stack, 'AccessLogsBucketName', { value: stack.accessLogsBucket.bucketName });
  new cdk.CfnOutput(stack, 'AvatarsCdnUrl', { value: stack.avatarsCdnUrl, description: 'CloudFront URL for persona avatar images (signature required)' });
  new cdk.CfnOutput(stack, 'PrototypesCdnUrl', { value: stack.prototypesCdnUrl, description: 'CloudFront URL for generated HTML prototypes (signature required)' });
  new cdk.CfnOutput(stack, 'CdnSigningKeyPairId', { value: stack.cdnSigningKeyPairId, description: 'CloudFront public key id used to sign /avatars/* and /prototypes/* URLs' });

  // Frontend outputs
  new cdk.CfnOutput(stack, 'WebsiteURL', { value: `https://${stack.frontendDomainName}`, description: 'CloudFront Distribution URL' });
  new cdk.CfnOutput(stack, 'WebsiteBucketName', { value: stack.websiteBucket.bucketName, description: 'S3 Bucket Name' });
  new cdk.CfnOutput(stack, 'DistributionId', { value: stack.frontendDistribution.distributionId, description: 'CloudFront Distribution ID' });
  // The app's ONLY hand-written export name, and therefore the only one the
  // deployment prefix has to namespace by hand: CloudFormation export names
  // are unique per account and region, so an unprefixed literal collides
  // between two copies before any resource name does. (CDK's automatic
  // cross-stack exports are already namespaced, because it derives them from
  // the stack name, which the prefix covers.)
  new cdk.CfnOutput(stack, 'DistributionDomainName', { value: stack.frontendDomainName, description: 'CloudFront Distribution Domain Name', exportName: prefixed('VocFrontendDomainName') });

  // Auth outputs
  new cdk.CfnOutput(stack, 'UserPoolId', { value: stack.userPool.userPoolId, description: 'Cognito User Pool ID' });
  new cdk.CfnOutput(stack, 'UserPoolClientId', { value: stack.userPoolClient.userPoolClientId, description: 'Cognito User Pool Client ID for frontend' });
  new cdk.CfnOutput(stack, 'UserPoolDomain', { value: `${auth.domainPrefix}.auth.${stack.region}.amazoncognito.com`, description: 'Cognito User Pool Domain' });
  new cdk.CfnOutput(stack, 'CognitoRegion', { value: stack.region, description: 'AWS Region for Cognito' });
  // The app pool takes passkeys (core-auth.ts) unless it requires MFA (-c requireMfa=true, lib/utils/require-mfa.ts);
  // frontend/scripts/deploy.sh reads a missing output as `features.passkey: false`, so a frontend-only deploy over
  // an older stack offers none.
  new cdk.CfnOutput(stack, 'PasskeyAvailable', { value: String(!requireMfaEnabled(stack)), description: 'The app user pool allows passkey sign-in (drives the frontend features.passkey flag)' });
  // TRANSITIONAL (8.00.00): the deployed 7.x VocApiStack imports the identity pool's id (its config.json carried
  // it); 8.00.00's VocApiStack no longer does, but VocCoreStack deploys first and CloudFormation refuses to delete
  // an export still imported ("export in use"), so the export is kept explicitly, and with it the pool (which has no
  // role since 8.00.00, core-auth.ts). Both go in the release after 8.00.00. No plain output names the pool any more.
  if (auth.identityPool) stack.exportValue(auth.identityPool.attrId);
  new cdk.CfnOutput(stack, 'InitialAdminPassword', {
    value: auth.initialAdminPassword,
    // ASCII only: CloudFormation mangles non-ASCII in output descriptions
    // ('?'), which makes every subsequent cdk diff dirty.
    description: 'Initial admin password (username: admin) - real only on the deployment that created the admin; forced to change at first login'
  });
}
