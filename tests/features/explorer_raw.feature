Feature: Provenance and export in the Data Explorer
  As Wren, I want to check a surprising value against what the provider sent and take the
  data away, without the home position ever leaving the server.

  Scenario: Exports never carry the home position
    Given archived NWS and Open-Meteo payloads that echo the precise request position
    When Wren views a raw record and exports the current view as CSV
    Then no field in the record or the export holds the precise latitude, longitude or elevation
    And coordinate-bearing URLs show the town-level point instead

  Scenario: A point opens its provenance
    Given the KPAE temperature panel
    When Wren activates a point
    Then the record sheet shows the stored row, its fetch time, revision and QC, and the run that ingested it

  Scenario: A position the redactor cannot place fails closed
    Given an archived payload that hides the precise latitude in free text
    When Wren views that raw record
    Then the record is refused with a server error and the log names the field, not the value
