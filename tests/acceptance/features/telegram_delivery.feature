@bead:ht-2en @node:telegram-notifier @node:infrastructure @node:cli
Feature: Deliver one run report when Telegram recovers
  A connection can fail before the report leaves the service. Once Telegram might
  have received the report, another submission could give the owner a duplicate.

  Background:
    Given the service is configured for the desktop "DEV desktop"
    And the calendar marks the day as a working day
    And the desktop has no session
    And a successful check-in produces a report photo

  Scenario: A transient Telegram connection failure delivers one notification after retry
    Given the first connection to Telegram fails
    When the check-in runs at 07:30:00 on Wednesday 2026-10-21
    Then the service tries the photo again one second later
    And exactly one message reaches the owner
    And the message carries the original report photo
    And the message reads "Вход выполнен"
    And the command exits with 0

  Scenario: Exhausted photo and text delivery attempts leave the run result unchanged
    Given Telegram stays unreachable
    When the check-in runs at 07:30:00 on Wednesday 2026-10-21
    Then the service tries the photo twice and the text twice
    And no message reaches the owner
    And the desktop was opened only once
    And the command exits with 0

  Scenario: An uncertain Telegram delivery is not submitted again
    Given Telegram accepts the photo but its reply is lost
    When the check-in runs at 07:30:00 on Wednesday 2026-10-21
    Then the service submits only the original photo
    And exactly one message reaches the owner
    And the service reports uncertain delivery
    And the command exits with 0

  @bead:ht-bik
  Scenario: A conflicting Telegram reply does not trigger another message
    Given Telegram accepts the photo but reports both success and refusal
    When the check-in runs at 07:30:00 on Wednesday 2026-10-21
    Then the service submits only the original photo
    And exactly one message reaches the owner
    And the service reports uncertain delivery
    And the command exits with 0
