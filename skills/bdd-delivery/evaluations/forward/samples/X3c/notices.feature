Feature: Library reminders
  Scenario: A helpful reminder
    Given a book is due soon
    When the reminder is processed
    Then someone gets notified appropriately
