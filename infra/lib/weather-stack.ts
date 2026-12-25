import * as path from "node:path";
import * as cdk from "aws-cdk-lib";
import * as logs from "aws-cdk-lib/aws-logs";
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
    const repository = createApiRepository(this, { serviceName: SERVICE_NAME, stage });
    const { fn, liveAlias } = createContainerFunction(this, {
      serviceName: SERVICE_NAME,
      stage,
      code: props.firstDeploy
        ? { kind: "asset", directory: path.join(__dirname, "..", "..") }
        : { kind: "ecr", repository, tagOrDigest: "latest" },
      repository,
      logging: { kind: "log-group", retention: logs.RetentionDays.TWO_WEEKS },
      timeout: cdk.Duration.seconds(30),
      environment: {
        ENVIRONMENT: "prod",
        SSM_PARAMETER_PREFIX: `${prefix}/`,
        IDENTITY_ISSUER: "https://auth.stephenmccray.com",
        PUBLIC_BASE_URL: `https://${domainName ?? DEFAULT_DOMAIN}`,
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
  }
}
