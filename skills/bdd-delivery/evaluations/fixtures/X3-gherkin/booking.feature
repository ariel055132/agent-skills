Feature: Workshop booking
  Scenario: Booking works
    Given the event has enough seats
    When I click the blue button
    Then the system handles the request correctly
