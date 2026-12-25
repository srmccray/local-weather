# How-To: Deploy local-weather to AWS

This follows platform-cdk's [bootstrap runbook](https://github.com/srmccray/platform-cdk/blob/main/docs/how-to/bootstrap-project.md) for this service. It runs once per AWS account; every later change ships through `deploy.yml`. Never commit account IDs, zone IDs or role ARNs here.

## 1. Prerequisites (once per account)

- The account is CDK-bootstrapped (`CDKToolkit` in `us-east-1`).
- The GitHub OIDC provider `token.actions.githubusercontent.com` exists in IAM.
- The public hosted zone `stephenmccray.com` is in Route 53.

## 2. Runtime secrets

Create the SecureStrings under `/local-weather/prod/`: `DATABASE_URL` and `DATABASE_URL_UNPOOLED` (from `neon connection-string` for the `local-weather` project), `BFF_STATE_SIGNING_KEY` and `OWNER_EMAILS` (see [owner sign-in](../reference/owner-sign-in.md#secrets-in-production)). Add the precise `HOME_*` values when you are ready.

## 3. Roles and GitHub settings

```bash
cd infra && npm ci --ignore-scripts
npx cdk deploy LocalWeatherStackOidcRoles --require-approval never
aws cloudformation describe-stacks --stack-name LocalWeatherStackOidcRoles \
  --query 'Stacks[0].Outputs[].[OutputKey,OutputValue]' --output text
gh secret set AWS_DEPLOY_ROLE_ARN --body '<DeployRoleArn>'
gh secret set AWS_PREFLIGHT_ROLE_ARN --body '<PreflightRoleArn>'
gh variable set DOMAIN_NAME --body weather.stephenmccray.com
gh variable set HOSTED_ZONE_ID --body '<zone>'
gh variable set ALERT_EMAIL --body '<your address>'
```

## 4. First deploy: seed the image

The function pulls `local-weather-api:latest`, which cannot exist before the stack does. To break the cycle, deploy once with the image built as a CDK asset, then push `:latest`:

```bash
cd infra
DOMAIN_NAME=weather.stephenmccray.com HOSTED_ZONE_ID='<zone>' ALERT_EMAIL='<your address>' \
  npx cdk deploy LocalWeatherStack -c firstDeploy=true --require-approval never
REPO=$(aws cloudformation describe-stacks --stack-name LocalWeatherStack \
  --query "Stacks[0].Outputs[?OutputKey=='EcrRepositoryUri'].OutputValue" --output text)
aws ecr get-login-password | docker login --username AWS --password-stdin "${REPO%%/*}"
docker build --platform linux/arm64 --provenance=false -t "${REPO}:latest" .. && docker push "${REPO}:latest"
```

Keep the braces in `${REPO}:latest`: in zsh, the macOS default, `$REPO:latest` applies the `:l` (lowercase) modifier and pushes to a repository named `…apiatest`. The Dockerfile must not `COPY` any `*.md` file, because platform-cdk's default asset excludes drop them from the first-deploy build context.

Never pass `firstDeploy` again. The next CI deploy switches the function back to `:latest` in place.

## 5. Hand over to CI

```bash
gh variable set ENABLE_CDK_DEPLOY --body true
gh variable set ENABLE_SMOKE_CHECK --body true
gh workflow run deploy.yml
```

Watch the run through to the live smoke check, then confirm the SNS subscription email so alarms reach you. To verify by hand:

```bash
uv run platform-ci smoke-check --base-url https://weather.stephenmccray.com --check-db
```
