import * as path from "node:path";
import * as cdk from "aws-cdk-lib";
import * as iam from "aws-cdk-lib/aws-iam";
import * as logs from "aws-cdk-lib/aws-logs";
import * as s3 from "aws-cdk-lib/aws-s3";
import {
  ApiMonitoring,
  createApiRepository,
  createContainerFunction,
  createEdgeRouting,
  createScheduledInvocation,
  createSiteBucket,
  emitStandardOutputs,
} from "@srmccray/platform-cdk";
import type { Construct } from "constructs";

export const SERVICE_NAME = "local-weather";
export const DEFAULT_DOMAIN = "weather.stephenmccray.com";
/** Raw provider payloads live under this prefix in the archive bucket (ADR-0023). */
export const ARCHIVE_PREFIX = "raw";
/** Static read models the collector publishes into the site bucket (TASK-0031). */
export const READ_MODEL_PREFIX = "data";

export interface WeatherStackProps extends cdk.StackProps {
  readonly stage?: string;
  /** e.g. `/local-weather/prod`; the function may read only `<prefix>/*`. */
  readonly ssmParameterPrefix: string;
  readonly domainName?: string;
  readonly hostedZoneName?: string;
  readonly hostedZoneId?: string;
  readonly certificateArn?: string;
  readonly alertEmail?: string;
  /** Build the image from the repo Dockerfile as a CDK asset (first deploy only). */
  readonly firstDeploy?: boolean;
  /** Turned on by TASK-0011 once the `collect` job exists. */
  readonly collectScheduleEnabled?: boolean;
}

/**
 * Greenbank weather: static site plus a container Lambda behind CloudFront at
 * weather.stephenmccray.com, composed only from SHA-pinned platform-cdk
 * defaults (ADR-0017; no `ids` overrides).
 */
export class WeatherStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: WeatherStackProps) {
    super(scope, id, props);
    const stage = (props.stage ?? "prod").trim().toLowerCase() || "prod";
    const prefix = props.ssmParameterPrefix.replace(/\/+$/, "");
    const domainName = props.domainName || undefined;

    const siteBucket = createSiteBucket(this);
    // Permanent, replayable record of every provider payload (ADR-0018 §2, ADR-0023).
    const archiveBucket = new s3.Bucket(this, "ArchiveBucket", {
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      encryption: s3.BucketEncryption.S3_MANAGED,
      enforceSSL: true,
      removalPolicy: cdk.RemovalPolicy.RETAIN,
      lifecycleRules: [
        {
          id: "raw-to-glacier-ir",
          prefix: `${ARCHIVE_PREFIX}/`,
          transitions: [
            { storageClass: s3.StorageClass.GLACIER_INSTANT_RETRIEVAL, transitionAfter: cdk.Duration.days(90) },
          ],
        },
      ],
    });
    const repository = createApiRepository(this, { serviceName: SERVICE_NAME, stage });
    const { fn, liveAlias } = createContainerFunction(this, {
      serviceName: SERVICE_NAME,
      stage,
      code: props.firstDeploy
        ? { kind: "asset", directory: path.join(__dirname, "..", "..") }
        : { kind: "ecr", repository, tagOrDigest: "latest" },
      repository,
      logging: { kind: "log-group", retention: logs.RetentionDays.TWO_WEEKS },
      // HTTP requests are still cut at 30 s by API Gateway; scheduled jobs get the headroom.
      timeout: cdk.Duration.seconds(90),
      memorySize: 1024,
      environment: {
        ENVIRONMENT: "prod",
        SSM_PARAMETER_PREFIX: `${prefix}/`,
        IDENTITY_ISSUER: "https://auth.stephenmccray.com",
        PUBLIC_BASE_URL: `https://${domainName ?? DEFAULT_DOMAIN}`,
        ARCHIVE_URL: `s3://${archiveBucket.bucketName}/${ARCHIVE_PREFIX}`,
      },
      ssmParameterPrefix: prefix,
    });

    const edge = createEdgeRouting(this, {
      serviceName: SERVICE_NAME,
      stage,
      siteBucket,
      apiHandler: liveAlias,
      domainName,
      hostedZoneName: props.hostedZoneName,
      hostedZoneId: props.hostedZoneId,
      certificateArn: props.certificateArn,
    });

    // Least privilege for the collector: archive put/get/list, read-model writes, one invalidation.
    fn.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ["s3:PutObject", "s3:GetObject"],
        resources: [archiveBucket.arnForObjects(`${ARCHIVE_PREFIX}/*`)],
      }),
    );
    fn.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ["s3:ListBucket"],
        resources: [archiveBucket.bucketArn],
        conditions: { StringLike: { "s3:prefix": [`${ARCHIVE_PREFIX}/*`] } },
      }),
    );
    fn.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ["s3:PutObject"],
        resources: [siteBucket.arnForObjects(`${READ_MODEL_PREFIX}/*`)],
      }),
    );
    fn.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ["cloudfront:CreateInvalidation"],
        resources: [edge.distribution.distributionArn],
      }),
    );

    createScheduledInvocation(this, {
      serviceName: SERVICE_NAME,
      stage,
      name: "collect",
      target: liveAlias,
      expression: "rate(1 hour)",
      payload: { job: "collect" },
      enabled: props.collectScheduleEnabled ?? false,
    });

    new ApiMonitoring(this, "Monitoring", {
      serviceName: SERVICE_NAME,
      stage,
      apiFunction: fn,
      httpApi: edge.httpApi,
      alertEmail: props.alertEmail || undefined,
    });

    emitStandardOutputs(this, {
      siteBucket,
      distribution: edge.distribution,
      fn,
      repository,
      httpApi: edge.httpApi,
      domainName,
    });
    new cdk.CfnOutput(this, "ArchiveBucketName", { value: archiveBucket.bucketName });
  }
}
