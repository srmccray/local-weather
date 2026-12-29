import * as fs from "node:fs";
import * as path from "node:path";
import * as cdk from "aws-cdk-lib";
import * as cloudwatch from "aws-cdk-lib/aws-cloudwatch";
import * as cwActions from "aws-cdk-lib/aws-cloudwatch-actions";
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
/** Edge-verified site cookie the API mints at sign-in (ADR-0026, TASK-0038). */
export const SITE_COOKIE = "lw_site";
/** Where the gate sends unsigned page requests: refreshes silently or starts sign-in. */
export const SIGN_IN_PATH = "/api/v1/auth/resume";

/**
 * `infra/csp.json` (TASK-0053): the one policy the edge and the Vite test servers send. It
 * lives here so a policy change triggers the CDK deploy, which only runs on `infra/**`.
 */
export const CSP_FILE = path.join(__dirname, "..", "csp.json");

/** The policy as a header value, and whether the edge only reports violations. */
export function sitePolicy(file = CSP_FILE): {
  header: string;
  reportOnly: boolean;
} {
  const policy = JSON.parse(fs.readFileSync(file, "utf8")) as {
    reportOnly: boolean;
    directives: Record<string, string[]>;
  };
  const header = Object.entries(policy.directives)
    .map(([name, sources]) => [name, ...sources].join(" "))
    .join("; ");
  return { header, reportOnly: policy.reportOnly };
}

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
            {
              storageClass: s3.StorageClass.GLACIER_INSTANT_RETRIEVAL,
              transitionAfter: cdk.Duration.days(90),
            },
          ],
        },
      ],
    });
    const repository = createApiRepository(this, {
      serviceName: SERVICE_NAME,
      stage,
    });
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
        // Archive keys already start with `raw/` (ingestion.archive_keys), so point at the bucket root.
        ARCHIVE_URL: `s3://${archiveBucket.bucketName}`,
      },
      ssmParameterPrefix: prefix,
    });

    const csp = sitePolicy();
    const edge = createEdgeRouting(this, {
      serviceName: SERVICE_NAME,
      stage,
      siteBucket,
      apiHandler: liveAlias,
      domainName,
      hostedZoneName: props.hostedZoneName,
      hostedZoneId: props.hostedZoneId,
      // Private site (ADR-0026): every non-API behaviour checks lw_site at the edge. Only the
      // owner's rotate_site_key.py writes the store; the Lambda gets no access to it.
      viewerGate: {
        signInPath: SIGN_IN_PATH,
        cookieName: SITE_COOKIE,
        jsonPathPatterns: [`/${READ_MODEL_PREFIX}/*`],
      },
      // CSP, HSTS, nosniff, referrer policy and frame denial on every behaviour (TASK-0053).
      securityHeaders: {
        contentSecurityPolicy: csp.header,
        reportOnly: csp.reportOnly,
      },
      certificateArn: props.certificateArn,
    });

    // Read models (TASK-0031): the collector writes data/* to the site bucket and invalidates
    // /data/* once per publish. Set here because the distribution only exists after the edge.
    fn.addEnvironment(
      "READ_MODEL_URL",
      `s3://${siteBucket.bucketName}/${READ_MODEL_PREFIX}`,
    );
    fn.addEnvironment("DISTRIBUTION_ID", edge.distribution.distributionId);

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
    // GetObject: the alert poller reads back the published alerts.json digest (TASK-0033).
    fn.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ["s3:PutObject", "s3:GetObject"],
        resources: [siteBucket.arnForObjects(`${READ_MODEL_PREFIX}/*`)],
      }),
    );
    // Without ListBucket S3 answers a missing alerts.json with AccessDenied, not NoSuchKey, so
    // the poller could never tell "not published yet" from a real denial. An s3:prefix condition
    // is not possible: GetObject requests carry no s3:prefix key.
    fn.addToRolePolicy(
      new iam.PolicyStatement({
        actions: ["s3:ListBucket"],
        resources: [siteBucket.bucketArn],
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

    // The catch-up (TASK-0109, ADR-0033 §4): re-runs only sources whose newest run failed.
    createScheduledInvocation(this, {
      serviceName: SERVICE_NAME,
      stage,
      name: "collect-catch-up",
      target: liveAlias,
      expression: "cron(5 * * * ? *)",
      payload: { job: "collect", catch_up: true },
      enabled: props.collectScheduleEnabled ?? false,
    });

    // Alert poller (TASK-0033): a cheap NWS fetch every 15 minutes, no database unless changed.
    createScheduledInvocation(this, {
      serviceName: SERVICE_NAME,
      stage,
      name: "alerts",
      target: liveAlias,
      expression: "rate(15 minutes)",
      payload: { job: "alerts" },
      enabled: props.collectScheduleEnabled ?? false,
    });

    // Rain nowcast (TASK-0088, ADR-0030): Open-Meteo only, no database, no invalidation.
    createScheduledInvocation(this, {
      serviceName: SERVICE_NAME,
      stage,
      name: "nowcast",
      target: liveAlias,
      expression: "rate(15 minutes)",
      payload: { job: "nowcast" },
      enabled: props.collectScheduleEnabled ?? false,
    });

    // History top-up (TASK-0016): resumes the backfill each day, time-boxed to the Lambda.
    createScheduledInvocation(this, {
      serviceName: SERVICE_NAME,
      stage,
      name: "history",
      target: liveAlias,
      expression: "cron(45 11 * * ? *)",
      payload: { job: "backfill" },
      enabled: props.collectScheduleEnabled ?? false,
    });

    // Forecast retention (TASK-0034): 03:15 Pacific standard time, its own daily database wake.
    createScheduledInvocation(this, {
      serviceName: SERVICE_NAME,
      stage,
      name: "prune",
      target: liveAlias,
      expression: "cron(15 11 * * ? *)",
      payload: { job: "prune" },
      enabled: props.collectScheduleEnabled ?? false,
    });

    // Forecast verification (TASK-0057): 03:30 Pacific standard time, reads stored data only.
    createScheduledInvocation(this, {
      serviceName: SERVICE_NAME,
      stage,
      name: "verify",
      target: liveAlias,
      expression: "cron(30 11 * * ? *)",
      payload: { job: "verify" },
      enabled: props.collectScheduleEnabled ?? false,
    });

    const monitoring = new ApiMonitoring(this, "Monitoring", {
      serviceName: SERVICE_NAME,
      stage,
      apiFunction: fn,
      httpApi: edge.httpApi,
      alertEmail: props.alertEmail || undefined,
    });

    // Failure alarms (TASK-0110, ADR-0033 §5): the collector publishes to this topic only.
    fn.addEnvironment("ALARM_TOPIC_ARN", monitoring.topic.topicArn);
    monitoring.topic.grantPublish(fn);

    // Collector health from the job's EMF line (TASK-0044): a broken schedule keeps every
    // HTTP health check green, so alarm on the data itself.
    const collectorMetric = (
      metricName: string,
      statistic: string,
      period: cdk.Duration,
    ) =>
      new cloudwatch.Metric({
        namespace: "LocalWeather",
        metricName,
        dimensionsMap: { FunctionName: fn.functionName },
        statistic,
        period,
      });
    const alert = new cwActions.SnsAction(monitoring.topic);
    new cloudwatch.Alarm(this, "CollectorNotRunningAlarm", {
      alarmDescription:
        "No successful hourly collection for 3 hours (TASK-0044).",
      metric: collectorMetric("CollectorRunOk", "Sum", cdk.Duration.hours(3)),
      comparisonOperator: cloudwatch.ComparisonOperator.LESS_THAN_THRESHOLD,
      threshold: 1,
      evaluationPeriods: 1,
      treatMissingData: cloudwatch.TreatMissingData.BREACHING,
    }).addAlarmAction(alert);
    new cloudwatch.Alarm(this, "ObservationsStaleAlarm", {
      alarmDescription:
        "Newest stored observation older than 3 hours for 2 hours (TASK-0044).",
      metric: collectorMetric(
        "NewestObservationAgeSeconds",
        "Minimum",
        cdk.Duration.hours(1),
      ),
      comparisonOperator: cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
      threshold: 3 * 60 * 60,
      evaluationPeriods: 2,
      // Missing data means no run, which CollectorNotRunningAlarm already reports.
      treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
    }).addAlarmAction(alert);
    new cloudwatch.Alarm(this, "HistoryGapAlarm", {
      alarmDescription:
        "History days past the ERA5 lag with no temperature for 24 hours: the daily top-up has stopped (TASK-0051).",
      metric: collectorMetric(
        "HistoryOverdueDays",
        "Minimum",
        cdk.Duration.hours(24),
      ),
      comparisonOperator: cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
      threshold: 0,
      evaluationPeriods: 1,
      // A run that publishes nothing emits no value; CollectorNotRunningAlarm covers no runs.
      treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
    }).addAlarmAction(alert);

    emitStandardOutputs(this, {
      siteBucket,
      distribution: edge.distribution,
      fn,
      repository,
      httpApi: edge.httpApi,
      domainName,
    });
    new cdk.CfnOutput(this, "ArchiveBucketName", {
      value: archiveBucket.bucketName,
    });
    if (edge.viewerGate) {
      new cdk.CfnOutput(this, "SiteKeyValueStoreArn", {
        description:
          "lw_site signing keys; scripts/rotate_site_key.py sync writes them.",
        value: edge.viewerGate.keyValueStore.keyValueStoreArn,
      });
    }
  }
}
