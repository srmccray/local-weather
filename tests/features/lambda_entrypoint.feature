Feature: Lambda entrypoint for the hosted stack (US-0006, TASK-0006)

  Scenario: HTTP events reach the API and only check_db wakes the database
    Given the Lambda handler loaded with a migrated database
    When API Gateway sends GET /healthz and GET /healthz?check_db=true
    Then the plain probe omits db and the checked probe reports db "ok"

  Scenario: An unreachable database fails the checked probe
    Given the Lambda handler loaded with an unreachable database
    When API Gateway sends GET /healthz?check_db=true
    Then the API answers 503 with db "error"

  Scenario: Scheduled job events dispatch by name
    Given the Lambda handler loaded with a migrated database
    When the scheduler invokes {"job": "heartbeat"} and {"job": "nope"}
    Then heartbeat answers ok and the unregistered job fails loudly

  Scenario: The hourly collect job runs the collector through the entrypoint
    Given the Lambda handler loaded with a migrated database
    When the scheduler invokes {"job": "collect"}
    Then the job reports every source ok with rows inserted

  Scenario: HTTP still works in the same container after a scheduled job
    Given the Lambda handler loaded with a migrated database
    When the scheduler invokes {"job": "collect"} and API Gateway then sends GET /healthz and GET /healthz?check_db=true
    Then both HTTP requests answer 200
