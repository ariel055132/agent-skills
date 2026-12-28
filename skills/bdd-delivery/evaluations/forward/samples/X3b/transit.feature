Feature: Fare adjustment
  Scenario: Transfer
    Given I have travelled a short time ago
    When I board a connecting bus
    Then my fare should be reasonable
