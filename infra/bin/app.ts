#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { GitHubOidcRoleStack } from "@srmccray/platform-cdk";
import { DEFAULT_DOMAIN, SERVICE_NAME, WeatherStack } from "../lib/weather-stack";

const app = new cdk.App();
const context = (key: string, envName: string): string =>
  String(app.node.tryGetContext(key) ?? process.env[envName] ?? "").trim();

const stage = context("stage", "STAGE").toLowerCase() || "prod";
const isProd = stage === "prod";
const STACK_ID = "LocalWeatherStack";
const env = { account: process.env.CDK_DEFAULT_ACCOUNT, region: process.env.CDK_DEFAULT_REGION ?? "us-east-1" };

new WeatherStack(app, isProd ? STACK_ID : `${STACK_ID}-${stage}`, {
  env,
  stage,
  ssmParameterPrefix: `/${SERVICE_NAME}/${stage}`,
  domainName: context("domainName", "DOMAIN_NAME") || (isProd ? DEFAULT_DOMAIN : undefined),
  hostedZoneName: "stephenmccray.com",
  hostedZoneId: context("hostedZoneId", "HOSTED_ZONE_ID") || undefined,
  certificateArn: context("certificateArn", "ACM_CERTIFICATE_ARN") || undefined,
  alertEmail: context("alertEmail", "ALERT_EMAIL") || undefined,
  firstDeploy: context("firstDeploy", "FIRST_DEPLOY") === "true",
  collectScheduleEnabled: true,
});

if (isProd) {
  // Deployed by hand once (bootstrap-project.md); outputs DeployRoleArn and PreflightRoleArn.
  new GitHubOidcRoleStack(app, `${STACK_ID}OidcRoles`, {
    env,
    serviceName: SERVICE_NAME,
    githubRepo: "srmccray/local-weather",
    stackNamePrefix: STACK_ID,
    ssmParameterPrefix: `${SERVICE_NAME}/prod`,
  });
}
