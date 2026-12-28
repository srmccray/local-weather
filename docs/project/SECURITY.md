# Security Policy and Vulnerability Disclosure

## 1. Vulnerability Disclosure Policy & Workflows

We take the security of this system seriously. If you identify a security vulnerability, we request that you disclose it responsibly:
- **Private Reporting**: Do not disclose vulnerabilities in public issue trackers, pull requests, or discussion forums.
- **Response Timeline**: The security team acknowledges vulnerability reports within 24 hours and provides triage within 72 hours.
- **Coordinated Disclosure**: Fixes are developed in private security worktrees and published alongside advisories upon release.

## 2. Reporting Contacts & Incident Management

To report a vulnerability or security incident, contact the security team:
- **Primary Security Contact**: security@example.com
- **Incident Escalation**: security-incidents@example.com

## 3. PGP Key Fingerprint

Submissions containing sensitive vulnerability descriptions should be encrypted using our PGP key:
- **PGP Fingerprint**: `ABCD 1234 EF56 7890 ABCD 1234 EF56 7890 SPEC OPS1`
- **Key Server**: `keys.openpgp.org`

## 4. Autonomous Worker Execution Restrictions

Autonomous coding agents executing in this repository must operate under zero-trust constraints:
1. Forbids agents from hardcoding credentials, API keys, or secrets.
2. Forbids agents from modifying unapproved lockfiles.
3. Forbids agents from executing non-allowlisted shell commands.

## 5. Browser Security Headers

The site sends a Content-Security-Policy with no `'unsafe-inline'`, `'unsafe-eval'` or wildcards, plus HSTS, `nosniff`, a strict referrer policy, frame denial and a Permissions-Policy, on every response (TASK-0053). The policy lives in `infra/csp.json`. Add an origin there only, as described in `docs/reference/hosting.md#security-headers-task-0053`. Never loosen it to make a test pass.

## 6. Location Redactor for Raw Views and Exports

The home position must never leave the server (ADR-0021). Provider payloads echo the precise request position: NWS `/points/{lat},{lon}`, and Open-Meteo `latitude`, `longitude` and `elevation`. So every raw record and every CSV export passes `src/composition/redact.py` (TASK-0079).

The redactor works in three steps:

1. It drops the keys `latitude`, `longitude`, `lat`, `lon`, `elevation` and `geometry`, in any case and at any depth.
2. It rewrites coordinate-bearing URLs (a `/points/` path, plus `lat`/`latitude`, `lon`/`longitude` and `elevation` query values) to the town-level point.
3. It **fails closed**. Any number left, or any decimal written in a string or a key, within 0.0005° of the home latitude or longitude (either sign) raises `LocationLeak`. The route then answers `500` and logs the field path only, never the value.

There is one narrow exception. Stored measurement columns (for example a humidity of 48.09 %) are named as `measured`, so their numbers skip step 3. Strings under them are still checked.

**Tests.**
- The tests use a synthetic "precise" point, never the real one.
- `tests/test_explorer_raw_bdd.py` scans every field of a record and an export.
- `tests/test_redact_properties.py` checks that the redactor is idempotent, that no dropped key survives, and that no home coordinate gets through.

**Rule.** Never loosen the redactor to make a payload render. Add the field to step 1 or 2 instead.
