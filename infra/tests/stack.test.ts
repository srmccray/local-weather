import test from "node:test";
import assert from "node:assert/strict";
import * as fs from "node:fs";
import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import {
  CSP_FILE,
  DEFAULT_DOMAIN,
  WeatherStack,
  sitePolicy,
  type WeatherStackProps,
} from "../lib/weather-stack";

const STANDARD_OUTPUTS = [
  "SiteBucketName",
  "DistributionId",
  "LambdaFunctionName",
  "EcrRepositoryUri",
  "DomainUrl",
  "CloudFrontUrl",
  "HttpApiEndpoint",
];

function synth(extra: Partial<WeatherStackProps> = {}): Template {
  const app = new cdk.App();
  const stack = new WeatherStack(app, "LocalWeatherStack", {
    env: { account: "111122223333", region: "us-east-1" },
    ssmParameterPrefix: "/local-weather/prod/",
    domainName: DEFAULT_DOMAIN,
    hostedZoneName: "stephenmccray.com",
    hostedZoneId: "Z0000000000000EXAMPLE",
    ...extra,
  });
  return Template.fromStack(stack);
}

const template = synth();

test("Stack synthesizes with standard outputs and the schedule (US-0006)", () => {
  template.hasResourceProperties("AWS::CloudFront::Distribution", {
    DistributionConfig: Match.objectLike({ Aliases: [DEFAULT_DOMAIN] }),
  });
  template.resourceCountIs("AWS::Scheduler::Schedule", 7);
  const outputs = Object.keys(template.toJSON().Outputs ?? {});
  for (const key of STANDARD_OUTPUTS)
    assert.ok(outputs.includes(key), `missing output ${key}`);
  assert.equal(
    template.findOutputs("DomainUrl").DomainUrl.Value,
    `https://${DEFAULT_DOMAIN}`,
  );
});

test("the hourly collect schedule targets the live alias and starts disabled", () => {
  template.hasResourceProperties("AWS::Scheduler::Schedule", {
    ScheduleExpression: "rate(1 hour)",
    State: "DISABLED",
    Target: Match.objectLike({
      Arn: Match.objectLike({ Ref: Match.stringLikeRegexp("LiveAlias") }),
      Input: JSON.stringify({ job: "collect" }),
    }),
  });
  synth({ collectScheduleEnabled: true }).hasResourceProperties(
    "AWS::Scheduler::Schedule",
    {
      State: "ENABLED",
    },
  );
});

test("the catch-up runs at five past each hour with its payload (TASK-0109)", () => {
  template.hasResourceProperties("AWS::Scheduler::Schedule", {
    ScheduleExpression: "cron(5 * * * ? *)",
    State: "DISABLED",
    Target: Match.objectLike({
      Arn: Match.objectLike({ Ref: Match.stringLikeRegexp("LiveAlias") }),
      Input: JSON.stringify({ job: "collect", catch_up: true }),
    }),
  });
});

test("the collector may publish failure alarms to the monitoring topic only (TASK-0110)", () => {
  const topic = Match.objectLike({
    Ref: Match.stringLikeRegexp("AlertsTopic"),
  });
  template.hasResourceProperties("AWS::Lambda::Function", {
    Environment: { Variables: Match.objectLike({ ALARM_TOPIC_ARN: topic }) },
  });
  const statements = Object.values(
    template.findResources("AWS::IAM::Policy"),
  ).flatMap((p) => p.Properties.PolicyDocument.Statement);
  const publishes = statements.filter((s) =>
    [s.Action].flat().includes("sns:Publish"),
  );
  assert.equal(publishes.length, 1);
  assert.deepEqual([publishes[0].Action].flat(), ["sns:Publish"]);
  assert.match(JSON.stringify(publishes[0].Resource), /AlertsTopic/);
});

test("the alert poller runs every 15 minutes and may read back data/* (TASK-0033)", () => {
  template.hasResourceProperties("AWS::Scheduler::Schedule", {
    ScheduleExpression: "rate(15 minutes)",
    State: "DISABLED",
    Target: Match.objectLike({
      Arn: Match.objectLike({ Ref: Match.stringLikeRegexp("LiveAlias") }),
      Input: JSON.stringify({ job: "alerts" }),
    }),
  });
  const policies = template.findResources("AWS::IAM::Policy");
  const statements = Object.values(policies).flatMap(
    (p) => p.Properties.PolicyDocument.Statement,
  );
  const reads = statements.filter((s) =>
    [s.Action].flat().includes("s3:GetObject"),
  );
  // A missing alerts.json must read as NoSuchKey, which S3 only reports with ListBucket.
  const lists = statements.filter((s) =>
    [s.Action].flat().includes("s3:ListBucket"),
  );
  assert.ok(
    lists.some((s) => JSON.stringify(s.Resource).includes("SiteBucket")),
    JSON.stringify(lists),
  );
  assert.ok(
    reads.some((s) => JSON.stringify(s.Resource).includes("/data/*")),
    JSON.stringify(reads),
  );
});

test("the rain nowcast runs every 15 minutes, gated like the collector (TASK-0088)", () => {
  template.hasResourceProperties("AWS::Scheduler::Schedule", {
    ScheduleExpression: "rate(15 minutes)",
    State: "DISABLED",
    Target: Match.objectLike({
      Arn: Match.objectLike({ Ref: Match.stringLikeRegexp("LiveAlias") }),
      Input: JSON.stringify({ job: "nowcast" }),
    }),
  });
});

test("the daily history schedule resumes the backfill (TASK-0016)", () => {
  template.hasResourceProperties("AWS::Scheduler::Schedule", {
    ScheduleExpression: "cron(45 11 * * ? *)",
    Target: Match.objectLike({ Input: JSON.stringify({ job: "backfill" }) }),
  });
});

test("the daily prune schedule runs at 11:15 UTC with the collect flag (TASK-0034)", () => {
  template.hasResourceProperties("AWS::Scheduler::Schedule", {
    ScheduleExpression: "cron(15 11 * * ? *)",
    ScheduleExpressionTimezone: "UTC",
    State: "DISABLED",
    Target: Match.objectLike({
      Arn: Match.objectLike({ Ref: Match.stringLikeRegexp("LiveAlias") }),
      Input: JSON.stringify({ job: "prune" }),
    }),
  });
  const enabled = synth({ collectScheduleEnabled: true }).findResources(
    "AWS::Scheduler::Schedule",
  );
  assert.deepEqual(
    Object.values(enabled).map((s) => s.Properties.State),
    // collect, the :05 catch-up, alerts, nowcast, backfill, prune and verify.
    [
      "ENABLED",
      "ENABLED",
      "ENABLED",
      "ENABLED",
      "ENABLED",
      "ENABLED",
      "ENABLED",
    ],
  );
});

test("the nightly verify schedule runs at 11:30 UTC with the collect flag (TASK-0057)", () => {
  template.hasResourceProperties("AWS::Scheduler::Schedule", {
    ScheduleExpression: "cron(30 11 * * ? *)",
    ScheduleExpressionTimezone: "UTC",
    State: "DISABLED",
    Target: Match.objectLike({
      Arn: Match.objectLike({ Ref: Match.stringLikeRegexp("LiveAlias") }),
      Input: JSON.stringify({ job: "verify" }),
    }),
  });
});

test("the function runs in prod mode with only the SSM prefix as configuration", () => {
  template.hasResourceProperties("AWS::Lambda::Function", {
    FunctionName: "local-weather-api",
    PackageType: "Image",
    Architectures: ["arm64"],
    Timeout: 90,
    Environment: {
      Variables: {
        ARCHIVE_URL: Match.anyValue(),
        ENVIRONMENT: "prod",
        SSM_PARAMETER_PREFIX: "/local-weather/prod/",
        IDENTITY_ISSUER: "https://auth.stephenmccray.com",
        PUBLIC_BASE_URL: `https://${DEFAULT_DOMAIN}`,
      },
    },
  });
  const json = JSON.stringify(template.toJSON());
  assert.ok(
    json.includes("parameter/local-weather/prod/*"),
    "SSM grant scoped to the prefix",
  );
  assert.ok(
    !/OWNER_EMAILS|DATABASE_URL|@gmail\.com/.test(json),
    "no secrets or owner address in the template",
  );
  template.hasResourceProperties("AWS::ECR::Repository", {
    RepositoryName: "local-weather-api",
  });
  template.hasResourceProperties("AWS::Logs::LogGroup", {
    RetentionInDays: 14,
  });
});

test("monitoring subscribes the alert email only when one is configured", () => {
  template.resourceCountIs("AWS::SNS::Subscription", 0);
  synth({ alertEmail: "alerts@example.com" }).hasResourceProperties(
    "AWS::SNS::Subscription",
    {
      Protocol: "email",
      Endpoint: "alerts@example.com",
    },
  );
});

test("without a domain the stack still synthesizes on the CloudFront URL", () => {
  const bare = synth({ domainName: undefined, hostedZoneId: undefined });
  bare.resourceCountIs("AWS::CertificateManager::Certificate", 0);
  bare.resourceCountIs("AWS::Route53::RecordSet", 0);
  bare.hasResourceProperties("AWS::Lambda::Function", {
    Environment: {
      Variables: Match.objectLike({
        PUBLIC_BASE_URL: `https://${DEFAULT_DOMAIN}`,
      }),
    },
  });
});

test("a non-prod stage suffixes names and keeps its own SSM prefix", () => {
  const dev = synth({
    stage: "dev",
    ssmParameterPrefix: "/local-weather/dev",
    domainName: undefined,
  });
  dev.hasResourceProperties("AWS::Lambda::Function", {
    FunctionName: "local-weather-api-dev",
    Environment: {
      Variables: Match.objectLike({
        SSM_PARAMETER_PREFIX: "/local-weather/dev/",
      }),
    },
  });
});

test("firstDeploy builds the image as an asset instead of pulling :latest", () => {
  const first = synth({ firstDeploy: true });
  const fn = Object.values(first.findResources("AWS::Lambda::Function"))
    .map((r) => JSON.stringify(r))
    .find((r) => r.includes("local-weather-api"));
  assert.ok(
    fn && !fn.includes(":latest"),
    "asset image, not the ECR :latest tag",
  );
  assert.ok(
    JSON.stringify(template.toJSON()).includes(":latest"),
    "default deploy pulls :latest",
  );
});

test("the archive bucket is private, TLS-only, retained and tiers raw/ to Glacier IR at 90 days (US-0043)", () => {
  const buckets = template.findResources("AWS::S3::Bucket", {
    Properties: { LifecycleConfiguration: Match.anyValue() },
  });
  const [id, archive] =
    Object.entries(buckets).find(([, b]) =>
      JSON.stringify(b).includes("raw-to-glacier-ir"),
    ) ?? [];
  assert.ok(id && archive, "archive bucket not found");
  assert.equal(archive.DeletionPolicy, "Retain");
  assert.deepEqual(archive.Properties.PublicAccessBlockConfiguration, {
    BlockPublicAcls: true,
    BlockPublicPolicy: true,
    IgnorePublicAcls: true,
    RestrictPublicBuckets: true,
  });
  const rule = archive.Properties.LifecycleConfiguration.Rules[0];
  assert.equal(rule.Prefix, "raw/");
  assert.deepEqual(rule.Transitions, [
    { StorageClass: "GLACIER_IR", TransitionInDays: 90 },
  ]);
  assert.equal(rule.ExpirationInDays, undefined, "the archive is permanent");
  template.hasResourceProperties("AWS::S3::BucketPolicy", {
    Bucket: { Ref: id },
    PolicyDocument: Match.objectLike({
      Statement: Match.arrayWith([
        Match.objectLike({
          Effect: "Deny",
          Condition: { Bool: { "aws:SecureTransport": "false" } },
        }),
      ]),
    }),
  });
  assert.ok(
    Object.keys(template.findOutputs("ArchiveBucketName")).length === 1,
  );
});

test("the collector gets ARCHIVE_URL, 90 s and 1024 MB (US-0043)", () => {
  template.hasResourceProperties("AWS::Lambda::Function", {
    Timeout: 90,
    MemorySize: 1024,
    Environment: {
      Variables: Match.objectLike({
        ARCHIVE_URL: { "Fn::Join": ["", ["s3://", Match.anyValue()]] },
        READ_MODEL_URL: {
          "Fn::Join": ["", ["s3://", Match.anyValue(), "/data"]],
        },
        DISTRIBUTION_ID: Match.objectLike({ Ref: Match.anyValue() }),
      }),
    },
  });
});

test("collector permissions are scoped: archive raw/*, site data/*, one distribution (US-0043)", () => {
  const policies = template.findResources("AWS::IAM::Policy");
  const statements = Object.values(policies).flatMap(
    (p) => p.Properties.PolicyDocument.Statement,
  );
  const text = (s: unknown) => JSON.stringify(s);
  const s3Writes = statements.filter((s) =>
    [s.Action].flat().includes("s3:PutObject"),
  );
  assert.equal(s3Writes.length, 2, text(s3Writes));
  assert.ok(s3Writes.some((s) => text(s.Resource).includes("/raw/*")));
  assert.ok(s3Writes.some((s) => text(s.Resource).includes("/data/*")));
  const invalidation = statements.find((s) =>
    [s.Action].flat().includes("cloudfront:CreateInvalidation"),
  );
  assert.ok(
    invalidation && !text(invalidation.Resource).includes('"*"'),
    text(invalidation),
  );
  const listing = statements.find((s) =>
    [s.Action].flat().includes("s3:ListBucket"),
  );
  assert.deepEqual(listing?.Condition, {
    StringLike: { "s3:prefix": ["raw/*"] },
  });
  for (const s of statements) {
    const actions = [s.Action].flat().join(",");
    if (/^s3:|cloudfront:/.test(actions))
      assert.notEqual(s.Resource, "*", `wildcard resource on ${actions}`);
  }
});

test("collector alarms notify the monitoring topic on missed runs and stale data (US-0044)", () => {
  const alarms = template.findResources("AWS::CloudWatch::Alarm", {
    Properties: { Namespace: "LocalWeather" },
  });
  const byMetric = Object.fromEntries(
    Object.values(alarms).map((a) => [a.Properties.MetricName, a.Properties]),
  );
  const notRunning = byMetric.CollectorRunOk;
  assert.ok(notRunning, "CollectorRunOk alarm");
  assert.equal(notRunning.Statistic, "Sum");
  assert.equal(notRunning.Period, 10800);
  assert.equal(notRunning.ComparisonOperator, "LessThanThreshold");
  assert.equal(notRunning.Threshold, 1);
  assert.equal(notRunning.TreatMissingData, "breaching");
  const stale = byMetric.NewestObservationAgeSeconds;
  assert.ok(stale, "NewestObservationAgeSeconds alarm");
  assert.equal(stale.Statistic, "Minimum");
  assert.equal(stale.Threshold, 10800);
  assert.equal(stale.EvaluationPeriods, 2);
  assert.equal(stale.TreatMissingData, "notBreaching");
  const gap = byMetric.HistoryOverdueDays;
  assert.ok(gap, "HistoryOverdueDays alarm (TASK-0051)");
  assert.equal(gap.Statistic, "Minimum");
  assert.equal(gap.Period, 86400);
  assert.equal(gap.ComparisonOperator, "GreaterThanThreshold");
  assert.equal(gap.Threshold, 0);
  assert.equal(gap.TreatMissingData, "notBreaching");
  for (const props of [notRunning, stale, gap]) {
    assert.equal(props.AlarmActions.length, 1);
    assert.match(JSON.stringify(props.AlarmActions[0]), /Monitoring/);
    assert.match(JSON.stringify(props.Dimensions), /FunctionName/);
  }
});

test("every behaviour sends csp.json's policy and the security headers (US-0053)", () => {
  const policy = JSON.parse(fs.readFileSync(CSP_FILE, "utf8")) as {
    reportOnly: boolean;
    directives: Record<string, string[]>;
  };
  const policies = Object.values(
    template.findResources("AWS::CloudFront::ResponseHeadersPolicy"),
  );
  assert.equal(policies.length, 1);
  const config = policies[0].Properties.ResponseHeadersPolicyConfig;
  const header = sitePolicy().header;
  assert.match(
    header,
    /^default-src 'self'; script-src 'self'; style-src 'self'; /,
  );
  assert.deepEqual(
    header.split("; ").map((d) => d.split(" ")[0]),
    Object.keys(policy.directives),
  );
  const sent = policy.reportOnly
    ? config.CustomHeadersConfig.Items.find(
        (h: { Header: string }) =>
          h.Header === "Content-Security-Policy-Report-Only",
      )?.Value
    : config.SecurityHeadersConfig.ContentSecurityPolicy.ContentSecurityPolicy;
  assert.equal(sent, header);
  const security = config.SecurityHeadersConfig;
  assert.equal(
    security.StrictTransportSecurity.AccessControlMaxAgeSec,
    31536000,
  );
  assert.equal(security.FrameOptions.FrameOption, "DENY");
  assert.equal(
    security.ReferrerPolicy.ReferrerPolicy,
    "strict-origin-when-cross-origin",
  );
  assert.ok(security.ContentTypeOptions.Override);
  const dist = Object.values(
    template.findResources("AWS::CloudFront::Distribution"),
  )[0];
  const dc = dist.Properties.DistributionConfig;
  for (const b of [dc.DefaultCacheBehavior, ...dc.CacheBehaviors]) {
    assert.ok(
      b.ResponseHeadersPolicyId,
      `${b.PathPattern ?? "default"} has the headers policy`,
    );
  }
});
