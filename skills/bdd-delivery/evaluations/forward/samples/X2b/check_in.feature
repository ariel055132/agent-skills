Feature: Lobby check-in
  Scenario: Receive a card
    Given a visitor arrives
    When the visitor checks in
    Then the visitor gets a numbered card
