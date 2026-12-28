import test from "node:test";
import assert from "node:assert/strict";
import * as crypto from "node:crypto";
import * as fs from "node:fs";
import * as path from "node:path";
import * as cdk from "aws-cdk-lib";
import { Template } from "aws-cdk-lib/assertions";
import {
  DEFAULT_DOMAIN,
  SIGN_IN_PATH,
  SITE_COOKIE,
  WeatherStack,
} from "../lib/weather-stack";

// TASK-0041: the private-site gate as WeatherStack synthesizes it (ADR-0026).
type Resource = { Type: string; Properties: Record<string, any> };
type Viewer = {
  uri: string;
  cookies?: Record<string, { value: string }>;
  querystring?: Record<string, unknown>;
};
type Handler = (event: { request: Viewer }) => Promise<any>;

const KVS_ID = "kvs-under-test";
// Shared with tests/test_site_session_properties.py: the cookie the Python BFF mints.
const GOLDEN = JSON.parse(
  fs.readFileSync(
    path.join(
      __dirname,
      "..",
      "..",
      "tests",
      "fixtures",
      "site_cookie_golden.json",
    ),
    "utf8",
  ),
) as { kid: string; secret: string; exp: number; token: string };

const app = new cdk.App();
const stack = new WeatherStack(app, "LocalWeatherStack", {
  env: { account: "111122223333", region: "us-east-1" },
  ssmParameterPrefix: "/local-weather/prod/",
  domainName: DEFAULT_DOMAIN,
  hostedZoneName: "stephenmccray.com",
  hostedZoneId: "Z0000000000000EXAMPLE",
});
const template = Template.fromStack(stack);
const resources = (template.toJSON() as { Resources: Record<string, Resource> })
  .Resources;
const ofType = (type: string) =>
  Object.entries(resources).filter(([, r]) => r.Type === type);

function resolveCode(code: unknown): string {
  if (typeof code === "string") return code;
  const [sep, parts] = (code as { "Fn::Join": [string, unknown[]] })[
    "Fn::Join"
  ];
  return parts
    .map((part) => (typeof part === "string" ? part : KVS_ID))
    .join(sep);
}

/** The synthesized function, with Node crypto, an in-memory store and a fixed clock. */
function gate(
  keys: Record<string, string>,
  nowSeconds: number,
): (request: Viewer) => Promise<any> {
  const [[, fn]] = ofType("AWS::CloudFront::Function");
  const body = resolveCode(fn.Properties.FunctionCode)
    .replace("import crypto from 'crypto';", "")
    .replace("import cf from 'cloudfront';", "");
  const cf = {
    kvs: (id: string) => {
      assert.equal(id, KVS_ID);
      return {
        get: async (key: string) => {
          if (!(key in keys)) throw new Error(`key not found: ${key}`);
          return keys[key];
        },
      };
    },
  };
  const clock = { now: () => nowSeconds * 1000 };
  const handler = new Function(
    "crypto",
    "cf",
    "Buffer",
    "Date",
    `${body}\nreturn handler;`,
  )(crypto, cf, Buffer, clock) as Handler;
  return (request) => handler({ request });
}

const withCookie = (uri: string, token?: string): Viewer => ({
  uri,
  cookies: token ? { [SITE_COOKIE]: { value: token } } : {},
  querystring: {},
});

test("every non-API behaviour runs the gate; /api/* and /healthz do not (US-0041)", () => {
  const [[, distribution]] = ofType("AWS::CloudFront::Distribution");
  const config = distribution.Properties.DistributionConfig;
  const [[gateId]] = ofType("AWS::CloudFront::Function");
  const gated = (behaviour: any) =>
    (behaviour.FunctionAssociations ?? []).some(
      (a: any) =>
        a.EventType === "viewer-request" &&
        a.FunctionARN?.["Fn::GetAtt"]?.[0] === gateId,
    );
  assert.ok(
    gated(config.DefaultCacheBehavior),
    "the default behaviour serves the SPA and /data/*",
  );
  const others = config.CacheBehaviors ?? [];
  assert.deepEqual(others.map((b: any) => b.PathPattern).sort(), [
    "/api/*",
    "/healthz",
  ]);
  for (const behaviour of others)
    assert.ok(!gated(behaviour), `${behaviour.PathPattern} must stay ungated`);
  const code = resolveCode(resources[gateId].Properties.FunctionCode);
  assert.match(code, new RegExp(`"cookieName":"${SITE_COOKIE}"`));
  assert.match(
    code,
    new RegExp(`"signInPath":"${SIGN_IN_PATH.replace(/\//g, "\\/")}"`),
  );
  assert.match(code, /"jsonPathPatterns":\["\/data\/\*"\]/);
  assert.equal(ofType("AWS::CloudFront::KeyValueStore").length, 1);
});

test("the store ARN is an output and the Lambda role cannot touch the store", () => {
  const output = template.findOutputs(
    "SiteKeyValueStoreArn",
  ).SiteKeyValueStoreArn;
  const [[storeId]] = ofType("AWS::CloudFront::KeyValueStore");
  assert.deepEqual(output.Value, { "Fn::GetAtt": [storeId, "Arn"] });
  for (const [id, policy] of ofType("AWS::IAM::Policy")) {
    const json = JSON.stringify(policy.Properties.PolicyDocument);
    assert.ok(
      !/cloudfront-keyvaluestore:/.test(json),
      `${id} grants KeyValueStore access`,
    );
    assert.ok(!json.includes(storeId), `${id} references the store`);
  }
});

test("the gate accepts the cookie the Python BFF mints and rejects it after exp", async () => {
  const keys = { [GOLDEN.kid]: GOLDEN.secret };
  const passed = await gate(
    keys,
    GOLDEN.exp - 60,
  )(withCookie("/history", GOLDEN.token));
  assert.equal(passed.uri, "/index.html");
  const data = await gate(
    keys,
    GOLDEN.exp - 60,
  )(withCookie("/data/now.json", GOLDEN.token));
  assert.equal(data.uri, "/data/now.json");
  const expired = await gate(
    keys,
    GOLDEN.exp,
  )(withCookie("/history", GOLDEN.token));
  assert.equal(expired.statusCode, 302);
  const retired = await gate(
    {},
    GOLDEN.exp - 60,
  )(withCookie("/history", GOLDEN.token));
  assert.equal(retired.statusCode, 302);
});

test("anonymous pages redirect to resume and read models answer 401, uncached", async () => {
  const handler = gate({ [GOLDEN.kid]: GOLDEN.secret }, GOLDEN.exp - 60);
  const page = await handler({
    uri: "/history",
    cookies: {},
    querystring: { unit: { value: "c" } },
  });
  assert.equal(page.statusCode, 302);
  assert.equal(
    page.headers.location.value,
    `${SIGN_IN_PATH}?return_to=%2Fhistory%3Funit%3Dc`,
  );
  assert.equal(page.headers["cache-control"].value, "no-store");
  const json = await handler(withCookie("/data/now.json"));
  assert.equal(json.statusCode, 401);
  assert.equal(json.headers["cache-control"].value, "no-store");
  const tampered =
    GOLDEN.token.slice(0, -2) + (GOLDEN.token.endsWith("A") ? "BB" : "AA");
  assert.equal((await handler(withCookie("/", tampered))).statusCode, 302);
});
