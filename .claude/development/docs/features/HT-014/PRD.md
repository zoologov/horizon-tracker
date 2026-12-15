# PRD: HT-014 — Confirm sign-out and deliver run reports

> **Status:** Approved
> **Created:** 2026-12-15

---

## Problem

The owner saw a Windows sign-out in the attendance record. The tracker timed out on its first
confirmation and reported success only after a later login found no session. This happened
with the published release and with a staged change to the initial Fullscreen dialog.

During the same production check, the morning report never arrived. Both the photo request
and the fallback text request failed while connecting to Telegram. The evening report arrived.

## Impact

A delayed confirmation can lead to a second desktop action even after the first one worked.
A missing report leaves the owner unable to distinguish a successful run from a missed one.

## Goals

- [ ] Confirm sign-out in the first application attempt when fresh broker evidence is available after a transient failure.
- [ ] Keep an inconclusive broker result distinct from a confirmed absence of a session.
- [ ] Deliver the report after a transient connection failure within a bounded time. Avoid duplicate submissions when delivery is uncertain.
- [ ] Preserve the original run outcome and the privacy of credentials, report content and screenshots.

## Non-goals

- Changes to the public ports, scheduler, bot commands, calendar, attendance rules or production credentials.
- Guaranteed delivery during a prolonged outage, a persistent queue or another messaging provider.
- A release, a production test or a change to the live schedule as part of implementation.

## User Stories

### US-1: Confirm sign-out after a slow broker response

**As** the desktop owner, **I want** a fresh confirmation when a page stalls after sign-out, **so that** Windows receives the action once.

**Acceptance criteria**:
- [ ] Scenario: `A fresh login confirms Windows sign-out within the first check-out attempt after a list timeout`
- [ ] Scenario: `An inconclusive broker read never confirms sign-out`
- [ ] Scenario: `Fullscreen intercepting a fresh-list menu click is cancelled before retry`
- [ ] Scenario: `Evening check-out on an already logged-off desktop reports it and stops`

### US-2: Receive a report when the Telegram connection recovers

**As** the notification recipient, **I want** a single useful report after a short outage, **so that** I know the actual run result.

**Acceptance criteria**:
- [ ] Scenario: `A transient Telegram connection failure delivers one notification after retry`
- [ ] Scenario: `Exhausted photo and text delivery attempts leave the run result unchanged`
- [ ] Scenario: `An uncertain Telegram delivery is not submitted again`
- [ ] Scenario: `A notification never contains the password`

## Acceptance Criteria (overall)

- [ ] Scenario: `A fresh login confirms Windows sign-out within the first check-out attempt after a list timeout`
- [ ] Scenario: `An inconclusive broker read never confirms sign-out`
- [ ] Scenario: `A transient Telegram connection failure delivers one notification after retry`
- [ ] Scenario: `Exhausted photo and text delivery attempts leave the run result unchanged`
- [ ] Scenario: `An uncertain Telegram delivery is not submitted again`
- [ ] Preserve an independently reviewed record of tests, the limits of the network evidence and the operator handover — non-behavioural documentation.
