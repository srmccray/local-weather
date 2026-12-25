Feature: One-command local stack (US-0004)

  Scenario: Offline stack starts with fixture providers
    Given a free local port
    When running dev.py up with --db sqlite --offline --no-web
    Then GET /healthz reports provider_mode "fixtures" and database "sqlite"

  Scenario: Doctor pinpoints a missing prerequisite
    Given a PATH without Node.js
    When running dev.py doctor --json
    Then the JSON report marks the "node" check "fail" with a remediation hint
    And the overall status is "fail"
