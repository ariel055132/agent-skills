Feature: Collect a parcel
  Scenario: Quick pickup
    Given a parcel arrived recently
    When I tap the green icon
    Then the locker does the right thing
